/**
 * The railroads: which train is where at any moment, when it closes a street and when it blows its horn.
 *
 * Freight trains keep their hours to themselves, so these are simulated: a day of slots whose numbers, speeds and
 * tracks follow the federal crossing inventory (pipeline/rail_times.py). Every date leaves some slots empty, moves the
 * others by a few minutes and fills them with its own cars. The pipeline has booked every stretch of rail for the longest
 * train and the whole play of each slot, so whatever a date does, no two trains ever meet on the same rails. Amtrak's City
 * of New Orleans keeps its printed times.
 *
 * Everything here is a pure function of the moment. Distances are metres along a way, measured to the head of the train;
 * `src/city/railWays.ts` turns them into places on the rails.
 */
import { hash01 } from '../core/random'
import { fromLocal, zoneOffset } from '../core/time'
import { consist, turned, type Consist, type Kind, type Railroad } from './consist'
import type { Levers } from './levers'
import table from './railway.json'

export type { Car, CarType, Consist, Kind, Railroad } from './consist'

type SlotRow = [way: number, start: number, run: number, waits: number[], share: number, longest: number, kinds: string, after: number, days: number, play: number]
interface AmtrakRow {
  way: number
  run: number
  /** Seconds after local midnight. */
  arrive: number
  leave: number
  /** Seconds from the start of the run to the arrival, and metres of the head at the platform. */
  before: number
  at: number
  /** Slot, then the minutes off the winter time at which it is in the way. */
  clash: number[][]
}
const file = table as unknown as {
  ways: [name: string, metres: number][]
  crossings: [east: number, north: number, up: number, street: string, flags: number, met: number[]][]
  diamonds: [east: number, north: number, up: number, met: number[]][]
  places: Record<'harahan' | 'frisco', Record<string, [number, number]>>
  runs: number[][]
  slots: SlotRow[]
  amtrak: Record<'58' | '59', AmtrakRow>
}

const DAY = 86400
/** Slots are in Central Standard Time all year, so that no train jumps when the clocks change. */
const CST = -6 * 3600

/** Names of the ways, in the order that `Train.way` counts: "bnsf>" leads east or south, "bnsf<" back. */
export const WAYS: readonly string[] = file.ways.map((w) => w[0])
export const WAY_LENGTH: readonly number[] = file.ways.map((w) => w[1])

export interface Train {
  /** Stable for the life of the train. */
  id: string
  railroad: Railroad
  kind: Kind
  /** Index into WAYS. */
  way: number
  /** Metres from the beginning of the way to the front coupler; the tail is `length` behind. May run past both ends. */
  head: number
  /** Metres a second. */
  speed: number
  length: number
  /** waiting: held by a signal. standing: in a yard. boarding: at the platform of Central Station. */
  doing: 'running' | 'waiting' | 'standing' | 'boarding'
  /** Cars from front to back. */
  consist: Consist
  /** Number of the Amtrak train. */
  number?: '58' | '59'
}

// Courses -------------------------------------------------------------------------------------------------------------

/** Head against time: knots with even acceleration in between; two knots at the same metres are a stop. */
export class Course {
  readonly t: Float64Array
  readonly s: Float64Array
  readonly v: Float64Array

  constructor(run: readonly number[], waits: readonly number[]) {
    const t = [0]
    const s = [run[0]!]
    const v = [run[1]!]
    let stop = 0
    for (let i = 2; i < run.length; i += 2) {
      const ds = run[i]! - s.at(-1)!
      t.push(t.at(-1)! + (2 * ds) / Math.max(run[i + 1]! + v.at(-1)!, 1e-6))
      s.push(run[i]!)
      v.push(run[i + 1]!)
      if (run[i + 1] === 0 && i + 2 < run.length) {
        t.push(t.at(-1)! + (waits[stop++] ?? 0))
        s.push(run[i]!)
        v.push(0)
      }
    }
    this.t = Float64Array.from(t)
    this.s = Float64Array.from(s)
    this.v = Float64Array.from(v)
  }

