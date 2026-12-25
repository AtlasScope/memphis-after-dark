import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { Ray, Vector3 } from 'three'
import { beforeAll, describe, expect, it, vi } from 'vitest'
import { Flow, lit, sagM, wireWarmth } from '../src/city/gridFlow'
import { DEFAULT_LEVERS, type Levers, type WeatherKind } from '../src/city/levers'
import {
  colossus1,
  colossus2,
  customers,
  customersDark,
  demandMW,
  history,
  loadDays,
  orderOn,
  peakOfDay,
  plantMW,
  stormOf2003,
  sunlight,
  temperatureC,
  temperatureIsMeasured,
  wantedMW,
  type SitePower,
} from '../src/city/power'
import { powerChannel } from '../src/city/powerChannel'
import { besideTheCity, GROWTH, heatBesideNight, HOT, MILD, POWER_SCENARIOS, stormDay, stormSpans } from '../src/city/powerStories'
import * as T from '../src/city/powerTables'
import { mulberry32 } from '../src/core/random'
import { fromLocal, localParts } from '../src/core/time'
import type { GridFile } from '../src/world/grid.decode'
import { lineName, pickGrid } from '../src/world/gridPick'
import { straighten } from '../src/world/gridRoutes'
import { leanToSun, tablesIn } from '../src/world/gridSolar'
import { linesOfLamps, openGrid, type Streets } from '../src/world/gridStreets'
import type { Lamps } from '../src/world/lights.decode'

// Twenty-five years hour by hour take a while on a busy machine
vi.setConfig({ testTimeout: 30000 })

const HOUR = 3600000
const DAY = 24 * HOUR
const data = (path: string): ArrayBuffer => {
  const b = gunzipSync(readFileSync(new URL(`../public/data/${path}`, import.meta.url)))
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer
}
const text = (path: string) => readFileSync(new URL(`../${path}`, import.meta.url), 'utf8')
const at = (y: number, m: number, d: number, h = 0, min = 0) => fromLocal(y, m, d, h, min)
const levers = (l: Partial<Levers>): Levers => ({ ...DEFAULT_LEVERS, ...l })

let file: GridFile
let streets: Streets
let flow: Flow

beforeAll(() => {
  loadDays(data('grid/days.bin'))
  ;({ file, streets } = openGrid(data('grid/grid.bin'), data('light/lamps.bin')))
  flow = new Flow(file.net)
}, 60000)

/** What reaches a site less what it draws. */
const gap = (s: SitePower) => s.tva + s.turbines + s.solar + s.battery - s.demand

describe('supply equals demand', () => {
  it('at both Colossus sites, at any time and under any lever', () => {
    const r = mulberry32(5)
    const weathers: WeatherKind[] = ['clear', 'fair', 'overcast', 'rain', 'storm', 'fog', 'snow']
    const worst = { gap: 0, least: 0, charge: 0, running: 0, demand: 0 }
    for (let i = 0; i < 3000; i++) {
      const ms = at(2024, 7, 1) + r() * 1300 * DAY
      const l = levers({ outage: i % 3 ? 0 : r(), weather: weathers[Math.floor(r() * 7)]! })
      for (const s of [colossus1(ms, l), colossus2(ms, l)]) {
        worst.gap = Math.max(worst.gap, Math.abs(gap(s)))
        worst.least = Math.min(worst.least, s.demand, s.tva, s.turbines, s.solar, s.water, s.turbinesRunning)
        worst.charge = Math.max(worst.charge, -s.charge, s.charge - 1)
        worst.running = Math.max(worst.running, s.turbinesRunning - s.turbinesStanding, s.temporaryRunning - s.temporaryStanding)
        worst.demand = Math.max(worst.demand, s.demand - 1.25 * s.compute)
      }
    }
    expect(worst.gap).toBeLessThan(1e-6)
    expect(worst.least).toBeGreaterThan(-1e-9)
    expect(worst).toMatchObject({ charge: 0, running: 0, demand: 0 })
  })

  it('at every station of the network', () => {
    const r = mulberry32(8)
    const { nodes, a, b } = file.net
    const put = Float64Array.from(nodes, (_, i) => (i ? (r() - 0.6) * 300 : 0))
    const mw = flow.solve(put)
    const left = Float64Array.from(put)
    for (let i = 0; i < mw.length; i++) {
      left[a[i]!]! -= mw[i]!
      left[b[i]!]! += mw[i]!
    }
    for (let i = 1; i < nodes.length; i++) expect(Math.abs(left[i]!)).toBeLessThan(1e-6)
    // The network beyond the map makes up the difference, no more and no less
    expect(left[0]!).toBeCloseTo(
      put.reduce((x, y) => x + y, 0),
      5,
    )
  })

  it('for the whole county: what the plants and the lines from outside bring is what is used', () => {
    for (const [ms, l] of [
      [HOT, DEFAULT_LEVERS],
      [MILD, DEFAULT_LEVERS],
      [at(2026, 12, 24, 19), levers({ outage: 0.45 })],
      [at(2003, 7, 22, 21), levers({ outage: stormOf2003(0.6) })],
    ] as const) {
      const s = flow.at(ms, l)
      expect(s.city).toBeCloseTo(demandMW(ms, l), 6)
      expect(s.colossus1).toBeCloseTo(colossus1(ms, l).tva, 6)
      expect(s.colossus2).toBeCloseTo(colossus2(ms, l).tva, 6)
      expect(s.allen + s.southaven + s.rest).toBeCloseTo(s.city + s.neighbours + s.colossus1 + s.colossus2, 6)
      let outside = 0
      s.mw.forEach((mw, i) => (outside += file.net.a[i] === 0 ? mw : file.net.b[i] === 0 ? -mw : 0))
      expect(outside).toBeCloseTo(s.rest, 4)
      // The circles of light round the stations together are the city and its neighbours
      expect(s.taken.reduce((x, y) => x + y, 0)).toBeCloseTo(s.city + s.neighbours, 6)
    }
  })

  it('lets power change its voltage only inside a station, never where two lines share a tower', () => {
    const { nodes, a, b } = file.net
    const changes = file.branches.filter((q, i) => q.line >= 0 && a[i]! > 0 && b[i]! > 0 && nodes[a[i]!]!.kv !== nodes[b[i]!]!.kv)
    // One line south of the city has two voltages on the map, one for each half
    expect(changes.length).toBeLessThanOrEqual(1)
  })

  it('sends no more through a line than it can take on a hot afternoon, give or take the guessed values', () => {
    const { mw } = flow.at(HOT)
    const most = mw.reduce((top, v, i) => Math.max(top, Math.abs(v) / file.net.mw[i]!), 0)
    expect(most).toBeGreaterThan(0.5)
    expect(most).toBeLessThan(1.05)
  })
})

