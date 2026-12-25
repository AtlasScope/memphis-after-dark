/**
 * Road traffic in Memphis as numbers: how many vehicles an hour, how fast, how long the queues. Pure functions of the time
 * and the levers; nothing is drawn here.
 *
 * What this rests on. Counted: vehicles a day on every main road, how a day, a week and a year breathe, the holidays, and the
 * months in 2021 when the I-40 bridge was shut (`roadTables.ts`). Computed from that with published formulas:
 *   speed on a full motorway    Bureau of Public Roads, 1964: free speed / (1 + 0.15 (flow / capacity)^4)
 *   waiting at a signal         Webster, 1958: C (1 - g/C)^2 / 2 (1 - (g/C) x)
 *   queue before a bottleneck   deterministic point queue: what arrives and does not get through waits
 *   rain, fog and snow          Federal Highway Administration, Road Weather Management Program: ranges for speed, capacity
 *                               and volume, of which the middle is taken
 * Assumed, and said so where it happens: how many people share a car, and the hours of schools, hospitals and the hub.
 */
import { clamp, curve, lerp } from '../core/math'
import { zoneOffset } from '../core/time'
import type { City } from './City'
import { tipOff } from './gameNights'
import { DEFAULT_LEVERS, type Levers, type WeatherKind } from './levers'
import { BRIDGE_HOURS, CLOSURE, DAY_FACTOR, HOLIDAYS, HOURS, MONTHS } from './roadTables'
import type { Basis, Channel, Happening, Reading, ViewSpec } from './types'

/** Vehicles an hour. Cars include pickups, vans and motorcycles; trucks have one body, rigs pull a trailer. */
export interface Flow {
  cars: number
  trucks: number
  rigs: number
  all: number
}
export type Bridge = 'i40' | 'i55'
/** On the bridges east leads into Memphis. On streets `in` is towards downtown. */
export type Toward = 'both' | 'east' | 'west' | 'in' | 'out'

/** A stretch of road as the counts describe it. */
export interface Way {
  kind: 'motorway' | 'street'
  /** Vehicles on an average day, both directions together, and the share of them that are single trucks and rigs. */
  aadt: number
  trucks: number
  rigs: number
  /** Lanes for each direction, limit in miles an hour, signals in a mile. */
  lanes: number
  mph: number
  signals?: number
}

const HOUR = 3600000
const DAY = 24 * HOUR
const L0: Readonly<Levers> = DEFAULT_LEVERS

// ---- the calendar -----------------------------------------------------------------------------------------------

// The waveform on the tape asks for thousands of moments and the browser's calendar is slow. The offset from Greenwich
// only changes on the hour.
const offsets = new Map<number, number>()
function offsetAt(ms: number): number {
  const k = Math.floor(ms / HOUR)
  let o = offsets.get(k)
  if (o === undefined) {
    if (offsets.size > 50000) offsets.clear()
    o = zoneOffset(k * HOUR)
    offsets.set(k, o)
  }
  return o
}

export type Holiday = keyof typeof HOLIDAYS
export interface RoadDay {
  /** Local days since 1970. */
  index: number
  year: number
  month: number
  date: number
  /** 0 is Sunday. */
  weekday: number
  /** Row of the hourly tables: Monday to Thursday, Friday, Saturday, Sunday. */
  row: 0 | 1 | 2 | 3
  holiday: Holiday | null
  /** Public schools have lessons. */
  school: boolean
}

const days = new Map<number, RoadDay>()
/** What kind of day it is on the roads. */
export function roadDay(index: number): RoadDay {
  let d = days.get(index)
  if (!d) {
    const t = new Date(index * DAY)
    const [year, month, date, weekday] = [t.getUTCFullYear(), t.getUTCMonth() + 1, t.getUTCDate(), t.getUTCDay()]
    const row = weekday === 0 ? 3 : weekday === 6 ? 2 : weekday === 5 ? 1 : 0
    d = { index, year, month, date, weekday, row, holiday: holidayOn(year, month, date, weekday), school: false }
    d.school = schoolOn(d)
    if (days.size > 5000) days.clear()
    days.set(index, d)
  }
  return d
}

/** The special day whose count of 2023 fits, or null. Nobody published 1 January, which takes the numbers of Labor Day. */
function holidayOn(year: number, month: number, date: number, weekday: number): Holiday | null {
  const nth = Math.ceil(date / 7)
  if (month === 1) return date === 1 ? 'labor' : weekday === 1 && nth === 3 ? 'juneteenth' : null
  if (month === 5) return weekday === 1 && date > 24 ? 'memorial' : null
  if (month === 6) return date === 19 && year > 2020 ? 'juneteenth' : null
  if (month === 7) return date === 4 ? 'july4' : null
  if (month === 9) return weekday === 1 && nth === 1 ? 'labor' : null
  if (month === 11) {
    const first = (4 - ((weekday - date + 1 + 35) % 7) + 7) % 7 // days from the 1st to the first Thursday
    const feast = first + 22
    return date === feast ? 'thanksgiving' : date === feast - 1 ? 'thanksgivingEve' : date === feast + 1 ? 'blackFriday' : date === feast + 3 ? 'thanksgivingSunday' : null
  }
  if (month === 12) {
    if (date === 24) return 'christmasEve'
    if (date === 25) return 'christmas'
    if (date === 26) return 'boxingDay'
    if (date === 31) return 'newYearsEve'
    // The last working day before the feast is one of the fullest of the year.
    const last = weekday === 5 ? date >= 21 && date <= 23 : date === 23 && weekday > 0 && weekday < 5
    return last ? 'beforeChristmas' : null
  }
  return null
}

/** Memphis-Shelby County Schools: lessons from early August to late May, two weeks off at the turn of the year, a week in March. */
function schoolOn(d: RoadDay): boolean {
  if (d.weekday === 0 || d.weekday === 6 || (d.holiday && d.holiday !== 'beforeChristmas')) return false
  const md = d.month * 100 + d.date
  return (md >= 803 || md <= 520) && !(md >= 1221 || md <= 104) && !(md >= 315 && md <= 321) && !(md >= 1123 && md <= 1128)
}

