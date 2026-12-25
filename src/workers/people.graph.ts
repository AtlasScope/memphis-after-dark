/** Sidewalks, paths and crossings as a net that one finds a way through, and the way itself: a smooth line to walk along. */
import { WALK, type Walks } from '../city/network'
import { hash01 } from '../core/random'

/** A place somewhere in the open: a door, a bench, a corner. */
export interface Spot {
  east: number
  north: number
  up: number
}

/** The place on the net next to a spot. */
export interface Anchor {
  line: number
  metres: number
  /** Metres from the spot to the line. */
  far: number
}

/** A crossing on the way: metres where it begins and ends, and the light that rules it (-1 for none). */
export interface Kerb {
  from: number
  to: number
  signal: number
  axis: number
}

/** A way that is walked, sampled every metre. */
export interface Route {
  length: number
  east: Float32Array
  north: Float32Array
  up: Float32Array
  /** Heading that goes on counting through full turns, radians. */
  turn: Float32Array
  /** Half of the width there is, metres. */
  half: Float32Array
  kerbs: Kerb[]
}

/** Raw points of a way: east, north, up, half the width, number of the crossing + 1. */
type Raw = number[]
const RAW = 5

export function mergedRaw(parts: readonly Raw[]): Raw {
  return parts.flat()
}

/** Turns points into a line that a person would walk: corners rounded, one sample a metre. */
export function routeOf(raw: Raw, kerbs: readonly Omit<Kerb, 'from' | 'to'>[] = [], rounds = 2): Route {
  // Drop points that lie on one another
  const p: Raw = []
  for (let i = 0; i < raw.length; i += RAW) {
    const n = p.length
    if (n && Math.hypot(raw[i]! - p[n - RAW]!, raw[i + 1]! - p[n - RAW + 1]!) < 0.05) {
      p[n - 1] = Math.max(p[n - 1]!, raw[i + 4]!)
      continue
    }
    for (let k = 0; k < RAW; k++) p.push(raw[i + k]!)
  }
  if (p.length === RAW) p.push(p[0]! + 0.05, p[1]!, p[2]!, p[3]!, p[4]!)
  let line = sampled(p)
  for (let r = 0; r < rounds; r++) {
    const n = line.length / RAW
    const next = line.slice()
    for (let i = 1; i < n - 1; i++) for (let k = 0; k < 4; k++) next[i * RAW + k] = (line[(i - 1) * RAW + k]! + 2 * line[i * RAW + k]! + line[(i + 1) * RAW + k]!) / 4
    line = next
  }
  line = sampled(line)
  const n = line.length / RAW
  const out: Route = { length: 0, east: new Float32Array(n), north: new Float32Array(n), up: new Float32Array(n), turn: new Float32Array(n), half: new Float32Array(n), kerbs: [] }
  let last = -1
  for (let i = 0; i < n; i++) {
    out.east[i] = line[i * RAW]!
    out.north[i] = line[i * RAW + 1]!
    out.up[i] = line[i * RAW + 2]!
    let least = 9
    let sum = 0
    let many = 0
    for (let k = Math.max(0, i - 2); k <= Math.min(n - 1, i + 2); k++) {
      least = Math.min(least, line[k * RAW + 3]!)
      sum += line[k * RAW + 3]!
      many++
    }
    out.half[i] = (least + sum / many) / 2
    const crossing = Math.round(line[i * RAW + 4]!) - 1
    if (crossing >= 0) {
      if (crossing !== last) out.kerbs.push({ ...kerbs[crossing]!, from: i, to: i })
      out.kerbs[out.kerbs.length - 1]!.to = i
    }
    last = crossing
  }
  for (let i = 0; i < n; i++) {
    const a = Math.max(0, i - 1)
    const b = Math.min(n - 1, i + 1)
    const h = Math.atan2(out.east[b]! - out.east[a]!, out.north[b]! - out.north[a]!)
    out.turn[i] = i ? out.turn[i - 1]! + short(h - out.turn[i - 1]!) : h
  }
  // The last step may be shorter than a metre
  out.length = n - 2 + Math.hypot(out.east[n - 1]! - out.east[n - 2]!, out.north[n - 1]! - out.north[n - 2]!)
  return out
}

