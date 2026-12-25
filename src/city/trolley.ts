/**
 * The trolleys of Memphis. No car has carried passengers since August 18, 2024, so today they stand in the barn at
 * 547 North Main. But the date is a control of this scene: on an evening when a line ran, its cars run here, with the
 * hours and intervals of that time.
 *
 * Where a car is follows from the moment alone. Each car goes round and round on one line; the round is a chain of
 * courses between stops, and the cars of a line follow each other at even intervals.
 */
import { hash01 } from '../core/random'
import { fromLocal, localParts } from '../core/time'
import { closings, Course, DIAMONDS } from './rail'
import type { Basis, Reading } from './types'
import table from './trolleys.json'

const file = table as unknown as {
  ways: Record<string, number>
  stops: Record<string, [name: string, metres: number][]>
  shed: [number, number]
  diamonds: number[]
  lead: number
  madison: [leaves: number, meets: number, on: number]
  join: [river: number, main: number]
}

export type Line = 'main' | 'riverfront' | 'madison'
/** w2: Melbourne's big cars with the dropped middle. birney: a small car on one truck. gomaco: the long new car in old dress. */
export type TrolleyType = 'w2' | 'birney' | 'gomaco'

export interface TrolleyCar {
  type: TrolleyType
  number: string
  /** Row of colours, see LIVERIES. */
  livery: number
  /** Years in which it was on the road: the first of them, and the first without it. */
  years: readonly (readonly [from: number, until: number])[]
}

/** Colours in words, for captions; the paint itself is in pipeline/models/trains/paint.py. */
export const LIVERIES = ['red and cream', 'green and cream', 'white and dark blue', 'blue and cream', 'lilac and cream', 'golden yellow', 'orange and cream', 'ochre yellow', 'sky blue and cream'] as const

/** Until further notice. */
const ON = 9999
/** When the cars came back from the pause of four years, with glowing signs in place of the painted ones. */
export const RETURN = fromLocal(2018, 4, 30)
/**
 * Cars with their numbers and colours from photographs of 2007 to 2023. Number 234, 453 and 540 opened the line again in
 * April 2018, 539 and 455 followed within a year. When the others came and went is known to a few years only.
 */
export const CARS: readonly TrolleyCar[] = [
  { type: 'w2', number: '455', livery: 0, years: [[2004, 2015], [2019, ON]] },
  { type: 'gomaco', number: '453', livery: 5, years: [[2004, ON]] },
  { type: 'w2', number: '540', livery: 2, years: [[1995, ON]] },
  { type: 'w2', number: '234', livery: 1, years: [[1995, ON]] },
  { type: 'w2', number: '539', livery: 8, years: [[1995, 2015], [2019, ON]] },
  { type: 'w2', number: '454', livery: 1, years: [[2004, 2015]] },
  { type: 'w2', number: '417', livery: 4, years: [[1995, 2015]] },
  { type: 'w2', number: '545', livery: 3, years: [[1995, 2015]] },
  { type: 'birney', number: '1979', livery: 6, years: [[1993, 2015]] },
  { type: 'birney', number: '187', livery: 7, years: [[1993, 2015]] },
  { type: 'birney', number: '204', livery: 7, years: [[1993, 2015]] },
  { type: 'birney', number: '156', livery: 7, years: [[1993, 2015]] },
  { type: 'birney', number: '194', livery: 7, years: [[1993, 2015]] },
]
/** Metres over the bumpers. */
export const LENGTH: Record<TrolleyType, number> = { w2: 14.6, birney: 9.3, gomaco: 14.05 }

// When they ran -------------------------------------------------------------------------------------------------------

/** short: Main Street without its last block, which lay behind the building site of Central Station. */
type Ring = Line | 'short'
type Hours = readonly [first: number, last: number]

interface Era {
  line: Line
  ring: Ring
  /** First day of service and the first day without it: year, month, day. */
  from: readonly [number, number, number]
  to: readonly [number, number, number]
  /** Minutes between cars and minutes for a round, by day of the week, 0 = Sunday. */
  every: (weekday: number) => number
  round: number
  /** Hours of the first and last departure of one car of the line, or null on days when it stays in. */
  hours: (weekday: number, car: number) => Hours | null
}

