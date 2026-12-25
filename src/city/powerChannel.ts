/**
 * The POWER channel: what the desk, the tape and the sends tell about electricity in Memphis. The numbers come from
 * power.ts and powerTables.ts; here they are put into words.
 */
import { fromLocal, localParts } from '../core/time'
import { sunCrossing } from './evening'
import type { Levers } from './levers'
import {
  ORDER_HOURS,
  RECORD_MW,
  USUAL_PEAK_MW,
  colossus1,
  colossus2,
  customers,
  customersDark,
  demandMW,
  orderOn,
  peakOfDay,
  plantMW,
  stormOf2003,
  temperatureC,
  temperatureIsMeasured,
} from './power'
import * as T from './powerTables'
import type { Basis, Channel, Happening, Reading, ViewSpec } from './types'

export const POWER_COLOR = '#F26B3A'

const HOUR = 3600000
const DAY = 24 * HOUR
/** No count of customers from before this day is at hand. */
const COUNTED = fromLocal(1999, 1, 1)
/** The sun is this low when most photocells have switched the street lights on. */
const LAMPS = -2.4
/** The storm of 2003 reached downtown at 6:45 in the morning. */
export const STORM_MS = fromLocal(2003, 7, 22, 6, 45)

/** Views worth a flight, east, north, up. */
export const POWER_VIEWS = {
  city: { from: [-900, 120, 180], to: [800, 60, 30], fov: 46 },
  /** Where the 161,000-volt lines of Allen start for the city, with Colossus 1 behind. */
  allen: { from: [-7350, -7900, 120], to: [-7930, -8640, 24], fov: 46 },
  /** The 500,000-volt station beside Colossus 2. */
  freeport: { from: [620, -16160, 95], to: [1120, -16520, 12], fov: 46 },
  southaven: { from: [2520, -17950, 120], to: [1900, -18320, 10], fov: 46 },
  /** A street in the south of the city whose poles and lamps are on the map. */
  streets: { from: [5019, -3602, 42.5], to: [5015, -3440, 40.5], fov: 54 },
} as const satisfies Record<string, ViewSpec>

const round = (n: number, step: number): string => (Math.round(n / step) * step).toLocaleString('en-US')
export const megawatts = (mw: number): string => `${round(mw, 10)} MW`
export const fahrenheit = (celsius: number): string => `${Math.round(celsius * 1.8 + 32)} \u00b0F`.replace('-', '\u2212')

/** Events with a date, for whoever visits it. Deadlines in the future are marked as such in the words. */
const DATED: readonly { ms: number; title: string; detail: string; basis: Basis; view: ViewSpec; hours?: number }[] = [
  {
    ms: STORM_MS,
    title: '338,000 customers lose power',
    detail:
      'A line of storms crosses the county in half an hour. More than 80 percent of the customers are dark. Over 1,300 poles have to be repaired or replaced, and the last homes wait two weeks.',
    basis: 'observed',
    view: POWER_VIEWS.city,
    hours: 12,
  },
  {
    ms: fromLocal(2025, 5, 1, 12),
    title: 'Colossus 1 gets its own substation',
    detail: 'It can now take 150 MW from the grid instead of 8. TVA had approved that in November 2024, on condition that the site can cut its load within 30 minutes of a call.',
    basis: 'reconstructed',
    view: POWER_VIEWS.allen,
  },
  {
    ms: fromLocal(2025, 1, 22, 8),
    title: 'The whole TVA region sets a record: 35,319 MW',
    detail: 'A cold morning in all seven states that TVA serves. The figure is preliminary.',
    basis: 'observed',
    view: POWER_VIEWS.allen,
  },
  {
    ms: T.LINE_500,
    title: 'Colossus 2 is connected at 500,000 volts',
    detail:
      'TVA confirmed the connection and gave no figure. Elon Musk wrote that it brings almost a gigawatt. The mayor of Southaven said that fewer gas turbines would run now. The NAACP says in its lawsuit that they are illegal without a permit; the court has not decided.',
    basis: 'observed',
    view: POWER_VIEWS.freeport,
  },
  ...(
    [
      [2027, 1, 1, 41],
      [2027, 4, 28, 25],
      [2027, 5, 9, 11],
      [2027, 7, 15, 0],
    ] as const
  ).map(([y, m, d, n]) => ({
    ms: fromLocal(y, m, d),
    title: n ? `Deadline: no more than ${n} temporary turbines` : 'Deadline: no temporary turbine is left',
    detail:
      'From the order that the state of Mississippi and the company signed in July 2026 for the plant in Southaven. The 41 permanent turbines that the state approved there are not part of it.',
    basis: 'simulated' as const,
    view: POWER_VIEWS.southaven,
  })),
]

