/** Every place where a car can stand: downtown as mapped and measured, elsewhere along the aisles of the car parks. */
import type { Columns, Parking } from '../city/network'
import { hash01, hash32 } from '../core/random'
import { deckStalls } from '../world/air/lot'

/** Who parks there. The numbers are those of public/data/traffic/lots.bin. */
export const USES = ['office', 'home', 'visit', 'medical', 'shop', 'hotel', 'arena', 'hub', 'church', 'school', 'works'] as const
export type Use = (typeof USES)[number]

export interface Stalls {
  count: number
  /**
   * Four numbers for each stall: east, up, minus north, and one that holds the heading (10 bits), the slope along it (5, in
   * hundredths, 16 is level), how many stalls of the same car park are nearer to the door (5) and who parks there (4). It is
   * negative at a kerb, where every car looks the way the street goes.
   */
  data: Float32Array
  /** A number for each stall that depends on its place alone. */
  hash: Uint32Array
  /** Stalls that lie together: first and number, middle and radius. */
  cells: Int32Array
  spheres: Float32Array
  /** Cells that lie together, in the same way. */
  blocks: Int32Array
  around: Float32Array
}

/** Texels in a row of the texture with the stalls. */
export const STALL_WIDTH = 1024
/** Metres of a square whose stalls are looked at together, and how many of them lie side by side in a block. */
const SQUARE = 128
const SIDE = 8

const bits = new Float32Array(1)
const word = new Uint32Array(bits.buffer)
const raw = (v: number): number => {
  bits[0] = v
  return word[0]!
}

/** The hash of a stall: from the bits of its two coordinates, so that the shader can do the same. */
export const stallHash = (x: number, z: number): number => hash32(raw(x) ^ Math.imul(raw(z), 73856093))

const code = (heading: number, slope: number, far: number, use: number): number => {
  const h = Math.round((heading / (2 * Math.PI)) * 1024) & 1023
  const s = Math.max(0, Math.min(31, Math.round(slope * 100) + 16))
  const f = Math.max(0, Math.min(31, Math.floor(far * 32)))
  return h | (s << 10) | (f << 15) | (use << 20)
}

export const headingOf = (c: number): number => ((Math.abs(c) & 1023) / 1024) * 2 * Math.PI
export const slopeOf = (c: number): number => (((Math.abs(c) >>> 10) & 31) - 16) / 100
export const farOf = (c: number): number => (((Math.abs(c) >>> 15) & 31) + 0.5) / 32
export const useOf = (c: number): number => Math.abs(c) >>> 20
export const atKerb = (c: number): boolean => c < 0

/** Outside downtown, where nobody has surveyed the car parks (DOWNTOWN in pipeline/traffic_lots.py). */
export const wide = (x: number, z: number): boolean => x < -3480 || x > 2980 || z < -3480 || z > 4480

/** Who parks at a kerb or in a car park downtown, by quarter. */
export function quarter(x: number, z: number): number {
  const n = -z
  const near = (e: number, k: number, r: number): boolean => (x - e) ** 2 + (n - k) ** 2 < r * r
  if (near(795, -720, 300)) return USES.indexOf('arena')
  // Beale Street, South Main and the Edge are for guests, the Medical District for patients and their nurses
  if (near(560, -590, 230) || (x > -350 && x < 420 && n > -2050 && n < -700)) return USES.indexOf('visit')
  if (x > 1250 && x < 2900 && n > -900 && n < 1100) return USES.indexOf('medical')
  if (x > -420 && x < 1250 && n > -900 && n < 1150) return USES.indexOf('office')
  // Harbor Town, Uptown and the streets of houses
  if (n > 1150 || n < -2050) return USES.indexOf('home')
  return USES.indexOf('works')
}