/** By the timetable of those years: Sundays, Mondays to Thursdays, Fridays, Saturdays. */
const old = (d: number): Hours => (d === 0 ? [10, 18] : d === 6 ? [9.5, 25] : [6, d === 5 ? 25 : 23.5])
/** On Madison one car was enough on Sundays and after six in the evening, and two on Saturdays. */
const madison = (d: number, car: number): Hours | null => {
  if (car === 0) return d === 0 ? [8.5, 18.5] : [6, d === 6 ? 25 : 23.5]
  return d === 0 || (d === 6 && car === 2) ? null : [6, 18]
}
const ten = () => 10
/** After the pause of four years: two cars, on Fridays and Saturdays three. */
const few = {
  line: 'main',
  round: 60,
  every: (d: number) => (d === 5 || d === 6 ? 20 : 30),
  hours: (d: number): Hours => (d === 0 ? [10, 18] : [d === 6 ? 8 : 6.75, 24]),
} as const
const ERAS: readonly Era[] = [
  { line: 'main', ring: 'main', from: [1993, 4, 29], to: [2014, 6, 11], every: ten, round: 40, hours: old },
  { line: 'riverfront', ring: 'riverfront', from: [1997, 10, 1], to: [2014, 6, 11], every: ten, round: 40, hours: old },
  { line: 'madison', ring: 'madison', from: [2004, 3, 15], to: [2014, 4, 8], every: ten, round: 30, hours: madison },
  { ...few, ring: 'short', from: [2018, 4, 30], to: [2021, 2, 27] },
  { ...few, ring: 'main', from: [2021, 2, 27], to: [2024, 8, 18] },
]
const dayNumber = (y: number, m: number, d: number): number => Math.round(Date.UTC(y, m - 1, d) / 86400000)
const eraDays = ERAS.map((e) => [dayNumber(...e.from), dayNumber(...e.to)] as const)

// Rounds --------------------------------------------------------------------------------------------------------------

interface Leg {
  way: string
  /** The car runs against the direction of the way: only out of the barn. */
  against: boolean
  /** The second end of the car is in front, as seen along the way. */
  turned: boolean
  course: Course
  /** Seconds after the first leg begins, and how long the car rests when it has reached the end. */
  begin: number
  rest: number
  /** Stops with the metres along the way; the last one is the end of the leg. */
  stops: readonly (readonly [string, number])[]
}

const GAIN = 0.75
const BRAKE = 0.85

/** Knots of a ride from stop to stop, each part with its own top speed. */
function ride(places: readonly number[], top: (metres: number) => number): number[] {
  const out = [places[0]!, 0]
  for (let i = 1; i < places.length; i++) {
    const a = places[i - 1]!
    const b = places[i]!
    const v = Math.min(top((a + b) / 2), Math.sqrt((2 * GAIN * BRAKE * (b - a)) / (GAIN + BRAKE)))
    const up = (v * v) / (2 * GAIN)
    const down = (v * v) / (2 * BRAKE)
    out.push(a + up, v)
    if (b - down > a + up + 0.01) out.push(b - down, v)
    out.push(b, 0)
  }
  return out
}

/** Metres a second. On the mall people walk beside the cars; along the river and on Madison they may run. */
const TOP: Record<string, (metres: number) => number> = {
  'main>': () => 4.7,
  'main<': () => 4.7,
  riverfront: (m) => (m < 560 ? 4.2 : m < 3200 ? 8.6 : m < 3800 ? 4 : 4.7),
  'madison>': (m) => (m < 200 ? 3.5 : m > 3400 ? 3 : 10),
  'madison<': (m) => (m < 200 ? 3 : m > 3300 ? 4.5 : 10),
  barn: () => 3.4,
}

