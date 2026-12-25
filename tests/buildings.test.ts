import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { gunzipSync } from 'node:zlib'
import { PerspectiveCamera, Scene, Vector3 } from 'three'
import { describe, expect, it, vi } from 'vitest'
import { QUALITY, type Tier } from '../src/render/quality'
import { buildBuildings } from '../src/workers/buildings.build'
import { decodeBuildings, FIRST_YEAR, Flag, Form, HEIGHT_OFFSET, HEIGHT_SCALE, STEP } from '../src/workers/buildings.decode'
import { meshDetail } from '../src/workers/buildings.detail'
import { KINDS } from '../src/workers/buildings.looks'
import { heightsOf, meshBuildings, RUN, type BuildingMesh } from '../src/workers/buildings.mesh'
import { Buildings } from '../src/world/Buildings'
import { pickBuilding, reaches } from '../src/world/buildings.pick'
import type { Context, Frame } from '../src/world/World'

const load = (file: string): ArrayBuffer => {
  const raw = gunzipSync(readFileSync(file))
  return raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length) as ArrayBuffer
}
/** A near tile covers 1280 m and may hang over by three tenths on each side. */
const EDGE = 1280 * 0.3
const UNIT = (1280 + 2 * EDGE) / 65535

/** Written by `python pipeline/building_format.py tests/fixtures/buildings.bin`: a house, a shop, a tank, a block with a court, a row. */
const tile = decodeBuildings(load('tests/fixtures/buildings.bin'))
const [HOUSE, SHOP, TANK, COURT, ROW] = [0, 1, 2, 3, 4]

