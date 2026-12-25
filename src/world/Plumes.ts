/**
 * Steam over wet cooling towers and the shimmer of hot air over running stacks: at Colossus, the two power stations of the
 * Tennessee Valley Authority beside it, the refinery and the steel mill.
 *
 * Whether there is steam at all follows from the temperature and humidity of the hour (src/city/colossus.ts), its height from
 * the wind and the heat it carries. Both are drawn as pure functions of scene time. Any list of sources will do: see `Plume`.
 */
import {
  BackSide,
  BufferAttribute,
  CustomBlending,
  Data3DTexture,
  DstColorFactor,
  DynamicDrawUsage,
  FrontSide,
  GLSL3,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  OneFactor,
  OneMinusSrcAlphaFactor,
  RedFormat,
  RepeatWrapping,
  ShaderMaterial,
  UnsignedByteType,
  Vector2,
  ZeroFactor,
} from 'three'
import { droplets, fogBetween, humidity, standing, turbinesAtWork } from '../city/colossus'
import { plantMW, temperatureC, temperatureIsMeasured } from '../city/power'
import { clamp, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { belongs, COMMON, G, globals, SKY, type U } from '../render/globals'
import { Billows } from './colossus/billows'
import { ageAt, radiusAt, rise, type Bank, type Rise } from './colossus/plumeShape'
import type { Context, Frame, System } from './World'
import plumeShape from '../render/shaders/plume.shape.glsl?raw'
import plumeVert from '../render/shaders/plume.vert.glsl?raw'
import plumeFrag from '../render/shaders/plume.frag.glsl?raw'
import shimmerVert from '../render/shaders/shimmer.vert.glsl?raw'
import shimmerFrag from '../render/shaders/shimmer.frag.glsl?raw'

/** Whose work a source follows. */
export type Load = 'always' | 'colossus1' | 'temporary' | 'permanent' | 'allen' | 'southaven'

/** A bank of openings that blows warm air upwards. */
export interface Plume extends Bank {
  id: string
  /** East, height of the openings, north, in scene metres. */
  at: readonly [number, number, number]
  /** Direction of the long side of the bank, degrees clockwise from north. */
  heading: number
  load: Load
  /** Group in src/city/colossus.ts with which it comes and goes. */
  phase?: string
  /** Degrees Celsius at the opening on a day of 0 degrees; it rises by a fifth of a degree with each degree outside. */
  warm: number
  /** Pressure of water vapour in hPa for a chimney; a cooling tower gives off air that can hold no more. */
  vapour?: number
  /** Colder than this it is run dry, so that nothing freezes. */
  dryBelow?: number
  /** Light on the ground around it at night, lux. */
  lux?: number
}

/** A stack or exhaust with hot air above it. */
export interface Heat {
  at: readonly [number, number, number]
  radius: number
  speed: number
  celsius: number
  load: Load
  phase?: string
  /** 0 to 1: how much of the plant must run for this one to run. */
  rank: number
}

export interface PlumeFile {
  steam: Plume[]
  heat: Heat[]
}

/** Metres from the camera to a plume beyond which it is left out. */
const REACH = 16000
const RINGS = 13
/** Some parts of a plume reach this much higher than it does on average. */
const OVER = 1.25
const AROUND = 14
/** Extinction per metre for each gram of droplets in a cubic metre: 3/2 of the water over their radius, about six micrometres. */
const THICK = 0.25

interface Live extends Rise {
  p: Plume
  /** Extinction per metre where the mixture holds most water, and the shares of tower air at which it holds most and none. */
  sigma: number
  most: number
  none: number
  size: number
  pace: number
  far: number
  seed: number
}

function sleeve(): InstancedBufferGeometry {
  const pos: number[] = []
  const index: number[] = []
  for (let j = 0; j <= RINGS; j++) for (let i = 0; i < AROUND; i++) pos.push(i / AROUND, j / RINGS, 1)
  const low = pos.length / 3
  pos.push(0, 0, 0, 0, 1, 0)
  for (let i = 0; i < AROUND; i++) {
    const k = (i + 1) % AROUND
    for (let j = 0; j < RINGS; j++) {
      const a = j * AROUND + i
      const b = j * AROUND + k
      index.push(a, a + AROUND, b, b, a + AROUND, b + AROUND)
    }
    index.push(low, i, k, low + 1, RINGS * AROUND + k, RINGS * AROUND + i)
  }
  const g = new InstancedBufferGeometry()
  g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 3))
  g.setIndex(index)
  return g
}