const crossings = new Map<string, number>()
/** When the photocells switch on the day of `noon`, in the evening or in the morning. Kept, because the desk asks often. */
function lampsAt(noon: number, morning: boolean): number {
  const key = `${noon}${morning}`
  let ms = crossings.get(key)
  if (ms === undefined) {
    if (crossings.size > 400) crossings.clear()
    crossings.set(key, (ms = sunCrossing(noon, LAMPS, morning)))
  }
  return ms
}

/** `levers`: the city's own, read anew at every call. */
export function powerChannel(levers: Readonly<Levers>): Channel {
  const readings = (ms: number): Reading[] => {
    const measured = temperatureIsMeasured(ms) && levers.weather === 'fair'
    const storm = stormOf2003((ms - STORM_MS) / DAY)
    const one = colossus1(ms, levers)
    const two = colossus2(ms, levers)
    const out: Reading[] = [
      {
        label: 'City load',
        value: megawatts(demandMW(ms, levers)),
        basis: 'simulated',
        note: `Worked out from the hour, the weekday and the ${measured ? 'temperature measured that day' : 'usual temperature for the season'}, without the Colossus sites. MLGW publishes the peak of each year; its record is ${RECORD_MW.toLocaleString('en-US')} MW, on August 15, 2007 (3,484 in a first count the next day). With power alone on the desk, a circle of light lies round every substation, three acres for each megawatt used there.`,
      },
    ]
    if (levers.outage > 0.005)
      out.push({
        label: 'Without power',
        value: ms < COUNTED ? `${Math.round(100 * levers.outage)} percent of the city` : `${customersDark(ms, levers).toLocaleString('en-US')} customers`,
        basis: storm > 0 && Math.abs(levers.outage - storm) < 0.03 ? 'reconstructed' : 'simulated',
        note: `${ms < COUNTED ? '' : `Of about ${round(customers(ms), 1000)} that MLGW supplies. `}Around every substation the districts go dark one after the other.`,
      })
    if (one.compute > 0) {
      const both = two.compute > 0
      const running = one.turbinesRunning + two.turbinesRunning
      const standing = one.turbinesStanding + two.turbinesStanding
      out.push({
        label: both ? 'Both Colossus sites' : 'Colossus 1',
        value: megawatts(one.demand + two.demand),
        basis: levers.outage > 0.5 ? 'simulated' : one.basis,
        note: `${both ? two.note : one.note}${levers.outage > 0.5 ? ' With the big lines down, the computers are assumed to run on whatever the turbines on the site can make.' : ''}`,
      })
      if (one.curtailed || two.curtailed) {
        const now = one.tva + two.tva
        const usual = colossus1(ms - 12 * HOUR, levers).tva + colossus2(ms - 12 * HOUR, levers).tva
        out.push({
          label: 'Asked to cut back',
          value: `${megawatts(Math.max(0, usual - now))} less from the lines`,
          basis: 'simulated',
          note: 'Batteries and turbines on the sites step in. MLGW gave data centers 15 such orders in the first eight months of 2026 and did not name the days; here they fall on the days the TVA region drew the most.',
        })
      } else
        out.push({
          label: 'Gas turbines on site',
          value: `${running} of ${standing} running`,
          basis: one.basis,
          note: `Counted on the list of the state of Mississippi, on a county permit and in pictures from above. How many run is worked out from what the lines bring${both ? '; the mayor of Southaven said that 45 of the temporary ones ran on November 30, 2026' : ''}.`,
        })
    } else {
      const p = plantMW(ms, levers)
      if (ms >= T.SOUTHAVEN_OPEN)
        out.push({
          label: 'TVA Allen and Southaven',
          value: megawatts(p.allen + p.southaven),
          basis: 'simulated',
          note: 'The two gas plants beside the city. Hourly records of 2025 show both running nearly all year, hardest on summer afternoons.',
        })
    }
    if (out.length < 4)
      out.push({
        label: 'Air at the airport',
        value: fahrenheit(temperatureC(ms, levers)),
        basis: measured ? 'reconstructed' : 'simulated',
        note: measured ? 'Between the measured high and low of the day.' : 'Usual for the season and the weather.',
      })
    return out.slice(0, 4)
  }

  const happenings = (from: number, to: number): Happening[] => {
    const out: Happening[] = []
    const add = (key: string, h: Omit<Happening, 'id' | 'channel'>) => {
      if (h.ms >= from && h.ms < to) out.push({ ...h, id: `power-${key}`, channel: 'power' })
    }
    // Day by day on the calendar, not in steps of 24 hours: twice a year a day is longer or shorter
    const first = localParts(from - DAY)
    for (let i = 0; ; i++) {
      const noon = fromLocal(first.year, first.month, first.day + i, 12)
      if (noon > to + DAY) break
      const p = localParts(noon)
      const key = `${p.year}-${p.month}-${p.day}`
      const dark = customersDark(noon, levers)

      const peak = peakOfDay(noon, levers)
      const warmth = temperatureC(peak.ms, levers)
      const top = Math.max(peak.mw * (1 - levers.outage), 0)
      const why =
        warmth > 27
          ? p.year < 1953
            ? `It is ${fahrenheit(warmth)}, but hardly any home has air conditioning yet.`
            : p.year < 1970
              ? `It is ${fahrenheit(warmth)}, and more homes have air conditioning every year.`
              : `It is ${fahrenheit(warmth)} and the air conditioners of a whole county run.`
          : warmth < 8
            ? p.year < 1953
              ? `It is ${fahrenheit(warmth)}, but most homes are heated with coal or gas.`
              : `It is ${fahrenheit(warmth)} and the heaters run.`
            : `On a mild day lights${p.year < 1953 ? ' and stoves' : ', stoves and screens'} make the top.`
      if (p.year === 2007 && p.month === 8 && p.day === 15)
        add(`peak-${key}`, {
          ms: peak.ms,
          title: `The record: ${RECORD_MW.toLocaleString('en-US')} MW`,
          detail: `${why} It is still the highest hour on MLGW\u2019s list, which goes up to 2024.`,
          basis: 'observed',
          view: POWER_VIEWS.city,
        })
      else if (levers.outage < 0.99)
        add(`peak-${key}`, {
          ms: peak.ms,
          title: `Demand peaks at ${megawatts(top)}`,
          detail:
            dark > 1000
              ? `It is ${fahrenheit(warmth)}. With power for everybody it would be ${megawatts(peak.mw)}.`
              : `${why} That is ${Math.round((100 * top) / RECORD_MW)} percent of the record of August 2007.`,
          basis: 'simulated',
          view: POWER_VIEWS.city,
        })

      const dusk = lampsAt(noon, false)
      const dawn = lampsAt(noon, true)
      if (dark > 1000)
        add(`dark-${key}`, {
          ms: dusk,
          until: lampsAt(fromLocal(p.year, p.month, p.day + 1, 12), true),
          title:
            noon < COUNTED
              ? `Night falls and ${Math.round(100 * levers.outage)} percent of the city has no power`
              : `Night falls on ${dark.toLocaleString('en-US')} customers without power`,
          detail: 'Their street lights, signals and windows stay dark. Crews first mend the lines that serve the most people, so small groups of homes wait longest.',
          basis: 'simulated',
          view: POWER_VIEWS.city,
        })
      else
        add(`lamps-${key}`, {
          ms: dusk,
          title: 'The street lights come on',
          detail: `${p.year < 1970 ? 'They light street by street' : 'Each lamp has its own photocell, so they light one by one'} as the sky dims. MLGW counted ${T.STREET_LIGHTS.toLocaleString('en-US')} of them in 2024.`,
          basis: 'simulated',
          view: POWER_VIEWS.streets,
        })
      if (levers.outage < 0.99)
        add(`dawn-${key}`, {
          ms: dawn,
          title: 'The street lights go out',
          detail: `${p.year < 1970 ? 'The sky is bright enough.' : 'The photocells see enough sky.'}${demandMW(dawn + 2 * HOUR, levers) > demandMW(dawn, levers) * 1.02 ? ' The city wakes up and draws more power by the minute.' : ''}`,
          basis: 'simulated',
          view: POWER_VIEWS.streets,
        })

      const order = orderOn(noon, levers)
      if (order) {
        const middle = order.from + (ORDER_HOURS / 2) * HOUR
        const before = order.from - HOUR
        const second = colossus2(before, levers).tva
        const less = colossus1(before, levers).tva + second - colossus1(middle, levers).tva - colossus2(middle, levers).tva
        const who = second > 50 ? 'both Colossus sites take' : 'Colossus 1 takes'
        const live = second > 50 ? 'live' : 'lives'
        // With the lines down there is nothing left to give up
        if (less > 20)
          add(`order-${key}`, {
            ms: order.from,
            until: order.until,
            title: 'Data centers are asked to cut back',
            detail: `Within half an hour ${who} ${megawatts(less)} less from the lines and ${live} on batteries and turbines. MLGW gave 15 such orders in 2026 up to September 1 and did not name the days; this one is a guess.`,
            basis: 'simulated',
            view: POWER_VIEWS.allen,
          })
      }
    }
    for (const d of DATED) add(`dated-${d.ms}`, { ms: d.ms, title: d.title, detail: d.detail, basis: d.basis, view: d.view, ...(d.hours ? { until: d.ms + d.hours * HOUR } : {}) })
    return out
  }

  return {
    id: 'power',
    name: 'Power',
    color: POWER_COLOR,
    unit: 'megawatts, as a share of a usual yearly peak',
    activity: (ms) => Math.min(1.1, demandMW(ms, levers) / USUAL_PEAK_MW),
    readings,
    happenings,
  }
}
