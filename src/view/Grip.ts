/** The camera in the visitor's hands: what a drag, a pinch, the wheel and the keys do to it, and how it coasts. */
import { clamp, smoothstep } from '../core/math'
import type { Point, Wishes } from './Hands'
import { CLEAR, type Land } from './land'
import { brake, Drive, Spring } from './motion'
import { aimAt, AXES, each, HIGHEST, lineOf, lineTo, LOWEST, NONE, RAD, swingRound, type Rates, type Vec } from './space'
import type { CameraPose } from './types'

/** How quickly speed is lost, per second: after a flight, after a drag, and while a hand holds the picture. */
const LONG = 2.2
const COAST = 6
const HELD = 12
const KEYS = 6
/** Radians per pixel for swinging round a point. */
export const TURN = 0.35 * RAD
export const TILT = 0.25 * RAD
/** Radians per second a swing may go on with when it is let go. */
const SPIN = 3.5
const TIP = 1.5
/** Sine of the angle below the horizon from which dragging moves the camera, and from which it does nothing else. */
const SHALLOW = Math.sin(4 * RAD)
const STEEP = Math.sin(12 * RAD)
/** Sine of the angle above the horizon from which a hand in the sky turns the head and swings round nothing. */
const ALOFT = Math.sin(20 * RAD)
/** Heights per drag: up to NEAR the ground is taken at its true distance, and never as farther away than FAR. */
const NEAR = 4.5
const FAR = 8
/** Pulling back always gains height, at least at this angle. */
const CLIMB = 22 * RAD
/** Real seconds of movement that decide how a let-go picture coasts. */
const RECENT = 0.085
/** Per second: how quickly a zoom bends towards another point. */
const BEND = 14
/** Per second: at most this share of what is left down to the ground, or up to the steepest view, is covered. */
const SOFT = 6
export const STOP = 9
/** Zooming ends this far from its point, metres. */
const CLOSE = 2.5
/** Where the sky is held when it is dragged. */
const SKY = 1e5

interface Hold {
  kind: 'pull' | 'swing' | 'pinch'
  /** The point under the hand, as drawn. */
  at: Vec
  /** What it turns round: the same point, unless the hand is in the sky. */
  centre: Vec
  sky: boolean
  /** Metres to the point it turns round, or could turn round if there were one. */
  arm: number
  /** The camera when it took hold: a drag there and back ends where it began. */
  base: CameraPose
  /** Radians looked up on the spot because the ground kept the camera from sinking; undone first. */
  extra: number
}

/** Turns a point on the screen into slopes from the middle of the picture. */
export type Slopes = (at: Point, fov: number) => [right: number, up: number]

export class Grip {
  private glide = each(() => new Drive())
  private rate = COAST
  private keys = { right: new Drive(), ahead: new Drive(), rise: new Drive(), turn: new Drive() }
  private hold: Hold | null = null
  private spin = new Drive()
  private tip = new Drive()
  private pivot: Hold | null = null
  /** Where the hand left the camera at the last frame. */
  private left: Readonly<CameraPose> | null = null
  private recent: { dt: number; by: Rates; turn: number; tilt: number }[] = []
  private lens = new Spring()
  private zoom = new Spring()
  private zoomTo = 0
  private zoomRate = 11
  /** Zooming goes straight to or from this point; `keep` stays under the pointer when that is not on the way. */
  private zoomAt: { at: Vec; from: Point; keep: Vec | null; out: boolean } | null = null
  /** The point it goes by at the moment, on its way from the last one to this one. */
  private zoomBy = [new Spring(), new Spring(), new Spring()] as const

  constructor(
    private land: Land,
    private slopes: Slopes,
    /** The lens that suits this screen, vertical degrees. */
    private neutral: () => number,
  ) {}

  /** Takes over a camera that is moving. */
  take(p: Readonly<CameraPose>, v: Readonly<Rates> = NONE): void {
    for (const k of AXES) this.glide[k].set(v[k])
    for (const d of [this.spin, this.tip, ...Object.values(this.keys)]) d.set(0)
    this.hold = this.pivot = this.zoomAt = null
    this.recent = []
    this.zoom.set(0)
    this.zoomTo = 0
    this.lens.set(p.fov)
    // From a fast ride over low ground the long run-out would end in the next county.
    const height = p.up - this.land.at(p.east, p.north)
    this.rate = clamp((LONG * Math.hypot(v.east, v.north, v.up)) / (60 + 1.2 * height), LONG, COAST - 1)
  }

  /** Adds speed, metres a second, that eases out like everything else. */
  push(up: number): void {
    this.glide.up.speed += up
  }

