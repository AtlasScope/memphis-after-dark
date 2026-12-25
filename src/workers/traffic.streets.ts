/**
 * The streets as the simulation sees them: only what trips use, cut into pieces. A piece is a lane, a part of a lane on one
 * of the river bridges, or the curve from one lane to the next. Pieces come back as evenly spaced points, so that finding a
 * place on one is a multiplication and not a search.
 */
import { CONTROL, LIGHT, lengthOfPath, placeOnPath, TURN, type Columns, type Network, type Path } from '../city/network'
import type { Lane as BridgeLane } from '../city/crossings'

/** Everything the page needs to put a vehicle on its street. */
export interface Course {
  /** Pieces below this number are lanes, the others the curves between them. */
  lanes: number
  /** First point of each piece, with the end at the end. */
  first: Int32Array
  /** Metres between two points of a piece, and its length. */
  step: Float32Array
  length: Float32Array
  /** East, up, minus north. */
  points: Float32Array
  /** Turn made on a piece, see `TURN`, 0 on lanes. */
  turn: Uint8Array
  /** Street of the network, or minus one minus the number of the bridge lane. */
  street: Int32Array
  /** Segments of route r: segFirst[r] to segFirst[r + 1]. */
  segFirst: Int32Array
  segPiece: Int32Array
  /** Where on the piece the segment begins, and metres driven until there. */
  segFrom: Float32Array
  segAt: Float32Array
  /** Where on the piece the segment ends. */
  segTo: Float32Array
  /** Length of each route. */
  routeLength: Float32Array
  /** 1 for routes that come from outside, plus 2 for those that lead there. */
  ends: Uint8Array
  /** 1 for routes that lead to the middle of the city, 2 for those that lead away from it, 0 for the others. */
  toward: Uint8Array
}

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

export interface Streets extends Course {
  /** Number of each lane in the network; the lanes of the river bridges come after all of those. */
  lane: Int32Array
  rules: Rules
  routes: Routes
}

export interface Routes {
  count: number
  /** Where the ways of the buses begin: before them come those of the cars, behind them those of carriages and pedicabs. */
  buses: number
  weight: Float32Array
  toward: Uint8Array
  kind: Uint8Array
  bridge: Uint8Array
  closed: Uint8Array
  su: Float32Array
  comb: Float32Array
  /** For the ways over a bridge: how many of its trailers go this way, 1 on average and 0 where a corner is too tight for them. */
  rigs: Float32Array
  come: Float32Array
  go: Float32Array
  ends: Uint8Array
}

const G = 9.81
/** Sideways push that drivers accept in a bend, metres a second squared. */
const PUSH = 0.25 * G
/** How fast a car takes the tightest corner that a tractor with a trailer still turns into, metres a second: 11 m of radius. */
const CORNER = Math.sqrt(PUSH * 11)

/** Metres between points, by how much a line bends within that distance. */
function spacing(p: Path): number {
  let bend = 0
  let last = NaN
  for (let i = 4; i < p.length; i += 4) {
    const d = p[i + 3]! - p[i - 1]!
    if (d < 0.05) continue
    const h = Math.atan2(p[i]! - p[i - 4]!, p[i + 1]! - p[i - 3]!)
    if (!Number.isNaN(last)) {
      let t = Math.abs(h - last)
      if (t > Math.PI) t = 2 * Math.PI - t
      bend = Math.max(bend, t / Math.min(Math.max(d, 2), 20))
    }
    last = h
  }
  // The chord of a bend may miss the arc by five centimetres
  return bend < 1e-4 ? 12 : Math.min(12, Math.max(1.2, Math.sqrt(0.4 / bend)))
}

/** Lines of the bridge in the form of the network. */
function pathOf(l: BridgeLane, from: number, to: number): Path {
  const n = l.points.length
  const all = new Float32Array(n * 4)
  for (let i = 0; i < n; i++) {
    const q = l.points[i]!
    all[i * 4] = q[0]
    all[i * 4 + 1] = q[1]
    all[i * 4 + 2] = q[2]
    if (i) all[i * 4 + 3] = all[i * 4 - 1]! + Math.hypot(q[0] - all[i * 4 - 4]!, q[1] - all[i * 4 - 3]!, q[2] - all[i * 4 - 2]!)
  }
  return between(all, from, to)
}

