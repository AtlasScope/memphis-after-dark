/**
 * The streets as the simulation sees them: only what trips use, cut into pieces. A piece is a lane, a part of a lane on one
 * of the river bridges, or the curve from one lane to the next. Pieces come back as evenly spaced points, so that finding a
 * place on one is a multiplication and not a search.
 */
import { CONTROL, lengthOfPath, placeOnPath, TURN, type Columns, type Network, type Path } from '../city/network'
import type { Lane as BridgeLane } from '../city/crossings'
import { bendSpeed, CORNER, joint, pathOf, rounded, spacing, swing } from './traffic.curves'
import { BUSIEST, coarse, conflicts, FULL, greenShare, levelCrossings, meanWait, SERVICE, settle, TRAIT, type Rules } from './traffic.rules'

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

export interface Streets extends Course {
  /** Number of each lane in the network; the lanes of the river bridges come after all of those. */
  lane: Int32Array
  /** For the ways of buses, carriages and pedicabs: metres at which each lane begins that the file names for them. */
  marks: Float32Array[]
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

/** Lanes shorter than this, metres, lie inside a junction: nobody stops there, and one curve leads from the lane before to the one behind. */
const TINY = 4.5
/** How far beside the way of the map such a curve may run, metres. */
const ASIDE = 5

const spot = { east: 0, north: 0, up: 0, heading: 0, slope: 0 }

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

  // First pass: the ways as the map has them, and how many vehicles a day drive on every lane
  const weight = Float32Array.from(file.get('route.weight'))
  const begin = new Int32Array(R + 1)
  for (let r = 0; r < R; r++) begin[r + 1] = begin[r]! + rSteps[r]! + 1
  const walk = new Int32Array(begin[R]!)
  const over = new Int32Array(begin[R]!).fill(-1)
  const all: number[] = []
  const placeOf = new Int32Array(nodes).fill(-1)
  const pass = (node: number, k: number, link: number): void => {
    if (placeOf[node]! < 0) placeOf[node] = all.push(node) - 1
    walk[k] = node
    over[k] = link
  }
  const joined = (link: number): number => link - net.link.count
  const linkFrom = (link: number): number => (joined(link) < 0 ? net.link.from[link]! : joinA[joined(link)]!)
  const linkTo = (link: number): number => (joined(link) < 0 ? net.link.to[link]! : joinB[joined(link)]!)
  for (let r = 0, k = 0; r < R; r++) {
    let at = rFirst[r]!
    pass(at, begin[r]!, -1)
    for (let i = 1; i <= rSteps[r]!; i++, k++) {
      const o = step[k]!
      const own = at < N ? net.link.first[at + 1]! - net.link.first[at]! : 0
      const link = o < own ? net.link.first[at]! + o : net.link.count + joins.get(at)![o - own]!
      at = linkTo(link)
      pass(at, begin[r]! + i, link)
    }
  }
  const daily = new Float32Array(all.length)
  for (let r = 0; r < R; r++) for (let k = begin[r]!; k < begin[r + 1]!; k++) daily[placeOf[walk[k]!]!]! += weight[r]!
  const drawn = all.map((node) => (node < N ? rounded(net.lanePath(node)) : pathOf(bridges[partLane[node - N]!]!, partFrom[node - N]!, partTo[node - N]!)))
  const rule = Uint8Array.from(all, (node) => (node < N ? net.lane.control[node]! : CONTROL.free))
  settle(net, all, rule, drawn, daily)
  const rails = levelCrossings(net, all, drawn, N)