  step(p: CameraPose, dt: number, w: Wishes): void {
    const { up } = p
    this.work(p, dt, w)
    // Whatever takes the camera down, it is set on the ground and not dropped there.
    const least = this.land.at(p.east, p.north) + CLEAR
    if (p.up < up && up > least) p.up = brake(up, p.up, least, up, SOFT, dt)
  }

  private work(p: CameraPose, dt: number, w: Wishes): void {
    const kind = w.pinch ? 'pinch' : w.drag ? (w.drag.orbit ? 'swing' : 'pull') : null
    const hand = w.pinch ?? w.drag
    if (this.hold && (kind !== this.hold.kind || hand?.fresh)) this.letGo(p)
    const start = spot(p)
    this.coast(p, dt, kind !== null)
    this.steer(p, dt, w.keys)
    this.roll(p, dt, w)
    const stirred = w.keys.any || Math.abs(this.zoomTo - this.zoom.value) > 0.01 || (!!hand && Math.hypot(hand.to.x - hand.from.x, hand.to.y - hand.from.y) > 0.3)
    this.lens.value = p.fov
    p.fov = this.lens.step(stirred ? this.neutral() : p.fov, 0.9, dt)
    if (!kind || !hand) return

    const [right, up] = this.slopes(hand.from, p.fov)
    if (!this.hold) this.hold = this.grab(p, right, up, kind)
    else {
      const { hold } = this
      if (kind !== 'swing' && apart(spot(p), start) > 1e-6) {
        // The camera is still coasting: the hand moves with it and holds what is now under it, just as far away.
        hold.at = ahead(p, lineOf(p, right, up), apart(hold.at, start))
        if (!hold.sky) hold.centre = hold.at
      }
      if (kind === 'pinch' || !same(p, this.left)) hold.base = { ...p }
      // A view that comes down brings ground under the hand to hold on to.
      if (hold.sky && kind !== 'swing') this.hold = { ...this.grab(p, right, up, kind, hold.arm), extra: hold.extra }
    }
    const { hold } = this
    const before = { ...p }
    let turn = 0
    let tilt = 0
    if (w.pinch) {
      const from = spot(p)
      towardsPoint(p, hold.sky ? ahead(p, level(lineOf(p, right, up), p.yaw), hold.arm) : hold.at, 1 / Math.max(w.pinch.spread, 0.2))
      if (hold.sky) for (const i of [0, 1, 2] as const) hold.centre[i] += spot(p)[i] - from[i]
      this.round(p, hold, -w.pinch.twist, w.pinch.lift * TILT)
      hold.base = { ...p }
      if (hold.sky) hold.at = ahead(p, lineOf(p, right, up), SKY)
      this.pull(p, hold, ...this.slopes(w.pinch.to, p.fov))
    } else if (kind === 'swing') {
      turn = (hand.to.x - hand.from.x) * TURN
      tilt = (hand.from.y - hand.to.y) * TILT
      this.round(p, hold, turn, tilt)
    } else this.pull(p, hold, ...this.slopes(hand.to, p.fov))
    this.left = { ...p }
    this.recent.push({ dt, by: each((k) => p[k] - before[k]), turn, tilt })
    let sum = 0
    for (let i = this.recent.length - 1; i >= 0; i--) {
      sum += this.recent[i]!.dt
      if (sum >= RECENT) this.recent.splice(0, i)
      if (sum >= RECENT) break
    }
  }

  /** The hand is gone: what it moved goes on for a moment. */
  private letGo(p: Readonly<CameraPose>): void {
    const { hold, recent } = this
    this.hold = null
    this.recent = []
    const time = recent.reduce((s, r) => s + r.dt, 0)
    if (!hold || !time) return
    this.rate = COAST
    if (hold.kind === 'swing') {
      this.pivot = hold
      this.spin.speed = clamp(this.spin.speed + recent.reduce((s, r) => s + r.turn, 0) / time, -SPIN, SPIN)
      this.tip.speed = clamp(this.tip.speed + recent.reduce((s, r) => s + r.tilt, 0) / time, -TIP, TIP)
      return
    }
    const v = each((k) => recent.reduce((s, r) => s + r.by[k], 0) / time)
    // A flick close to the horizon covers miles in a frame.
    const most = 20 + 6 * Math.max(0, p.up - this.land.at(p.east, p.north))
    const cut = Math.min(1, most / Math.max(1e-6, Math.hypot(v.east, v.north, v.up)))
    for (const k of ['east', 'north', 'up'] as const) this.glide[k].speed += v[k] * cut
    this.glide.yaw.speed = clamp(this.glide.yaw.speed + v.yaw, -SPIN, SPIN)
    this.glide.pitch.speed = clamp(this.glide.pitch.speed + v.pitch, -TIP, TIP)
  }

