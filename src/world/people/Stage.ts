/** Puts everybody where they are at this moment, from the windows that the worker sends. */
import { ACT, ACTS, LOOK, POINT, POINTS, WINDOW, type PeopleWindow } from '../../workers/people.window'
import type { Clip } from '../../workers/people.decode'
import { PARTS, TEXELS, VANISH, type Bodies } from './Bodies'

/** Seconds in which one movement turns into the next, and somebody comes out of a door. */
const CHANGE = 0.55
const DOOR = 0.6

export interface View {
  /** Scene time in seconds. */
  t: number
  /** Beats of music since the epoch. */
  beats: number
  x: number
  y: number
  z: number
  /** Pixels that a metre covers one metre away. */
  scale: number
  /** The way the camera looks, and the four side planes of what it sees, normals inwards. */
  ahead: ArrayLike<number>
  planes: Float64Array
  /** How visible people are altogether: 0 while the clock runs too fast to see anybody walk. */
  level: number
}

/** Metres around the camera in which people are kept although they are out of the picture, for shadows and puddles. */
const NEAR = 45

export class Stage {
  private readonly windows = new Map<number, PeopleWindow>()

  constructor(
    private readonly bodies: Bodies,
    private readonly clips: readonly Clip[],
  ) {}

  put(w: PeopleWindow): void {
    this.windows.set(w.index, w)
  }

  has(index: number): boolean {
    return this.windows.has(index)
  }

  clear(): void {
    this.windows.clear()
  }

  tidy(index: number, keep: number): void {
    for (const k of this.windows.keys()) if (Math.abs(k - index) > keep) this.windows.delete(k)
  }

  /** The window for a moment, for whoever wants to know more. */
  window(t: number): PeopleWindow | undefined {
    return this.windows.get(Math.floor(t / WINDOW))
  }

  draw(v: View): boolean {
    const { bodies, clips } = this
    bodies.n = 0
    const index = Math.floor(v.t / WINDOW)
    const w = this.windows.get(index)
    if (!w || v.level <= 0) return !!w
    const now = v.t - index * WINDOW
    const { points, acts, span, look } = w
    const { data, parts, far, who } = bodies
    const room = far.length
    const at = Math.min(Math.floor(now), WINDOW - 1)
    const f = now - at
    // Weights of a smooth curve through four points, a second apart
    const f2 = f * f
    const f3 = f2 * f
    const c0 = -0.5 * f3 + f2 - 0.5 * f
    const c1 = 1.5 * f3 - 2.5 * f2 + 1
    const c2 = -1.5 * f3 + 2 * f2 + 0.5 * f
    const c3 = 0.5 * f3 - 0.5 * f2
    const { ahead, planes: q } = v
    for (let i = 0; i < w.n; i++) {
      const begin = span[i * 2]!
      const end = span[i * 2 + 1]!
      if (now < begin || now > end) continue
      const p = (i * POINTS + at) * POINT
      const a = p + POINT
      const b = a + POINT
      const x = points[a]! + (points[b]! - points[a]!) * f
      const y = points[a + 1]! + (points[b + 1]! - points[a + 1]!) * f
      const z = points[a + 2]! + (points[b + 2]! - points[a + 2]!) * f
      const dx = x - v.x
      const dy = y + 0.9 - v.y
      const dz = z - v.z
      const depth = dx * ahead[0]! + dy * ahead[1]! + dz * ahead[2]!
      const d2 = dx * dx + dy * dy + dz * dz
      if (d2 > NEAR * NEAR) {
        if (depth < 0) continue
        let seen = true
        for (let k = 0; k < 16 && seen; k += 4) seen = q[k]! * x + q[k + 1]! * (y + 0.9) + q[k + 2]! * z + q[k + 3]! > -2
        if (!seen) continue
      }
      const metre = v.scale / Math.max(Math.sqrt(d2), 0.5)
      const l = i * LOOK
      const rank = VANISH[0] + (VANISH[1] - VANISH[0]) * 0.8 * look[l + 7]!
      let fade = Math.min(1, (metre - rank) / (0.2 * (VANISH[1] - VANISH[0]))) * v.level
      if (now < begin + DOOR) fade *= (now - begin) / DOOR
      if (now > end - DOOR) fade *= (end - now) / DOOR
      if (fade <= 0.02 || bodies.n >= room) continue
      const e = b + POINT
      const cx = c0 * points[p]! + c1 * points[a]! + c2 * points[b]! + c3 * points[e]!
      const cy = c0 * points[p + 1]! + c1 * points[a + 1]! + c2 * points[b + 1]! + c3 * points[e + 1]!
      const cz = c0 * points[p + 2]! + c1 * points[a + 2]! + c2 * points[b + 2]! + c3 * points[e + 2]!
      const gone = c0 * points[p + 3]! + c1 * points[a + 3]! + c2 * points[b + 3]! + c3 * points[e + 3]!
      const h = points[a + 4]!
      const heading = h + turn(points[b + 4]! - h) * f

      // What is being done now, and what was done just before
      let o = i * ACTS * ACT
      let k = 0
      while (k < ACTS - 1 && acts[o + (k + 1) * ACT]! <= now) k++
      o += k * ACT
      const since = now - acts[o]!
      const size = look[l]!
      const skeleton = look[l + 6]!
      const slot = bodies.n++
      let to = slot * TEXELS * 4
      data[to++] = cx
      data[to++] = cy
      data[to++] = cz
      data[to++] = heading
      const mixed = k > 0 && since < CHANGE ? since / CHANGE : 1
      const row = (act: number, upper: boolean): number => {
        const c = clips[acts[act + (upper ? 2 : 1)]!]!
        const first = upper ? c.high[skeleton]! : c.low[skeleton]!
        if (first < 0) return 0
        const way = c.stride[skeleton]!
        const shift = acts[act + 4]!
        const phase = way ? gone / (way * size) : c.beats ? (v.beats + (shift > 40 ? 1 : 0)) / c.beats : (v.t + shift * (upper ? 1.7 : 1)) / c.seconds
        return first + (phase - Math.floor(phase)) * c.frames
      }
      const before = mixed < 1 ? o - ACT : o
      data[to++] = row(o, false)
      data[to++] = row(o, true)
      data[to++] = mixed < 1 ? row(before, false) : 0
      data[to++] = mixed < 1 ? row(before, true) : 0
      data[to++] = mixed * mixed * (3 - 2 * mixed)
      data[to++] = size
      data[to++] = look[l + 1]!
      data[to++] = fade
      data[to++] = look[l + 2]!
      data[to++] = look[l + 3]!
      data[to++] = look[l + 4]!
      data[to++] = look[l + 5]!
      const lift = acts[o + 3]!
      const bend = turn(points[b + 4]! - h) * (points[b + 3]! - points[a + 3]!)
      data[to++] = Math.max(-0.35, Math.min(0.35, bend * 0.1 * Math.min(1, (points[b + 3]! - points[a + 3]!) / 4)))
      data[to++] = 0
      data[to++] = mixed < 1 ? acts[before + 3]! + (lift - acts[before + 3]!) * mixed : lift
      data[to] = w.who[i]! & 0xffff
      for (let j = 0; j < PARTS; j++) parts[slot * PARTS + j] = w.parts[i * PARTS + j]!
      far[slot] = w.far[i]!
      who[slot] = i
    }
    return true
  }
}

/** The short way round. */
function turn(a: number): number {
  return a - Math.PI * 2 * Math.round(a / (Math.PI * 2))
}
