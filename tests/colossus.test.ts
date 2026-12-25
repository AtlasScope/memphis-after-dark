import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { companyAt, fogBetween, parked, standing, steamAt, STOOD, temporaryTurbines, turbinesAtWork } from '../src/city/colossus'
import { colossus1, colossus2 } from '../src/city/power'
import { fromLocal } from '../src/core/time'
import type { Manifest } from '../src/world/colossus/manifest'
import { ageAt, radiusAt, rise } from '../src/world/colossus/plumeShape'

const read = <T>(name: string): T => JSON.parse(readFileSync(new URL(`../public/data/colossus/${name}`, import.meta.url), 'utf8')) as T
const sites = read<Manifest>('sites.json')
const day = (y: number, m: number, d: number, h = 12) => fromLocal(y, m, d, h)
/** Phases that need no date: they have always stood, or are counted from another list. */
const FREE = new Set(['always', 'pp_trailers'])

describe('what stands when at Colossus', () => {
  it('knows the date of every phase that the published files name', () => {
    const used = [...sites.sites.flatMap((s) => s.phases), ...sites.groups.map((g) => g.phase), ...sites.fences.map((f) => f.phase), ...sites.lamps.rows.map((r) => r[1])]
    expect([...new Set(used)].filter((p) => !(p in STOOD) && !FREE.has(p))).toEqual([])
  })

  it('has its dates in order', () => {
    for (const [name, days] of Object.entries(STOOD)) expect([...days].sort(), name).toEqual([...days])
  })

  it('is a quiet factory in 2023 and grows from then on', () => {
    const count = (ms: number, site: string) =>
      sites.groups.filter((g) => g.site === site && !g.rank && g.unit !== 'pole_twin' && !g.phase.startsWith('tva_')).reduce((n, g) => n + Math.round((g.at.length / 4) * standing(g.phase, ms)), 0)
    for (const site of ['one', 'two', 'south']) expect(count(day(2023, 5, 1), site), site).toBeLessThan(12)
    const series = [day(2024, 1, 1), day(2024, 12, 24), day(2025, 12, 24), day(2026, 12, 24)].map((t) => count(t, 'one') + count(t, 'two') + count(t, 'south'))
    expect(series).toEqual([...series].sort((a, b) => a - b))
    expect(series[3]! - series[2]!).toBeGreaterThan(700)
  })

  it('has the older power station next door from the start and the newer one since 2018', () => {
    expect(standing('tva_southaven', day(2013, 1, 1))).toBe(1)
    expect(standing('tva_allen', day(2014, 1, 1))).toBe(0)
    expect(standing('tva_allen', day(2018, 6, 1))).toBe(1)
  })

  it('never stands less than nothing or more than whole', () => {
    for (const name of [...Object.keys(STOOD), 'pp_trailers', 'something new'])
      for (let y = 2013; y < 2029; y += 0.21) {
        const s = standing(name, Date.UTC(2013) + (y - 2013) * 3.156e10)
        expect(s).toBeGreaterThanOrEqual(0)
        expect(s).toBeLessThanOrEqual(1)
      }
  })

  it('shows as many trailers as the state listed, as far as places are known', () => {
    expect(temporaryTurbines(day(2025, 6, 1))).toBe(0)
    expect(temporaryTurbines(day(2026, 8, 1), 51)).toBe(51)
    expect(temporaryTurbines(day(2025, 9, 20))).toBe(18)
  })

  it('keeps step with the power model', () => {
    for (const ms of [day(2025, 1, 10), day(2026, 7, 20, 16), day(2026, 12, 24)]) {
      const w = turbinesAtWork(ms)
      expect(w.one).toBeCloseTo(colossus1(ms).turbinesRunning / Math.max(1, colossus1(ms).turbinesStanding))
      expect(w.two * colossus2(ms).temporaryStanding).toBeCloseTo(colossus2(ms).temporaryRunning)
      for (const v of Object.values(w)) expect(v).toBeGreaterThanOrEqual(0)
      for (const v of Object.values(w)) expect(v).toBeLessThanOrEqual(1)
    }
  })

  it('calls the company by the name it had', () => {
    expect([day(2024, 7, 1), day(2026, 8, 1), day(2026, 12, 24)].map(companyAt)).toEqual(['xAI', 'SpaceXAI', 'SpaceXSI'])
  })

  it('fills the car parks by day', () => {
    expect(parked(day(2026, 9, 15, 12))).toBeGreaterThan(0.85)
    expect(parked(day(2026, 9, 15, 2))).toBeLessThan(0.3)
  })
})

describe('steam', () => {
  it('is there on the days on which satellites saw it at Colossus 1, and on no other', () => {
    expect(steamAt(9, 0.54)).toBeGreaterThan(1)
    expect(steamAt(6, 0.68)).toBeGreaterThan(1)
    expect(steamAt(13, 0.41)).toBe(0)
    expect(steamAt(19, 0.6)).toBe(0)
    expect(steamAt(33, 0.6)).toBe(0)
  })

  it('reaches further the colder and damper the air', () => {
    expect(steamAt(0, 0.7)).toBeGreaterThan(steamAt(8, 0.7))
    expect(steamAt(6, 0.9)).toBeGreaterThan(steamAt(6, 0.5))
  })

  it('leaves a chimney as clear gas and shows further up', () => {
    const fog = fogBetween(-5, 0.7, 90, 85)!
    expect(fog[0]).toBeGreaterThan(0.5)
    expect(fog[1]).toBeGreaterThan(fog[0])
    expect(fogBetween(20, 0.6, 90, 85)).toBeNull()
  })

  it('rises about thirty metres above the towers of Colossus 1 at nine degrees', () => {
    const bank = { radius: 4.6, count: [7, 1] as const, gap: [14.6, 1] as const, speed: 8 }
    const fog = fogBetween(9, 0.54, 29.8)!
    const r = rise(bank, 29.8, 9, 2.7, fog[0], fog[1])
    expect(r.end).toBeGreaterThan(18)
    expect(r.end).toBeLessThan(60)
    const windy = rise(bank, 29.8, 9, 9, fog[0], fog[1])
    expect(windy.end).toBeLessThan(r.end)
    // It lies over with the wind: much further along than up
    expect(9 * ageAt(windy.lift, windy.end)).toBeGreaterThan(windy.end)
    expect(radiusAt(4.6, r.end)).toBeGreaterThan(4.6)
  })
})

describe('the facts for the interface', () => {
  interface Facts {
    facts: { id: string; text: string; status: string; date: string; source: string; url: string }[]
    status: Record<string, string>
    debate: { sides: { text: string; facts: string[] }[]; facts: string[] }[]
  }
  const f = read<Facts>('facts.json')

  it('gives a source, a date and a kind for each', () => {
    for (const x of f.facts) {
      expect(x.source.length, x.id).toBeGreaterThan(2)
      expect(x.date, x.id).toMatch(/^20\d\d-\d\d-\d\d$/)
      expect(f.status[x.status], x.id).toBeTruthy()
      expect(x.text.split(' ').length, x.id).toBeLessThanOrEqual(48)
    }
  })

  it('has a statement behind every text in the scene that names one', () => {
    const ids = new Set(f.facts.map((x) => x.id))
    expect(sites.texts.filter((t) => t.fact && !ids.has(t.fact)).map((t) => t.fact)).toEqual([])
  })

  it('gives both sides of a dispute the same room', () => {
    for (const d of f.debate) {
      const [a, b] = d.sides.map((s) => s.text.split(' ').length) as [number, number]
      expect(Math.abs(a - b)).toBeLessThanOrEqual(4)
    }
  })
})