  /** Seconds from beginning to end. */
  get lasts(): number {
    return this.t[this.t.length - 1]!
  }

  /** Metres and speed so many seconds after the start. */
  at(x: number, out = { metres: 0, speed: 0 }): { metres: number; speed: number } {
    const { t, s, v } = this
    let lo = 0
    let hi = t.length - 1
    while (hi - lo > 1) {
      const m = (lo + hi) >> 1
      if (t[m]! <= x) lo = m
      else hi = m
    }
    const span = t[hi]! - t[lo]!
    const d = Math.min(Math.max(x - t[lo]!, 0), span)
    const a = span > 0 ? (v[hi]! - v[lo]!) / span : 0
    out.metres = s[lo]! + v[lo]! * d + (a * d * d) / 2
    out.speed = v[lo]! + a * d
    return out
  }

  /** Seconds after the start at which the head first reaches a place. */
  when(metres: number): number {
    const { t, s, v } = this
    const n = s.length
    if (metres <= s[0]!) return 0
    if (metres >= s[n - 1]!) return t[n - 1]!
    let lo = 0
    let hi = n - 1
    while (hi - lo > 1) {
      const m = (lo + hi) >> 1
      if (s[m]! < metres) lo = m
      else hi = m
    }
    const ds = s[hi]! - s[lo]!
    const v0 = v[lo]!
    const a = (v[hi]! * v[hi]! - v0 * v0) / (2 * ds)
    const d = metres - s[lo]!
    return t[lo]! + (2 * d) / Math.max(v0 + Math.sqrt(Math.max(v0 * v0 + 2 * a * d, 0)), 1e-6)
  }
}

// Slots ---------------------------------------------------------------------------------------------------------------

interface Slot {
  k: number
  way: number
  /** Seconds after midnight, Central Standard Time. */
  start: number
  course: Course
  share: number
  longest: number
  kinds: Kind[]
  play: number
  /** The slot that brought this train into the yard, and days in between. */
  after: number
  days: number
  /** The slot that takes it out again. */
  onward: number
  /** Minutes off its winter time at which Amtrak needs the line, for each of its two trains. */
  clash: { 58: ReadonlySet<number>; 59: ReadonlySet<number> }
}

const clashOf = (n: '58' | '59', k: number): ReadonlySet<number> => new Set(file.amtrak[n].clash.find((c) => c[0] === k)?.slice(1))
const SLOTS: readonly Slot[] = file.slots.map(([way, start, run, waits, share, longest, kinds, after, days, play], k) => ({
  k,
  way,
  start,
  course: new Course(file.runs[run]!, waits),
  share,
  longest,
  kinds: kinds.split(' ') as Kind[],
  play,
  after,
  days,
  onward: file.slots.findIndex((s) => s[7] === k),
  clash: { 58: clashOf('58', k), 59: clashOf('59', k) },
}))
const PLAY = Math.max(...SLOTS.map((s) => s.play))

const railroadOf = (way: string): Railroad => (way.startsWith('bnsf') ? 'BNSF' : way.startsWith('cn') ? 'CN' : way.startsWith('ns') ? 'NS' : way.startsWith('csx') ? 'CSX' : way.startsWith('amtrak') ? 'Amtrak' : 'UP')

/** Seconds by which a date moves a slot. */
const shift = (s: Slot, day: number): number => Math.round((hash01(s.k, day, 2) * 2 - 1) * s.play)
/** Epoch milliseconds at which the slot of a date begins. */
const begins = (s: Slot, day: number): number => (day * DAY + s.start + shift(s, day) - CST) * 1000

/** Whether a slot is used on a date. */
function used(s: Slot, day: number): boolean {
  if (s.after >= 0) return used(SLOTS[s.after]!, day - s.days)
  if (hash01(s.k, day, 1) >= s.share) return false
  if (blocked(s, day)) return false
  const onward = SLOTS[s.onward]
  return !onward || !blocked(onward, day + onward.days)
}

