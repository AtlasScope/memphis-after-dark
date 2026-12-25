/**
 * The two container yards: BNSF on Lamar Avenue with its eight electric cranes, and the one of Canadian National and CSX south
 * of President's Island. Every box stands where the aerial picture of June 2025 shows it; the cranes move a few of them.
 */
import { Vector3 } from 'three'
import type { Ray } from 'three'
import { craneAt, type Lift } from '../../city/port'
import type { Levers } from '../../city/levers'
import { lerp, saturate, smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import type { U } from '../../render/globals'
import { TINT, WITH_LAMPS, type LightField } from '../../render/Lights'
import type { MeshData } from '../../workers/meshes.decode'
import { SolidInstances } from '../Solid'
import type { Context, Pick } from '../World'
import type { SitesFile, YardEntry } from './sites'

const TALL = 2.9
const RIDE = 1.2
/** Metres within which boxes and chassis are drawn with all their parts, and the last at which there are any. */
const NEAR = 260
const NEAR_CHASSIS = 130
const FAR_CHASSIS = 1300
const FAR = 5200
/** Underside of the machine house on the trolley, where the ropes end. */
const DECK = 23.2
const EASE = 2.5

const MODELS = ['box.40', 'box.53', 'box.40.far', 'box.53.far', 'chassis.40', 'chassis.53', 'chassis.far', 'crane.big', 'crane.small', 'crane.trolley', 'crane.spreader', 'crane.ropes'] as const
type Model = (typeof MODELS)[number]

type Rgb = readonly [number, number, number]
type Place = [x: number, y: number, z: number]

/** Boxes of one yard: place and heading of the lowest one of each stack. */
class Yard {
  readonly n: number
  readonly at: Float64Array
  readonly bare: Float64Array

  constructor(readonly entry: YardEntry) {
    const [e, n] = entry.mid
    const read = (rows: readonly number[], each: number) => {
      const out = new Float64Array((rows.length / each) * 7)
      for (let i = 0, o = 0; i < rows.length; i += each, o += 7) {
        out[o] = e + rows[i]! / 10
        out[o + 1] = rows[i + 2]! / 100
        out[o + 2] = -(n + rows[i + 1]! / 10)
        out[o + 3] = (rows[i + 3]! / 1800) * Math.PI
        out[o + 4] = rows[i + 4]!
        out[o + 5] = rows[i + 5]!
        out[o + 6] = each > 6 ? rows[i + 6]! : -1
      }
      return out
    }
    this.at = read(entry.boxes, 7)
    this.bare = read(entry.chassis, 6)
    this.n = this.at.length / 7
  }

  /** Most boxes there can be of each length. */
  count(long: number): number {
    let n = 0
    for (let i = 0; i < this.at.length; i += 7) if (this.at[i + 4] === long) n += Math.max(1, this.at[i + 6]!)
    return n
  }

  distance(eye: Vector3): number {
    const [e, n] = this.entry.mid
    return Math.max(0, Math.hypot(eye.x - e, eye.z + n, Math.max(0, eye.y - 40)) - this.entry.radius)
  }
}

export class Yards {
  private yards: Yard[]
  private set = new Map<Model, SolidInstances>()
  private fade: U<number> = { value: 0 }
  private now: Yard | null = null
  private eye = new Vector3(1e9, 0, 0)
  private stamp = NaN
  private lifts: Lift[] = []
  /** Where the boxes that the cranes handle are, by index in the yard's list. */
  private moved = new Map<number, Place>()
  private was: { lifts: Lift[]; moved: Map<number, Place> } | null = null
  private age = EASE
  private version = -1
  /** Whether lamps on the cranes have to be placed again. */
  fresh = false

  constructor(private f: SitesFile) {
    this.yards = f.yards.map((y) => new Yard(y))
  }

  /** Metres from the camera to the edge of the nearest yard. */
  distance(eye: Vector3): number {
    return Math.min(...this.yards.map((y) => y.distance(eye)))
  }

  get ready(): boolean {
    return this.set.size > 0
  }

  build(kit: ReadonlyMap<string, MeshData>, ctx: Context): void {
    const most = (f: (y: Yard) => number) => Math.max(...this.yards.map(f)) + 4
    const size: Record<Model, number> = {
      'box.40': 500,
      'box.53': 500,
      'box.40.far': most((y) => y.count(0)),
      'box.53.far': most((y) => y.count(1)),
      'chassis.40': 260,
      'chassis.53': 260,
      'chassis.far': most((y) => y.bare.length / 7 + y.n),
      'crane.big': 5,
      'crane.small': 3,
      'crane.trolley': 8,
      'crane.spreader': 8,
      'crane.ropes': 90,
    }
    const plain = ctx.quality.tier === 'low'
    for (const name of MODELS) {
      const far = name.endsWith('.far')
      // A box far away is still a box: only the smallest things throw no shadow of their own.
      const shadow = name !== 'crane.ropes' && !(far && plain) && name !== 'chassis.far'
      const s = new SolidInstances(kit.get(name)!, size[name], ctx, { shadow, channel: 'rail', fade: far || name.startsWith('crane') ? this.fade : undefined })
      s.mesh.name = `industry.${name}`
      s.mesh.visible = false
      ctx.engine.scene.add(s.mesh)
      this.set.set(name, s)
    }
  }

  /** From metres along the tracks and across them on Lamar Avenue to the scene. */
  private spot(t: number, s: number): readonly [x: number, z: number] {
    const { at, heading } = this.f.crane
    const [c, d] = [Math.cos(heading), Math.sin(heading)]
    return [at[0] + d * t + c * s, -(at[1] + c * t - d * s)]
  }

  update(eye: Vector3, detail: number, ms: number, dt: number, levers: Readonly<Levers>, version: number, still: boolean): void {
    if (!this.ready) return
    const near = this.yards.reduce((a, b) => (b.distance(eye) < a.distance(eye) ? b : a))
    const d = near.distance(eye)
    const far = FAR * Math.min(1.2, 0.6 + detail * 0.4)
    this.fade.value = saturate((far - d) / (far * 0.15))
    if (this.fade.value <= 0) {
      if (this.now) for (const s of this.set.values()) s.mesh.visible = false
      this.now = null
      return
    }
    const cranes = near.entry.name === 'lamar'
    const power = near.entry.feeder >= levers.outage
    // Far away a crane moves less than a pixel in a quarter of a second.
    const beat = d < 1400 ? ms : Math.floor(ms / 250)
    const turned = version !== this.version
    if (turned && this.now === near && cranes && !still && this.version >= 0) {
      this.was = { lifts: this.lifts.map((l) => ({ ...l })), moved: new Map(this.moved) }
      this.age = 0
    }
    this.version = version
    if (still) this.age = EASE
    const easing = this.age < EASE
    if (easing) this.age += dt
    const later = cranes && (beat !== this.stamp || easing || turned)
    if (!later && this.now === near && eye.distanceToSquared(this.eye) < 144) return
    this.stamp = beat
    this.now = near
    this.eye.copy(eye)
    if (cranes) this.work(near, ms, levers, power)
    this.fill(near, eye, detail, cranes)
  }

  /** Where cranes and their boxes are at this moment. */
  private work(yard: Yard, ms: number, levers: Readonly<Levers>, power: boolean): void {
    const { all, heading } = this.f.crane
    this.moved.clear()
    this.lifts = all.map((c, i) => {
      const l = craneAt(c, i, ms, levers, power)
      c.jobs.forEach((j, k) => {
        const [t, s, h] = l.held === k ? [l.t, l.s, l.h] : (l.out >> k) & 1 ? [j[4], j[5], j[6]] : [j[1], j[2], j[3]]
        const [x, z] = this.spot(t, s)
        this.moved.set(j[0], [x, c.y + h - TALL, z])
      })
      return l
    })
    // After a turn of the weather or a power cut the cranes go home at once, but not in no time.
    if (this.was && this.age < EASE) {
      const p = smoothstep(0, EASE, this.age)
      this.lifts = this.lifts.map((l, i) => {
        const w = this.was!.lifts[i]!
        return { ...l, t: lerp(w.t, l.t, p), s: lerp(w.s, l.s, p), h: lerp(w.h, l.h, p) }
      })
      for (const [k, q] of this.moved) {
        const w = this.was.moved.get(k)
        if (w) this.moved.set(k, [lerp(w[0], q[0], p), lerp(w[1], q[1], p) + 4 * p * (1 - p) * (Math.abs(w[0] - q[0]) > 0.5 ? 6 : 0), lerp(w[2], q[2], p)])
      }
    } else this.was = null
    for (const n of ['crane.big', 'crane.small', 'crane.trolley', 'crane.spreader', 'crane.ropes'] as const) this.set.get(n)!.begin()
    const close = yard.distance(this.eye) < 420
    all.forEach((c, i) => {
      const l = this.lifts[i]!
      const [x, z] = this.spot(l.t, c.middle)
      const [u, w] = this.spot(l.t, l.s)
      this.set.get(`crane.${c.kind}`)!.add({ x, y: c.y, z, heading })
      this.set.get('crane.trolley')!.add({ x: u, y: c.y, z: w, heading })
      this.set.get('crane.spreader')!.add({ x: u, y: c.y + l.h, z: w, heading })
      if (close) for (let h = l.h + 1.45; h < DECK; h += 2) this.set.get('crane.ropes')!.add({ x: u, y: c.y + h, z: w, heading })
    })
    for (const n of ['crane.big', 'crane.small', 'crane.trolley', 'crane.spreader', 'crane.ropes'] as const) this.set.get(n)!.end()
    this.fresh = true
  }

  private fill(yard: Yard, eye: Vector3, detail: number, cranes: boolean): void {
    const { paints, frames } = this.f
    const kinds = MODELS.filter((n) => !n.startsWith('crane'))
    for (const n of kinds) this.set.get(n)!.begin()
    const near2 = (NEAR * detail) ** 2
    const nearC2 = (NEAR_CHASSIS * detail) ** 2
    const farC2 = (FAR_CHASSIS * detail) ** 2
    const tint: [number, number, number] = [0, 0, 0]
    const paint = (c: Rgb, seed: number) => {
      const k = 0.8 + 0.32 * seed
      for (let j = 0; j < 3; j++) tint[j] = c[j]! * k
      return tint
    }
    const chassis = (x: number, y: number, z: number, heading: number, long: number, frame: number, seed: number) => {
      const d2 = (x - eye.x) ** 2 + (y - eye.y) ** 2 + (z - eye.z) ** 2
      if (d2 > farC2) return
      this.set.get(d2 > nearC2 ? 'chassis.far' : long ? 'chassis.53' : 'chassis.40')!.add({ x, y, z, heading, tint: paint(frames[frame % frames.length]!, seed), seed, scale: d2 > nearC2 && !long ? 0.91 : 1 })
    }
    const { at, bare } = yard
    for (let i = 0, o = 0; o < at.length; i++, o += 7) {
      const heading = at[o + 3]!
      const long = at[o + 4]!
      const tiers = at[o + 6]!
      const seed = hash01(i, 23)
      const m = cranes ? this.moved.get(i) : undefined
      if (!tiers) chassis(at[o]!, at[o + 1]!, at[o + 2]!, heading, long, Math.floor(seed * 60), seed)
      for (let k = Math.max(1, tiers) - 1; k >= 0; k--) {
        const top = k === Math.max(1, tiers) - 1
        const [x, y, z] = top && m ? m : [at[o]!, at[o + 1]! + (tiers ? k * TALL : RIDE), at[o + 2]!]
        const d2 = (x - eye.x) ** 2 + (y - eye.y) ** 2 + (z - eye.z) ** 2
        const c = top ? at[o + 5]! : Math.floor(hash01(i, k, 29) * paints.length)
        // The doors point one way or the other.
        this.set.get(`box.${long ? 53 : 40}${d2 > near2 ? '.far' : ''}` as Model)!.add({ x, y, z, heading: heading + (hash01(i, k, 31) > 0.5 ? Math.PI : 0), tint: paint(paints[c]!, seed), seed })
      }
    }
    for (let i = 0, o = 0; o < bare.length; i++, o += 7) chassis(bare[o]!, bare[o + 1]!, bare[o + 2]!, bare[o + 3]!, bare[o + 4]!, bare[o + 5]!, hash01(i, 37))
    for (const n of kinds) this.set.get(n)!.end()
  }

  /** The floodlights under the girders. */
  lights(to: LightField): void {
    this.fresh = false
    if (this.now?.entry.name !== 'lamar') return
    const { all, lamps } = this.f.crane
    all.forEach((c, i) => {
      const l = this.lifts[i]
      if (!l) return
      for (const [across, up, along] of lamps[c.kind]) {
        const [x, z] = this.spot(l.t - along, c.middle + across)
        to.add({ x, y: c.y + up, z, size: 0.22, color: TINT.led, candela: 5200, dir: [0, -1, 0], cone: 0.35, spill: 0.05, power: WITH_LAMPS })
      }
    })
  }

  pick(ray: Ray): Pick | null {
    if (!this.now) return null
    let best: Pick | null = null
    const put = (distance: number, title: string, detail: string, basis: Pick['basis']) => {
      if (distance < (best?.distance ?? Infinity)) best = { title, detail, basis, channel: 'rail', at: ray.at(distance, new Vector3()), distance }
    }
    if (this.now.entry.name === 'lamar') {
      const { all, heading } = this.f.crane
      all.forEach((c, i) => {
        const l = this.lifts[i]
        if (!l) return
        const big = c.kind === 'big'
        const [x, z] = this.spot(l.t, c.middle + (big ? -1.1 : -6.6))
        const hits = [hitBox(ray, x, c.y + 21, z, heading, big ? 39.7 : 25.2, 3.6, 12)]
        for (const s of [-1, 1]) {
          const [u, w] = this.spot(l.t, c.middle + s * (big ? 21.2 : 15.3))
          hits.push(hitBox(ray, u, c.y + 9, w, heading, 1.4, 9, 13))
        }
        const doing = l.held >= 0 ? 'Right now it carries a container.' : l.busy ? 'Right now it is on its way to the next container.' : 'Right now it waits.'
        put(
          Math.min(...hits),
          big ? 'Container crane over the tracks' : 'Stacking crane',
          `${big ? 'One of five that reach across six tracks and the truck lane, on rails 140 feet (43 m) apart' : 'One of three that stack containers beside the tracks, on rails 100 feet (30 m) apart'}. All eight run on electricity and lift 40 tonnes. ${doing}`,
          'simulated',
        )
      })
    }
    const { at } = this.now
    for (let i = 0, o = 0; o < at.length; i++, o += 7) {
      const tiers = Math.max(1, at[o + 6]!)
      const m = this.moved.get(i)
      const low = at[o + 6]! ? 0 : RIDE
      const long = at[o + 4]! ? 8.08 : 6.1
      const hit = m && this.now.entry.name === 'lamar' ? hitBox(ray, m[0], m[1] + TALL / 2, m[2], at[o + 3]!, 1.25, TALL / 2, long) : hitBox(ray, at[o]!, at[o + 1]! + low + (tiers * TALL) / 2, at[o + 2]!, at[o + 3]!, 1.25, (tiers * TALL) / 2, long)
      if (hit < Infinity) {
        put(
          hit,
          at[o + 4]! ? '53-foot container' : '40-foot container',
          this.now.entry.name === 'lamar'
            ? 'It stood here at BNSF’s Memphis yard on 10 June 2025, the day of the aerial picture. About 600,000 a year are lifted between trains and trucks here.'
            : 'It stood here on 10 June 2025, the day of the aerial picture, in the container yard that Canadian National and CSX share.',
          'reconstructed',
        )
      }
    }
    return best
  }
}

/** Distance along a ray to a box that stands upright and is turned to a heading, Infinity when it misses. Half sizes: across, up, along. */
export function hitBox(ray: Ray, x: number, y: number, z: number, heading: number, across: number, up: number, along: number): number {
  const { origin: o, direction: d } = ray
  const [c, s] = [Math.cos(heading), Math.sin(heading)]
  const [ox, oy, oz] = [o.x - x, o.y - y, o.z - z]
  const from = [ox * c + oz * s, oy, -ox * s + oz * c]
  const way = [d.x * c + d.z * s, d.y, -d.x * s + d.z * c]
  const half = [across, up, along]
  let near = 0
  let far = Infinity
  for (let i = 0; i < 3; i++) {
    const v = way[i]!
    if (Math.abs(v) < 1e-9) {
      if (Math.abs(from[i]!) > half[i]!) return Infinity
      continue
    }
    const a = (-half[i]! - from[i]!) / v
    const b = (half[i]! - from[i]!) / v
    near = Math.max(near, Math.min(a, b))
    far = Math.min(far, Math.max(a, b))
  }
  return near <= far ? near : Infinity
}