/** Points every metre along a line of raw points; the last one stays where it is. */
function sampled(p: Raw): Raw {
  const out: Raw = []
  let walked = 0
  let want = 0
  const n = p.length / RAW
  for (let i = 0; i + 1 < n; i++) {
    const a = i * RAW
    const b = a + RAW
    const d = Math.hypot(p[b]! - p[a]!, p[b + 1]! - p[a + 1]!)
    while (want <= walked + d - 1e-6) {
      const k = (want - walked) / d
      for (let c = 0; c < 4; c++) out.push(p[a + c]! + (p[b + c]! - p[a + c]!) * k)
      // Inside a crossing only between two points of it
      out.push(p[a + 4] === p[b + 4] ? p[a + 4]! : 0)
      want++
    }
    walked += d
  }
  const end = p.length - RAW
  const k = out.length - RAW
  if (out.length > RAW && Math.hypot(out[k]! - p[end]!, out[k + 1]! - p[end + 1]!) < 0.2) out.length = k
  for (let c = 0; c < RAW; c++) out.push(p[end + c]!)
  return out
}

/** The short way round. */
export function short(a: number): number {
  return a - Math.PI * 2 * Math.round(a / (Math.PI * 2))
}

/** A place on a way: `aside` metres to the right of its middle. Writes east, up, north, heading. */
export function along(r: Route, metres: number, aside: number, out: Float64Array): void {
  const last = r.east.length - 1
  const s = Math.max(0, Math.min(r.length, metres))
  const i = Math.min(last - 1, Math.floor(s))
  const step = i === last - 1 ? Math.max(r.length - i, 1e-3) : 1
  const f = Math.min(1, (s - i) / step)
  const h = r.turn[i]! + (r.turn[i + 1]! - r.turn[i]!) * f
  out[0] = r.east[i]! + (r.east[i + 1]! - r.east[i]!) * f + Math.cos(h) * aside
  out[1] = r.up[i]! + (r.up[i + 1]! - r.up[i]!) * f
  out[2] = r.north[i]! + (r.north[i + 1]! - r.north[i]!) * f - Math.sin(h) * aside
  out[3] = h
}

export function halfAt(r: Route, metres: number): number {
  const last = r.east.length - 1
  const s = Math.max(0, Math.min(last, metres))
  const i = Math.min(last - 1, Math.floor(s))
  return r.half[i]! + (r.half[i + 1]! - r.half[i]!) * (s - i)
}

const CELL = 24

export class Net {
  /** Nodes: where lines meet or end. Line and metres of each. */
  private readonly line: Int32Array
  private readonly metres: Float32Array
  private readonly east: Float32Array
  private readonly north: Float32Array
  /** Edges of node i: from first[i] to first[i + 1]. */
  private readonly first: Int32Array
  private readonly to: Int32Array
  private readonly cost: Float32Array
  /** Nodes of each line in order, from head[line] on. */
  private readonly head: Int32Array
  private readonly cells = new Map<number, number[]>()
  private readonly best: Float32Array
  private readonly from: Int32Array
  private readonly seen: Int32Array
  private round = 0

  constructor(readonly walks: Walks) {
    const { joints, count } = walks
    const stops: number[][] = Array.from({ length: count }, (_, i) => [0, long(walks, i)])
    for (let k = 0; k < joints.count; k++) {
      stops[joints.a[k]!]!.push(joints.sa[k]!)
      stops[joints.b[k]!]!.push(joints.sb[k]!)
    }
    this.head = new Int32Array(count + 1)
    const line: number[] = []
    const metres: number[] = []
    for (let i = 0; i < count; i++) {
      this.head[i] = line.length
      const end = long(walks, i)
      let last = -9
      for (const s of stops[i]!.map((v) => Math.min(end, Math.max(0, v))).sort((a, b) => a - b)) {
        if (s - last < 0.06 && line.length > this.head[i]!) continue
        line.push(i)
        metres.push(s)
        last = s
      }
    }
    this.head[count] = line.length
    this.line = Int32Array.from(line)
    this.metres = Float32Array.from(metres)
    const n = line.length
    this.east = new Float32Array(n)
    this.north = new Float32Array(n)
    const links: [number, number, number][] = []
    const at = new Float64Array(3)
    for (let i = 0; i < n; i++) {
      point(walks, line[i]!, metres[i]!, at)
      this.east[i] = at[0]!
      this.north[i] = at[1]!
      if (i + 1 < n && line[i + 1] === line[i]) links.push([i, i + 1, this.price(line[i]!, metres[i + 1]! - metres[i]!)])
    }
    for (let k = 0; k < joints.count; k++) links.push([this.node(joints.a[k]!, joints.sa[k]!), this.node(joints.b[k]!, joints.sb[k]!), 0])
    const deg = new Int32Array(n + 1)
    for (const [a, b] of links) {
      deg[a + 1]!++
      deg[b + 1]!++
    }
    for (let i = 0; i < n; i++) deg[i + 1]! += deg[i]!
    this.first = deg.slice()
    this.to = new Int32Array(links.length * 2)
    this.cost = new Float32Array(links.length * 2)
    for (const [a, b, c] of links) {
      this.to[deg[a]!] = b
      this.cost[deg[a]!++] = c
      this.to[deg[b]!] = a
      this.cost[deg[b]!++] = c
    }
    this.best = new Float32Array(n)
    this.from = new Int32Array(n)
    this.seen = new Int32Array(n).fill(-1)
    for (let i = 0; i < count; i++) {
      if (walks.kind[i] === WALK.crossing) continue
      const p = walks.path(i)
      for (let k = 0; k + 4 < p.length; k += 4) {
        const steps = Math.max(1, Math.ceil(Math.hypot(p[k + 4]! - p[k]!, p[k + 5]! - p[k + 1]!) / (CELL / 2)))
        for (let j = 0; j <= steps; j++) {
          const key = this.cell(p[k]! + ((p[k + 4]! - p[k]!) * j) / steps, p[k + 1]! + ((p[k + 5]! - p[k + 1]!) * j) / steps)
          const list = this.cells.get(key)
          if (!list) this.cells.set(key, [i])
          else if (list[list.length - 1] !== i) list.push(i)
        }
      }
    }
  }