/** Local day and hour of a moment. */
export function roadClock(ms: number): { day: RoadDay; hour: number } {
  const w = ms + offsetAt(ms)
  const index = Math.floor(w / DAY)
  return { day: roadDay(index), hour: (w - index * DAY) / HOUR }
}
/** Seconds by which local time is behind universal time. */
export const roadZone = (ms: number): number => -offsetAt(ms) / 1000

/** The moment a local day reaches an hour; hours may lie outside 0 to 24. */
export function roadMoment(index: number, hour: number): number {
  const w = index * DAY + hour * HOUR
  return w - offsetAt(w - offsetAt(w))
}

// ---- how a day breathes -----------------------------------------------------------------------------------------

export type Profile = keyof typeof HOURS
/** How much of its usual load freight keeps on a holiday compared with cars. */
const FREIGHT_ON_HOLIDAYS = 0.72

/** Vehicles in one clock hour of a day, for each vehicle of the yearly average day. Hours run over midnight. */
function hourly(p: Profile, day: RoadDay, hour: number): number {
  if (hour < 0) return hourly(p, roadDay(day.index - 1), hour + 24)
  if (hour > 23) return hourly(p, roadDay(day.index + 1), hour - 24)
  const month = MONTHS[day.month - 1]! / 1000
  if (day.holiday) {
    const [level, share] = HOLIDAYS[day.holiday]
    if (p === 'trucks') return ((HOURS.trucks[0]![hour]! * level) / 1e7) * (level < 900 ? FREIGHT_ON_HOLIDAYS : 1) * month
    return ((share[hour]! * level) / 1e7) * month
  }
  return ((HOURS[p][day.row]![hour]! * DAY_FACTOR[p][day.row]!) / 1e7) * month
}

/** Vehicles an hour for each vehicle of the average day. The counts are totals of whole hours, taken here for their middle. */
export function rate(p: Profile, ms: number): number {
  const { day, hour } = roadClock(ms)
  const h = Math.floor(hour - 0.5)
  return lerp(hourly(p, day, h), hourly(p, day, h + 1), hour - 0.5 - h)
}

/** Share of cars that drive towards downtown, 0 to 1. */
export function inwardShare(kind: Way['kind'], ms: number): number {
  const all = kind === 'motorway' ? rate('motorway', ms) : rate('street', ms)
  if (roadClock(ms).day.holiday) return 0.5
  return clamp((0.5 * rate(kind === 'motorway' ? 'motorwayIn' : 'streetIn', ms)) / Math.max(all, 1e-6), 0.3, 0.72)
}

/** What weather does to free speed, to the number that fits through, and to the wish to drive. */
const WEATHER: Record<WeatherKind, readonly [speed: number, capacity: number, volume: number]> = {
  clear: [1, 1, 1],
  fair: [1, 1, 1],
  overcast: [1, 1, 1],
  rain: [0.93, 0.92, 0.93],
  storm: [0.88, 0.8, 0.86],
  fog: [0.89, 0.88, 0.97],
  // Snow is rare here and there are few ploughs: the far end of the published range.
  snow: [0.6, 0.74, 0.56],
}
export const weatherOnRoads = (w: WeatherKind): { speed: number; capacity: number; volume: number } => ({ speed: WEATHER[w][0], capacity: WEATHER[w][1], volume: WEATHER[w][2] })

/** Without power people stay near home; those who drive find every dark signal treated as an all-way stop. */
const outageVolume = (l: Readonly<Levers>) => 1 - 0.35 * clamp(l.outage)

// ---- the two bridges --------------------------------------------------------------------------------------------

export const BRIDGE_NAMES: Record<Bridge, string> = { i40: 'I-40 bridge', i55: 'I-55 bridge' }
/** Lanes each way, limit, and vehicles a lane passes in an hour if all were cars. The old bridge has narrow lanes and no shoulder. */
const DECK: Record<Bridge, { lanes: number; mph: number; perLane: number }> = { i40: { lanes: 3, mph: 65, perLane: 2050 }, i55: { lanes: 2, mph: 55, perLane: 1750 } }

/** Vehicles a day by year where the states published them, both directions; today's numbers are the base of the hourly table. */
const YEARS: Record<Bridge, readonly (readonly [number, number])[]> = {
  i40: [
    [1973, 14000],
    [1985, 28300],
    [2004, 54400],
    [2020, 44000],
    [2026, 44000],
  ],
  i55: [
    [1950, 9000],
    [1985, 23100],
    [2005, 50800],
    [2020, 40000],
    [2026, 47000],
  ],
}
const yearly = (b: Bridge, year: number) => (year < (b === 'i40' ? 1973.6 : 1949.95) ? 0 : curve(YEARS[b], year) / curve(YEARS[b], 2026))

/** The closure of 2021, from the first police car to the last lane reopened (Memphis time). */
export const CLOSURE_2021 = {
  from: Date.UTC(2021, 4, 11, 19, 5),
  /** Lanes in West Memphis were rearranged and the queue shrank from an hour to a quarter of one. */
  eased: Date.UTC(2021, 5, 9, 17),
  eastbound: Date.UTC(2021, 7, 1, 2),
  until: Date.UTC(2021, 7, 2, 18),
} as const
const in2021 = (ms: number) => ms >= CLOSURE_2021.from && ms < CLOSURE_2021.until

/** Shares of the cars and of the trucks of a shut bridge that take the other one; the rest stays away. From May 2021. */
const DIVERTED = (() => {
  const { before, during } = CLOSURE
  const [a, at] = before.i40
  const [b, bt] = before.i55
  const [c, ct] = during.i55
  return { cars: (c * (1 - ct / 100) - b * (1 - bt / 100)) / (a * (1 - at / 100)), trucks: ((c * ct) / 100 - (b * bt) / 100) / ((a * at) / 100) }
})()
/**
 * Vehicles an hour that got through eastbound during the closure, before and after 9 June 2021, fitted to the delays then
 * published: an hour more than usual on the afternoon of 12 May, 35 minutes westbound, a quarter of an hour after 9 June.
 * The model gives 30 to 40 minutes for that morning, when 55 were published.
 */
