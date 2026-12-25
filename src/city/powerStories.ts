/**
 * Three comparisons to try with the POWER lens: a hot afternoon beside a mild night, the storm of July 2003 day by day,
 * and Colossus growing beside the city. The numbers come from power.ts; here they stand side by side, with short texts and
 * sources, and as entries that src/city/scenarios.ts can take over as they are.
 */
import { clamp, lerp } from '../core/math'
import { fromLocal } from '../core/time'
import { sagM, wireWarmth } from './gridFlow'
import { DEFAULT_LEVERS, type Levers } from './levers'
import { RECORD_MW, colossus1, colossus2, customers, demandMW, history, orderOn, plantMW, stormOf2003, temperatureC } from './power'
import { POWER_VIEWS, STORM_MS, fahrenheit, megawatts } from './powerChannel'
import * as T from './powerTables'
import type { Scenario } from './scenarios'
import type { Basis } from './types'

const HOUR = 3600000
const DAY = 24 * HOUR
const FOOT = 0.3048

// ---- one moment in numbers ----------------------------------------------------------------------------------------

export interface PowerMoment {
  ms: number
  /** What the city draws, MW, and the same as a share of its record. */
  city: number
  share: number
  /** What both Colossus sites draw, MW. */
  colossus: number
  celsius: number
  /** What the two TVA plants beside the city make, MW. */
  plants: number
  /** How far a wire of a usual 161,000-volt line hangs down between two towers, metres. */
  sag: number
  /** Water for cooling, gallons in an hour. */
  water: { allen: number; colossus1: number }
  /** Data centers have been asked to cut back. */
  order: boolean
}

/** Two towers of the 161,000-volt lines usually stand this far apart (middle of 3,700 spans on the map), metres. */
export const USUAL_SPAN = 193
/** Tension over weight of their wires at 15 degrees, metres: measured in the lidar, the same number as for the wires that are drawn. */
const TENSION = 1300
/** Share of what they can carry when the city draws its record (assumed). */
const FULLEST = 0.7
/** TVA Allen: 4 to 7 million gallons a day, as reported in December 2026; here the low figure at its usual low output, the high one at full power. */
const ALLEN_WATER = [4e6, 7e6] as const
const ALLEN_MW = [560, 1060] as const

export function powerMoment(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): PowerMoment {
  const city = demandMW(ms, levers)
  const [one, two] = [colossus1(ms, levers), colossus2(ms, levers)]
  const { allen, southaven } = plantMW(ms, levers)
  const warm = wireWarmth(ms, levers)
  const load = (FULLEST * city) / RECORD_MW
  return {
    ms,
    city,
    share: city / RECORD_MW,
    colossus: one.demand + two.demand,
    celsius: temperatureC(ms, levers),
    plants: allen + southaven,
    sag: sagM(USUAL_SPAN, TENSION, warm.still + warm.load * load * load),
    water: { allen: lerp(ALLEN_WATER[0], ALLEN_WATER[1], clamp((allen - ALLEN_MW[0]) / (ALLEN_MW[1] - ALLEN_MW[0]))) / 24, colossus1: one.water / 24 },
    order: one.curtailed || two.curtailed,
  }
}

// ---- heat and a mild night ----------------------------------------------------------------------------------------

/** 98 degrees at the airport, and one of the fifteen days that stand for the orders to cut back. */
export const HOT = fromLocal(2026, 7, 28, 15, 30)
/** 46 degrees: too warm for heaters, too cool for air conditioners. */
export const MILD = fromLocal(2026, 4, 19, 3, 30)

export interface Row {
  label: string
  hot: string
  mild: string
  basis: Basis
}

