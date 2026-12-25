import { describe, expect, it, vi } from 'vitest'
import { gunzipSync } from 'node:zlib'
import { existsSync, readFileSync } from 'node:fs'
import { fromLocal, localParts } from '../src/core/time'
import { PerspectiveCamera, Vector3, type WebGLRenderer } from 'three'
import { G } from '../src/render/globals'
import { LightMap } from '../src/render/LightMap'
import type { LightWorkerRequest } from '../src/workers/light.worker'
import type { MeshData } from '../src/workers/meshes.decode'
import { floodlights, strings } from '../src/world/Festive'
import { LampPosts } from '../src/world/LampPosts'
import { LampField, streetStops } from '../src/world/StreetLights'
import type { Context, Frame } from '../src/world/World'
import { again, arrangeLamps, cameraShare, composeTile, decodeLamps, glassColour, GUARD, ledShare, LINEAR, luxAt, poolOf, poolRadius, type LampKind, type LightInfo, type Planes } from '../src/world/lights.decode'

const cobra: LampKind = { name: 'cobra', h: 8.3, arm: 2, spread: [2.1, 1.35, 0.85, 0.25, 2.6], klm: [5.8, 5.4], size: 0.17, own: 'city', map: 0, cd: [[0.2, 0.42, 0.1, 0.018], [0.22, 0.42, 0.03, 0.0015]] }
const info: LightInfo = { glow: [], full: [100, 250, 100], cut: 9, amber: [], kinds: [cobra], near: [], city: [] }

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

/** A grey picture with planes one below the other, and the first place of a row in one of them. */
const picture = (px: number, planes: number, grey = 0): Planes => ({ px, data: new Uint8Array((planes * (px + GUARD) - GUARD) * px).fill(grey) })
const row = (px: number, plane: number, y: number) => (plane * (px + GUARD) + y) * px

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

describe('downloads', () => {
  it('are tried three times before they are given up', async () => {
    let calls = 0
    const flaky = (good: number) => () => (++calls >= good ? Promise.resolve(calls) : Promise.reject(new Error('lost')))
    expect(await again(flaky(3), 1)).toBe(3)
    calls = 0
    await expect(again(flaky(4), 1)).rejects.toThrow('lost')
    expect(calls).toBe(3)
  })
})

describe('order of thinning', () => {
  it('sorts each cell, keeps every lamp and knows where the light hangs', () => {
    const lamps = decodeLamps(file(Array.from({ length: 300 }, (_, i) => ({ e: 10 + i * 4, n: 600 + (i % 7), y: 5 + (i % 3), az: 64 }))))
    const a = arrangeLamps(lamps, [cobra])
    for (let i = 1; i < 300; i++) expect(a.place[i]!).toBeGreaterThanOrEqual(a.place[i - 1]!)
    const east = Array.from({ length: 300 }, (_, i) => a.heads[i * 3]!).sort((p, q) => p - q)
    east.forEach((e, i) => expect(e).toBeCloseTo(10 + i * 4, 1))
    // The arms reach two metres north, and north is -z.
    expect(-a.heads[2]!).toBeGreaterThan(601.9)
    expect(a.heads[1]!).toBeGreaterThan(5 + 8.2)
    expect(a.boxes[0]!).toBeCloseTo(10, 1)
    expect(a.boxes[3]!).toBeCloseTo(10 + 299 * 4, 1)
  })
})

