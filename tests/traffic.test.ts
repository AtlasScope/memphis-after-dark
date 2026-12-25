/** Road traffic: the numbers behind it, and that the same moment always looks the same. */
import { describe, expect, it } from 'vitest'
import { fromLocal } from '../src/core/time'
import { DEFAULT_LEVERS, type Levers } from '../src/city/levers'
import { arena, ARENA_CARS, bridgeDemand, bridgeFlow, bprSpeed, crossing, flow, hub, moving, parked, rate, roadChannel, roadClock, school, shut, signalDelay, speed, type ParkingUse } from '../src/city/road'

const at = (y: number, m: number, d: number, h: number) => fromLocal(y, m, d, Math.floor(h), Math.round((h % 1) * 60))
const levers = (l: Partial<Levers>): Levers => ({ ...DEFAULT_LEVERS, ...l })
const HOUR = 3600000

describe('road traffic in numbers', () => {
  const thursday = (h: number) => at(2026, 11, 12, h)

  it('fills the bridges as counted', () => {
    let i40 = 0
    let i55 = 0
    for (let h = 0.5; h < 24; h++) {
      i40 += bridgeFlow('i40', 'both', thursday(h)).all
      i55 += bridgeFlow('i55', 'both', thursday(h)).all
    }
    // A November weekday is a little fuller than the average day of 44,000 and 47,000 vehicles.
    expect(i40).toBeGreaterThan(43000)
    expect(i40).toBeLessThan(50000)
    expect(i55).toBeGreaterThan(46000)
    expect(i55).toBeLessThan(53000)
    const night = bridgeFlow('i40', 'both', thursday(2.5))
    expect((night.rigs + night.trucks) / night.all).toBeGreaterThan(0.45)
    const noon = bridgeFlow('i40', 'both', thursday(16.5))
    expect((noon.rigs + noon.trucks) / noon.all).toBeLessThan(0.22)
  })

  it('drives in to work in the morning and out in the evening', () => {
    const [m, e] = [thursday(7.5), thursday(16.8)]
    expect(flow('poplar', 'in', m).all).toBeGreaterThan(1.2 * flow('poplar', 'out', m).all)
    expect(flow('poplar', 'out', e).all).toBeGreaterThan(1.1 * flow('poplar', 'in', e).all)
    expect(flow('poplar', 'in', m).all + flow('poplar', 'out', m).all).toBeCloseTo(flow('poplar', 'both', m).all, 3)
  })

  it('knows the calendar', () => {
    const noon = (y: number, m: number, d: number) => roadClock(at(y, m, d, 12)).day
    expect(noon(2026, 11, 26).holiday).toBe('thanksgiving')
    expect(noon(2023, 11, 23).holiday).toBe('thanksgiving')
    expect(noon(2027, 11, 25).holiday).toBe('thanksgiving')
    expect(noon(2023, 12, 22).holiday).toBe('beforeChristmas')
    expect(noon(2026, 12, 23).holiday).toBe('beforeChristmas')
    expect(noon(2026, 9, 7).holiday).toBe('labor')
    expect(noon(2026, 5, 25).holiday).toBe('memorial')
    expect(noon(2026, 10, 14).school).toBe(true)
    expect(noon(2026, 12, 24).school).toBe(false)
    expect(moving(at(2026, 12, 25, 12))).toBeLessThan(0.85 * moving(at(2026, 12, 15, 12)))
    expect(school(at(2026, 10, 14, 7.5))).toBeGreaterThan(0.9)
    expect(school(at(2026, 7, 14, 7.5))).toBe(0)
  })

  it('changes without jumps, also over midnight', () => {
    for (const p of ['motorway', 'street', 'streetIn', 'trucks'] as const) {
      let before = rate(p, at(2026, 12, 18, 0))
      for (let t = at(2026, 12, 18, 0); t < at(2026, 12, 28, 0); t += 300000) {
        const now = rate(p, t)
        expect(Math.abs(now - before)).toBeLessThan(0.005)
        before = now
      }
    }
  })

  it('tells the summer of 2021 as it was measured', () => {
    const closed = levers({ i40: false })
    const t = (h: number) => at(2021, 5, 19, h)
    let day = 0
    for (let h = 0.5; h < 24; h++) day += bridgeDemand('i55', 'both', t(h), closed).all
    expect(day).toBeGreaterThan(64000) // 67,000 on the average day
    expect(day).toBeLessThan(74000)
    let most = 0
    for (let h = 6; h < 22; h += 0.25) most = Math.max(most, crossing('i55', 'east', t(h), closed).minutes)
    expect(most).toBeGreaterThan(40) // an hour more than usual was published
    expect(most).toBeLessThan(110)
    let later = 0
    for (let h = 6; h < 22; h += 0.25) later = Math.max(later, crossing('i55', 'east', at(2021, 6, 16, h), closed).minutes)
    expect(later).toBeLessThan(most * 0.75)
    expect(bridgeFlow('i40', 'both', t(12), closed).all).toBe(0)
    expect(crossing('i55', 'east', t(4), closed).waiting).toBeLessThan(5)
  })

  it('has no queue at the bridges on an ordinary day', () => {
    for (let h = 0; h < 24; h += 0.5) for (const b of ['i40', 'i55'] as const) for (const s of ['east', 'west'] as const) expect(crossing(b, s, thursday(h)).waiting).toBeLessThan(5)
  })

  it('slows down in bad weather', () => {
    expect(flow('union', 'both', thursday(12), levers({ weather: 'snow' })).all).toBeLessThan(0.65 * flow('union', 'both', thursday(12)).all)
    expect(speed('i240', 'in', thursday(3), levers({ weather: 'rain' }))).toBeLessThan(speed('i240', 'in', thursday(3)))
    expect(bprSpeed(60, 2000, 2000)).toBeCloseTo(60 / 1.15)
    expect(signalDelay(110, 50, 400)).toBeGreaterThan(signalDelay(110, 50, 100))
  })

  it('shuts Riverside Drive on weekend nights since September 2026', () => {
    expect(shut('riverside', at(2026, 12, 18, 23.5))).toBe(true) // Friday
    expect(shut('riverside', at(2026, 12, 21, 3))).toBe(true) // the night after Sunday
    expect(shut('riverside', at(2026, 12, 21, 7))).toBe(false)
    expect(shut('riverside', at(2026, 12, 22, 23.5))).toBe(false)
    expect(shut('riverside', at(2026, 7, 17, 23.5))).toBe(false)
    expect(flow('riverside', 'both', at(2026, 12, 18, 23.5)).all).toBe(0)
  })

  it('empties the arena within an hour, and no more cars leave than came', () => {
    let coming = 0
    let leaving = 0
    let late = 0
    for (let t = at(2026, 12, 29, 12); t < at(2026, 12, 30, 6); t += 60000) {
      const p = arena(t)
      coming += p.coming / 60
      leaving += p.leaving / 60
      if (t > at(2026, 12, 29, 22.6)) late += p.leaving / 60
    }
    expect(coming / ARENA_CARS).toBeCloseTo(1, 1)
    expect(leaving / ARENA_CARS).toBeCloseTo(1, 1)
    expect(late).toBe(0)
    expect(arena(at(2026, 12, 25, 20)).coming).toBe(0)
    expect(arena(at(2026, 12, 25, 18), levers({ event: 'grizzlies' })).coming).toBeGreaterThan(500)
  })

  it('has no night sort after Saturday', () => {
    expect(hub(at(2026, 12, 15, 22.4)).coming).toBeGreaterThan(2000)
    expect(hub(at(2026, 12, 19, 22.4)).coming).toBe(0)
  })

  it('keeps parking between empty and full, without jumps', () => {
    const uses: ParkingUse[] = ['office', 'home', 'visit', 'medical', 'shop', 'hotel', 'arena', 'hub']
    for (const use of uses) {
      let before = parked(use, at(2026, 12, 14, 0))
      for (let t = at(2026, 12, 23, 0); t < at(2027, 1, 3, 0); t += 600000) {
        const v = parked(use, t)
        expect(v).toBeGreaterThanOrEqual(0)
        expect(v).toBeLessThanOrEqual(1)
        expect(Math.abs(v - before), `${use} ${new Date(t).toISOString()}`).toBeLessThan(0.2)
        before = v
      }
    }
    expect(parked('office', at(2026, 12, 15, 11))).toBeGreaterThan(0.85)
    expect(parked('office', at(2026, 12, 19, 11))).toBeLessThan(0.25)
  })

  it('reports as a channel, the same however often it is asked', () => {
    const city = { levers: levers({}) }
    const c = roadChannel(city)
    const from = at(2026, 12, 28, 0)
    const a = c.happenings!(from, from + 72 * HOUR)
    expect(a).toEqual(c.happenings!(from, from + 72 * HOUR))
    expect(new Set(a.map((h) => h.id)).size).toBe(a.length)
    expect(a.some((h) => h.id.startsWith('road-arena'))).toBe(true)
    for (const h of a) {
      expect(h.ms).toBeGreaterThanOrEqual(from)
      expect(h.ms).toBeLessThan(from + 72 * HOUR)
      expect(h.title + h.detail).not.toMatch(/undefined|NaN|\u2014/)
    }
    expect(c.activity(at(2026, 12, 15, 16.4))).toBeGreaterThan(0.85)
    expect(c.activity(at(2026, 12, 15, 2.5))).toBeLessThan(0.2)
    for (const l of [{}, { i40: false }, { i40: false, i55: false }, { weather: 'snow' as const }]) {
      Object.assign(city.levers, DEFAULT_LEVERS, l)
      const r = c.readings(at(2026, 12, 15, 16.4))
      expect(r.length).toBeGreaterThan(1)
      expect(r.length).toBeLessThan(5)
      for (const x of r) expect(`${x.value} ${x.note}`).not.toMatch(/undefined|NaN/)
    }
  })
})