/** Both moments beside each other, ready to be shown as a small table. */
export function heatBesideNight(levers: Readonly<Levers> = DEFAULT_LEVERS): { hot: PowerMoment; mild: PowerMoment; rows: Row[] } {
  const [hot, mild] = [powerMoment(HOT, levers), powerMoment(MILD, levers)]
  const row = (label: string, basis: Basis, f: (m: PowerMoment) => string): Row => ({ label, hot: f(hot), mild: f(mild), basis })
  const feet = (m: number) => `${(m / FOOT).toFixed(1)} feet`
  const gallons = (n: number) => `${(Math.round(n / 1e4) * 1e4).toLocaleString('en-US')} gallons an hour`
  return {
    hot,
    mild,
    rows: [
      row('Air at the airport', 'reconstructed', (m) => fahrenheit(m.celsius)),
      row('The city draws', 'simulated', (m) => megawatts(m.city)),
      row('The two TVA plants beside it make', 'simulated', (m) => megawatts(m.plants)),
      row(`A wire between towers ${Math.round(USUAL_SPAN / FOOT / 10) * 10} feet apart hangs down`, 'simulated', (m) => feet(m.sag)),
      row('Water to cool TVA Allen and Colossus 1', 'simulated', (m) => gallons(m.water.allen + m.water.colossus1)),
    ],
  }
}

// ---- the storm of 2003 --------------------------------------------------------------------------------------------

export interface StormDay {
  days: number
  ms: number
  /** Share of the customers without power: the value for the outage lever. */
  share: number
  dark: number
  text: string
}

/** What the utility and the weather service wrote about it, from the day it holds. */
const REPAIRS: readonly [day: number, text: string][] = [
  [0, 'More than 1,300 poles and 2,000 transformers have to be repaired or replaced.'],
  [1, 'Over 2,000 people work around the clock, half of them from other utilities and contractors.'],
  [7, 'A week later about one customer in six is still waiting.'],
  [10, 'On the tenth day 47,000 customers are left.'],
  [14, 'After two weeks nearly everyone has power again.'],
]

export function stormDay(days: number): StormDay {
  const share = stormOf2003(days)
  const ms = STORM_MS + days * DAY
  const dark = Math.round((customers(ms) * share) / 1000) * 1000
  let text = ''
  for (const [day, words] of REPAIRS) if (days >= day) text = words
  return { days, ms, share, dark, text }
}

/** The outage lever from the storm until the last repair, in steps of six hours, for a scenario. */
export function stormSpans(): { from: number; until: number; levers: Partial<Levers> }[] {
  const step = DAY / 4
  // The wind needs half an hour to cross the county, and its lines fail one after the other
  const first = STORM_MS + HOUR / 2
  return Array.from({ length: (T.STORM_2003.length - 1) * 4 }, (_, i) => {
    const from = i ? STORM_MS + i * step : first
    return { from, until: STORM_MS + (i + 1) * step, levers: { outage: Math.round(1000 * stormOf2003((from - STORM_MS) / DAY)) / 1000 } }
  })
}

// ---- Colossus beside the city -------------------------------------------------------------------------------------

/** Dates at which the balance changed, each at nine in the evening, so that they can be compared. */
export const GROWTH: readonly { ms: number; label: string; basis: Basis }[] = [
  { ms: fromLocal(2024, 7, 22, 21), label: 'Training has begun, says Elon Musk', basis: 'reconstructed' },
  { ms: fromLocal(2024, 9, 2, 21), label: 'All 100,000 chips are online, estimates Epoch AI', basis: 'reconstructed' },
  { ms: fromLocal(2025, 2, 17, 21), label: 'The first site has doubled, estimates Epoch AI', basis: 'reconstructed' },
  { ms: fromLocal(2025, 10, 19, 21), label: 'The first computers at Colossus 2 probably run', basis: 'reconstructed' },
  { ms: fromLocal(2026, 11, 29, 21), label: 'TVA connects Colossus 2 at 500,000 volts', basis: 'reconstructed' },
  { ms: fromLocal(2027, 7, 15, 21), label: 'Deadline: no temporary turbine is left', basis: 'simulated' },
]

export interface Beside {
  ms: number
  city: number
  colossus: number
  /** What the sites draw as a share of what the city draws. */
  ratio: number
  /** Where their power comes from, MW. */
  lines: number
  turbines: number
  rest: number
  chips: number
  company: string
  text: string
}