const THROUGH = { first: 1940, eased: 2100, west: 1.09 } as const

const mean = (b: Bridge, k: 0 | 1 | 2) => {
  const t = BRIDGE_HOURS[b]
  const sum = (row: 0 | 1 | 2 | 3) => (t[row]![k]! as readonly number[]).reduce((x, y) => x + y, 0)
  return (4 * sum(0) + sum(1) + sum(2) + sum(3)) / 7
}
const DAILY: Record<Bridge, readonly [number, number, number]> = { i40: [mean('i40', 0), mean('i40', 1), mean('i40', 2)], i55: [mean('i55', 0), mean('i55', 1), mean('i55', 2)] }

/** Everybody who wants to cross on this bridge while both are open, by class, both directions. */
function usual(b: Bridge, ms: number): [number, number, number] {
  const { day } = roadClock(ms)
  const y = yearly(b, day.year + (day.month - 1) / 12)
  const cars = rate('motorway', ms) * y
  const trucks = rate('trucks', ms) * y
  const [c, s, r] = DAILY[b]
  if (in2021(ms)) {
    // The base of that year: other volumes and more trucks than today.
    const [all, pct] = CLOSURE.before[b]
    const heavy = (all * pct) / 100
    return [rate('motorway', ms) * (all - heavy), rate('trucks', ms) * heavy * 0.12, rate('trucks', ms) * heavy * 0.88]
  }
  return [c * cars, s * trucks, r * trucks]
}

const open = (b: Bridge, l: Readonly<Levers>) => (b === 'i40' ? l.i40 : l.i55)
const side = (t: Toward): 'both' | 'east' | 'west' => (t === 'in' ? 'east' : t === 'out' ? 'west' : t)

/** Who wants to cross on a bridge, given which of the two are open. */
export function bridgeDemand(b: Bridge, toward: Toward, ms: number, l: Readonly<Levers> = L0): Flow {
  if (!open(b, l)) return { cars: 0, trucks: 0, rigs: 0, all: 0 }
  const other: Bridge = b === 'i40' ? 'i55' : 'i40'
  let [cars, trucks, rigs] = usual(b, ms)
  if (!open(other, l)) {
    const [c, s, r] = usual(other, ms)
    cars += c * DIVERTED.cars
    trucks += s * DIVERTED.trucks
    rigs += r * DIVERTED.trucks
  }
  const v = WEATHER[l.weather][2] * outageVolume(l)
  const s = side(toward)
  const east = s === 'both' ? 1 : s === 'east' ? inwardShare('motorway', ms) : 1 - inwardShare('motorway', ms)
  const half = s === 'both' ? 1 : 0.5
  // Freight does not stay at home for a shower.
  const f = { cars: cars * v * east, trucks: trucks * (0.5 + 0.5 * v) * half, rigs: rigs * (0.5 + 0.5 * v) * half, all: 0 }
  f.all = f.cars + f.trucks + f.rigs
  return f
}

/** Vehicles an hour that fit through one direction. Every truck takes the room of two cars. */
export function bridgeCapacity(b: Bridge, toward: 'east' | 'west', ms: number, l: Readonly<Levers> = L0): number {
  const d = DECK[b]
  const f = bridgeDemand(b, toward, ms, l)
  const heavy = f.all > 0 ? (f.trucks + f.rigs) / f.all : 0.3
  const free = (d.lanes * d.perLane * WEATHER[l.weather][1]) / (1 + heavy)
  const alone = !open(b === 'i40' ? 'i55' : 'i40', l)
  // With both interstates on one bridge the ramps at its ends decide, not its lanes. They were rebuilt a little in June 2021.
  if (!alone || b === 'i40') return free
  return Math.min(free, (toward === 'west' ? THROUGH.west : 1) * (in2021(ms) && ms < CLOSURE_2021.eased ? THROUGH.first : THROUGH.eased) * WEATHER[l.weather][1])
}

export interface Crossing {
  bridge: Bridge
  toward: 'east' | 'west'
  open: boolean
  /** Who wants to cross and who gets through, vehicles an hour. */
  demand: number
  flow: number
  /** Vehicles waiting before the bridge, minutes they wait, and metres of road they fill in each lane. */
  waiting: number
  minutes: number
  metres: number
  /** Speed on the bridge itself, miles an hour. */
  mph: number
}

const STEP = 10 / 60
const queues = new Map<string, Float32Array>()
const queueKey = (b: Bridge, toward: string, index: number, l: Readonly<Levers>) => `${b}${toward}${index}${l.i40 ? 1 : 0}${l.i55 ? 1 : 0}${l.weather}${l.outage.toFixed(2)}`

/** Vehicles waiting every ten minutes from three in the morning, when the road is empty enough to start from nothing. */
function queueOf(b: Bridge, toward: 'east' | 'west', index: number, l: Readonly<Levers>): Float32Array {
  const key = queueKey(b, toward, index, l)
  let q = queues.get(key)
  if (!q) {
    q = new Float32Array(145)
    for (let k = 1; k <= 144; k++) {
      const ms = roadMoment(index, 3 + (k - 0.5) * STEP)
      const started = in2021(ms) || ms < CLOSURE_2021.from || ms > CLOSURE_2021.from + DAY
      q[k] = started ? Math.max(0, q[k - 1]! + (bridgeDemand(b, toward, ms, l).all - bridgeCapacity(b, toward, ms, l)) * STEP) : 0
    }
    if (queues.size > 400) queues.clear()
    queues.set(key, q)
  }
  return q
}