interface Face {
  building: number
  /** Area times direction: east, up, north. The grid counts north upwards; the page mirrors it and three.js turns the faces back. */
  area: [number, number, number]
  normal: [number, number, number]
  low: number
  high: number
}
function faces(m: BuildingMesh, unit: number): Face[] {
  const at = (v: number) => [m.position[v * 4]! * unit, m.position[v * 4 + 1]! * HEIGHT_SCALE + HEIGHT_OFFSET, m.position[v * 4 + 2]! * unit] as const
  const out: Face[] = []
  for (let i = 0; i < m.index.length; i += 3) {
    const a = at(m.index[i]!)
    const b = at(m.index[i + 1]!)
    const c = at(m.index[i + 2]!)
    const p = [b[0] - a[0], b[1] - a[1], b[2] - a[2]] as const
    const q = [c[0] - a[0], c[1] - a[1], c[2] - a[2]] as const
    const v = m.index[i]!
    let x = m.info[v * 4]! / 127
    let z = m.info[v * 4 + 1]! / 127
    const y = 1 - Math.abs(x) - Math.abs(z)
    if (y < 0) [x, z] = [(1 - Math.abs(z)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (z < 0 ? -1 : 1)]
    const l = Math.hypot(x, y, z)
    out.push({
      building: m.position[v * 4 + 3]!,
      area: [(p[1] * q[2] - p[2] * q[1]) / 2, (p[2] * q[0] - p[0] * q[2]) / 2, (p[0] * q[1] - p[1] * q[0]) / 2],
      normal: [x / l, y / l, -z / l],
      low: Math.min(a[1], b[1], c[1]),
      high: Math.max(a[1], b[1], c[1]),
    })
  }
  return out
}

/** Corners of the index that lie outside the bounds of their stretch; what a camera leaves out by those bounds must not be in view. */
function strays(m: BuildingMesh, unit: number): number {
  let out = 0
  for (let r = 0; r < m.runs.length; r += RUN) {
    const stop = m.runs[r + RUN] ?? m.index.length
    for (let i = m.runs[r]!; i < stop; i++) {
      const v = m.index[i]! * 4
      const p = [m.position[v]! * unit, m.position[v + 1]! * HEIGHT_SCALE + HEIGHT_OFFSET, m.position[v + 2]! * unit]
      if (p.some((x, k) => x < m.runs[r + 1 + k]! - 0.05 || x > m.runs[r + 4 + k]! + 0.05)) out++
    }
  }
  return out
}

describe('building tiles', () => {
  it('reads what the pipeline writes', () => {
    expect(tile.count).toBe(5)
    expect(tile.cx[HOUSE]! * UNIT - EDGE).toBeCloseTo(100, 1)
    expect(tile.cy[HOUSE]! * UNIT - EDGE).toBeCloseTo(200, 1)
    expect(tile.base[SHOP]! * STEP + HEIGHT_OFFSET).toBeCloseTo(15, 2)
    expect(KINDS[tile.kind[HOUSE]!]).toBe('bungalow')
    expect(tile.year[SHOP]! + FIRST_YEAR).toBe(1925)
    expect(tile.form[SHOP]! & 3).toBe(Form.Parts)
    expect(tile.form[SHOP]! & Flag.ExactYear).toBeTruthy()
    expect(tile.form[TANK]! & 3).toBe(Form.Tank)
    expect([...tile.firstPart]).toEqual([0, 0, 2, 2, 3, 3])
    expect([...tile.firstRing]).toEqual([0, 1, 2, 4])
    expect([...tile.xAt]).toEqual([SHOP])
  })

  it('refuses files of another format', () => {
    expect(() => decodeBuildings(new ArrayBuffer(64))).toThrow()
  })
})

describe('building meshes', () => {
  for (const level of [0, 1] as const) {
    const mesh = meshBuildings(tile, { unit: UNIT, level, far: false, edge: 0 })
    const all = faces(mesh, UNIT)

    it(`turns every face outwards at level ${level}`, () => {
      const wrong = all.filter((f) => {
        const l = Math.hypot(...f.area)
        // The boards under the slope of a gable are shaded as if they were level, hence the wide limit.
        return l > 0.02 && (f.area[0] * f.normal[0] + f.area[1] * f.normal[1] + f.area[2] * f.normal[2]) / l < 0.85
      })
      expect(wrong).toEqual([])
    })

    it(`leaves no side of a building open at level ${level}`, () => {
      for (const b of [HOUSE, SHOP, TANK, COURT, ROW]) {
        const mine = all.filter((f) => f.building === b)
        const sum = (k: 0 | 2) => mine.reduce((s, f) => s + f.area[k], 0)
        const walls = mine.reduce((s, f) => s + Math.hypot(f.area[0], f.area[2]), 0)
        expect(Math.abs(sum(0)) / walls).toBeLessThan(0.03)
        expect(Math.abs(sum(2)) / walls).toBeLessThan(0.03)
      }
    })
  }

  it('knows the bounds of every stretch of a tile', () => {
    const m = meshBuildings(tile, { unit: UNIT, level: 1, far: false, edge: EDGE })
    expect(m.runs[0]).toBe(0)
    expect(m.runs.length / RUN).toBe(5) // each of the five stands in a square of its own
    expect(strays(m, UNIT)).toBe(0)
  })

  it('stands buildings on their base and gives them their measured height', () => {
    const all = faces(meshBuildings(tile, { unit: UNIT, level: 1, far: false, edge: 0 }), UNIT)
    const top = (b: number) => Math.max(...all.filter((f) => f.building === b).map((f) => f.high))
    const low = (b: number) => Math.min(...all.filter((f) => f.building === b).map((f) => f.low))
    expect(top(HOUSE)).toBeCloseTo(20 + 5 + 1.4 + 0.1, 1) // chimney and its cap
    expect(top(SHOP)).toBeCloseTo(15 + 12 + 2, 1)
    expect(top(COURT)).toBeCloseTo(30 + 16 + 1, 1)
    // Its hip rises over nine metres of depth and never gets to the ridge that its length would allow.
    expect(top(ROW)).toBeCloseTo(12 + 3 + 9 * 0.5, 1)
    for (const [b, base] of [[HOUSE, 20], [SHOP, 15], [TANK, 10], [COURT, 30], [ROW, 12]] as const) expect(low(b)).toBeCloseTo(base - 0.6, 1)
  })

  it('lets tilted parts meet where they nearly do and keeps real steps', () => {
    // Four triangles of a tent roof around one point, with slopes rounded to hundredths, beside a level part.
    const c = (u: number, v: number): [number, number] => [u / STEP, v / STEP]
    const rings = [
      [c(0, 0), c(-10, -10), c(10, -10)],
      [c(0, 0), c(10, -10), c(10, 10)],
      [c(0, 0), c(10, 10), c(-10, 10)],
      [c(0, 0), c(-10, 10), c(-10, -10)],
      [c(10, -10), c(20, -10), c(20, 10), c(10, 10)],
    ]
    const flat = rings.flat()
    const tent = {
      ...tile,
      firstPart: Uint32Array.of(0, 5),
      firstRing: Uint32Array.of(0, 1, 2, 3, 4, 5),
      firstCorner: Uint32Array.of(0, 3, 6, 9, 12, 16),
      u: Int16Array.from(flat, (p) => p[0]),
      v: Int16Array.from(flat, (p) => p[1]),
      pz: Uint16Array.of(8 / STEP, 8.05 / STEP, 7.95 / STEP, 8 / STEP, 3 / STEP),
      pb: Int8Array.of(0, -40, 0, 40, 0),
      pc: Int8Array.of(40, 0, -40, 0, 0),
    } as unknown as typeof tile
    const h = heightsOf(tent, 0, 5)
    for (const i of [3, 6, 9]) expect(h[i]).toBe(h[0])
    expect(h[2]).toBe(h[4]) // the eaves corner that two slopes share
    expect(h[2]).toBeCloseTo(4, 1)
    for (const i of [12, 13, 14, 15]) expect(h[i]).toBeCloseTo(3, 5) // a metre below the eaves: a step, not a rounding
  })

  it('makes the close-up set for the block around a person only', () => {
    const m = meshDetail(tile, { unit: UNIT, e: EDGE, n: EDGE, size: 320, margin: 60 })
    expect(m.count).toBe(2) // the house and the shop
    expect(m.index.length).toBeGreaterThan(300)
    expect(m.min[1]).toBeGreaterThan(13)
    expect(m.max[1]).toBeLessThan(28)
    // The tank and the block with the court stand elsewhere.
    expect(meshDetail(tile, { unit: UNIT, e: EDGE + 960, n: EDGE, size: 320, margin: 60 }).count).toBe(0)
  })
})

describe('finding the building under the pointer', () => {
  const size = reaches(tile)
  const ray = (e: number, h: number, n: number, d: [number, number, number]) => pickBuilding(tile, size, UNIT, [e + EDGE, h, n + EDGE], d)

  it('lands on roofs', () => {
    expect(ray(300, 100, 297.5, [0, -1, 0])).toEqual({ building: SHOP, distance: expect.closeTo(100 - 15 - 12.8, 1) })
    expect(ray(300, 100, 310, [0, -1, 0])).toEqual({ building: SHOP, distance: expect.closeTo(100 - 15 - 5.3, 1) })
    expect(ray(100, 100, 200, [0, -1, 0])).toEqual({ building: HOUSE, distance: expect.closeTo(100 - 20 - 5.6, 1) })
    expect(ray(500, 100, 500, [0, -1, 0])?.building).toBe(TANK)
  })
  it('meets walls from the side and passes over and beside', () => {
    expect(ray(400, 20, 297.5, [-1, 0, 0])).toEqual({ building: SHOP, distance: expect.closeTo(94, 1) })
    expect(ray(400, 22, 310, [-1, 0, 0])).toBeNull()
    expect(ray(400, 20, 340, [-1, 0, 0])).toBeNull()
  })
  it('looks through the court of a block', () => {
    expect(ray(700, 100, 640, [0, -1, 0])).toBeNull()
    expect(ray(700, 100, 652, [0, -1, 0])?.building).toBe(COURT)
  })
})

const DATA = 'public/data/buildings'
describe.skipIf(!existsSync(join(DATA, 'index.json')))('published buildings', () => {
  const index = JSON.parse(readFileSync(join(DATA, 'index.json'), 'utf8')) as { near: Record<string, number[][]>; far: Record<string, number[][]> }
  const sizes = (set: string) => readdirSync(join(DATA, set)).map((f) => [f, statSync(join(DATA, set, f)).size] as const)

  it('stays within its share of the download', () => {
    const total = (set: string) => sizes(set).reduce((s, f) => s + f[1], 0)
    expect(total('near')).toBeLessThan(24e6)
    expect(total('far')).toBeLessThan(5e6)
    expect(Object.keys(index)).toEqual(expect.arrayContaining(['near', 'far']))
  })
  it('can read its largest tiles', { timeout: 30_000 }, () => {
    const [name] = sizes('near').sort((a, b) => b[1] - a[1])[0]!
    const t = decodeBuildings(load(join(DATA, 'near', name)))
    expect(t.count).toBeGreaterThan(100)
    expect(t.count).toBeLessThan(65536)
    const mesh = meshBuildings(t, { unit: UNIT, level: 1, far: false, edge: EDGE })
    expect(mesh.index.length).toBeGreaterThan(1000)
    expect(mesh.runs.length / RUN).toBeGreaterThan(20)
    expect(mesh.runs.length / RUN).toBeLessThan(200)
    expect(strays(mesh, UNIT)).toBe(0)
    const said = JSON.parse(new TextDecoder().decode(gunzipSync(readFileSync(join(DATA, 'names.bin'))))) as { names: unknown[][]; register: Record<string, unknown[]> }
    expect(said.names.length).toBeGreaterThan(50)
    expect(said.names[0]).toHaveLength(4)
    for (const k of ['n', 'year', 'circa', 'style', 'area']) expect(said.register[k]).toHaveLength(said.register.e!.length)
  })
})

/** Runs the system itself, workers and network aside, and returns what it offers to a camera: draw calls and triangles. */
async function offered(tier: Tier, from: Vector3, to: Vector3): Promise<[number, number]> {
  const system = new Buildings()
  const camera = new PerspectiveCamera(62, 16 / 9, 1, 160000)
  const scene = new Scene()
  const add = (url: string, _priority: number, then: (r: Response) => Promise<void>): void => {
    if (url.endsWith('names.bin')) return
    void then(new Response(load(join('public/data', url))))
  }
  vi.stubGlobal('fetch', async (url: string) => new Response(readFileSync(url)))
  const ctx = { quality: QUALITY[tier], engine: { scene, camera }, loader: { base: 'public/data/', add }, pool: { run: async (_: string, data: ArrayBuffer, options: unknown) => buildBuildings(data, options).result } }
  await system.load(ctx as unknown as Context)
  vi.unstubAllGlobals()
  camera.position.copy(from)
  camera.lookAt(to)
  camera.updateMatrixWorld()
  for (let i = 0; i < 200; i++) {
    system.update({ ms: 0, dt: 0, rate: 1, camera, pixel: 0.0012, still: true } as Frame)
    await new Promise((ok) => setTimeout(ok, 0))
    if (i > 1 && system.settled()) break
  }
  ;(scene.children[0] as unknown as { update(c: PerspectiveCamera): void }).update(camera)
  return [system.drawn.main[0]!, system.drawn.main[1]!]
}

describe.skipIf(!existsSync(join(DATA, 'index.json')))('what a camera gets to draw', () => {
  for (const [tier, calls, triangles] of [['low', 30, 0.5e6], ['high', 60, 2.5e6]] as const) {
    it(`stays within the budget of the ${tier} tier in the densest part of Midtown`, { timeout: 240_000 }, async () => {
      const [c, t] = await offered(tier, new Vector3(5163, 33, 632), new Vector3(5149, 38, 745))
      expect(c).toBeGreaterThan(5)
      expect(c).toBeLessThanOrEqual(calls)
      expect(t).toBeGreaterThan(50e3)
      expect(t).toBeLessThanOrEqual(triangles)
    })
  }
})