function rows(g: InstancedBufferGeometry, names: readonly string[], n: number): InstancedBufferAttribute[] {
  return names.map((name) => {
    const a = new InstancedBufferAttribute(new Float32Array(n * 4), 4)
    a.setUsage(DynamicDrawUsage)
    g.setAttribute(name, a)
    return a
  })
}

function send(g: InstancedBufferGeometry, list: readonly InstancedBufferAttribute[], n: number): void {
  g.instanceCount = n
  for (const a of list) {
    a.clearUpdateRanges()
    a.addUpdateRange(0, n * 4)
    a.needsUpdate = true
  }
}

export class Plumes implements System {
  readonly name = 'plumes'
  private ctx!: Context
  private steam: Plume[] = []
  private heat: Heat[] = []
  private live: Live[] = []
  private hot: { h: Heat; share: number }[] = []
  private noise = new Billows()
  private texture: Data3DTexture
  private hull?: { mesh: Mesh; inside: Mesh; g: InstancedBufferGeometry; rows: InstancedBufferAttribute[] }
  private strips?: { mesh: Mesh; g: InstancedBufferGeometry; rows: InstancedBufferAttribute[] }
  private drift = { value: new Vector2() }
  private calm = { value: 0 }
  private beat = { value: 0 }
  private minute = NaN
  /** Whether anything in reach needs the noise, which is worked out only then. */
  private asked = false
  private known = false
  private version = -1
  private wind = -1

  constructor(private url = 'colossus/plumes.json') {
    const n = this.noise.size
    this.texture = new Data3DTexture(this.noise.data, n, n, n)
    Object.assign(this.texture, { format: RedFormat, type: UnsignedByteType, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, wrapS: RepeatWrapping, wrapT: RepeatWrapping, wrapR: RepeatWrapping, generateMipmaps: true })
  }

  load(ctx: Context): Promise<void> {
    this.ctx = ctx
    ctx.loader.add(this.url, 5, async (r) => {
      const f = (await r.json()) as PlumeFile
      this.add(f.steam, f.heat)
    })
    return Promise.resolve()
  }

  /** More sources, from anywhere. */
  add(steam: readonly Plume[], heat: readonly Heat[] = []): void {
    this.steam.push(...steam)
    this.heat.push(...heat)
    this.minute = NaN
    this.build()
  }

  settled(): boolean {
    return this.noise.ready || !this.asked
  }

