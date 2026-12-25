/** Light, season, lens and power for one moment. The same moment and levers always give the same picture. */
import { Color, Vector3 } from 'three'
import type { City } from '../city/City'
import { CHANNELS } from '../city/types'
import { clamp, damp, smoothstep } from '../core/math'
import { seasonOf } from '../core/season'
import { ORIGIN } from '../geo/projection'
import type { Engine } from '../render/Engine'
import { G, LENS } from '../render/globals'
import { shade, updateLighting, type LightState } from '../render/Lighting'
import type { Weather } from '../world/Weather'
import type { Frame, World } from '../world/World'

/** Typical height of the bluff and the streets above the gauge zero, metres. */
const STREET = 15

/** Stops by which the aperture opens when the shade of a cloud covers everything in view. */
const SHADE = 1.2

export class Stage {
  light!: LightState
  private rate = 0
  private forward = new Vector3()

  constructor(
    readonly engine: Engine,
    readonly world: World,
    readonly city: City,
  ) {
    engine.onBeforePass = (camera, pass) => world.beforePass(camera, pass, G.uPixel.value)
  }

  /** Sets the scene for a moment. A still shows every fade finished. */
  update(ms: number, dt: number, rate: number, still: boolean): Frame {
    const { engine, city } = this
    this.lens(dt, still)
    this.rate = rate
    const out = G.uOutage
    out.value = still ? city.levers.outage : damp(out.value, city.levers.outage, 3, dt)
    const air = this.world.get<Weather>('weather')?.air
    this.light = updateLighting(ms, { sunThroughClouds: air?.sun ?? 1, power: 1 - city.levers.outage, exposureTrim: air?.trim ?? 0 }, engine.post)
    // In a time lapse the shade of a hundred clouds races past, and a camera set by hand does not pump with it.
    const open = SHADE * smoothstep(3, 12, this.light.sun.altitude) * G.uCloudShadow.value * (1 - smoothstep(30, 300, Math.abs(rate)))
    shade.stops = still ? open : damp(shade.stops, open, 1.4, dt)
    const season = seasonOf(ms)
    G.uSeason.value.set(season.dormant, season.bare, season.autumn, season.fresh)
    const sky = engine.sky
    sky.updateStarMatrix(ms, ORIGIN.lat, ORIGIN.lon)
    const { moon, night } = this.light
    sky.uniforms.uMoonInfo.value.set((moon.semiDiameter * Math.PI) / 180, night > 0.5 ? 0.16 : 1, moon.illumination, 0)
    const md = G.uMoonDir.value
    sky.uniforms.uMoonRight.value.set(-md.z, 0, md.x).normalize()
    G.uTime.value = (((ms / 1000) % 28800) + 28800) % 28800
    engine.camera.updateMatrixWorld()
    const frame: Frame = { ms, dt, rate, light: this.light, camera: engine.camera, pixel: this.pixel, still }
    this.world.update(frame)
    return frame
  }

  /** Radians covered by one pixel of the picture. */
  get pixel(): number {
    return (2 * Math.tan((this.engine.camera.fov * Math.PI) / 360)) / this.engine.drawingSize.y
  }

  /** Puts the fine shadows where the camera looks: a street corner up close, a district from the air. */
  attend(): void {
    const { camera, focus } = this.engine
    const f = this.forward.set(0, 0, -1).applyQuaternion(camera.quaternion)
    const height = Math.max(2, camera.position.y - STREET)
    const reach = clamp(f.y < -0.01 ? height / -f.y : Infinity, 40, Math.max(120, Math.min(1600, height * 8)))
    focus.copy(camera.position).addScaledVector(f, reach)
    const wanted = clamp(reach * 0.55, 70, 300)
    // Steps, so that the shadow maps are not redrawn for every small move.
    this.engine.shadowReach = Math.round(70 * 1.3 ** Math.round(Math.log(wanted / 70) / Math.log(1.3)))
  }

  render(still = false): void {
    // With a racing clock the clouds have to be drawn faster, or they fall hours behind.
    this.engine.render(this.light.moon.illumination, still ? 0 : clamp((Math.abs(this.rate) - 300) / 3000), still)
  }

  private lens(dt: number, still: boolean): void {
    const { city } = this
    const l = G.uLens.value
    const target = city.solo ? 1 : 0
    l.w = still ? target : damp(l.w, target, 5, dt)
    if (Math.abs(l.w - target) < 0.002) l.w = target
    if (!city.solo) return
    const c = new Color(city.channels.get(city.solo)?.color ?? '#ffffff')
    l.set(c.r, c.g, c.b, l.w)
    for (const id of CHANNELS) LENS[id].value = id === city.solo ? 1 : 0
  }
}
