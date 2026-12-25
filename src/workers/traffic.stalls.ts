/** Every place where a car can stand: downtown as mapped and measured, elsewhere along the aisles of the car parks. */
import type { Columns, Parking } from '../city/network'
import { hash01 } from '../core/random'

/** Who parks there. The numbers are those of public/data/traffic/lots.bin. */
export const USES = ['office', 'home', 'visit', 'medical', 'shop', 'hotel', 'arena', 'hub', 'church', 'school', 'works'] as const
export type Use = (typeof USES)[number]

export interface Stalls {
  count: number
  /**
   * Four numbers for each stall: east, up, minus north, and one that holds the heading (10 bits), the slope along it (5, in
   * hundredths, 16 is level), how many stalls of the same car park are nearer to the door (5) and who parks there (4).
   */
  data: Float32Array
  /** Stalls that lie together: first and number, middle and radius. */
  cells: Int32Array
  spheres: Float32Array
}

/** Texels in a row of the texture with the stalls. */
export const STALL_WIDTH = 1024
/** Metres of a square whose stalls are looked at together. */
const SQUARE = 128

const code = (heading: number, slope: number, far: number, use: number): number => {
  const h = Math.round((heading / (2 * Math.PI)) * 1024) & 1023
  const s = Math.max(0, Math.min(31, Math.round(slope * 100) + 16))
  const f = Math.max(0, Math.min(31, Math.floor(far * 32)))
  return h | (s << 10) | (f << 15) | (use << 20)
}

export const headingOf = (c: number): number => ((c & 1023) / 1024) * 2 * Math.PI
export const slopeOf = (c: number): number => (((c >>> 10) & 31) - 16) / 100
export const farOf = (c: number): number => (((c >>> 15) & 31) + 0.5) / 32
export const useOf = (c: number): number => c >>> 20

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
  const all = new Float32Array(count * 4)
  let k = 0
  if (places) {
    for (let i = 0; i < places.count; i++, k++) {
      const x = places.east[i]!
      const z = -places.north[i]!
      const use = quarter(x, z)
      const away = hash01(Math.round(x * 10), Math.round(z * 10), 5)
      all[k * 4] = x
      all[k * 4 + 1] = places.up[i]!
      all[k * 4 + 2] = z
      all[k * 4 + 3] = code(places.heading[i]!, 0, away, use)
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
  return sorted(all, count)
}

/** Stalls square by square, squares row by row. */
function sorted(all: Float32Array, count: number): Stalls {
  const wide = 400
  const square = (v: number): number => Math.min(wide - 1, Math.max(0, Math.floor(v / SQUARE) + wide / 2))
  const of = new Int32Array(count)
  const size = new Int32Array(wide * wide + 1)
  for (let i = 0; i < count; i++) {
    of[i] = square(all[i * 4 + 2]!) * wide + square(all[i * 4]!)
    size[of[i]! + 1]!++
  }
  let used = 0
  for (let q = 0; q < wide * wide; q++) {
    if (size[q + 1]) used++
    size[q + 1]! += size[q]!
  }
  const at = size.slice()
  const data = new Float32Array(Math.max(1, Math.ceil(count / STALL_WIDTH)) * STALL_WIDTH * 4)
  for (let i = 0; i < count; i++) data.set(all.subarray(i * 4, i * 4 + 4), at[of[i]!]!++ * 4)
  const cells = new Int32Array(used * 2)
  const spheres = new Float32Array(used * 4)
  let c = 0
  for (let q = 0; q < wide * wide; q++) {
    const a = size[q]!
    const b = size[q + 1]!
    if (a === b) continue
    const lo = [Infinity, Infinity, Infinity]
    const hi = [-Infinity, -Infinity, -Infinity]
    for (let i = a; i < b; i++) {
      for (let j = 0; j < 3; j++) {
        lo[j] = Math.min(lo[j]!, data[i * 4 + j]!)
        hi[j] = Math.max(hi[j]!, data[i * 4 + j]!)
      }
    }
    cells.set([a, b - a], c * 2)
    spheres.set([(lo[0]! + hi[0]!) / 2, (lo[1]! + hi[1]!) / 2, (lo[2]! + hi[2]!) / 2, Math.hypot(hi[0]! - lo[0]!, hi[1]! - lo[1]!, hi[2]! - lo[2]!) / 2 + 3], c * 4)
    c++
  }
  return { count, data, cells, spheres }
}
