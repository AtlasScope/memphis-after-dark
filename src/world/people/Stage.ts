/** Puts everybody where they are at this moment, from the windows that the worker sends. */
import { AREA_IDS, type AreaId } from '../../city/people'
import type { Clip } from '../../workers/people.decode'
import { ACT, ACTS, LOOK, POINT, POINTS, WINDOW, type PeopleWindow } from '../../workers/people.window'
import { PARTS, TEXELS, VANISH, type Bodies } from './Bodies'

/** Seconds in which one movement turns into the next, and somebody comes out of a door. */
const CHANGE = 0.55
const DOOR = 0.6
/** Metres around the camera in which people are kept although they are out of the picture, for shadows and puddles. */
const NEAR = 45
/** Metres within which feet are set on the ground as it is drawn, and where that begins to give way. */
const FEET = [150, 110] as const
/** Seconds in which a crowd that no longer fits the moment fades, and in which the one that does comes. */
const LEAVE = 0.18
const COME = 0.35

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
  /** Real seconds since the last picture; endless for a still, which waits for nothing. */
  dt: number
  /** Whether scene time has been turned instead of running on. */
  jumped: boolean
}

/** One part of the city. */
interface Part {
  windows: Map<number, PeopleWindow>
  /** The window on the stage, the second of it that was drawn last, and how visible it is. */
  shown: PeopleWindow | null
  at: number
  level: number
  /** Setting of the levers that the crowd on the stage belongs to, and whether it is on its way out. */
  setting: number
  leaving: boolean
}

/** Somebody who can be asked about or walked along with. */
export interface Someone {
  area: AreaId
  who: number
  x: number
  y: number
  z: number
  heading: number
  speed: number
  /** What legs and arms are doing. */
  low: string
  high: string
  skeleton: number
}

export type HeightAt = (east: number, north: number) => number

export class Stage {
  /** Height of the ground as it is drawn. */
  ground: HeightAt | null = null
  private readonly parts = new Map<AreaId, Part>()
  /** Parts in reach, the nearest first. */
  private order: readonly AreaId[] = []
  private setting = 0

  constructor(
    private readonly bodies: Bodies,
    private readonly clips: readonly Clip[],
  ) {}

  private part(area: AreaId): Part {
    let p = this.parts.get(area)
    if (!p) this.parts.set(area, (p = { windows: new Map(), shown: null, at: 0, level: 0, setting: 0, leaving: false }))
    return p
  }

  put(w: PeopleWindow): void {
    this.part(w.area).windows.set(w.index, w)
  }

  has(area: AreaId, index: number): boolean {
    return this.parts.get(area)?.windows.has(index) ?? false
  }

  /** Forgets every window. Whoever is on the stage stays until the new ones have come. */
  clear(): void {
    this.setting++
    for (const p of this.parts.values()) p.windows.clear()
  }

  /** Lets go of windows long past. Parts out of sight keep those around now: the visitor may turn round again. */
  tidy(index: number, keep: number, order: readonly AreaId[]): void {
    this.order = order
    for (const [area, p] of this.parts) {
      const far = !order.includes(area)
      for (const k of p.windows.keys()) if (Math.abs(k - index) > (far ? 1 : keep)) p.windows.delete(k)
    }
  }

  /** The window of the nearest part for a moment in seconds, for whoever wants to know more. */
  window(t: number): PeopleWindow | undefined {
    const index = Math.floor(t / WINDOW)
    for (const area of this.order) {
      const w = this.parts.get(area)?.windows.get(index)
      if (w?.n) return w
    }
    return undefined
  }

