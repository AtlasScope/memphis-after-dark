/**
 * What stood where at Colossus, day by day, and how the air there shows steam. Pure functions of time.
 *
 * The dates come from satellite pictures: a part is given the last day it was seen missing and the first day it was seen
 * finished, and grows in between. Sources and dates of all statements are in public/data/colossus/facts.json.
 */
import { clamp, smoothstep } from '../core/math'
import { localHour } from '../core/time'
import type { Levers } from './levers'
import { DEFAULT_LEVERS } from './levers'
import { colossus1, colossus2, temperatureC } from './power'
import { on, RENAMED, TEMPORARY_2 } from './powerTables'

/** Built between the first two days, taken away between the last two. */
type Span = readonly [from: string, done: string, leaving?: string, gone?: string]

/**
 * Groups of parts and machines. Names are those of the object list in the research file, or of a phase in
 * pipeline/models/colossus. Whatever is not listed has always stood there: the factory of 2013, the refrigerated
 * warehouse on Stateline Road.
 */
export const STOOD: Readonly<Record<string, Span>> = {
  // Colossus 1, in the former Electrolux factory
  c1_works: ['2024-05-25', '2024-07-20'],
  c1_sub1: ['2024-08-20', '2025-03-06'],
  c1_island: ['2025-03-05', '2025-03-06'],
  c1_evap: ['2024-06-20', '2024-08-25'],
  c1_halls_then: ['2024-07-20', '2024-10-15', '2025-10-25', '2026-02-01'],
  // Up to 35 turbines by March 2025, twelve since that September: ten in the south, two in the north
  c1_turbines_south: ['2024-06-25', '2024-08-25'],
  c1_turbines_early: ['2024-07-15', '2024-09-02', '2025-07-10', '2025-09-10'],
  c1_turbines_small: ['2024-06-25', '2025-03-01', '2025-04-20', '2025-07-22'],
  c1_turbines_june: ['2025-05-01', '2025-06-05', '2025-07-10', '2025-09-10'],
  c1_turbines_north: ['2025-05-01', '2025-06-05'],
  c1_turbines_west: ['2025-07-22', '2025-09-10'],
  c1_chillers_2025: ['2024-07-15', '2025-02-25', '2025-11-25', '2026-02-05'],
  c1_chillers_north: ['2024-09-15', '2025-03-01', '2025-06-15', '2025-09-10'],
  c1_batt_south: ['2024-11-20', '2025-02-25'],
  c1_batt_first: ['2024-12-10', '2025-03-01'],
  c1_batt_then: ['2024-11-20', '2025-03-01', '2025-10-25', '2025-12-06'],
  c1_batt_2025: ['2025-11-10', '2026-02-05'],
  c1_sub2: ['2025-04-01', '2025-08-10'],
  c1_bus_north: ['2025-03-06', '2025-06-10'],
  c1_towers: ['2025-04-20', '2025-09-05'],
  c1_bus_south: ['2025-10-25', '2026-01-25'],
  c1_bus_south_east: ['2025-10-25', '2026-01-25'],
  c1_rounds: ['2026-02-04', '2026-02-05'],
  c1_bus_west: ['2026-02-20', '2026-05-25'],
  c1_domes: ['2026-03-20', '2026-06-01'],
  c1_solar: ['2026-02-20', '2026-06-08'],
  c1_crates: ['2026-05-10', '2026-06-10'],
  c1_crates_dark: ['2026-05-10', '2026-06-10', '2026-08-25', '2026-09-14'],
  c1_canopy: ['2026-06-20', '2026-09-10'],
  c1_white_stack: ['2026-08-25', '2026-09-14', '2026-11-11', '2026-11-28'],
  gw_site: ['2025-10-10', '2026-06-10'],

  // The two power stations of the Tennessee Valley Authority beside the sites
  tva_allen: ['2016-10-01', '2018-04-30'],
  tva_southaven: ['2002-01-01', '2003-06-01'],

  // Colossus 2 on Tulane Road
  c2_macroharder: ['2020-10-15', '2021-06-10'],
  c2_macrohard: ['2022-10-10', '2023-06-20'],
  c2_works: ['2025-06-15', '2025-10-19'],
  c2_mains: ['2025-07-15', '2025-10-19'],
  c2_chill_e: ['2025-07-01', '2025-10-15'],
  c2_chill_s: ['2025-12-15', '2026-04-01'],
  c2_chill_sept: ['2026-05-20', '2026-06-13', '2026-09-28', '2026-10-26'],
  c2_letters_1: ['2025-10-05', '2025-10-18'],
  c2_letters_2: ['2026-02-20', '2026-04-04'],
  c2_letters_2r: ['2026-03-20', '2026-04-04', '2026-04-20', '2026-05-05'],
  c2_letters_2e: ['2026-05-05', '2026-05-20'],
  c2_annex: ['2026-09-20', '2026-10-24'],
  c2_long_1: ['2025-11-01', '2026-01-12'],
  c2_long_2: ['2026-04-07', '2026-06-12'],
  c2_long_3: ['2026-06-16', '2026-09-10'],
  c2_ebuildings: ['2025-10-25', '2026-01-10'],
  c2_batteries_first: ['2025-08-18', '2025-09-07'],
  c2_batteries: ['2025-10-20', '2026-01-12'],
  c2_batteries_last: ['2026-04-04', '2026-06-13'],
  c2_sheets: ['2026-08-10', '2026-09-12', '2026-10-01', '2026-10-26'],
  c2_tents_n: ['2025-09-10', '2025-10-17'],
  c2_tent_oct: ['2026-09-17', '2026-10-26'],
  c2_tents_s: ['2025-11-10', '2026-01-10', '2026-12-01', '2026-12-19'],
  c2_tent_mid: ['2025-11-10', '2026-01-10', '2026-06-20', '2026-09-12'],
  c2_tent_half: ['2025-11-10', '2026-01-10', '2026-09-21', '2026-10-25'],
  c2_cool_small: ['2025-10-05', '2026-01-10'],
  c2_cool_large: ['2025-10-20', '2026-01-12'],
  c2_cool_ne: ['2026-04-07', '2026-06-14'],
  c2_cool_nw_steel: ['2026-09-17', '2026-10-15', '2026-11-20', '2026-12-15'],
  c2_cool_nw: ['2026-11-15', '2026-12-19'],
  c2_buses: ['2025-11-20', '2026-03-10'],
  c2_bridge: ['2026-04-07', '2026-06-10'],
  c2_minihard_frame: ['2026-01-20', '2026-04-05', '2026-08-10', '2026-09-12'],
  c2_minihard_n: ['2026-04-07', '2026-06-12'],
  c2_minihard_s: ['2026-06-16', '2026-09-14'],
  c2_cool_mini_n: ['2026-06-16', '2026-09-12'],
  c2_cool_mini_s: ['2026-08-20', '2026-10-24'],
  c2_roof_racks: ['2026-09-17', '2026-10-24'],
  c2_substation: ['2026-04-07', '2026-10-26'],
  c2_ditch: ['2026-09-17', '2026-10-24'],

  // The former warehouse on Stateline Road and the batteries by the railroad
  spam_works: ['2026-04-07', '2026-06-14'],
  spam_batt_far: ['2026-04-07', '2026-06-14'],
  spam_far: ['2026-04-07', '2026-06-14'],
  spam_batt: ['2026-09-17', '2026-10-26'],
  spam_cooler: ['2026-08-20', '2026-10-27'],
  spam_roof: ['2026-10-31', '2026-11-24'],

  // Gun Range, approved on 1 September 2026
  gr_tank: ['2018-06-01', '2019-06-01'],
  gr_works: ['2026-08-15', '2026-10-15'],
  gr_shell: ['2026-09-17', '2026-10-27'],
  gr_roof: ['2026-10-28', '2026-11-30'],
  gr_cooler_s: ['2026-09-10', '2026-10-27'],
  gr_cooler_n: ['2026-10-05', '2026-10-27'],
  gr_batteries: ['2026-09-15', '2026-10-27'],

  // The power plant on Stanton Road. Its yards spread over the woods round an earlier station one after the other
  pp_temp: ['2025-07-20', '2025-08-17', '2027-06-01', '2027-08-15'],
  pp_east: ['2025-10-20', '2026-01-12', '2027-06-01', '2027-08-15'],
  pp_south: ['2026-01-14', '2026-04-05', '2027-06-01', '2027-08-15'],
  pp_west: ['2026-04-07', '2026-06-14', '2027-06-01', '2027-08-15'],
  pp_corner: ['2026-09-17', '2026-10-27', '2027-06-01', '2027-08-15'],
  pp_tent_jan: ['2025-12-01', '2026-01-12', '2026-01-14', '2026-04-05'],
  pp_halls: ['2026-04-07', '2026-06-14'],
  pp_halls_2: ['2026-06-16', '2026-09-15'],
  pp_perm: ['2026-06-16', '2026-10-15'],
  pp_turbines: ['2026-04-07', '2026-10-27'],
  pp_wall_nw: ['2026-04-07', '2026-06-14'],
  pp_wall_e: ['2025-11-10', '2025-11-28'],
  pp_wall_e2: ['2026-01-14', '2026-04-04'],
  pp_wall_rail: ['2026-01-14', '2026-04-04'],
}