describe('published figures', () => {
  it('meets the yearly peaks of MLGW', () => {
    // Every day of these summers; the other years are checked on the hottest day alone
    for (const [year, days] of [
      [2007, 107],
      [2012, 107],
      [2020, 107],
      [2024, 107],
    ] as const) {
      let top = 0
      for (let i = 0; i < days; i++) top = Math.max(top, peakOfDay(at(year, 6, 1 + i, 12)).mw)
      expect(top / T.YEARLY_PEAK[year]!, `${year}`).toBeGreaterThan(0.99)
      expect(top / T.YEARLY_PEAK[year]!, `${year}`).toBeLessThan(1.01)
    }
  })

  it('has the record on August 15, 2007 and nothing above it since', () => {
    const peak = peakOfDay(at(2007, 8, 15, 12))
    expect(peak.mw).toBeGreaterThan(0.995 * T.RECORD_MW)
    expect(peak.mw).toBeLessThan(1.005 * T.RECORD_MW)
    for (let y = 2008; y <= 2026; y++) for (let d = 0; d < 80; d += 1) expect(wantedMW(at(y, 6, 20 + d, 16))).toBeLessThan(T.RECORD_MW * 1.005)
  })

  it('sells as much energy in a year as MLGW reports', () => {
    for (const year of [2007, 2020]) {
      let gwh = 0
      for (let t = at(year, 1, 1); t < at(year + 1, 1, 1); t += 2 * HOUR) gwh += (wantedMW(t) * 2) / 1000
      expect(Math.abs(gwh / T.YEARLY_ENERGY[year]! - 1), `${year}`).toBeLessThan(0.03)
    }
  })

  it('counts customers and street lights as MLGW does', () => {
    expect(customers(at(2024, 7, 1, 13))).toBe(439607)
    expect(customers(at(2003, 7, 22))).toBe(420000)
    expect(customersDark(at(2024, 7, 1, 13), levers({ outage: 0.5 }))).toBe(220000)
    expect(T.STREET_LIGHTS).toBe(111145)
  })

  it('follows the storm of 2003 day by day', () => {
    expect(stormOf2003(-0.1)).toBe(0)
    expect(stormOf2003(0) * T.CUSTOMERS_2003).toBeCloseTo(338000, 0)
    expect(stormOf2003(0)).toBeGreaterThan(0.8)
    expect(stormOf2003(10) * T.CUSTOMERS_2003).toBeCloseTo(47000, 0)
    expect(stormOf2003(15)).toBe(0)
    expect(stormOf2003(400)).toBe(0)
    for (let d = 0; d < 15; d += 0.25) expect(stormOf2003(d + 0.25)).toBeLessThan(stormOf2003(d))
  })

  it('gives Colossus 1 what TVA approved, and takes it away during an order', () => {
    expect(colossus1(at(2024, 8, 1, 12)).tva).toBeLessThanOrEqual(8)
    expect(colossus1(at(2025, 6, 1, 12)).tva).toBeCloseTo(150, 0)
    // "One 150-megawatt load fell to about 5"
    const order = orderOn(HOT)!
    expect(colossus1(order.from - HOUR).tva).toBeCloseTo(150, 0)
    expect(colossus1(order.from + 0.5 * HOUR).tva).toBeCloseTo(5, 0)
    expect(colossus1(order.until - 60000).curtailed).toBe(true)
    expect(colossus1(order.until + HOUR).tva).toBeCloseTo(150, 0)
  })

  it('has fifteen orders in 2026 up to the first of September', () => {
    let n = 0
    for (let i = 0; i < 243; i++) if (orderOn(at(2026, 1, 1 + i, 12))) n++
    expect(n).toBe(15)
  })

  it('has every temporary turbine of the state order, until its last day', () => {
    expect(T.LISTED.reduce((n, [, , , units]) => n + units, 0)).toBe(68)
    expect(T.LISTED.reduce((n, [, , mw, units]) => n + mw * units, 0)).toBeCloseTo(1879, 0)
    const standing = (y: number, m: number, d: number) => colossus2(at(y, m, d, 12)).temporaryStanding
    expect(standing(2025, 7, 31)).toBe(0)
    expect(standing(2025, 8, 30)).toBe(18)
    expect(standing(2026, 7, 16)).toBe(68)
    expect(standing(2026, 9, 11)).toBe(57)
    expect(standing(2026, 12, 31)).toBe(55)
    expect(standing(2027, 1, 1)).toBe(41)
    expect(standing(2027, 7, 14)).toBe(2)
    expect(standing(2027, 7, 15)).toBe(0)
  })

  it('takes no forecast for a count: chips stay at the last number that somebody estimated', () => {
    const last = history(at(2026, 10, 28))
    expect(last.chips).toBe(780000)
    for (const ms of [at(2026, 12, 24), at(2027, 7, 1), at(2035, 1, 1)]) expect(history(ms).chips).toBe(last.chips)
  })

  it('runs as many turbines in Southaven as the mayor said', () => {
    const running = (ms: number) => colossus2(ms).temporaryRunning
    expect(Math.abs(running(at(2026, 11, 30, 12)) - 45)).toBeLessThanOrEqual(4)
    expect(Math.abs(running(at(2026, 12, 5, 12)) - 21)).toBeLessThanOrEqual(4)
    expect(Math.abs(running(at(2026, 12, 31, 12)) - 12)).toBeLessThanOrEqual(4)
    expect(colossus2(at(2027, 7, 16)).temporaryStanding).toBe(0)
  })

  it('starts and stops the TVA plants when it happened', () => {
    expect(plantMW(at(1959, 6, 1, 15))).toEqual({ allen: 0, southaven: 0 })
    // Until 1965 Allen was the city's own and made no more than the city used
    for (let d = 0; d < 1900; d += 9.3) {
      const ms = at(1959, 8, 1) + d * DAY
      expect(plantMW(ms).allen).toBeLessThanOrEqual(demandMW(ms) + 1e-9)
    }
    expect(plantMW(at(1990, 7, 10, 15)).allen).toBeGreaterThan(500)
    expect(plantMW(at(2003, 5, 29)).southaven).toBe(0)
    expect(plantMW(at(2003, 7, 1, 15)).southaven).toBeGreaterThan(500)
  })

  it('evaporates 800,000 to 820,000 gallons a day at Colossus 1 on an ordinary day of 2026', () => {
    let gallons = 0
    for (let h = 0; h < 24; h++) gallons += colossus1(at(2026, 5, 6, h)).water / 24
    expect(gallons).toBeGreaterThan(760000)
    expect(gallons).toBeLessThan(860000)
    expect(colossus2(HOT).water).toBe(0)
  })

  it('knows the chips and names of the company by date', () => {
    expect(history(at(2024, 7, 22, 13)).chips).toBeCloseTo(32000, -2)
    expect(history(at(2025, 2, 17, 12)).colossus1.chips).toBeCloseTo(200000, -2)
    expect(history(at(2026, 7, 5)).company).toBe('xAI')
    expect(history(at(2026, 7, 7)).company).toBe('SpaceXAI')
    expect(history(at(2026, 10, 5)).company).toBe('SpaceXSI')
    expect(history(at(2023, 1, 1))).toMatchObject({ chips: 0, compute: 0 })
  })

  it('has the measured heat of the days it tells about', () => {
    expect(temperatureIsMeasured(HOT)).toBe(true)
    expect(temperatureC(HOT) * 1.8 + 32).toBeCloseTo(98, 0)
    expect(temperatureIsMeasured(at(2040, 1, 1))).toBe(false)
  })
})