interface Part {
  way: string
  from: number
  to: number
  /** Name of the place where it ends, and seconds of rest there. */
  end: string
  rest: number
  turned?: boolean
  against?: boolean
}
/** Lays parts one behind the other, with the same time at every stop between their ends. */
function lay(parts: readonly Part[], dwell: number): Leg[] {
  let begin = 0
  return parts.map(({ way, from, to, end, rest, turned = false, against = false }) => {
    const stops = way === 'barn' ? [] : file.stops[way]!.filter(([, m]) => m > from + 25 && m < to - 25)
    const last = against ? to - from : to
    const course = new Course(ride([against ? 0 : from, ...stops.map((s) => s[1]), last], against ? (m) => TOP[way]!(to - m) : TOP[way]!), stops.map(() => dwell))
    const leg: Leg = { way, against, turned, course, begin, rest, stops: [...stops, [end, against ? from : to]] }
    begin += course.lasts + rest
    return leg
  })
}
const lasting = (legs: readonly Leg[]): number => legs.reduce((t, l) => t + l.course.lasts + l.rest, 0)

const WAY = file.ways
/** Middle of a car that stands at the northern end of Main Street, and in front of the end of the track. */
const NOSE = 9
/** Madison cars wait this far from Main Street, clear of its tracks. */
const ASIDE = 78
/** Seconds a car rests at the end of the line before it goes round again. */
const REST = 170
/** Where cars turned back until February 2021, by the metres of both tracks, which are one there. */
const BACK = { south: 2884, north: 92.5 }
const RINGS: Record<Ring, readonly Part[]> = {
  main: [
    { way: 'main>', from: NOSE, to: WAY['main>']! - NOSE - 1, end: 'Central Station', rest: 0 },
    { way: 'main<', from: NOSE + 1, to: WAY['main<']! - NOSE, end: 'North End', rest: REST, turned: true },
  ],
  short: [
    { way: 'main>', from: NOSE, to: BACK.south, end: 'G.E. Patterson Avenue', rest: 0 },
    { way: 'main<', from: BACK.north, to: WAY['main<']! - NOSE, end: 'North End', rest: REST, turned: true },
  ],
  // A ring: its end is its beginning, so the car stops a few metres into the next round.
  riverfront: [{ way: 'riverfront', from: NOSE, to: WAY['riverfront']! + NOSE, end: 'North End', rest: REST }],
  madison: [
    { way: 'madison>', from: ASIDE, to: WAY['madison>']! - NOSE, end: 'Cleveland Street', rest: 0 },
    { way: 'madison<', from: NOSE, to: WAY['madison<']! - ASIDE, end: 'Main Street', rest: REST, turned: true },
  ],
}