/** One bridge in one direction at a moment. */
export function crossing(b: Bridge, toward: 'east' | 'west', ms: number, l: Readonly<Levers> = L0): Crossing {
  const isOpen = open(b, l)
  if (!isOpen) return { bridge: b, toward, open: false, demand: 0, flow: 0, waiting: 0, minutes: 0, metres: 0, mph: 0 }
  const { day, hour } = roadClock(ms)
  const late = hour < 3
  const q = queueOf(b, toward, late ? day.index - 1 : day.index, l)
  const x = clamp(((late ? hour + 24 : hour) - 3) / STEP, 0, 144)
  const k = Math.min(Math.floor(x), 143)
  const waiting = lerp(q[k]!, q[k + 1]!, x - k)
  const demand = bridgeDemand(b, toward, ms, l).all
  const capacity = bridgeCapacity(b, toward, ms, l)
  const flow = waiting > 5 ? capacity : Math.min(demand, capacity)
  const d = DECK[b]
  const lanesFull = (d.lanes * d.perLane * WEATHER[l.weather][1]) / 1.3
  return {
    bridge: b,
    toward,
    open: true,
    demand,
    flow,
    waiting,
    minutes: (waiting / capacity) * 60,
    metres: (waiting * 14) / d.lanes,
    mph: waiting > 5 ? Math.min(38, d.mph) : bprSpeed(d.mph * WEATHER[l.weather][0], flow, lanesFull),
  }
}

/** What crosses a bridge at a moment, by class. */
export function bridgeFlow(b: Bridge, toward: Toward, ms: number, l: Readonly<Levers> = L0): Flow {
  const s = side(toward)
  if (s === 'both') {
    const [x, y] = [bridgeFlow(b, 'east', ms, l), bridgeFlow(b, 'west', ms, l)]
    return { cars: x.cars + y.cars, trucks: x.trucks + y.trucks, rigs: x.rigs + y.rigs, all: x.all + y.all }
  }
  const f = bridgeDemand(b, s, ms, l)
  if (l.i40 && l.i55) return f // neither bridge ever fills while the other is open
  const k = f.all > 0 ? crossing(b, s, ms, l).flow / f.all : 0
  return { cars: f.cars * k, trucks: f.trucks * k, rigs: f.rigs * k, all: f.all * k }
}

// ---- formulas ---------------------------------------------------------------------------------------------------

/** Bureau of Public Roads: speed on a road that fills up. */
export const bprSpeed = (free: number, flow: number, capacity: number) => free / (1 + 0.15 * (flow / Math.max(capacity, 1)) ** 4)

/** Webster: mean seconds a vehicle loses at a signal, from cycle and green in seconds, flow and saturation flow an hour. */
export function signalDelay(cycle: number, green: number, flow: number, saturation = 1800): number {
  const g = clamp(green / cycle, 0.05, 1)
  const x = clamp(flow / (saturation * g), 0, 0.96)
  return (cycle * (1 - g) ** 2) / (2 * (1 - g * x))
}
/** Vehicles standing in one lane when its light turns green. */
export const signalQueue = (cycle: number, green: number, flow: number) => (flow / 3600) * Math.max(cycle - green, 0)
/** Mean seconds lost where every road has to stop: a car is served every four seconds or so. */
export const allWayDelay = (flow: number, share = 0.5) => 4.5 + 9 * clamp(flow / Math.max(share, 0.1) / 900, 0, 1) ** 2 * 3

// ---- any road ---------------------------------------------------------------------------------------------------

export function wayFlow(w: Way, toward: Toward, ms: number, l: Readonly<Levers> = L0): Flow {
  const v = WEATHER[l.weather][2] * outageVolume(l)
  const s = side(toward)
  const share = s === 'both' ? 1 : s === 'east' ? inwardShare(w.kind, ms) : 1 - inwardShare(w.kind, ms)
  const half = s === 'both' ? 1 : 0.5
  const cars = w.aadt * (1 - w.trucks - w.rigs) * rate(w.kind === 'motorway' ? 'motorway' : 'street', ms) * v * share
  const heavy = w.aadt * rate('trucks', ms) * (0.5 + 0.5 * v) * half
  return { cars, trucks: heavy * w.trucks, rigs: heavy * w.rigs, all: cars + heavy * (w.trucks + w.rigs) }
}

/** Mean speed, stops included, in miles an hour. Without power every signal turns into a stop for everybody. */
export function waySpeed(w: Way, toward: 'in' | 'out', ms: number, l: Readonly<Levers> = L0, dark = false): number {
  const [slow, less] = WEATHER[l.weather]
  const flow = wayFlow(w, toward, ms, l).all
  if (w.kind === 'motorway') return bprSpeed(w.mph * slow, flow, (w.lanes * 2100 * less) / (1 + w.trucks + w.rigs))
  const free = bprSpeed(w.mph * slow * 0.95, flow, w.lanes * 900 * less)
  const lost = dark ? allWayDelay(flow / w.lanes) + 5 : signalDelay(110, 50, flow / w.lanes, 1800 * less) * 0.55
  const mile = 3600 / free + (w.signals ?? 2) * lost
  return 3600 / mile
}

/** Roads people ask for by name: counts of 2024 and 2025, FHWA and TDOT; Riverside Drive counted after it was narrowed. */
export const PLACES = {
  riverside: { name: 'Riverside Drive', kind: 'street', aadt: 4943, trucks: 0.01, rigs: 0, lanes: 1, mph: 25, signals: 1 },
  union: { name: 'Union Avenue in Midtown', kind: 'street', aadt: 34000, trucks: 0.02, rigs: 0.01, lanes: 3, mph: 35, signals: 5 },
  unionDowntown: { name: 'Union Avenue downtown', kind: 'street', aadt: 6500, trucks: 0.02, rigs: 0.004, lanes: 2, mph: 30, signals: 8 },
  poplar: { name: 'Poplar Avenue', kind: 'street', aadt: 28400, trucks: 0.02, rigs: 0.01, lanes: 3, mph: 40, signals: 4 },
  dannyThomas: { name: 'Danny Thomas Boulevard', kind: 'street', aadt: 18400, trucks: 0.03, rigs: 0.02, lanes: 3, mph: 40, signals: 4 },
  crump: { name: 'Crump Boulevard', kind: 'street', aadt: 18000, trucks: 0.04, rigs: 0.09, lanes: 3, mph: 40, signals: 3 },
  lamar: { name: 'Lamar Avenue', kind: 'street', aadt: 27000, trucks: 0.04, rigs: 0.12, lanes: 3, mph: 45, signals: 3 },
  elvisPresley: { name: 'Elvis Presley Boulevard', kind: 'street', aadt: 16000, trucks: 0.02, rigs: 0.01, lanes: 2, mph: 40, signals: 4 },
  second: { name: 'Second Street', kind: 'street', aadt: 5200, trucks: 0.02, rigs: 0.004, lanes: 3, mph: 30, signals: 10 },
  third: { name: 'B.B. King Boulevard', kind: 'street', aadt: 6600, trucks: 0.02, rigs: 0.004, lanes: 3, mph: 30, signals: 10 },
  front: { name: 'Front Street', kind: 'street', aadt: 5500, trucks: 0.02, rigs: 0.003, lanes: 2, mph: 30, signals: 8 },
  beale: { name: 'Beale Street', kind: 'street', aadt: 3000, trucks: 0.01, rigs: 0, lanes: 1, mph: 20, signals: 10 },
  main: { name: 'South Main Street', kind: 'street', aadt: 3400, trucks: 0.01, rigs: 0, lanes: 1, mph: 25, signals: 4 },
  i240: { name: 'I-240 in East Memphis', kind: 'motorway', aadt: 174400, trucks: 0.03, rigs: 0.064, lanes: 5, mph: 55 },
  midtown: { name: 'I-40 and I-240 in Midtown', kind: 'motorway', aadt: 107400, trucks: 0.03, rigs: 0.09, lanes: 4, mph: 55 },
} as const satisfies Record<string, Way & { name: string }>
export type RoadPlace = keyof typeof PLACES

