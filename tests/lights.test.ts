import { describe, expect, it } from 'vitest'
import { gunzipSync } from 'node:zlib'
import { existsSync, readFileSync } from 'node:fs'
import { fromLocal, localParts } from '../src/core/time'
import { floodlights, strings } from '../src/world/Festive'
import { composeTile, decodeLamps, ledShare, luxAt, poolOf, type LampKind, type LightInfo, type Planes } from '../src/world/lights.decode'

const cobra: LampKind = { name: 'cobra', h: 8.3, arm: 2, spread: [2.1, 1.35, 0.85, 0.25, 2.6], klm: [5.8, 5.4], size: 0.17, own: 'city', map: 0, cd: [[0.2, 0.42, 0.1, 0.018], [0.22, 0.42, 0.03, 0.0015]] }
const info: LightInfo = { glow: [], full: [100, 250, 100], cut: 9, kinds: [cobra], near: [], city: [] }

/** A file with one cell and lamps given as metres in that cell. */
function file(lamps: { e: number; n: number; y: number; az?: number }[], cell: [number, number] = [0, 0]): ArrayBuffer {
  const raw = new ArrayBuffer(20 + 10 * lamps.length)
  const v = new DataView(raw)
  v.setUint32(0, 0x31504d4c, true)
  v.setUint32(4, 1, true)
  v.setUint32(8, lamps.length, true)
  v.setInt16(12, cell[0], true)
  v.setInt16(14, cell[1], true)
  v.setUint32(16, lamps.length, true)
  const b = new Uint8Array(raw, 20)
  const n = lamps.length
  let last = 0
  lamps.forEach((l, i) => {
    const [e, m, y] = [Math.round(l.e * 40), Math.round(l.n * 40), Math.round((l.y + 40) * 100)]
    const d = (y - last) & 0xffff
    last = y
    ;[e & 255, e >> 8, m & 255, m >> 8, d & 255, d >> 8, 0, l.az ?? 0, 64, 32].forEach((x, k) => (b[k * n + i] = x))
  })
  return raw
}

const linear = (c: number) => (c <= 10 ? c / 255 / 12.92 : Math.pow((c / 255 + 0.055) / 1.055, 2.4))
const tile = { level: 0, x: 0, y: 0, px: 128, through: 0.5, led: 1, dead: 0, game: 0 } as const

describe('lamp file', () => {
  it('gives back positions to a few centimetres, also west and south of the origin', () => {
    const l = decodeLamps(file([{ e: 100.02, n: 7.5, y: 12.34 }, { e: 1279.9, n: 640, y: 3.21, az: 64 }], [-3, -2]))
    expect(l.count).toBe(2)
    expect(l.e[0]).toBeCloseTo(-3 * 1280 + 100.02, 1)
    expect(l.n[1]).toBeCloseTo(-2 * 1280 + 640, 1)
    expect(l.y[0]).toBeCloseTo(12.34, 2)
    expect(l.y[1]).toBeCloseTo(3.21, 2)
    expect(l.az[1]).toBe(64)
  })
  it('refuses something else', () => {
    expect(() => decodeLamps(new ArrayBuffer(32))).toThrow()
  })
})

describe('pool of light', () => {
  it('sends all its lumens to the ground', () => {
    let sum = 0
    for (let u = -80; u < 80; u += 0.5) for (let v = -80; v < 80; v += 0.5) sum += luxAt(cobra, info.cut, 5.4, u, v) * 0.25
    expect(sum / 5400).toBeGreaterThan(0.985)
    expect(sum / 5400).toBeLessThan(1.015)
  })
  it('keeps its lumens when it is blurred for a coarse map', () => {
    const o = poolOf(cobra, info.cut, 1.2)
    expect(o.a).toBeGreaterThan(cobra.spread[0])
    let sum = 0
    for (let u = -90; u < 90; u += 1) for (let v = -90; v < 90; v += 1) sum += luxAt(cobra, info.cut, 5.4, u, v, 10)
    expect(sum / 5400).toBeCloseTo(1, 1)
  })
  it('lights a residential street as streets are lit', () => {
    // Lamps on one side of an 8.5 m street, 62 m apart, 1.1 m behind the kerb.
    let sum = 0
    let m = 0
    for (let u = 0; u < 62; u += 1)
      for (let v = 0.5; v < 8.5; v += 1, m++) for (const at of [-62, 0, 62, 124]) sum += luxAt(cobra, info.cut, 5.4, u - at, v + 1.1 - cobra.arm)
    expect(sum / m).toBeGreaterThan(3)
    expect(sum / m).toBeLessThan(6)
  })
})