interface Plan {
  round: Leg[]
  /** Seconds of a round. */
  seconds: number
  /** From the barn to where a round begins, and back. */
  out: Leg[]
  home: Leg[]
}
const plans = new Map<string, Plan>()
/** A round that lasts the planned minutes: up to 38 seconds at each stop, the rest at the far end. */
function planOf(line: Ring, minutes: number): Plan {
  const key = `${line}.${minutes}`
  const old = plans.get(key)
  if (old) return old
  const ring = RINGS[line]
  const seconds = minutes * 60
  const bare = lay(ring, 0)
  const halts = bare.reduce((n, l) => n + l.stops.length - 1, 0)
  const left = seconds - lasting(bare)
  const dwell = Math.min(line === 'riverfront' ? 45 : line === 'main' && minutes <= 40 ? 31 : 38, Math.max(14, left / (halts + ring.length - 1)))
  const idle = Math.max(left - dwell * halts, 20)
  // What the stops do not need is spent at both ends of the line, on a ring at its one end.
  const rests = ring.length > 1 ? (idle < 2 * REST ? [idle, 0] : [idle / 2 + REST / 2, idle / 2 - REST / 2]) : [idle]
  const round = lay(ring.map((p, i) => ({ ...p, rest: p.rest + rests[i]! })), dwell)
  const shed = file.shed[1] - 12
  const north = line === 'riverfront' ? file.lead + NOSE : file.lead - NOSE
  const [leaves, meets, on] = file.madison
  const fromBarn: Part = { way: 'barn', from: north, to: shed, end: 'North End', rest: 40, against: true, turned: true }
  const intoBarn: Part = { way: 'barn', from: north, to: shed, end: 'Car barn', rest: 0 }
  const plan: Plan = { round, seconds, out: lay([fromBarn], dwell), home: lay([intoBarn], dwell) }
  if (line === 'madison') {
    const out = (wait: number) => lay([{ ...fromBarn, rest: 15 }, { way: 'main>', from: NOSE, to: leaves, end: 'Madison Avenue', rest: 8 }, { way: 'madison>', from: 0, to: ASIDE, end: 'Main Street', rest: wait }], dwell)
    plan.home = lay([{ way: 'madison<', from: WAY['madison<']! - ASIDE, to: meets, end: 'Main Street', rest: 8, turned: true }, { way: 'main<', from: on, to: WAY['main<']! - NOSE, end: 'North End', rest: 20, turned: true }, intoBarn], dwell)
    // In the morning the car waits on Madison for its first round for as long as makes it leave the northern end in its turn.
    const bare = out(20)
    const start = lagOf(plan) - (lasting(bare) - bare[1]!.begin) - TURN.madisonOut
    plan.out = out(20 + (((start % TEN) + TEN) % TEN))
  }
  plans.set(key, plan)
  return plan
}

/** Seconds from the beginning of a chain of legs to a place on one of them. */
const reaches = (legs: readonly Leg[], way: string, metres: number): number => {
  const l = legs.find((x) => x.way === way)!
  return l.begin + l.course.when(metres)
}
const TEN = 600
/**
 * The three lines share the northern end of Main Street, ten minutes for each round of them. Seconds after a Main Street
 * car has left there: a riverfront car follows the northbound one of Main Street, Madison cars come and go in between.
 */
const TURN = { riverBehind: 180, madisonOut: 60, madisonIn: 38 }
/** Seconds by which Madison cars start later than those of Main Street. */
const lagOf = (madison: Plan): number => TURN.madisonIn - (madison.home[1]!.begin + madison.home[1]!.course.lasts)
/** The same for every line. */
function lag(line: Line, gap: number): number {
  if (line === 'main') return 0
  const [river, main] = file.join
  const wish = line === 'riverfront' ? reaches(planOf('main', 40).round, 'main<', main) + TURN.riverBehind - reaches(planOf('riverfront', 40).round, 'riverfront', river) : lagOf(planOf('madison', 30))
  return ((wish % gap) + gap) % gap
}

// Trains go first -----------------------------------------------------------------------------------------------------

/** A wait before the railroad: seconds of the round at which the car would be there, and how long it is held up. */
interface Hold {
  at: number
  late: number
}
/** Seconds in which a held car slows down, and starts again. */
const EASE = 9
/** A late car catches up by so much of the time that passes. */
const HURRY = 0.12

const holds = new Map<string, readonly Hold[]>()
/** Where a riverfront car that begins a round at a moment has to let a train pass. */
function holdsOf(leg: Leg, begins: number): readonly Hold[] {
  const key = `${begins}`
  let list = holds.get(key)
  if (list) return list
  const out: Hold[] = []
  file.diamonds.forEach((d, k) => {
    // The bumper stops fourteen metres before the rails of the trains, and they are free again when the other end is past them.
    const at = leg.course.when(d - 14)
    const over = leg.course.when(d + 11)
    const on = begins + unwarp(out, at) * 1000
    const off = begins + unwarp(out, over) * 1000
    const train = closings(DIAMONDS[k]!.id, on, off + 600000).find((c) => c.arrives - 15000 < off && c.clears + 3000 > on)
    if (train) out.push({ at, late: Math.max((train.clears + 3000 - on) / 1000, EASE + 2) })
  })
  if (holds.size > 500) holds.clear()
  holds.set(key, (list = out))
  return list
}

