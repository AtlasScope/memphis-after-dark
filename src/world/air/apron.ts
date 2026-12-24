/**
 * What happens on the ground at the airport: which aircraft stands where, and its way from the runway to the
 * stand and back. Simulated by pipeline/air_ground.py, because aircraft report too rarely while taxiing.
 */
import { LANDS, LEAVES, knotAt, opened, slopes, type Flight, type Night } from './night'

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
  h: Float32Array
  sx: Float32Array
  sy: Float32Array
  sh: Float32Array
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

/** Slopes that never overshoot, so that an aircraft in a queue stops and does not roll back. */
export function steadySlopes(t: Float32Array, v: Float32Array): Float32Array {
  const m = new Float32Array(t.length)
  slopes(t, v, m, 0, t.length)
  for (let i = 0; i < t.length - 1; i++) {
    const d = (v[i + 1]! - v[i]!) / Math.max(t[i + 1]! - t[i]!, 1e-3)
    if (d <= 1e-4) m[i] = m[i + 1] = 0
    else {
      m[i] = Math.min(Math.max(m[i]!, 0), 3 * d)
      m[i + 1] = Math.min(Math.max(m[i + 1]!, 0), 3 * d)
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
  const path = [0, 1, 2, 3].map(() => cumulated(read, long))
  const times = read.column(total)
  const run = [0, 1].map(() => cumulated(read, times))
  const ways: Way[] = []
  let a = 0
  let b = 0
  for (let i = 0; i < total; i++) {
    const p = a + long[i]!
    const q = b + times[i]!
    const cut = (v: Int32Array, from: number, to: number, unit: number) => Float32Array.from(v.subarray(from, to), (x) => x * unit)
    const s = cut(path[0]!, a, p, 0.5)
    const x = cut(path[1]!, a, p, 0.1)
    const y = cut(path[2]!, a, p, 0.1)
    const h = cut(path[3]!, a, p, Math.PI / 720)
    const t = cut(run[0]!, b, q, 1)
    const at = cut(run[1]!, b, q, 0.5)
    const bend = (v: Float32Array) => {
      const m = new Float32Array(v.length)
      slopes(s, v, m, 0, v.length)
      return m
    }
    ways.push({ back: back[i] === 1, s, x, y, h, sx: bend(x), sy: bend(y), sh: bend(h), t, at, rate: steadySlopes(t, at) })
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

/** Where along a chain of ways an aircraft is; between two of them it stands and waits. */
export function onWays(ways: readonly Way[], time: number, out: GroundPose): GroundPose {
  let w = ways[0]!
  for (const next of ways) if (time >= next.t[0]!) w = next
  const s = curveAt(w.t, w.at, w.rate, time)
  const ahead = curveAt(w.t, w.at, w.rate, time + 0.5)
  const behind = curveAt(w.t, w.at, w.rate, time - 0.5)
  out.x = curveAt(w.s, w.x, w.sx, s)
  out.y = curveAt(w.s, w.y, w.sy, s)
  out.heading = curveAt(w.s, w.h, w.sh, s)
  out.speed = (ahead - behind) * (w.back ? -1 : 1)
  return out
}