const spot = { east: 0, north: 0, up: 0, heading: 0, slope: 0 }
function cut(p: Path, at: readonly number[]): Path {
  const out = new Float32Array(at.length * 4)
  at.forEach((s, i) => {
    placeOnPath(p, s, spot)
    out[i * 4] = spot.east
    out[i * 4 + 1] = spot.north
    out[i * 4 + 2] = spot.up
  })
  return remeasure(out)
}

function remeasure(p: Path): Path {
  p[3] = 0
  for (let i = 4; i < p.length; i += 4) p[i + 3] = p[i - 1]! + Math.hypot(p[i]! - p[i - 4]!, p[i + 1]! - p[i - 3]!, p[i + 2]! - p[i - 2]!)
  return p
}

/** The part of a path from one metre to another. */
export function between(p: Path, from: number, to: number): Path {
  const at = [from]
  for (let i = 3; i < p.length; i += 4) if (p[i]! > from + 0.05 && p[i]! < to - 0.05) at.push(p[i]!)
  at.push(to)
  return cut(p, at)
}

/** A place on a path or straight on beyond either end. */
function beyond(p: Path, s: number, out: [number, number, number]): void {
  const L = lengthOfPath(p)
  const q = Math.min(L, Math.max(0, s))
  placeOnPath(p, q, spot)
  const d = s - q
  out[0] = spot.east + Math.sin(spot.heading) * d
  out[1] = spot.north + Math.cos(spot.heading) * d
  out[2] = spot.up + spot.slope * d
}

/** Where two surveys meet a lane's width apart: leaves the first line some metres before its end and swings over to the second. */
function swing(a: Path, b: Path): { path: Path; leave: number; enter: number } {
  const la = lengthOfPath(a)
  const lb = lengthOfPath(b)
  const from = placeOnPath(a, la)
  const x = b[0]! - from.east
  const y = b[1]! - from.north
  const far = x * Math.sin(from.heading) + y * Math.cos(from.heading)
  const side = Math.abs(x * Math.cos(from.heading) - y * Math.sin(from.heading))
  if (Math.hypot(x, y) < 0.7) {
    const path = new Float32Array([from.east, from.north, from.up, 0, b[0]!, b[1]!, b[2]!, 0])
    return { path: remeasure(path), leave: la, enter: 0 }
  }
  const cutA = Math.min(la * 0.6, 12 + side * 8, 75)
  const enter = Math.min(lb * 0.4, 6 + side * 4, 40)
  const S = Math.max(cutA + far + enter, 6)
  const n = Math.min(40, Math.max(6, Math.ceil(S / 4)))
  const out = new Float32Array((n + 1) * 4)
  const p: [number, number, number] = [0, 0, 0]
  const q: [number, number, number] = [0, 0, 0]
  for (let i = 0; i <= n; i++) {
    const u = i / n
    beyond(a, la - cutA + S * u, p)
    beyond(b, enter - S * (1 - u), q)
    const w = u * u * (3 - 2 * u)
    for (let k = 0; k < 3; k++) out[i * 4 + k] = p[k as 0]! * (1 - w) + q[k as 0]! * w
  }
  return { path: remeasure(out), leave: la - cutA, enter }
}

/** Lines whose tightest bend has less radius than this, metres, are drawn with corners on the map. */
const ROUND = 6

/**
 * Takes the corners out of a lane. The map draws alleys and drives with sharp corners, but nobody can drive round one:
 * every point becomes the mean of four metres of the way before and behind it. The ends stay where they are.
 */