  private coast(p: CameraPose, dt: number, held: boolean): void {
    // What the visitor set going stops under the hand; what a flight left behind still takes its time.
    const rate = held ? (this.rate === COAST ? HELD : Math.max(4, this.rate)) : this.rate
    const { pitch } = p
    for (const k of AXES) p[k] += this.glide[k].step(0, k === 'fov' ? HELD : rate, dt)
    p.pitch = brake(pitch, p.pitch, LOWEST, HIGHEST, STOP, dt)
    p.fov = clamp(p.fov, 8, 90)
    if (this.pivot) {
      this.round(p, this.pivot, this.spin.step(0, rate, dt), brake(p.pitch, p.pitch + this.tip.step(0, rate, dt), LOWEST, HIGHEST, STOP, dt) - p.pitch)
      if (Math.abs(this.spin.speed) + Math.abs(this.tip.speed) < 1e-5) this.pivot = null
    }
  }

  private steer(p: CameraPose, dt: number, w: Wishes['keys']): void {
    const { right, ahead, rise, turn } = this.keys
    const room = p.up - this.land.at(p.east, p.north) - CLEAR
    const pace = ((3 + 0.8 * Math.max(0, room)) * (w.fast ? 3 : 1)) / Math.max(1, Math.hypot(w.right, w.ahead))
    const go = ahead.step(w.ahead * pace, KEYS, dt)
    const side = right.step(w.right * pace, KEYS, dt)
    p.yaw += turn.step(w.turn * 50 * RAD * clamp(p.fov / 46, 0.3, 1) * (w.fast ? 1.6 : 1), KEYS, dt)
    p.east += Math.sin(p.yaw) * go + Math.cos(p.yaw) * side
    p.north += Math.cos(p.yaw) * go - Math.sin(p.yaw) * side
    p.up += rise.step(w.rise < 0 ? -Math.min(pace * 0.7, Math.max(0, room) * 2.5) : w.rise * pace * 0.7, KEYS, dt)
  }

  /** Wheel, trackpad pinch and double click: along the line through the pointer, by a share of the way. */
  private roll(p: CameraPose, dt: number, w: Wishes): void {
    const { zoom, zoomBy } = this
    const go = (at: Point, amount: number, rate: number) => {
      const last = Math.abs(this.zoomTo - zoom.value) > 0.004 || Math.abs(zoom.speed) > 0.02 ? this.zoomAt : null
      const back = !!last && last.out !== amount > 0
      if (!last || back || Math.hypot(at.x - last.from.x, at.y - last.from.y) > 4) this.zoomAt = this.towards(p, at, amount > 0)
      if (!last) for (const [i, s] of zoomBy.entries()) s.set(this.zoomAt!.at[i]!)
      // Turning round counts from here: what the wheel had asked for before is forgotten.
      if (back) this.zoomTo = zoom.value
      this.zoomTo = clamp(this.zoomTo + amount, zoom.value - 1.6, zoom.value + 1.6)
      this.zoomRate = rate
    }
    if (w.wheel) go(w.wheel.at, w.wheel.amount, 11)
    if (w.double) go(w.double, -1.05, 5)
    if (!this.zoomAt) return
    const before = zoom.value
    const { at, keep, from } = this.zoomAt
    // The pointer may have moved on in between: the way bends towards the new point instead of breaking off.
    const by: Vec = [zoomBy[0].step(at[0], BEND, dt), zoomBy[1].step(at[1], BEND, dt), zoomBy[2].step(at[2], BEND, dt)]
    towardsPoint(p, by, Math.exp(zoom.step(this.zoomTo, this.zoomRate, dt) - before))
    if (keep) aimAt(p, lineTo(p, keep)[0], ...this.slopes(from, p.fov))
    if (Math.abs(this.zoomTo - zoom.value) < 1e-4 && Math.abs(zoom.speed) < 1e-3) {
      this.zoomAt = null
      this.zoomTo = 0
      zoom.set(0)
    }
  }

  private towards(p: Readonly<CameraPose>, from: Point, out: boolean): NonNullable<Grip['zoomAt']> {
    const [right, up] = this.slopes(from, p.fov)
    const d = lineOf(p, right, up)
    const hit = this.land.meet(p, d)
    const reach = Math.min(hit?.reach ?? Infinity, this.arm(p))
    // With the pointer in the sky it is the way ahead that is meant, not the way up.
    if (!out) return { at: ahead(p, hit ? d : level(d, p.yaw), reach), from, keep: null, out }
    if (-d[2] >= Math.sin(CLIMB)) return { at: ahead(p, d, reach), from, keep: null, out }
    // Backwards from a shallow view: up as well, while the point under the pointer stays where it is on the screen.
    const flat = Math.max(1e-6, Math.hypot(d[0], d[1]))
    const c = Math.cos(CLIMB) / flat
    // Half as far as forwards, or a single notch would double the height.
    return { at: ahead(p, [d[0] * c, d[1] * c, -Math.sin(CLIMB)], Math.min(reach, this.arm(p) / 2)), from, keep: hit && d[2] < 0 ? hit.at : null, out }
  }

