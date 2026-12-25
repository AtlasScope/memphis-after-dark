/**
 * The rules of the road for the simulation: who has to wait for whom at every junction, where lanes meet, how long a red
 * light holds, and which lanes are one block because nobody can come in between.
 */
import { CONTROL, LIGHT, lengthOfPath, type Network, type Path } from '../city/network'
import { nearest } from './traffic.curves'

/**
 * What only the simulation needs. Its streets are coarser than the drawn ones: lanes that follow each other without a
 * junction are one block, and only those curves are left on which somebody may have to wait. Blocks come first, then links.
 */
export interface Rules {
  blocks: number
  /** Block of every lane. */
  block: Int32Array
  length: Float32Array
  limit: Float32Array
  /** Segments of route r: from first[r] to first[r + 1], five numbers each, see `SEG`. */
  first: Int32Array
  segs: Float32Array
  /** What has to be looked at on link k, see `TRAIT`. */
  traits: Uint8Array
  /** Block a link comes from and the block it goes to. */
  from: Int32Array
  to: Int32Array
  /** Signal of link k and the street it belongs to there, -1 for none. */
  signal: Int32Array
  axis: Uint8Array
  /** Where a level crossing makes a block wait, metres along it, and its number; -1 for none. */
  gateAt: Float32Array
  gate: Int32Array
  /** Conflicts of link k: from foes[k] to foes[k + 1]. */
  foes: Int32Array
  foe: Int32Array
  /** Last metre of the shared place, on the link itself and on the other one. */
  mine: Float32Array
  theirs: Float32Array
  /** Links that end in the same lane: number of the group, or -1. */
  zip: Int32Array
  zips: number
  /** Metres that link k comes into that lane before the last of its group. */
  lag: Float32Array
  /** Seconds one usually waits before link k. */
  wait: Float32Array
}

/**
 * A segment in `Rules.segs`: number of the block or link, where on it the route comes in and leaves it, the speed that is
 * still allowed there given what follows, and the metres driven until its beginning.
 */
export const SEG = { size: 5, piece: 0, from: 1, to: 2, end: 3, at: 4 } as const

/** Bits of `Rules.traits`: controls, conflicts, and the turn. */
export const TRAIT = { signal: 1, stop: 2, yield: 4, foes: 8, zip: 16, left: 32, right: 64 } as const

interface Fine extends Pick<Rules, 'foes' | 'foe' | 'mine' | 'theirs' | 'zip' | 'zips' | 'gate' | 'gateAt'> {
  nl: number
  R: number
  limit: Float32Array
  length: Float32Array
  leave: Float32Array
  enter: Float32Array
  from: Int32Array
  to: Int32Array
  traits: Uint8Array
  signal: Int32Array
  axis: Uint8Array
  wait: Float32Array
  segFirst: Int32Array
  segPiece: Int32Array
  segFrom: Float32Array
  segTo: Float32Array
  segAt: Float32Array
  segEnd: Float32Array
}

