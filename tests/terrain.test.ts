import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { describe, expect, it } from 'vitest'
import { decodeTerrain, type TerrainTileData } from '../src/workers/terrain.decode'

// Two real tiles packed by pipeline/terrain.py, with checksums of what went in.
const file = (name: string) => readFileSync(new URL(`fixtures/${name}`, import.meta.url))
const expected = JSON.parse(file('terrain.json').toString()) as Record<string, number>[]
const raw = gunzipSync(file('terrain.bin'))
const tiles = decodeTerrain(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength) as ArrayBuffer)

const sum = (t: TerrainTileData, points: number, pick: (i: number) => number) => {
  let s = 0
  for (let i = 0; i < points; i++) s = (s + pick(i) * (i + 1)) % 1000003
  return (s + 1000003) % 1000003
}

describe('terrain tiles', () => {
  it('come back point for point', () => {
    expect(tiles.map((t) => [t.level, t.x, t.y])).toEqual(expected.map((e) => [e.level, e.x, e.y]))
    tiles.forEach((t, k) => {
      const e = expected[k]!
      const n = e.points!
      expect(sum(t, n, (i) => t.position[i * 4]!)).toBe(e.col)
      expect(sum(t, n, (i) => t.position[i * 4 + 2]!)).toBe(e.row)
      expect(sum(t, n, (i) => t.position[i * 4 + 1]!)).toBe(e.height)
      expect(sum(t, n, (i) => t.normal[i * 4]!)).toBe(e.nx)
    })
  })

  it('are covered by triangles without holes or overlaps, all facing up', () => {
    tiles.forEach((t, k) => {
      const n = expected[k]!.points!
      let area = 0
      let count = 0
      for (let i = 0; i < t.index.length; i += 3) {
        const [a, b, c] = [t.index[i]! * 4, t.index[i + 1]! * 4, t.index[i + 2]! * 4]
        if (Math.max(a, b, c) >= n * 4) break // skirts follow the surface
        const p = t.position
        const twice = (p[b]! - p[a]!) * (p[c + 2]! - p[a + 2]!) - (p[c]! - p[a]!) * (p[b + 2]! - p[a + 2]!)
        expect(twice).toBeGreaterThan(0)
        area += twice
        count++
      }
      expect(area).toBe(2 * 256 * 256)
      expect(Math.abs(count - expected[k]!.triangles!)).toBeLessThan(12)
    })
  })
})