describe('nothing jumps', () => {
  /** Largest change from one minute to the next. */
  const steepest = (f: (ms: number) => number, from: number, hours: number) => {
    let most = 0
    let last = f(from)
    for (let t = from + 60000; t <= from + hours * HOUR; t += 60000) {
      const v = f(t)
      most = Math.max(most, Math.abs(v - last))
      last = v
    }
    return most
  }

  it('in the demand of the city: never steeper than the measured hours are', () => {
    // The steepest hour in the table is 105 MW of base load and 14 MW for each of 17 degrees; a curve is steeper in its middle
    const limit = (1.5 * (105 + 14 * 17)) / 60
    for (const from of [HOT - 20 * HOUR, at(2026, 1, 26, 12), at(2026, 12, 31, 12), at(2007, 8, 14, 12)]) expect(steepest((t) => demandMW(t), from, 40)).toBeLessThan(limit)
    // Also in the nights when the clocks change
    for (const from of [at(2026, 3, 7, 12), at(2026, 10, 31, 12)]) expect(steepest((t) => demandMW(t), from, 40)).toBeLessThan(limit)
  })

  it('when a plant is built, changes its fuel or loses its lines', () => {
    for (const from of [at(1959, 6, 28), at(1964, 12, 28), at(2003, 5, 28), at(2018, 3, 28)])
      for (const key of ['allen', 'southaven'] as const)
        expect(
          steepest((t) => plantMW(t)[key], from, 96),
          key,
        ).toBeLessThan(6)
    let last = plantMW(HOT)
    for (let k = 1; k <= 400; k++) {
      const next = plantMW(HOT, levers({ outage: k / 400 }))
      expect(Math.abs(next.allen - last.allen) + Math.abs(next.southaven - last.southaven)).toBeLessThan(40)
      last = next
    }
    expect(last).toEqual({ allen: 0, southaven: 0 })
  })

  it('at the sites: an order takes half an hour, a cloudless morning longer', () => {
    // Nearly all of 950 MW within 30 minutes, along a curve that is 1.5 times as steep in its middle
    const limit = (mw: number) => (1.6 * mw) / 30
    for (const from of [HOT - 14 * HOUR, at(2027, 7, 20, 3), at(2026, 12, 31, 12)]) {
      for (const key of ['demand', 'tva', 'turbines', 'battery', 'solar'] as const) {
        expect(
          steepest((t) => colossus1(t)[key], from, 36),
          key,
        ).toBeLessThan(limit(300))
        expect(
          steepest((t) => colossus2(t)[key], from, 36),
          key,
        ).toBeLessThan(limit(950))
      }
      expect(steepest((t) => colossus1(t).charge, from, 36)).toBeLessThan(0.02)
    }
  })

  it('in the flows when the outage lever moves a little', () => {
    let last = flow.at(HOT)
    for (let k = 1; k <= 200; k++) {
      const s = flow.at(HOT, levers({ outage: k / 200 }))
      let most = 0
      s.mw.forEach((mw, i) => (most = Math.max(most, Math.abs(mw - last.mw[i]!))))
      expect(most, `outage ${k / 200}`).toBeLessThan(75)
      last = s
    }
    expect(last.city).toBeCloseTo(0, 6)
  })

  it('in the share of a district that still has power', () => {
    expect(lit([], 0.4)).toBe(1)
    expect(lit([0.2, 0.6], 0)).toBe(1)
    expect(lit([0.2, 0.6], 0.4)).toBeCloseTo(0.5, 6)
    expect(lit([0.2, 0.6], 1)).toBeCloseTo(0, 6)
  })
})