/** The trolley ring crossed the riverfront rails on the level: while it ran, freight kept to the hours after midnight. */
const RING = [Math.round(Date.UTC(1997, 9, 1) / 86400000), Math.round(Date.UTC(2014, 5, 11) / 86400000)] as const
const byDay = (s: Slot): boolean => WAYS[s.way]!.startsWith('cn-river') && (s.start < 1.5 * 3600 || s.start + s.course.lasts > 5 * 3600)

/** Whether a slot has to give way on a date: to trolleys, or to Amtrak when that is off its usual time. */
function blocked(s: Slot, day: number): boolean {
  if (day >= RING[0] && day <= RING[1] && byDay(s)) return true
  for (const n of ['58', '59'] as const) {
    if (!s.clash[n].size) continue
    for (let d = day - 1; d <= day + 1; d++) {
      const off = offset(n, d)
      if (s.clash[n].has(Math.floor(off / 15) * 15) || s.clash[n].has(Math.ceil(off / 15) * 15)) return true
    }
  }
  return false
}

/** Slots are numbered from here in the names of trains, clear of Amtrak's 58 and 59. */
const FIRST = 100
interface Made {
  consist: Consist
  id: string
}
const made = new Map<string, Made>()
/** The train that a slot carries on a date. */
function trainOf(s: Slot, day: number): Made {
  const home = s.after >= 0 ? SLOTS[s.after]! : s
  const date = day - s.days
  const key = `${s.k}.${day}`
  let m = made.get(key)
  if (!m) {
    if (made.size > 600) made.clear()
    const seed = home.k * 40009 + date
    const railroad = railroadOf(WAYS[home.way]!)
    const kind = home.kinds[Math.floor(hash01(seed, 31) * home.kinds.length)]!
    const c = consist(railroad, kind, home.longest, seed, home.onward >= 0)
    m = { consist: s === home ? c : turned(c), id: `rail-${FIRST + s.k}-${day}` }
    made.set(key, m)
  }
  return m
}

/** Epoch milliseconds from and to which a slot of a date shows its train. In a yard the old train becomes the new one. */
function life(s: Slot, day: number): [from: number, to: number] {
  let from = begins(s, day)
  let to = from + s.course.lasts * 1000
  if (s.after >= 0) {
    const h = SLOTS[s.after]!
    from = (begins(h, day - s.days) + h.course.lasts * 1000 + from) / 2
  }
  if (s.onward >= 0) {
    const n = SLOTS[s.onward]!
    to = (to + begins(n, day + n.days)) / 2
  }
  return [from, to]
}

// Amtrak --------------------------------------------------------------------------------------------------------------

/** Days since 1970 of a date on the calendar. */
const calendar = (y: number, m: number, d: number): number => Math.round(Date.UTC(y, m - 1, d) / 86400000)
/** Weeks of track work: first and last date at Memphis, and minutes against the usual time, the same for both trains. */
const WORK: readonly (readonly [from: number, to: number, minutes: number])[] = [
  [calendar(2026, 8, 9), calendar(2026, 9, 29), -120],
  [calendar(2027, 1, 11), calendar(2027, 1, 14), 120],
  [calendar(2027, 1, 19), calendar(2027, 3, 5), -120],
]
/** Where one timetable changes to the next there are days without a train. */
const NONE: ReadonlySet<number> = new Set([calendar(2027, 1, 15), calendar(2027, 1, 18)])
const CHRISTMAS_EVE = calendar(2026, 12, 24)
/** In the feed of 24 December 2026 the morning train came at 07:31 and left at 07:52. */
const THAT_DAY = { late: 49, dwell: 21 * 60 }

/** Minutes a train runs late or early against its printed time on a local date. */
function delay(n: '58' | '59', date: number): number {
  if (n === '59' && date === CHRISTMAS_EVE) return THAT_DAY.late
  // In the night when the clocks go forward the train from Chicago does not go any faster.
  if (n === '59' && ahead(date) > ahead(date - 1)) return 60
  return WORK.find(([from, to]) => date >= from && date <= to)?.[2] ?? 0
}

