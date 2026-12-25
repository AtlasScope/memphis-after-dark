/**
 * The Starlink satellites: the snapshot of 24 December 2026, how many there were on any other date, and the two strings of
 * lights that crossed Memphis on 6 May 2021. pipeline/space.py makes the data; src/geo/orbits.ts has the formula.
 */
import { hash01 } from '../core/random'
import data from './orbits.json'
import { DAY, EARTH, locate, nodeRateOf, RAD, radiusOf, STRING, TAU, turnAt, type Orbit, type Vec } from './orbits'

/** Inclinations of the groups of orbits, degrees. */
const GROUPS = [30.5, 43, 53.1, 70, 97.6] as const
/** The group that the strings are drawn as. */
export const STRINGS_GROUP = GROUPS.length
/** The slowest orbit of the packed file, turns a day, and the steps its numbers come in. */
export const SLOWEST = 14.96
export const RATE_STEP = 2.1e-5
/** The changes of the rate are kept as their roots: those of a falling satellite are a thousand times those of most others. */
export const CHANGE_STEP = 5e-10
export const BEND_STEP = 2e-10
export const SHAPE_STEP = 3e-5
export const TINT_STEP = 1e-3
export const FLOOR = 6450
export const RADIUS_STEP = 0.01
/** Height at which a satellite has come down, km. */
export const FALLEN = 120

// --- How many were up ------------------------------------------------------------------------------------------------

const PAST = data.history as { first: [year: number, month: number]; shells: number[][]; kinds: number[][] }
const FIRST_LAUNCH = Date.UTC(2019, 4, 24, 2, 30)

export interface Census {
  total: number
  /** By inclination, in the order of GROUPS, and by model, in the order of MODELS. */
  shells: number[]
  kinds: number[]
}

/** Starlink satellites in orbit at a moment, from the launch history. Nobody knows the future: there the last count stands. */
export function census(ms: number): Census {
  if (ms < FIRST_LAUNCH) return { total: 0, shells: [0, 0, 0, 0, 0], kinds: [0, 0, 0, 0, 0, 0] }
  const d = new Date(ms)
  const [y, m] = PAST.first
  const i = (d.getUTCFullYear() - y) * 12 + d.getUTCMonth() + 1 - m
  if (i < 0) return { total: 60, shells: [0, 0, 60, 0, 0], kinds: [60, 0, 0, 0, 0, 0] }
  const last = PAST.shells.length - 1
  const start = Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1)
  const f = i >= last ? 0 : (ms - start) / (Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1) - start)
  const mix = (t: number[][]) => t[Math.min(i, last)]!.map((v, k) => Math.round(v + (t[Math.min(i + 1, last)]![k]! - v) * f))
  const shells = mix(PAST.shells)
  return { total: shells.reduce((a, b) => a + b, 0), shells, kinds: mix(PAST.kinds) }
}

/** Kilometres that satellites at work were higher than in the snapshot: they were lowered in the course of 2026. */
export const liftAt = (ms: number): number => 75 * (1 - Math.max(0, Math.min(1, (ms - Date.UTC(2026, 0, 1)) / (330 * DAY))))

// --- The snapshot ----------------------------------------------------------------------------------------------------

export interface Launch {
  /** International designation, for example 2021-038. */
  tag: string
  /** Its day in Memphis, 2021-05-04. */
  date: string
  mission: string
}

/** How the snapshot is read at a moment. */
export interface Era {
  /** Days from the epoch, always within the days the snapshot holds for, and how often it was read again since. */
  days: number
  turns: number
  /** True while these are the real satellites, false when they only stand for what was typical. */
  actual: boolean
  /** Satellites in orbit. */
  total: number
  /** By group of orbits: the share that is up, and how far the planes have turned since. */
  share: number[]
  turned: number[]
  /** Kilometres that those at work were higher before they were lowered in 2026. */
  lift: number
  /** Running total of the shares of the models. */
  mix: number[]
}

/**
 * Within three days of the snapshot every satellite is where it really was. At any other time the same orbits stand for a
 * typical sky: read again every six days, with as many satellites as were up, their planes turned on, and at the height
 * they had then.
 */
