import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { describe, expect, it } from 'vitest'
import { crowd, HOUSES, indoors, open, signed } from '../src/city/beale'
import { fromLocal } from '../src/core/time'
import { decodeNeon } from '../src/world/neon.decode'
import { Panes } from '../src/world/neon.panes'

const at = (month: number, day: number, hour: number, minute = 0, year = 2026) => fromLocal(year, month, day, hour, minute)
const openAt = (ms: number) => Object.keys(HOUSES).filter((id) => open(id, ms) && HOUSES[id as keyof typeof HOUSES].trade !== 'always')

describe('Beale Street hours', () => {
  it('follows the printed hours across midnight', () => {
    // Friday 11 December 2026: open till five on Saturday morning
    expect(open('alfreds', at(12, 12, 4, 30))).toBe(true)
    expect(open('alfreds', at(12, 12, 5, 0))).toBe(false)
    // The night from Monday to Tuesday ends at three
    expect(open('alfreds', at(12, 8, 2, 59))).toBe(true)
    expect(open('alfreds', at(12, 8, 3, 0))).toBe(false)
    expect(open('dyers', at(12, 13, 1, 30))).toBe(true)
    expect(open('dyers', at(12, 14, 1, 30))).toBe(false)
  })

  it('keeps weekly days off', () => {
    expect(open('the-pig', at(12, 7, 13))).toBe(false)
    expect(open('the-pig', at(12, 9, 13))).toBe(true)
    expect(open('walking-pants', at(12, 8, 13))).toBe(false)
    expect(open('club-152', at(12, 12, 23))).toBe(false)
    expect(signed('club-152', at(12, 12, 23))).toBe(false)
  })

  it('empties through the night', () => {
    const seven = openAt(at(12, 12, 19)).length
    const one = openAt(at(12, 13, 1)).length
    const four = openAt(at(12, 13, 4)).length
    expect(seven).toBeGreaterThan(one)
    expect(one).toBeGreaterThan(four)
    expect(openAt(at(12, 13, 4))).toEqual(['club-handy', 'alfreds'])
    expect(openAt(at(12, 13, 6))).toEqual([])
  })

  it('closes early on Christmas Eve but leaves the signs on', () => {
    expect(open('bb-kings', at(12, 24, 20))).toBe(false)
    expect(open('bb-kings', at(12, 25, 16, 30))).toBe(true)
    expect(open('a-schwab', at(12, 24, 16, 30))).toBe(false)
    expect(signed('bb-kings', at(12, 24, 21))).toBe(true)
    expect(signed('bb-kings', at(12, 24, 23, 30))).toBe(false)
  })

  it('lets the signs of closed shops burn until the street goes home', () => {
    expect(open('memphis-music', at(12, 26, 23))).toBe(false)
    expect(signed('memphis-music', at(12, 26, 23))).toBe(true)
    expect(signed('memphis-music', at(12, 27, 2, 30))).toBe(true)
    expect(signed('memphis-music', at(12, 27, 3, 30))).toBe(false)
    expect(signed('memphis-music', at(12, 29, 0, 30))).toBe(false)
  })

  it('dims the rooms when the guests have left, but not to nothing', () => {
    expect(indoors('memphis-music', at(12, 26, 19))).toBe(1)
    const shop = indoors('memphis-music', at(12, 26, 23))
    const bar = indoors('bb-kings', at(12, 27, 4))
    expect(shop).toBeGreaterThan(bar)
    expect(bar).toBeGreaterThan(0)
    expect(indoors('club-152', at(12, 26, 23))).toBe(0)
  })

  it('does not know places it was never told about', () => {
    expect(open('nowhere', at(12, 12, 20))).toBe(false)
    expect(signed('nowhere', at(12, 12, 20))).toBe(false)
    expect(indoors('nowhere', at(12, 12, 20))).toBe(0)
  })
})

describe('Beale Street crowd', () => {
  const saturday = at(7, 18, 23, 15)
  it('stays between nobody and a festival night, without jumps', () => {
    let last = crowd(at(7, 13, 0))
    for (let ms = at(7, 13, 0); ms < at(7, 20, 0); ms += 300000) {
      const v = crowd(ms)
      expect(v).toBeGreaterThanOrEqual(0)
      expect(v).toBeLessThanOrEqual(1)
      expect(Math.abs(v - last)).toBeLessThan(0.07)
      last = v
    }
  })
  it('is fuller at weekends, in summer, and when the arena empties', () => {
    expect(crowd(saturday)).toBeGreaterThan(2 * crowd(at(7, 13, 23, 15)))
    expect(crowd(saturday)).toBeGreaterThan(crowd(at(1, 16, 23, 15)))
    // A Wednesday without a game, one with the lever pulled, and one from the published schedule
    const quiet = at(12, 9, 22)
    expect(crowd(quiet, { event: 'grizzlies', weather: 'fair' })).toBeGreaterThan(crowd(quiet) + 0.2)
    expect(crowd(at(12, 16, 22))).toBeGreaterThan(crowd(quiet) + 0.2)
    expect(crowd(at(12, 16, 18, 15))).toBeGreaterThan(crowd(at(12, 9, 18, 15)) + 0.1)
    expect(crowd(at(12, 31, 23, 55), { event: 'newyear', weather: 'fair' })).toBeGreaterThan(0.95)
    expect(crowd(saturday, { event: 'none', weather: 'storm' })).toBeLessThan(0.3)
  })
  it('gives the same answer however time was reached', () => {
    const v = crowd(saturday)
    crowd(at(1, 1, 5))
    expect(crowd(saturday)).toBe(v)
  })
})