/** Both Colossus sites and the rest of the city at the same moment. */
export function besideTheCity(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): Beside {
  const city = demandMW(ms, levers)
  const [one, two] = [colossus1(ms, levers), colossus2(ms, levers)]
  const colossus = one.demand + two.demand
  const { chips, company } = history(ms)
  const ratio = city > 0 ? colossus / city : Infinity
  const part = ratio < 0.02 ? 'next to nothing' : ratio < 0.95 ? `${Math.round(ratio * 100)} percent of that` : ratio < 1.05 ? 'about as much' : `${ratio.toFixed(1)} times as much`
  const sites = two.compute > 0 ? 'both Colossus sites draw' : 'Colossus 1 draws'
  return {
    ms,
    city,
    colossus,
    ratio,
    lines: one.tva + two.tva,
    turbines: one.turbines + two.turbines,
    rest: one.solar + two.solar + one.battery + two.battery,
    chips,
    company,
    text: colossus > 0 ? `The city draws ${megawatts(city)}, and ${sites} ${part}: ${megawatts(colossus)}.` : `The city draws ${megawatts(city)}. There is no Colossus yet.`,
  }
}

// ---- for the desk -------------------------------------------------------------------------------------------------

const MLGW_2024 = { name: 'MLGW, facts and figures 2024', url: 'https://www.mlgw.com/images/content/files/pdf/about_pdf/2024factsfigures.pdf' }
const EPOCH = { name: 'Epoch AI, data center directory (CC BY 4.0)', url: 'https://epoch.ai/data/ai-data-centers/directory/colossus-2' }

/** Entries for src/city/scenarios.ts. Best with the POWER lens on. */
export const POWER_SCENARIOS: readonly Scenario[] = [
  {
    id: 'heat',
    title: 'Heat and a mild night',
    tag: 'Heat, July 2026',
    kind: 'simulation',
    when: 'July 28, 2026, beside a night in April',
    text: 'At 98 degrees the city draws more than three times as much power as on a mild night in April. The wires are warm and hang lower, and the two TVA plants beside the city run near full power. Jump to the night and compare.',
    at: () => HOT,
    rate: 60,
    levers: {},
    view: POWER_VIEWS.allen,
    moments: () => [
      { ms: orderOn(HOT)?.from ?? HOT - 2 * HOUR, label: 'Data centers are asked to cut back', basis: 'simulated' },
      { ms: HOT, label: 'The hottest hour', basis: 'simulated' },
      { ms: MILD, label: 'A mild night in April', basis: 'simulated' },
    ],
    sources: [
      { name: 'NOAA, daily temperatures at Memphis airport', url: 'https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily' },
      MLGW_2024,
      { name: 'U.S. Energy Information Administration, hourly demand', url: 'https://www.eia.gov/electricity/gridmonitor/' },
    ],
  },
  {
    id: 'colossus-growth',
    title: 'Colossus beside the city',
    tag: 'Colossus, 2024 to 2027',
    kind: 'reconstruction',
    when: 'July 2024 to July 2027, always at nine in the evening',
    text: 'In two and a half years the two Colossus sites went from nothing to more power than all other customers of the city utility draw on a mild evening, by this calculation. Epoch AI estimates the computers from satellite pictures; how hard they work at each hour is assumed.',
    at: () => GROWTH[4]!.ms,
    rate: 1,
    levers: {},
    view: POWER_VIEWS.freeport,
    moments: () => GROWTH,
    sources: [
      EPOCH,
      {
        name: 'WKMS, TVA approves 150 megawatts, November 7, 2024',
        url: 'https://www.wkms.org/energy/2024-11-07/at-board-meeting-in-murray-tva-approves-power-agreement-for-elon-musks-supercomputer-in-memphis-tenn',
      },
      {
        name: 'Data Center Dynamics, the 500,000-volt connection',
        url: 'https://www.datacenterdynamics.com/en/news/tennessee-valley-authority-connects-spacexsis-12gw-colossus-2-data-center-to-its-grid/',
      },
      { name: 'Mississippi DEQ, agreed order of July 30, 2026', url: 'https://opcgis.deq.state.ms.us/ensearchonline/get_doc.aspx?dt=order&id=1862315' },
    ],
  },
]
