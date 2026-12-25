import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { describe, expect, it } from 'vitest'
import { CELLS, decodeMeshes, gather, orderParts, partsAbove, type MeshData } from '../src/workers/meshes.decode'

// The same kiosk written by pipeline/mesh_format.py twice: as encode() gives it, and after pack().
const read = (name: string): MeshData => {
  const raw = gunzipSync(readFileSync(new URL(`fixtures/${name}`, import.meta.url)))
  return decodeMeshes(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength) as ArrayBuffer)[0]!
}

/** Every corner of every triangle with all it carries, so that the order of the vertices does not matter. */
const corners = (m: MeshData) =>
  Array.from(m.index, (v) => [m.position, m.normal, m.color, m.glow].flatMap((a) => [...a.subarray(v * 4, v * 4 + 4)]).concat(...m.uv.subarray(v * 2, v * 2 + 2)))

/** Upright plates of the given heights, as wide as high, a metre apart; the corners of the two triangles are not shared. */
function plates(sizes: number[], scale: number) {
  const position: number[] = []
  const index: number[] = []
  sizes.forEach((s, k) => {
    const h = s / scale
    for (const [x, y] of [
      [0, 0],
      [h, 0],
      [h, h],
      [0, 0],
      [h, h],
      [0, h],
    ] as const) {
      index.push(position.length / 4)
      position.push(x, y, k / scale, 0)
    }
  })
  return { position: new Uint16Array(position), index: new Uint16Array(index) }
}

describe('parts of a model', () => {
  const scale = 0.01
  // A house, its door, forty nails.
  const sizes = [...Array<number>(20).fill(0.05), 20, ...Array<number>(20).fill(0.05), 1.5]
  const p = plates(sizes, scale)
  const before = Array.from(p.index)
  const steps = orderParts(p.position, p.index, scale)

  it('come largest first, and none is lost', () => {
    expect([...p.index].sort((a, b) => a - b)).toEqual(before)
    expect(Array.from(p.index.slice(0, 6), (v) => Math.floor(v / 6))).toEqual(Array(6).fill(20))
    expect(Array.from(p.index.slice(6, 12), (v) => Math.floor(v / 6))).toEqual(Array(6).fill(41))
    // The rest keeps its order.
    expect(p.index[12]).toBe(0)
    expect(p.index.at(-1)).toBe(40 * 6 + 5)
  })

  it('are left out once they are smaller than what can be seen', () => {
    expect(partsAbove(steps, 0)).toBe(before.length)
    expect(partsAbove(steps, 0.3)).toBe(12)
    expect(partsAbove(steps, 1.9)).toBe(12) // up to twice as large ones share its class
    expect(partsAbove(steps, 2)).toBe(6)
    expect(partsAbove(steps, 500)).toBe(6)
  })

  it('stay when the model consists of nothing else', () => {
    const q = plates(Array<number>(30).fill(0.3), scale)
    expect(partsAbove(orderParts(q.position, q.index, scale), 100)).toBe(q.index.length)
  })
})