describe('whole years', () => {
  it('have no absurd value, from before the first power line to years nobody has seen', () => {
    for (const year of [1850, 1935, 1958, 1984, 2003, 2013, 2018, 2024, 2025, 2026, 2027, 2028, 2045]) {
      const found: string[] = []
      // Every hour of the day comes up once in 31 days
      for (let t = at(year, 1, 1); t < at(year + 1, 1, 1); t += 31 * HOUR) {
        const city = demandMW(t)
        const plants = plantMW(t)
        const c = temperatureC(t)
        const h = history(t)
        const say = (what: string) => found.push(`${what} at ${new Date(t).toISOString()}`)
        if (!(city >= 0 && city < 1.01 * T.RECORD_MW)) say(`city ${city}`)
        if (!(plants.allen >= 0 && plants.allen < 1100 && plants.southaven >= 0 && plants.southaven < 900)) say('plants')
        if (!(c > -26 && c < 43)) say(`${c} degrees`)
        if (!(h.chips >= 0 && h.compute >= 0)) say('chips')
        for (const s of [colossus1(t), colossus2(t)]) {
          if (!(Math.abs(gap(s)) < 1e-6 && s.demand >= 0 && s.demand < 1800 && s.tva >= 0 && s.turbines >= 0 && s.solar >= 0)) say('site')
          if (!(s.water >= 0 && s.water < 1.5e6 && s.charge >= 0 && s.charge <= 1)) say('site')
          if (year < 2024 && s.demand > 0) say('a site before its time')
        }
      }
      expect(found, `${year}`).toEqual([])
    }
  })

  it('that are invented have summers and winters like the measured ones', () => {
    const [hot, cold, peaks]: number[][] = [[], [], []]
    for (let year = 2030; year < 2050; year++) {
      let [top, low, most] = [-99, 99, 0]
      for (let d = 0; d < 62; d++) {
        const summer = at(year, 7, 1 + d, 16)
        top = Math.max(top, temperatureC(summer))
        low = Math.min(low, temperatureC(at(year, 1, 1 + d, 6)))
        most = Math.max(most, wantedMW(summer))
      }
      hot!.push(top)
      cold!.push(low)
      peaks!.push(most)
    }
    const mean = (a: number[]) => a.reduce((x, y) => x + y, 0) / a.length
    // Hottest day 1996 to 2026: 37.6 degrees on average, coldest night 9.6 below zero
    expect(mean(hot!)).toBeGreaterThan(36)
    expect(mean(hot!)).toBeLessThan(39)
    expect(mean(cold!)).toBeLessThan(-6)
    expect(mean(cold!)).toBeGreaterThan(-13)
    expect(mean(peaks!)).toBeGreaterThan(2800)
    expect(Math.max(...peaks!)).toBeLessThan(T.RECORD_MW)
  })
})

