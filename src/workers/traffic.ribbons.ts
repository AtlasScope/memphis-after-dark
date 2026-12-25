/**
 * Lanes as lines of light. When the clock runs so fast that nobody can be followed any more, a street looks the way it does
 * on a long exposure: a line for each lane, as bright as the traffic that passes there is dense.
 */
import { lanes as bridgeLanes } from '../city/crossings'
import { STREETS, type Network } from '../city/network'
import type { Streets } from './traffic.streets'
import type { Strands } from './traffic.wide'

/** Whose hours a lane keeps: those of the streets, of the motorways, or of one direction of a river bridge. */
export const TIDES = ['street', 'motorway', 'i40 east', 'i40 west', 'i55 east', 'i55 west'] as const

export interface Ribbons {
  /** Points of all lines one after the other: east, up and minus north as the bits of floats, and what passes, see `pack`. */
  points: Uint32Array
  count: number
  /** Vehicles a day over each bridge and direction, in the order of `TIDES`. */
  day: number[]
}

/** What one point says about its lane. */
interface Passing {
  /** Vehicles on a metre of it while one of those of an average day passes in an hour. */
  density: number
  tide: number
  /** -1 where everybody leaves the middle of the city, 1 where everybody goes there. */
  inward: number
  downtown: boolean
  /** The line goes on to the next point. */
  on: boolean
}

/** A bit for `on`, three for the tide, one for downtown, eight for inward, twelve for the density by its logarithm. */
export const pack = (p: Passing): number =>
  ((p.on ? 1 : 0) | (p.tide << 1) | (p.downtown ? 16 : 0) | (Math.round((Math.min(1, Math.max(-1, p.inward)) + 1) * 127) << 5) | (Math.min(4095, Math.max(0, Math.round((Math.log2(Math.max(p.density, 1e-6)) + 14) * 200))) << 13)) >>> 0

export const densityOf = (w: number): number => 2 ** (((w >>> 13) & 4095) / 200 - 14)

/** Vehicles a day below which a lane downtown is left dark, and the same for each metre that its line may miss it. */
const QUIET = 60
const COARSE = 240
/** Signals and queues: how fast a street is in the end, against its limit. */
const WAITING = 0.42

export class RibbonMaker {
  private all = new Uint32Array(1 << 18)
  private n = 0
  private readonly bits = new Float32Array(3)
  private readonly raw = new Uint32Array(this.bits.buffer)
  private readonly day = [0, 0, 0, 0]

  private put(x: number, y: number, z: number, p: Passing): void {
    if (this.n + 4 > this.all.length) {
      const more = new Uint32Array(this.all.length * 2)
      more.set(this.all)
      this.all = more
    }
    const { all, bits, raw } = this
    bits[0] = x
    bits[1] = y
    bits[2] = z
    all.set(raw, this.n)
    all[this.n + 3] = pack(p)
    this.n += 4
  }