export class Fleet {
  readonly epoch: number
  readonly span: number
  readonly count: number
  readonly launches: readonly Launch[]
  /** The number in the name: 1008 for STARLINK-1008. */
  readonly number: Uint16Array
  readonly kind: Uint8Array
  readonly shell: Uint8Array
  /** Place in the queue of its group, 0..1: the first ones are up when only some are. */
  readonly seat: Float32Array
  /** How much fainter than its model each one is, magnitudes. */
  readonly tint: Float32Array
  readonly radius: Float32Array
  /** The numbers as they came, for the graphics card. */
  readonly raw: { node: Uint16Array; angle: Uint16Array; rate: Uint16Array; change: Int16Array; bend: Int16Array; tilt: Uint16Array; ex: Int8Array; ey: Int8Array }
  private launch: Uint16Array
  private node: Float64Array
  private rate: Float64Array
  /** How the rate changes, turns a day per day, and how that changes. */
  private change: Float64Array
  private bend: Float64Array
  private nodeRate: Float64Array
  private slope: Float32Array
  /** Directions of the nodes, worked out again only when the planes have turned noticeably. */
  private planes: Float32Array
  private planesFor = ''
  private drift: number[]
  private have: number[]
  private last: { hour: number; turns: number; era: Era } | null = null

  constructor(buffer: ArrayBuffer) {
    const size = new DataView(buffer).getUint32(0, true)
    const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, size))) as { epoch: number; days: number; count: number; launches: [string, string, string, number][] }
    const n = (this.count = head.count)
    this.epoch = head.epoch
    this.span = head.days
    const at = 4 + size
    const raw = (this.raw = {
      node: new Uint16Array(buffer, at, n),
      angle: new Uint16Array(buffer, at + 2 * n, n),
      rate: new Uint16Array(buffer, at + 4 * n, n),
      change: new Int16Array(buffer, at + 6 * n, n),
      bend: new Int16Array(buffer, at + 8 * n, n),
      tilt: new Uint16Array(buffer, at + 10 * n, n),
      ex: new Int8Array(buffer, at + 14 * n, n),
      ey: new Int8Array(buffer, at + 15 * n, n),
    })
    this.number = new Uint16Array(buffer, at + 12 * n, n)
    this.kind = new Uint8Array(buffer, at + 16 * n, n)
    this.shell = new Uint8Array(n)
    this.launch = new Uint16Array(n)
    this.seat = new Float32Array(n)
    this.tint = new Float32Array(n)
    this.radius = new Float32Array(n)
    this.slope = new Float32Array(n * 2)
    this.planes = new Float32Array(n * 2)
    this.node = new Float64Array(n)
    this.rate = new Float64Array(n)
    this.change = Float64Array.from(raw.change, (x) => x * Math.abs(x) * CHANGE_STEP)
    this.bend = Float64Array.from(raw.bend, (x) => x * Math.abs(x) * BEND_STEP)
    this.nodeRate = new Float64Array(n)
    const drift = GROUPS.map(() => 0)
    const queue: number[][] = GROUPS.map(() => [])
    for (let i = 0; i < n; i++) {
      const tilt = (raw.tilt[i]! / 500) * RAD
      let s = 0
      for (let k = 1; k < GROUPS.length; k++) if (Math.abs(raw.tilt[i]! / 500 - GROUPS[k]!) < Math.abs(raw.tilt[i]! / 500 - GROUPS[s]!)) s = k
      this.shell[i] = s
      this.node[i] = (raw.node[i]! * TAU) / 65536
      this.rate[i] = SLOWEST + RATE_STEP * raw.rate[i]!
      this.nodeRate[i] = nodeRateOf(this.rate[i]!, tilt)
      this.radius[i] = radiusOf(this.rate[i]!, tilt)
      this.slope[i * 2] = Math.cos(tilt)
      this.slope[i * 2 + 1] = Math.sin(tilt)
      drift[s]! += this.nodeRate[i]!
      // The order is made up once and for all; the spread in brightness is assumed, about a third of a magnitude.
      const id = this.number[i]!
      queue[s]!.push(Math.floor(hash01(id, 1) * 2 ** 32) * 65536 + i)
      this.tint[i] = Math.round(860 * (hash01(id, 2) + hash01(id, 3) - 1)) * TINT_STEP
    }
    this.have = queue.map((q) => q.length)
    this.drift = drift.map((d, k) => d / Math.max(1, this.have[k]!))
    for (const q of queue) Float64Array.from(q).sort().forEach((v, k) => (this.seat[v % 65536] = (k + 0.5) / q.length))
    let i = 0
    this.launches = head.launches.map(([tag, date, mission, k], l) => {
      this.launch.fill(l, i, (i += k))
      return { tag, date, mission }
    })
  }

  launchOf(i: number): Launch {
    return this.launches[this.launch[i]!]!
  }

  /** How to read the snapshot at a moment. The answer is used again: take what you need before asking for another moment. */
  era(ms: number): Era {
    const d = (ms - this.epoch) / DAY
    const turns = Math.abs(d) <= this.span ? 0 : Math.round(d / (2 * this.span))
    // Counts change slowly: one answer serves for an hour.
    const hour = Math.floor(ms / 3600000)
    if (this.last?.hour !== hour || this.last.turns !== turns) {
      const actual = turns === 0
      const up = census(ms)
      let sum = 0
      this.last = {
        hour,
        turns,
        era: {
          days: 0,
          turns,
          actual,
          total: actual ? this.count : up.total,
          share: up.shells.map((s, k) => (actual ? 1 : Math.min(1, s / Math.max(1, this.have[k]!)))),
          turned: this.drift.map((r) => (r * turns * 2 * this.span) % TAU),
          lift: actual ? 0 : liftAt(ms),
          mix: up.kinds.map((k) => (sum += k / Math.max(1, up.total))),
        },
      }
    }
    const { era } = this.last
    era.days = d - turns * 2 * this.span
    return era
  }

  /** Its model: the real one, or one drawn by lot from those that were up at the time. */
  modelOf(i: number, era: Era): number {
    if (era.actual) return this.kind[i]!
    const k = era.mix.findIndex((m) => this.lot(i) < m)
    return k < 0 ? this.kind[i]! : k
  }

  /** The lot that decides about the model, 0..1. */
  lot(i: number): number {
    return Math.floor(hash01(this.number[i]!, 4) * 65536) / 65536
  }

  placeOf(i: number, era: Era, out: Vec = [0, 0, 0]): Vec {
    const { raw } = this
    const q = this.node[i]! + this.nodeRate[i]! * era.days + era.turned[this.shell[i]!]!
    // One at work was higher before 2026.
    const a = this.distance(i, era.days) + (this.radius[i]! > EARTH + 430 ? era.lift : 0)
    return locate(this.angle(i, era.days), q, (raw.tilt[i]! / 500) * RAD, a, SHAPE_STEP * raw.ex[i]!, SHAPE_STEP * raw.ey[i]!, out)
  }

  /** Angle travelled from the node after some days, radians. */
  private angle(i: number, t: number): number {
    return (this.raw.angle[i]! * TAU) / 65536 + TAU * (((this.rate[i]! * t) % 1) + t * t * (0.5 * this.change[i]! + (this.bend[i]! * t) / 6))
  }

  /** Mean distance from the centre of the Earth after some days, km: a satellite that sinks goes round faster. */
  private distance(i: number, t: number): number {
    return this.radius[i]! * (1 - ((2 / 3) * t * (this.change[i]! + 0.5 * this.bend[i]! * t)) / this.rate[i]!)
  }

  /**
   * Finds the satellites within `reach` radians of Memphis, as an angle at the centre of the Earth: 0.42 holds everything above
   * the horizon. Returns how many it wrote to `out`.
   */
  near(ms: number, reach: number, out: Uint16Array): number {
    const era = this.era(ms)
    if (!era.total) return 0
    const { planes, slope, shell, seat } = this
    const t = era.days
    this.aim(era)
    const up = turnAt(ms)[1]
    const least = Math.cos(reach)
    let n = 0
    for (let i = 0; i < this.count && n < out.length; i++) {
      if (seat[i]! >= era.share[shell[i]!]!) continue
      const u = this.angle(i, t)
      const cq = planes[i * 2]!
      const sq = planes[i * 2 + 1]!
      const along = cq * up[0] + sq * up[1]
      const across = slope[i * 2]! * (cq * up[1] - sq * up[0]) + slope[i * 2 + 1]! * up[2]
      if (Math.cos(u) * along + Math.sin(u) * across > least && this.distance(i, t) > EARTH + FALLEN) out[n++] = i
    }
    return n
  }

  /** The planes turn by a few degrees a day: their directions keep for an hour. */
  private aim(era: Era): void {
    const key = `${Math.round(era.days * 24)} ${era.turned.join()}`
    if (key === this.planesFor) return
    this.planesFor = key
    for (let i = 0; i < this.count; i++) {
      const q = this.node[i]! + this.nodeRate[i]! * era.days + era.turned[this.shell[i]!]!
      this.planes[i * 2] = Math.cos(q)
      this.planes[i * 2 + 1] = Math.sin(q)
    }
  }
}