const summer = new Map<number, number>()
/** Minutes by which local time is ahead of standard time at noon of a date. */
function ahead(date: number): number {
  let v = summer.get(date)
  if (v === undefined) summer.set(date, (v = zoneOffset(date * 86400000 + 18 * 3600000) / 60000 + 360))
  return v
}
/** Minutes off the winter time, as freight trains see it. */
const offset = (n: '58' | '59', date: number): number => delay(n, date) - ahead(date)

export interface Call {
  number: '58' | '59'
  /** Local date, in days since 1970. */
  date: number
  /** Epoch milliseconds: at a stand, doors open, doors shut, off again. */
  arrives: number
  opens: number
  shuts: number
  leaves: number
}

const printed = new Map<string, Call>()
/** The call of a train at Central Station on a local date, counted in days since 1970. */
function call(n: '58' | '59', date: number): Call {
  const key = `${n}.${date}`
  let c = printed.get(key)
  if (c) return c
  const a = file.amtrak[n]
  const d = new Date(date * 86400000)
  const midnight = fromLocal(d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate(), 12) - 12 * 3600000
  const arrives = midnight + (a.arrive + delay(n, date) * 60) * 1000
  const dwell = n === '59' && date === CHRISTMAS_EVE ? THAT_DAY.dwell : a.leave - a.arrive
  const leaves = arrives + dwell * 1000
  if (printed.size > 1000) printed.clear()
  printed.set(key, (c = { number: n, date, arrives, opens: arrives + 25000, shuts: leaves - 50000, leaves }))
  return c
}

/** Every call of the City of New Orleans that touches a stretch of time. Doors open towards the platform on the east side. */
export function calls(from: number, to: number): Call[] {
  const day = (ms: number) => Math.floor((ms / 1000 + CST) / DAY)
  const out: Call[] = []
  for (let d = day(from) - 1; d <= day(to) + 1; d++) if (!NONE.has(d)) for (const n of ['58', '59'] as const) out.push(call(n, d))
  return out.filter((c) => c.leaves > from && c.arrives < to).sort((a, b) => a.arrives - b.arrives)
}

/** The train at the platform whose doors stand open, or null. */
export const doorsOpen = (ms: number): Call | null => calls(ms, ms + 1).find((c) => ms >= c.opens && ms < c.shuts) ?? null

const amtrakCourse = new Map<string, Course>()
function courseOf(c: Call): Course {
  const dwell = Math.round((c.leaves - c.arrives) / 1000)
  const key = `${c.number}.${dwell}`
  let v = amtrakCourse.get(key)
  if (!v) amtrakCourse.set(key, (v = new Course(file.runs[file.amtrak[c.number].run]!, [dwell])))
  return v
}

// Now -----------------------------------------------------------------------------------------------------------------

interface Running {
  course: Course
  begin: number
  way: number
  made: Made
  /** Metres that the front of this train is behind the front of the longest one its course was made for. */
  behind: number
  number?: '58' | '59'
}

const onSlot = (s: Slot, day: number): Running => {
  const m = trainOf(s, day)
  return { course: s.course, begin: begins(s, day), way: s.way, made: m, behind: s.after >= 0 ? s.longest - m.consist.length : 0 }
}
const onCall = (c: Call): Running => {
  const row = file.amtrak[c.number]
  return { course: courseOf(c), begin: c.arrives - row.before * 1000, way: row.way, made: { id: `rail-${c.number}-${c.date}`, consist: amtrakCars() }, behind: 0, number: c.number }
}

/** Everything that is on the rails at some time in [from, to], with its course and the time it is there. */
function running(from: number, to: number, visit: (r: Running, from: number, to: number) => void): void {
  for (const s of SLOTS) {
    // A train may stand in the yard for hours after its course has ended.
    const last = Math.floor((to / 1000 + CST - s.start + PLAY) / DAY) + 1
    for (let day = last - 3 - Math.floor((to - from) / 86400000); day <= last; day++) {
      const [a, b] = life(s, day)
      if (b > from && a <= to && used(s, day)) visit(onSlot(s, day), a, b)
    }
  }
  for (const c of calls(from - 3 * 3600000, to + 3 * 3600000)) {
    const r = onCall(c)
    const end = r.begin + r.course.lasts * 1000
    if (end > from && r.begin <= to) visit(r, r.begin, end)
  }
}