describe('levers', () => {
  it('moves the power from line to line when a part of the city goes dark', () => {
    const [before, after] = [flow.at(HOT), flow.at(HOT, levers({ outage: 0.6 }))]
    expect(after.city).toBeCloseTo(before.city * 0.4, 4)
    let moved = 0
    before.mw.forEach((mw, i) => (moved += Math.abs(mw - after.mw[i]!) > 20 ? 1 : 0))
    expect(moved).toBeGreaterThan(40)
    // The plants need not make as much, and Colossus 1 is assumed to lose its line when most lines are down
    expect(after.allen).toBeLessThan(before.allen)
    expect(colossus1(HOT, levers({ outage: 0.75 })).tva).toBe(0)
  })

  it('asks for more power in the heat and lets warm wires hang lower', () => {
    const storm = levers({ weather: 'storm' })
    expect(demandMW(HOT, storm)).toBeLessThan(demandMW(HOT))
    expect(sunlight(HOT)).toBeGreaterThan(0.5)
    expect(sunlight(MILD)).toBe(0)
    expect(sagM(200, 1300, wireWarmth(HOT).still)).toBeGreaterThan(sagM(200, 1300, wireWarmth(MILD).still) + 0.5)
    // A cold wire is short, but it never becomes a straight line
    expect(sagM(200, 1300, -60)).toBeGreaterThan(0.5)
    const p = [plantMW(HOT), plantMW(MILD)]
    expect(p[0]!.allen).toBeGreaterThan(p[1]!.allen)
    expect(plantMW(at(2002, 7, 1)).southaven).toBe(0)
  })

  it('hangs the wires in the shader by the same formula', () => {
    const glsl = text('src/render/shaders/wire.vert.glsl').replace(/\s+/gu, ' ')
    expect(glsl).toContain('s = span * span / (8.0 * curve)')
    expect(glsl).toContain('sag = sqrt(max(s * s + 0.375 * span * span * 1.93e-5 * warm, 0.05 * s * s))')
  })
})

describe('the channel', () => {
  const channel = powerChannel(DEFAULT_LEVERS)

  it('gives four readings at most, each with a basis and a note', () => {
    for (const ms of [HOT, MILD, at(1996, 5, 1, 12), at(2003, 7, 22, 21), at(2024, 9, 1), at(2027, 6, 1)]) {
      const all = channel.readings(ms)
      expect(all.length).toBeGreaterThanOrEqual(2)
      expect(all.length).toBeLessThanOrEqual(4)
      for (const r of all) {
        expect(r.note?.length).toBeGreaterThan(20)
        expect(`${r.label}${r.value}${r.note}`).not.toMatch(/NaN|undefined|Infinity|\u2014|!/u)
      }
      // The desk rebuilds its details when these change, so they may not flicker
      expect(channel.readings(ms + 1000).map((r) => r.label + r.note)).toEqual(all.map((r) => r.label + r.note))
    }
    // How many customers there were before 1999 is not known here, so the outage is told as a share of the city
    const dark = powerChannel(levers({ outage: 0.4 }))
    const outage = (ms: number) => dark.readings(ms).find((r) => /dark|without/iu.test(r.label))!.value
    expect(outage(at(1996, 5, 1, 12))).toBe('40 percent of the city')
    expect(outage(at(2026, 5, 1, 12))).toMatch(/^1\d\d,000 customers$/)
    const a = channel.activity(HOT)
    expect(a).toBeGreaterThan(0.9)
    expect(channel.activity(MILD)).toBeLessThan(0.35)
  })

  it('has one peak and one dusk for every day, also when the clocks change', () => {
    for (const [from, days] of [
      [at(2026, 3, 6, 23, 30), 5],
      [at(2026, 10, 30, 0, 30), 5],
      [at(2026, 7, 26), 5],
    ] as const) {
      const list = channel.happenings!(from, from + days * DAY)
      expect(new Set(list.map((h) => h.id)).size).toBe(list.length)
      const day = (ms: number) => localParts(ms).day
      const peaks = list.filter((h) => h.id.startsWith('power-peak')).map((h) => day(h.ms))
      expect(new Set(peaks).size).toBe(peaks.length)
      expect(peaks.length).toBeGreaterThanOrEqual(days - 1)
      expect(list.filter((h) => h.id.startsWith('power-lamps')).length).toBeGreaterThanOrEqual(days - 1)
      for (const h of list) {
        expect(h.ms).toBeGreaterThanOrEqual(from)
        expect(`${h.title}${h.detail}`).not.toMatch(/NaN|undefined|\u2014|!/u)
      }
    }
    expect(channel.happenings!(HOT - 6 * HOUR, HOT + HOUR).some((h) => h.id.startsWith('power-order'))).toBe(true)
  })
})