describe('lamps in view', () => {
  const lamps = decodeLamps(file(Array.from({ length: 4000 }, (_, i) => ({ e: 10 + (i % 80) * 15, n: 10 + Math.floor(i / 80) * 24, y: 5 }))))
  const from = (e: number, up: number, n: number) => {
    const camera = new PerspectiveCamera(50, 1.6, 0.5, 60000)
    camera.position.set(e, up, -n)
    camera.lookAt(640, 0, -640)
    camera.updateMatrixWorld()
    return { camera } as unknown as Frame
  }
  it('are all drawn while there is room for them', () => {
    const field = new LampField(lamps, arrangeLamps(lamps, [cobra]), [cobra], 5000)
    field.select(from(640, 700, -900), 0)
    field.ease(0, true)
    expect(field.drawn).toBe(4000)
    expect(field.reach.x).toBe(field.want)
  })
  it('thin out evenly and without a jump once there are too many', () => {
    const field = new LampField(lamps, arrangeLamps(lamps, [cobra]), [cobra], 1000)
    let last = 0
    for (let k = 0; k < 30; k++) {
      field.select(from(640, 1500 + k * 95, -3000 - k * 95), 0)
      field.ease(0, true)
      expect(field.drawn).toBeLessThanOrEqual(1000)
      expect(field.drawn).toBeGreaterThan(960)
      if (last) expect(Math.abs(field.reach.x / last - 1)).toBeLessThan(0.06)
      last = field.reach.x
    }
  })
  it('fade while the camera flies, and none is wanted that the buffer does not hold', () => {
    const all = arrangeLamps(lamps, [cobra])
    const field = new LampField(lamps, all, [cobra], 1000)
    field.select(from(640, 1500, -3000), 0)
    field.ease(0, true)
    let last = field.reach.x
    for (let k = 0; k < 150; k++) {
      const [up, n] = [1500 - k * 5, -3000 + k * 12]
      field.select(from(640, up, n), 0)
      field.ease(1 / 30, false)
      expect(Math.abs(field.reach.x / last - 1)).toBeLessThan(0.05)
      last = field.reach.x
      const shown = (e: number, h: number, m: number, place: number) => place < (field.reach.x * field.reach.x) / ((e - 640) ** 2 + (h - up) ** 2 + (m + n) ** 2)
      let wanted = 0
      for (let i = 0; i < lamps.count; i++) if (shown(all.heads[i * 3]!, all.heads[i * 3 + 1]!, all.heads[i * 3 + 2]!, all.place[i]!)) wanted++
      expect(wanted).toBeLessThanOrEqual(field.drawn)
    }
  })
  it('are none behind the camera', () => {
    const field = new LampField(lamps, arrangeLamps(lamps, [cobra]), [cobra], 5000)
    const f = from(640, 300, -2500)
    f.camera.rotateY(Math.PI)
    f.camera.updateMatrixWorld()
    field.select(f, 0)
    expect(field.drawn).toBe(0)
  })
})

