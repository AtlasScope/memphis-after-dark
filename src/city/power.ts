/**
 * Electricity in Memphis: who uses how much and where it comes from, in megawatts. Pure functions of the time and the
 * levers. Nothing is drawn here.
 *
 * One law holds at every moment: what a site draws equals what reaches it,
 *   demand = tva + turbines + solar + battery        (battery is below zero while it charges).
 *
 * Published numbers are in `powerTables.ts` with their dates. What joins them is assumed, and said so where it happens.
 */
import { clamp, curve, lerp, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { zoneOffset } from '../core/time'
import { sunPosition } from '../geo/astronomy'
import { ORIGIN } from '../geo/projection'
import { DEFAULT_LEVERS, type Levers } from './levers'
import * as T from './powerTables'
import type { Basis } from './types'

/** What one Colossus site draws and what feeds it. Megawatts unless it says otherwise. */
export interface SitePower {
  /** What the installed computers can draw: the published estimate for this date. */
  compute: number
  /** What the whole site draws right now: computers at work, cooling and losses. */
  demand: number
  /** From the public grid. */
  tva: number
  /** From gas turbines. */
  turbines: number
  /** From the solar farm. */
  solar: number
  /** From the batteries. Below zero while they charge. */
  battery: number
  /** Energy left in the batteries, 0 to 1. */
  charge: number
  /** Gas turbines running, and how many stand there. */
  turbinesRunning: number
  turbinesStanding: number
  /** Of those, the temporary units on trailers. */
  temporaryRunning: number
  temporaryStanding: number
  /** The site has been asked to draw less from the grid at this moment. */
  curtailed: boolean
  /** Water evaporated for cooling, gallons a day at the present rate. */
  water: number
  basis: Basis
  note: string
}

/** How far the sites had grown on a date. */
export interface Growth {
  /** Name of the company's AI unit on that date. */
  company: 'xAI' | 'SpaceXAI' | 'SpaceXSI'
  colossus1: { chips: number; compute: number }
  colossus2: { chips: number; compute: number }
  chips: number
  /** Both sites, what the computers can draw, MW. */
  compute: number
  basis: Basis
  note: string
}

const HOUR = 3600000
const DAY = 24 * HOUR

// ---- local time, fast -------------------------------------------------------------------------------------------

// The waveform on the tape asks for thousands of moments, and the browser's calendar is slow. One answer an hour is enough.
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
/**
 * Local calendar day, counted from 1970, and the hour in it. Twice a year the clock jumps by an hour. Weather does not and
 * sleepers hardly do, so here the hour is made up over the three around it.
 */
function local(ms: number): { day: number; hour: number } {
  const before = offsetAt(ms - 1.5 * HOUR)
  const after = offsetAt(ms + 1.5 * HOUR)
  let w = ms + before
  if (after !== before) {
    let jump = Math.ceil((ms - 1.5 * HOUR) / HOUR) * HOUR
    while (offsetAt(jump) === before) jump += HOUR
    w = ms + lerp(before, after, clamp((ms - jump) / (3 * HOUR) + 0.5))
  }
  const day = Math.floor(w / DAY)
  return { day, hour: (w - day * DAY) / HOUR }
}
/** The moment a local day reaches an hour. */
function moment(day: number, hour: number): number {
  const w = day * DAY + hour * HOUR
  return w - offsetAt(w - offsetAt(w))
}
const dateOf = (day: number) => new Date(day * DAY)

// ---- weather ----------------------------------------------------------------------------------------------------

const WARMER: Record<Levers['weather'], number> = { clear: 0.8, fair: 0, overcast: -2, rain: -3, storm: -4, fog: -2, snow: -5 }
let firstDay = 0
let recorded: Int8Array | null = null

/** Unpacks data/grid/days.bin (already inflated): highs and lows since 1948 in whole degrees Fahrenheit, -128 where missing. */
export function loadDays(buffer: ArrayBuffer): void {
  firstDay = new DataView(buffer).getInt32(0, true)
  recorded = new Int8Array(buffer, 4)
  peaks.clear()
}

interface DayTemperatures {
  high: number
  low: number
  /** False when no record covers the day. */
  measured: boolean
}

/** High and low of a local day in Celsius: as recorded, else usual for the season with a repeatable swing over a few days. */
function dayTemperatures(day: number): DayTemperatures {
  const i = (day - firstDay) * 2
  const h = recorded?.[i]
  const l = recorded?.[i + 1]
  if (h !== undefined && l !== undefined && h !== -128 && l !== -128) return { high: (h - 32) / 1.8, low: (l - 32) / 1.8, measured: true }
  const d = dateOf(day)
  const m = (d.getUTCMonth() + (d.getUTCDate() - 15) / 30.4 + 12) % 12
  const a = Math.floor(m)
  const usual = (t: readonly number[]) => lerp(t[a]!, t[(a + 1) % 12]!, m - a)
  const wave = (span: number, seed: number) => {
    const k = Math.floor(day / span)
    return lerp(hash01(k, seed), hash01(k + 1, seed), smoothstep(0, 1, day / span - k)) - 0.5
  }
  // Wide enough that the hottest and the coldest day of a year are as far out as in the measured years since 1996
  const swing = (wave(4, 71) * 1.4 + wave(9, 72)) * lerp(6, 14, smoothstep(30, 12, usual(T.HIGHS)))
  return { high: usual(T.HIGHS) + swing, low: usual(T.LOWS) + swing * 0.9, measured: false }
}

const ease = (a: number, b: number, x: number) => lerp(a, b, 0.5 - 0.5 * Math.cos(Math.PI * clamp(x)))

/** Air temperature at the airport, Celsius: coolest at six in the morning, warmest at half past three. */
export function temperatureC(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): number {
  const { day, hour } = local(ms)
  const t = dayTemperatures(day)
  let v: number
  if (hour < 6) v = ease(dayTemperatures(day - 1).high, t.low, (hour + 8.5) / 14.5)
  else if (hour < 15.5) v = ease(t.low, t.high, (hour - 6) / 9.5)
  else v = ease(t.high, dayTemperatures(day + 1).low, (hour - 15.5) / 14.5)
  v += WARMER[levers.weather]
  return levers.weather === 'snow' ? Math.min(v, -0.5) : v
}

/** True when the temperatures of this day were measured. */
export const temperatureIsMeasured = (ms: number): boolean => dayTemperatures(local(ms).day).measured

// ---- the city ---------------------------------------------------------------------------------------------------

export const { RECORD_MW } = T
/** Scale of the waveform on the tape: a usual yearly peak. */
export const USUAL_PEAK_MW = 3150

const soft = (x: number) => 1.5 * Math.log1p(Math.exp(clamp(x / 1.5, -40, 40)))
/** Between the middles of two hours, so that nothing jumps when the clock strikes. */
function hourly(row: (hour: number, day: number) => number, day: number, hour: number): number {
  const x = hour - 0.5
  const k = Math.floor(x)
  const at = (i: number) => row((i + 24) % 24, day + Math.floor(i / 24))
  return lerp(at(k), at(k + 1), x - k)
}
const baseRow = (h: number, day: number) => {
  const weekday = (((day + 4) % 7) + 7) % 7
  return T.SHAPE.base[h]! + (weekday === 0 ? T.SHAPE.sunday[h]! : weekday === 6 ? T.SHAPE.saturday[h]! : 0)
}

/** What all customers of MLGW would draw if everyone had power, without the two Colossus sites. */
export function wantedMW(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): number {
  const { day, hour } = local(ms)
  // Walls remember yesterday: the demand follows this hour and, more strongly, the average of the last day.
  const mean = (d: number) => (dayTemperatures(d).high + dayTemperatures(d).low) / 2 + WARMER[levers.weather]
  const felt = 0.35 * temperatureC(ms, levers) + 0.65 * lerp(mean(day - 1), mean(day), hour / 24)
  const year = 1970 + (day + 0.5) / 365.2425
  return (
    hourly(baseRow, day, hour) * curve(T.BASE_LEVEL, year) +
    hourly((h) => T.SHAPE.cooling[h]!, day, hour) * curve(T.COOLING_LEVEL, year) * soft(felt - 20) +
    hourly((h) => T.SHAPE.heating[h]!, day, hour) * Math.min(1, curve(T.BASE_LEVEL, year)) * soft(14 - felt)
  )
}

/** What the city draws at this moment, without the two Colossus sites. Districts that are dark draw nothing. */
export function demandMW(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): number {
  return wantedMW(ms, levers) * (1 - clamp(levers.outage))
}

/**
 * What the two power plants beside the city make, MW. EPA's hourly records of 2025 show both running nearly all year,
 * low at night and in spring, high on summer afternoons; here they follow the city's demand the same way (assumed).
 * Allen burned coal from 1959 to 2018. Until TVA took it over in 1965 it had only the city to feed, so it makes no more
 * than the city draws. They feed a wider region, so they run on while most of the city is dark, and stop when all of it is (assumed).
 */
export function plantMW(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): { allen: number; southaven: number } {
  const city = demandMW(ms, levers)
  const busy = smoothstep(1000, 2700, city)
  const up = 1 - smoothstep(0.85, 1, levers.outage)
  const gas = lerp(560, 1060, busy)
  const coal = 0.68 * gas * smoothstep(T.ALLEN_FIRST, T.ALLEN_FIRST + 120 * DAY, ms)
  const before = lerp(Math.min(coal, city), coal, smoothstep(T.ALLEN_LEASED, T.ALLEN_LEASED + 60 * DAY, ms))
  return {
    allen: up * lerp(before, gas, smoothstep(T.ALLEN_GAS - 30 * DAY, T.ALLEN_GAS, ms)),
    southaven: up * lerp(560, 860, busy) * smoothstep(T.SOUTHAVEN_OPEN, T.SOUTHAVEN_OPEN + 14 * DAY, ms),
  }
}

/** Customers of MLGW around that time, and how many of them are dark under the outage lever. No count from before 2003 is at hand. */
export const customers = (ms: number): number =>
  Math.round(
    curve(
      [
        [T.on('2003-07-22'), T.CUSTOMERS_2003],
        [T.on('2013-07-18'), T.CUSTOMERS_2013],
        [T.on('2024-07-01'), T.CUSTOMERS_2024],
      ],
      ms,
    ),
  )
export const customersDark = (ms: number, levers: Readonly<Levers>): number => Math.round((customers(ms) * clamp(levers.outage)) / 1000) * 1000

const peaks = new Map<string, number>()
/** The hour of the highest demand on the local day around `ms`. */
export function peakOfDay(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): { ms: number; mw: number } {
  const { day } = local(ms)
  const key = `${day}${levers.weather}`
  let best = peaks.get(key)
  if (best === undefined) {
    best = moment(day, 12)
    let top = 0
    for (let i = 1; i < 96; i++) {
      const t = moment(day, i / 4)
      const v = wantedMW(t, levers)
      if (v > top) {
        top = v
        best = t
      }
    }
    if (peaks.size > 5000) peaks.clear()
    peaks.set(key, best)
  }
  return { ms: best, mw: wantedMW(best, levers) }
}

// ---- orders to draw less ----------------------------------------------------------------------------------------

/** On days without a record, an order comes when the city itself draws this much or the night was this cold (assumed). */
const SCARCE_MW = 3000
const SCARCE_COLD = -9
export const ORDER_HOURS = 4
/** A site must be off the grid 30 minutes after the call (condition of TVA, November 2024). */
const RAMP = 0.5

/** The order to cut back that a local day brings to data centers, or null. */
function orderOfDay(day: number, levers: Readonly<Levers>): { from: number; until: number } | null {
  const noon = moment(day, 12)
  if (noon < T.GRID_1[3]![0]) return null
  let from = 0
  if (noon <= T.SCARCE_UNTIL + DAY / 2) from = T.SCARCE_DAYS[dateOf(day).toISOString().slice(0, 10)] ?? 0
  else if (peakOfDay(noon, levers).mw >= SCARCE_MW) from = 14
  else if (dayTemperatures(day).low <= SCARCE_COLD) from = 6
  return from ? { from: moment(day, from), until: moment(day, from + ORDER_HOURS) } : null
}
/** The order in force or announced for the local day around `ms`. */
export const orderOn = (ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS) => orderOfDay(local(ms).day, levers)

/** Rises from 0 to 1 over one ramp, stays for `hours`, falls again; and the same summed up over time, in hours. */
const window = (h: number, hours: number) => smoothstep(0, RAMP, h) * (1 - smoothstep(hours, hours + RAMP, h))
const summed = (h: number, hours: number) => {
  const fill = (x: number) => (x <= 0 ? 0 : x < 1 ? x ** 3 - x ** 4 / 2 : x - 0.5)
  return RAMP * (fill(h / RAMP) - fill((h - hours) / RAMP))
}
const REFILL_AFTER = 6
const REFILL_HOURS = 15
/** Share of the energy that comes back out of a battery. */
const RETURN = 0.9

// ---- Colossus ---------------------------------------------------------------------------------------------------

/** Computers rarely draw all they could. With 0.8 Colossus 2 needs in autumn 2026 what its gas contracts can feed, near one gigawatt (assumed). */
const AT_WORK = 0.8
/** Turbines usually run a little below their rating (assumed). */
const LOADED = 0.9

/** A dated series read at a moment: nothing before it starts, the last value after it ends. */
const series = (t: T.Dated, ms: number) => (ms <= t[0]![0] ? 0 : curve(t, ms))

/** Cooling and losses on top of the computers, more in the heat (assumed). */
const overhead = (celsius: number, steep: number) => 1.1 + steep * clamp(celsius - 8, 0, 32)

const DIM: Record<Levers['weather'], number> = { clear: 1, fair: 0.9, overcast: 0.25, rain: 0.15, storm: 0.1, fog: 0.3, snow: 0.2 }
/** Output of a solar farm as a share of its rating: clear-sky sunlight by the height of the sun (Haurwitz 1945), dimmed by the weather. */
export function sunlight(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): number {
  const s = Math.sin((sunPosition(ms, ORIGIN.lat, ORIGIN.lon).altitude * Math.PI) / 180)
  return s <= 0.01 ? 0 : 1.098 * s * Math.exp(-0.057 / s) * DIM[levers.weather]
}

interface Feed {
  compute: number
  steep: number
  /** What the public grid can bring, MW, and the share of it given up during an order. */
  grid: number
  yields: number
  solar: number
  /** MWh in full batteries. */
  energy: number
  standing: number
  /** MW all standing turbines could make. */
  rated: number
}
type Shared = Pick<SitePower, 'compute' | 'demand' | 'tva' | 'turbines' | 'solar' | 'battery' | 'charge' | 'turbinesRunning' | 'curtailed'>

/** Shares a site's demand between its sources: the sun first, then the grid, then turbines. During an order turbines and batteries stand in for the grid. */
function share(ms: number, levers: Readonly<Levers>, f: Feed): Shared {
  const draws = (t: number) => f.compute * AT_WORK * overhead(temperatureC(t, levers), f.steep)
  let demand = draws(ms)
  const solar = Math.min(demand, f.solar * sunlight(ms, levers))
  // Beyond half the city dark, the high-voltage lines are assumed to be down as well.
  const line = Math.min(f.grid * (1 - smoothstep(0.5, 0.7, levers.outage)), demand - solar)
  let battery = 0
  let charge = 1
  let cut = 0
  const { day } = local(ms)
  const today = f.yields > 0 ? orderOfDay(day, levers) : null
  const order = today && ms >= today.from ? today : f.yields > 0 ? orderOfDay(day - 1, levers) : null
  if (order && line > 0) {
    const h = (ms - order.from) / HOUR
    cut = window(h, ORDER_HOURS)
    // Turbines take what they can, the batteries the rest, evenly over the order.
    const middle = order.from + (ORDER_HOURS / 2) * HOUR
    const spare = Math.max(0, f.rated * LOADED - Math.max(0, draws(middle) - f.solar * sunlight(middle, levers) - line))
    const help = Math.min(Math.max(0, line * f.yields - spare), (0.95 * f.energy) / ORDER_HOURS)
    const refill = (help * ORDER_HOURS) / RETURN / REFILL_HOURS
    battery = help * cut - refill * window(h - REFILL_AFTER, REFILL_HOURS)
    if (help > 0) charge = 1 - (help / f.energy) * (summed(h, ORDER_HOURS) - (ORDER_HOURS / REFILL_HOURS) * summed(h - REFILL_AFTER, REFILL_HOURS))
  }
  const tva = line * (1 - f.yields * cut)
  let turbines = demand - solar - battery - tva
  if (turbines > f.rated) {
    // Not enough: the computers slow down.
    demand -= turbines - f.rated
    turbines = f.rated
  }
  const unit = f.standing > 0.5 ? f.rated / f.standing : 1
  const running = Math.min(Math.round(f.standing), Math.ceil(turbines / (unit * LOADED) - 0.05))
  return { compute: f.compute, demand, tva, turbines, solar, battery, charge: clamp(charge), turbinesRunning: Math.max(0, running), curtailed: cut > 0.02 }
}

const basisAt = (ms: number): Basis => (ms <= T.AS_OF ? 'reconstructed' : 'simulated')

/** Colossus 1 on Paul R. Lowry Road: the grid, twelve gas turbines, a solar farm and 240 battery cabinets. */
export function colossus1(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): SitePower {
  const standing = series(T.STANDING_1, ms)
  const s = share(ms, levers, {
    compute: series(T.COMPUTE_1, ms),
    steep: 0.002,
    grid: series(T.GRID_1, ms),
    // "One 150-megawatt load fell to about 5" (MLGW).
    yields: ms < T.GRID_1[3]![0] ? 0 : 145 / 150,
    solar: series(T.SOLAR_1, ms),
    energy: series(T.CABINETS_1, ms) * T.CABINET_MWH,
    standing,
    // The first units were smaller: 35 of them made about 420 MW; the twelve of 2026 are rated 16 MW each.
    rated: standing * lerp(12, 16, smoothstep(T.on('2025-06-15'), T.on('2025-07-22'), ms)),
  })
  const warm = lerp(0.8, 1.2, smoothstep(0, 32, temperatureC(ms, levers)))
  return {
    ...s,
    turbinesStanding: Math.round(standing),
    temporaryRunning: s.turbinesRunning,
    temporaryStanding: Math.round(standing),
    // 800,000 to 820,000 gallons a day with 340 MW of computers installed (MLGW and the company); the swing with the weather is assumed.
    water: (810000 * s.demand * warm) / (340 * AT_WORK * 1.13),
    basis: basisAt(ms),
    note: 'What the computers can draw is an estimate by Epoch AI, the grid share is what TVA approved. How the hours are shared out is calculated here.',
  }
}

/** Colossus 2 on Tulane Road and its neighbors, fed from the power plant in Southaven and, since 29 November 2026, by a 500,000-volt line. */
export function colossus2(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): SitePower {
  const temporary = series(T.TEMPORARY_2, ms)
  const permanent = series(T.PERMANENT_2, ms)
  // At least one of the permanent turbines ran in autumn 2026, how many do is not published. Here they start in 2027 and take over as the temporary ones leave (assumed).
  const start = smoothstep(T.on('2027-01-15'), T.on('2027-04-30'), ms)
  const standing = temporary + permanent * start
  const s = share(ms, levers, {
    compute: series(T.COMPUTE_2, ms),
    steep: 0.004,
    grid: series(T.GRID_2, ms),
    yields: ms < T.LINE_500 ? 0 : 0.95,
    solar: 0,
    energy: series(T.CABINETS_2, ms) * T.CABINET_MWH,
    standing,
    rated: series(T.RATED_2, ms) + permanent * T.PERMANENT_MW * start,
  })
  const shown = Math.round(temporary) + Math.round(permanent)
  return {
    ...s,
    turbinesRunning: Math.min(s.turbinesRunning, shown),
    turbinesStanding: shown,
    temporaryRunning: Math.min(Math.round(temporary), Math.round((s.turbinesRunning * temporary) / Math.max(1e-6, standing))),
    temporaryStanding: Math.round(temporary),
    // Closed loops and dry fans: only ordinary domestic water (MLGW).
    water: 0,
    basis: basisAt(ms),
    note: 'What the computers can draw is an estimate by Epoch AI. The temporary turbines follow the state\u2019s list and what the mayor of Southaven said. How the hours are shared out is calculated here.',
  }
}

/** Chips and megawatts by date. Straight lines between dated figures; after the last one the number stays. */
export function history(ms: number): Growth {
  const one = { chips: Math.round(series(T.CHIPS_1, ms)), compute: series(T.COMPUTE_1, ms) }
  const two = { chips: Math.round(series(T.CHIPS_2, ms)), compute: series(T.COMPUTE_2, ms) }
  return {
    company: ms < T.RENAMED.SpaceXAI ? 'xAI' : ms < T.RENAMED.SpaceXSI ? 'SpaceXAI' : 'SpaceXSI',
    colossus1: one,
    colossus2: two,
    chips: one.chips + two.chips,
    compute: one.compute + two.compute,
    basis: basisAt(ms),
    note: 'Megawatts: what the computers can draw, estimated by Epoch AI from satellite images. Chips: Epoch AI and the company\u2019s own figures, the last of them from September 2026.',
  }
}

/** Share of the customers without power, days after the storm of 22 July 2003. */
export function stormOf2003(days: number): number {
  if (days < 0) return 0
  const k = Math.min(Math.floor(days), T.STORM_2003.length - 1)
  const next = T.STORM_2003[Math.min(k + 1, T.STORM_2003.length - 1)]!
  return lerp(T.STORM_2003[k]!, next, days - k > 1 ? 1 : days - k) / (T.CUSTOMERS_2003 / 1000)
}