  private build(): void {
    const { scene } = this.ctx.engine
    if (this.hull) for (const m of [this.hull.mesh, this.hull.inside]) m.removeFromParent()
    this.strips?.mesh.removeFromParent()
    this.hull?.g.dispose()
    this.strips?.g.dispose()
    const steps = Math.round(14 + 22 * Math.min(this.ctx.quality.detail, 1.1))
    const g = sleeve()
    const list = rows(g, ['aAt', 'aGrid', 'aFlow', 'aMore', 'aLook', 'aMix'], Math.max(1, this.steam.length))
    g.instanceCount = 0
    const make = (inside: number) => {
      const uniforms: Record<string, U<unknown>> = {
        ...globals(...SKY, 'uBendCenter', 'uKeyDir', 'uKeyColor', 'uCloudShadow', 'uLampOn', 'uClipY', 'uStroke', 'uPixel', 'tLight', 'uLightRect', 'uLightFarRect', 'uLampColor', 'uLampLevel', 'uWarmLevel'),
        ...belongs('power'),
        tBillow: { value: this.texture },
        uDrift: this.drift,
        uCalm: this.calm,
        uInside: { value: inside },
      }
      const m = new Mesh(
        g,
        new ShaderMaterial({
          glslVersion: GLSL3,
          vertexShader: plumeShape + plumeVert,
          fragmentShader: plumeShape + plumeFrag,
          defines: { STEPS: steps },
          uniforms,
          side: inside ? BackSide : FrontSide,
          transparent: true,
          depthTest: !inside,
          depthWrite: false,
          premultipliedAlpha: true,
          blending: CustomBlending,
          blendSrc: OneFactor,
          blendDst: OneMinusSrcAlphaFactor,
        }),
      )
      m.name = inside ? 'plumes.inside' : 'plumes'
      m.frustumCulled = false
      m.renderOrder = 550
      m.visible = false
      scene.add(m)
      return m
    }
    this.hull = { g, rows: list, mesh: make(0), inside: make(1) }

    const s = new InstancedBufferGeometry()
    s.setAttribute('position', new BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0]), 3))
    s.setIndex([0, 1, 2, 0, 2, 3])
    s.instanceCount = 0
    const mesh = new Mesh(
      s,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: shimmerVert,
        fragmentShader: shimmerFrag,
        uniforms: { ...globals(...COMMON, 'uBendCenter'), tBillow: { value: this.texture }, uDrift: this.drift, uCalm: this.calm, uBeat: this.beat },
        transparent: true,
        depthWrite: false,
        side: 2,
        blending: CustomBlending,
        blendSrc: DstColorFactor,
        blendDst: ZeroFactor,
      }),
    )
    mesh.name = 'plumes.shimmer'
    mesh.frustumCulled = false
    mesh.renderOrder = 556
    mesh.visible = false
    scene.add(mesh)
    this.strips = { mesh, g: s, rows: rows(s, ['aAt', 'aFlow'], Math.max(1, this.heat.length)) }
  }

  /** Share of full work of every kind of plant. */
  private loads(ms: number): Record<Load, number> {
    const { levers } = this.ctx.city
    const work = turbinesAtWork(ms, levers)
    const tva = plantMW(ms, levers)
    return { always: 1, colossus1: work.one, temporary: work.two, permanent: work.permanent, allen: tva.allen / 1100, southaven: tva.southaven / 900 }
  }

  /** What changes slowly: weather, load, wind. */
  private weather(ms: number, wind: number): void {
    const { levers } = this.ctx.city
    const celsius = temperatureC(ms, levers)
    const damp = humidity(ms, levers)
    const loads = this.loads(ms)
    this.live = []
    for (const p of this.steam) {
      const share = loads[p.load] * (p.phase ? standing(p.phase, ms) : 1)
      if (share < 0.03 || celsius < (p.dryBelow ?? -99)) continue
      const warm = p.warm + 0.2 * celsius
      const fog = fogBetween(celsius, damp, warm, p.vapour)
      if (!fog || fog[1] < 1) continue
      const last = Math.min(fog[1], 26)
      const r = rise(p, warm, celsius, wind, fog[0], last)
      if (r.end < p.radius * 0.6) continue
      const size = clamp(p.radius * 3.2 + r.end * 0.22, 6, 70)
      const water = droplets(celsius, damp, warm, p.vapour)
      this.live.push({
        p,
        ...r,
        sigma: THICK * water.most * smoothstep(1, 2.2, fog[1]) * smoothstep(0.02, 0.35, share),
        most: water.at,
        none: Math.min(1 / (1 + last), water.at - 0.02),
        size,
        pace: wind + 0.45 * p.speed,
        far: 0,
        seed: hash01(p.id.length + 1, Math.round(Math.abs(p.at[0])), Math.round(Math.abs(p.at[2]))),
      })
    }
    this.hot = this.heat.map((h) => ({ h, share: h.rank < loads[h.load] && (!h.phase || standing(h.phase, ms) > h.rank) ? 1 : 0 })).filter((x) => x.share > 0)
  }

  update(frame: Frame): void {
    if (!this.hull || !this.strips) return
    // Fifty metres up the wind blows a third stronger than at the ground
    this.drift.value.copy(G.uWind.value).multiplyScalar(1.3)
    const wind = this.drift.value.length()
    const minute = Math.floor(frame.ms / 60000)
    // The table of recorded temperatures arrives some time after this file is loaded
    const known = temperatureIsMeasured(frame.ms)
    if (minute !== this.minute || known !== this.known || this.version !== this.ctx.city.version || Math.abs(wind - this.wind) > 0.05) {
      this.minute = minute
      this.known = known
      this.version = this.ctx.city.version
      this.wind = wind
      this.weather(frame.ms, wind)
    }
    const eye = frame.camera.position
    const seconds = frame.ms / 1000
    // When a day passes in minutes the eye sees the mean of all billows, not a flicker
    this.calm.value = clamp((Math.abs(frame.rate) - 8) / 90)
    this.beat.value = seconds % 4000

    for (const l of this.live) l.far = Math.hypot(eye.x - l.p.at[0], eye.y - l.p.at[1], eye.z + l.p.at[2])
    const seen = this.live.filter((l) => l.far < REACH && l.end > l.far * frame.pixel * 1.5)
    if (seen.length && !this.noise.ready) {
      this.noise.step(frame.still ? this.noise.size : 3)
      if (this.noise.ready) this.texture.needsUpdate = true
    }
    const drawn = this.noise.ready ? seen.sort((a, b) => b.far - a.far) : []
    const { hull } = this
    const [at, grid, flow, more, look, mix] = hull.rows as [InstancedBufferAttribute, InstancedBufferAttribute, InstancedBufferAttribute, InstancedBufferAttribute, InstancedBufferAttribute, InstancedBufferAttribute]
    let within = false
    drawn.forEach((l, i) => {
      const { p } = l
      const inside = this.holds(l, eye.x, eye.y, eye.z)
      within ||= inside
      at.setXYZW(i, p.at[0], p.at[1], -p.at[2], p.radius)
      grid.setXYZW(i, p.count[0], p.count[1], p.gap[0], p.gap[1])
      flow.setXYZW(i, (p.heading / 180) * Math.PI, p.speed, l.lift, l.end * OVER)
      const periods = (seconds * l.pace) / l.size
      more.setXYZW(i, periods % 1, (periods * 2.7) % 1, l.sigma, l.size)
      look.setXYZW(i, (p.lux ?? 0) / 1000, l.start, l.seed, (inside ? 1 : 0) + ((periods * 0.27) % 1) * 0.999)
      mix.setXYZW(i, l.none, l.most, l.mixed, l.power)
    })
    send(hull.g, hull.rows, drawn.length)
    hull.mesh.visible = drawn.length > 0
    hull.inside.visible = within

    const { strips } = this
    const [top, heat] = strips.rows as [InstancedBufferAttribute, InstancedBufferAttribute]
    let n = 0
    for (const { h, share } of this.hot) {
      const x = eye.x - h.at[0]
      const z = eye.z + h.at[2]
      const reach = 620 * Math.sqrt(h.radius)
      if (x * x + z * z > reach * reach) continue
      top.setXYZW(n, h.at[0], h.at[1], -h.at[2], h.radius)
      heat.setXYZW(n, h.speed, h.celsius, h.rank, share)
      n++
    }
    if (n && !this.noise.ready) this.noise.step(frame.still ? this.noise.size : 3)
    if (n && this.noise.ready && this.texture.version === 0) this.texture.needsUpdate = true
    this.asked = n > 0 || seen.length > 0
    send(strips.g, strips.rows, n)
    strips.mesh.visible = n > 0 && this.noise.ready
  }

  /** Whether a place lies inside the sleeve that is drawn. */
  private holds(l: Live, x: number, y: number, z: number): boolean {
    const { p } = l
    const h = y - p.at[1]
    if (h < -3 || h > l.end * OVER + 3) return false
    const age = ageAt(l, h)
    const r = radiusAt(p.radius, clamp(h, 0, l.end * OVER)) * 1.6 + 3
    const dx = x - p.at[0] - this.drift.value.x * age
    const dz = z + p.at[2] - this.drift.value.y * age
    const a = (p.heading / 180) * Math.PI
    const u = Math.abs(dx * Math.sin(a) - dz * Math.cos(a)) - ((p.count[0] - 1) * p.gap[0]) / 2
    const v = Math.abs(dx * Math.cos(a) + dz * Math.sin(a)) - ((p.count[1] - 1) * p.gap[1]) / 2
    return Math.max(u, v) < r * 2.5
  }
}