/** Seconds of the round that a car has done, so many seconds after the round began. */
function warp(list: readonly Hold[], x: number): number {
  let from = 0 // when the last hold was over, and how late the car was then
  let late = 0
  for (const h of list) {
    const slow = begin(h, from, late)
    if (x <= slow) break
    const y = x - slow
    const still = h.late - EASE
    if (y < EASE) return h.at - EASE / 2 + y - (y * y) / (2 * EASE)
    if (y < EASE + still) return h.at
    if (y < 2 * EASE + still) return h.at + (y - EASE - still) ** 2 / (2 * EASE)
    from = slow + 2 * EASE + still
    late = from - (h.at + EASE / 2)
  }
  return x - Math.max(0, late - HURRY * (x - from))
}
/** When a car that was so late after its last hold begins to slow down for the next. */
function begin(h: Hold, from: number, late: number): number {
  const goal = h.at - EASE / 2
  const x = (goal + late + HURRY * from) / (1 + HURRY)
  return late - HURRY * (x - from) > 0 ? x : goal
}
/** The other way round: when the car has done so many seconds of the round. */
function unwarp(list: readonly Hold[], s: number): number {
  let lo = s
  let hi = s + list.reduce((t, h) => t + h.late, 0) + 1
  for (let k = 0; k < 30; k++) {
    const m = (lo + hi) / 2
    if (warp(list, m) < s) lo = m
    else hi = m
  }
  return hi
}

// Now -----------------------------------------------------------------------------------------------------------------

export interface Trolley {
  id: string
  line: Line | 'barn'
  car: TrolleyCar
  /** A way of public/data/rail/ways.bin, and the metres along it of the middle of the car. */
  way: string
  metres: number
  /** The car's second end points along the way. */
  turned: boolean
  /** Its second end leads: that one has the headlight on, the other its red lamps. */
  second: boolean
  /** Metres a second along the way; below zero on the way out of the barn. */
  speed: number
  doing: 'running' | 'boarding' | 'resting' | 'stored'
  /** 0 shut, 1 open. */
  doors: number
  /** The stop where it stands, or the next one. */
  stop: string
  /** The gong is struck at this moment: twice before a car moves off. */
  gong: boolean
}

const erasOn = (date: number): Era[] => ERAS.filter((_, i) => date >= eraDays[i]![0] && date < eraDays[i]![1])

/** Cars in the barn on a date, in the order in which they are sent out. While no line runs, those that are still kept. */
function roster(date: number, serves: boolean): TrolleyCar[] {
  const year = new Date(date * 86400000).getUTCFullYear()
  const here = CARS.filter((c) => (serves ? c.years.some(([a, b]) => year >= a && year < b) : c.years.at(-1)![1] === ON))
  return here.map((c, k) => [c, hash01(date, k, 7) + k * 0.06] as const).sort((a, b) => a[1] - b[1]).map((x) => x[0])
}

interface Day {
  /** Number of the date and the moment of its midnight. */
  date: number
  midnight: number
  weekday: number
  eras: readonly Era[]
  cars: readonly TrolleyCar[]
}
const days = new Map<number, Day>()
/** The day of a moment, or the one before it. Kept by the hour: the calendar is slow, and sounds ask for many moments. */
function dayAt(ms: number, back: 0 | 1): Day {
  const key = Math.floor(ms / 3600000) * 2 + back
  const known = days.get(key)
  if (known) return known
  const p = localParts(ms)
  const date = dayNumber(p.year, p.month, p.day) - back
  const d = new Date(date * 86400000)
  const midnight = fromLocal(d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate(), 12) - 43200000
  const eras = erasOn(date)
  const day = { date, midnight, weekday: d.getUTCDay(), eras, cars: roster(date, eras.length > 0) }
  if (days.size > 200) days.clear()
  days.set(key, day)
  return day
}

/** Doors open after a second at the stop and close three seconds before the car moves. */
const doorsAt = (since: number, left: number): number => Math.max(0, Math.min(1, (since - 1) / 1.6, (left - 3) / 1.6))
const gongAt = (left: number): boolean => (left >= 1.1 && left < 1.4) || (left >= 0.5 && left < 0.8)