let superliners: Consist | null = null
const amtrakCars = (): Consist => (superliners ??= consist('Amtrak', 'passenger', 300, 58))

function trainNow(r: Running, ms: number): Train {
  const x = (ms - r.begin) / 1000
  const p = r.course.at(x)
  const { consist: c, id } = r.made
  const doing = p.speed > 0.02 ? 'running' : r.number ? 'boarding' : x <= 0 || x >= r.course.lasts ? 'standing' : 'waiting'
  return { id, railroad: c.railroad, kind: c.kind, way: r.way, head: p.metres - r.behind, speed: p.speed, length: c.length, doing, consist: c, ...(r.number ? { number: r.number } : {}) }
}

let seen: { ms: number; list: readonly Train[] } | null = null
/**
 * Every train in the region at a moment. The levers change nothing here: freight runs through rain, storms and power
 * cuts, and the rails along the riverfront (at least 16.1 m) lie above the highest flood on record (48.7 feet, 14.8 m).
 */
export function trains(ms: number, _levers?: Readonly<Levers>): readonly Train[] {
  if (seen?.ms === ms) return seen.list
  const list: Train[] = []
  running(ms, ms, (r) => list.push(trainNow(r, ms)))
  seen = { ms, list }
  return list
}

/** One train, known by its id, at another moment; null when it is not on the map then. */
export function trainAt(id: string, ms: number): Train | null {
  const [, k, d] = id.split('-').map(Number)
  if (k === 58 || k === 59) {
    const r = onCall(call(`${k}`, d!))
    return ms >= r.begin && ms < r.begin + r.course.lasts * 1000 ? trainNow(r, ms) : null
  }
  const s = SLOTS[k! - FIRST]
  if (!s || !used(s, d!)) return null
  const [from, to] = life(s, d!)
  return ms >= from && ms < to ? trainNow(onSlot(s, d!), ms) : null
}

// Streets -------------------------------------------------------------------------------------------------------------

export interface Crossing {
  id: number
  /** Middle of the crossing at the top of the rails. */
  east: number
  north: number
  up: number
  street: string
  /** No horn is blown here: the street lies in a quiet zone. */
  quiet: boolean
  gates: boolean
  lamps: boolean
  /** Ways that cross here and the metres along each. */
  ways: readonly { way: number; at: number }[]
}

export const CROSSINGS: readonly Crossing[] = file.crossings.map(([east, north, up, street, flags, met], id) => ({
  id,
  east,
  north,
  up,
  street,
  quiet: (flags & 1) > 0,
  gates: (flags & 2) > 0,
  lamps: (flags & 4) > 0,
  ways: Array.from({ length: met.length / 2 }, (_, i) => ({ way: met[i * 2]!, at: met[i * 2 + 1]! })),
}))

/** Where trolleys and trains cross on the level. Not a street, but `closings` and `occupied` know these by their numbers too. */
export const DIAMONDS: readonly Pick<Crossing, 'id' | 'east' | 'north' | 'up' | 'ways'>[] = file.diamonds.map(([east, north, up, met], k) => ({
  id: CROSSINGS.length + k,
  east,
  north,
  up,
  ways: Array.from({ length: met.length / 2 }, (_, i) => ({ way: met[i * 2]!, at: met[i * 2 + 1]! })),
}))
const POINTS = [...CROSSINGS, ...DIAMONDS]

/** The crossing nearest to a place, or null when none that trains use is near. */
export function crossingAt(east: number, north: number, within = 40): Crossing | null {
  let best: Crossing | null = null
  for (const c of CROSSINGS) {
    const d = Math.hypot(c.east - east, c.north - north)
    if (d < within) [best, within] = [c, d]
  }
  return best
}