describe('lamp posts', () => {
  const ctx = { quality: { highShadows: false } } as unknown as Context
  // Forty lamps in a row towards the east, one every 32 metres.
  const lamps = decodeLamps(file(Array.from({ length: 40 }, (_, i) => ({ e: i * 32, n: 640, y: 10 }))))
  const corner = [new Uint16Array(12), new Int8Array(12), new Uint8Array(12), new Uint8Array(12)] as const
  const post = { name: 'cobra', origin: [0, 0, 0], scale: 0.01, position: corner[0], normal: corner[1], color: corner[2], glow: corner[3], uv: new Uint16Array(6), index: new Uint16Array([0, 1, 2]), glazing: new Float32Array(0), sphere: [0, 0, 0, 1] } satisfies MeshData
  const o = { reach: 100, stride: 5, step: 0.01, corners: 60, tall: false }
  const sets = (corners: number) => {
    const near = new LampPosts(ctx, new Map([['cobra', post]]), lamps, [cobra], { ...o, corners })
    return [near, new LampPosts(ctx, new Map([['cobra', post]]), lamps, [cobra], { ...o, step: 0.05, beyond: near })] as const
  }
  const at = new Vector3(0, 10, -640)
  const east = new Vector3(1, 0, 0)
  /** East of the posts of a set, metres. */
  const places = (p: LampPosts) => {
    const a = p.mesh.geometry.getAttribute('aPos')
    return Array.from({ length: p.count }, (_, i) => Math.round(p.mesh.position.x + (a.getX(i * 3) - 32767) * p.o.step))
  }

  it('stand around the camera, and go on in the picture behind a long lens', () => {
    const [near, far] = sets(60)
    for (const p of [near, far]) p.update(at, east, 0.8, 0.8)
    expect([places(near), far.mesh.visible]).toEqual([[0, 32, 64, 96], false])
    for (const p of [near, far]) p.update(at, east, 5, 0.2)
    expect(places(near)).toEqual([0, 32, 64, 96])
    expect(places(far)).toEqual(Array.from({ length: 12 }, (_, i) => 128 + i * 32))
    // Looking the other way there is nothing, and back at the usual lens they are gone.
    for (const p of [near, far]) p.update(at, new Vector3(-1, 0, 0), 5, 0.2)
    expect(far.count).toBe(0)
    for (const p of [near, far]) p.update(at, east, 1, 0.8)
    expect([near.count, far.mesh.visible]).toEqual([4, false])
  })
  it('leave none out where the nearer set has no more room', () => {
    const [near, far] = sets(9)
    for (const p of [near, far]) p.update(at, east, 3, 0.3)
    expect([...places(near), ...places(far)]).toEqual(Array.from({ length: 10 }, (_, i) => i * 32))
  })
  it('have no light in the glass of a lamp that does not burn', () => {
    const lit = { ...post, glow: new Uint8Array(12).fill(100) }
    const p = new LampPosts(ctx, new Map([['cobra', lit]]), lamps, [cobra], { ...o, corners: 60 })
    const glass = () => Array.from({ length: p.count }, (_, i) => p.mesh.geometry.getAttribute('aGlow').getX(i * 3) > 0)
    p.update(at, east, 0.8, 0.8)
    expect(glass()).toEqual([true, true, true, true])
    p.burn.dead = [...lamps.luck.subarray(0, 4)].sort((a, b) => a - b)[1]! + 1e-6
    p.update(at, east, 0.8, 0.8)
    expect(glass()).toEqual(places(p).map((e) => lamps.luck[e / 32]! >= p.burn.dead))
    expect(glass().filter((g) => !g)).toHaveLength(2)
  })
  it('burn in the colour of their lamps by night, and show clear glass by day', () => {
    const lit = { ...post, glow: new Uint8Array(12).fill(100), color: new Uint8Array(12).fill(200) }
    const p = new LampPosts(ctx, new Map([['cobra', lit]]), lamps, [cobra], { ...o, corners: 60 })
    const glass = () => {
      p.update(at, east, 0.8, 0.8)
      const c = p.mesh.geometry.getAttribute('aCol').array
      return Array.from(c.slice(0, 4), Number)
    }
    expect(glass()).toEqual([200, 200, 200, 200])
    Object.assign(p.burn, { night: true, led: 0 })
    expect(glass()).toEqual([255, 173, 70, 200])
    p.burn.led = 1
    expect(glass()).toEqual([255, 239, 208, 200])
  })
  it('have the same colour near by as the points of light far away', () => {
    const lot = { own: 'private', map: 1 } as const
    const colours = (old: number) => Array.from({ length: 4000 }, (_, i) => glassColour(lot, -9000 + (i % 80) * 137, 7000 - Math.floor(i / 80) * 211, false, 0, 1, old))
    const sodium = colours(1).filter(([r, , b]) => r > 4 * b).length / 4000
    expect(sodium).toBeGreaterThan(0.3)
    expect(sodium).toBeLessThan(0.7)
    // All ramps of the airport have new lamps, and beside some interstates the old ones burn on.
    expect(glassColour(lot, 7900, -9500, false, 0, 1, 0.99)[2]).toBeGreaterThan(0.8)
    const street = { own: 'city', map: 0 } as const
    expect(glassColour(street, 7000, -7580, true, 0, 1, 0)).toEqual(glassColour(street, 7000, -7580, false, 0, 0, 0))
    // The shaders have the same numbers.
    const glsl = readFileSync('src/render/chunks/mad_lightmap.glsl', 'utf8') + readFileSync('src/render/shaders/lamp.vert.glsl', 'utf8')
    for (const text of ['vnoise(en / 260.0 + 71.3)', 'vnoise(en / 170.0 + 13.1)', 'vec3(1.95, 0.82, 0.12), vec3(1.14, 0.98, 0.72)', 'vec3(1.06, 0.99, 0.86), vec3(0.96, 1.0, 1.12)', 'vec3(1.95, 0.82, 0.12), vec3(0.93, 1.04, 0.92)', '0.66 * sqrt(old), 1.0 - 0.66 * sqrt(1.0 - old)', '(w.x + 14000.0) / 36000.0']) expect(glsl).toContain(text)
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
    const near = picture(512, 5)
    // North-west corner of the picture: 200 in the street plane, sky 1 past buildings and 0 past crowns everywhere.
    near.data[0] = 200
    near.data.fill(255, row(512, 3, 0), row(512, 3, 512))
    // What lies between the planes belongs to none of them.
    for (let k = 0; k < 4; k++) near.data.fill(255, row(512, k, 512), row(512, k + 1, 0))
    const [t] = composeTile({ ...tile, x: 0, y: 3, through: 0.25 }, info, { lamps: null, near, city: null, far: null })
    expect(t![127 * 128 * 4]).toBe(200)
    expect(t![0]).toBe(0)
    expect(t![3]).toBe(64)
  })
  it('gives woods without a picture of their own the shade they have from afar', () => {
    const far = picture(1024, 5, 255)
    // A wood of one square mile less a little, north-west of the origin: a fifth of the sky under its leaves.
    for (let y = 448; y < 480; y++) far.data.fill(51, row(1024, 4, y) + 384, row(1024, 4, y) + 416)
    for (const [level, x, y, c] of [[1, -4, 1, 102], [0, -14, 6, 102], [1, -4, 2, 255], [1, -5, 1, 255], [1, 60, 0, 255]] as const) {
      const [t] = composeTile({ ...tile, level, x, y, through: 0.25 }, info, { lamps: null, near: null, city: null, far })
      const middle = (tile.px / 2) * (tile.px + 1) * 4
      expect(Math.abs(t![middle + 3]! - c)).toBeLessThan(2)
      expect([...t!.subarray(middle, middle + 3)]).toEqual([0, 0, 0])
    }
  })
})