describe('the three comparisons', () => {
  it('says of the heat and the mild night what the numbers say', () => {
    const { hot, mild, rows } = heatBesideNight()
    expect(hot.city / mild.city).toBeGreaterThan(3)
    expect(hot.share).toBeLessThan(1)
    expect(hot.sag).toBeGreaterThan(mild.sag * 1.2)
    expect(hot.water.allen * 24).toBeLessThanOrEqual(7e6)
    expect(mild.water.allen * 24).toBeGreaterThanOrEqual(4e6)
    expect(hot.order).toBe(true)
    expect(rows.length).toBe(5)
  })

  it('turns the storm into steps of the outage lever', () => {
    const spans = stormSpans()
    spans.forEach((s, i) => {
      if (i) expect(s.from).toBe(spans[i - 1]!.until)
      expect(s.until).toBeGreaterThan(s.from)
      expect(s.levers.outage!).toBeLessThanOrEqual(i ? spans[i - 1]!.levers.outage! : 0.81)
    })
    expect(stormDay(10).dark).toBe(47000)
    // "about one customer in six"
    expect(1 / stormDay(7).share).toBeCloseTo(5.7, 0)
  })

  it('puts Colossus beside the city', () => {
    const all = GROWTH.map((g) => besideTheCity(g.ms))
    for (let i = 1; i < all.length; i++) expect(all[i]!.colossus).toBeGreaterThan(all[i - 1]!.colossus)
    for (const b of all) expect(b.lines + b.turbines + b.rest).toBeCloseTo(b.colossus, 6)
    // "more power than all other customers of the city utility draw on a mild evening"
    expect(besideTheCity(at(2026, 12, 6, 21)).ratio).toBeGreaterThan(1)
    expect(besideTheCity(at(2020, 1, 1)).text).toContain('no Colossus yet')
    for (const s of POWER_SCENARIOS) {
      expect(s.sources.length).toBeGreaterThan(1)
      for (const m of s.moments!(HOT)) expect(Number.isFinite(m.ms)).toBe(true)
    }
  })
})