/** One train at one street. All epoch milliseconds. */
export interface Closing {
  train: string
  way: number
  /** Lamps begin to flash and the bell to ring; the arms start down three seconds later and are down after ten. */
  from: number
  /** The first engine is on the street. */
  arrives: number
  /** The last car has left it. */
  clears: number
  /** The arms begin to rise. */
  until: number
}

/** Seconds of warning before the engine: a little different at every street, 26 to 34. */
export const warningOf = (crossing: number): number => 26 + 8 * hash01(crossing, 41)

/** For each way the streets it crosses. */
const ON_WAY: readonly (readonly { crossing: number; at: number }[])[] = WAYS.map((_, way) => POINTS.flatMap((c) => c.ways.filter((w) => w.way === way).map((w) => ({ crossing: c.id, at: w.at }))))

const closed = new Map<number, readonly (readonly Closing[])[]>()
/** For each street the closings that begin on a day (days since 1970, universal time), in order. */
function dayOf(day: number): readonly (readonly Closing[])[] {
  let lists = closed.get(day)
  if (lists) return lists
  const out: Closing[][] = POINTS.map(() => [])
  const from = day * 86400000
  running(from - 3600000, from + 86400000 + 3600000, (r, a, b) => {
    for (const { crossing, at } of ON_WAY[r.way]!) {
      const arrives = r.begin + r.course.when(at + r.behind) * 1000
      const clears = r.begin + r.course.when(at + r.behind + r.made.consist.length + 4) * 1000
      if (arrives >= b || clears <= a || arrives >= clears) continue
      const start = arrives - warningOf(crossing) * 1000
      if (start < from || start >= from + 86400000) continue
      out[crossing]!.push({ train: r.made.id, way: r.way, from: start, arrives, clears, until: clears + 3000 })
    }
  })
  for (const l of out) l.sort((x, y) => x.from - y.from)
  if (closed.size > 40) closed.clear()
  closed.set(day, (lists = out))
  return lists
}

/** Every time a street is closed by a train within a stretch of time, in order. */
export function closings(crossing: number, from: number, to: number): Closing[] {
  const out: Closing[] = []
  // The longest train at walking pace still clears a street within two hours.
  for (let d = Math.floor((from - 7200000) / 86400000); d <= Math.floor(to / 86400000); d++) for (const c of dayOf(d)[crossing] ?? []) if (c.until > from && c.from < to) out.push(c)
  return out
}

/** The closing that is under way at a street, or null while it is open. */
export function closing(crossing: number, ms: number): Closing | null {
  let best: Closing | null = null
  for (const c of closings(crossing, ms, ms + 1)) if (!best || c.until > best.until) best = c
  return best
}

/** Whether lamps flash and arms are down or moving: from 26 to 34 seconds before the first engine until the last car is gone. */
export const occupied = (crossing: number, ms: number): boolean => closing(crossing, ms) !== null

/**
 * How far the arms are down, 0 upright to 1 level: three seconds of lamps first, ten to come down, eight to go up again.
 */
export function arms(crossing: number, ms: number): number {
  let down = 0
  for (const c of closings(crossing, ms - 9000, ms + 1)) {
    const fall = Math.min(1, Math.max(0, (ms - c.from - 3000) / 10000))
    const rise = Math.min(1, Math.max(0, (ms - c.until) / 8000))
    down = Math.max(down, fall * (1 - rise))
  }
  return down * down * (3 - 2 * down)
}

/** The streets that one train closes from a moment on, in the order in which it comes to them. */
export function closedBy(train: string, from: number, to: number): { crossing: Crossing; closing: Closing }[] {
  const out: { crossing: Crossing; closing: Closing }[] = []
  for (const c of CROSSINGS) for (const x of closings(c.id, from, to)) if (x.train === train && x.from >= from) out.push({ crossing: c, closing: x })
  return out.sort((a, b) => a.closing.arrives - b.closing.arrives)
}

