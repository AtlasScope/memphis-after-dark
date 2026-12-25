import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { describe, expect, it } from 'vitest'
import { decodeMeshes, type MeshData } from '../src/workers/meshes.decode'

// The same kiosk written by pipeline/mesh_format.py twice: as encode() gives it, and after pack().
const read = (name: string): MeshData => {
  const raw = gunzipSync(readFileSync(new URL(`fixtures/${name}`, import.meta.url)))
  return decodeMeshes(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength) as ArrayBuffer)[0]!
}

/** Every corner of every triangle with all it carries, so that the order of the vertices does not matter. */
const corners = (m: MeshData) => Array.from(m.index, (v) => [m.position, m.normal, m.color, m.glow].flatMap((a) => [...a.subarray(v * 4, v * 4 + 4)]).concat(...m.uv.subarray(v * 2, v * 2 + 2)))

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