/** Vehicles an hour by class on a bridge, a named road or any stretch with a count. */
export function flow(at: Bridge | RoadPlace | Way, toward: Toward, ms: number, l: Readonly<Levers> = L0): Flow {
  if (at === 'i40' || at === 'i55') return bridgeFlow(at, toward, ms, l)
  if (typeof at === 'string') {
    if ((at === 'riverside' || at === 'beale') && shut(at, ms, l)) return { cars: 0, trucks: 0, rigs: 0, all: 0 }
    return wayFlow(PLACES[at], toward, ms, l)
  }
  return wayFlow(at, toward, ms, l)
}

/** Mean speed in miles an hour, stops included. */
export function speed(at: Bridge | RoadPlace | Way, toward: 'in' | 'out', ms: number, l: Readonly<Levers> = L0): number {
  if (at === 'i40' || at === 'i55') return crossing(at, toward === 'in' ? 'east' : 'west', ms, l).mph
  return waySpeed(typeof at === 'string' ? PLACES[at] : at, toward, ms, l, l.outage > 0.4)
}

/** Vehicles on the move in the whole city at a moment: the counts of all main roads, spread over the hours, over speed. */
export function moving(ms: number, l: Readonly<Levers> = L0): number {
  return 584000 * rate('street', ms) * WEATHER[l.weather][2] * outageVolume(l)
}

// ---- streets that close -----------------------------------------------------------------------------------------

export type Closed = 'i40' | 'i55' | 'riverside' | 'beale' | 'bealeNewYear' | 'southMain'
/** Riverside Drive, Beale to Georgia: eleven at night to six in the morning after Friday, Saturday and Sunday. */
const RIVERSIDE_SINCE = Date.UTC(2026, 8, 4, 12)

/** Whether a road is shut to cars at a moment. */
export function shut(what: Closed, ms: number, l: Readonly<Levers> = L0): boolean {
  const { day, hour } = roadClock(ms)
  // The small hours belong to the evening before.
  const eve = hour < 6 ? roadDay(day.index - 1) : day
  const h = hour < 6 ? hour + 24 : hour
  switch (what) {
    case 'i40':
      return !l.i40
    case 'i55':
      return !l.i55
    case 'riverside':
      return ms > RIVERSIDE_SINCE && (eve.weekday === 5 || eve.weekday === 6 || eve.weekday === 0) && h >= 23
    case 'beale':
      // Second to Danny Thomas: every evening from Friday to Sunday, and whenever the street has a feast.
      return ((eve.weekday === 5 || eve.weekday === 6 || eve.weekday === 0) && h >= 20 && h < 29.5) || shut('bealeNewYear', ms, l)
    case 'bealeNewYear': {
      const md = eve.month * 100 + eve.date
      return md === 1231 || md === 1230 || (l.event === 'newyear' && h >= 14)
    }
    case 'southMain':
      // Under the railway bridge between East Carolina and Crump, for repairs, "until further notice" in December 2026.
      return ms > Date.UTC(2026, 10, 15) && ms < Date.UTC(2027, 5, 1)
  }
}

// ---- crowds on wheels -------------------------------------------------------------------------------------------

/** Cars an hour that drive to and away from a place because of what happens there. */
export interface Pulse {
  coming: number
  leaving: number
}
/** A smooth hump of area 1 between two hours. */
function hump(h: number, a: number, b: number, lean = 0.5): number {
  const x = (h - a) / (b - a)
  if (x <= 0 || x >= 1) return 0
  // A beta density whose peak sits at `lean`.
  const p = 1 + 4 * lean
  const q = 5 - 4 * lean
  const [i, j] = [p - 1, q - 1]
  const top = (i / (i + j)) ** i * (j / (i + j)) ** j
  return ((x ** i * (1 - x) ** j) / top) * (1.88 / (b - a))
}

const games = new Map<number, number | null>()
/** Hour of the tip-off on a day, kept because it is asked thousands of times. */
function gameOn(d: RoadDay, l: Readonly<Levers>): number | null {
  const key = d.index * 2 + (l.event === 'grizzlies' ? 1 : 0)
  let h = games.get(key)
  if (h === undefined) {
    if (games.size > 5000) games.clear()
    games.set(key, (h = tipOff({ year: d.year, month: d.month, day: d.date }, l.event)))
  }
  return h
}

export const ARENA = { people: 17000, perCar: 2.4, byCar: 0.9, game: 2.4 } as const
export const ARENA_CARS = (ARENA.people * ARENA.byCar) / ARENA.perCar