interface Days {
  from: number
  done: number
  leaving: number
  gone: number
}
const DAYS = new Map<string, Days>(
  Object.entries(STOOD).map(([k, [a, b, c, d]]) => [k, { from: on(a), done: on(b), leaving: c ? on(c) : Infinity, gone: d ? on(d) : Infinity }]),
)

/** Places of trailers drawn at the Southaven plant; the state's list at times counts more turbines than can be told apart. */
const TRAILERS = 51

/** How much of a group stands, 0 to 1. Groups that are not listed have always been there. */
export function standing(group: string, ms: number): number {
  if (group === 'pp_trailers') return (temporaryTurbines(ms, TRAILERS) / TRAILERS) * standing('pp_temp', ms)
  if (group === 'c2_crew') return changing(ms) * (standing('c2_works', ms) < 1 ? 0 : 1)
  const d = DAYS.get(group)
  if (!d) return 1
  if (ms <= d.from || ms >= d.gone) return 0
  const up = clamp((ms - d.from) / (d.done - d.from))
  return ms > d.leaving ? Math.min(up, (d.gone - ms) / (d.gone - d.leaving)) : up
}

/** Turbines on trailers at the Southaven plant by the lists of the state of Mississippi; at most `drawn` places are known. */
export function temporaryTurbines(ms: number, drawn = Infinity): number {
  let n = 0
  for (const [day, count] of TEMPORARY_2) if (ms >= day) n = count
  return Math.min(n, drawn)
}

