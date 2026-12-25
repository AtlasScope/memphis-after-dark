/**
 * Every aircraft at a moment: where it is, how it sits in the air, what is extended and which lights are on.
 * Positions come from the recording; attitude, gear, flaps and lights follow from the phase of flight.
 */
import { clamp, lerp, smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import { along, onWay, onWays, type Apron, type GroundPose, type Visit, type Way } from './apron'
import { LANDS, LEAVES, aloft, sample, type Flight, type Night, type Sample } from './night'
import type { Strip } from './nights'

export type Phase = 'air' | 'runway' | 'taxi' | 'push' | 'stand'

export interface Craft {
  flight: Flight
  visit: Visit | null
  /** Main wheels: east, north, height above the gauge zero. */
  x: number
  y: number
  z: number
  /** Radians: clockwise from north, nose up, right wing down. */
  heading: number
  pitch: number
  bank: number
  speed: number
  climb: number
  phase: Phase
  /** How far extended, 0 to 1. */
  gear: number
  flaps: number
  spoilers: number
  reverse: number
  /** Share of the weight carried by the wings. */
  lift: number
  /** Brightness of the landing lamps, and of the single lamp used for taxiing. */
  landing: number
  taxi: number
  strobe: boolean
  beacon: boolean
  nav: boolean
  logo: boolean
  engines: boolean
  /** False where the track is reconstructed or the movement simulated. */
  measured: boolean
}

const EMPTY: Omit<Craft, 'flight'> = {
  visit: null,
  x: 0,
  y: 0,
  z: 0,
  heading: 0,
  pitch: 0,
  bank: 0,
  speed: 0,
  climb: 0,
  phase: 'air',
  gear: 0,
  flaps: 0,
  spoilers: 0,
  reverse: 0,
  lift: 1,
  landing: 0,
  taxi: 0,
  strobe: true,
  beacon: true,
  nav: true,
  logo: false,
  engines: true,
  measured: true,
}

const S: Sample = { x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0 }
const A: Sample = { ...S }
const B: Sample = { ...S }
const P: GroundPose = { x: 0, y: 0, heading: 0, speed: 0 }
const Q: GroundPose = { ...P }
/** Metres of taxiing over which the gap between recording and simulation melts away, behind a landing and before a take-off. */
const AFTER = 220
const BEFORE = 90
const G9 = 9.81

/** Height of the wheels `u` seconds before touchdown: a steady glide that loses `sink` metres a second, then the flare. */
export const flare = (u: number, sink: number) => (u < 6 ? 0.25 * u + ((sink - 0.25) / 12) * u * u : 1.5 + 3 * (sink - 0.25) + (u - 6) * sink)
/** Slope of the way down. */
const GLIDE = Math.tan((3 * Math.PI) / 180)

const turn = (a: number) => Math.atan2(Math.sin(a), Math.cos(a))

export interface RunwayLine {
  name: string
  x: number
  y: number
  ux: number
  uy: number
  long: number
  z: readonly number[]
}

/** Runways by the end one lands on. */
export function runwayLines(strips: Record<string, Strip>): Map<string, RunwayLine> {
  const out = new Map<string, RunwayLine>()
  for (const [id, s] of Object.entries(strips)) {
    const [a, b] = id.split('/') as [string, string]
    const long = Math.hypot(s.b[0] - s.a[0], s.b[1] - s.a[1])
    const ux = (s.b[0] - s.a[0]) / long
    const uy = (s.b[1] - s.a[1]) / long
    out.set(a, { name: a, x: s.a[0], y: s.a[1], ux, uy, long, z: s.z })
    out.set(b, { name: b, x: s.b[0], y: s.b[1], ux: -ux, uy: -uy, long, z: s.z.toReversed() })
  }
  return out
}

export function surfaceAlong(r: RunwayLine, x: number, y: number): number {
  const at = clamp(((x - r.x) * r.ux + (y - r.y) * r.uy) / r.long) * (r.z.length - 1)
  const i = Math.min(Math.floor(at), r.z.length - 2)
  return lerp(r.z[i]!, r.z[i + 1]!, at - i)
}

export class Traffic {
  night: Night | null = null
  apron: Apron | null = null
  /** Height of the pavement, once the airport is loaded. */
  surface: ((east: number, north: number) => number) | null = null
  private pool: Craft[] = []
  private list: Craft[] = []
  private near: Flight[] = []

  constructor(readonly lines: Map<string, RunwayLine>) {}

  /** All aircraft at an archive second. The list and its entries are reused by the next call. */
  at(t: number): readonly Craft[] {
    const { night, apron, list } = this
    list.length = 0
    if (!night) return list
    let used = 0
    const next = (f: Flight): Craft => {
      const c = (this.pool[used] ??= { ...EMPTY, flight: f })
      used++
      return c
    }
    for (const f of aloft(night, t, this.near)) {
      const c = next(f)
      if (this.fly(f, t, c)) list.push(c)
      else used--
    }
    if (apron)
      for (const v of apron.visits) {
        const c = next((v.arrival ?? v.departure)!)
        if (this.stay(v, t, c)) list.push(c)
        else used--
      }
    return list
  }

  /** One flight at a moment, following it on over the ground where that is loaded. */
  one(f: Flight, t: number, c: Craft): Craft | null {
    if (t >= f.t0 && t <= Math.max(f.t1, f.stay)) return this.fly(f, t, c) ? c : null
    const v = this.apron?.byFlight.get(f)
    if (!v) return null
    if (this.stay(v, t, c)) return c
    // The same aircraft leaves again on its next flight.
    const other = f === v.arrival ? v.departure : v.arrival
    if (other && t >= other.t0 && t <= other.t1) return this.fly(other, t, c) ? c : null
    return null
  }

  /** Height of the runway, `off` seconds from having the wheels on it. Off the pavement only the straight profile is known. */
  private floor(f: Flight, x: number, y: number, off = 0): number | null {
    const r = this.lines.get(f.runway)
    const line = r ? surfaceAlong(r, x, y) : null
    if (!this.surface || off > 3) return line
    const paved = this.surface(x, y)
    return line === null ? paved : lerp(paved, line, smoothstep(0, 3, off))
  }

  private fly(f: Flight, t: number, c: Craft): boolean {
    const night = this.night!
    Object.assign(c, EMPTY)
    c.flight = f
    c.visit = this.apron?.byFlight.get(f) ?? null
    sample(night, f, t, S)
    sample(night, f, t - 2.5, A)
    sample(night, f, t + 2.5, B)
    const speed = Math.hypot(S.vx, S.vy)
    c.x = S.x
    c.y = S.y
    c.z = S.z
    c.speed = speed
    c.climb = S.vz
    c.measured = t >= f.first && t <= f.last
    const cls = f.type.cls
    const heli = cls === 'heli'
    if (t > f.t1) return this.wait(f, t, c)
    const r = this.lines.get(f.runway)
    c.heading = speed > 2 || !r ? Math.atan2(S.vx, S.vy) : Math.atan2(r.ux, r.uy)
    const span = Math.min(t + 2.5, f.t1) - Math.max(t - 2.5, f.t0)
    if (speed > 18 && span > 1) {
      const rate = turn(Math.atan2(B.vx, B.vy) - Math.atan2(A.vx, A.vy)) / span
      const most = heli || cls === 'ga' ? 0.6 : 0.5
      c.bank = clamp(Math.atan((speed * rate) / G9), -most, most)
    }
    const path = Math.atan2(S.vz, Math.max(speed, 1))
    if (heli) {
      c.pitch = -0.09 * smoothstep(8, 55, speed) + path * 0.2
      c.gear = 1
      c.landing = (c.z < 400 ? 1 : 0) * smoothstep(320, 160, c.z - 40)
      return true
    }
    const light = cls === 'ga'
    c.pitch = path + (light ? 0.035 : lerp(0.105, 0.035, smoothstep(62, 190, speed)))
    if (f.kind === LANDS && f.event) this.land(f, t, c, path)
    else if (f.kind === LEAVES && f.event) this.leave(f, t, c)
    else {
      c.landing = c.z < 900 && c.climb < 1.5 ? 1 : 0
      c.gear = light ? 1 : smoothstep(600, 480, c.z)
      c.flaps = smoothstep(95, 70, speed) * (light ? 0.3 : 1)
      c.logo = c.z < 3000
    }
    if (light) c.gear = 1
    return true
  }

  private land(f: Flight, t: number, c: Craft, path: number): void {
    const u = f.event - t
    const floor = this.floor(f, c.x, c.y, u)
    if (floor !== null) {
      if (u <= 0) c.z = floor
      else if (u < 60) {
        sample(this.night!, f, f.event - 20, A)
        c.z = lerp(floor + flare(u, Math.hypot(A.vx, A.vy) * GLIDE), c.z, smoothstep(9, 58, u))
      }
    }
    const light = f.type.cls === 'ga'
    const touch = light ? 0.05 : 0.085
    if (u <= 0) {
      c.pitch = touch * (1 - smoothstep(1.2, 6.5, -u))
      this.track(f, c)
      c.bank = 0
      c.climb = 0
      c.phase = 'runway'
    } else if (u < 9) c.pitch = lerp(c.pitch - path * 0.4, touch, smoothstep(8, 0.6, u))
    c.lift = u > 0 ? 1 : 1 - smoothstep(0, 5, -u)
    c.gear = smoothstep(152, 136, u)
    c.flaps = 0.3 * smoothstep(420, 400, u) + 0.35 * smoothstep(250, 230, u) + 0.35 * smoothstep(135, 118, u)
    c.spoilers = light ? 0 : smoothstep(0.4, 1.4, -u) * smoothstep(8, 16, c.speed)
    c.reverse = light ? 0 : smoothstep(1.6, 3.6, -u) * smoothstep(26, 36, c.speed)
    c.landing = smoothstep(760, 740, u) * smoothstep(3300, 3050, c.z)
    c.taxi = u < 0 ? 1 : 0
    c.logo = c.z < 3000
  }

  private leave(f: Flight, t: number, c: Craft): void {
    const u = t - f.event
    const floor = this.floor(f, c.x, c.y, u)
    if (floor !== null) {
      if (u <= 0) c.z = floor
      else if (u < 50) {
        // The first report from the air comes late, so the record starts some way up; that lead melts away in the climb.
        sample(this.night!, f, f.event, A)
        c.z = floor + Math.max(0, c.z - floor - Math.max(0, A.z - floor) * (1 - smoothstep(0, 50, u))) * smoothstep(-0.5, 3.5, u)
      }
    }
    const light = f.type.cls === 'ga'
    const rotate = light ? 0.09 : 0.16
    if (u < 9) c.pitch = lerp(rotate * smoothstep(-2.6, 1.6, u), c.pitch, smoothstep(2.5, 9, u))
    if (u <= 0) {
      this.track(f, c)
      c.bank = 0
      c.climb = 0
      c.phase = 'runway'
    } else c.bank *= smoothstep(1, 8, u)
    c.lift = smoothstep(-6, 0.6, u)
    c.gear = 1 - smoothstep(4, 14, u)
    c.flaps = 0.42 * (1 - smoothstep(55, 95, u))
    c.landing = smoothstep(3300, 3050, c.z)
    c.taxi = u < 0 ? 1 : 0
    c.logo = c.z < 3000
  }

  /** On its wheels an aircraft points along the runway; the slower it is, the less the scatter of its reports may turn it. */
  private track(f: Flight, c: Craft): void {
    const r = this.lines.get(f.runway)
    if (!r) return
    const way = Math.atan2(r.ux, r.uy)
    c.heading = way + clamp(turn(c.heading - way), -0.12, 0.12) * smoothstep(8, 35, c.speed)
  }

  /** A helicopter resting on its pad with the rotor running down, then dark. */
  private wait(f: Flight, t: number, c: Craft): boolean {
    if (t > f.stay) return false
    sample(this.night!, f, f.t1 - 0.5, A)
    c.heading = Math.hypot(A.vx, A.vy) > 0.4 ? Math.atan2(A.vx, A.vy) : hash01(f.index, 5) * 6.283
    c.speed = 0
    c.climb = 0
    c.lift = 0
    c.gear = 1
    c.phase = 'stand'
    c.engines = t < f.t1 + 150 || t > f.stay - 120
    c.beacon = c.nav = c.engines
    c.strobe = false
    return true
  }

  /**
   * The simulated way starts and ends on the runway within a metre or two of the recording. A share `k` of that gap,
   * taken at the moment `t` where the two meet, is added to the pose in `P`.
   */
  private meet(f: Flight, t: number, w: Way, k: number): void {
    const r = this.lines.get(f.runway)
    if (k <= 0 || !r) return
    sample(this.night!, f, t, S)
    onWay(w, along(w, t), Q)
    const speed = Math.hypot(S.vx, S.vy)
    const way = Math.atan2(r.ux, r.uy)
    const off = speed > 2 ? clamp(turn(Math.atan2(S.vx, S.vy) - way), -0.12, 0.12) * smoothstep(8, 35, speed) : 0
    P.x += (S.x - Q.x) * k
    P.y += (S.y - Q.y) * k
    P.heading += turn(way + off - Q.heading) * k
  }

  private stay(v: Visit, t: number, c: Craft): boolean {
    const start = v.in[0]?.t[0] ?? v.parked
    const end = v.departure ? v.departure.t0 : v.leaves
    if (t < start || t >= end) return false
    if (v.arrival && t <= v.arrival.t1) return false
    const f = v.departure && (!v.arrival || t >= v.leaves) ? v.departure : (v.arrival ?? v.departure)!
    Object.assign(c, EMPTY)
    c.flight = f
    c.visit = v
    c.measured = false
    c.lift = 0
    c.gear = 1
    c.strobe = false
    if (t < v.parked && v.in.length) {
      onWays(v.in, t, P)
      const w = v.in[0]!
      if (v.arrival) this.meet(v.arrival, v.arrival.t1, w, 1 - smoothstep(0, AFTER, along(w, t) - along(w, v.arrival.t1)))
      c.phase = P.speed < -0.05 ? 'push' : 'taxi'
      const u = t - v.arrival!.event
      c.flaps = 1 - smoothstep(35, 62, u)
      // The landing lamps go out when the aircraft has left the runway.
      const off = u - (v.arrival!.t1 - v.arrival!.event)
      c.landing = 1 - smoothstep(12, 13, off)
      c.strobe = off < 14
      c.taxi = smoothstep(v.parked - 30, v.parked - 31, t)
      c.logo = true
    } else if (t >= v.leaves && v.out.length) {
      onWays(v.out, t, P)
      c.phase = P.speed < -0.05 ? 'push' : 'taxi'
      const last = v.out[v.out.length - 1]!
      const first = v.out[0]!
      if (v.departure && t >= last.t[0]!) this.meet(v.departure, v.departure.t0, last, 1 - smoothstep(0, BEFORE, along(last, v.departure.t0) - along(last, t)))
      const pushed = v.out.length > 1 ? last.t[0]! : first.t[0]!
      c.flaps = 0.42 * smoothstep(pushed + 20, pushed + 45, t)
      c.taxi = smoothstep(pushed - 12, pushed - 11, t)
      const lined = v.departure!.roll - 40
      c.landing = smoothstep(lined, lined + 1, t)
      c.strobe = t > lined
      c.logo = true
      c.engines = t > first.t[0]! + 25
    } else {
      c.phase = 'stand'
      const from = v.in[v.in.length - 1]
      const to = v.out[0]
      const spot = (w: Way, s: number) => [onWay(w, s, P).x, P.y, P.heading]
      const a = from ? spot(from, from.at[from.at.length - 1]!) : null
      const b = to ? spot(to, 0) : null
      const p = a ?? b ?? v.rest
      const q = b ?? p
      const k = a && b ? smoothstep(v.parked + 60, Math.max(v.leaves - 60, v.parked + 61), t) : 0
      P.x = lerp(p[0]!, q[0]!, k)
      P.y = lerp(p[1]!, q[1]!, k)
      P.heading = p[2]! + turn(q[2]! - p[2]!) * k
      P.speed = 0
      c.engines = t < v.parked + 40 && t > v.parked - 1
      c.nav = c.engines || t > v.leaves - 900
      c.logo = t < v.parked + 1500 || t > v.leaves - 1800
    }
    c.beacon = c.engines
    c.x = P.x
    c.y = P.y
    c.heading = turn(P.heading)
    c.speed = Math.abs(P.speed)
    c.z = this.surface ? this.surface(P.x, P.y) : (this.floor(f, P.x, P.y) ?? 0)
    return true
  }
}