/** Cars to and from FedExForum: they come over two hours and leave within one. */
export function arena(ms: number, l: Readonly<Levers> = L0): Pulse {
  const { day, hour } = roadClock(ms)
  let out: Pulse = { coming: 0, leaving: 0 }
  for (const [d, h] of [
    [day, hour],
    [roadDay(day.index - 1), hour + 24],
  ] as const) {
    const start = gameOn(d, l)
    if (start === null) continue
    const end = start + ARENA.game
    out = { coming: out.coming + ARENA_CARS * hump(h, start - 2, start + 0.35, 0.62), leaving: out.leaving + ARENA_CARS * hump(h, end - 0.25, end + 1.05, 0.34) }
  }
  return out
}

/** Beale Street on the last night of the year: 15,000 people by the organisers' count of 2014, three in a car. */
export function newYear(ms: number, l: Readonly<Levers> = L0): Pulse {
  const { day, hour } = roadClock(ms)
  const h = hour < 9 ? hour + 24 : hour
  const d = hour < 9 ? roadDay(day.index - 1) : day
  if (l.event !== 'newyear' && !(d.month === 12 && d.date === 31)) return { coming: 0, leaving: 0 }
  return { coming: 3600 * hump(h, 17.5, 23.9, 0.62), leaving: 3600 * hump(h, 24.05, 26.4, 0.25) }
}

const NO_DELIVERY = new Set<Holiday>(['memorial', 'july4', 'labor', 'thanksgiving', 'christmas'])
/** Whether parcels are sorted in the night that follows a day. */
function sorts(d: RoadDay): boolean {
  const next = roadDay(d.index + 1)
  return next.weekday !== 0 && !(next.holiday && NO_DELIVERY.has(next.holiday))
}

/** The FedEx hub: 7,000 people for the night sort, 5,000 for the day, 1.1 to a car. No sort on the night after Saturday. */
export function hub(ms: number): Pulse {
  const { day, hour } = roadClock(ms)
  const eve = roadDay(day.index - 1)
  // Nobody sorts on the eve of a day without deliveries.
  const night = (d: RoadDay) => (sorts(d) ? 6400 : 0)
  const dayShift = day.weekday === 0 || day.holiday === 'christmas' ? 0 : 4500
  return {
    coming: night(day) * hump(hour, 21.4, 23.4, 0.55) + dayShift * hump(hour, 8.6, 10.6, 0.5),
    leaving: night(eve) * hump(hour, 2.9, 5.6, 0.45) + dayShift * hump(hour, 14.2, 16.4, 0.4),
  }
}

/** Hospitals of the Medical District turn over at seven and seven. How many come by car is assumed. */
export function hospitals(ms: number): Pulse {
  const { day, hour } = roadClock(ms)
  const n = day.weekday === 0 || day.weekday === 6 || day.holiday ? 1500 : 2400
  return { coming: n * (hump(hour, 6.1, 7.15, 0.6) + 0.6 * hump(hour, 18.2, 19.15, 0.6)), leaving: n * (0.6 * hump(hour, 7, 8, 0.35) + hump(hour, 19, 20, 0.35)) }
}

/** School traffic on local streets, 0 to 1. Bells ring at three different hours so that buses can run three times. */
export function school(ms: number): number {
  const { day, hour } = roadClock(ms)
  if (!day.school) return 0
  const peak = (at: number) => Math.exp(-(((hour - at) / 0.3) ** 2))
  return Math.min(1, peak(6.75) * 0.7 + peak(7.5) + peak(8.4) * 0.6 + peak(14.2) * 0.7 + peak(15.1) + peak(16) * 0.5)
}

// ---- parked cars ------------------------------------------------------------------------------------------------

/** What the people do who park there. */
export type ParkingUse = 'office' | 'home' | 'visit' | 'medical' | 'shop' | 'hotel' | 'arena' | 'hub' | 'church' | 'school' | 'works'
type Row = readonly number[]
/** Percent of the busiest hour, from midnight in steps of two hours: weekdays, then weekends. After Shared Parking, Urban Land Institute, 2020. */
const PARKED: Record<Exclude<ParkingUse, 'arena' | 'hub' | 'church' | 'school' | 'works'>, readonly [Row, Row]> = {
  office: [
    [2, 2, 2, 4, 52, 100, 88, 94, 84, 28, 7, 3, 2],
    [1, 1, 1, 2, 10, 15, 15, 12, 8, 4, 2, 1, 1],
  ],
  home: [
    [100, 100, 100, 98, 86, 74, 68, 65, 71, 79, 86, 94, 100],
    [100, 100, 100, 99, 86, 76, 67, 70, 76, 88, 96, 100, 100],
  ],
  visit: [
    [42, 15, 4, 3, 14, 30, 62, 58, 52, 82, 92, 80, 42],
    [80, 48, 8, 4, 10, 28, 55, 60, 62, 86, 100, 98, 80],
  ],
  medical: [
    [34, 32, 32, 40, 74, 100, 92, 97, 86, 52, 42, 36, 34],
    [30, 28, 28, 34, 50, 55, 55, 55, 50, 42, 36, 32, 30],
  ],
  shop: [
    [3, 2, 2, 4, 18, 68, 95, 96, 88, 88, 70, 26, 3],
    [4, 2, 2, 4, 18, 66, 96, 98, 88, 80, 58, 24, 4],
  ],
  hotel: [
    [100, 100, 100, 96, 80, 60, 56, 58, 64, 74, 80, 94, 100],
    [100, 100, 100, 96, 82, 62, 56, 60, 66, 76, 82, 95, 100],
  ],
}