/** Share of the turbines of a site that run at this moment, from the power model. */
export function turbinesAtWork(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): { one: number; two: number; permanent: number } {
  const a = colossus1(ms, levers)
  const b = colossus2(ms, levers)
  const rest = Math.max(0, b.turbinesStanding - b.temporaryStanding)
  return {
    one: a.turbinesRunning / Math.max(1, a.turbinesStanding),
    two: b.temporaryRunning / Math.max(1, b.temporaryStanding),
    permanent: rest > 0 ? clamp((b.turbinesRunning - b.temporaryRunning) / rest) : 0,
  }
}

/** The company's name at a date: xAI, SpaceXAI from 6 July 2026, SpaceXSI since 4 October 2026. */
export const companyAt = (ms: number): string => (ms < RENAMED.SpaceXAI ? 'xAI' : ms < RENAMED.SpaceXSI ? 'SpaceXAI' : 'SpaceXSI')

// ---- the air ------------------------------------------------------------------------------------------------------

/** Relative humidity by weather, before the daily swing. Averages for Memphis; the weather steps are assumed. */
const HUMID: Record<Levers['weather'], number> = { clear: 0.56, fair: 0.64, overcast: 0.78, rain: 0.93, storm: 0.88, fog: 0.99, snow: 0.9 }

/** Relative humidity, 0 to 1: highest before dawn, lowest in the afternoon. */
export function humidity(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): number {
  const swing = Math.cos(((localHour(ms) - 5) / 24) * 2 * Math.PI)
  const base = HUMID[levers.weather]
  return clamp(base + swing * 0.55 * Math.min(1 - base, 0.3), 0.2, 1)
}

/** Pressure of water vapour in saturated air, hPa (Magnus formula). */
const saturated = (celsius: number) => 6.112 * Math.exp((17.62 * celsius) / (243.12 + celsius))

/**
 * Where moist air shows as steam while it mixes with the air outside: parts of outside air taken up when the first droplets
 * form and when the last are gone, or null when nothing condenses. The mixture lies on a straight line between the two states;
 * fog stays for as long as it holds more water than air of its temperature can carry. Air from a wet cooling tower is saturated
 * at `warm` degrees; for a chimney give the pressure of its water vapour in hPa.
 */