/** Joins lanes to blocks wherever nobody can come in or leave and nobody has to wait. */
export function coarse(d: Fine): Rules {
  const { nl, R, limit, length, from, to, traits, leave, enter } = d
  const links = from.length
  const outs = new Uint16Array(nl)
  const ins = new Uint16Array(nl)
  for (let k = 0; k < links; k++) {
    outs[from[k]!]!++
    ins[to[k]!]!++
  }
  const alike = (a: number, b: number): boolean => Math.min(a, b) > 0.88 * Math.max(a, b)
  const next = new Int32Array(nl).fill(-1)
  const open = new Uint8Array(nl).fill(1)
  const plain = new Uint8Array(links)
  for (let k = 0; k < links; k++) {
    const a = from[k]!
    const b = to[k]!
    if (traits[k]! & 31 || outs[a] !== 1 || ins[b] !== 1 || a === b) continue
    if (!alike(limit[a]!, limit[b]!) || Math.min(limit[nl + k]!, limit[a]!) < 0.88 * limit[a]!) continue
    if (d.gate[a]! >= 0 && d.gate[b]! >= 0) continue
    next[a] = k
    open[b] = 0
    plain[k] = 1
  }
  // A ring has no beginning: cut it somewhere
  const seen = new Uint8Array(nl)
  const block = new Int32Array(nl)
  const offset = new Float32Array(nl)
  const sizes: number[] = []
  const speeds: number[] = []
  const gate: number[] = []
  const gateAt: number[] = []
  const follow = (start: number): void => {
    const id = sizes.length
    let at = 0
    let metres = 0
    let time = 0
    let g = -1
    let gAt = 0
    for (let l = start; ; ) {
      seen[l] = 1
      block[l] = id
      offset[l] = at
      metres += length[l]!
      time += length[l]! / limit[l]!
      if (d.gate[l]! >= 0 && g < 0) {
        g = d.gate[l]!
        gAt = at + d.gateAt[l]!
      }
      const k = next[l]!
      const m = k < 0 ? -1 : to[k]!
      if (m < 0 || seen[m] || (g >= 0 && d.gate[m]! >= 0)) {
        if (k >= 0) plain[k] = 0
        sizes.push(at + length[l]!)
        break
      }
      at += leave[k]! + length[nl + k]! - enter[k]!
      l = m
    }
    speeds.push(metres / time)
    gate.push(g)
    gateAt.push(gAt)
  }
  for (let l = 0; l < nl; l++) if (open[l]) follow(l)
  for (let l = 0; l < nl; l++) if (!seen[l]) follow(l)

  const B = sizes.length
  const link = new Int32Array(links).fill(-1)
  const kept: number[] = []
  for (let k = 0; k < links; k++) if (!plain[k]) link[k] = kept.push(k) - 1
  const first = new Int32Array(R + 1)
  const out: number[] = []
  for (let r = 0; r < R; r++) {
    let now = -1
    for (let g = d.segFirst[r]!; g < d.segFirst[r + 1]!; g++) {
      const p = d.segPiece[g]!
      const id = p < nl ? block[p]! : plain[p - nl] ? now : B + link[p - nl]!
      const base = p < nl ? offset[p]! : plain[p - nl] ? offset[from[p - nl]!]! + leave[p - nl]! : 0
      if (id === now) {
        const j = out.length - SEG.size
        out[j + SEG.to] = base + d.segTo[g]!
        out[j + SEG.end] = d.segEnd[g]!
      } else out.push(id, base + d.segFrom[g]!, base + d.segTo[g]!, d.segEnd[g]!, d.segAt[g]!)
      now = id
    }
    first[r + 1] = out.length / SEG.size
  }
  const n = kept.length
  const pick = <T extends Float32Array | Int32Array | Uint8Array>(a: T, make: T): T => {
    kept.forEach((k, i) => (make[i] = a[k]!))
    return make
  }
  const foes = new Int32Array(n + 1)
  const foe: number[] = []
  const mine: number[] = []
  const theirs: number[] = []
  kept.forEach((k, i) => {
    for (let f = d.foes[k]!; f < d.foes[k + 1]!; f++) {
      foe.push(link[d.foe[f]!]!)
      mine.push(d.mine[f]!)
      theirs.push(d.theirs[f]!)
    }
    foes[i + 1] = foe.length
  })
  const deepest = new Float32Array(d.zips)
  for (const k of kept) if (d.zip[k]! >= 0) deepest[d.zip[k]!] = Math.max(deepest[d.zip[k]!]!, enter[k]!)
  const size = new Float32Array(B + n)
  const speed = new Float32Array(B + n)
  size.set(sizes)
  speed.set(speeds)
  kept.forEach((k, i) => {
    size[B + i] = length[nl + k]!
    speed[B + i] = limit[nl + k]!
  })
  return {
    blocks: B,
    block,
    length: size,
    limit: speed,
    first,
    segs: Float32Array.from(out),
    traits: pick(traits, new Uint8Array(n)),
    from: Int32Array.from(kept, (k) => block[from[k]!]!),
    to: Int32Array.from(kept, (k) => block[to[k]!]!),
    signal: Int32Array.from(kept, (k) => d.signal[from[k]!]!),
    axis: Uint8Array.from(kept, (k) => d.axis[from[k]!]!),
    gate: Int32Array.from(gate),
    gateAt: Float32Array.from(gateAt),
    foes,
    foe: Int32Array.from(foe),
    mine: Float32Array.from(mine),
    theirs: Float32Array.from(theirs),
    zip: pick(d.zip, new Int32Array(n)),
    zips: d.zips,
    lag: Float32Array.from(kept, (k) => (d.zip[k]! < 0 ? 0 : deepest[d.zip[k]!]! - enter[k]!)),
    wait: pick(d.wait, new Float32Array(n)),
  }
}

/** Share of the busiest hour, towards the busier side, in the traffic of a day; and how full a junction may get in it. */
export const BUSIEST = 0.107
export const FULL = 0.88