  // Second pass: tiny lanes inside junctions go, one curve leads over them
  /** Metres before its end at which a driver may leave a lane: none where there is a line to stop at. */
  const early = (i: number): number => {
    if (rule[i] !== CONTROL.free) return 0
    const L = lengthOfPath(drawn[i]!)
    return Math.max(0, Math.min(0.5 * L, rails.gate[i]! < 0 ? L : L - rails.gateAt[i]! - 6))
  }
  const own = (link: number): boolean => joined(link) < 0 || (joinA[joined(link)]! < N && joinB[joined(link)]! < N)
  const tiny = (node: number): boolean => node < N && rule[placeOf[node]!] === CONTROL.free && rails.gate[placeOf[node]!]! < 0 && lengthOfPath(drawn[placeOf[node]!]!) < TINY
  /** The curves of the simulation: from and to by the place in `all`, what lies between, the turn. */
  const curves: { a: number; b: number; through: number[]; turn: number; path: Path; leave: number; enter: number }[] = []
  const known = new Map<string, number>()
  const bearing = (i: number, end: boolean): number => placeOnPath(drawn[i]!, end ? lengthOfPath(drawn[i]!) : 0, spot).heading
  const wrap = (x: number): number => x - 2 * Math.PI * Math.round(x / (2 * Math.PI))
  /** The curve over the steps i to j of a way, or -1 where the map knows better. */
  const curve = (i: number, j: number): number => {
    let key = `${over[i]}`
    for (let k = i + 1; k <= j; k++) key += `,${over[k]}`
    let found = known.get(key)
    if (found !== undefined) return found
    found = -1
    const a = placeOf[linkFrom(over[i]!)]!
    const b = placeOf[walk[j]!]!
    if (i === j && !own(over[i]!)) {
      found = curves.push({ a, b, through: [], turn: TURN.on, ...swing(drawn[a]!, drawn[b]!) }) - 1
    } else {
      const way = joint(drawn[a]!, drawn[b]!, early(a))
      const by = wrap(bearing(b, false) - bearing(a, true))
      let turn: number = joined(over[i]!) < 0 ? net.link.turn[over[i]!]! : Math.cos(by) > 0.8 ? TURN.through : by > 0 ? TURN.right : TURN.left
      const through: number[] = []
      let good = true
      if (i < j) {
        // The way of the map must not wind about more than the curve does, nor lie far beside it
        let sum = 0
        let last = bearing(a, true)
        let on = true
        for (let k = i; k <= j; k++) {
          const l = placeOf[walk[k]!]!
          sum += wrap(bearing(l, false) - last)
          last = bearing(l, true)
          on &&= joined(over[k]!) < 0 && net.link.turn[over[k]!] === TURN.on
          if (k === j) break
          through.push(l)
          placeOnPath(drawn[l]!, lengthOfPath(drawn[l]!) / 2, spot)
          good &&= aside(way.path, spot.east, spot.north) < ASIDE
        }
        turn = on ? TURN.on : Math.abs(sum) < 0.6 ? TURN.through : sum > 0 ? TURN.right : TURN.left
        // Whoever turns left on green waits for his gap in the middle of the junction, not at the line
        good &&= Math.abs(sum - by) < 0.5 && Math.abs(sum) < 2.7 && (turn !== TURN.left || rule[a] === CONTROL.free)
      }
      if (good) found = curves.push({ a, b, through, turn, ...way }) - 1
    }
    known.set(key, found)
    return found
  }
  const chainFirst = new Int32Array(R + 1)
  const chainLane: number[] = []
  const chainLink: number[] = []
  /** For the ways of buses and rides: twice the step at which each lane comes, or one more and the share of the curve before it. */
  const buses = (file.info.buses as number | undefined) ?? R
  const kept = new Float32Array(begin[R]! - begin[Math.min(buses, R)]!)
  const base = begin[Math.min(buses, R)]!
  for (let r = 0; r < R; r++) {
    const last = begin[r + 1]! - 1
    let i = begin[r]!
    // The first lane has no curve that leads to it
    chainLane.push(placeOf[walk[i]!]!)
    chainLink.push(-1)
    for (i++; i <= last; ) {
      let j = i
      while (j < last && j - i < 4 && tiny(walk[j]!) && own(over[j]!) && own(over[j + 1]!)) j++
      let c = curve(i, j)
      while (c < 0) c = curve(i, --j)
      const g = 2 * (chainLane.length - chainFirst[r]!)
      if (r >= buses) for (let k = i; k <= j; k++) kept[k - base] = k === j ? g : g - 1 + (k - i + 1) / (j - i + 2)
      chainLink.push(c)
      chainLane.push(placeOf[walk[j]!]!)
      i = j + 1
    }
    chainFirst[r + 1] = chainLane.length
  }