  /** What the routes over each piece of a street add up to. Lines stay within `most` metres of their lanes. */
  downtown(net: Network, streets: Streets, most: number): void {
    const { routes, segFirst, segPiece, points, first } = streets
    const pieces = streets.length.length
    const sum = new Float32Array(pieces)
    const inward = new Float32Array(pieces)
    const tides = new Float32Array(pieces * TIDES.length)
    for (let r = 0; r < routes.count; r++) {
      const w = routes.weight[r]!
      if (w <= 0) continue
      const b = routes.bridge[r]!
      const tide = b ? b + 1 : routes.kind[r]!
      if (b) this.day[b - 1]! += w
      for (let k = segFirst[r]!; k < segFirst[r + 1]!; k++) {
        const i = segPiece[k]!
        sum[i]! += w
        inward[i]! += streets.toward[r] === 1 ? w : streets.toward[r] === 2 ? -w : 0
        tides[i * TIDES.length + tide]! += w
      }
    }
    const bridges = bridgeLanes()
    for (let i = 0; i < pieces; i++) {
      if (sum[i]! < Math.max(QUIET, COARSE * most)) continue
      let tide = 0
      for (let k = 1; k < TIDES.length; k++) if (tides[i * TIDES.length + k]! > tides[i * TIDES.length + tide]!) tide = k
      const street = streets.street[i]!
      const fast = street < 0 || STREETS[net.street.class[street]!]!.startsWith('motorway')
      const mph = street < 0 ? (bridges[-1 - street]?.mph ?? 50) : net.street.mph[street]!
      const v = Math.max(3, mph * 0.44704 * (fast ? 1 : WAITING))
      const p: Passing = { density: sum[i]! / (3600 * v), tide, inward: inward[i]! / sum[i]!, downtown: true, on: true }
      const a = first[i]!
      const keep = thinned(first[i + 1]! - a, most, (k, out) => {
        const q = (a + k) * 3
        out[0] = points[q]!
        out[1] = points[q + 1]!
        out[2] = points[q + 2]!
      })
      keep.forEach((k, j) => {
        const q = (a + k) * 3
        p.on = j + 1 < keep.length
        this.put(points[q]!, points[q + 1]!, points[q + 2]!, p)
      })
    }
  }

  outside(s: Strands, most: number): void {
    const p: Passing = { density: 0, tide: 0, inward: 0, downtown: false, on: true }
    for (let a = 0; a < s.count; a++) {
      const first = s.first[a]!
      const keep = thinned(s.first[a + 1]! - first, most, (k, out) => {
        const q = (first + k) * 4
        out[0] = s.points[q]!
        out[1] = s.points[q + 1]!
        out[2] = s.points[q + 2]!
        // Where the traffic grows thinner by a fifth a new piece begins
        out[3] = s.points[q + 3]! * most * 5
      })
      p.tide = s.fast[a]!
      p.inward = s.inward[a]!
      keep.forEach((k, j) => {
        const q = (first + k) * 4
        p.density = (s.day[a]! * s.points[q + 3]!) / (3600 * s.pace[a]!)
        p.on = j + 1 < keep.length
        this.put(s.points[q]!, s.points[q + 1]!, s.points[q + 2]!, p)
      })
    }
  }

  /** Whole rows of a texture. */
  done(): Ribbons {
    const row = 1024 * 4
    return { points: this.all.slice(0, Math.ceil(this.n / row) * row), count: this.n / 4, day: this.day }
  }
}

/** Points of a line that are enough to stay within `most` metres of all of them (Douglas and Peucker 1973). */
function thinned(n: number, most: number, at: (k: number, out: Float64Array) => void): number[] {
  if (n < 3) return n === 2 ? [0, 1] : []
  const p = new Float64Array(n * 4)
  for (let k = 0; k < n; k++) at(k, p.subarray(k * 4, k * 4 + 4))
  const keep = new Uint8Array(n)
  keep[0] = keep[n - 1] = 1
  const todo = [0, n - 1]
  while (todo.length) {
    const b = todo.pop()!
    const a = todo.pop()!
    let worst = most * most
    let at = -1
    const d = [0, 1, 2, 3].map((j) => p[b * 4 + j]! - p[a * 4 + j]!)
    const l = d[0]! * d[0]! + d[1]! * d[1]! + d[2]! * d[2]! + d[3]! * d[3]!
    for (let k = a + 1; k < b; k++) {
      let dot = 0
      let own = 0
      for (let j = 0; j < 4; j++) {
        const e = p[k * 4 + j]! - p[a * 4 + j]!
        dot += e * d[j]!
        own += e * e
      }
      const f = l > 0 ? Math.min(1, Math.max(0, dot / l)) : 0
      const off = own - 2 * f * dot + f * f * l
      if (off > worst) {
        worst = off
        at = k
      }
    }
    if (at < 0) continue
    keep[at] = 1
    todo.push(a, at, at, b)
  }
  const out: number[] = []
  for (let k = 0; k < n; k++) if (keep[k]) out.push(k)
  return out
}