  /** Farthest point worth swinging round or going to in one go: near the horizon the ground itself is miles away. */
  private arm(p: Readonly<CameraPose>): number {
    return 50 + 8 * Math.max(0, p.up - this.land.at(p.east, p.north))
  }

  private grab(p: Readonly<CameraPose>, right: number, up: number, kind: Hold['kind'], most = this.arm(p)): Hold {
    const d = lineOf(p, right, up)
    const hit = this.land.meet(p, d)
    const arm = Math.min(hit?.reach ?? Infinity, most)
    const at = !hit ? ahead(p, d, SKY) : kind === 'pull' ? hit.at : ahead(p, d, arm)
    // Higher and higher in the sky the point comes nearer, until the camera turns on the spot.
    const centre = hit ? at : ahead(p, d, arm * (1 - smoothstep(SHALLOW, ALOFT, d[2])))
    return { kind, at, centre, sky: !hit, arm, base: { ...p }, extra: 0 }
  }

  /**
   * Brings the held point under the hand. Looking down, the camera slides over the ground; towards the horizon, where
   * a pixel is worth a mile, it turns its head instead, and in between it does some of both.
   */
  private pull(p: CameraPose, hold: Readonly<Hold>, right: number, up: number): void {
    const { at, base } = hold
    p.yaw = base.yaw
    p.pitch = base.pitch
    const [held] = lineTo(base, at)
    const height = base.up - at[2]
    if (height > 0 && !hold.sky) {
      const share = height * smoothstep(SHALLOW, STEEP, -held[2])
      const [e0, n0] = over(held)
      const [e1, n1] = over(lineOf(base, right, up))
      p.east = base.east + share * (e0 - e1)
      p.north = base.north + share * (n0 - n1)
    }
    aimAt(p, lineTo(p, at)[0], right, up)
  }

  /** Swings round a point. Close to the ground the camera stops sinking and looks up instead. */
  private round(p: CameraPose, hold: Hold, turn: number, tilt: number): void {
    if (tilt < 0 && hold.extra > 0) {
      const back = Math.min(hold.extra, -tilt)
      hold.extra -= back
      p.pitch -= back
      tilt += back
    }
    tilt = clamp(p.pitch + tilt, LOWEST, HIGHEST) - p.pitch
    let sink = tilt
    if (tilt > 0) {
      const room = p.up - this.land.at(p.east, p.north) - CLEAR
      sink *= smoothstep(0, 0.15 * Math.max(1, Math.hypot(hold.centre[0] - p.east, hold.centre[1] - p.north)), room)
      hold.extra += tilt - sink
    }
    swingRound(p, hold.centre, turn, sink)
    p.pitch += tilt - sink
  }
}

const ahead = (p: Readonly<CameraPose>, d: Readonly<Vec>, reach: number): Vec => [p.east + d[0] * reach, p.north + d[1] * reach, p.up + d[2] * reach]
const spot = (p: Readonly<CameraPose>): Vec => [p.east, p.north, p.up]
const apart = (a: Readonly<Vec>, b: Readonly<Vec>): number => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])

/** A line of sight without its way up: where somebody goes who points at the sky. */
function level(d: Readonly<Vec>, yaw: number): Vec {
  const flat = Math.hypot(d[0], d[1])
  return flat > 0.05 ? [d[0] / flat, d[1] / flat, 0] : [Math.sin(yaw), Math.cos(yaw), 0]
}

/** Where a line of sight meets level ground one metre below: east and north, drawn in towards the horizon. */
function over(d: Readonly<Vec>): [number, number] {
  const flat = Math.hypot(d[0], d[1])
  if (flat < 1e-9) return [0, 0]
  const real = d[2] < 0 ? flat / -d[2] : Infinity
  const far = real < NEAR ? real : NEAR + (FAR - NEAR) * (1 - Math.exp((NEAR - real) / (FAR - NEAR)))
  return [(d[0] / flat) * far, (d[1] / flat) * far]
}

const same = (a: Readonly<CameraPose>, b: Readonly<CameraPose> | null): boolean => !!b && AXES.every((k) => k === 'fov' || Math.abs(a[k] - b[k]) < 1e-9)

/** Moves the camera to `share` of its distance from a point, more and more slowly over the last few metres. */
function towardsPoint(p: CameraPose, at: Readonly<Vec>, share: number): void {
  if (share < 1) share = 1 - (1 - share) * clamp(lineTo(p, at)[1] / CLOSE - 1)
  p.east = at[0] + (p.east - at[0]) * share
  p.north = at[1] + (p.north - at[1]) * share
  p.up = at[2] + (p.up - at[2]) * share
}