/** Part of the cycle in which a movement can go. Turning left through gaps counts for a third. */
export function greenShare(net: Network, signal: number, axis: number, left: boolean): number {
  const T = net.signals[signal]!.cycle
  let go = 0
  for (let t = 0; t < T; t++) {
    const light = net.light(signal, axis, left, t * 1000)
    go += light === LIGHT.green ? 1 : light === LIGHT.clear ? 0.33 : light === LIGHT.yellow ? 0.5 : 0
  }
  return go / T
}

/** Red time squared over twice the cycle: what somebody waits who comes at any moment, and a little for the queue. */
export function meanWait(net: Network, signal: number, axis: number, left: boolean): number {
  const T = net.signals[signal]!.cycle
  let red = 0
  for (let t = 0; t < T; t++) if (net.light(signal, axis, left, t * 1000) === LIGHT.red) red++
  return (red * red) / (2 * T) + 3 + (left ? 5 : 0)
}

/**
 * Stop signs where they can work. The map often does not say who has to stop, and where two equal streets meet the network
 * makes both stop. No stop sign lets four hundred cars an hour through each lane, so where the counts say that there are as
 * many, the street with most of the traffic keeps its right of way and ramps merge instead of stopping.
 */
export function settle(net: Network, lanes: number[], control: Uint8Array, paths: Path[], load: Float32Array): void {
  const N = net.lane.count
  const nodes = new Map<number, number[]>()
  lanes.forEach((node, i) => {
    if (node >= N || (control[i] !== CONTROL.stop && control[i] !== CONTROL.yield)) return
    // Between two halves of one junction there is no room to stop
    if (lengthOfPath(paths[i]!) < 9) {
      control[i] = CONTROL.free
      return
    }
    if (control[i] === CONTROL.yield) return
    const s = net.lane.street[node]!
    if (RAMP.has(net.street.class[s]!)) {
      control[i] = CONTROL.yield
      return
    }
    const end = net.lane.back[node] ? net.street.from[s]! : net.street.to[s]!
    const list = nodes.get(end)
    if (list) list.push(i)
    else nodes.set(end, [i])
  })
  for (const list of nodes.values()) {
    let most = 0
    for (const i of list) most = Math.max(most, load[i]!)
    // About 230 an hour in the busiest hour
    if (most < 2800) continue
    // The whole street, by its name, with all its lanes
    const busiest = net.streetName(net.lane.street[lanes[list.find((i) => load[i] === most)!]!]!)
    for (const i of list) {
      const s = net.lane.street[lanes[i]!]!
      if (load[i]! > 1800 || (busiest && net.streetName(s) === busiest)) control[i] = CONTROL.free
    }
  }
}

/** Classes of the network from which on a street is an alley, a drive or the aisle of a car park. */
export const SERVICE = 14
/** Classes of the network that are ramps, see `STREETS`. */
const RAMP: ReadonlySet<number> = new Set([1, 3, 5, 7, 9])

interface Drawn {
  nl: number
  points: Float32Array
  first: Int32Array
  every: Float32Array
  length: Float32Array
  from: Int32Array
  to: Int32Array
  junction: Int32Array
  control: Uint8Array
  signal: Int32Array
  axis: Uint8Array
}

