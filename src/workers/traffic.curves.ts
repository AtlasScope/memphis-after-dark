/**
 * Lines that a vehicle can drive. The network knows where each lane begins and ends; here its corners are rounded, and the
 * ways from one lane into the next are laid so that nobody has to jump aside or to turn on the spot.
 */
import { lengthOfPath, placeOnPath, type Path } from '../city/network'
import type { Lane as BridgeLane } from '../city/crossings'

const G = 9.81
/** Sideways push that drivers accept in a bend, metres a second squared. */
export const PUSH = 0.25 * G
/** How fast a car takes the tightest corner that a tractor with a trailer still turns into, metres a second: 11 m of radius. */
export const CORNER = Math.sqrt(PUSH * 11)

/** Metres between points, by how much a line bends within that distance. */
export function spacing(p: Path): number {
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
export function pathOf(l: BridgeLane, from: number, to: number): Path {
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
export function swing(a: Path, b: Path): { path: Path; leave: number; enter: number } {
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
export function rounded(p: Path): Path {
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

/** Largest speed a line allows through its bends. */
export function bendSpeed(p: Path): number {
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

/** Metres along `lane` beside the place `at` metres along `street`. */
export function nearest(lane: Path, street: Path, at: number): number {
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