  // Lanes that are still in use come first, then the curves
  const lanes: number[] = []
  const laneOf = new Int32Array(all.length).fill(-1)
  for (const i of chainLane) if (laneOf[i]! < 0) laneOf[i] = lanes.push(i) - 1
  const nl = lanes.length
  const count = nl + curves.length
  const paths: Path[] = [...lanes.map((i) => drawn[i]!), ...curves.map((c) => c.path)]
  const limit = new Float32Array(count)
  const bent = new Float32Array(count).fill(99)
  const street = new Int32Array(count)
  const turn = new Uint8Array(count)
  const control = Uint8Array.from({ length: count }, (_, i) => (i < nl ? rule[lanes[i]!]! : 0))
  const signal = new Int32Array(count).fill(-1)
  const axis = new Uint8Array(count)
  const gate = Int32Array.from({ length: count }, (_, i) => (i < nl ? rails.gate[lanes[i]!]! : -1))
  const gateAt = Float32Array.from({ length: count }, (_, i) => (i < nl ? rails.gateAt[lanes[i]!]! : 0))
  const leave = Float32Array.from(curves, (c) => c.leave)
  const enter = Float32Array.from(curves, (c) => c.enter)
  const from = Int32Array.from(curves, (c) => laneOf[c.a]!)
  const to = Int32Array.from(curves, (c) => laneOf[c.b]!)
  lanes.forEach((place, i) => {
    const node = all[place]!
    if (node < N) {
      limit[i] = Math.max(net.speed(node), 2.5)
      street[i] = net.lane.street[node]!
      signal[i] = net.lane.signal[node]!
      axis[i] = net.lane.axis[node]!
    } else {
      limit[i] = bridges[partLane[node - N]!]!.mph * 0.44704
      street[i] = -1 - partLane[node - N]!
    }
    limit[i] = Math.min(limit[i]!, bendSpeed(paths[i]!))
  })
  curves.forEach((c, k) => {
    const i = nl + k
    turn[i] = c.turn
    street[i] = street[to[k]!]!
    bent[i] = bendSpeed(paths[i]!)
    limit[i] = Math.min(Math.max(limit[from[k]!]!, limit[to[k]!]!), bent[i]!, turn[i] === TURN.left ? 7.5 : turn[i] === TURN.right ? 5.5 : turn[i] === TURN.back ? 3 : Infinity)
  })
  // Junctions: those that a curve crosses together are one
  const same = new Map<number, number>()
  const root = (x: number): number => {
    let at = x
    for (let up = same.get(at); up !== undefined; up = same.get(at)) at = up
    return at
  }
  const end = (place: number): number => {
    const l = all[place]!
    const t = net.lane.street[l]!
    return net.lane.back[l] ? net.street.from[t]! : net.street.to[t]!
  }
  for (const c of curves) {
    for (const l of c.through) {
      const [x, y] = [root(end(c.a)), root(end(l))]
      if (x !== y) same.set(Math.max(x, y), Math.min(x, y))
    }
  }
  const junction = Int32Array.from(curves, (c) => (all[c.a]! < N && all[c.b]! < N ? root(end(c.a)) : 1e7 + all[c.b]!))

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
  for (let r = 0; r < R; r++) segFirst[r + 1] = segFirst[r]! + 2 * (chainFirst[r + 1]! - chainFirst[r]!) - 1
  const S = segFirst[R]!
  const segPiece = new Int32Array(S)
  const segFrom = new Float32Array(S)
  const segAt = new Float32Array(S)
  const segTo = new Float32Array(S)
  const segEnd = new Float32Array(S)
  const routeLength = new Float32Array(R)
  const ends = file.get('route.ends')
  for (let r = 0; r < R; r++) {
    let g = segFirst[r]!
    let at = 0
    let s0 = 0
    let lane = laneOf[chainLane[chainFirst[r]!]!]!
    for (let k = chainFirst[r]! + 1; k < chainFirst[r + 1]!; k++) {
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
      lane = laneOf[chainLane[k]!]!
    }
    segPiece[g] = lane
    segFrom[g] = s0
    segAt[g] = at
    // Whoever has arrived stops a little before the end of the last lane
    const outside = (ends[r]! & 2) > 0
    const tail = Math.max(length[lane]! - s0, 0.5)
    routeLength[r] = at + (outside ? tail : tail * 0.75)
    segTo[g] = s0 + routeLength[r]! - at
    let v = outside ? limit[lane]! : 0
    segEnd[g] = v
    for (let j = g; j > segFirst[r]!; j--) {
      const L = (j === g ? routeLength[r]! : segAt[j + 1]!) - segAt[j]!
      v = Math.min(limit[segPiece[j]!]!, Math.sqrt(v * v + 2 * 1.9 * L))
      segEnd[j - 1] = v
    }
  }
  const marks: Float32Array[] = []
  for (let r = buses; r < R; r++) {
    marks.push(
      Float32Array.from({ length: begin[r + 1]! - begin[r]! }, (_, i) => {
        const x = kept[begin[r]! - base + i]!
        const g = segFirst[r]! + Math.floor(x)
        return segAt[g]! - segFrom[g]! + (x % 1) * length[segPiece[g]!]!
      }),
    )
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
  const traits = new Uint8Array(curves.length)
  const wait = new Float32Array(curves.length)
  for (let k = 0; k < curves.length; k++) {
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
  const most = new Float32Array(curves.length)
  for (let k = 0; k < curves.length; k++) {
    const t = traits[k]!
    const small = [from[k]!, to[k]!].some((l) => street[l]! >= 0 && net.street.class[street[l]!]! >= SERVICE)
    most[k] = small ? 210 : t & TRAIT.signal ? greenShare(net, signal[from[k]!]!, axis[from[k]!]!, (t & TRAIT.left) > 0) * 1750 : t & TRAIT.stop ? 420 : t & TRAIT.yield ? 700 : 1750
  }
  for (let round = 0; round < 4; round++) {
    const load = loads()
    const out = new Float32Array(nl)
    const into = new Float32Array(nl)
    for (let k = 0; k < curves.length; k++) {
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
  const cross = [0, 0, 0, 0, 0]
  const wide = [0, 0, 0, 0, 0]
  for (let r = 0; r < R; r++) {
    for (let g = segFirst[r]!, e = segFirst[r + 1]!; g < e; g++) if (bent[segPiece[g]!]! < CORNER) rigs[r] = 0
    cross[bridge[r]!]! += weight[r]!
    wide[bridge[r]!]! += weight[r]! * rigs[r]!
    if (bridge[r] || rigs[r]) continue
    su[r] = su[r]! + comb[r]!
    comb[r] = 0
  }
  for (let r = 0; r < R; r++) if (bridge[r]) rigs[r] = rigs[r]! * Math.min(2, cross[bridge[r]!]! / Math.max(wide[bridge[r]!]!, 1))
  const rules = coarse({ nl, R, limit, length, leave, enter, from, to, traits, signal, axis, wait, segFirst, segPiece, segFrom, segTo, segAt, segEnd, gate, gateAt, ...met })
  return {
    lanes: nl,
    lane: Int32Array.from(lanes, (i) => all[i]!),
    marks,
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
      buses,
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

/** Metres from a place to a line. */
function aside(p: Path, east: number, north: number): number {
  let best = Infinity
  for (let i = 0; i + 4 < p.length; i += 4) {
    const x = p[i + 4]! - p[i]!
    const y = p[i + 5]! - p[i + 1]!
    const f = Math.min(1, Math.max(0, ((east - p[i]!) * x + (north - p[i + 1]!) * y) / (x * x + y * y || 1)))
    best = Math.min(best, Math.hypot(p[i]! + x * f - east, p[i + 1]! + y * f - north))
  }
  return best
}