// --- The strings of 6 May 2021 ---------------------------------------------------------------------------------------

export interface StringOfLights {
  /** International designation and day of the launch in Memphis. */
  launch: string
  launched: string
  count: number
  /** From and until when the reconstruction is good for something. */
  from: number
  until: number
  /** The orbit of one of them, counted from `ms` on. */
  orbit(i: number, ms: number): Orbit
}

/**
 * Two fresh launches crossed the sky over Memphis on the evening of 6 May 2021. Of the first there is a list of timed passes
 * over New Jersey that morning, of the second three dated sightings: pipeline/space.py turns both into orbits. How bright
 * they were is assumed.
 */
export const STRINGS: readonly StringOfLights[] = data.strings.map((s) => ({
  launch: s.launch,
  launched: s.launched,
  count: s.lags.length,
  from: Date.UTC(2021, 4, 5, 12),
  until: Date.UTC(2021, 4, 8, 12),
  orbit(i, ms) {
    const days = (ms - s.epoch) / DAY
    // Behind the first by a time read off the list, or by a gap that has grown since the launch.
    const behind = (s.lags[i]! * s.rate * TAU) / 86400 + s.spread * i * days
    return { node: s.node + nodeRateOf(s.rate, s.tilt) * days, tilt: s.tilt, angle: s.angle + TAU * ((s.rate * days) % 1) - behind, rate: s.rate - (s.spread * i) / TAU, change: 0, ex: 0, ey: s.ey }
  },
}))

