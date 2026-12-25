/** Weather over the river: cloud, haze, fog, rain, snow, wind and lightning, all set by the levers and the clock. */
import { BufferAttribute, BufferGeometry, DoubleSide, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, ShaderMaterial, Vector3 } from 'three'
import { damp, lerp, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import type { WeatherKind } from '../city/levers'
import type { CloudState } from '../render/Sky'
import { G, globals, SURFACE } from '../render/globals'
import { Bolt } from './Bolt'
import type { Context, Frame, System } from './World'
import vert from '../render/shaders/fall.vert.glsl?raw'
import frag from '../render/shaders/fall.frag.glsl?raw'
import sheetVert from '../render/shaders/sheet.vert.glsl?raw'
import sheetFrag from '../render/shaders/sheet.frag.glsl?raw'

interface Air extends CloudState {
  /** Aerosol extinction near the ground, 1/m. */
  haze: number
  /** Extra extinction in ground fog at the river, 1/m. */
  fog: number
  /** Height over which that fog thins to a third, metres. */
  deep: number
  wet: number
  /** Share of direct sun or moon that gets through. */
  sun: number
  /** Stops a photographer would hold back to keep the mood of the sky. */
  trim: number
  lightning: number
}

const DAY = 86_400_000
/** Noon in Memphis in winter, as time of day in UTC. */
const NOON = 18 * 3_600_000

const AIR: Record<WeatherKind, Air> = {
  clear: {
    cover: 0.05,
    base: 1.8,
    thickness: 0.7,
    density: 0.8,
    cirrus: 0.15,
    alto: 0.1,
    altoHeight: 4.4,
    stratus: 0.05,
    scale: 3.2,
    seed: 0,
    turmoil: 0,
    haze: 2.4e-5,
    fog: 0,
    deep: 36,
    rain: 0,
    snow: 0,
    wet: 0,
    sun: 1,
    trim: 0,
    lightning: 0,
  },
  fair: {
    cover: 0.3,
    base: 1.4,
    thickness: 1.25,
    density: 1,
    cirrus: 0.4,
    alto: 0.2,
    altoHeight: 4.4,
    stratus: 0.1,
    scale: 3.4,
    seed: 0,
    turmoil: 0,
    haze: 3.4e-5,
    fog: 0,
    deep: 36,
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
    alto: 0,
    altoHeight: 4.4,
    stratus: 0.85,
    scale: 9,
    seed: 3,
    turmoil: 0.12,
    haze: 6e-5,
    fog: 0,
    deep: 36,
    rain: 0,
    snow: 0,
    wet: 0.1,
    sun: 0.1,
    trim: -0.95,
    lightning: 0,
  },
  rain: {
    cover: 1,
    base: 0.6,
    thickness: 1.4,
    density: 1.1,
    cirrus: 0,
    alto: 0,
    altoHeight: 4.4,
    stratus: 0.7,
    scale: 9,
    seed: 5,
    turmoil: 0.4,
    haze: 1.4e-4,
    fog: 0,
    deep: 36,
    rain: 0.6,
    snow: 0,
    wet: 1,
    sun: 0.04,
    trim: -0.85,
    lightning: 0,
  },
  storm: {
    cover: 0.97,
    base: 0.55,
    thickness: 3.4,
    density: 1.3,
    cirrus: 0.2,
    alto: 0,
    altoHeight: 4.4,
    stratus: 0.15,
    scale: 9,
    seed: 8,
    turmoil: 1,
    haze: 9e-5,
    fog: 0,
    deep: 36,
    rain: 1,
    snow: 0,
    wet: 1,
    sun: 0.02,
    trim: -1.1,
    lightning: 1,
  },
  fog: {
    cover: 0.15,
    base: 1.6,
    thickness: 0.6,
    density: 0.8,
    cirrus: 0.2,
    alto: 0.12,
    altoHeight: 4.4,
    stratus: 0.3,
    scale: 7,
    seed: 1,
    turmoil: 0,
    haze: 6e-5,
    // One sees 500 m on the river and 1 km on Main Street; the tops of the towers stand clear of it.
    fog: 8e-3,
    deep: 36,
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
    alto: 0,
    altoHeight: 4.4,
    stratus: 0.9,
    scale: 9,
    seed: 2,
    turmoil: 0.25,
    haze: 1.7e-4,
    fog: 0,
    deep: 36,
    rain: 0,
    snow: 0.8,
    wet: 0.2,
    sun: 0.08,
    trim: -0.2,
    lightning: 0,
  },
}

/** The sun's own time in Memphis, near enough. */
const solarHour = (ms: number) => (((ms / 3_600_000 - 6) % 24) + 24) % 24

/**
 * Haze on a dry day of each month, 1e-5 a metre. Estimated from the fine dust measured in Shelby County in 2024 and 2025 (EPA);
 * the course over the day follows the visibility sensor at the airport.
 */
const HAZE = [3.4, 3.8, 3.6, 3.6, 3.6, 4.3, 5, 4.5, 4.7, 4, 4.1, 3.6]

/** How much hazier the air is than on an average winter day: thickest at dawn, clearest in the afternoon, more of both in summer. */
export function haziness(ms: number): number {
  const month = (((((ms / DAY) % 365.25) + 365.25) % 365.25) / 365.25) * 12 - 0.5
  const m = Math.floor(month)
  const at = (k: number) => HAZE[(k + 12) % 12]!
  const mean = lerp(at(m), at(m + 1), month - m)
  return (mean / 3.4) * (1 + 0.018 * (mean - 0.2) * Math.cos(((solarHour(ms) - 5.5) / 12) * Math.PI))
}

/**
 * Fair-weather cumulus lives on warm ground: it appears late in the morning, heaps up until about two, and sinks back
 * into nothing at sunset. Summer has most of it, winter little. Returns 0..1 of what the setting asks for.
 */
export function cumulus(ms: number): number {
  const hour = solarHour(ms)
  const season = ((((ms / DAY) % 365.25) - 172) / 365.25) * 2 * Math.PI
  const tilt = 0.409 * Math.cos(season)
  const half = (Math.acos(-Math.tan(0.6134) * Math.tan(tilt)) * 12) / Math.PI // hours from noon to sunset
  const up = smoothstep(12 - half * 0.55, 13, hour)
  const down = smoothstep(12 + half * 0.5, 12 + half, hour)
  return up * (1 - down) * lerp(0.5, 1, 0.5 + 0.5 * Math.cos(season))
}

export interface Strike {
  seed: number
  ms: number
  azimuth: number
  distance: number
  strength: number
  ground: boolean
}

const DROPS = 9000

export class Weather implements System {
  readonly name = 'weather'
  readonly air: Air = { ...AIR.fair }
  private ctx!: Context
  private fall!: Mesh
  private material!: ShaderMaterial
  /** Rain too far away to draw drop by drop. */
  private sheets!: Mesh
  private readonly bolt = new Bolt()
  private first = true
  /** For people who asked for less motion: a slow glow instead of flashes. */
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
      uniforms: { ...globals(...SURFACE, 'uBendCenter'), uFall: { value: new Vector3(0, 0, 0) }, uSnowing: { value: 0 }, uFloor: { value: 0 } },
      transparent: true,
      depthWrite: false,
    })
    this.fall = new Mesh(g, this.material)
    this.fall.frustumCulled = false
    this.fall.renderOrder = 700
    this.fall.visible = false
    this.sheets = new Mesh(
      cylinders([14, 32, 75]),
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: sheetVert,
        fragmentShader: sheetFrag,
        uniforms: { ...globals(...SURFACE, 'uBendCenter'), uFall: this.material.uniforms['uFall']!, uFloor: this.material.uniforms['uFloor']!, uRain: { value: 0 } },
        transparent: true,
        depthWrite: false,
        side: DoubleSide,
      }),
    )
    this.sheets.frustumCulled = false
    this.sheets.renderOrder = 699
    this.sheets.visible = false
    ctx.engine.scene.add(this.fall, this.sheets, this.bolt.mesh)
  }

  /**
   * Flashes near a moment: start time, direction in degrees and distance in km from downtown, and whether one can see
   * the bolt or only the cloud lighting up. The same storm always strikes at the same times.
   */
  strikes(ms: number): Strike[] {
    const out = []
    const k = Math.floor(ms / 1000)
    for (let s = k - 2; s <= k; s++) {
      if (hash01(s, 77) > 0.11) continue
      out.push({
        seed: s % 2 ** 31,
        ms: s * 1000 + hash01(s, 78) * 900,
        azimuth: hash01(Math.floor(s / 40), 79) * 360 + hash01(s, 80) * 70,
        distance: 3 + hash01(s, 81) ** 1.4 * 14,
        strength: 0.3 + hash01(s, 82),
        ground: hash01(s, 83) < 0.45,
      })
    }
    return out
  }

  private lightning(f: Frame): void {
    const flash = this.ctx.engine.sky.uniforms.uFlash.value
    const stroke = G.uStroke.value
    flash.w = 0
    stroke.w = 0
    this.bolt.hide()
    if (this.air.lightning <= 0.5) return
    const { night } = f.light
    for (const k of this.strikes(f.ms)) {
      const t = (f.ms - k.ms) / 1000
      if (t < 0 || t > 0.9) continue
      // A stroke and one or two return flickers.
      const v = this.calm ? 0.35 * Math.sin((t / 0.9) * Math.PI) : Math.exp(-t * 14) + 0.7 * Math.exp(-Math.abs(t - 0.16) * 30) + 0.4 * Math.exp(-Math.abs(t - 0.31) * 26)
      const az = (k.azimuth * Math.PI) / 180
      const x = Math.sin(az) * k.distance * 1000
      const z = -Math.cos(az) * k.distance * 1000
      const to = this.to.set(x, this.air.base * 700, z).sub(f.camera.position)
      const km = Math.max(1.5, to.length() / 1000)
      to.normalize()
      flash.set(to.x, 0.16, to.z, 0).normalize()
      flash.w = v * k.strength * lerp(0.3, 1.9, night) * Math.min(1.4, 6 / km)
      stroke.set(to.x, to.y, to.z, 0.05 * v * k.strength * Math.min(2, (5 / km) ** 2))
      if (k.ground && !this.calm) this.bolt.show(k.seed, x, z, this.air.base * 1000, v * k.strength * lerp(5, 16, night))
    }
  }
  private readonly to = new Vector3()

  /**
   * Where the wind has carried the clouds since noon, so that any moment shows the same sky again. A thousand metres up
   * it blows harder than in the street and a little further to the right; the ice clouds ride the westerlies.
   */
  private drift(ms: number, from: number, speed: number): void {
    const seconds = ((ms - NOON) % DAY) / 1000
    const low = ((from + 25 + 180) * Math.PI) / 180
    const far = (-(3.5 + 1.7 * speed) * seconds) / 1000
    const high = ((262 + 180) * Math.PI) / 180
    const further = (-27 * seconds) / 1000
    this.ctx.engine.sky.uniforms.uDrift.value.set(Math.sin(low) * far, -Math.cos(low) * far, Math.sin(high) * further, -Math.cos(high) * further)
  }

  update(f: Frame): void {
    const l = this.ctx.city.levers
    const goal = AIR[l.weather]
    const a = this.air
    const jump = f.still || this.first
    this.first = false
    for (const k of Object.keys(goal) as (keyof Air)[]) a[k] = jump || k === 'seed' ? goal[k] : damp(a[k], goal[k], 1.4, f.dt)
    const heaps = l.weather === 'fair' || l.weather === 'clear' ? cumulus(f.ms) : 1
    this.ctx.engine.sky.setClouds(heaps === 1 ? a : { ...a, cover: a.cover * heaps, thickness: a.thickness * (0.45 + 0.55 * heaps) })
    G.uHaze.value.set(a.haze * lerp(haziness(f.ms), 1, Math.min(1, 2 * (a.rain + a.snow))), 1100, a.fog, a.deep)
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
    this.drift(f.ms, l.windFrom, l.windSpeed)
    this.ctx.engine.water.rain = a.rain

    this.lightning(f)

    const amount = Math.max(a.rain, a.snow)
    const g = this.fall.geometry as InstancedBufferGeometry
    g.instanceCount = Math.round(DROPS * amount * this.ctx.quality.detail)
    this.fall.visible = g.instanceCount > 0 && f.camera.position.y < 1500
    const snowing = a.snow > a.rain
    this.sheets.visible = this.fall.visible && !snowing
    ;(this.sheets.material as ShaderMaterial).uniforms['uRain']!.value = a.rain
    this.material.uniforms['uSnowing']!.value = snowing ? 1 : 0
    if (this.fall.visible) this.material.uniforms['uFloor']!.value = this.ctx.engine.ground?.(f.camera.position.x, -f.camera.position.z) ?? 0
    ;(this.material.uniforms['uFall']!.value as Vector3).set(e * (snowing ? 0.8 : 1), snowing ? -1.3 : -8.5, s * (snowing ? 0.8 : 1))
  }
}

/** Open cylinders around the origin, farthest first; `uv.x` holds the radius, positions a unit circle and metres up. */
function cylinders(radii: number[]): BufferGeometry {
  const SIDES = 48
  const at: number[] = []
  const uv: number[] = []
  const index: number[] = []
  for (const r of [...radii].sort((a, b) => b - a)) {
    const first = at.length / 3
    for (let i = 0; i <= SIDES; i++) {
      const t = (i / SIDES) * Math.PI * 2
      for (const y of [-1.9, 1.9]) {
        at.push(Math.sin(t), y * r, Math.cos(t))
        uv.push(r, 0)
      }
      if (i < SIDES) index.push(first + i * 2, first + i * 2 + 1, first + i * 2 + 2, first + i * 2 + 2, first + i * 2 + 1, first + i * 2 + 3)
    }
  }
  const g = new BufferGeometry()
  g.setAttribute('position', new BufferAttribute(new Float32Array(at), 3))
  g.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2))
  g.setIndex(index)
  return g
}
