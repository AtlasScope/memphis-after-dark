/**
 * Mist on the river. On cold clear mornings the water is much warmer than the air and steams; src/city/nature.ts knows when.
 *
 * One draw call: a stack of level sheets round the viewer, thick where drifting noise says so, with upright shells for an eye
 * that stands in it. An even veil of the same mist goes into the ground fog of the atmosphere, so that a tow half a mile away
 * pales as well. After Weather, which sets that fog.
 */
import { BufferAttribute, CustomBlending, DataTexture, DoubleSide, GLSL3, InstancedBufferGeometry, LinearFilter, LinearMipmapLinearFilter, Mesh, OneFactor, OneMinusSrcAlphaFactor, PlaneGeometry, RepeatWrapping, ShaderMaterial, Vector2, Vector3, Vector4, type Ray } from 'three'
import { archAt, lightAt, programmeAt } from '../city/bridgeLights'
import { mist, MIST, type Mist as State } from '../city/nature'
import { clamp, damp, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { belongs, G, globals, SKY, type U } from '../render/globals'
import frag from '../render/shaders/mist.frag.glsl?raw'
import vert from '../render/shaders/mist.vert.glsl?raw'
import type { River } from './River'
import type { Context, Frame, Pick, System } from './World'

/** Level sheets, upright shells, and how much wider each next shell is. */
const PARTS = { low: [0, 0, 2], medium: [7, 8, 1.6], high: [11, 14, 1.32], ultra: [14, 18, 1.25] } as const
/** Radius of the innermost shell, meters. */
const NEAREST = 9
/** Meters from the viewer to where it ends. */
const REACH = 4800
/** Extinction in the thickest parts, 1/m. */
const THICK = 0.06
/** How far the highest tongues reach above the banks. */
const TONGUES = 1.45
/** Meters covered by one turn of each pattern, as in mist.frag.glsl, and how fast each drifts compared with the wind. */
const PATTERNS = [
  [1130, 0.3],
  [190, 0.38],
  [53, 0.5],
] as const
const SIDE = 128
/** Side of the scatter of numbers that repeats in the fourth channel. */
const SCATTER = 32
/** Light of the M Bridge on thick mist right below it, kcd/m2 with the diodes full on, and how far it reaches, meters. */
const SHOW = 0.0013
const SHOW_REACH = 42

/**
 * Every number from 0 to 1 once, each next one put where the ones before it are farthest away: neighbors always differ, and
 * what is left to chance by it looks like fine grain without clumps or lines.
 */
function scatter(side: number): Float32Array {
  const energy = Float32Array.from({ length: side * side }, (_, i) => hash01(i, 5, 311) * 1e-3)
  const out = new Float32Array(side * side).fill(-1)
  for (let n = 0; n < out.length; n++) {
    let best = -1
    for (let i = 0; i < out.length; i++) if (out[i]! < 0 && (best < 0 || energy[i]! < energy[best]!)) best = i
    out[best] = (n + 0.5) / out.length
    const x = best % side
    const y = (best - x) / side
    for (let dy = -6; dy <= 6; dy++) for (let dx = -6; dx <= 6; dx++) energy[((y + dy + side) % side) * side + ((x + dx + side) % side)]! += Math.exp((dx * dx + dy * dy) / -4.5)
  }
  return out
}

/** Noise that repeats: broad banks, billows and wisps. Worked out a few rows at a time. */
class Banks {
  readonly data = new Uint8Array(SIDE * SIDE * 4)
  readonly texture = new DataTexture(this.data, SIDE, SIDE)
  private row = 0
  private grain = scatter(SCATTER)

  constructor() {
    const t = this.texture
    t.wrapS = t.wrapT = RepeatWrapping
    t.magFilter = LinearFilter
    t.minFilter = LinearMipmapLinearFilter
    t.generateMipmaps = true
    t.anisotropy = 8
  }

  get ready(): boolean {
    return this.row >= SIDE
  }

  step(rows: number): void {
    for (; rows > 0 && this.row < SIDE; rows--, this.row++) {
      const y = this.row / SIDE
      for (let i = 0; i < SIDE; i++) {
        const x = i / SIDE
        let broad = 0
        let billow = 0
        let wisp = 0
        for (let k = 0, w = 0.5; k < 5; k++, w *= 0.5) {
          broad += w * noise(x, y, 4 << k, 4 << k, k)
          billow += w * Math.abs(2 * noise(x, y, 5 << k, 5 << k, 11 + k) - 1)
          wisp += w * noise(x, y, 5 << k, 9 << k, 23 + k)
        }
        const at = (this.row * SIDE + i) * 4
        this.data[at] = 255 * clamp((broad - 0.25) / 0.47)
        this.data[at + 1] = 255 * clamp(1 - billow * 1.75)
        this.data[at + 2] = 255 * clamp((wisp - 0.22) / 0.53)
        this.data[at + 3] = 255 * this.grain[(this.row % SCATTER) * SCATTER + (i % SCATTER)]!
      }
      if (this.row === SIDE - 1) this.texture.needsUpdate = true
    }
  }
}
/** Value noise with `a` by `b` cells to a turn. */
function noise(x: number, y: number, a: number, b: number, seed: number): number {
  const [u, v] = [x * a, y * b]
  const [i, j] = [Math.floor(u), Math.floor(v)]
  const f = smoothstep(0, 1, u - i)
  const g = smoothstep(0, 1, v - j)
  const at = (p: number, q: number) => hash01(p % a, q % b, seed + 300)
  const low = at(i, j) + (at(i + 1, j) - at(i, j)) * f
  return low + (at(i, j + 1) + (at(i + 1, j + 1) - at(i, j + 1)) * f - low) * g
}

export class Mist implements System {
  readonly name = 'mist'
  private ctx!: Context
  private mesh?: Mesh<InstancedBufferGeometry, ShaderMaterial>
  private banks?: Banks
  private parts: readonly [number, number, number] = PARTS.low
  private state: State = { much: 0, high: 0, warmer: 0, basis: 'simulated' }
  private asked = { ms: NaN, levers: '' }
  /** What is shown, eased when somebody changes the weather. */
  private much = 0
  private wind = new Vector2(NaN, NaN)
  private sheets: U<Vector4> = { value: new Vector4() }
  private shells: U<Vector4> = { value: new Vector4() }
  private river: U<Vector3> = { value: new Vector3() }
  private about: U<Vector4> = { value: new Vector4() }
  private blown: U<Vector2[]> = { value: PATTERNS.map(() => new Vector2()) }
  private along: U<Vector2> = { value: new Vector2(1, 0) }
  private spans: U<Vector3[]> = { value: Array.from({ length: 6 }, () => new Vector3()) }
  private plan = programmeAt('m', 0)

  load(ctx: Context): Promise<void> {
    this.ctx = ctx
    this.parts = PARTS[ctx.quality.tier]
    return Promise.resolve()
  }

  /** Built on the first morning that needs it. */
  private build(): Mesh<InstancedBufferGeometry, ShaderMaterial> {
    this.banks = new Banks()
    const plane = new PlaneGeometry(2, 2, 22, 22)
    const g = new InstancedBufferGeometry()
    g.setAttribute('position', plane.getAttribute('position') as BufferAttribute)
    g.setIndex(plane.getIndex())
    const mesh = new Mesh(
      g,
      new ShaderMaterial({
        name: 'mist',
        glslVersion: GLSL3,
        vertexShader: vert,
        fragmentShader: frag,
        uniforms: {
          ...globals(...SKY, 'uBendCenter', 'uPixel', 'uKeyDir', 'uKeyColor', 'tShore', 'uShore', 'tLight', 'uLightRect', 'uLightFarRect', 'uLampColor', 'uLampLevel', 'uWarmLevel'),
          ...belongs('river'),
          uSheets: this.sheets,
          uShells: this.shells,
          uRiver: this.river,
          uMist: this.about,
          uBlown: this.blown,
          uSpans: this.spans,
          uAlong: this.along,
          uBridge: { value: new Vector4(-426, 122.5, -897.87, SHOW_REACH) },
          tBanks: { value: this.banks.texture },
        },
        side: DoubleSide,
        transparent: true,
        depthWrite: false,
        blending: CustomBlending,
        blendSrc: OneFactor,
        blendDst: OneMinusSrcAlphaFactor,
      }),
    )
    mesh.frustumCulled = false
    mesh.renderOrder = 558
    this.ctx.engine.scene.add(mesh)
    return mesh
  }

  settled(): boolean {
    return !this.mesh?.visible || this.banks!.ready
  }

  update(f: Frame): void {
    const { levers } = this.ctx.city
    const key = `${levers.weather}|${levers.windSpeed}|${levers.event}`
    if (!(Math.abs(f.ms - this.asked.ms) < 10000) || key !== this.asked.levers || f.still) {
      this.asked = { ms: f.ms, levers: key }
      this.state = mist(f.ms, levers)
    }
    // When somebody turns the wind, the banks lie elsewhere: they thin out first and come back in their new places
    const wind = G.uWind.value
    const moved = !this.wind.equals(wind)
    if (moved && (f.still || this.much < 0.04)) this.wind.copy(wind)
    this.much = f.still ? this.state.much : damp(this.much, moved ? 0 : this.state.much, 0.8, f.dt)
    const { much } = this
    const [many, shells, wider] = this.parts
    // The even part of it dims whatever stands in it. Real fog, when the weather brings it, is thicker than this
    const veil = (many ? 0.0016 : 0.0032) * much * much
    if (veil > G.uHaze.value.z) {
      G.uHaze.value.z = veil
      G.uHaze.value.w = this.state.high * 0.45
    }
    const { x, y, z } = f.camera.position
    const seen = many > 0 && much > 0.03 && y < 7000 && !!G.tShore.value
    if (seen && !this.mesh) this.mesh = this.build()
    if (!this.mesh) return
    this.mesh.visible = seen
    if (!seen) return
    if (!this.banks!.ready) this.banks!.step(f.still ? SIDE : 12)

    const river = this.ctx.world?.get<River>('river')
    const level = (e: number, n: number) => river?.levelAt(e, n) ?? G.uWaterLevel.value
    const here = level(x, -z)
    this.river.value.set(here, (level(x + 2000, -z) - here) / 2000, (level(x, -z - 2000) - here) / 2000)
    const { high } = this.state
    let below = 0
    for (let k = 0; k < many; k++) if (here + ((k + 0.5) / many) ** 1.3 * high * TONGUES < y) below++
    const within = smoothstep(1.7, 1.15, (y - here) / high)
    this.sheets.value.set(many, below, high * TONGUES, REACH)
    this.shells.value.set(shells, NEAREST, wider, within)
    this.mesh.geometry.instanceCount = many + (within > 0 ? shells : 0)
    this.about.value.set(THICK * much, much, REACH, high)
    const t = (f.ms / 1000) % 864000
    const speed = this.wind.length()
    const along = this.along.value
    if (speed > 0.1) along.copy(this.wind).divideScalar(speed)
    PATTERNS.forEach(([size, share], i) => {
      // A breath of air moves it even when the vane hangs still, each layer a little differently
      const e = (this.wind.x * share + 0.15 * (i - 1)) * t
      const s = (this.wind.y * share + 0.12 * (1 - i)) * t
      if (i === 0) this.blown.value[i]!.set((e / size) % 1, (s / size) % 1)
      else this.blown.value[i]!.set((((e * along.x + s * along.y) * 0.55) / size) % 1, ((s * along.x - e * along.y) / size) % 1)
    })
    this.lit(f.ms)
  }

  /** The light show of the M Bridge falls on the mist below it. */
  private lit(ms: number): void {
    const { plan, spans } = this
    programmeAt('m', ms, this.ctx.city.levers.event, plan)
    const tint: [number, number, number] = [0, 0, 0]
    spans.value.forEach((v, i) => {
      const u = (i + 0.5) / 6
      lightAt(plan, u, archAt(u, false), tint)
      v.fromArray(tint).multiplyScalar(SHOW)
    })
  }

  pick(ray: Ray): Pick | null {
    const { much, state } = this
    if (!this.mesh?.visible || much < 0.3 || ray.direction.y > -0.002) return null
    const distance = (this.river.value.x - ray.origin.y) / ray.direction.y
    if (distance < 20 || distance > 2500) return null
    const at = ray.at(distance, new Vector3())
    if (!this.ctx.engine.wet?.(at.x, -at.z)) return null
    const degrees = Math.round(state.warmer * 1.8)
    // Boats and piers stand in front of the water, and are meant when they are pointed at
    return { title: MIST.title, detail: degrees > 8 ? `The water is ${degrees} degrees Fahrenheit warmer than the air. ${MIST.detail}` : 'Fog lies on the river, thickest where the wind does not reach it.', basis: state.basis, channel: 'river', at, distance: distance - 1 }
  }
}