export function fogBetween(celsius: number, damp: number, warm: number, vapour = saturated(warm)): readonly [first: number, last: number] | null {
  const outside = damp * saturated(celsius)
  const wet = (f: number) => outside + f * (vapour - outside) - saturated(celsius + f * (warm - celsius))
  if (warm <= celsius) return null
  // The surplus has one maximum along the line: find it, then the two places where it vanishes
  let lo = 0
  let hi = 1
  for (let i = 0; i < 30; i++) {
    const a = lo + (hi - lo) / 3
    const b = hi - (hi - lo) / 3
    if (wet(a) < wet(b)) lo = a
    else hi = b
  }
  const top = (lo + hi) / 2
  if (wet(top) <= 1e-4) return null
  const edge = (inside: number, beyond: number) => {
    for (let i = 0; i < 24; i++) {
      const mid = (inside + beyond) / 2
      if (wet(mid) > 0) inside = mid
      else beyond = mid
    }
    return (inside + beyond) / 2
  }
  return [wet(1) >= -1e-6 ? 0 : 1 / edge(top, 1) - 1, 1 / edge(top, 0) - 1]
}

/**
 * How thick steam gets: the most water in droplets, in grams per cubic metre, that the mixture holds anywhere on its way, and
 * the share of tower air at which it does. Water that condenses warms the air, so only a part of the surplus turns to droplets.
 */
export function droplets(celsius: number, damp: number, warm: number, vapour = saturated(warm)): { most: number; at: number } {
  const outside = damp * saturated(celsius)
  let most = 0
  let at = 1
  for (let k = 1; k <= 100; k++) {
    const f = k / 100
    const t = celsius + f * (warm - celsius)
    // 0.66 hPa: vapour that has to condense to warm the air around it by one degree
    const kept = (saturated(t + 0.5) - saturated(t - 0.5)) / 0.66
    const water = (216.7 * (outside + f * (vapour - outside) - saturated(t))) / (273 + t) / (1 + kept)
    if (water > most) {
      most = water
      at = f
    }
  }
  return { most, at }
}

/**
 * How far steam from a wet cooling tower can be seen, as parts of outside air taken up before the last droplet is gone;
 * 0 when there is none to see. At Colossus 1 satellite pictures show steam at 6 and 9 degrees and none at 13 and 19.
 */
export function steamAt(celsius: number, damp = 0.65, warm = 28 + 0.2 * celsius): number {
  const span = fogBetween(celsius, damp, warm)
  // A thread that ends before the air has doubled is lost against the sky
  return span && span[1] > 1 ? Math.min(span[1], 24) : 0
}

/** The air at the sites: temperature, relative humidity and what of the steam can be seen. */
export function airAt(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): { celsius: number; humidity: number; steam: number } {
  const celsius = temperatureC(ms, levers)
  const h = humidity(ms, levers)
  return { celsius, humidity: h, steam: steamAt(celsius, h) }
}

// ---- people ---------------------------------------------------------------------------------------------------------

/** Share of a crew that has come to the change of shifts: they gather in the half light, morning and evening. */
export function changing(ms: number): number {
  const h = localHour(ms)
  const near = (from: number, to: number) => clamp(Math.min((h - from) / 0.35, (to - h) / 0.35))
  return Math.max(near(5.6, 6.9), near(18.3, 20.1))
}

/** The factory closed in 2020; an aerial photograph of 2023 shows not one car. The conversion began in spring 2024. */
const EMPTY = [on('2020-06-30'), on('2020-12-31'), on('2024-05-01'), on('2024-07-20')] as const

/**
 * Share of the marked places that are taken, by hour. Shifts begin at six in the morning and six in the evening, by the company's
 * job advertisements. Photographs taken near sunset in September 2026 show fewer than 50 cars at Colossus 1, on 260 places, and
 * full rows at Colossus 2, where the building work goes on at night.
 */
export function parked(ms: number, building = false): number {
  const h = localHour(ms)
  const day = smoothstep(5.3, 7.2, h) * (1 - smoothstep(16.8, 19.2, h))
  const both = Math.exp(-(((h - 6.1) / 0.5) ** 2)) + Math.exp(-(((h - 18.5) / 0.55) ** 2))
  if (building) return clamp(0.72 + 0.18 * day + 0.25 * both)
  const [closing, closed, opening, open] = EMPTY
  const staff = 1 - smoothstep(closing, closed, ms) * (1 - smoothstep(opening, open, ms))
  return clamp(0.14 + 0.76 * day + 0.08 * both) * staff
}