describe('tiles of the light map', () => {
  it('puts the brightest texel under the arm of the lamp', () => {
    // Arm towards the north: the light hangs 2 m north of the post, the pool is centred a little farther on.
    const [t] = composeTile(tile, info, { lamps: decodeLamps(file([{ e: 161.25, n: 100, y: 10, az: 64 }])), near: null, city: null, far: null })
    let best = 0
    for (let i = 0; i < 128 * 128; i++) if (t![i * 4]! > t![best * 4]!) best = i
    expect((best % 128) * 2.5 + 1.25).toBeCloseTo(161.25, 1)
    expect(Math.abs(Math.floor(best / 128) * 2.5 + 1.25 - (102 + 0.25 * 8.3))).toBeLessThan(2.6)
    expect(t![3]).toBe(255) // open sky where nothing is known
    const peak = linear(t![best * 4]!) * 100
    expect(peak).toBeGreaterThan(12)
    expect(peak).toBeLessThan(24)
  })
  it('meets its neighbour without a seam and keeps the light in its smaller copies', () => {
    const lamps = decodeLamps(file([{ e: 320, n: 160, y: 10 }]))
    const a = composeTile(tile, info, { lamps, near: null, city: null, far: null })
    const b = composeTile({ ...tile, x: 1 }, info, { lamps, near: null, city: null, far: null })
    const row = 64 * 128
    // The last texel of one tile and the first of the next both agree with the formula.
    expect(linear(a[0]![(row + 127) * 4]!) * 100).toBeCloseTo(luxAt(cobra, info.cut, 5.4, 1.25, 318.75 - 322, 2.5), 0)
    expect(linear(b[0]![row * 4]!) * 100).toBeCloseTo(luxAt(cobra, info.cut, 5.4, 1.25, 321.25 - 322, 2.5), 0)
    expect(a.map((c) => Math.sqrt(c.length / 4))).toEqual([128, 64, 32, 16, 8, 4])
    const mean = (c: Uint8Array) => {
      let s = 0
      for (let i = 0; i < c.length; i += 4) s += linear(c[i]!)
      return s / (c.length / 4)
    }
    expect(mean(a[3]!) / mean(a[0]!)).toBeCloseTo(1, 1)
  })
  it('turns baked pictures the right way up and mixes the sky by season', () => {
    const px = 512
    const data = new Uint8Array(px * px * 5)
    // North-west corner of the picture: 200 in the street plane, sky 1 past buildings and 0 past crowns everywhere.
    data[0] = 200
    data.fill(255, px * px * 3, px * px * 4)
    const near: Planes = { px, data }
    const [t] = composeTile({ ...tile, x: 0, y: 3, through: 0.25 }, info, { lamps: null, near, city: null, far: null })
    expect(t![127 * 128 * 4]).toBe(200)
    expect(t![0]).toBe(0)
    expect(t![3]).toBe(64)
  })
})

describe('evenings with something on', () => {
  const at = (y: number, m: number, d: number, h: number, min = 0) => localParts(fromLocal(y, m, d, h, min))
  it('lights the ballpark on the evening the river crested in 2011, not when the team was away in 2021', () => {
    expect(floodlights(at(2011, 5, 10, 19, 12)).ballpark).toBe(1)
    expect(floodlights(at(2021, 5, 12, 20, 14)).ballpark).toBe(0)
    expect(floodlights(at(2003, 7, 22, 21, 50)).ballpark).toBe(0)
    expect(floodlights(at(2026, 12, 24, 20)).ballpark).toBe(0)
  })
  it('lights the stadium for the Liberty Bowl', () => {
    expect(floodlights(at(2027, 1, 2, 19)).stadium).toBe(1)
    expect(floodlights(at(2027, 1, 2, 23, 30)).stadium).toBe(0)
    expect(floodlights(at(2026, 12, 24, 20)).stadium).toBe(0)
  })
  it('hangs the holiday lights in winter only, South Main until midnight', () => {
    expect(strings(at(2026, 12, 24, 18)) & 1).toBe(1)
    expect(strings(at(2026, 12, 25, 0, 30)) & 1).toBe(0)
    expect(strings(at(2026, 7, 4, 21)) & 13).toBe(0)
    expect(strings(at(2011, 5, 10, 21))).toBe(0)
  })
})

describe('change to LED', () => {
  it('follows the reports of the utility', () => {
    expect(ledShare(Date.UTC(2011, 4, 10))).toBe(0)
    expect(ledShare(Date.UTC(2023, 9, 13))).toBeCloseTo(0.65, 2)
    expect(ledShare(Date.UTC(2026, 11, 24))).toBe(1)
  })
})

const published = 'public/data/light/lamps.bin'
describe.skipIf(!existsSync(published))('the published lamps', () => {
  it('stand where Memphis stands', () => {
    const z = gunzipSync(readFileSync(published))
    const lamps = decodeLamps(z.buffer.slice(z.byteOffset, z.byteOffset + z.byteLength) as ArrayBuffer)
    const light = JSON.parse(readFileSync('public/data/light/light.json', 'utf8')) as LightInfo
    expect(lamps.count).toBeGreaterThan(120000)
    const near = (e: number, n: number, r: number, name?: string) => {
      let c = 0
      for (let i = 0; i < lamps.count; i++) if (Math.hypot(lamps.e[i]! - e, lamps.n[i]! - n) < r && (!name || light.kinds[lamps.kind[i]!]!.name === name)) c++
      return c
    }
    expect(near(700, -590, 120, 'teardrop')).toBeGreaterThan(8) // Beale Street
    expect(near(-1500, 400, 300)).toBe(0) // the river
    expect(near(7300, -9000, 900, 'mast')).toBeGreaterThan(60) // the ramps of the airport
    for (let i = 0; i < lamps.count; i += 97) expect(lamps.y[i]).toBeGreaterThan(-25)
  })
})