/** Where a car is, so many seconds after the first of these legs began. */
function follow(legs: readonly Leg[], x: number): Omit<Trolley, 'id' | 'line' | 'car'> {
  let i = legs.length - 1
  while (i > 0 && x < legs[i]!.begin) i--
  const { way, against, turned, course, begin, rest, stops } = legs[i]!
  const s = x - begin
  const at = course.at(s)
  const to = course.s[course.s.length - 1]!
  // A ring goes on where it began; a car that comes out of the barn counts from the shed.
  const metres = against ? stops.at(-1)![1] + to - at.metres : at.metres % WAY[way]!
  const base = { way, metres, turned, second: turned !== against, speed: against ? -at.speed : at.speed }
  if (s >= course.lasts) {
    const left = course.lasts + rest - s
    return { ...base, stop: stops.at(-1)![0], doing: 'resting', doors: way === 'barn' ? 0 : doorsAt(s - course.lasts, left), gong: rest > 0 && gongAt(left) }
  }
  const next = against ? stops[0]! : (stops.find((q) => q[1] >= at.metres - 0.5) ?? stops.at(-1)!)
  if (at.speed > 0.01) return { ...base, stop: next[0], doing: 'running', doors: 0, gong: false }
  // Standing at a stop: how long already, and how long yet. The first and the last moment of a ride count as neither.
  const { t, s: m } = course
  let k = 0
  while (k < t.length - 2 && t[k + 1]! <= s) k++
  if (m[k + 1] !== m[k]) return { ...base, stop: next[0], doing: 'running', doors: 0, gong: false }
  const left = t[k + 1]! - s
  return { ...base, stop: next[0], doing: 'boarding', doors: doorsAt(s - t[k]!, left), gong: gongAt(left) }
}

let seen: { ms: number; list: readonly Trolley[] } | null = null
/** Every trolley car at a moment: on its line when the line ran on this date, in the barn otherwise. */
export function trolleys(ms: number): readonly Trolley[] {
  if (seen?.ms === ms) return seen.list
  const out: Trolley[] = []
  const today = dayAt(ms, 0)
  // Service runs past midnight, so yesterday's cars may still be out.
  const yesterday = dayAt(ms, 1)
  for (const day of [today, yesterday]) {
    let first = 0
    for (const era of day.eras) {
      const gap = era.every(day.weekday) * 60
      const plan = planOf(era.ring, era.round)
      const wait = lag(era.line, gap)
      const n = Math.round(plan.seconds / gap)
      const before = lasting(plan.out)
      for (let k = 0; k < n; k++) {
        const hours = era.hours(day.weekday, k)
        if (!hours) continue
        const [open, close] = hours
        const car = day.cars[(first + k) % day.cars.length]!
        const start = open * 3600 + k * gap + wait
        const working = Math.max(1, Math.ceil((close * 3600 - start) / plan.seconds)) * plan.seconds
        const x = (ms - day.midnight) / 1000 - start
        if (x < -before || x >= working + lasting(plan.home)) continue
        let where
        if (x < 0) where = follow(plan.out, x + before)
        else if (x >= working) where = follow(plan.home, x - working)
        else {
          const y = x % plan.seconds
          const list = era.line === 'riverfront' ? holdsOf(plan.round[0]!, day.midnight + (start + x - y) * 1000) : []
          where = follow(plan.round, list.length ? warp(list, y) : y)
          if (list.length) where.speed *= (warp(list, y + 0.05) - warp(list, y - 0.05)) * 10
        }
        out.push({ id: `trolley-${era.line}-${k}-${day.date}`, line: era.line, car, ...where })
      }
      first += n
    }
  }
  // When no line runs one waits on the loop behind the barn, always the same, and the others stand one behind the other in the
  // shed, as many as fit on this track. On days with service the track is kept free, and the cars that stay in are on others.
  const idle = today.eras.length || yesterday.eras.length ? [] : today.cars
  const outside = CARS.find((c) => idle.includes(c))
  const stored = { line: 'barn', way: 'barn', turned: false, second: false, speed: 0, doing: 'stored', doors: 0, stop: 'Car barn', gong: false } as const
  if (outside) out.push({ ...stored, id: `trolley-barn-${outside.number}`, car: outside, metres: (file.shed[1] + WAY.barn!) / 2 })
  let at = file.shed[1] - 4.5
  for (const car of idle) {
    if (car === outside) continue
    at -= LENGTH[car.type] / 2
    if (at - LENGTH[car.type] / 2 < file.shed[0]) break
    out.push({ ...stored, id: `trolley-barn-${car.number}`, car, metres: at })
    at -= LENGTH[car.type] / 2 + 1.2
  }
  seen = { ms, list: out }
  return out
}