  private cell(e: number, n: number): number {
    return (Math.floor(e / CELL) + 2048) * 4096 + Math.floor(n / CELL) + 2048
  }

  /** What a piece of a line costs in metres: nobody likes to wait at a light or to climb. */
  private price(line: number, metres: number): number {
    const kind = this.walks.kind[line]!
    return metres * (kind === WALK.steps ? 1.25 : 1) + (kind === WALK.crossing ? ((this.walks.signal[line]! >= 0 ? 9 : 16) * metres) / Math.max(long(this.walks, line), 1) : 0)
  }

  private node(line: number, metres: number): number {
    let best = this.head[line]!
    for (let i = best; i < this.head[line + 1]!; i++) if (Math.abs(this.metres[i]! - metres) < Math.abs(this.metres[best]! - metres)) best = i
    return best
  }

  /** The nearest sidewalk or path. */
  anchor(e: number, n: number, reach = 60): Anchor | null {
    let best: Anchor | null = null
    let least = reach
    const rings = Math.ceil(reach / CELL)
    for (let r = 0; r <= rings; r++) {
      // Whatever lies further out cannot be nearer than what has been found
      if (best && least < (r - 1) * CELL) break
      for (let x = -r; x <= r; x++) {
        for (let y = -r; y <= r; y++) {
          if (Math.max(Math.abs(x), Math.abs(y)) !== r) continue
          for (const i of this.cells.get(this.cell(e + x * CELL, n + y * CELL)) ?? []) {
            const p = this.walks.path(i)
            for (let k = 0; k + 4 < p.length; k += 4) {
              const de = p[k + 4]! - p[k]!
              const dn = p[k + 5]! - p[k + 1]!
              const t = Math.max(0, Math.min(1, ((e - p[k]!) * de + (n - p[k + 1]!) * dn) / Math.max(de * de + dn * dn, 1e-9)))
              const d = Math.hypot(p[k]! + de * t - e, p[k + 1]! + dn * t - n)
              if (d < least) {
                least = d
                best = { line: i, metres: p[k + 3]! + (p[k + 7]! - p[k + 3]!) * t, far: d }
              }
            }
          }
        }
      }
    }
    return best
  }