/** Which turns at a junction get in each other's way, and where. */
export function conflicts(d: Drawn): Pick<Rules, 'foes' | 'foe' | 'mine' | 'theirs' | 'zip' | 'zips'> & { equal: Uint8Array } {
  const near = 2.3
  const n = d.from.length
  const at = new Map<number, number[]>()
  for (let k = 0; k < n; k++) {
    const list = at.get(d.junction[k]!)
    if (list) list.push(k)
    else at.set(d.junction[k]!, [k])
  }
  const found: number[][] = Array.from({ length: n }, () => [])
  const zip = new Int32Array(n).fill(-1)
  let zips = 0
  // Whether two streams of equal right become one there
  const equal = new Uint8Array(n)
  const group = new Map<number, number>()
  const free = (k: number): boolean => d.control[d.from[k]!] === CONTROL.free
  /** Both have green at the same time. */
  const together = (i: number, j: number): boolean => {
    const a = d.from[i]!
    const b = d.from[j]!
    return d.control[a] === CONTROL.signal && d.signal[a]! >= 0 && d.signal[a] === d.signal[b] && d.axis[a] === d.axis[b] && parallel(a, b)
  }
  const { points: P, first, nl } = d
  /** Two lanes that end side by side, in the same direction. */
  const parallel = (a: number, b: number): boolean => {
    const u = (first[a + 1]! - 1) * 3
    const w = (first[b + 1]! - 1) * 3
    const x = P[u]! - P[u - 3]!
    const y = P[u + 2]! - P[u - 1]!
    const p = P[w]! - P[w - 3]!
    const q = P[w + 2]! - P[w - 1]!
    return x * p + y * q > 0.7 * Math.hypot(x, y) * Math.hypot(p, q)
  }
  // Points about a metre apart are enough to find where two curves meet
  const fine = (k: number): Float32Array => {
    const i = nl + k
    const L = d.length[i]!
    const m = Math.max(2, Math.min(40, Math.ceil(L / 1.2)))
    const out = new Float32Array((m + 1) * 3)
    for (let j = 0; j <= m; j++) {
      const s = (L * j) / m / d.every[i]!
      const c = Math.min(Math.floor(s), first[i + 1]! - first[i]! - 2)
      const a = (first[i]! + c) * 3
      const f = s - c
      out[j * 3] = P[a]! + (P[a + 3]! - P[a]!) * f
      out[j * 3 + 1] = P[a + 2]! + (P[a + 5]! - P[a + 2]!) * f
      out[j * 3 + 2] = (L * j) / m
    }
    return out
  }
  for (const list of at.values()) {
    if (list.length < 2) continue
    const lines = list.map(fine)
    for (let a = 0; a < list.length; a++) {
      for (let b = a + 1; b < list.length; b++) {
        const i = list[a]!
        const j = list[b]!
        if (d.from[i] === d.from[j]) continue
        if (d.to[i] === d.to[j]) {
          let g = group.get(d.to[i]!)
          if (g === undefined) group.set(d.to[i]!, (g = zips++))
          zip[i] = zip[j] = g
          if ((free(i) && free(j)) || together(i, j)) {
            // Nobody has to stop for the other: the two streams mesh
            equal[i] = equal[j] = 1
            continue
          }
        }
        const p = lines[a]!
        const q = lines[b]!
        let pEnd = -1
        let qEnd = -1
        for (let u = 0; u < p.length; u += 3) {
          for (let v = 0; v < q.length; v += 3) {
            const x = p[u]! - q[v]!
            const y = p[u + 1]! - q[v + 1]!
            if (x * x + y * y < near * near) {
              pEnd = p[u + 2]!
              qEnd = Math.max(qEnd, q[v + 2]!)
            }
          }
        }
        if (pEnd < 0) continue
        found[i]!.push(j, pEnd, qEnd)
        found[j]!.push(i, qEnd, pEnd)
      }
    }
  }
  const foes = new Int32Array(n + 1)
  found.forEach((f, k) => (foes[k + 1] = foes[k]! + f.length / 3))
  const foe = new Int32Array(foes[n]!)
  const mine = new Float32Array(foes[n]!)
  const theirs = new Float32Array(foes[n]!)
  found.forEach((f, k) => {
    for (let i = 0; i < f.length / 3; i++) {
      foe[foes[k]! + i] = f[i * 3]!
      mine[foes[k]! + i] = f[i * 3 + 1]!
      theirs[foes[k]! + i] = f[i * 3 + 2]!
    }
  })
  return { foes, foe, mine, theirs, zip, zips, equal }
}

/** Lanes that wait at a railroad crossing, and where. */
export function levelCrossings(net: Network, lanes: number[], paths: Path[], N: number): Pick<Rules, 'gate' | 'gateAt'> {
  const gate = new Int32Array(lanes.length).fill(-1)
  const gateAt = new Float32Array(lanes.length)
  const by = new Map<number, number[]>()
  net.gates.forEach((g, i) => {
    const key = g.street * 2 + (g.back ? 1 : 0)
    const list = by.get(key)
    if (list) list.push(i)
    else by.set(key, [i])
  })
  lanes.forEach((node, i) => {
    if (node >= N) return
    for (const g of by.get(net.lane.street[node]! * 2 + net.lane.back[node]!) ?? []) {
      // The place beside the mast, found on the lane itself
      const m = net.gates[g]!
      const s = nearest(paths[i]!, net.streetPath(m.street), m.at)
      if (s > 4 && (gate[i]! < 0 || s < gateAt[i]!)) {
        gate[i] = g
        gateAt[i] = s
      }
    }
  })
  return { gate, gateAt }
}
