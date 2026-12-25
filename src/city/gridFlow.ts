/**
 * How power flows through the high voltage lines around Memphis, in megawatts. Pure functions, nothing is drawn here.
 *
 * Utilities do not publish the flows on their lines. These follow from what is known: the lines and stations of the map,
 * usual electrical values for their voltage, and the demand and supply of power.ts. The network is solved the way
 * planners do for a first look, the direct current approximation: power takes every way at once, in shares that depend
 * on the length and voltage of the lines. So when one place draws more or a plant makes less, the lines all around it
 * change, and nothing gets lost: at every station as much comes in as goes out.
 */
import { clamp, smoothstep } from '../core/math'
import { DEFAULT_LEVERS, type Levers } from './levers'
import { colossus1, colossus2, demandMW, plantMW, sunlight, temperatureC, wantedMW } from './power'

export interface NetNode {
  e: number
  n: number
  /** Kilovolts; 0 for the network beyond the edge of the map, which is always node 0. */
  kv: number
  /** Number of the station's yard, or -1 where lines only meet. */
  yard: number
  /** Floor space of the buildings this station feeds, as a share of all in the county. */
  weight: number
  /** Belongs to MLGW's part of the network. */
  ours: boolean
  /** Shares of the city's customers without power at which its districts go dark, twelve equal parts of them; empty where unknown. */
  dark: readonly number[]
}

export interface Net {
  nodes: readonly NetNode[]
  /** Both ends of every branch. */
  a: ArrayLike<number>
  b: ArrayLike<number>
  /** Reactance, per unit of 100 MVA. */
  x: ArrayLike<number>
  /** What it can carry, MW. */
  mw: ArrayLike<number>
}

export interface GridState {
  /** Megawatts on each branch, positive from a to b. */
  mw: Float64Array
  /** Megawatts that each station hands on to the streets around it. */
  taken: Float64Array
  /** What the city, its neighbours and the two Colossus sites take from the lines. */
  city: number
  neighbours: number
  colossus1: number
  colossus2: number
  /** What the two TVA plants beside the city make, and what the rest of the network sends (below zero: takes). */
  allen: number
  southaven: number
  rest: number
}

/** The network with its matrix factorised once, so that a new state costs next to nothing. */
export class Flow {
  private low: Float64Array
  private size: number

  constructor(readonly net: Net) {
    const n = (this.size = net.nodes.length - 1)
    const m = (this.low = new Float64Array(n * n))
    for (let i = 0; i < net.a.length; i++) {
      const y = 1 / net.x[i]!
      const a = net.a[i]! - 1
      const b = net.b[i]! - 1
      if (a >= 0) m[a * n + a]! += y
      if (b >= 0) m[b * n + b]! += y
      if (a >= 0 && b >= 0) {
        m[a * n + b]! -= y
        m[b * n + a]! -= y
      }
    }
    // Cholesky; every node hangs together with node 0, so the matrix is positive
    for (let j = 0; j < n; j++) {
      let d = m[j * n + j]!
      for (let k = 0; k < j; k++) d -= m[j * n + k]! ** 2
      if (!(d > 1e-12)) throw new Error('the network falls apart')
      const r = Math.sqrt(d)
      m[j * n + j] = r
      for (let i = j + 1; i < n; i++) {
        let s = m[i * n + j]!
        for (let k = 0; k < j; k++) s -= m[i * n + k]! * m[j * n + k]!
        m[i * n + j] = s / r
      }
    }
  }