/** How full parking of a kind is, 0 to 1 of the most it sees in a normal week. */
export function parked(use: ParkingUse, ms: number, l: Readonly<Levers> = L0): number {
  const { day, hour } = roadClock(ms)
  if (use === 'arena') {
    // Those who have come and not left yet, on top of the few of an ordinary day.
    const base = 0.12 + 0.1 * parked('office', ms, l)
    let inside = 0
    for (const [d, h] of [
      [day, hour],
      [roadDay(day.index - 1), hour + 24],
    ] as const) {
      const start = gameOn(d, l)
      if (start === null) continue
      const end = start + ARENA.game
      inside += ease((h - start + 2) / 2.35) * (1 - ease((h - end + 0.25) / 1.3))
    }
    return clamp(base + 0.85 * inside)
  }
  if (use === 'hub') {
    const at = (h: number, d: RoadDay) => {
      const night = sorts(d) ? ease((h - 21.4) / 2) * (1 - ease((h - 26.9) / 2.7)) : 0
      const early = d.weekday === 0 || d.holiday === 'christmas' ? 0 : 0.7 * ease((h - 8.6) / 2) * (1 - ease((h - 14.2) / 2.2))
      return Math.max(night, early)
    }
    return clamp(0.08 + 0.9 * Math.max(at(hour, day), at(hour + 24, roadDay(day.index - 1))))
  }
  if (use === 'church') {
    // Two services on Sunday, Bible study on Wednesday evening, midnight mass
    const sunday = day.weekday === 0 ? Math.max(ease((hour - 8) / 1) * (1 - ease((hour - 9.4) / 0.6)) * 0.7, ease((hour - 9.9) / 1.1) * (1 - ease((hour - 12.1) / 0.9))) : 0
    const evening = (day.weekday === 3 ? 0.35 : 0) + (day.month === 12 && day.date === 24 ? 0.9 : 0)
    return clamp(0.04 + 0.9 * Math.max(sunday, evening * ease((hour - 17.4) / 0.9) * (1 - ease((hour - 19.6) / 1.1))))
  }
  if (use === 'school') return clamp(0.03 + (day.school ? 0.8 * ease((hour - 6.3) / 1.6) * (1 - ease((hour - 14.9) / 2.2)) : 0))
  if (use === 'works') {
    // Three shifts, the first the largest; half of it on Saturday
    const early = day.weekday === 0 || day.holiday ? 0.12 : day.weekday === 6 ? 0.45 : 1
    const first = ease((hour - 5.2) / 1.7) * (1 - ease((hour - 14.4) / 2))
    return clamp((0.1 + 0.26 * (1 - first) + 0.68 * first) * Math.max(early, 0.35))
  }
  // A day runs from four to four, so that Saturday's guests are still Saturday's at two in the morning.
  const d = hour < 4 ? roadDay(day.index - 1) : day
  const rest = d.weekday === 0 || d.weekday === 6 || (d.holiday !== null && d.holiday !== 'thanksgivingEve' && d.holiday !== 'beforeChristmas' && d.holiday !== 'juneteenth')
  const row = PARKED[use][rest ? 1 : 0]
  const k = Math.min(Math.floor(hour / 2), 11)
  let v = lerp(row[k]!, row[k + 1]!, hour / 2 - k) / 100
  if (use === 'visit') v *= d.weekday === 5 ? 1.12 : d.weekday === 0 ? 0.72 : 1
  if (use === 'visit' && (d.holiday === 'christmas' || d.holiday === 'thanksgiving')) v *= 0.35
  if (use === 'office' && rest && d.holiday === 'christmas') v *= 0.3
  if (use === 'shop' && d.holiday === 'christmas') v *= 0.05
  if (use === 'visit' && (l.event === 'newyear' || (d.month === 12 && d.date === 31))) {
    const h = hour < 4 ? hour + 24 : hour
    v = Math.max(v, 0.95 * ease(h / 4 - 4.6) * (1 - ease((h - 24.6) / 3.2)))
  }
  if (use === 'visit') v = Math.max(v, 0.9 * (parked('arena', ms, l) - 0.2))
  if (l.weather === 'snow' && use !== 'home') v *= 0.5
  return clamp(v)
}
const ease = (x: number) => {
  const t = clamp(x)
  return t * t * (3 - 2 * t)
}

// ---- the channel ------------------------------------------------------------------------------------------------

export const ROAD_COLOR = '#F2C14E'
/** Both bridges on a full weekday afternoon. */
const PEAK = 6500

export const ROAD_VIEWS = {
  mBridge: { from: [-700, 420, 95], to: [-150, 897, 45], fov: 44 },
  oldBridges: { from: [-760, -2060, 90], to: [-1480, -1840, 40], fov: 46 },
  riverside: { from: [-250, -1010, 46], to: [-120, -620, 8], fov: 46 },
  arena: { from: [560, -540, 78], to: [820, -730, 18], fov: 50 },
  loop: { from: [3900, 1500, 420], to: [5000, 100, 40], fov: 46 },
  hub: { from: [7850, -10120, 120], to: [7480, -8600, 90], fov: 48 },
  downtown: { from: [1500, -1500, 420], to: [350, 100, 40], fov: 46 },
} as const satisfies Record<string, ViewSpec>

const n = (x: number, step = 10) => (Math.round(x / step) * step).toLocaleString('en-US')