describe('the file with the lines', () => {
  it('holds together', () => {
    const s = file.supports
    const { kinds, wires, loops, branches, net } = file
    const holds = (support: number) => kinds[s.kind[support]!]!.holds.length
    expect(file.towers).toBeGreaterThan(4500)
    expect(kinds.length).toBeLessThan(256)
    for (let i = 0; i < s.count; i++) {
      if (!(Number.isFinite(s.x[i]!) && Number.isFinite(s.y[i]!) && s.kind[i]! < kinds.length)) throw new Error(`support ${i}`)
      if (i < file.towers && (s.height[i]! < 6 || s.height[i]! > 100)) throw new Error(`height of ${i}: ${s.height[i]}`)
      if (i >= file.street && (s.height[i]! < 8 || s.height[i]! > 18)) throw new Error(`height of pole ${i}: ${s.height[i]}`)
    }
    for (let i = 0; i < wires.length; i += 6)
      if (wires[i + 2]! >= holds(wires[i]!) || wires[i + 3]! >= holds(wires[i + 1]!) || wires[i + 5]! >= file.lines.length) throw new Error(`wire ${i / 6}`)
    for (let i = 0; i < loops.length; i += 8) if (Math.max(loops[i]!, loops[i + 1]!, loops[i + 2]!) >= file.street) throw new Error(`loop ${i / 8}`)
    expect(branches.length).toBe(net.x.length)
    for (const b of branches) for (const p of b.path) expect(p).toBeLessThan(file.street)
    // No wire is fastened so low that a person could touch it
    for (let i = 0; i < wires.length; i += 6)
      for (const [support, hold] of [
        [wires[i]!, wires[i + 2]!],
        [wires[i + 1]!, wires[i + 3]!],
      ] as const) {
        const k = kinds[s.kind[support]!]!
        const y = k.holds[hold]![1] + s.height[support]! - k.size[0]
        if (y < 5) throw new Error(`${k.name} ${support} holds a wire at ${y.toFixed(1)} m`)
      }
    // The towers of the river crossings, as the lidar saw them
    expect(s.height.subarray(0, file.towers).filter((h) => h > 85).length).toBeGreaterThanOrEqual(3)
  })

  it('sorts all poles and spans of the streets into squares, each once', () => {
    let [poles, spans] = [0, 0]
    for (const c of streets.cells) {
      poles += c.poles[1] - c.poles[0]
      spans += c.spans[1] - c.spans[0]
    }
    expect(spans).toBe(file.spans.count)
    let own = 0
    for (let i = file.street; i < file.supports.count; i++) own += file.bare[i] ? 0 : 1
    expect(poles).toBe(own)
    expect(new Set(streets.spans).size).toBe(spans)
  })

  it('strings wires from lamp pole to lamp pole along one side of a street', () => {
    const row = (e: number[], n: number, az: number, wood = true) => e.map((x) => ({ e: x, n, az, wood }))
    const make = (posts: { e: number; n: number; az: number; wood: boolean }[]): Lamps => ({
      count: posts.length,
      cells: [],
      e: Float32Array.from(posts, (p) => p.e),
      n: Float32Array.from(posts, (p) => p.n),
      y: new Float32Array(posts.length).fill(30),
      kind: new Uint8Array(posts.length),
      az: Uint8Array.from(posts, (p) => p.az),
      lum: new Uint8Array(posts.length).fill(64),
      flags: Uint8Array.from(posts, (p) => (p.wood ? 2 : 0)),
      luck: new Float32Array(posts.length),
    })
    // Lamps every 55 m whose arms reach north over the street, then a gap of 200 m, then two more
    const plain = linesOfLamps(make([...row([0, 55, 110, 165], 0, 64), ...row([365, 420], 0, 64)]), [], [])
    expect(plain.pairs.length).toBe(4)
    expect(new Set(plain.root).size).toBe(2)
    // One lamp on a steel post: the line goes past it on a pole of its own
    const past = linesOfLamps(make([...row([0], 0, 64), ...row([55], 0, 64, false), ...row([110], 0, 64)]), [], [])
    expect(past.pairs.length).toBe(2)
    expect(past.lamp).toEqual([0, 1, 1])
    // Poles that are on the map already are left alone
    expect(linesOfLamps(make(row([0, 55, 110], 0, 64)), [0, 55, 110], [0, 0, 0]).pairs.length).toBe(0)
  })

  it('answers the pointer: towers, stations, and through the lens lines and circles', () => {
    const s = file.supports
    const state = flow.at(HOT, DEFAULT_LEVERS)
    const look = (from: Vector3, to: Vector3) => new Ray(from, to.clone().sub(from).normalize())
    // The tallest tower, from 300 m to its side
    let i = 0
    for (let k = 0; k < file.towers; k++) if (s.height[k]! > s.height[i]!) i = k
    const middle = new Vector3(s.x[i], s.y[i]! + s.height[i]! * 0.6, s.z[i])
    const side = new Vector3(Math.cos(s.turn[i]!), 0, Math.sin(s.turn[i]!))
    const tower = pickGrid(file, state, look(middle.clone().addScaledVector(side, 300), middle), 0.001, null, true)
    expect(tower?.title).toMatch(/volt line/)
    // The tops of the four on the banks of the river and the lake are 88 to 98 m above the ground in the lidar
    expect(s.height[i]).toBeGreaterThan(90)
    expect(s.height[i]).toBeLessThan(99)
    expect(tower?.detail).toContain(`${Math.round(s.height[i]! / 0.3048)} feet high, measured from the air`)
    expect(tower?.distance).toBeCloseTo(300, -1)
    // A named station from straight above, by day and with the city dark
    const n = file.net.nodes.findIndex((q) => q.weight > 0.01 && q.yard >= 0 && file.yards[q.yard]!.name !== '')
    const k = file.yard + file.net.nodes[n]!.yard
    const down = look(new Vector3(s.x[k]!, s.y[k]! + 400, s.z[k]! + 5), new Vector3(s.x[k], s.y[k], s.z[k]))
    const name = file.yards[file.net.nodes[n]!.yard]!.name
    expect(pickGrid(file, state, down, 0.001, null, true)).toMatchObject({ title: name, basis: 'simulated' })
    expect(pickGrid(file, state, down, 0.001, null, true)!.detail).toMatch(/About \d+ MW leave here/)
    expect(pickGrid(file, flow.at(HOT, levers({ outage: 1 })), down, 0.001, null, true)!.detail).toMatch(/dark/)
    // Stations that feed no streets say what they are for
    const over = (e: number, north: number) => {
      const yard = file.yards.findIndex((_, i) => Math.hypot(s.x[file.yard + i]! - e, -s.z[file.yard + i]! - north) < 40)
      const j = file.yard + yard
      return pickGrid(file, state, look(new Vector3(s.x[j]!, s.y[j]! + 400, s.z[j]! + 5), new Vector3(s.x[j], s.y[j], s.z[j])), 0.001, null, true)
    }
    expect(over(28671, 3340)?.detail).toMatch(/Transformers join lines of 500,000 and 161,000 volts here/)
    expect(over(1820, -16785)).toMatchObject({ basis: 'observed' })
    expect(over(1820, -16785)?.detail).toMatch(/TVA plant beside it/)
    expect(over(-8726, -9090)?.detail).toMatch(/serves Colossus 1/)
    expect(over(-9541, -10443)?.detail).toMatch(/Nucor.*one customer/)
    // The circle round Colossus 2 is found only while the lens is on, and only from above
    const c = { e: 2150, n: -16450, y: 32, r: 1950, node: -2, mw: 984 }
    const ray = look(new Vector3(c.e + 2000, 750, -c.n + 500), new Vector3(c.e + 900, c.y, -c.n + 300))
    expect(pickGrid(file, state, ray, 1e-6, [c], true)).toMatchObject({ title: 'Colossus 2' })
    expect(pickGrid(file, state, ray, 1e-6, [c], true)!.detail).toMatch(/984 MW.*The whole city draws about 3,\d+ MW.*three acres/)
    expect(pickGrid(file, state, ray, 1e-6, null, true)).toBeNull()
    // And so are the glowing lines, away from their towers
    const b = file.branches.find((q) => q.line >= 0 && q.path.length > 4)!
    const [p, q] = [b.path[1]!, b.path[2]!]
    const half = (v: Float32Array, more = 0) => (v[p]! + v[q]!) / 2 + more
    const wire = new Vector3(half(s.x), (s.y[p]! + s.height[p]! * 0.84 + s.y[q]! + s.height[q]! * 0.84) / 2, half(s.z))
    const above = look(wire.clone().add(new Vector3(0, 500, 1)), wire)
    expect(pickGrid(file, state, above, 0.001, [], true)?.detail).toMatch(/MW, \d+ percent of what it can carry/)
  })

  it('calls the lines what people call them', () => {
    expect(lineName('Allen - Southgate #2 161kV')).toBe('Allen to Southgate')
    expect(lineName('Freeport - Miller Transmission Line')).toBe('Freeport to Miller')
    expect(lineName('161 kV')).toBe('')
  })
})

