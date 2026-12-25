/** Sidewalks, paths and crossings as a net that one finds a way through, and the way itself: a smooth line to walk along. */
import { WALK, type Walks as File } from '../city/network'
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

/** The light that rules a crossing (-1 for none), and which of its streets has to be green. */
export interface Light {
  signal: number
  axis: number
}
/** A crossing on the way: metres where it begins and ends. */
export interface Kerb extends Light {
  from: number
  to: number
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

/** Points of a way, five numbers each: east, north, up, half the width, number of the crossing + 1. */
export type Raw = number[]
export const RAW = 5
/** Two pieces of a way after one another: the crossings of the second are counted on from the first. */
export function append(raw: Raw, kerbs: Light[], more: { raw: Raw; kerbs: readonly Light[] }): void {
  const n = kerbs.length
  for (let k = 0; k < more.raw.length; k += RAW) {
    const mark = more.raw[k + 4]!
    raw.push(more.raw[k]!, more.raw[k + 1]!, more.raw[k + 2]!, more.raw[k + 3]!, mark ? mark + n : 0)
  }
  kerbs.push(...more.kerbs)
}

let P = new Float64Array(4096 * RAW)
let Q = new Float64Array(4096 * RAW)
/** Points every metre along the first n points of `a`, into `b`; the last one stays where it is. */
function sampled(a: Float64Array, n: number, b: Float64Array): number {
  let walked = 0
  let want = 0
  let m = 0
  for (let i = 0; i + 1 < n; i++) {
    const p = i * RAW
    const q = p + RAW
    const d = Math.hypot(a[q]! - a[p]!, a[q + 1]! - a[p + 1]!)
    const mark = a[p + 4] === a[q + 4] ? a[p + 4]! : 0 // inside a crossing only between two points of it
    while (want <= walked + d - 1e-6) {
      const k = (want - walked) / d
      const o = m++ * RAW
      for (let c = 0; c < 4; c++) b[o + c] = a[p + c]! + (a[q + c]! - a[p + c]!) * k
      b[o + 4] = mark
      want++
    }
    walked += d
  }
  const end = (n - 1) * RAW
  if (m > 1 && Math.hypot(b[(m - 1) * RAW]! - a[end]!, b[(m - 1) * RAW + 1]! - a[end + 1]!) < 0.2) m--
  for (let c = 0; c < RAW; c++) b[m * RAW + c] = a[end + c]!
  return m + 1
}

/** Turns points into a line that a person would walk: corners rounded, one sample a metre. */
export function routeOf(raw: Raw, kerbs: readonly Light[] = [], rounds = 2): Route {
  // Room for a point a metre
  let need = raw.length / RAW + 8
  for (let i = RAW; i < raw.length; i += RAW) need += Math.hypot(raw[i]! - raw[i - RAW]!, raw[i + 1]! - raw[i - RAW + 1]!) + 1
  if (need * RAW > P.length) {
    P = new Float64Array(Math.ceil(need * 1.5) * RAW)
    Q = new Float64Array(P.length)
  }
  let n = 0
  for (let i = 0; i < raw.length; i += RAW) {
    const o = n * RAW
    if (n && Math.hypot(raw[i]! - P[o - RAW]!, raw[i + 1]! - P[o - RAW + 1]!) < 0.05) {
      P[o - 1] = Math.max(P[o - 1]!, raw[i + 4]!)
      continue
    }
    for (let k = 0; k < RAW; k++) P[o + k] = raw[i + k]!
    n++
  }
  if (n === 1) {
    for (let k = 0; k < RAW; k++) P[RAW + k] = P[k]! + (k ? 0 : 0.05)
    n = 2
  }
  n = sampled(P, n, Q)
  for (let r = 0; r < rounds; r++) {
    ;[P, Q] = [Q, P]
    Q.set(P.subarray(0, n * RAW))
    for (let i = RAW; i < (n - 1) * RAW; i += RAW) for (let k = 0; k < 4; k++) Q[i + k] = (P[i - RAW + k]! + 2 * P[i + k]! + P[i + RAW + k]!) / 4
  }
  n = sampled(Q, n, P)
  const out: Route = { length: 0, east: new Float32Array(n), north: new Float32Array(n), up: new Float32Array(n), turn: new Float32Array(n), half: new Float32Array(n), kerbs: [] }
  let last = -1
  for (let i = 0; i < n; i++) {
    out.east[i] = P[i * RAW]!
    out.north[i] = P[i * RAW + 1]!
    out.up[i] = P[i * RAW + 2]!
    let least = 9
    let sum = 0
    let many = 0
    for (let k = Math.max(0, i - 2); k <= Math.min(n - 1, i + 2); k++) {
      const h = P[k * RAW + 3]!
      if (h < least) least = h
      sum += h
      many++
    }
    out.half[i] = (least + sum / many) / 2
    const crossing = Math.round(P[i * RAW + 4]!) - 1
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

/** What the net needs to know of the sidewalks: one file of them, or several joined. */
export type Walks = Pick<File, 'count' | 'kind' | 'width' | 'signal' | 'axis' | 'joints' | 'path'>

/** Two files as one: the ends of the lines of the second are tied to what lies next to them in the first. */
export function joined(a: Walks, b: Walks, reach = 9): Walks {
  const both = (x: ArrayLike<number>, y: ArrayLike<number>, shift = 0): Float32Array => {
    const out = new Float32Array(x.length + y.length)
    out.set(x)
    for (let i = 0; i < y.length; i++) out[x.length + i] = y[i]! + shift
    return out
  }
  const extra: number[][] = []
  const map = new Lines(a)
  const end = new Float64Array(3)
  for (let i = 0; i < b.count; i++) {
    if (b.kind[i] === WALK.crossing) continue
    for (const s of [0, long(b, i)]) {
      point(b, i, s, end)
      const q = map.anchor(end[0]!, end[1]!, reach)
      if (q) extra.push([q.line, q.metres, i, s])
    }
  }
  const k = (c: number): number[] => extra.map((e) => e[c]!)
  return {
    count: a.count + b.count,
    kind: both(a.kind, b.kind),
    width: both(a.width, b.width),
    signal: Int32Array.from([...a.signal, ...b.signal]),
    axis: both(a.axis, b.axis),
    joints: {
      a: both(both(a.joints.a, b.joints.a, a.count), k(0)),
      sa: both(both(a.joints.sa, b.joints.sa), k(1)),
      b: both(both(a.joints.b, b.joints.b, a.count), k(2), a.count),
      sb: both(both(a.joints.sb, b.joints.sb), k(3)),
      count: a.joints.count + b.joints.count + extra.length,
    },
    path: (i) => (i < a.count ? a.path(i) : b.path(i - a.count)),
  }
}

/** Parks, where a gap between two paths is a few steps over the lawn and no street: east, north, reach. */
const LAWNS: readonly (readonly [number, number, number])[] = [
  [-280, -960, 720],
  [90, 320, 700],
  [6020, 340, 800],
  [3370, -11000, 470],
]
/** Metres of path that a piece of the net needs before anybody sets out on it. */
const WORTH = 900

/**
 * The map leaves gaps where one path ends a few steps before the next. This ties loose pieces to their neighbours by the
 * shortest gaps first, but not across a street, and says how much path each line belongs to.
 */
export function welded(walks: Walks, lines = new Lines(walks)): { walks: Walks; worth: Float32Array } {
  const { joints, count } = walks
  const up = Int32Array.from({ length: count }, (_, i) => i)
  const top = (i: number): number => {
    while (up[i] !== i) i = up[i] = up[up[i]!]!
    return i
  }
  const size = Float32Array.from({ length: count }, (_, i) => long(walks, i))
  const tie = (a: number, b: number): void => {
    const [x, y] = [top(a), top(b)]
    if (x === y) return
    up[y] = x
    size[x]! += size[y]!
  }
  for (let k = 0; k < joints.count; k++) tie(joints.a[k]!, joints.b[k]!)
  const extra: number[][] = []
  const at = new Float64Array(3)
  for (let round = 0; round < 3; round++) {
    const found: { far: number; row: number[] }[] = []
    for (let i = 0; i < count; i++) {
      if (walks.kind[i] === WALK.crossing || size[top(i)]! > 20000) continue
      for (const s of [0, long(walks, i)]) {
        point(walks, i, s, at)
        const [e, n] = [at[0]!, at[1]!]
        const own = top(i)
        const q = lines.anchor(e, n, LAWNS.some(([x, y, r]) => Math.hypot(e - x, n - y) < r) ? 45 : 8, (l) => top(l) !== own)
        if (!q) continue
        point(walks, q.line, q.metres, at)
        found.push({ far: q.far, row: [i, s, q.line, q.metres] })
      }
    }
    if (!found.length) break
    for (const { row } of found.sort((a, b) => a.far - b.far)) {
      if (top(row[0]!) === top(row[2]!)) continue
      tie(row[0]!, row[2]!)
      extra.push(row)
    }
  }
  const more = (v: ArrayLike<number>, c: number): Float32Array => Float32Array.from([...Array.from(v), ...extra.map((e) => e[c]!)])
  return {
    walks: { ...walks, path: (i) => walks.path(i), joints: { a: more(joints.a, 0), sa: more(joints.sa, 1), b: more(joints.b, 2), sb: more(joints.sb, 3), count: joints.count + extra.length } },
    worth: Float32Array.from({ length: count }, (_, i) => size[top(i)]!),
  }
}

const CELL = 24

/** Finds the line next to a place. */
class Lines {
  private readonly cells = new Map<number, number[]>()

  constructor(readonly walks: Walks) {
    for (let i = 0; i < walks.count; i++) {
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

  /** The nearest sidewalk or path, of those that `use` allows. */
  anchor(e: number, n: number, reach = 60, use?: (line: number) => boolean): Anchor | null {
    let best: Anchor | null = null
    let least = reach
    const rings = Math.ceil(reach / CELL)
    for (let r = 0; r <= rings; r++) {
      // Whatever lies further out cannot be nearer than what has been found
      if (best && least < (r - 1) * CELL) break
      for (let x = -r; x <= r; x++) {
        for (let y = -r; y <= r; y++) {
          if (Math.max(Math.abs(x), Math.abs(y)) !== r) continue
          const list = this.cells.get(this.cell(e + x * CELL, n + y * CELL))
          if (!list) continue
          for (const i of list) {
            if (use && !use(i)) continue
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
}

/** How somebody chooses a way: along the paths of a park, or without stairs because of a bicycle. */
export const STROLL = 9
export const WHEELS = 10

/** Main Street has no cars between Peabody Place and the Civic Center: people go a little out of their way to walk there. */
const MALL = { from: [528, -384], to: [746, 333], wide: 15, worth: 0.7 } as const
function mall(walks: Walks, line: number): boolean {
  const p = walks.path(line)
  const [e, n] = [MALL.to[0] - MALL.from[0], MALL.to[1] - MALL.from[1]]
  const length = Math.hypot(e, n)
  for (const k of [0, p.length - 4]) {
    const [x, y] = [p[k]! - MALL.from[0], p[k + 1]! - MALL.from[1]]
    const along = (x * e + y * n) / length
    if (along < -20 || along > length + 20 || Math.abs(x * n - y * e) / length > MALL.wide) return false
  }
  return true
}

export class Net {
  readonly walks: Walks
  private readonly lines: Lines
  private readonly worth: Float32Array
  /** What a metre of each line feels like. */
  private readonly feels: Float32Array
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
  private readonly best: Float32Array
  private readonly from: Int32Array
  /** Round in which a node was seen, and in which it was done with. */
  private readonly seen: Int32Array
  private readonly done: Int32Array
  private round = 0
  private heap = new Int32Array(4096)
  private keys = new Float32Array(4096)

  constructor(raw: Walks) {
    this.lines = new Lines(raw)
    const { walks, worth } = welded(raw, this.lines)
    this.walks = walks
    this.worth = worth
    const { joints, count } = walks
    this.feels = Float32Array.from({ length: count }, (_, i) => (walks.kind[i] === WALK.steps ? 1.25 : mall(walks, i) ? MALL.worth : 1))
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
    const n = line.length
    this.head[count] = n
    this.line = Int32Array.from(line)
    this.metres = Float32Array.from(metres)
    this.east = new Float32Array(n)
    this.north = new Float32Array(n)
    const room = n + joints.count
    const [A, B, C] = [new Int32Array(room), new Int32Array(room), new Float32Array(room)]
    let links = 0
    const link = (a: number, b: number, c: number): void => {
      A[links] = a
      B[links] = b
      C[links++] = c
    }
    const at = new Float64Array(3)
    for (let i = 0; i < n; i++) {
      point(walks, line[i]!, metres[i]!, at)
      this.east[i] = at[0]!
      this.north[i] = at[1]!
      if (i + 1 < n && line[i + 1] === line[i]) link(i, i + 1, this.price(line[i]!, metres[i + 1]! - metres[i]!))
    }
    for (let k = 0; k < joints.count; k++) link(this.node(joints.a[k]!, joints.sa[k]!), this.node(joints.b[k]!, joints.sb[k]!), 0)
    const deg = new Int32Array(n + 1)
    for (let k = 0; k < links; k++) {
      deg[A[k]! + 1]!++
      deg[B[k]! + 1]!++
    }
    for (let i = 0; i < n; i++) deg[i + 1]! += deg[i]!
    this.first = deg.slice()
    this.to = new Int32Array(links * 2)
    this.cost = new Float32Array(links * 2)
    for (let k = 0; k < links; k++) {
      const [a, b] = [A[k]!, B[k]!]
      this.to[deg[a]!] = b
      this.cost[deg[a]!++] = C[k]!
      this.to[deg[b]!] = a
      this.cost[deg[b]!++] = C[k]!
    }
    this.best = new Float32Array(n)
    this.from = new Int32Array(n)
    this.seen = new Int32Array(n)
    this.done = new Int32Array(n)
  }

  anchor(e: number, n: number, reach = 60): Anchor | null {
    return this.lines.anchor(e, n, reach, (line) => this.worth[line]! > WORTH)
  }

  /** What a piece of a line costs in metres: nobody likes to wait at a light or to climb. */
  private price(line: number, metres: number): number {
    const kind = this.walks.kind[line]!
    return metres * this.feels[line]! + (kind === WALK.crossing ? ((this.walks.signal[line]! >= 0 ? 9 : 16) * metres) / Math.max(long(this.walks, line), 1) : 0)
  }

  private node(line: number, metres: number): number {
    let best = this.head[line]!
    for (let i = best; i < this.head[line + 1]!; i++) if (Math.abs(this.metres[i]! - metres) < Math.abs(this.metres[best]! - metres)) best = i
    return best
  }

  /** The nodes on both sides of a place on a line. */
  private beside(q: Anchor): [number, number] {
    let i = this.head[q.line]!
    const end = this.head[q.line + 1]! - 1
    while (i + 1 < end && this.metres[i + 1]! < q.metres) i++
    return [i, Math.min(i + 1, end)]
  }

  /**
   * Points of the way from one place on the net to another, or null where there is none. `taste` makes some people prefer
   * one side of the street, others the other; with `STROLL` they take the paths of a park rather than the street beside it.
   */
  way(a: Anchor, b: Anchor, taste = 0): { raw: Raw; kerbs: Light[] } | null {
    const raw: Raw = []
    const kerbs: Light[] = []
    if (a.line === b.line) {
      this.piece(raw, kerbs, a.line, a.metres, b.metres)
      return { raw, kerbs }
    }
    const { best, from, seen, done, metres, first, to, cost, east, north, line, walks } = this
    const round = ++this.round
    let { heap, keys } = this
    let size = 0
    const goal = new Float64Array(3)
    point(this.walks, b.line, b.metres, goal)
    const [ge, gn] = [goal[0]!, goal[1]!]
    const push = (node: number, value: number, back: number): void => {
      if (seen[node] === round && best[node]! <= value) return
      seen[node] = round
      best[node] = value
      from[node] = back
      // A little greedy: nobody walks the shortest way of all, and it is found much sooner
      const key = value + Math.hypot(east[node]! - ge, north[node]! - gn) * 1.12
      if (size === heap.length) {
        this.heap = new Int32Array(size * 2)
        this.keys = new Float32Array(size * 2)
        this.heap.set(heap)
        this.keys.set(keys)
        heap = this.heap
        keys = this.keys
      }
      let i = size++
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
      const node = heap[--size]!
      const key = keys[size]!
      let i = 0
      for (;;) {
        let c = i * 2 + 1
        if (c >= size) break
        if (c + 1 < size && keys[c + 1]! < keys[c]!) c++
        if (keys[c]! >= key) break
        heap[i] = heap[c]!
        keys[i] = keys[c]!
        i = c
      }
      heap[i] = node
      keys[i] = key
      return top
    }
    for (const i of this.beside(a)) push(i, Math.abs(metres[i]! - a.metres), -1)
    const [e0, e1] = this.beside(b)
    let least = Infinity
    let last = -1
    while (size) {
      if (keys[0]! >= least) break
      const i = pop()
      if (done[i] === round) continue
      done[i] = round
      const g = best[i]!
      if (i === e0 || i === e1) {
        const all = g + Math.abs(metres[i]! - b.metres)
        if (all < least) {
          least = all
          last = i
        }
      }
      for (let k = first[i]!; k < first[i + 1]!; k++) {
        const c = cost[k]!
        const more = !taste || c === 0 ? 1 : taste >= STROLL ? (walks.kind[line[i]!] === WALK.sidewalk ? 2.6 : taste === WHEELS && walks.kind[line[i]!] === WALK.steps ? 40 : 1) : 1 + 0.3 * hash01(taste, Math.min(i, to[k]!), 77)
        push(to[k]!, g + c * more, i)
      }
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

  /** How far places are on foot from some starting points: metres, or Infinity beyond `most`. */
  reach(starts: readonly Spot[], most: number): (to: Spot) => number {
    const far = new Float32Array(this.line.length).fill(Infinity)
    const { metres, first, to, cost } = this
    let ring: number[] = []
    const visit = (i: number, d: number): void => {
      if (d < far[i]! && d < most) {
        far[i] = d
        ring.push(i)
      }
    }
    for (const s of starts) {
      const a = this.anchor(s.east, s.north, 90)
      if (a) for (const i of this.beside(a)) visit(i, Math.abs(metres[i]! - a.metres))
    }
    // Not in order of distance, but until nothing gets nearer any more
    while (ring.length) {
      const now = ring
      ring = []
      for (const i of now) for (let k = first[i]!; k < first[i + 1]!; k++) visit(to[k]!, far[i]! + cost[k]!)
    }
    return (p) => {
      const a = this.anchor(p.east, p.north, 90)
      return a ? Math.min(...this.beside(a).map((i) => far[i]! + Math.abs(metres[i]! - a.metres))) + a.far : Infinity
    }
  }

  /** Points of one line between two places on it. */
  private piece(raw: Raw, kerbs: Light[], line: number, a: number, b: number): void {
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
    const w = p && q && this.way(p, q, taste)
    return w && routeOf([a.east, a.north, a.up, 0.6, 0, ...w.raw, b.east, b.north, b.up, 0.6, 0], w.kerbs)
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
