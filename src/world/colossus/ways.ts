/** Ways inside the fences: where somebody or something on one of them is at a given second. Pure functions of time. */
import { clamp, smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import type { RouteEntry } from './manifest'

/** Seconds that somebody on foot stays at either end. */
const STAY = 24

const mod = (a: number, n: number) => ((a % n) + n) % n

export interface Pose {
  x: number
  y: number
  z: number
  heading: number
  /** Metres gone, for the step of somebody on foot; the swing is 0 while they stand. */
  gone: number
  swing: number
}

export class Way {
  readonly length: number
  private at: Float64Array
  private from: Float64Array

  /** `flat`: east, height, north in scene metres, one after the other. */
  constructor(
    flat: readonly number[],
    readonly closed: boolean,
  ) {
    const n = flat.length / 3
    const m = closed ? n + 1 : n
    this.at = new Float64Array(m * 3)
    this.from = new Float64Array(m)
    for (let i = 0; i < m; i++) for (let k = 0; k < 3; k++) this.at[i * 3 + k] = flat[(i % n) * 3 + k]!
    for (let i = 1; i < m; i++) this.from[i] = this.from[i - 1]! + Math.hypot(this.at[i * 3]! - this.at[i * 3 - 3]!, this.at[i * 3 + 2]! - this.at[i * 3 - 1]!)
    this.length = this.from[m - 1]!
  }

  private point(s: number, out: [number, number, number]): void {
    const { at, from } = this
    s = this.closed ? mod(s, this.length) : Math.min(Math.max(s, 0), this.length)
    let a = 0
    let b = from.length - 1
    while (b - a > 1) {
      const c = (a + b) >> 1
      if (from[c]! <= s) a = c
      else b = c
    }
    const t = (s - from[a]!) / Math.max(from[b]! - from[a]!, 1e-6)
    for (let k = 0; k < 3; k++) out[k] = at[a * 3 + k]! + (at[b * 3 + k]! - at[a * 3 + k]!) * t
  }

  private p: [number, number, number] = [0, 0, 0]
  private q: [number, number, number] = [0, 0, 0]

  /** Where something of `span` metres between its axles is after `s` metres: both axles stay on the way. */
  place(s: number, span: number, out: Pose): Pose {
    const { p, q } = this
    this.point(s - span / 2, p)
    this.point(s + span / 2, q)
    out.x = (p[0] + q[0]) / 2
    out.y = (p[1] + q[1]) / 2
    out.z = -(p[2] + q[2]) / 2
    out.heading = Math.atan2(q[0] - p[0], q[2] - p[2])
    out.gone = s
    out.swing = 1
    return out
  }
}

/** Pose of the k-th member of a route at `seconds` of scene time. */
export function along(way: Way, r: Pick<RouteEntry, 'speed' | 'first' | 'of'>, k: number, seconds: number, out: Pose): Pose {
  k += r.first
  const { length, closed } = way
  if (closed) return way.place(mod(seconds * r.speed, length) + (length * (k + 0.5 * hash01(k + 1, Math.round(length), 5))) / r.of, 3.4, out)
  const walk = length / r.speed
  const cycle = 2 * (walk + STAY)
  const t = mod(seconds + cycle * hash01(k + 1, Math.round(length), 9), cycle)
  const back = t >= walk + STAY
  const leg = back ? t - walk - STAY : t
  const s = Math.min(leg * r.speed, length)
  way.place(back ? length - s : s, 0.7, out)
  out.gone = s
  out.swing = clamp(Math.min(leg, walk - leg) * 2)
  // They turn about just before they set off again, and keep to the right
  out.heading += Math.PI * ((back ? 1 : 0) + smoothstep(walk + STAY - 1.6, walk + STAY, leg))
  out.x += 0.45 * Math.cos(out.heading)
  out.z += 0.45 * Math.sin(out.heading)
  return out
}