export function roadChannel(city: Pick<City, 'levers'>): Channel {
  const l = city.levers
  const river = (ms: number): Flow => {
    const [a, b] = [bridgeFlow('i40', 'both', ms, l), bridgeFlow('i55', 'both', ms, l)]
    return { cars: a.cars + b.cars, trucks: a.trucks + b.trucks, rigs: a.rigs + b.rigs, all: a.all + b.all }
  }
  /** The longer of the two queues before the I-55 bridge. */
  const jam = (ms: number, b: Bridge = 'i55') => {
    const [e, w] = [crossing(b, 'east', ms, l), crossing(b, 'west', ms, l)]
    return e.minutes >= w.minutes ? e : w
  }

  const readings = (ms: number): Reading[] => {
    const past: Basis = in2021(ms) ? 'reconstructed' : 'simulated'
    const f = river(ms)
    const [a, b] = [bridgeFlow('i40', 'both', ms, l).all, bridgeFlow('i55', 'both', ms, l).all]
    const source = in2021(ms) ? 'Daily counts of spring 2021, spread over the hours as measured.' : 'Counts of 2025 and 2026, spread over the hours as measured on the interstates.'
    const out: Reading[] = []
    if (l.i40 || l.i55)
      out.push({
        label: 'Crossing the river',
        value: `${n(f.all)} vehicles an hour`,
        basis: past,
        note: `${l.i40 ? `I-40 ${n(a)}` : 'I-40 closed'}, ${l.i55 ? `I-55 ${n(b)}` : 'I-55 closed'}. ${source}`,
      })
    else out.push({ label: 'Crossing the river', value: 'nobody', basis: 'simulated', note: 'The next road bridges are 60 miles south at Lula and 100 miles north at Dyersburg.' })
    const only: Bridge | null = l.i40 === l.i55 ? null : l.i40 ? 'i40' : 'i55'
    if (only) {
      const q = jam(ms, only)
      out.push({
        label: `Waiting at the ${BRIDGE_NAMES[only]}`,
        value: q.waiting < 20 ? 'no queue' : `${n(q.waiting, 50)} vehicles, ${Math.round(q.minutes)} minutes`,
        basis: past,
        note: 'What arrives and does not fit through has to wait. The rate that gets through is fitted to the delays published in May 2021.',
      })
    }
    if (f.all > 0)
      out.push({ label: 'Trucks among them', value: `${Math.round((100 * (f.trucks + f.rigs)) / f.all)}%`, basis: past, note: 'Freight keeps its pace through the night, so its share is highest around two in the morning.' })
    out.push({ label: 'On the move in the city', value: `about ${n(moving(ms, l), 100)} vehicles`, basis: past, note: 'Vehicle miles from the counts of all main roads, divided by typical speeds. Parked cars are not in it.' })
    return out
  }

  const happenings = (from: number, to: number): Happening[] => {
    const out: Happening[] = []
    const first = roadClock(from).day.index - 1
    const last = roadClock(to).day.index
    for (let k = first; k <= last; k++) {
      const d = roadDay(k)
      const add = (key: string, hour: number, hours: number, h: Omit<Happening, 'id' | 'channel' | 'ms' | 'until' | 'basis'> & { basis?: Basis }) => {
        const ms = roadMoment(k, hour)
        if (ms >= from && ms < to) out.push({ basis: in2021(ms) ? 'reconstructed' : 'simulated', ...h, id: `road-${key}-${k}`, channel: 'road', ms, until: ms + hours * HOUR })
      }
      const working = d.weekday > 0 && d.weekday < 6 && (d.holiday === null || d.holiday === 'thanksgivingEve' || d.holiday === 'beforeChristmas' || d.holiday === 'juneteenth')
      const noon = roadMoment(k, 12)
      if (working && l.weather !== 'snow') {
        add('morning', 7, 1.25, {
          title: 'Morning rush',
          detail: `About ${n(moving(roadMoment(k, 7.5), l), 1000)} vehicles are on the move at once. Six in ten on the interstates head for downtown.`,
          view: ROAD_VIEWS.loop,
        })
        add('evening', 16, 1.75, {
          title: 'Evening rush on the bridges',
          detail: `The fullest hour of the day: ${n(river(roadMoment(k, 16)).all, 50)} vehicles cross the river, and about ${n(moving(roadMoment(k, 16.5), l), 1000)} are on the move in the city.`,
          view: ROAD_VIEWS.mBridge,
        })
      }
      if (l.weather === 'snow')
        add('snow', 7.5, 3, { title: 'The city stays at home', detail: 'With snow on the road about half of the usual cars are out, and those drive at little more than half their speed.', view: ROAD_VIEWS.downtown })
      if (d.holiday === 'christmas')
        add('quiet', 9, 3, { title: 'The quietest roads of the year', detail: 'On Christmas Day the interstates carry 60 percent of an average day, less than on any other. Counted in 2023.', view: ROAD_VIEWS.loop })
      const only: Bridge | null = l.i40 === l.i55 ? null : l.i40 ? 'i40' : 'i55'
      if (only) {
        let worst = jam(noon, only)
        let when = 12
        for (let h = 6; h < 21; h += 0.5) {
          const q = jam(roadMoment(k, h), only)
          if (q.waiting > worst.waiting) [worst, when] = [q, h]
        }
        const shutOne = only === 'i55' ? 'I-40' : 'I-55'
        add('detour', worst.waiting > 50 ? when : 16, 1.5, {
          title: `Both interstates on the ${BRIDGE_NAMES[only]}`,
          detail:
            worst.waiting > 50
              ? `With ${shutOne} shut, ${n(worst.waiting, 50)} vehicles wait ${worst.toward === 'east' ? 'in Arkansas' : 'in Memphis'} to cross, ${Math.round(worst.minutes)} minutes from end to end. In May 2021 it was more than an hour.`
              : `With ${shutOne} shut, about six in ten of its vehicles cross here and the rest stay away, as in the summer of 2021.`,
          view: only === 'i55' ? ROAD_VIEWS.oldBridges : ROAD_VIEWS.mBridge,
        })
      }
      if (shut('riverside', roadMoment(k, 23.5), l))
        add('riverside', 23, 7, { title: 'Riverside Drive closes for the night', detail: 'Since September 2026 the stretch along Tom Lee Park is shut to cars from eleven until six on Friday, Saturday and Sunday nights.', basis: 'reconstructed', view: ROAD_VIEWS.riverside })
      const start = gameOn(d, l)
      if (start !== null)
        add('arena', start + ARENA.game, 1, {
          title: 'The arena empties',
          detail: `Up to ${n(ARENA_CARS, 100)} cars leave the garages around FedExForum within an hour, on streets that carry a tenth of that on a quiet night.`,
          from: 'rhythm',
          view: ROAD_VIEWS.arena,
        })
      if (hub(roadMoment(k, 22.4)).coming > 100)
        add('hub', 22, 1.2, { title: 'The night shift drives to work', detail: 'About 7,000 people sort parcels at the FedEx hub at night. Most of them arrive within an hour and a half, while the aircraft land over their heads.', from: 'runway', view: ROAD_VIEWS.hub })
    }
    return out.sort((x, y) => x.ms - y.ms)
  }

  return {
    id: 'road',
    name: 'Road',
    color: ROAD_COLOR,
    unit: 'vehicles an hour on the two interstate bridges',
    // Half the bridges, half the city: with both bridges shut Memphis still drives.
    activity: (ms) => clamp(0.5 * (river(ms).all / PEAK) + 0.5 * (moving(ms, l) / 51500), 0, 1.15),
    readings,
    happenings,
  }
}
