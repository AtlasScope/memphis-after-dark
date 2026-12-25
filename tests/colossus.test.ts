import { existsSync, readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { BufferAttribute, BufferGeometry, OrthographicCamera, PerspectiveCamera, Scene, Vector3, type Camera, type InstancedBufferGeometry, type Material, type Mesh } from 'three'
import { describe, expect, it } from 'vitest'
import { companyAt, droplets, fogBetween, parked, standing, steamAt, STOOD, temporaryTurbines, turbinesAtWork } from '../src/city/colossus'
import { colossus1, colossus2 } from '../src/city/power'
import { hash01 } from '../src/core/random'
import { fromLocal } from '../src/core/time'
import { LAYER_SHADOW } from '../src/render/Shadows'
import type { Context } from '../src/world/World'
import { broad } from '../src/world/colossus/casters'
import { Copies } from '../src/world/colossus/Copies'
import { Fleet } from '../src/world/colossus/Fleet'
import { merge, narrow } from '../src/world/colossus/merge'
import { PastGround, type PastIndex } from '../src/world/colossus/pastGround'
import { View } from '../src/world/colossus/view'
import type { Manifest } from '../src/world/colossus/manifest'
import { Billows } from '../src/world/colossus/billows'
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

  it('counts what aerial and satellite pictures show', () => {
    const count = (site: string, kind: string, ms: number) =>
      sites.groups.filter((g) => g.site === site && g.unit.startsWith(kind)).reduce((n, g) => n + Math.round((g.at.length / 4) * standing(g.phase, ms)), 0)
    // 35 gas turbines in the first spring, twelve since that September; 119 rented chillers on 10 June 2025, none by February
    expect([day(2025, 3, 6), day(2025, 9, 17), day(2026, 12, 24)].map((t) => count('one', 'turbine_', t))).toEqual([35, 12, 12])
    expect([day(2025, 6, 10), day(2026, 2, 11)].map((t) => count('one', 'chiller_', t))).toEqual([119, 0])
    // Two cabinets a unit: 240 at Colossus 1, 720 on Tulane Road, where five of six blocks were full in January 2026
    expect([day(2023, 6, 1), day(2026, 6, 15)].map((t) => count('one', 'battery_', t))).toEqual([0, 120])
    expect([day(2025, 9, 8), day(2026, 1, 13), day(2026, 12, 24)].map((t) => count('two', 'battery_', t))).toEqual([120, 300, 360])
    expect(count('two', 'battery_', day(2026, 12, 24)) + count('south', 'battery_', day(2026, 12, 24))).toBe(689)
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
    const fleet = new Fleet(site, sites.groups, sites.units, { quality: { highShadows: true, shadowSize: 2048 }, engine: { scene } } as unknown as Context)
    fleet.build(models, false)
    fleet.build(models, true)
    /** Triangles that a camera of the given layer gets to draw. */
    const drawn = (camera: Camera, layer: number) => {
      let n = 0
      scene.traverseVisible((o) => {
        const m = o as Mesh
        if (!m.isMesh || !m.layers.isEnabled(layer)) return
        m.onBeforeRender(null!, scene, camera, m.geometry, m.material as Material, null!)
        const { start, count } = m.geometry.drawRange
        n += Math.max(0, Math.min(start + count, m.geometry.index!.count) - start) / 3
      })
      return n
    }
    const at = new Vector3(site.origin[0], 10, -site.origin[1])
    const sun = (r: number) => {
      const c = new OrthographicCamera(-r, r, r, -r, 1, 9000)
      c.position.copy(at).add(new Vector3(-1500, 2500, 1500))
      c.lookAt(at)
      c.updateMatrixWorld()
      return c
    }
    const eye = sun(3000)
    expect(drawn(eye, 0)).toBe(0)
    expect(drawn(sun(100), LAYER_SHADOW)).toBe(0)
    fleet.show(100, 1, true)
    const plain = drawn(eye, 0)
    expect(plain).toBeGreaterThan(40000)
    // Around the viewer the plain models, and only those within the map; further out boxes
    expect(drawn(sun(100), LAYER_SHADOW)).toBeGreaterThan(1000)
    expect(drawn(sun(100), LAYER_SHADOW)).toBeLessThan(plain * 0.75)
    fleet.show(5000, 1, true)
    const boxes = drawn(eye, 0)
    expect(boxes).toBeLessThan(plain * 0.5)
    expect(drawn(sun(3000), LAYER_SHADOW)).toBe(boxes)
    fleet.show(100, 1, true)
    expect(drawn(sun(3000), LAYER_SHADOW)).toBe(boxes)
  })

  it('are drawn wherever a camera looks, although each pass takes only a piece of the list', () => {
    const site = sites.sites.find((s) => s.name === 'two')!
    const fleet = new Fleet(site, sites.groups, sites.units, { quality: { highShadows: true, shadowSize: 2048 }, engine: { scene: new Scene() } } as unknown as Context)
    const joined = merge(fleet.members.map((m) => ({ ...m, model: models.get(`${m.unit}.far`)! })))
    const { geometry } = joined
    const place = geometry.getAttribute('position').array
    const unit = geometry.getAttribute('aUnit').array
    const index = geometry.index!.array
    let share = 0
    const views = 24
    for (let k = 0; k < views; k++) {
      const m = fleet.members[Math.floor(hash01(k, 1) * fleet.members.length)]!
      const camera = k % 3 ? new PerspectiveCamera(30 + 40 * hash01(k, 2), 0.5 + 1.5 * hash01(k, 3), 0.5, 50000) : new OrthographicCamera(-150, 150, 150, -150, 1, 9000)
      camera.position.set(m.x, m.y + 2 + 60 * hash01(k, 4), m.z)
      const turn = 2 * Math.PI * hash01(k, 5)
      const ahead = new Vector3(Math.sin(turn) * 100, -30 * hash01(k, 6), Math.cos(turn) * 100)
      if (!(k % 3)) camera.position.addScaledVector(ahead, -20).setY(2500)
      camera.lookAt(new Vector3(m.x, m.y, m.z).add(ahead))
      camera.updateMatrixWorld()
      narrow(joined, camera)
      const { start, count } = geometry.drawRange
      const drawn = new Set<number>()
      for (let i = start; i < Math.min(start + count, index.length); i += 3) drawn.add(unit[index[i]!]!)
      share += drawn.size / fleet.members.length / views
      const v = new Vector3()
      const lost = new Set<number>()
      for (let i = k % 7; i < unit.length; i += 7) {
        if (drawn.has(unit[i]!)) continue
        v.set(place[i * 4]!, place[i * 4 + 1]!, place[i * 4 + 2]!).applyMatrix4(camera.matrixWorldInverse)
        if (k % 3 && v.z > 0) continue
        v.applyMatrix4(camera.projectionMatrix)
        if (Math.abs(v.x) < 1 && Math.abs(v.y) < 1) lost.add(unit[i]!)
      }
      expect([...lost]).toEqual([])
    }
    expect(share).toBeLessThan(0.65)
  })

  it('stand in full only where they are in the picture', () => {
    const c = new Copies(models.get('pickup')!, 8, { quality: { highShadows: true, shadowSize: 2048 } } as unknown as Context)
    const camera = new PerspectiveCamera(50, 1.5, 0.5, 5000)
    camera.position.set(1000, 12, 2000)
    camera.lookAt(1000, 10, 1900) // north
    camera.updateMatrixWorld()
    const at = (x: number, z: number, seed: number) => c.add({ x, y: 10, z, heading: 1, scale: 1, paint: [seed, 0, 0], seed })
    c.begin()
    at(1000, 2030, 0.1) // behind
    at(1000, 1960, 0.2) // ahead
    at(1200, 1960, 0.3) // to the right of the picture
    at(1000, 2001, 0.4) // the camera stands in it
    c.show(new View(camera))
    const shown = () => Array.from({ length: (c.mesh.geometry as InstancedBufferGeometry).instanceCount }, (_, i) => +c.mesh.geometry.getAttribute('iTint').getW(i).toFixed(2))
    expect(shown()).toEqual([0.2, 0.4])
    camera.lookAt(1000, 10, 2100)
    camera.updateMatrixWorld()
    c.show(new View(camera))
    expect(shown()).toEqual([0.1, 0.4])
    c.show()
    expect(shown()).toEqual([0.1, 0.2, 0.3, 0.4])
    c.begin()
    c.show(new View(camera))
    expect(c.mesh.visible).toBe(false)
  })

  it('leave the narrow parts of a site to the finer shadow maps', () => {
    const g = new BufferGeometry()
    // A wall of 10 by 3 m and a post 0.3 m wide, in steps of 5 cm
    const quad = (x: number, w: number, h: number) => [x, 0, 0, 0, x + w, 0, 0, 0, x + w, h, 0, 0, x, h, 0, 0]
    for (const name of ['position', 'aPos', 'aNrm', 'aGlow']) g.setAttribute(name, new BufferAttribute(new Uint16Array([...quad(0, 200, 60), ...quad(300, 6, 60)]), 4))
    g.setIndex([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7])
    expect([...broad(g, 0.05, 1).index!.array]).toEqual([0, 1, 2, 0, 2, 3])
    expect(broad(g, 0.05, 0.2).index!.count).toBe(12)
  })

  it('are all there from afar, also right after the camera stood among them and when the date changes', () => {
    const site = sites.sites.find((s) => s.name === 'two')!
    const fleet = new Fleet(site, sites.groups, sites.units, { quality: { highShadows: true, shadowSize: 2048 }, engine: { scene: new Scene() } } as unknown as Context)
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
    // With all that came and went there: 119 chillers, 44 pairs of batteries and 30 turbines are no more
    expect(far('one')).toBeLessThan(18000)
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

  it('gets thicker the colder the air, and holds water only where fog can form', () => {
    const cold = droplets(-3, 0.75, 27)
    const mild = droplets(9, 0.54, 29.8)
    // A gram or two in a cubic metre, which hides what lies ten metres behind
    expect(cold.most).toBeGreaterThan(mild.most)
    expect(cold.most).toBeLessThan(3)
    expect(mild.most).toBeGreaterThan(0.2)
    const last = 1 / (1 + fogBetween(9, 0.54, 29.8)![1])
    expect(mild.at).toBeGreaterThan(last)
    expect(droplets(33, 0.6, 34.6).most).toBeLessThan(0.05)
    expect(droplets(20, 0.6, 90, 85).most).toBe(0)
  })

  it('is stirred by noise that keeps its middle at a half and has no seam', () => {
    const noise = new Billows()
    noise.step(noise.size)
    expect(noise.ready).toBe(true)
    const n = noise.size
    const mean = noise.data.reduce((s, v) => s + v, 0) / noise.data.length / 255
    expect(Math.abs(mean - 0.5)).toBeLessThan(0.02)
    // Steps across the edge are no larger than steps inside
    let seam = 0
    let inside = 0
    for (let j = 0; j < n; j++)
      for (let k = 0; k < n; k++) {
        const row = (k * n + j) * n
        seam += Math.abs(noise.data[row]! - noise.data[row + n - 1]!)
        inside += Math.abs(noise.data[row + 20]! - noise.data[row + 21]!)
      }
    expect(seam).toBeLessThan(inside * 1.6)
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
    // By then it holds as much outside air as makes the last droplets go
    expect(r.mixed).toBeGreaterThan(fog[1] * 0.8)
    expect(r.power).toBeGreaterThan(0.7)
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

describe('the ground at earlier dates', () => {
  const index: PastIndex = {
    finest: 7,
    sites: {
      one: [
        { name: 'old', until: '2020-01-01', tiles: { 6: [10, 20], 7: [20, 40, 21, 41] } },
        { name: 'newer', until: '2024-01-01', tiles: { 7: [21, 41, 21, 40] } },
      ],
      two: [{ name: 'south', until: '2026-01-01', tiles: { 7: [50, 60] } }],
    },
  }

  it('looks a tile up in the epoch of the date, then in the later ones', () => {
    const g = new PastGround(index)
    expect(g.date(day(2015, 6, 1))).toBe(true)
    expect(g.file(7, 20, 40)).toBe('colossus/ground/old/7/20_40.webp')
    expect(g.file(7, 21, 41)).toBe('colossus/ground/old/7/21_41.webp')
    expect(g.file(7, 21, 40)).toBe('colossus/ground/newer/7/21_40.webp')
    expect(g.file(6, 10, 20)).toBe('colossus/ground/old/6/10_20.webp')
    expect(g.file(7, 50, 60)).toBe('colossus/ground/south/7/50_60.webp')
    expect(g.file(7, 22, 40)).toBeUndefined()
  })

  it('has nothing finer than the older pictures where one of them lies', () => {
    const g = new PastGround(index)
    g.date(day(2022, 6, 1))
    expect(g.file(8, 42, 83)).toBeNull()
    expect(g.file(9, 85, 160)).toBeNull()
    expect(g.file(8, 40, 80)).toBeUndefined()
  })

  it('says when another picture holds, and gives way to the present', () => {
    const g = new PastGround(index)
    expect(g.date(day(2026, 12, 24))).toBe(false)
    expect(g.file(7, 21, 41)).toBeUndefined()
    expect(g.date(day(2025, 2, 1))).toBe(true)
    expect(g.date(day(2025, 3, 1))).toBe(false)
    expect(g.file(7, 50, 60)).toBe('colossus/ground/south/7/50_60.webp')
    expect(g.file(7, 21, 41)).toBeUndefined()
    expect(g.date(day(2026, 12, 24))).toBe(true)
  })

  it('is published in full: epochs in order, every tile there and beside a tile of today', () => {
    const data = new URL('../public/data/', import.meta.url)
    const { finest, sites: published } = read<PastIndex>('ground/index.json')
    for (const epochs of Object.values(published)) {
      expect(epochs.map((e) => e.until)).toEqual(epochs.map((e) => e.until).sort())
      for (const e of epochs)
        for (const [level, list] of Object.entries(e.tiles)) {
          expect(Number(level)).toBeLessThanOrEqual(finest)
          for (let i = 0; i < list.length; i += 2) {
            const file = `${level}/${list[i]}_${list[i + 1]}.webp`
            expect(existsSync(new URL(`colossus/ground/${e.name}/${file}`, data)), `${e.name} ${file}`).toBe(true)
            expect(existsSync(new URL(`ortho/${file}`, data)), file).toBe(true)
          }
        }
    }
  })
})
