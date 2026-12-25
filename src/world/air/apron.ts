/**
 * What happens on the ground at the airport: which aircraft stands where, and its way from the runway to the
 * stand and back. Simulated by pipeline/air_ground.py, because aircraft report too rarely while taxiing.
 */
import { LANDS, LEAVES, knotAt, opened, slopes, type Flight, type Night } from './night'

const RAD = Math.PI / 180
/** Metres between the points of a simulated way. */
const STEP = 4

export interface Stand {
  name: string
  /** Middle of the fuselage of a parked aircraft. */
  x: number
  y: number
  /** Nose direction, radians clockwise from north. */
  heading: number
  /** Largest type that fits, for the freight stands. */
  size: string
}

/** One stretch without a change of direction: the path of the main gear, and how far along it is at any moment. */
export interface Way {
  back: boolean
  s: Float32Array
  x: Float32Array
  y: Float32Array
  /** Direction of travel at the knots, unit length. */
  tx: Float32Array
  ty: Float32Array
  /** The same as an angle that never jumps, and how fast it changes. */
  course: Float32Array
  bend: Float32Array
  t: Float32Array
  at: Float32Array
  rate: Float32Array
}

export interface Visit {
  index: number
  stand: Stand
  arrival: Flight | null
  departure: Flight | null
  in: Way[]
  out: Way[]
  /** On the stand from, and until the tug starts to push. */
  parked: number
  leaves: number
  /** Main wheels and heading on the stand. */
  rest: [number, number, number]
}

export interface Apron {
  date: string
  stands: Stand[]
  visits: Visit[]
  byFlight: Map<Flight, Visit>
}

export interface GroundPose {
  x: number
  y: number
  heading: number
  /** Metres a second; negative while being pushed back. */
  speed: number
}

/** Slopes that never overshoot: an aircraft in a queue stops and does not roll back, and out of a turn it goes straight. */
export function steadySlopes(t: Float32Array, v: Float32Array): Float32Array {
  const m = new Float32Array(t.length)
  slopes(t, v, m, 0, t.length)
  for (let i = 0; i < t.length - 1; i++) {
    const d = (v[i + 1]! - v[i]!) / Math.max(t[i + 1]! - t[i]!, 1e-3)
    if (Math.abs(d) <= 1e-4) m[i] = m[i + 1] = 0
    else {
      const way = Math.sign(d)
      for (const k of [i, i + 1]) m[k] = Math.min(Math.max(m[k]! * way, 0), 3 * Math.abs(d)) * way
    }
  }
  return m
}

export function decodeApron(buffer: ArrayBuffer, night: Night): Apron {
  const { head, read } = opened<{ date: string; stands: [string, number, number, number, string][] }>(buffer)
  const stands: Stand[] = head.stands.map(([name, x, y, heading, size]) => ({ name, x, y, heading, size }))
  const movements = night.flights.filter((f) => f.kind === LANDS || f.kind === LEAVES)
  const n = read.next()
  const [stand, arr, dep, since, until] = [read.column(n), read.column(n), read.column(n), read.column(n), read.column(n)]
  const inset = read.column(n)
  const legs = read.next()
  const parts = read.column(legs)
  const total = parts.reduce((a, b) => a + b, 0)
  const back = read.column(total)
  const long = read.column(total)
  const along = cumulated(read, long)
  const course = cumulated(read, long)
  const [east, north] = [read.column(along.length), read.column(along.length)]
  const times = read.column(total)
  const run = [0, 1].map(() => cumulated(read, times))
  const ways: Way[] = []
  let a = 0
  let b = 0
  for (let i = 0; i < total; i++) {
    const p = a + long[i]!
    const q = b + times[i]!
    const cut = (v: Int32Array, from: number, to: number, unit: number) => Float32Array.from(v.subarray(from, to), (x) => x * unit)
    const turned = (k: number) => (course[k]! / 2) * RAD
    // Positions are stored as what is left after guessing that the way bends evenly from knot to knot.
    for (let k = a + 1; k < p; k++) {
      const da = turned(k) - turned(k - 1)
      const mid = turned(k - 1) + da / 2
      const reach = (along[k]! - along[k - 1]!) * STEP * (1 - (da * da) / 24) * 5
      east[k] = east[k - 1]! + Math.floor(Math.sin(mid) * reach + 0.5) + east[k]!
      north[k] = north[k - 1]! + Math.floor(Math.cos(mid) * reach + 0.5) + north[k]!
    }
    const t = cut(run[0]!, b, q, 1)
    const at = cut(run[1]!, b, q, 0.5)
    const s = cut(along, a, p, STEP)
    const angle = cut(course, a, p, RAD / 2)
    ways.push({
      back: back[i] === 1,
      s,
      x: cut(east, a, p, 0.2),
      y: cut(north, a, p, 0.2),
      tx: angle.map(Math.sin),
      ty: angle.map(Math.cos),
      course: angle,
      bend: steadySlopes(s, angle),
      t,
      at,
      rate: steadySlopes(t, at),
    })
    a = p
    b = q
  }
  const visits: Visit[] = []
  const byFlight = new Map<Flight, Visit>()
  let leg = 0
  let way = 0
  const take = () => {
    const k = parts[leg++]!
    const got = ways.slice(way, way + k)
    way += k
    return got
  }
  for (let i = 0; i < n; i++) {
    const arrival = arr[i]! ? (movements[arr[i]! - 1] ?? null) : null
    const departure = dep[i]! ? (movements[dep[i]! - 1] ?? null) : null
    const inward = arrival ? take() : []
    const out = departure ? take() : []
    const last = inward[inward.length - 1]
    const at = stands[stand[i]!]!
    const v: Visit = {
      index: i,
      stand: at,
      arrival,
      departure,
      in: inward,
      out,
      parked: last ? last.t[last.t.length - 1]! : since[i]!,
      leaves: out[0] ? out[0].t[0]! : until[i]!,
      rest: [at.x - Math.sin(at.heading) * inset[i]! * 0.1, at.y - Math.cos(at.heading) * inset[i]! * 0.1, at.heading],
    }
    // A stand kept free for a flight that is not in the public record.
    if (!arrival && !departure) continue
    visits.push(v)
    if (arrival) byFlight.set(arrival, v)
    if (departure) byFlight.set(departure, v)
  }
  return { date: head.date, stands, visits, byFlight }
}