/** Whether a stored car stands under the roof of the barn, where nobody outside sees it. */
export const inShed = (t: Trolley): boolean => t.line === 'barn' && t.metres < file.shed[1]

/** One car at another moment, or null when it is not there then. */
export const trolleyAt = (id: string, ms: number): Trolley | null => trolleys(ms).find((t) => t.id === id) ?? null

// In words ------------------------------------------------------------------------------------------------------------

export const LINE_NAMES: Record<Line, string> = { main: 'Main Street Line', riverfront: 'Riverfront Loop', madison: 'Madison Avenue Line' }

/** Lines with cars in service at a moment. */
export function running(ms: number): Line[] {
  const on = new Set(trolleys(ms).filter((t) => t.line !== 'barn').map((t) => t.line as Line))
  return (['main', 'riverfront', 'madison'] as const).filter((l) => on.has(l))
}

const LAST = dayNumber(2024, 8, 18)
const FIRST = dayNumber(1993, 4, 29)

/** What to say of the trolley on this date, in one or two plain sentences. */
export function trolleyNote(ms: number): string {
  const { date, eras } = dayAt(ms, 0)
  if (date >= LAST) return 'No trolley has carried passengers since August 18, 2024. Four cars are being made ready; the restart planned for December 15, 2026 was put off without a new date, and a bus runs instead. Go back to a date before that, and they run.'
  if (date < FIRST) return 'The first car ran on Main Street on April 29, 1993.'
  const lines = eras.map((e) => LINE_NAMES[e.line])
  if (!lines.length) return 'All trolleys stood still from June 11, 2014 to April 30, 2018, after two cars had caught fire.'
  return `${lines.join(', ')}: hours and intervals of that time; the exact minutes are made up.`
}

const BUILT: Record<TrolleyType, string> = {
  w2: 'a Melbourne tram of type W2 from the 1920s',
  gomaco: 'a double-truck Birney car, built new in Iowa in the old style',
  birney: 'a small car on a single truck',
}

/** What one car is and does, for a caption. */
export function tellTrolley(t: Trolley, ms: number): string {
  const { car } = t
  const built = car.type === 'birney' && car.number !== '1979' ? 'a single-truck tram from Porto in Portugal' : BUILT[car.type]
  const what = `Number ${car.number}, ${built}, ${LIVERIES[car.livery]}.`
  if (t.line === 'barn') return `${what} ${trolleyNote(ms)}`
  const does = t.doing === 'running' ? `Next stop ${t.stop}, at ${Math.max(1, Math.round(Math.abs(t.speed) * 2.237))} mph` : t.doing === 'boarding' ? `Boarding at ${t.stop}` : `Resting at ${t.stop}`
  return `${what} ${LINE_NAMES[t.line]}. ${does}.`
}

export function trolleyReading(ms: number): Reading {
  const list = trolleys(ms)
  const out = list.filter((t) => t.line !== 'barn')
  const basis: Basis = out.length ? 'reconstructed' : 'observed'
  return { label: 'Main Street Trolley', value: out.length ? `${out.length} car${out.length === 1 ? '' : 's'} out` : 'In the barn', basis, note: trolleyNote(ms) }
}