  /** Draws all parts in reach. True when everybody is there who should be. */
  draw(v: View): boolean {
    const { bodies } = this
    bodies.n = 0
    let whole = true
    const index = Math.floor(v.t / WINDOW)
    for (const area of this.order) {
      const p = this.part(area)
      const w = p.windows.get(index) ?? null
      if (!w) whole = false
      const now = v.t - index * WINDOW
      if (v.jumped && p.shown) p.leaving = true
      const other = p.setting !== this.setting
      if (v.dt === Infinity) {
        p.shown = w
        p.level = 1
        p.leaving = false
        p.setting = this.setting
      } else if (w && !p.leaving && (!p.shown || w === p.shown || !other)) {
        if (!p.shown) p.level = 0
        p.shown = w
        p.setting = this.setting
        p.level = Math.min(1, p.level + v.dt / COME)
      } else if (p.shown && !(!w && other && !p.leaving && p.shown.index === index)) {
        // The crowd of another moment or another weather fades where it stands. While the new one is being worked out the old one goes on
        p.leaving = true
        p.level -= v.dt / LEAVE
        if (p.level <= 0) {
          p.shown = w
          p.setting = this.setting
          p.level = 0
          p.leaving = false
        }
      }
      if (!p.shown) continue
      if (p.shown.index === index && !v.jumped) p.at = now
      const level = v.level * p.level
      if (level > 0) this.crowd(p.shown, p.shown.index * WINDOW + p.at, v, level)
    }
    return whole
  }