function rounded(p: Path): Path {
  const L = lengthOfPath(p)
  if (L < 4 || sharpest(p) > ROUND) return p
  const n = Math.ceil(L / 0.5)
  const d = L / n
  const sum = new Float64Array((n + 2) * 3)
  for (let i = 0; i <= n; i++) {
    const q = placeOnPath(p, i * d, spot)
    sum[i * 3 + 3] = sum[i * 3]! + q.east
    sum[i * 3 + 4] = sum[i * 3 + 1]! + q.north
    sum[i * 3 + 5] = sum[i * 3 + 2]! + q.up
  }
  const out = new Float32Array((n + 1) * 4)
  for (let i = 0; i <= n; i++) {
    const k = Math.min(8, i, n - i)
    for (let c = 0; c < 3; c++) out[i * 4 + c] = (sum[(i + k + 1) * 3 + c]! - sum[(i - k) * 3 + c]!) / (2 * k + 1)
  }
  return remeasure(out)
}

/** Radius of the tightest bend of a line, metres, seen over three metres. */
function sharpest(p: Path): number {
  const L = lengthOfPath(p)
  let least = Infinity
  let from = 0
  // Directions of the pieces of the line, and those that lie within three metres of each other
  for (let i = 4; i < p.length; i += 4) {
    if (p[i + 3]! - p[i - 1]! < 0.05) continue
    const h = Math.atan2(p[i]! - p[i - 4]!, p[i + 1]! - p[i - 3]!)
    while (from < i - 4 && p[i - 1]! - p[from + 7]! > 3) from += 4
    for (let j = from; j < i - 4; j += 4) {
      if (p[j + 7]! - p[j + 3]! < 0.05) continue
      let t = Math.abs(h - Math.atan2(p[j + 4]! - p[j]!, p[j + 5]! - p[j + 1]!))
      if (t > Math.PI) t = 2 * Math.PI - t
      if (t > 0.3) least = Math.min(least, 3 / t)
    }
  }
  return L < 4 ? Infinity : least
}

/** Radius of the way that a car takes around a corner, metres: to the right and to the left. */
const CORNERS = [6.2, 9] as const

/**
 * The way from one lane into the next. The lanes of the map end where the pieces of the streets end: some centimetres too
 * late, a lane's width aside, or so that the corner between them has no room for a turn. A driver swings over early, cuts
 * into the next lane behind its beginning and never goes backwards. `early` is how many metres before its end he may leave
 * his own lane: none where there is a line to stop at.
 */
export function joint(a: Path, b: Path, early: number): { path: Path; leave: number; enter: number } {
  const la = lengthOfPath(a)
  const lb = lengthOfPath(b)
  const end = placeOnPath(a, la)
  const start = placeOnPath(b, 0)
  let turn = start.heading - end.heading
  turn -= 2 * Math.PI * Math.round(turn / (2 * Math.PI))
  const x = start.east - end.east
  const y = start.north - end.north
  const [ax, ay, bx, by] = [Math.sin(end.heading), Math.cos(end.heading), Math.sin(start.heading), Math.cos(start.heading)]
  const sharp = Math.abs(turn)
  let cut = 0
  let enter = 0
  let u = 0
  let v = 0
  if (sharp < 0.35) {
    // Straight on, perhaps with a step to the side
    const side = Math.abs(x * ay - y * ax)
    const more = Math.max(0, (side < 0.35 ? 1.5 : Math.min(8 + 8 * side, 45)) - (x * ax + y * ay))
    cut = Math.min(more * 0.5, early)
    enter = Math.min(more - cut, 0.4 * lb)
  } else if (sharp < 2.7) {
    // Metres to the point where both directions meet, and what the turn needs of them
    const cross = ax * by - ay * bx
    const need = CORNERS[turn > 0 ? 0 : 1] * Math.tan(sharp / 2)
    u = (x * by - y * bx) / cross
    v = (y * ax - x * ay) / cross
    cut = Math.min(Math.max(need - u, 0), early)
    enter = Math.min(Math.max(need - v, 0), 0.45 * lb)
    // Where there is too little room before the corner he swings wide
    u = Math.max(u + cut, need)
    v = Math.max(v + enter, need)
  }
  const p = placeOnPath(a, la - cut)
  const q = placeOnPath(b, enter)
  const far = Math.hypot(q.east - p.east, q.north - p.north)
  // Handles: a circle where both ends are equally far from the corner
  const k = u > 0 ? ((4 / 3) * Math.tan(sharp / 4)) / Math.tan(sharp / 2) : 0
  const h = u > 0 ? Math.min(u * k, far) : sharp < 2.7 ? 0.4 * far : Math.max(0.7 * far, 4)
  const g = u > 0 ? Math.min(v * k, far) : h
  const n = far < 0.05 ? 1 : Math.min(40, Math.max(2, Math.ceil(sharp / 0.1), Math.ceil(far / 3)))
  const out = new Float32Array((n + 1) * 4)
  const [px, py, qx, qy] = [Math.sin(p.heading), Math.cos(p.heading), Math.sin(q.heading), Math.cos(q.heading)]
  for (let i = 0; i <= n; i++) {
    const t = i / n
    const r = 1 - t
    const w1 = 3 * r * r * t
    const w2 = 3 * r * t * t
    const w0 = r * r * r + w1
    const w3 = t * t * t + w2
    out[i * 4] = p.east * w0 + q.east * w3 + px * h * w1 - qx * g * w2
    out[i * 4 + 1] = p.north * w0 + q.north * w3 + py * h * w1 - qy * g * w2
    out[i * 4 + 2] = p.up * w0 + q.up * w3 + p.slope * h * w1 - q.slope * g * w2
  }
  return { path: remeasure(out), leave: la - cut, enter }
}