describe('The signs of Beale Street', () => {
  const plain = gunzipSync(readFileSync('public/data/models/beale.neon.bin'))
  const { head, from, to, kind, vertices, index } = decodeNeon(plain.buffer.slice(plain.byteOffset, plain.byteOffset + plain.byteLength) as ArrayBuffer)

  it('hangs every switch that follows opening hours on a house that has them', () => {
    const lost = head.signs.filter((s) => (s.mode === 'open' || s.mode === 'room') && !(s.place in HOUSES)).map((s) => `${s.id}: ${s.place}`)
    expect(lost).toEqual([])
    expect(head.signs.length).toBeLessThan(256)
  })

  it('refers only to signs, gases, programs and vertices that exist', () => {
    expect(head.coarse).toBeLessThan(head.pieces)
    expect(head.pictures % 3).toBe(0)
    const wrong = []
    for (let i = 0; i < head.pieces; i++) if (kind[i * 4]! >= head.signs.length || kind[i * 4 + 1]! >= head.gas.length || kind[i * 4 + 2]! > 9) wrong.push(i)
    expect(wrong).toEqual([])
    expect(index.reduce((a, b) => Math.max(a, b), 0)).toBe(head.vertices - 1)
    expect(vertices.byteLength).toBe(head.vertices * 56)
  })

  it('keeps the glass of a sign within its reach, and the street within the street', () => {
    let worst = 0
    for (let i = 0; i < head.pieces; i++) {
      const s = head.signs[kind[i * 4]!]!
      worst = Math.max(worst, Math.hypot(from[i * 4]!, from[i * 4 + 1]!, from[i * 4 + 2]!) / 1000 - s.radius, Math.hypot(to[i * 4]!, to[i * 4 + 1]!, to[i * 4 + 2]!) / 1000 - s.radius)
      if (to[i * 4 + 3]! < 300) throw new Error(`piece ${i} is ${to[i * 4 + 3]! / 100} mm thick`)
    }
    expect(worst).toBeLessThan(0.6)
    const f = new Float32Array(vertices)
    for (let i = 0; i < head.vertices; i++) if (!(Math.abs(f[i * 14]!) < 350 && Math.abs(f[i * 14 + 1]!) < 30 && Math.abs(f[i * 14 + 2]!) < 130)) throw new Error(`vertex ${i} lies outside the street`)
  })

  it('shows in a window only what a mirror in its place would show', () => {
    const panes = new Panes({ head, vertices })
    const eye = [676, 20.5, 588] as const
    panes.update(...eye, () => 1)
    const seen = panes.seen.image.data as Float32Array
    const rows = panes.pictures.image.data as Float32Array
    const f = new Float32Array(vertices)
    const n = new Int8Array(vertices)
    let found = 0
    for (let v = 0; v < head.vertices; v++) {
      if (n[v * 56 + 52] !== 3 || (v > 0 && n[v * 56 - 4] === 3 && panes.pane[v] === panes.pane[v - 1])) continue
      const at = (i: number) => [0, 1, 2].map((k) => f[(v + i) * 14 + k]! + head.origin[k]!) as [number, number, number]
      const [a, b, c] = [at(0), at(1), at(3)]
      const normal = [0, 1, 2].map((k) => panes.normal[v * 4 + k]! / 32767)
      expect(Math.hypot(...normal)).toBeCloseTo(1, 3)
      expect(normal.reduce((s, x, k) => s + (x * n[v * 56 + 48 + k]!) / 127, 0)).toBeGreaterThan(0.98)
      const side = (p: readonly number[]) => p.reduce((s, x, k) => s + (x - a[k]!) * normal[k]!, 0)
      for (let k = 0; k < 4; k++) {
        const i = seen[panes.pane[v]! * 4 + k]!
        if (i < 0) continue
        found++
        const row = (t: number, j: number) => rows[i * 16 + t * 4 + j]!
        const middle = [0, 1, 2].map((j) => row(0, j) + (row(1, j) + row(2, j)) / 2)
        const radius = Math.hypot(...[0, 1, 2].map((j) => row(1, j) + row(2, j))) / 2
        // The picture behind the glass, and the point where the line from the eye to it goes through.
        const behind = middle.map((x, j) => x - 2 * side(middle) * normal[j]!)
        const t = side(eye) / (side(eye) - side(behind))
        const hit = eye.map((x, j) => x + (behind[j]! - x) * t)
        const along = hit.reduce((s, x, j) => s + (x - a[j]!) * (b[j]! - a[j]!), 0) / Math.hypot(...b.map((x, j) => x - a[j]!))
        const slack = radius * t + 0.1
        expect(side(middle)).toBeGreaterThan(0)
        expect(along).toBeGreaterThan(-slack)
        expect(along).toBeLessThan(Math.hypot(...b.map((x, j) => x - a[j]!)) + slack)
        expect(hit[1]).toBeGreaterThan(a[1] - slack)
        expect(hit[1]).toBeLessThan(c[1] + slack)
      }
    }
    expect(found).toBeGreaterThan(40)
    // Nothing is mirrored where no sign burns
    panes.update(...eye, () => 0)
    expect(Math.max(...seen)).toBe(-1)
  })
})