describe('the glow along the lines', () => {
  it('keeps the bends of a path and drops what lies between', () => {
    const path = [0, 20, 0, 0, 100, 22, 1, 100, 200, 20, 0, 200, 300, 20, 100, 341, 300, 20, 400, 641]
    expect(straighten(path, 4)).toEqual([0, 20, 0, 0, 200, 20, 0, 200, 300, 20, 100, 341, 300, 20, 400, 641])
    expect(straighten(path.slice(0, 8), 4)).toEqual(path.slice(0, 8))
    expect(straighten(path, 0)).toEqual(path)
  })
})

describe('the solar fields', () => {
  it('turns the tracked rows with the sun and lays them flat before one shades the next', () => {
    expect(leanToSun(0, 1)).toBe(0)
    expect(leanToSun(Math.sin(0.5), Math.cos(0.5))).toBeCloseTo(0.5, 6)
    expect(leanToSun(0.99, 0.1)).toBeLessThan(leanToSun(0.8, 0.6))
    expect(leanToSun(1, -0.01)).toBe(0)
    let was = 0
    for (let a = 0; a <= 90; a += 0.25) {
      const r = (a * Math.PI) / 180
      const lean = leanToSun(Math.sin(r), Math.cos(r))
      expect(leanToSun(-Math.sin(r), Math.cos(r))).toBeCloseTo(-lean, 9)
      expect(lean).toBeLessThanOrEqual((52.001 * Math.PI) / 180)
      expect(Math.abs(lean - was)).toBeLessThan(0.05)
      was = lean
    }
  })

  it('has the rows that maps and photographs show', () => {
    const long = (r: readonly (number | null)[]) => Math.hypot(r[2]! - r[0]!, r[3]! - r[1]!)
    const fixed = file.panels.filter((r) => r[7] !== null)
    const tracked = file.panels.filter((r) => r[7] === null)
    // Eleven rows two modules deep, each module one metre wide: the authority counts 3,116
    expect(fixed.every((r) => r[7] === 20)).toBe(true)
    expect(Math.abs(fixed.reduce((n, r) => n + long(r), 0) / 3116 - 1)).toBeLessThan(0.03)
    expect(tracked.length).toBe(119)
    for (const r of tracked) {
      expect(long(r)).toBeGreaterThan(10)
      expect(long(r)).toBeLessThan(35)
      expect(Math.abs(Math.atan2(r[2] - r[0], r[3] - r[1]))).toBeLessThan(0.1)
    }
    expect(file.panels.reduce((n, r) => n + tablesIn(r), 0)).toBeLessThan(1000)
  })
})