describe('a model far away', () => {
  const scale = 0.01
  /** Boxes with their own corners for every face, as the pipeline writes them. */
  function boxes(list: { at: number[]; size: number[]; code?: number }[]) {
    const position: number[] = []
    const glow: number[] = []
    const index: number[] = []
    for (const { at, size, code = 0 } of list)
      for (let axis = 0; axis < 3; axis++)
        for (const side of [0, 1]) {
          const n = position.length / 4
          for (const [u, v] of [
            [0, 0],
            [1, 0],
            [1, 1],
            [0, 1],
          ] as const) {
            const p = [0, 0, 0]
            p[axis] = side
            p[(axis + 1) % 3] = u
            p[(axis + 2) % 3] = v
            position.push(...p.map((x, k) => Math.round((at[k]! + x * size[k]!) / scale)), 0)
            glow.push(code, 0, 0, 0)
          }
          index.push(...(side ? [0, 1, 2, 0, 2, 3] : [0, 2, 1, 0, 3, 2]).map((k) => n + k))
        }
    const p = { position: new Uint16Array(position), glow: new Uint8Array(glow), index: new Uint16Array(index) }
    const steps = orderParts(p.position, p.index, scale)
    return { ...p, steps, far: gather(p.position, p.glow, p.index, scale, steps) }
  }
  /** The triangles drawn for one size of cell, as the numbers of the cells in which solid.vert.glsl puts their corners. */
  const drawn = (m: ReturnType<typeof boxes>, k: number) => {
    const { index, starts, unit } = m.far
    const cell = unit << k
    const list = index.subarray(starts[k]!, starts[k + 1]!)
    return Array.from({ length: list.length / 3 }, (_, t) => [0, 1, 2].map((c) => [0, 1, 2].map((a) => Math.floor(m.position[list[t * 3 + c]! * 4 + a]! / cell)).join()))
  }

  // A tower of 30 x 90 x 30 m on which stand a cabin of 5 m and a railing of posts; a lamp hangs on its wall.
  const tower = boxes([
    { at: [3.2, 0, 3.2], size: [30, 90, 30] },
    { at: [10.3, 90, 10.3], size: [5, 5, 5] },
    ...Array.from({ length: 40 }, (_, i) => ({ at: [3.2 + i * 0.7, 90, 3.2], size: [0.1, 1.2, 0.1] })),
    { at: [33.2, 40, 10], size: [0.3, 0.3, 0.3], code: 200 },
  ])

  it('keeps the whole model at the front of the list', () => {
    expect([...tower.far.index.subarray(0, tower.index.length)]).toEqual([...tower.index])
    expect(tower.far.starts[0]).toBe(tower.index.length)
    expect(tower.far.starts.at(-1)).toBe(tower.far.index.length)
    expect(tower.far.unit).toBe(CELLS[0] / scale)
  })

  it('has fewer triangles the farther it is, and none that is only a line', () => {
    const counts = CELLS.map((_, k) => drawn(tower, k).length)
    expect(counts[0]).toBe(24) // the posts are gone
    for (let k = 1; k < counts.length; k++) expect(counts[k]).toBeLessThanOrEqual(counts[k - 1]!)
    CELLS.forEach((_, k) => drawn(tower, k).forEach((t) => expect(new Set(t).size).toBe(3)))
  })

  it('stays closed: every edge is met by one that runs the other way', () => {
    CELLS.forEach((_, k) => {
      const edges = new Map<string, number>()
      for (const t of drawn(tower, k))
        for (let c = 0; c < 3; c++) {
          const [a, b] = [t[c]!, t[(c + 1) % 3]!]
          const [key, way] = a < b ? [`${a} ${b}`, 1] : [`${b} ${a}`, -1]
          edges.set(key, (edges.get(key) ?? 0) + way)
        }
      expect([...edges.values()].every((n) => n === 0)).toBe(true)
    })
  })

  it('draws what lies on top of each other once', () => {
    // Two boxes of the same size, a hand apart: from the first cells on they are one.
    const twins = boxes([
      { at: [2.1, 2.1, 2.1], size: [20, 20, 20] },
      { at: [2.3, 2.3, 2.3], size: [20, 20, 20] },
    ])
    expect(twins.index.length / 3).toBe(24)
    expect(drawn(twins, 1)).toHaveLength(12)
  })

  it('never thins out what is seen by its light', () => {
    // A string of lamps smaller than any cell, and nothing else that would make the rule for small parts apply.
    const lamps = boxes(Array.from({ length: 50 }, (_, i) => ({ at: [i * 2, 10, 0], size: [0.2, 0.2, 0.2], code: 220 })))
    const dark = boxes(Array.from({ length: 50 }, (_, i) => ({ at: [i * 2, 10, 0], size: [0.2, 0.2, 0.2], code: 90 })))
    expect((lamps.far.starts.at(-1)! - lamps.far.starts.at(-2)!) / 3).toBe(600)
    expect(drawn(dark, 4)).toHaveLength(0)
  })
})

describe('mesh bundles', () => {
  const plain = read('mesh.bin')
  const packed = read('mesh.packed.bin')

  it('read the same in the compact form', () => {
    expect(corners(packed)).toEqual(corners(plain))
    expect({ ...packed.glazing }).toEqual({ ...plain.glazing })
    expect([packed.name, packed.scale, packed.origin, packed.sphere]).toEqual([plain.name, plain.scale, plain.origin, plain.sphere])
  })

  it('hold what went in', () => {
    expect(plain.name).toBe('kiosk')
    expect(plain.glazing).toHaveLength(24)
    expect(plain.index.length).toBeGreaterThan(100)
    expect(Math.max(...plain.index)).toBe(plain.position.length / 4 - 1)
  })
})
