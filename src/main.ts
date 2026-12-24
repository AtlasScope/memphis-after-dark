import { Color, Vector3 } from 'three'
import { Engine } from './render/Engine'
import { QUALITY, type Tier } from './render/quality'
import { updateLighting, type LightState } from './render/Lighting'
import { G, LENS } from './render/globals'
import { LightField } from './render/Lights'
import { loadNightSky } from './world/stars'
import { Loader } from './world/loader'
import { World } from './world/World'
import { City } from './city/City'
import { CHANNELS } from './city/types'
import { damp } from './core/math'
import { Ground } from './world/ground'
import { Buildings } from './world/Buildings'
import { StreetLights } from './world/StreetLights'
import { River } from './world/River'
import { Weather } from './world/Weather'
import { WorkerPool } from './workers/pool'
import { ORIGIN } from './geo/projection'
import { fromLocal } from './core/time'
import { seasonOf } from './core/season'

const params = new URLSearchParams(location.search)
const canvas = document.getElementById('view') as HTMLCanvasElement
const quality = QUALITY[(params.get('q') as Tier) ?? 'high']
const engine = new Engine(canvas, quality)
const city = new City()
const world = new World({ engine, loader: new Loader(import.meta.env.BASE_URL + 'data/'), pool: new WorkerPool(), quality, city })
const only = params.get('only')?.split(',')
const weather = new Weather()
for (const s of [new Ground(), new River(), new Buildings(), new StreetLights(), weather]) if (!only || only.includes(s.name)) world.add(s)
if (params.has('model')) world.add(new (await import('./dev/ModelViewer')).ModelViewer(params))

interface View {
  p: [number, number, number]
  t: [number, number, number]
  fov?: number
}
let ms = params.has('t') ? Date.parse(params.get('t')!) : fromLocal(2026, 12, 24, 17, 15)
let ready = false
let light: LightState

engine.onBeforePass = (camera, pass) => world.beforePass(camera, pass, G.uPixel.value)

/** Fades the lens in and out; a still shows it fully. */
function updateLens(dt: number, still: boolean): void {
  const l = G.uLens.value
  const target = city.solo ? 1 : 0
  l.w = still ? target : damp(l.w, target, 5, dt)
  if (Math.abs(l.w - target) < 0.002) l.w = target
  if (!city.solo) return
  const c = new Color(city.channels.get(city.solo)?.color ?? '#ffffff')
  l.set(c.r, c.g, c.b, l.w)
  for (const id of CHANNELS) LENS[id].value = id === city.solo ? 1 : 0
}

function update(dt: number, still: boolean): void {
  updateLens(dt, still)
  const out = G.uOutage
  out.value = still ? city.levers.outage : damp(out.value, city.levers.outage, 3, dt)
  light = updateLighting(ms, { sunThroughClouds: weather.air.sun, power: 1 - city.levers.outage, exposureTrim: weather.air.trim }, engine.post)
  const season = seasonOf(ms)
  G.uSeason.value.set(season.dormant, season.bare, season.autumn, season.fresh)
  engine.sky.updateStarMatrix(ms, ORIGIN.lat, ORIGIN.lon)
  engine.sky.uniforms.uMoonInfo.value.set((light.moon.semiDiameter * Math.PI) / 180, light.night > 0.5 ? 0.16 : 1, light.moon.illumination, 0)
  const md = G.uMoonDir.value
  engine.sky.uniforms.uMoonRight.value.set(-md.z, 0, md.x).normalize()
  G.uTime.value = (ms / 1000) % 28800
  engine.camera.updateMatrixWorld()
  const pixel = (2 * Math.tan((engine.camera.fov * Math.PI) / 360)) / engine.drawingSize.y
  world.update({ ms, dt, rate: 1, light, camera: engine.camera, pixel, still })
}

function resize(): void {
  engine.resize(window.innerWidth, window.innerHeight, window.devicePixelRatio)
}
window.addEventListener('resize', resize)
resize()

const target = new Vector3()
const api = {
  view(v: View): void {
    engine.camera.position.set(...v.p)
    if (v.fov) engine.camera.fov = v.fov
    engine.camera.up.set(0, 1, 0)
    engine.camera.lookAt(target.set(...v.t))
    engine.camera.updateProjectionMatrix()
    engine.focus.set(...v.t)
  },
  time(iso: string): void {
    ms = Date.parse(iso)
  },
  /** Loads everything the current view needs, then draws one finished frame. */
  async still(): Promise<number> {
    const t0 = performance.now()
    for (let i = 0; i < 400; i++) {
      update(0, true)
      engine.scene.updateMatrixWorld()
      world.beforePass(engine.camera, 'main', G.uPixel.value)
      if (i > 1 && world.settled()) break
      await new Promise((ok) => setTimeout(ok, 25))
    }
    update(0, true)
    engine.render(light.moon.illumination, 0, true)
    return performance.now() - t0
  },
  gl(): unknown {
    const i = engine.renderer.info
    return {
      calls: i.render.calls,
      triangles: i.render.triangles,
      exposure: G.uExposure.value,
      size: engine.drawingSize,
      geometries: i.memory.geometries,
      textures: i.memory.textures,
    }
  },
  ready: () => ready,
  engine,
  world,
  city,
  G,
  LightField,
}
;(window as unknown as { mad: typeof api }).mad = api
api.view({ p: [-420, 9, 700], t: [700, 60, -500] })
await Promise.all([loadNightSky(engine.sky, import.meta.env.BASE_URL), world.load()])
ready = true
if (!params.has('hold')) {
  let last = performance.now()
  const loop = (now: number) => {
    update(Math.min(0.1, (now - last) / 1000), false)
    last = now
    engine.render(light.moon.illumination)
    requestAnimationFrame(loop)
  }
  requestAnimationFrame(loop)
}