/** A turn from the end of one line into the beginning of another, for those that the network does not know. */
export function bend(a: Path, b: Path): Path {
  const from = placeOnPath(a, lengthOfPath(a))
  const [x0, y0, z0, h0] = [from.east, from.north, from.up, from.heading]
  const h1 = placeOnPath(b, 0.5).heading
  const reach = Math.hypot(b[0]! - x0, b[1]! - y0) * (0.36 + 0.1 * Math.abs(Math.sin((h1 - h0) / 2)))
  const x1 = x0 + Math.sin(h0) * reach
  const y1 = y0 + Math.cos(h0) * reach
  const x2 = b[0]! - Math.sin(h1) * reach
  const y2 = b[1]! - Math.cos(h1) * reach
  const n = 14
  const out = new Float32Array((n + 1) * 4)
  for (let i = 0; i <= n; i++) {
    const u = i / n
    const v = 1 - u
    const [p, q, r, t] = [v * v * v, 3 * v * v * u, 3 * v * u * u, u * u * u]
    out[i * 4] = p * x0 + q * x1 + r * x2 + t * b[0]!
    out[i * 4 + 1] = p * y0 + q * y1 + r * y2 + t * b[1]!
    out[i * 4 + 2] = z0 + (b[2]! - z0) * u * u * (3 - 2 * u)
  }
  return remeasure(out)
}

/** Largest speed a line allows through its bends. */
function bendSpeed(p: Path): number {
  let least = Infinity
  const L = lengthOfPath(p)
  if (L < 3) return Infinity
  const reach = Math.min(5, L / 3)
  const n = Math.max(2, Math.ceil(L / reach))
  let h0 = NaN
  for (let i = 0; i < n; i++) {
    const a = placeOnPath(p, (L * i) / n)
    const ae = a.east
    const an = a.north
    const b = placeOnPath(p, (L * (i + 1)) / n)
    const h = Math.atan2(b.east - ae, b.north - an)
    if (!Number.isNaN(h0)) {
      let t = Math.abs(h - h0)
      if (t > Math.PI) t = 2 * Math.PI - t
      if (t > 0.02) least = Math.min(least, L / n / t)
    }
    h0 = h
  }
  return least === Infinity ? Infinity : Math.max(2.6, Math.sqrt(PUSH * least))
}