  /**
   * Points of the way from one place on the net to another, or null where there is none. `taste` makes some people prefer
   * one side of the street, others the other.
   */
  way(a: Anchor, b: Anchor, taste = 0): { raw: Raw; kerbs: Omit<Kerb, 'from' | 'to'>[] } | null {
    const raw: Raw = []
    const kerbs: Omit<Kerb, 'from' | 'to'>[] = []
    if (a.line === b.line) {
      this.piece(raw, kerbs, a.line, a.metres, b.metres)
      return { raw, kerbs }
    }
    const { best, from, seen, metres, first, to, cost, east, north, head } = this
    const round = ++this.round
    const heap: number[] = []
    const keys: number[] = []
    const goal = new Float64Array(3)
    point(this.walks, b.line, b.metres, goal)
    const push = (node: number, value: number, back: number): void => {
      if (seen[node] === round && best[node]! <= value) return
      seen[node] = round
      best[node] = value
      from[node] = back
      const key = value + Math.hypot(east[node]! - goal[0]!, north[node]! - goal[1]!) * 0.98
      let i = heap.length
      heap.push(node)
      keys.push(key)
      while (i > 0) {
        const u = (i - 1) >> 1
        if (keys[u]! <= key) break
        heap[i] = heap[u]!
        keys[i] = keys[u]!
        i = u
      }
      heap[i] = node
      keys[i] = key
    }
    const pop = (): number => {
      const top = heap[0]!
      const node = heap.pop()!
      const key = keys.pop()!
      const n = heap.length
      if (n) {
        let i = 0
        for (;;) {
          let c = i * 2 + 1
          if (c >= n) break
          if (c + 1 < n && keys[c + 1]! < keys[c]!) c++
          if (keys[c]! >= key) break
          heap[i] = heap[c]!
          keys[i] = keys[c]!
          i = c
        }
        heap[i] = node
        keys[i] = key
      }
      return top
    }
    const beside = (q: Anchor): number[] => {
      let i = head[q.line]!
      while (i + 1 < head[q.line + 1]! - 1 && metres[i + 1]! < q.metres) i++
      return i + 1 < head[q.line + 1]! ? [i, i + 1] : [i]
    }
    for (const i of beside(a)) push(i, Math.abs(metres[i]! - a.metres), -1)
    const ends = new Map(beside(b).map((i) => [i, Math.abs(metres[i]! - b.metres)]))
    let least = Infinity
    let last = -1
    const done = new Set<number>()
    while (heap.length) {
      if (keys[0]! >= least) break
      const i = pop()
      if (done.has(i)) continue
      done.add(i)
      const g = best[i]!
      const rest = ends.get(i)
      if (rest !== undefined && g + rest < least) {
        least = g + rest
        last = i
      }
      for (let k = first[i]!; k < first[i + 1]!; k++) push(to[k]!, g + cost[k]! * (taste && cost[k]! > 0 ? 1 + 0.3 * hash01(taste, Math.min(i, to[k]!), 77) : 1), i)
    }
    if (last < 0) return null
    const nodes: number[] = []
    for (let i = last; i >= 0; i = from[i]!) nodes.push(i)
    nodes.reverse()
    this.piece(raw, kerbs, a.line, a.metres, metres[nodes[0]!]!)
    for (let k = 0; k + 1 < nodes.length; k++) {
      const u = nodes[k]!
      const v = nodes[k + 1]!
      if (this.line[u] === this.line[v]) this.piece(raw, kerbs, this.line[u]!, metres[u]!, metres[v]!)
    }
    this.piece(raw, kerbs, b.line, metres[nodes[nodes.length - 1]!]!, b.metres)
    return { raw, kerbs }
  }

  /** Points of one line between two places on it. */
  private piece(raw: Raw, kerbs: Omit<Kerb, 'from' | 'to'>[], line: number, a: number, b: number): void {
    if (Math.abs(a - b) < 0.02) return
    const { walks } = this
    const p = walks.path(line)
    const half = walks.width[line]! / 2
    let mark = 0
    if (walks.kind[line] === WALK.crossing) mark = kerbs.push({ signal: walks.signal[line]!, axis: walks.axis[line]! })
    const at = new Float64Array(3)
    point(walks, line, a, at)
    raw.push(at[0]!, at[1]!, at[2]!, half, mark)
    if (b > a) {
      for (let k = 0; k < p.length; k += 4) if (p[k + 3]! > a && p[k + 3]! < b) raw.push(p[k]!, p[k + 1]!, p[k + 2]!, half, mark)
    } else for (let k = p.length - 4; k >= 0; k -= 4) if (p[k + 3]! < a && p[k + 3]! > b) raw.push(p[k]!, p[k + 1]!, p[k + 2]!, half, mark)
    point(walks, line, b, at)
    raw.push(at[0]!, at[1]!, at[2]!, half, mark)
  }

  /** The way from door to door: out of the first, along the net, up to the second. */
  route(a: Spot, b: Spot, taste = 0, reach = 60): Route | null {
    const p = this.anchor(a.east, a.north, reach)
    const q = this.anchor(b.east, b.north, reach)
    if (!p || !q) return null
    const w = this.way(p, q, taste)
    if (!w) return null
    const raw: Raw = [a.east, a.north, a.up, 0.6, 0, ...w.raw, b.east, b.north, b.up, 0.6, 0]
    return routeOf(raw, w.kerbs)
  }
}

function long(walks: Walks, i: number): number {
  const p = walks.path(i)
  return p[p.length - 1]!
}

/** East, north and up on a line. */
function point(walks: Walks, line: number, metres: number, out: Float64Array): void {
  const p = walks.path(line)
  let lo = 0
  let hi = p.length / 4 - 1
  while (hi - lo > 1) {
    const m = (lo + hi) >> 1
    if (p[m * 4 + 3]! <= metres) lo = m
    else hi = m
  }
  const a = lo * 4
  const b = hi * 4
  const k = Math.min(1, Math.max(0, (metres - p[a + 3]!) / (p[b + 3]! - p[a + 3]! || 1e-6)))
  for (let c = 0; c < 3; c++) out[c] = p[a + c]! + (p[b + c]! - p[a + c]!) * k
}
