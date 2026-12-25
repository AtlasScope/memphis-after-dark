import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { Ray, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { decodeMeshes } from '../src/workers/meshes.decode'
import { hitPrism, type Landmark } from '../src/world/Landmarks'

interface AreaFile {
  meshes: { name: string; at: [number, number, number]; near?: number }[]
  places: Landmark[]
  lamps?: { tint: string; candela: number; at: [number, number, number][] }[]
  season?: [number, number]
}

const file = (name: string) => readFileSync(new URL(`../public/data/models/${name}`, import.meta.url))
const area = (name: string) => JSON.parse(file(`${name}.area.json`).toString()) as AreaFile
const names = (bundle: string) => {
  const raw = gunzipSync(file(bundle))
  return decodeMeshes(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength) as ArrayBuffer).map((m) => m.name)
}

describe('the towers', () => {
  const towers = area('towers')

  it('have a mesh for every entry of their list', () => {
    const main = towers.meshes.filter((m) => m.near === undefined).map((m) => m.name)
    const fine = towers.meshes.filter((m) => m.near !== undefined).map((m) => m.name)
    expect(names('towers.bin').sort()).toEqual(main.sort())
    expect(names('towers.fine.bin').sort()).toEqual(fine.sort())
    expect(main.length).toBeLessThanOrEqual(6)
    expect(fine.length).toBeLessThanOrEqual(6)
  })

  it('carry their red lamps on the roof, where the eye across the river looks for them', () => {
    const red = towers.lamps!.filter((l) => l.tint === 'red').flatMap((l) => l.at)
    expect(red.length).toBeGreaterThan(8)
    for (const [e, up, n] of red) {
      const below = towers.places.filter((p) => hitPrism(new Ray(new Vector3(e, 400, -n), new Vector3(0, -1, 0)), p) < Infinity)
      const top = Math.max(...below.map((p) => p.top))
      expect(up).toBeGreaterThan(top * 0.7)
      expect(up).toBeLessThan(top + 5)
    }
  })

  it('draw their pictures of light in December only', () => {
    expect(area('towers.december').season).toEqual([1201, 1231])
    expect(area('towers.december').meshes.every((m) => m.near !== undefined)).toBe(true)
  })
})

describe('hitPrism', () => {
  const house = {
    ring: [
      [0, 0],
      [10, 0],
      [10, 10],
      [0, 10],
    ] as [number, number][],
    base: 0,
    top: 20,
  }

  it('meets the wall a ray looks at, and the roof from above', () => {
    expect(hitPrism(new Ray(new Vector3(5, 10, 30), new Vector3(0, 0, -1)), house)).toBeCloseTo(30)
    expect(hitPrism(new Ray(new Vector3(5, 50, -5), new Vector3(0, -1, 0)), house)).toBeCloseTo(30)
  })

  it('misses beside and above it', () => {
    expect(hitPrism(new Ray(new Vector3(15, 10, 30), new Vector3(0, 0, -1)), house)).toBe(Infinity)
    expect(hitPrism(new Ray(new Vector3(5, 25, 30), new Vector3(0, 0, -1)), house)).toBe(Infinity)
  })
})