export function buildStreets(net: Network, file: Columns, bridges: readonly BridgeLane[]): Streets {
  const N = net.lane.count
  const partLane = file.get('piece.lane')
  const partFrom = file.get('piece.from')
  const partTo = file.get('piece.to')
  const joinA = file.get('join.a')
  const joinB = file.get('join.b')
  const nodes = N + partLane.length
  // Joins of each lane follow the links that the network itself has
  const joins = new Map<number, number[]>()
  for (let j = 0; j < joinA.length; j++) {
    const list = joins.get(joinA[j]!)
    if (list) list.push(j)
    else joins.set(joinA[j]!, [j])
  }
  const rFirst = file.get('route.first')
  const rSteps = file.get('route.steps')
  const step = file.get('step')
  const R = rFirst.length

  // First pass: which lanes and links are used
  const laneOf = new Int32Array(nodes).fill(-1)
  const linkOf = new Int32Array(net.link.count + joinA.length).fill(-1)
  const lanes: number[] = []
  const links: number[] = []
  const chainLane = new Int32Array(step.length)
  const chainLink = new Int32Array(step.length)
  const use = (node: number): void => {
    if (laneOf[node]! < 0) {
      laneOf[node] = lanes.length
      lanes.push(node)
    }
  }
  for (let r = 0, k = 0; r < R; r++) {
    let at = rFirst[r]!
    use(at)
    for (let i = 0; i < rSteps[r]!; i++, k++) {
      const o = step[k]!
      const own = at < N ? net.link.first[at + 1]! - net.link.first[at]! : 0
      const link = o < own ? net.link.first[at]! + o : net.link.count + joins.get(at)![o - own]!
      if (linkOf[link]! < 0) {
        linkOf[link] = links.length
        links.push(link)
      }
      at = link < net.link.count ? net.link.to[link]! : joinB[link - net.link.count]!
      use(at)
      chainLink[k] = linkOf[link]!
      chainLane[k] = laneOf[at]!
    }
  }

  const nl = lanes.length
  const count = nl + links.length
  const paths = Array.from<Path>({ length: count })
  const limit = new Float32Array(count)
  const bent = new Float32Array(count).fill(99)
  const street = new Int32Array(count)
  const turn = new Uint8Array(count)
  const control = new Uint8Array(count)
  const signal = new Int32Array(count).fill(-1)
  const axis = new Uint8Array(count)
  const leave = new Float32Array(links.length)
  const enter = new Float32Array(links.length)
  const from = new Int32Array(links.length)
  const to = new Int32Array(links.length)
  const junction = new Int32Array(links.length)
  lanes.forEach((node, i) => {
    if (node < N) {
      paths[i] = rounded(net.lanePath(node))
      limit[i] = Math.max(net.speed(node), 2.5)
      street[i] = net.lane.street[node]!
      control[i] = net.lane.control[node]!
      signal[i] = net.lane.signal[node]!
      axis[i] = net.lane.axis[node]!
    } else {
      const l = bridges[partLane[node - N]!]!
      paths[i] = pathOf(l, partFrom[node - N]!, partTo[node - N]!)
      limit[i] = l.mph * 0.44704
      street[i] = -1 - partLane[node - N]!
    }
    limit[i] = Math.min(limit[i]!, bendSpeed(paths[i]!))
  })
  const weight = Float32Array.from(file.get('route.weight'))
  const daily = new Float32Array(nl)
  for (let r = 0, k = 0; r < R; r++) {
    daily[laneOf[rFirst[r]!]!]! += weight[r]!
    for (let i = 0; i < rSteps[r]!; i++, k++) daily[chainLane[k]!]! += weight[r]!
  }
  settle(net, lanes, control, paths, daily)
  /** Junction at which a lane ends. */
  const node = (lane: number): number => {
    const s = net.lane.street[lane]!
    return net.lane.back[lane] ? net.street.from[s]! : net.street.to[s]!
  }
  const rails = levelCrossings(net, lanes, paths, N, nl)
  links.forEach((link, k) => {
    const i = nl + k
    const own = link < net.link.count
    const a = own ? net.link.from[link]! : joinA[link - net.link.count]!
    const b = own ? net.link.to[link]! : joinB[link - net.link.count]!
    from[k] = laneOf[a]!
    to[k] = laneOf[b]!
    const A = paths[laneOf[a]!]!
    const B = paths[laneOf[b]!]!
    if (a < N && b < N) {
      const j = from[k]!
      const L = lengthOfPath(A)
      const w = joint(A, B, control[j] === CONTROL.free ? Math.max(0, Math.min(0.5 * L, rails.gate[j]! < 0 ? L : L - rails.gateAt[j]! - 6)) : 0)
      paths[i] = w.path
      leave[k] = w.leave
      enter[k] = w.enter
      junction[k] = node(a)
      if (own) turn[i] = net.link.turn[link]!
      else {
        // Only a bus turns here
        const by = placeOnPath(B, 0.5).heading - placeOnPath(A, lengthOfPath(A)).heading
        turn[i] = Math.cos(by) > 0.8 ? TURN.through : Math.sin(by) > 0 ? TURN.right : TURN.left
      }
    } else {
      const w = swing(A, B)
      paths[i] = w.path
      turn[i] = TURN.on
      leave[k] = w.leave
      enter[k] = w.enter
      junction[k] = 1e7 + b
    }
    street[i] = street[to[k]!]!
    bent[i] = bendSpeed(paths[i]!)
    limit[i] = Math.min(Math.max(limit[from[k]!]!, limit[to[k]!]!), bent[i]!, turn[i] === TURN.left ? 7.5 : turn[i] === TURN.right ? 5.5 : turn[i] === TURN.back ? 3 : Infinity)
  })

  // Even points
  const first = new Int32Array(count + 1)
  const every = new Float32Array(count)
  const length = new Float32Array(count)
  for (let i = 0; i < count; i++) {
    const L = Math.max(lengthOfPath(paths[i]!), 0.05)
    const n = Math.max(1, Math.ceil(L / (i < nl ? spacing(paths[i]!) : Math.min(0.62 * spacing(paths[i]!), 3))))
    length[i] = L
    every[i] = L / n
    first[i + 1] = first[i]! + n + 1
  }
  const points = new Float32Array(first[count]! * 3)
  for (let i = 0; i < count; i++) {
    const p = paths[i]!
    for (let j = first[i]!, m = 0; j < first[i + 1]!; j++, m++) {
      placeOnPath(p, m * every[i]!, spot)
      points[j * 3] = spot.east
      points[j * 3 + 1] = spot.up
      points[j * 3 + 2] = -spot.north
    }
  }

  // Routes as segments
  const segFirst = new Int32Array(R + 1)
  for (let r = 0; r < R; r++) segFirst[r + 1] = segFirst[r]! + 2 * rSteps[r]! + 1
  const S = segFirst[R]!
  const segPiece = new Int32Array(S)
  const segFrom = new Float32Array(S)
  const segAt = new Float32Array(S)
  const segTo = new Float32Array(S)
  const segEnd = new Float32Array(S)
  const routeLength = new Float32Array(R)
  const ends = file.get('route.ends')
  for (let r = 0, k = 0; r < R; r++) {
    let g = segFirst[r]!
    let at = 0
    let s0 = 0
    let lane = laneOf[rFirst[r]!]!
    for (let i = 0; i < rSteps[r]!; i++, k++) {
      const l = chainLink[k]!
      segPiece[g] = lane
      segFrom[g] = s0
      segTo[g] = Math.max(leave[l]!, s0 + 0.01)
      segAt[g] = at
      at += segTo[g]! - s0
      segPiece[++g] = nl + l
      segTo[g] = length[nl + l]!
      segAt[g++] = at
      at += length[nl + l]!
      s0 = enter[l]!
      lane = chainLane[k]!
    }
    segPiece[g] = lane
    segFrom[g] = s0
    segAt[g] = at
    // Whoever has arrived stops a little before the end of the last lane
    const gate = (ends[r]! & 2) > 0
    const tail = Math.max(length[lane]! - s0, 0.5)
    routeLength[r] = at + (gate ? tail : tail * 0.75)
    segTo[g] = s0 + routeLength[r]! - at
    let v = gate ? limit[lane]! : 0
    segEnd[g] = v
    for (let j = g; j > segFirst[r]!; j--) {
      const L = (j === g ? routeLength[r]! : segAt[j + 1]!) - segAt[j]!
      v = Math.min(limit[segPiece[j]!]!, Math.sqrt(v * v + 2 * 1.9 * L))
      segEnd[j - 1] = v
    }
  }

  /** Vehicles a day on every piece. */
  const loads = (): Float32Array => {
    const load = new Float32Array(count)
    for (let r = 0; r < R; r++) {
      const w = weight[r]!
      for (let g = segFirst[r]!, e = segFirst[r + 1]!; g < e; g++) load[segPiece[g]!]! += w
    }
    return load
  }
  const met = conflicts({ nl, points, first, every, length, from, to, junction, control, signal, axis })
  const traits = new Uint8Array(links.length)
  const wait = new Float32Array(links.length)
  for (let k = 0; k < links.length; k++) {
    const c = control[from[k]!]!
    const t = turn[nl + k]!
    const lit = c === CONTROL.signal && signal[from[k]!]! >= 0
    traits[k] =
      (lit ? TRAIT.signal : c === CONTROL.stop || c === CONTROL.signal ? TRAIT.stop : c === CONTROL.yield ? TRAIT.yield : 0) |
      (met.foes[k + 1]! > met.foes[k]! ? TRAIT.foes : 0) |
      (met.equal[k] ? TRAIT.zip : 0) |
      (t === TURN.left ? TRAIT.left : t === TURN.right ? TRAIT.right : 0)
    wait[k] = lit ? meanWait(net, signal[from[k]!]!, axis[from[k]!]!, t === TURN.left) : c === CONTROL.stop ? 5 : c === CONTROL.yield ? 1.5 : 0
  }
  // No more traffic than the junctions can pass, or their queues would grow all day
  const most = new Float32Array(links.length)
  for (let k = 0; k < links.length; k++) {
    const t = traits[k]!
    const small = [from[k]!, to[k]!].some((l) => street[l]! >= 0 && net.street.class[street[l]!]! >= SERVICE)
    most[k] = small ? 210 : t & TRAIT.signal ? greenShare(net, signal[from[k]!]!, axis[from[k]!]!, (t & TRAIT.left) > 0) * 1750 : t & TRAIT.stop ? 420 : t & TRAIT.yield ? 700 : 1750
  }
  for (let round = 0; round < 4; round++) {
    const load = loads()
    const out = new Float32Array(nl)
    const into = new Float32Array(nl)
    for (let k = 0; k < links.length; k++) {
      const x = (load[nl + k]! * BUSIEST) / Math.max(most[k]!, 60)
      out[from[k]!]! += x
      if (traits[k]! & TRAIT.zip) into[to[k]!]! += x
    }
    let changed = false
    for (let r = 0; r < R; r++) {
      let f = 1
      for (let g = segFirst[r]!, e = segFirst[r + 1]!; g < e; g += 2) f = Math.min(f, FULL / Math.max(out[segPiece[g]!]!, into[segPiece[g]!]!, FULL))
      if (f < 0.999) {
        weight[r] = weight[r]! * f
        changed = true
      }
    }
    if (!changed) break
  }
  // Trailers stay out of streets whose corners they cannot take. As many as were counted still cross the bridges
  const su = Float32Array.from(file.get('route.su'), (v) => v / 500)
  const comb = Float32Array.from(file.get('route.comb'), (v) => v / 500)
  const bridge = Uint8Array.from(file.get('route.bridge'))
  const rigs = new Float32Array(R).fill(1)
  const over = [0, 0, 0, 0, 0]
  const wide = [0, 0, 0, 0, 0]
  for (let r = 0; r < R; r++) {
    for (let g = segFirst[r]!, e = segFirst[r + 1]!; g < e; g++) if (bent[segPiece[g]!]! < CORNER) rigs[r] = 0
    over[bridge[r]!]! += weight[r]!
    wide[bridge[r]!]! += weight[r]! * rigs[r]!
    if (bridge[r] || rigs[r]) continue
    su[r] = su[r]! + comb[r]!
    comb[r] = 0
  }
  for (let r = 0; r < R; r++) if (bridge[r]) rigs[r] = rigs[r]! * Math.min(2, over[bridge[r]!]! / Math.max(wide[bridge[r]!]!, 1))
  const rules = coarse({ nl, R, limit, length, leave, enter, from, to, traits, signal, axis, wait, segFirst, segPiece, segFrom, segTo, segAt, segEnd, ...rails, ...met })
  return {
    lanes: nl,
    lane: Int32Array.from(lanes),
    first,
    step: every,
    length,
    points,
    turn,
    street,
    segFirst,
    segPiece,
    segFrom,
    segAt,
    segTo,
    routeLength,
    ends: Uint8Array.from(ends),
    toward: Uint8Array.from(file.get('route.toward')),
    rules,
    routes: {
      count: R,
      buses: (file.info.buses as number | undefined) ?? R,
      weight,
      toward: Uint8Array.from(file.get('route.toward')),
      kind: Uint8Array.from(file.get('route.kind')),
      bridge,
      closed: Uint8Array.from(file.get('route.closed')),
      su,
      comb,
      rigs,
      come: share(file.get('route.come')),
      go: share(file.get('route.go')),
      ends: Uint8Array.from(ends),
    },
  }
}