export function buildStalls(lots: Columns | null, places: Parking | null): Stalls {
  const runs = lots ? lots.get('n').length : 0
  let count = places?.count ?? 0
  const n = lots?.get('n')
  if (n) for (let i = 0; i < runs; i++) count += n[i]!
  // The upper deck of the car park at the airport, seldom less than half full
  const deck = lots ? deckStalls() : new Float32Array()
  count += deck.length / 5
  // Places at kerbs that no map shows but the aerial picture
  const kerbs = lots && places ? ((lots.info.kerbs as number | undefined) ?? 0) : 0
  count += kerbs
  const all = new Float32Array(count * 4)
  let k = 0
  if (kerbs) {
    const c = (name: string): ArrayLike<number> => lots!.get(`kerb.${name}`)
    const [x, y, h, turn, slope, far] = [c('x'), c('y'), c('h'), c('turn'), c('slope'), c('far')]
    for (let i = 0; i < kerbs; i++, k++) {
      all[k * 4] = x[i]!
      all[k * 4 + 1] = h[i]!
      all[k * 4 + 2] = -y[i]!
      all[k * 4 + 3] = -code(turn[i]!, slope[i]!, far[i]!, quarter(x[i]!, -y[i]!))
    }
  }
  if (places) {
    for (let i = 0; i < places.count; i++, k++) {
      const x = places.east[i]!
      const z = -places.north[i]!
      const use = quarter(x, z)
      const away = hash01(Math.round(x * 10), Math.round(z * 10), 5)
      all[k * 4] = x
      all[k * 4 + 1] = places.up[i]!
      all[k * 4 + 2] = z
      all[k * 4 + 3] = code(places.heading[i]!, 0, away, use) * (places.kerb[i] ? -1 : 1)
    }
  }
  if (lots && n) {
    const c = (name: string): ArrayLike<number> => lots.get(name)
    const [x, y, h, dx, dy, dh, turn, use, from, to] = ['x', 'y', 'h', 'dx', 'dy', 'dh', 'turn', 'use', 'from', 'to'].map(c) as [ArrayLike<number>, ArrayLike<number>, ArrayLike<number>, ArrayLike<number>, ArrayLike<number>, ArrayLike<number>, ArrayLike<number>, ArrayLike<number>, ArrayLike<number>, ArrayLike<number>]
    for (let i = 0; i < runs; i++) {
      const m = n[i]!
      for (let j = 0; j < m; j++, k++) {
        const f = m > 1 ? j / (m - 1) : 0
        all[k * 4] = x[i]! + dx[i]! * f
        all[k * 4 + 1] = h[i]! + dh[i]! * f
        all[k * 4 + 2] = -(y[i]! + dy[i]! * f)
        all[k * 4 + 3] = code(turn[i]!, 0, from[i]! + (to[i]! - from[i]!) * f, use[i]!)
      }
    }
  }
  for (let i = 0; i < deck.length; i += 5, k++) {
    all.set(deck.subarray(i, i + 3), k * 4)
    all[k * 4 + 3] = code(deck[i + 3]!, 0, 0.7 * deck[i + 4]!, USES.indexOf('hotel'))
  }
  return sorted(all, count)
}

/** Middle and radius of what lies between two corners. */
function sphere(lo: readonly number[], hi: readonly number[], more: number): number[] {
  return [(lo[0]! + hi[0]!) / 2, (lo[1]! + hi[1]!) / 2, (lo[2]! + hi[2]!) / 2, Math.hypot(hi[0]! - lo[0]!, hi[1]! - lo[1]!, hi[2]! - lo[2]!) / 2 + more]
}

/** Stalls square by square, squares block by block. */
function sorted(all: Float32Array, count: number): Stalls {
  const wide = 50 * SIDE
  const square = (v: number): number => Math.min(wide - 1, Math.max(0, Math.floor(v / SQUARE) + wide / 2))
  const each = SIDE * SIDE
  const of = new Int32Array(count)
  const size = new Int32Array(wide * wide + 1)
  for (let i = 0; i < count; i++) {
    const x = square(all[i * 4]!)
    const z = square(all[i * 4 + 2]!)
    const q = (Math.floor(z / SIDE) * (wide / SIDE) + Math.floor(x / SIDE)) * each + (z % SIDE) * SIDE + (x % SIDE)
    of[i] = q
    size[q + 1]!++
  }
  for (let q = 0; q < wide * wide; q++) size[q + 1]! += size[q]!
  const at = size.slice()
  const data = new Float32Array(Math.max(1, Math.ceil(count / STALL_WIDTH)) * STALL_WIDTH * 4)
  const hash = new Uint32Array(count)
  for (let i = 0; i < count; i++) {
    const k = at[of[i]!]!++
    for (let j = 0; j < 4; j++) data[k * 4 + j] = all[i * 4 + j]!
    hash[k] = stallHash(data[k * 4]!, data[k * 4 + 2]!)
  }
  const cells: number[] = []
  const spheres: number[] = []
  const blocks: number[] = []
  const around: number[] = []
  for (let b = 0; b < (wide * wide) / each; b++) {
    const first = cells.length / 2
    const low = [Infinity, Infinity, Infinity]
    const high = [-Infinity, -Infinity, -Infinity]
    for (let q = b * each; q < (b + 1) * each; q++) {
      const from = size[q]!
      const to = size[q + 1]!
      if (from === to) continue
      const lo = [Infinity, Infinity, Infinity]
      const hi = [-Infinity, -Infinity, -Infinity]
      for (let i = from; i < to; i++) {
        for (let j = 0; j < 3; j++) {
          const v = data[i * 4 + j]!
          if (v < lo[j]!) lo[j] = v
          if (v > hi[j]!) hi[j] = v
        }
      }
      for (let j = 0; j < 3; j++) {
        low[j] = Math.min(low[j]!, lo[j]!)
        high[j] = Math.max(high[j]!, hi[j]!)
      }
      cells.push(from, to - from)
      spheres.push(...sphere(lo, hi, 3))
    }
    if (cells.length / 2 === first) continue
    blocks.push(first, cells.length / 2 - first)
    around.push(...sphere(low, high, 6))
  }
  return { count, data, hash, cells: Int32Array.from(cells), spheres: Float32Array.from(spheres), blocks: Int32Array.from(blocks), around: Float32Array.from(around) }
}