/** Trains that use a way on an average day: how much a stretch of rail matters. */
export const DAILY: readonly number[] = WAYS.map((name, way) => (name.startsWith('amtrak') ? 1 : SLOTS.reduce((n, s) => (s.way === way ? n + s.share : n), 0)))

// Horns ---------------------------------------------------------------------------------------------------------------

export interface Approach {
  crossing: Crossing
  train: string
  /** Seconds until the engine is on the street; negative while it is crossing. */
  seconds: number
  /** The horn sounds at this moment. */
  horn: boolean
}

/** Long, long, short, long, seconds before the engine reaches the street; the last is held until it is there. */
const BLASTS = [
  [18, 14],
  [12.6, 8.6],
  [7.2, 6],
  [4.8, -0.6],
] as const
/** Whether the horn sounds so many seconds before the street. */
export const blows = (seconds: number): boolean => BLASTS.some(([a, b]) => seconds <= a && seconds > b)

/** Whether this train is blowing for a street at this moment. */
export const blowing = (t: Train): boolean => t.speed > 1 && ON_WAY[t.way]!.some(({ crossing, at }) => crossing < CROSSINGS.length && !CROSSINGS[crossing]!.quiet && blows((at - t.head) / t.speed))

/**
 * The next train to come to a street (its number, or a place near it), within so many seconds. Engineers blow for every
 * public crossing unless the street lies in a quiet zone.
 */
export function approaching(place: number | readonly [east: number, north: number], ms: number, within = 60): Approach | null {
  const crossing = typeof place === 'number' ? CROSSINGS[place] : crossingAt(place[0], place[1], 120)
  if (!crossing) return null
  let next: Closing | null = null
  for (const c of closings(crossing.id, ms, ms + within * 1000)) if (c.arrives > ms - 1000 && (!next || c.arrives < next.arrives)) next = c
  if (!next || next.arrives > ms + within * 1000) return null
  const seconds = (next.arrives - ms) / 1000
  return { crossing, train: next.train, seconds, horn: !crossing.quiet && blows(seconds) }
}

// Bridges -------------------------------------------------------------------------------------------------------------

export interface BridgeLoad {
  trains: readonly Train[]
  /** Metres of train on the bridge and the metric tons they weigh. */
  metres: number
  tonnes: number
}

/** What stands or rolls on the two old railroad bridges. */
export function bridgeLoad(ms: number): Record<'harahan' | 'frisco', BridgeLoad> {
  const of = (bridge: 'harahan' | 'frisco'): BridgeLoad => {
    const on: Train[] = []
    let metres = 0
    let tonnes = 0
    for (const t of trains(ms)) {
      const span = file.places[bridge][WAYS[t.way]!]
      if (!span) continue
      const m = Math.min(t.head, span[1]) - Math.max(t.head - t.length, span[0])
      if (m <= 0) continue
      on.push(t)
      metres += m
      tonnes += (t.consist.tonnes * m) / t.length
    }
    return { trains: on, metres: Math.round(metres), tonnes: Math.round(tonnes) }
  }
  return { harahan: of('harahan'), frisco: of('frisco') }
}

export interface Passage {
  bridge: 'harahan' | 'frisco'
  train: string
  way: number
  /** Epoch milliseconds: the first engine comes onto the bridge, the last car leaves it. */
  from: number
  to: number
}

/** Trains that come onto the old bridges within a stretch of time. */
export function passages(from: number, to: number): Passage[] {
  const out: Passage[] = []
  running(from, to, (r) => {
    for (const bridge of ['harahan', 'frisco'] as const) {
      const span = file.places[bridge][WAYS[r.way]!]
      if (!span) continue
      const a = r.begin + r.course.when(span[0] + r.behind) * 1000
      const b = r.begin + r.course.when(span[1] + r.behind + r.made.consist.length) * 1000
      if (a >= from && a < to) out.push({ bridge, train: r.made.id, way: r.way, from: a, to: b })
    }
  })
  return out.sort((x, y) => x.from - y.from)
}