/** The strings that can be up at a moment. */
export const stringsAt = (ms: number): readonly StringOfLights[] => (ms > STRINGS[0]!.from && ms < STRINGS[0]!.until ? STRINGS : [])

/** Both parts of the eccentricity in one number, for the graphics card. */
const shape = (ex: number, ey: number): number => ex * 256 + ey + 128

/** Attributes for the graphics card: every satellite, then room for the strings. */
export class Sheet {
  readonly orbit: Uint16Array
  readonly seat: Uint16Array
  readonly fine: Int16Array
  readonly count: number
  readonly first: number

  constructor(fleet: Fleet) {
    const n = (this.first = fleet.count)
    this.count = n + STRINGS.reduce((a, s) => a + s.count, 0)
    this.orbit = new Uint16Array(this.count * 4)
    this.seat = new Uint16Array(this.count * 4)
    this.fine = new Int16Array(this.count * 4)
    const { raw } = fleet
    for (let i = 0; i < n; i++) {
      this.orbit.set([raw.node[i]!, raw.angle[i]!, raw.rate[i]!, raw.tilt[i]!], i * 4)
      this.seat.set([Math.floor(fleet.seat[i]! * 65536), Math.floor(fleet.lot(i) * 65536), Math.round((fleet.radius[i]! - FLOOR) / RADIUS_STEP), fleet.shell[i]! * 16 + fleet.kind[i]!], i * 4)
      this.fine.set([raw.change[i]!, raw.bend[i]!, shape(raw.ex[i]!, raw.ey[i]!), Math.round(fleet.tint[i]! / TINT_STEP)], i * 4)
    }
  }

  /** Writes the strings so that they stand right at `ms`, which is `days` in the count of the fleet, and for some hours around it. */
  strings(ms: number, days: number): void {
    let at = this.first * 4
    const wrap = (x: number, step: number) => Math.round(((((x / TAU) % 1) + 1) % 1) * step) % step
    for (const s of STRINGS)
      for (let i = 0; i < s.count; i++, at += 4) {
        const o = s.orbit(i, ms)
        const rate = Math.round((o.rate - SLOWEST) / RATE_STEP)
        const turns = (SLOWEST + rate * RATE_STEP) * days
        this.orbit.set([wrap(o.node - nodeRateOf(o.rate, o.tilt) * days, 65536), wrap(o.angle - TAU * (turns % 1), 65536), rate, Math.round((o.tilt / RAD) * 500)], at)
        this.seat.set([0, 0, Math.round((radiusOf(o.rate, o.tilt) - FLOOR) / RADIUS_STEP), STRINGS_GROUP * 16 + STRING], at)
        this.fine.set([0, 0, shape(0, Math.round(o.ey / SHAPE_STEP)), 0], at)
      }
  }
}
