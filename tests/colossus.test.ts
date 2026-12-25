import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { Scene, Vector3, type Mesh } from 'three'
import { describe, expect, it } from 'vitest'
import { companyAt, fogBetween, parked, standing, steamAt, STOOD, temporaryTurbines, turbinesAtWork } from '../src/city/colossus'
import { colossus1, colossus2 } from '../src/city/power'
import { fromLocal } from '../src/core/time'
import { LAYER_SHADOW } from '../src/render/Shadows'
import type { Context } from '../src/world/World'
import type { Copies } from '../src/world/colossus/Copies'
import { Fleet } from '../src/world/colossus/Fleet'
import type { Manifest } from '../src/world/colossus/manifest'
import { ageAt, radiusAt, rise } from '../src/world/colossus/plumeShape'
import { along, Way, type Pose } from '../src/world/colossus/ways'
import { decodeMeshes } from '../src/workers/meshes.decode'

const read = <T>(name: string): T => JSON.parse(readFileSync(new URL(`../public/data/colossus/${name}`, import.meta.url), 'utf8')) as T
const sites = read<Manifest>('sites.json')
const day = (y: number, m: number, d: number, h = 12) => fromLocal(y, m, d, h)
/** Phases that need no date: they have always stood, or are counted from another list. */
const FREE = new Set(['always', 'pp_trailers', 'c2_crew'])

