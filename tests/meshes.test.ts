import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { describe, expect, it } from 'vitest'
import { decodeMeshes, orderParts, partsAbove, type MeshData } from '../src/workers/meshes.decode'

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