  private crowd(w: PeopleWindow, t: number, v: View, level: number): void {
    const { bodies, clips, ground } = this
    const now = t - w.index * WINDOW
    const { points, acts, span, look, loose } = w
    const { data, parts, far, who } = bodies
    const room = far.length
    const home = AREA_IDS.indexOf(w.area) << 24
    const at = Math.min(Math.floor(now), WINDOW - 1)
    const f = now - at
    // Weights of a smooth curve through four points, a second apart
    const f2 = f * f
    const f3 = f2 * f
    const c0 = -0.5 * f3 + f2 - 0.5 * f
    const c1 = 1.5 * f3 - 2.5 * f2 + 1
    const c2 = -1.5 * f3 + 2 * f2 + 0.5 * f
    const c3 = 0.5 * f3 - 0.5 * f2
    const { planes: q } = v
    const [ax, ay, az] = [v.ahead[0]!, v.ahead[1]!, v.ahead[2]!]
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
      const d2 = dx * dx + dy * dy + dz * dz
      if (d2 > NEAR * NEAR) {
        if (dx * ax + dy * ay + dz * az < 0) continue
        let seen = true
        for (let k = 0; k < 16 && seen; k += 4) seen = q[k]! * x + q[k + 1]! * (y + 0.9) + q[k + 2]! * z + q[k + 3]! > -2
        if (!seen) continue
      }
      const away = Math.sqrt(d2)
      const metre = v.scale / Math.max(away, 0.5)
      const l = i * LOOK
      const rank = VANISH[0] + (VANISH[1] - VANISH[0]) * 0.8 * look[l + 7]!
      let fade = Math.min(1, (metre - rank) / (0.2 * (VANISH[1] - VANISH[0]))) * level
      if (now < begin + DOOR) fade *= (now - begin) / DOOR
      if (now > end - DOOR) fade *= (end - now) / DOOR
      if (fade <= 0.02 || bodies.n >= room) continue
      const e = b + POINT
      const cx = c0 * points[p]! + c1 * points[a]! + c2 * points[b]! + c3 * points[e]!
      let cy = c0 * points[p + 1]! + c1 * points[a + 1]! + c2 * points[b + 1]! + c3 * points[e + 1]!
      const cz = c0 * points[p + 2]! + c1 * points[a + 2]! + c2 * points[b + 2]! + c3 * points[e + 2]!
      const gone = c0 * points[p + 3]! + c1 * points[a + 3]! + c2 * points[b + 3]! + c3 * points[e + 3]!
      const h = points[a + 4]!
      const heading = h + turn(points[b + 4]! - h) * f
      if (loose[i] && ground && away < FEET[0]) cy += settle(ground(cx, -cz) - cy) * Math.min(1, (FEET[0] - away) / (FEET[0] - FEET[1]))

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
        const phase = way ? gone / (way * size) : c.beats ? (v.beats + (shift > 40 ? 1 : 0)) / c.beats : (t + shift * (upper ? 1.7 : 1)) / c.seconds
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
      const stride = points[b + 3]! - points[a + 3]!
      const bend = turn(points[b + 4]! - h) * stride
      data[to++] = Math.max(-0.35, Math.min(0.35, bend * 0.1 * Math.min(1, stride / 4)))
      data[to++] = 0
      data[to++] = mixed < 1 ? acts[before + 3]! + (lift - acts[before + 3]!) * mixed : lift
      data[to] = w.who[i]! & 0xffff
      for (let j = 0; j < PARTS; j++) parts[slot * PARTS + j] = w.parts[i * PARTS + j]!
      far[slot] = w.far[i]!
      who[slot] = home | i
    }
  }

  /** Whoever stands in a slot of the picture. */
  slot(k: number, t: number): Someone | null {
    const code = this.bodies.who[k]!
    const area = AREA_IDS[code >>> 24]!
    const w = this.parts.get(area)?.shown
    return w && w.index === Math.floor(t / WINDOW) ? this.tell(w, code & 0xffffff, t) : null
  }

  /** Where one person is at a moment, as far as windows are at hand. */
  find(area: AreaId, who: number, t: number): Someone | null {
    const w = this.parts.get(area)?.windows.get(Math.floor(t / WINDOW))
    const i = w ? w.who.indexOf(who) : -1
    return w && i >= 0 ? this.tell(w, i, t) : null
  }

  private tell(w: PeopleWindow, i: number, t: number): Someone | null {
    const now = t - w.index * WINDOW
    const { points, span, acts } = w
    if (i >= w.n || now < span[i * 2]! || now > span[i * 2 + 1]!) return null
    const at = Math.min(Math.floor(now), WINDOW - 1)
    const f = now - at
    const a = (i * POINTS + at + 1) * POINT
    const b = a + POINT
    const on = (c: number): number => points[a + c]! + (points[b + c]! - points[a + c]!) * f
    let o = i * ACTS * ACT
    for (let k = 1; k < ACTS && acts[i * ACTS * ACT + k * ACT]! <= now; k++) o += ACT
    const [x, y, z] = [on(0), on(1), on(2)]
    return {
      area: w.area,
      who: w.who[i]!,
      x,
      y: w.loose[i] && this.ground ? y + settle(this.ground(x, -z) - y) : y,
      z,
      heading: points[a + 4]! + turn(points[b + 4]! - points[a + 4]!) * f,
      speed: Math.hypot(points[b]! - points[a]!, points[b + 2]! - points[a + 2]!),
      low: this.clips[acts[o + 1]!]!.name,
      high: this.clips[acts[o + 2]!]!.name,
      skeleton: w.look[i * LOOK + 6]!,
    }
  }

  /** Those who are about at a moment, the nearest to a place first. */
  some(t: number, x: number, z: number, most: number, take: (s: Someone) => boolean): Someone[] {
    const out: Someone[] = []
    for (const area of this.order) {
      const w = this.parts.get(area)?.windows.get(Math.floor(t / WINDOW))
      if (!w) continue
      const at = (Math.min(Math.max(Math.floor(t - w.index * WINDOW), 0), WINDOW - 1) + 1) * POINT
      const near = Array.from({ length: w.n }, (_, i) => [i, Math.hypot(w.points[i * POINTS * POINT + at]! - x, w.points[i * POINTS * POINT + at + 2]! - z)] as const).sort((p, q) => p[1] - q[1])
      let n = 0
      for (const [i] of near) {
        const s = this.tell(w, i, t)
        if (!s || !take(s)) continue
        out.push(s)
        if (++n >= most) break
      }
    }
    return out
  }
}

/** How far feet move to meet the ground: all the way for a survey that is a little off, not at all from a bridge down to the street below. */
const settle = (gap: number): number => gap * Math.max(0, Math.min(1, (1.7 - Math.abs(gap)) / 0.6))

/** The short way round. */
function turn(a: number): number {
  return a - Math.PI * 2 * Math.round(a / (Math.PI * 2))
}