function cumulated(read: { next(): number }, lengths: Int32Array): Int32Array {
  const out = new Int32Array(lengths.reduce((a, b) => a + b, 0))
  let at = 0
  for (const n of lengths) {
    let v = 0
    for (let k = 0; k < n; k++) out[at++] = v += read.next()
  }
  return out
}

function curveAt(t: Float32Array, v: Float32Array, m: Float32Array, x: number): number {
  const n = t.length
  if (n < 2 || x <= t[0]!) return v[0] ?? 0
  if (x >= t[n - 1]!) return v[n - 1]!
  const i = knotAt(t, 0, n, x)
  const h = Math.max(t[i + 1]! - t[i]!, 1e-3)
  const s = (x - t[i]!) / h
  const s2 = s * s
  const s3 = s2 * s
  return (2 * s3 - 3 * s2 + 1) * v[i]! + (s3 - 2 * s2 + s) * h * m[i]! + (3 * s2 - 2 * s3) * v[i + 1]! + (s3 - s2) * h * m[i + 1]!
}

/** Metres along a way at a moment. */
export const along = (w: Way, time: number): number => curveAt(w.t, w.at, w.rate, time)

/** Place and direction of the body at `s` metres along a way. */
export function onWay(w: Way, s: number, out: GroundPose): GroundPose {
  const n = w.s.length
  const i = knotAt(w.s, 0, n, s)
  const h = Math.max(w.s[i + 1]! - w.s[i]!, 1e-3)
  const u = Math.min(1, Math.max(0, (s - w.s[i]!) / h))
  const u2 = u * u
  const u3 = u2 * u
  const c = 3 * u2 - 2 * u3
  const b = (u3 - 2 * u2 + u) * h
  const d = (u3 - u2) * h
  out.x = (1 - c) * w.x[i]! + b * w.tx[i]! + c * w.x[i + 1]! + d * w.tx[i + 1]!
  out.y = (1 - c) * w.y[i]! + b * w.ty[i]! + c * w.y[i + 1]! + d * w.ty[i + 1]!
  // Taken from the rounded positions, the heading would shiver in tight turns.
  const course = (1 - c) * w.course[i]! + b * w.bend[i]! + c * w.course[i + 1]! + d * w.bend[i + 1]!
  out.heading = w.back ? course + Math.PI : course
  return out
}

/** Where along a chain of ways an aircraft is; between two of them it stands and waits. */
export function onWays(ways: readonly Way[], time: number, out: GroundPose): GroundPose {
  let w = ways[0]!
  for (const next of ways) if (time >= next.t[0]!) w = next
  onWay(w, along(w, time), out)
  out.speed = (along(w, time + 0.5) - along(w, time - 0.5)) * (w.back ? -1 : 1)
  return out
}
