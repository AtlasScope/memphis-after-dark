import { Box3, PerspectiveCamera, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { fromLocal } from '../src/core/time'
import { foliageOf, KINDS, leavesOf } from '../src/world/foliage'
import { thicker, Trees } from '../src/world/Trees'
import { List } from '../src/world/treeDrawing'
import { LandWindow, SIDE, type EachSurface } from '../src/world/landWindow'
import { SURFACE } from '../src/workers/roads.decode'
import { crowdOf, decodeForms, decodeTrees, octa, THICKET, type FormInfo } from '../src/workers/trees.decode'

const zig = (v: number) => ((v << 1) ^ (v >> 31)) & 0xffff

/** Packs trees the way pipeline/tree_plan.py does: [east, north] in 1/8 m, ground in 5 cm, height and radius in 0.2 m, code. */
function pack(tiles: { level: number; x: number; y: number; trees: number[][] }[]): ArrayBuffer {
  const all = tiles.flatMap((t) => t.trees)
  const n = all.length
  const buffer = new ArrayBuffer(16 + tiles.length * 16 + n * 9)
  new Int32Array(buffer, 0, 4).set([0x54524545, tiles.length, n, 0])
  tiles.forEach((t, i) => new Int32Array(buffer, 16 + i * 16, 4).set([t.level, t.x, t.y, t.trees.length]))
  const b = new Uint8Array(buffer, 16 + tiles.length * 16)
  let j = 0
  for (const t of tiles) {
    let last = [0, 0, 0]
    for (const [e, north, g, h, r, code] of t.trees as [number, number, number, number, number, number][]) {
      ;[e, north, g].forEach((v, a) => {
        const d = zig(v - last[a]!)
        b[2 * a * n + j] = d & 255
        b[(2 * a + 1) * n + j] = d >> 8
      })
      last = [e, north, g]
      b.set([h], 6 * n + j)
      b.set([r], 7 * n + j)
      b.set([code], 8 * n + j)
      j++
    }
  }
  return buffer
}

describe('tree tiles', () => {
  const file = pack([
    { level: 8, x: 128, y: 127, trees: [[8, 16, 400, 100, 45, 0], [2560, 1200, 380, 30, 10, 12], [2000, 2559, -100, 80, 40, 7 | (2 << 5) | 128]] },
    { level: 8, x: 129, y: 127, trees: [[0, 0, 0, 50, 20, 3]] },
  ])
  const t = decodeTrees(file, -40960, 81920)
  const f = new Float32Array(t.records.buffer)
  const find = (e: number, n: number) => {
    for (let i = 0; i < 4; i++) if (Math.abs(f[i * 4]! - e) < 0.01 && Math.abs(f[i * 4 + 1]! + n) < 0.01) return i
    return -1
  }

  it('puts every tree back where it stood', () => {
    expect([...t.tiles]).toEqual([8, 128, 127, 0, 3, 3, 8, 129, 127, 3, 1, 1])
    const a = find(1, -318)
    expect(a).toBeGreaterThanOrEqual(0)
    const z = t.records[a * 4 + 2]!
    expect((z & 65535) * 0.005 - 60).toBeCloseTo(20, 2)
    expect(((z >>> 16) & 255) * 0.2).toBeCloseTo(20)
    expect((z >>> 24) * 0.2).toBeCloseTo(9)
    expect(find(320, -170)).toBeGreaterThanOrEqual(0)
    expect(find(250, -320 + 2559 / 8)).toBeGreaterThanOrEqual(0)
    expect(find(320, -320)).toBe(3)
  })

  it('keeps ground below the zero of the gauge, the model and the mistletoe', () => {
    const c = find(250, -320 + 2559 / 8)
    expect((t.records[c * 4 + 2]! & 65535) * 0.005 - 60).toBeCloseTo(-5, 2)
    expect(t.records[c * 4 + 3]! & 31).toBe(7)
    expect((t.records[c * 4 + 3]! >>> 5) & 1).toBe(1)
  })

  it('marks trees that stand in a crowd, so that woods thin out first', () => {
    expect([10, 40, 70, 120].map((perHectare) => crowdOf(perHectare * 10.24, 320))).toEqual([0, 1, 2, 3])
    expect((t.records[3]! >>> 6) & 3).toBe(0)
    const dense = decodeTrees(pack([{ level: 8, x: 128, y: 127, trees: Array.from({ length: 1000 }, (_, i) => [i, i, 0, 80, 20, 3 | 128]) }]), -40960, 81920)
    expect((dense.records[3]! >>> 6) & 3).toBe(3)
    expect((dense.records[3]! >>> 5) & 1).toBe(1)
  })

  it('does not take a bank full of brush for a wood, and keeps the kind of its small plants', () => {
    const { small, shrub } = THICKET
    const bank = decodeTrees(pack([{ level: 8, x: 128, y: 127, trees: Array.from({ length: 1000 }, (_, i) => [i * 2, i, 0, 10, 8, (i % 2 ? small : shrub) | (i % 3 ? 128 : 0)]) }]), -40960, 81920)
    let privet = 0
    for (let i = 0; i < 1000; i++) {
      const code = bank.records[i * 4 + 3]!
      const late = code >>> 28
      expect((code >>> 5) & 7).toBe(0) // neither mistletoe nor a crowd
      const at = Math.round((new Float32Array(bank.records.buffer)[i * 4]! - -40960 - 128 * 320) * 4)
      if (at % 3 && (code & 31) === small) expect(late & 1).toBe(1)
      if (at % 3 && (code & 31) === shrub) expect(late).toBeLessThan(4)
      if (at % 3 === 0 && (code & 31) === shrub && late > 7) privet++
    }
    expect(privet).toBeGreaterThan(40)
    // A bush that drops its leaves has none in January, privet some.
    const f = foliageOf(fromLocal(2026, 1, 15, 12), ['shrub'])
    const kept = (late: number) => f.early[3]! + (f.late[3]! - f.early[3]!) * (late / 15)
    expect(kept(3)).toBeLessThan(0.01)
    expect(kept(12)).toBeGreaterThan(0.3)
  })

  it('lets a thicket grow under the trees of a wood, last in rank and close to their trunks', () => {
    const wood = decodeTrees(pack([{ level: 8, x: 128, y: 127, trees: Array.from({ length: 400 }, (_, i) => [(i % 20) * 60, Math.floor(i / 20) * 60, 300, 90, 30, i % 2 ? 20 + (i % 10) : 3]) }]), -40960, 81920)
    expect([...wood.tiles]).toEqual([8, 128, 127, 0, 600, 400])
    const place = new Float32Array(wood.records.buffer)
    const seen = new Set<number>()
    for (let i = 0; i < 600; i++) {
      const code = wood.records[i * 4 + 3]!
      const model = code & 31
      if (i < 400) {
        expect(model).toBeLessThan(10)
        continue
      }
      seen.add(model)
      expect((code >>> 8) & 255).toBe(255)
      let next = 1e9
      for (let j = 0; j < 400; j++) next = Math.min(next, Math.hypot(place[i * 4]! - place[j * 4]!, place[i * 4 + 1]! - place[j * 4 + 1]!))
      expect(next).toBeGreaterThan(1.5)
      expect(next).toBeLessThan(4.7)
      expect(((wood.records[i * 4 + 2]! >>> 16) & 255) * 0.2).toBeLessThan(9)
      if (model === THICKET.small) expect((code >>> 28) & 1).toBe(1)
    }
    expect([...seen].sort((a, b) => a - b)).toEqual([THICKET.small, THICKET.young, THICKET.shrub])
  })

  it('lists the important trees of a tile first, always the same way', () => {
    const ranks = [0, 1, 2].map((i) => (t.records[i * 4 + 3]! >>> 8) & 255)
    expect(ranks).toEqual([0, 85, 170])
    expect(decodeTrees(file.slice(0), -40960, 81920).records).toEqual(t.records)
  })
})

describe('the ground around the viewer', () => {
  const at = (w: LandWindow, x: number, z: number) => {
    const k = (Math.floor(z / 2) & (SIDE - 1)) * SIDE + (Math.floor(x / 2) & (SIDE - 1))
    return [...(w.texture.image.data as unknown as Float32Array).subarray(k * 4, k * 4 + 3)] as [number, number, number]
  }
  /** A table of trees with crowns of 6 m radius. */
  const table = (places: [number, number][]) => {
    const records = new Uint32Array(places.length * 4)
    const place = new Float32Array(records.buffer)
    places.forEach(([x, z], i) => {
      place.set([x, z], i * 4)
      records[i * 4 + 2] = (30 << 24) >>> 0
    })
    return { records, place, list: Uint32Array.from(places, (_, i) => i) }
  }

  it('tells a wood from a tree in a lawn, wherever the viewer stands', () => {
    for (const [x, z] of [[1003, -2041], [-517, 333]] as const) {
      const w = new LandWindow(2, 0)
      w.update(x, z, (e, n) => e * 0.01 + n * 0.02, false)
      expect(at(w, x, z)[0]).toBeCloseTo(Math.floor(x / 2) * 0.02 - Math.floor(z / 2) * 0.04, 4)
      const one = table([[x, z]])
      w.wood(x, z, one.list, 1, one.place, one.records)
      expect(at(w, x, z)[1]).toBeGreaterThan(0.05)
      expect(at(w, x, z)[1]).toBeLessThan(0.3)
      const many = table(Array.from({ length: 400 }, (_, i) => [x - 50 + (i % 20) * 9, z - 90 + Math.floor(i / 20) * 9] as [number, number]))
      w.wood(x, z, many.list, 400, many.place, many.records)
      expect(at(w, x, z)[1]).toBeGreaterThan(0.95)
      expect(w.woodAt(x, z)).toBe(at(w, x, z)[1])
      expect(at(w, x - 60, z)[1]).toBeLessThan(0.55)
      expect(at(w, x, z)[0]).toBeCloseTo(Math.floor(x / 2) * 0.02 - Math.floor(z / 2) * 0.04, 4)
    }
  })

  it('knows the street to half a metre, and that a verge is no pavement', () => {
    for (const [x, z] of [[1003, -2041], [-517, 333]] as const) {
      const w = new LandWindow(2, 0)
      w.update(x, z, () => 0, false)
      // A walk 1.5 m wide from north to south, 10 m east of the viewer, and grass beside it; one triangle the wrong way round.
      const e = Math.floor(x / 2) * 2 + 10
      const strip = (kind: number, from: number, to: number, visit: Parameters<EachSurface>[3]) => {
        visit(kind, from, -z - 300, to, -z - 300, to, -z + 300)
        visit(kind, from, -z - 300, from, -z + 300, to, -z + 300)
      }
      w.pave(x, z, (_e, _n, _reach, visit) => {
        strip(SURFACE.sidewalk, e, e + 1.5, visit)
        strip(SURFACE.verge, e + 1.5, e + 8, visit)
      })
      const row = 0b0111
      for (const dz of [-50, 0, 50]) expect(at(w, e, z + dz)[2]).toBe(row | (row << 4) | (row << 8) | (row << 12))
      expect(at(w, e + 2, z)[2]).toBe(0)
      expect(at(w, e - 2, z)[2]).toBe(0)
      w.pave(x, z, undefined)
      expect(at(w, e, z)[2]).toBe(0)
    }
  })

  it('keeps weeds off paved and mown ground, but not out of the beds in it', () => {
    const [x, z] = [3390, 11060]
    const w = new LandWindow(2, 0)
    w.update(x, z, () => 0, false)
    // A court that ends a metre and a half into a cell, with a bed of 4 by 4 m; its corners as east and north by turns.
    const court = [3380, -11080, 3401.5, -11080, 3401.5, -11040, 3380, -11040]
    const bed = [3390, -11062, 3394, -11062, 3394, -11058, 3390, -11058]
    w.pave(x, z, undefined, [[court, bed]])
    expect(at(w, 3382, 11050)[2]).toBe(0xffff)
    expect(at(w, 3391, 11060)[2]).toBe(0)
    expect(at(w, 3378, 11050)[2]).toBe(0)
    const row = 0b0111
    expect(at(w, 3400, 11050)[2]).toBe(row | (row << 4) | (row << 8) | (row << 12))
  })
})

describe('skeletons', () => {
  // One chain of three nodes going up and a side shoot, with two sprays.
  const nodes = [[0, 0, 0], [0, 1000, 0], [0, 1000, 0], [0, 1000, 0], [500, 200, -300]]
  const start = [1, 0, 0, 1, 0]
  const rad = [150, 140, 100, 60, 20]
  const sprays = [[0, 1000, 0], [250, 100, -150]]
  const bytes: number[] = []
  const planes = (list: number[][]) => {
    const flat = [0, 1, 2].flatMap((a) => list.map((p) => zig(p[a]!)))
    bytes.push(...flat.map((v) => v & 255), ...flat.map((v) => v >> 8))
  }
  planes(nodes)
  planes(sprays)
  bytes.push(...start, ...rad, 255, 255, 255, 200, 200, 127, 254, 127, 127, 127, 127, 127, 127, 90, 180, 95, 60, 0, 5)
  const info: FormInfo = { height: 3, radius: 1, nodes: 5, sprays: 2, at: 0, gauge: 1, mist: [[0.2, 2, 0.1, 0.3]] }
  const s = decodeForms(new Uint8Array(bytes).buffer, [info])

  it('joins nodes to pieces, thickest first', () => {
    expect([...s.parts]).toEqual([0, 3, 0, 3])
    expect(s.thin.length).toBe(3)
    expect([...s.thin]).toEqual([...s.thin].sort((a, b) => b - a))
    expect(s.thin[0]).toBeCloseTo(2 ** (140 / 25 - 9), 4)
    // The upper end of the first piece is the lower end of the second.
    expect(s.wood[4]).toBe(s.wood[8])
    expect(s.wood[4]! >>> 16).toBe(2000)
  })

  it('puts mistletoe first and keeps each spray on its branch', () => {
    expect(s.spray[1]! >>> 24).toBe(28)
    const tops = [1, 2].map((i) => s.spray[i * 4]! >>> 16).sort((a, b) => a - b)
    expect(tops).toEqual([4000, 4400])
    for (let i = 0; i < 3; i++) expect(s.spray[i * 4 + 3]! >>> 16).toBe(3)
  })

  it('counts the pieces thicker than a radius', () => {
    const r = new Float32Array([9, 5, 4, 4, 1, 0.5])
    expect(thicker(r, 0, 6, 10)).toBe(0)
    expect(thicker(r, 0, 6, 4)).toBe(2)
    expect(thicker(r, 0, 6, 0.1)).toBe(6)
    expect(thicker(r, 2, 3, 2)).toBe(2)
  })

  it('folds directions into two bytes', () => {
    expect(octa(0, 1, 0)).toBe(127 | (127 << 8))
    expect(octa(1, 0, 0)).toBe(254 | (127 << 8))
  })
})

describe('leaves through the year', () => {
  const names = Object.keys(KINDS)
  const share = (month: number, day: number, name: string) => {
    const f = foliageOf(fromLocal(2026, month, day, 12), names)
    const i = names.indexOf(name)
    return [f.early[i * 4 + 3]!, f.late[i * 4 + 3]!] as const
  }

  it('has bare elms and green pines at Christmas, with a few brown leaves on the oaks', () => {
    expect(Math.max(...share(12, 24, 'vase'))).toBeLessThan(0.01)
    expect(share(12, 24, 'pine')).toEqual([1, 1])
    const [first, last] = share(12, 24, 'oak')
    expect(first).toBeLessThan(0.02)
    expect(last).toBeGreaterThan(0.1)
    expect(last).toBeLessThan(0.5)
  })

  it('is green from late April to September', () => {
    for (const [m, d] of [[4, 28], [6, 10], [9, 10]] as const) for (const name of names) expect(Math.min(...share(m, d, name)), `${name} ${m}/${d}`).toBeGreaterThan(0.93)
  })

  it('turns red or yellow in mid November', () => {
    const f = foliageOf(fromLocal(2026, 11, 14, 12), names)
    const i = names.indexOf('upright') * 4
    expect(f.early[i]!).toBeGreaterThan(f.early[i + 1]!)
    expect(f.late[i]!).toBeGreaterThan(2 * f.late[i + 1]!)
  })

  it('never jumps from one day to the next', () => {
    let share = 0
    let colour = 0
    for (const kind of Object.values(KINDS)) {
      for (const late of [0, 0.5, 1]) {
        for (let d = 1; d <= 366; d++) {
          const a = leavesOf(kind, d, late)
          const b = leavesOf(kind, d === 366 ? 1 : d + 1, late)
          share = Math.max(share, Math.abs(a.share - b.share))
          if (a.share > 0.05) for (let c = 0; c < 3; c++) colour = Math.max(colour, Math.abs(a.colour[c]! - b.colour[c]!))
        }
      }
    }
    expect(share).toBeLessThan(0.13)
    expect(colour).toBeLessThan(0.045)
  })

  it('has pears white in mid March, redbuds late in March and crepe myrtles in flower in July', () => {
    const bloom = (m: number, d: number, name: string) => foliageOf(fromLocal(2026, m, d, 12), names).bloom[names.indexOf(name) * 4 + 3]!
    expect(bloom(3, 18, 'pear')).toBeGreaterThan(1.9)
    expect(bloom(3, 12, 'small')).toBe(0)
    expect(bloom(3, 28, 'small')).toBeGreaterThan(0.5)
    expect(bloom(7, 15, 'small')).toBeLessThan(-0.4)
    expect(bloom(12, 24, 'small')).toBe(0)
  })
})

describe('trees drawn as pictures', () => {
  it('stand back to front, and those with leaves leave their depth from front to back', () => {
    const n = 60
    const records = new Uint32Array(n * 4)
    const place = new Float32Array(records.buffer)
    for (let i = 0; i < n; i++) {
      place[i * 4] = (i * 37) % 101
      records[i * 4 + 3] = i % 3 === 0 ? 1 : 0
    }
    const lists = { far: new List(n, 1), solid: new List(n, 1), soft: new List(n, 1) }
    const box = new Box3(new Vector3(0, 0, -1), new Vector3(101, 20, 1))
    const tile = { first: 0, count: n, tall: n, box, middle: new Vector3(50, 10, 0), d: 30, n, held: 0, split: 0, side: -1, all: false, season: -1, from: new Vector3() }
    const identity = Uint32Array.from({ length: n }, (_, i) => i)
    const trees = new Trees() as unknown as { arrange(t: object, eye: Vector3, may: boolean): boolean; fillMain(): void }
    Object.assign(trees, { limits: { soft: 1000 }, drawing: { records, place, ...lists }, order: identity.slice(), cores: identity.slice(), keys: new Float64Array(n), seen: [tile], solid: Uint8Array.of(0, 1) })
    const eye = new Vector3(-30, 2, 0)
    expect(trees.arrange(tile, eye, true)).toBe(true)
    trees.fillMain()
    const where = (l: List) => Array.from(l.data.subarray(0, l.count), (id) => place[id * 4]!)
    expect(lists.soft.count).toBe(n)
    expect(where(lists.soft)).toEqual(where(lists.soft).sort((a, b) => b - a))
    expect(lists.solid.count).toBe(20)
    expect(where(lists.solid)).toEqual(where(lists.solid).sort((a, b) => a - b))
    for (let i = 0; i < 20; i++) expect(records[lists.solid.data[i]! * 4 + 3]).toBe(1)
    // Nothing has moved, so nothing is sorted again.
    expect(trees.arrange(tile, eye, true)).toBe(false)
  })
})

describe('trees drawn branch by branch', () => {
  /** A square wood with a tree every five metres, and what the system needs of the drawing. */
  function wood(side: number, limits: { near: number; trees: number; blocks: number }) {
    const n = side * side
    const records = new Uint32Array(n * 4)
    const place = new Float32Array(records.buffer)
    for (let i = 0; i < n; i++) {
      place[i * 4] = ((i % side) - side / 2) * 5
      place[i * 4 + 1] = (Math.floor(i / side) - side / 2) * 5
      records[i * 4 + 2] = 12000 | (100 << 16) | (20 << 24)
    }
    const pieces = 1280
    const skeletons = { parts: Int32Array.of(0, pieces, 0, 256), thin: Float32Array.from({ length: pieces }, (_, i) => 0.3 / (1 + i)) }
    const parts = [0, 1, 2, 3].map(() => new List(Math.ceil(limits.blocks * 1.6), 4))
    const [thick, fine, leafy, twiggy] = parts
    const uniforms = { uNear: { value: new Float32Array(2) } }
    const drawing = { records, place, skeletons, parts, thick, fine, leafy, twiggy, uniforms, pictures: true, sizes: [[20, 4]] }
    const half = side * 2.5
    const box = new Box3(new Vector3(-half, 0, -half), new Vector3(half, 20, half))
    const trees = new Trees() as unknown as { chooseNear(f: object): void }
    // The first model is bare; the second has its leaves, and its pictures take over sooner.
    Object.assign(trees, { limits: { ...limits, hair: 0.05 }, drawing, tiles: [{ first: 0, count: n, tall: n, box }], solid: Uint8Array.of(0, 1) })
    const camera = new PerspectiveCamera(75, 16 / 9, 0.5, 5000)
    const look = (x: number, still: boolean, pixel = 0.001) => {
      camera.position.set(x, 2, 0)
      camera.lookAt(x + 10, 8, 0)
      camera.updateMatrixWorld()
      trees.chooseNear({ camera, pixel, dt: 0.016, still })
      // Right at the rim, where many trees of this grid stand, the picture is still complete.
      let within = 0
      const [near, leafyNear] = uniforms.uNear.value as unknown as [number, number]
      expect(leafyNear).toBeLessThan(near * 0.9)
      for (let i = 0; i < n; i++) if (Math.hypot(place[i * 4]! - x, 10 - 2, place[i * 4 + 1]!) < near - 0.05) within++
      return { within, near, most: Math.max(...parts.map((l) => l.count / l.capacity)) }
    }
    return look
  }

  it('never leaves a gap between branches and pictures when one flies into a wood', () => {
    const look = wood(100, { near: 120, trees: 300, blocks: 1e4 })
    expect(look(-390, true).near).toBe(120)
    for (let x = -380; x < 0; x += 20) expect(look(x, false).within).toBeLessThanOrEqual(300)
    expect(look(0, true).within).toBeGreaterThan(280)
  })

  it('draws branches further off through a longer lens or on a finer screen', () => {
    const look = wood(100, { near: 120, trees: 300, blocks: 1e4 })
    expect(look(-450, true, 0.00043).near).toBe(240)
  })

  it('draws coarser rather than losing a part when the budget is short', () => {
    const look = wood(40, { near: 80, trees: 300, blocks: 220 })
    expect(look(-20, false).most).toBeLessThan(1)
    expect(look(0, true).most).toBeLessThan(0.65)
  })
})
