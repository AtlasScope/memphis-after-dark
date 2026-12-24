/** Weather over the river: cloud, haze, fog, rain, snow, wind and lightning, all set by the levers and the clock. */
import { BufferAttribute, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, ShaderMaterial, Vector3 } from 'three'
import { damp, lerp, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import type { WeatherKind } from '../city/levers'
import type { CloudState } from '../render/Sky'
import { G, globals, SURFACE } from '../render/globals'
import type { Context, Frame, System } from './World'
import vert from '../render/shaders/fall.vert.glsl?raw'
import frag from '../render/shaders/fall.frag.glsl?raw'

interface Air extends CloudState {
  /** Aerosol extinction near the ground, 1/m. */
  haze: number
  /** Extra extinction in ground fog, 1/m. */
  fog: number
  rain: number
  snow: number
  wet: number
  /** Share of direct sun or moon that gets through. */
  sun: number
  /** Stops a photographer would hold back to keep the mood of the sky. */
  trim: number
  lightning: number
}

const AIR: Record<WeatherKind, Air> = {
  clear: {
    cover: 0.06,
    base: 1.8,
    thickness: 0.7,
    density: 0.8,
    cirrus: 0.15,
    stratus: 0.05,
    scale: 7,
    seed: 0,
    haze: 2.4e-5,
    fog: 0,
    rain: 0,
    snow: 0,
    wet: 0,
    sun: 1,
    trim: 0,
    lightning: 0,
  },
  fair: {
    cover: 0.33,
    base: 1.4,
    thickness: 1.1,
    density: 1,
    cirrus: 0.4,
    stratus: 0.1,
    scale: 7,
    seed: 0,
    haze: 3.4e-5,
    fog: 0,
    rain: 0,
    snow: 0,
    wet: 0,
    sun: 1,
    trim: 0,
    lightning: 0,
  },
  overcast: {
    cover: 0.94,
    base: 0.9,
    thickness: 0.9,
    density: 1,
    cirrus: 0,
    stratus: 0.85,
    scale: 9,
    seed: 3,
    haze: 6e-5,
    fog: 0,
    rain: 0,
    snow: 0,
    wet: 0.1,
    sun: 0.1,
    trim: -0.35,
    lightning: 0,
  },
  rain: {
    cover: 1,
    base: 0.6,
    thickness: 1.4,
    density: 1.1,
    cirrus: 0,
    stratus: 0.7,
    scale: 9,
    seed: 5,
    haze: 1.4e-4,
    fog: 0,
    rain: 0.6,
    snow: 0,
    wet: 1,
    sun: 0.04,
    trim: -0.6,
    lightning: 0,
  },
  storm: {
    cover: 0.9,
    base: 0.7,
    thickness: 3.2,
    density: 1.5,
    cirrus: 0.2,
    stratus: 0.15,
    scale: 9,
    seed: 8,
    haze: 9e-5,
    fog: 0,
    rain: 1,
    snow: 0,
    wet: 1,
    sun: 0.02,
    trim: -1.1,
    lightning: 1,
  },
  fog: {
    cover: 0.25,
    base: 1.6,
    thickness: 0.6,
    density: 0.8,
    cirrus: 0.2,
    stratus: 0.3,
    scale: 7,
    seed: 1,
    haze: 6e-5,
    fog: 4.5e-3,
    rain: 0,
    snow: 0,
    wet: 0.35,
    sun: 0.85,
    trim: -0.15,
    lightning: 0,
  },
  snow: {
    cover: 1,
    base: 0.7,
    thickness: 1,
    density: 0.9,
    cirrus: 0,
    stratus: 0.9,
    scale: 9,
    seed: 2,
    haze: 1.7e-4,
    fog: 0,
    rain: 0,
    snow: 0.8,
    wet: 0.2,
    sun: 0.08,
    trim: -0.2,
    lightning: 0,
  },
}

const DROPS = 9000

export class Weather implements System {
  readonly name = 'weather'
  readonly air: Air = { ...AIR.fair }
  /** Lightning at this instant: seconds of flash left in x, and where. For thunder, see `strikes`. */
  private ctx!: Context
  private fall!: Mesh
  private material!: ShaderMaterial
  private first = true
  calm = false

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const g = new InstancedBufferGeometry()
    g.setAttribute('position', new BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0]), 3))
    g.setIndex([0, 1, 2, 0, 2, 3])
    const seeds = new Float32Array(DROPS * 4)
    for (let i = 0; i < DROPS; i++) seeds.set([hash01(i, 1), hash01(i, 2), hash01(i, 3), hash01(i, 4)], i * 4)
    g.setAttribute('aSeed', new InstancedBufferAttribute(seeds, 4))
    g.instanceCount = 0
    this.material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      uniforms: { ...globals(...SURFACE, 'uBendCenter'), uFall: { value: new Vector3(0, 0, 0) }, uSnowing: { value: 0 } },
      transparent: true,
      depthWrite: false,
    })
    this.fall = new Mesh(g, this.material)
    this.fall.frustumCulled = false
    this.fall.renderOrder = 700
    this.fall.visible = false
    ctx.engine.scene.add(this.fall)
  }

  /** Flashes near a moment: start time and a direction in degrees. The same storm always strikes at the same times. */
  strikes(ms: number): { ms: number; azimuth: number; distance: number; strength: number }[] {
    const out = []
    const k = Math.floor(ms / 1000)
    for (let s = k - 2; s <= k; s++) {
      if (hash01(s, 77) > 0.11) continue
      out.push({
        ms: s * 1000 + hash01(s, 78) * 900,
        azimuth: hash01(Math.floor(s / 40), 79) * 360 + hash01(s, 80) * 70,
        distance: 3 + hash01(s, 81) * 14,
        strength: 0.3 + hash01(s, 82),
      })
    }
    return out
  }

  update(f: Frame): void {
    const l = this.ctx.city.levers
    const goal = AIR[l.weather]
    const a = this.air
    const jump = f.still || this.first
    this.first = false
    for (const k of Object.keys(goal) as (keyof Air)[]) a[k] = jump || k === 'seed' ? goal[k] : damp(a[k], goal[k], 1.4, f.dt)
    this.ctx.engine.sky.setClouds(a)
    G.uHaze.value.set(a.haze, 1100, a.fog, 26)
    G.uFog.value.x = G.uWaterLevel.value
    G.uFog.value.z = lerp(0.13, 1, a.sun)
    // Below freezing the river is never cold enough to hold snow; roofs and lawns are.
    G.uSnow.value = smoothstep(0.1, 0.8, a.snow)
    G.uWet.value = a.wet
    const to = ((l.windFrom + 180) * Math.PI) / 180
    const e = Math.sin(to) * l.windSpeed
    const s = -Math.cos(to) * l.windSpeed
    G.uWind.value.set(e, s)
    this.ctx.engine.water.wind.set(e, s)
    this.ctx.engine.water.rain = a.rain

    const flash = this.ctx.engine.sky.uniforms.uFlash.value
    flash.w = 0
    if (a.lightning > 0.5) {
      for (const k of this.strikes(f.ms)) {
        const t = (f.ms - k.ms) / 1000
        if (t < 0 || t > 0.9) continue
        // A stroke and one or two return flickers; a slow glow for people who asked for less motion.
        const v = this.calm ? 0.35 * Math.sin((t / 0.9) * Math.PI) : Math.exp(-t * 14) + 0.7 * Math.exp(-Math.abs(t - 0.16) * 30) + 0.4 * Math.exp(-Math.abs(t - 0.31) * 26)
        const az = (k.azimuth * Math.PI) / 180
        flash.set(Math.sin(az), 0.25, -Math.cos(az), v * k.strength * lerp(60, 6, f.light.night) * a.lightning)
      }
    }

    const amount = Math.max(a.rain, a.snow)
    const g = this.fall.geometry as InstancedBufferGeometry
    g.instanceCount = Math.round(DROPS * amount * this.ctx.quality.detail)
    this.fall.visible = g.instanceCount > 0 && f.camera.position.y < 1500
    const snowing = a.snow > a.rain
    this.material.uniforms['uSnowing']!.value = snowing ? 1 : 0
    ;(this.material.uniforms['uFall']!.value as Vector3).set(e * (snowing ? 0.8 : 1), snowing ? -1.3 : -8.5, s * (snowing ? 0.8 : 1))
  }
}