describe('what stands when at Colossus', () => {
  it('knows the date of every phase that the published files name', () => {
    const used = [...sites.sites.flatMap((s) => s.phases), ...sites.groups.map((g) => g.phase), ...sites.fences.map((f) => f.phase), ...sites.routes.map((r) => r.phase), ...sites.lamps.rows.map((r) => r[1])]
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

describe('the machines', () => {
  const file = gunzipSync(readFileSync(new URL('../public/data/models/colossus.units.bin', import.meta.url)))
  const models = new Map(decodeMeshes(file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer).map((m) => [m.name, m]))

  it('throw shadows whenever they are drawn as one mesh', () => {
    const scene = new Scene()
    const site = sites.sites.find((s) => s.name === 'one')!
    const fleet = new Fleet(site, sites.groups, sites.units, { quality: { highShadows: true }, engine: { scene } } as unknown as Context)
    fleet.build(models, true)
    fleet.build(models, false)
    const drawn = () => {
      const names: string[] = []
      scene.traverseVisible((o) => {
        if ((o as Mesh).isMesh) names.push(`${o.name}${o.layers.isEnabled(LAYER_SHADOW) ? ' shadow' : ''}`)
      })
      return names
    }
    expect(drawn()).toEqual([])
    fleet.show(100, 1, true)
    expect(drawn()).toEqual(['colossus.one.fleet', 'colossus.one.fleet shadow'])
    fleet.show(5000, 1, true)
    expect(drawn()).toEqual(['colossus.one.blocks', 'colossus.one.blocks shadow'])
  })

  it('are all there from afar, also right after the camera stood among them and when the date changes', () => {
    const site = sites.sites.find((s) => s.name === 'two')!
    const fleet = new Fleet(site, sites.groups, sites.units, { quality: { highShadows: true }, engine: { scene: new Scene() } } as unknown as Context)
    const { bytes } = fleet as unknown as { bytes: Uint8Array }
    const drawn = () => fleet.members.filter((_, i) => bytes[i * 4]! > 0).length
    let full = 0
    const copies = new Map(Object.keys(sites.units).map((u) => [u, { add: () => full++ }])) as unknown as Map<string, Copies>
    const look = (edge: number, ms: number, dated = false) => {
      const m = fleet.members[0]!
      if (fleet.due(edge, dated)) fleet.choose(new Vector3(m.x + edge, m.y + 5, m.z), 1, fleet.phases.map((p) => standing(p, ms)), 1, copies, null, 1)
    }
    const today = day(2026, 12, 24)
    look(5000, today, true)
    const all = drawn()
    expect(all).toBeGreaterThan(1500)
    look(0, today)
    expect(full).toBeGreaterThan(20)
    expect(drawn()).toBe(all - full)
    look(5000, today)
    expect(drawn()).toBe(all)
    look(5000, day(2025, 6, 1), true)
    expect(drawn()).toBeLessThan(all / 2)
  })

  it('stay within the budget from three kilometres', () => {
    const size = (name: string) => (models.get(name)?.index.length ?? 0) / 3
    const far = (site: string) => sites.groups.filter((g) => g.site === site).reduce((n, g) => n + (g.at.length / 4) * (size(`${g.unit}.block`) || size(`${g.unit}.far`)), 0)
    expect(far('two') + far('south')).toBeLessThan(52000)
    expect(far('one')).toBeLessThan(16000)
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
    expect(9 * ageAt(windy, windy.end)).toBeGreaterThan(windy.end)
    expect(radiusAt(4.6, r.end)).toBeGreaterThan(4.6)
  })

  it('climbs from a chimney like the steam of the refinery that the lidar survey of 2017 recorded', () => {
    // Upper edge of the returns above the rim of the stack, by metres downwind; the wind of that day is not known
    const seen = [[15, 25], [35, 33], [50, 37]] as const
    const bank = { radius: 1.5, count: [1, 1] as const, gap: [1, 1] as const, speed: 17 }
    const r = rise(bank, 59.6, 8, 5, 0, 20)
    for (const [along_, up] of seen) {
      let h = 0
      while (5 * ageAt(r, h) < along_) h += 0.1
      expect(Math.abs(h + radiusAt(1.5, h) - up), `${along_} m downwind`).toBeLessThan(5)
    }
  })
})

describe('rounds inside the fences', () => {
  const none = (): Pose => ({ x: 0, y: 0, z: 0, heading: 0, gone: 0, swing: 0 })
  const square = [0, 0, 0, 100, 1, 0, 100, 0, 100, 0, 0, 100]

  it('keeps vehicles on their way and apart from each other', () => {
    const way = new Way(square, true)
    expect(way.length).toBe(400)
    const r = { speed: 5, first: 0, of: 4 }
    for (let t = 0; t < 160; t += 7.3) {
      const at = [0, 1, 2, 3].map((k) => along(way, r, k, 1.8e9 + t, none()))
      for (const p of at) expect(Math.min(Math.abs(p.x), Math.abs(p.x - 100), Math.abs(p.z), Math.abs(p.z + 100))).toBeLessThan(1.3)
      for (let i = 0; i < 4; i++) for (let j = 0; j < i; j++) expect(Math.hypot(at[i]!.x - at[j]!.x, at[i]!.z - at[j]!.z)).toBeGreaterThan(30)
    }
    // East, then north
    expect(way.place(50, 3, none()).heading).toBeCloseTo(Math.PI / 2)
    expect(way.place(150, 3, none()).heading).toBeCloseTo(0)
  })

  it('lets people walk to the end, wait and come back', () => {
    const way = new Way([0, 0, 0, 0, 0, 65], false)
    const r = { speed: 1.3, first: 0, of: 1 }
    const seen = Array.from({ length: 160 }, (_, t) => along(way, r, 0, t, none()))
    const north = seen.map((p) => -p.z)
    expect(Math.min(...north)).toBeLessThan(1.5)
    expect(Math.max(...north)).toBeGreaterThan(63.5)
    for (let t = 1; t < 160; t++) expect(Math.abs(north[t]! - north[t - 1]!)).toBeLessThan(1.4)
    expect(seen.filter((p) => p.swing === 0).length).toBeGreaterThan(40)
  })

  it('has models, sites and room for everybody on the published ways', () => {
    for (const r of sites.routes) {
      expect(sites.units[r.unit], r.unit).toBeTruthy()
      expect(r.first + r.count).toBeLessThanOrEqual(r.of)
      const way = new Way(r.at.map((v, i) => (i % 3 === 1 ? v / 100 : v / 20)), r.closed)
      if (r.closed) expect(way.length / r.of, r.phase).toBeGreaterThan(25)
      expect(r.at.every(Number.isInteger)).toBe(true)
    }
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