  /** Megawatts on every branch for what each node puts in (positive) or takes out. Node 0 makes up the difference. */
  solve(put: ArrayLike<number>): Float64Array {
    const { low: m, size: n, net } = this
    const v = new Float64Array(n)
    for (let i = 0; i < n; i++) {
      let s = put[i + 1]! / 100
      for (let k = 0; k < i; k++) s -= m[i * n + k]! * v[k]!
      v[i] = s / m[i * n + i]!
    }
    for (let i = n - 1; i >= 0; i--) {
      let s = v[i]!
      for (let k = i + 1; k < n; k++) s -= m[k * n + i]! * v[k]!
      v[i] = s / m[i * n + i]!
    }
    const angle = (i: number) => (i > 0 ? v[i - 1]! : 0)
    return Float64Array.from({ length: net.a.length }, (_, i) => ((angle(net.a[i]!) - angle(net.b[i]!)) / net.x[i]!) * 100)
  }

  private nearest(e: number, n: number, kv: number): number {
    let best = 1
    let near = Infinity
    this.net.nodes.forEach((q, i) => {
      const d = Math.hypot(q.e - e, q.n - n)
      if (i > 0 && q.kv === kv && d < near) {
        near = d
        best = i
      }
    })
    return best
  }

  /** Where the plants feed in and the Colossus sites take out. */
  private places?: { allen: number; southaven: number; one: number; two: number }

  /** The network at a moment. */
  at(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): GridState {
    const p = (this.places ??= {
      allen: this.nearest(-7976, -8662, 161),
      southaven: this.nearest(1820, -16785, 500),
      one: this.nearest(-8488, -9150, 161),
      two: this.nearest(1055, -16478, 500),
    })
    const { nodes } = this.net
    const out = clamp(levers.outage)
    const wanted = wantedMW(ms, levers)
    const city = demandMW(ms, levers)
    const put = new Float64Array(nodes.length)
    let ours = 0
    let neighbours = 0
    nodes.forEach((q, i) => {
      if (!q.weight) return
      const part = q.weight * lit(q.dark, out)
      put[i] = part
      if (q.ours) ours += part
    })
    nodes.forEach((q, i) => {
      if (!put[i]) return
      const mw = q.ours ? (city * put[i]!) / Math.max(ours, 1e-9) : wanted * put[i]!
      if (!q.ours) neighbours += mw
      put[i] = -mw
    })
    const taken = put.map((mw) => Math.abs(mw))
    const c1 = colossus1(ms, levers).tva
    const c2 = colossus2(ms, levers).tva
    const { allen, southaven } = plantMW(ms, levers)
    put[p.allen]! += allen
    put[p.southaven]! += southaven
    put[p.one]! -= c1
    put[p.two]! -= c2
    return { mw: this.solve(put), taken, city, neighbours, colossus1: c1, colossus2: c2, allen, southaven, rest: city + neighbours + c1 + c2 - allen - southaven }
  }
}

/** Share of a station's customers who have power while this share of the city is dark. */
export function lit(dark: readonly number[], out: number): number {
  if (out <= 0 || !dark.length) return 1
  let n = 0
  // Soft over a few percent, so that a lever that moves smoothly moves the flows smoothly
  for (const t of dark) n += smoothstep(t - 0.03, t + 0.03, out)
  return 1 - n / dark.length
}

/**
 * How many degrees Celsius wires are warmer than the 15 degrees at which their curves are given: high voltage wires from
 * air and sun, what a full load adds to them, and the wires along the streets. Usual values for aluminium cable in light wind.
 */
export function wireWarmth(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): { still: number; load: number; street: number } {
  const air = temperatureC(ms, levers) - 15
  const sun = 7 * sunlight(ms, levers)
  // The streets carry most when the city does
  const busy = clamp(demandMW(ms, levers) / 3500)
  return { still: air + sun, load: 45, street: air + sun + 14 * busy * busy }
}

const EXPANDS = 1.93e-5
/** How far a wire hangs down in the middle of a span, metres; the vertex shader wire.vert.glsl does the same. `tension`: metres of tension over weight at 15 degrees. */
export function sagM(span: number, tension: number, warmth: number): number {
  const s = (span * span) / (8 * tension)
  return Math.sqrt(Math.max(s * s + 0.375 * span * span * EXPANDS * warmth, 0.05 * s * s))
}