describe('lamps that are out of order', () => {
  it('leave their place dark in the baked pictures too', () => {
    const lamps = decodeLamps(file([{ e: 100, n: 160, y: 10 }, { e: 220, n: 160, y: 10 }]))
    // Tile (0,0) of the picture is its south-west quarter of quarters: rows are stored from the north.
    const near = picture(512, 5, 90)
    const dark = (Math.min(lamps.luck[0]!, lamps.luck[1]!) + Math.max(lamps.luck[0]!, lamps.luck[1]!)) / 2
    const first = lamps.luck[0]! < dark ? [100, 220] : [220, 100]
    const [t] = composeTile({ ...tile, dead: dark }, info, { lamps, near, city: null, far: null })
    const at = (e: number) => t![(64 * 128 + Math.floor((e + 2) / 2.5)) * 4]!
    expect(at(first[0]!)).toBe(0)
    expect(at(first[1]!)).toBe(90)
  })
})

describe('lamps that stayed sodium', () => {
  it('join the warm channel once the others have changed, next to the shops', () => {
    const raw = file([{ e: 100, n: 160, y: 10 }])
    new Uint8Array(raw)[20 + 9] = 32 + 4
    const lamps = decodeLamps(raw)
    const city = picture(512, 3, 90)
    const [today] = composeTile(tile, info, { lamps, near: null, city, far: null })
    const at = (t: Uint8Array | undefined, e: number, k: number) => t![(64 * 128 + Math.floor(e / 2.5)) * 4 + k]!
    expect(at(today, 300, 2)).toBe(90)
    expect(at(today, 103, 2)).toBeGreaterThan(100)
    expect(at(today, 103, 0)).toBe(0)
    // In the years of sodium it is a street lamp like all others.
    const [before] = composeTile({ ...tile, led: 0 }, info, { lamps, near: null, city, far: null })
    expect(at(before, 103, 0)).toBeGreaterThan(90)
    expect(at(before, 103, 2)).toBe(90)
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

describe('light metered in a street', () => {
  it('can be read from the copy of a tile with 20 m per texel', () => {
    const lamps = decodeLamps(file([{ e: 100, n: 160, y: 10, az: 64 }, { e: 130, n: 160, y: 10, az: 64 }]))
    for (const px of [128, 64]) {
      const copies = composeTile({ level: 0, x: 0, y: 0, px, through: 1, led: 1, dead: 0, game: 0 }, info, { lamps, near: null, city: null, far: null })
      const mean = (c: Uint8Array) => c.reduce((a, v, i) => a + (i % 4 ? 0 : LINEAR[v]! * info.full[0]), 0) / (c.length / 4)
      const coarse = copies[Math.log2(px / 16)]!
      expect(coarse.length).toBe(16 * 16 * 4)
      expect(mean(coarse)).toBeCloseTo((2 * 5400) / 320 ** 2, 2)
    }
  })
  it('sets the exposure by what burns there while other districts have no power', () => {
    // An ordinary night, and a street with four times the usual light
    expect(streetStops(1, 1, 1)).toBeCloseTo(0, 9)
    expect(streetStops(0.5, 1, 1)).toBeCloseTo(1, 9)
    // 22 July 2003: seven lamps in ten are out, and the picture as a whole is exposed for the dark. From the air that is right.
    expect(streetStops(1, 0.3, 0.3)).toBeCloseTo(0, 9)
    // In a street that has power again it would burn out, in one without there is only the moon.
    expect(streetStops(1, 1, 0.3)).toBeCloseTo(Math.log2(0.00065 / 0.000237), 9)
    expect(streetStops(0.5, 1, 0.3)).toBeGreaterThan(streetStops(1, 1, 0.3))
    expect(streetStops(1, 0, 0.3)).toBeGreaterThan(-1.2)
    expect(streetStops(1, 0, 0.3)).toBeLessThan(-0.8)
    expect(streetStops(1.7, 0, 0.3)).toBe(streetStops(1, 0, 0.3))
  })
})

describe('the squares of the light map', () => {
  /** A map without a graphics card and with a worker that paints every tile of the fine square in a shade of its own. */
  function rig() {
    const asked: { level: number; x: number; y: number }[] = []
    const drawn: { level: number; x: number; y: number }[] = []
    class Painter {
      onmessage: ((e: { data: unknown }) => void) | null = null
      postMessage(m: LightWorkerRequest) {
        if (m.kind !== 'tile') return
        const { level, x, y, px } = m.tile
        asked.push({ level, x, y })
        const copies = [px, px / 2, px / 4, px / 8, px / 16].map((s) => new Uint8Array(s * s * 4).fill(shade(x, y)))
        queueMicrotask(() => this.onmessage?.({ data: { kind: 'tile', id: m.id, copies } }))
      }
    }
    vi.stubGlobal('Worker', Painter)
    const gl = { createTexture: () => ({}), getExtension: () => null, texStorage3D() {}, texParameteri() {}, pixelStorei() {}, texSubImage3D: (_t: number, copy: number, x: number, y: number, layer: number, w: number) => copy === 0 && drawn.push({ level: layer, x: x / w, y: y / w }) }
    const depth = { setReversed() {}, setClear() {} }
    const renderer = { getContext: () => gl, resetState() {}, capabilities: {}, state: { activeTexture() {}, bindTexture() {}, buffers: { depth } } } as unknown as WebGLRenderer
    const map = new LightMap(renderer, '', info, 64)
    const state = { through: 0.5, led: 1, dead: 0, game: 0 }
    const go = async (e: number, n: number, change = {}) => {
      for (let i = 0; i < 70; i++) {
        map.update({ e, n }, { e, n }, { ...state, ...change }, 0.1, false)
        await Promise.resolve()
      }
    }
    return { map, go, asked, drawn }
  }
  const shade = (x: number, y: number) => 40 + ((x * 7 + y * 13) & 63)

  it('fill up around the camera and ask only for what is new when it moves', async () => {
    const { map, go, asked, drawn } = rig()
    await go(160, 160)
    expect(map.settled).toBe(true)
    expect(asked).toHaveLength(49 + 64 + 64)
    expect(drawn).toHaveLength(asked.length)
    expect(G.uLightRect.value.toArray()).toEqual([160, 160, 3.35 * 320, 1])
    expect(G.uLightFarRect.value.w).toBe(3)
    asked.length = 0
    await go(170, 165)
    expect(asked).toHaveLength(0)
    await go(480, 160)
    expect(asked.filter((t) => t.level === 0).map((t) => t.x)).toEqual(Array(7).fill(4))
    vi.unstubAllGlobals()
  })
  it('hold the light of the right place, also west and south of the origin', async () => {
    const { map, go } = rig()
    for (const [e, n] of [[100, 40], [-1300, 900], [-9000, -7700], [4000, 100]] as const) {
      await go(e, n)
      for (const [de, dn] of [[0, 0], [700, -640], [-900, 333], [-20, 960]] as const) {
        const [x, y] = [Math.floor((e + de) / 320), Math.floor((n + dn) / 320)]
        expect(map.luxAt(e + de, n + dn)!.lamps).toBeCloseTo(LINEAR[shade(x, y)]! * 350, 3)
      }
      expect(map.luxAt(e + 2600, n)).toBeNull()
    }
    vi.unstubAllGlobals()
  })
  it('are painted again when the lamps of the city change', async () => {
    const { go, asked } = rig()
    await go(160, 160)
    asked.length = 0
    await go(160, 160, { led: 0 })
    expect(asked).toHaveLength(49 + 64 + 64)
    // How many private lamps have changed only tints their light, which is up to the shaders.
    asked.length = 0
    await go(160, 160, { led: 0, old: 0.5 })
    expect(asked).toHaveLength(0)
    expect(G.uLightFarRect.value.w).toBeCloseTo(3.2, 6)
    vi.unstubAllGlobals()
  })
})

const published = 'public/data/light/lamps.bin'
describe.skipIf(!existsSync(published))('the published lamps', () => {
  it('shine here as they do in the pipeline', () => {
    const light = JSON.parse(readFileSync('public/data/light/light.json', 'utf8')) as LightInfo
    // Kind, thousands of lumens, metres along and towards the street, blur, lux: printed by lux() in pipeline/lightmap.py.
    const same: [string, number, number, number, number, number][] = [
      ['cobra', 5.4, 0, 0, 0, 14.792],
      ['cobra', 5.4, 11.5, 3.25, 0, 7.0069],
      ['cobra', 5.4, -7, -6, 2.5, 1.7847],
      ['arterial', 14.5, 18, 9, 0, 5.797],
      ['highmast', 340, -40, 22, 10, 14.7768],
      ['acorn', 3.2, 3, -4, 2.5, 9.1812],
      ['shoebox', 27, 9, 14, 0, 7.813],
      ['wallpack', 5, 2, 7, 2.5, 17.084],
      ['teardrop', 7.5, 1, 1, 0, 24.7774],
      ['stadium', 3400, 20, 60, 10, 418.904],
    ]
    for (const [name, klm, u, v, blur, lux] of same) expect(luxAt(light.kinds.find((k) => k.name === name)!, light.cut, klm, u, v, blur)).toBeCloseTo(lux, 2)
  })
  it('have their wide pools drawn far away where they are floodlights, and only there', () => {
    const light = JSON.parse(readFileSync('public/data/light/light.json', 'utf8')) as LightInfo
    expect(light.kinds.filter((k) => poolRadius(k) > 0).map((k) => k.name)).toEqual(['highmast', 'mast', 'tower', 'stadium', 'billboard', 'yardmast'])
    // Half the light of a mast in a yard of the railway falls within its height.
    const mast = light.kinds.find((k) => k.name === 'yardmast')!
    expect(poolRadius(mast)).toBeCloseTo(2 * mast.h, 6)
    // The pipeline leaves the same lamps out of the coarse map.
    expect(readFileSync('pipeline/lightmap.py', 'utf8')).toContain('WIDE = np.array([k["size"] > 0.5 for k in KINDS])')
  })
  it('are amber beside the same interstates for the shaders and for the pipeline', () => {
    const light = JSON.parse(readFileSync('public/data/light/light.json', 'utf8')) as LightInfo
    const glsl = readFileSync('src/render/chunks/mad_lightmap.glsl', 'utf8')
    const lines = [...glsl.matchAll(/beside\(en, vec4\(([^)]*)\)\)/g)].map((m) => m[1]!.split(',').map(Number))
    expect(lines.length).toBeGreaterThan(4)
    expect(lines).toEqual(light.amber)
  })
  it('come with pictures of the size their reader expects', () => {
    const light = JSON.parse(readFileSync('public/data/light/light.json', 'utf8')) as LightInfo
    const files = [...light.near.map((t) => [`near/${t.join('_')}`, 512, 5] as const), ...light.city.map((t) => [`city/${t.join('_')}`, 512, 3] as const), ['far', 1024, 5] as const]
    expect(files.length).toBeGreaterThan(50)
    for (const [name, px, planes] of files) {
      // A plain WebP says how wide and how high it is after its start code.
      const b = readFileSync(`public/data/light/${name}.webp`)
      expect(b.toString('latin1', 8, 16)).toBe('WEBPVP8 ')
      expect([b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff], name).toEqual([px, planes * (px + GUARD) - GUARD])
    }
  })
  it('carry the camera boxes of the police since 2010, each on the post of a lamp', () => {
    expect(cameraShare(Date.UTC(2003, 6, 22))).toBe(0)
    expect(cameraShare(Date.UTC(2011, 4, 10))).toBeCloseTo(0.12, 1)
    expect(cameraShare(Date.UTC(2026, 11, 24))).toBe(1)
    const z = gunzipSync(readFileSync(published))
    const lamps = decodeLamps(z.buffer.slice(z.byteOffset, z.byteOffset + z.byteLength) as ArrayBuffer)
    const box = (JSON.parse(readFileSync('public/data/light/light.json', 'utf8')) as LightInfo).kinds.findIndex((k) => k.own === 'police')
    let boxes = 0
    for (const c of lamps.cells) {
      for (let i = c.start; i < c.start + c.count; i++) {
        if (lamps.kind[i] !== box) continue
        boxes++
        let post = false
        for (let j = c.start; j < c.start + c.count; j++) post ||= lamps.kind[j]! < 2 && Math.hypot(lamps.e[j]! - lamps.e[i]!, lamps.n[j]! - lamps.n[i]!) < 0.1
        expect(post).toBe(true)
      }
    }
    expect(boxes).toBe(700)
  })
  it('stand in pairs back to back on Riverside Drive, and on high masts in the yards of the railways', () => {
    const z = gunzipSync(readFileSync(published))
    const lamps = decodeLamps(z.buffer.slice(z.byteOffset, z.byteOffset + z.byteLength) as ArrayBuffer)
    const names = (JSON.parse(readFileSync('public/data/light/light.json', 'utf8')) as LightInfo).kinds.map((k) => k.name)
    const all = Array.from({ length: lamps.count }, (_, i) => i)
    const twins = all.filter((i) => names[lamps.kind[i]!] === 'twin')
    expect(twins.length).toBeGreaterThan(100)
    for (const i of twins) {
      // The other lamp of the post looks the other way: half a turn is 128 of 256.
      const other = twins.filter((j) => j !== i && Math.hypot(lamps.e[j]! - lamps.e[i]!, lamps.n[j]! - lamps.n[i]!) < 0.2)
      expect(other).toHaveLength(1)
      expect(Math.abs(Math.abs(lamps.az[other[0]!]! - lamps.az[i]!) - 128)).toBeLessThan(2)
    }
    // The light towers of Tennessee Yard, as the laser of 2017 saw them.
    const yard = all.filter((i) => names[lamps.kind[i]!] === 'yardmast' && Math.hypot(lamps.e[i]! - 14700, lamps.n[i]! + 12800) < 900)
    expect(yard.length).toBeGreaterThan(15)
  })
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