function share(v: ArrayLike<number>): Float32Array {
  let sum = 0
  for (let i = 0; i < v.length; i++) sum += v[i]!
  return Float32Array.from(v, (x) => x / Math.max(sum, 1))
}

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
function coarse(d: Fine): Rules {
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
const BUSIEST = 0.107
const FULL = 0.88

/** Part of the cycle in which a movement can go. Turning left through gaps counts for a third. */
function greenShare(net: Network, signal: number, axis: number, left: boolean): number {
  const T = net.signals[signal]!.cycle
  let go = 0
  for (let t = 0; t < T; t++) {
    const light = net.light(signal, axis, left, t * 1000)
    go += light === LIGHT.green ? 1 : light === LIGHT.clear ? 0.33 : light === LIGHT.yellow ? 0.5 : 0
  }
  return go / T
}

/** Red time squared over twice the cycle: what somebody waits who comes at any moment, and a little for the queue. */
function meanWait(net: Network, signal: number, axis: number, left: boolean): number {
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
function settle(net: Network, lanes: number[], control: Uint8Array, paths: Path[], load: Float32Array): void {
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
const SERVICE = 14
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
function conflicts(d: Drawn): Pick<Rules, 'foes' | 'foe' | 'mine' | 'theirs' | 'zip' | 'zips'> & { equal: Uint8Array } {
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
function levelCrossings(net: Network, lanes: number[], paths: Path[], N: number, count: number): Pick<Rules, 'gate' | 'gateAt'> {
  const gate = new Int32Array(count).fill(-1)
  const gateAt = new Float32Array(count)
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

/** Metres along `lane` beside the place `at` metres along `street`. */
function nearest(lane: Path, street: Path, at: number): number {
  const q = placeOnPath(street, at)
  let best = Infinity
  let s = 0
  for (let i = 0; i + 4 < lane.length; i += 4) {
    const x = lane[i + 4]! - lane[i]!
    const y = lane[i + 5]! - lane[i + 1]!
    const f = Math.min(1, Math.max(0, ((q.east - lane[i]!) * x + (q.north - lane[i + 1]!) * y) / (x * x + y * y || 1)))
    const d = Math.hypot(lane[i]! + x * f - q.east, lane[i + 1]! + y * f - q.north)
    if (d < best) {
      best = d
      s = lane[i + 3]! + (lane[i + 7]! - lane[i + 3]!) * f
    }
  }
  return s
}
