/** The camera in the visitor's hands: what a drag, a pinch, the wheel and the keys do to it, and how it coasts. */
import { clamp, smoothstep } from '../core/math'
import type { Point, Wishes } from './Hands'
import { CLEAR, type Land } from './land'
import { Drive, Spring } from './motion'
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
/** Sine of the angle below the horizon from which dragging moves the camera, and from which it does nothing else. */
const SHALLOW = Math.sin(4 * RAD)
const STEEP = Math.sin(12 * RAD)
/** Heights per drag: up to NEAR the ground is taken at its true distance, and never as farther away than FAR. */
const NEAR = 4.5
const FAR = 8
/** Pulling back always gains height, at least at this angle. */
const CLIMB = 22 * RAD
/** Real seconds of movement that decide how a let-go picture coasts. */
const RECENT = 0.085

interface Hold {
  kind: 'pull' | 'swing' | 'pinch'
  /** The point under the hand, as drawn. */
  at: Vec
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
    const kind = w.pinch ? 'pinch' : w.drag ? (w.drag.orbit ? 'swing' : 'pull') : null
    const hand = w.pinch ?? w.drag
    if (this.hold && (kind !== this.hold.kind || hand?.fresh)) this.letGo(p)
    const start: Vec = [p.east, p.north, p.up]
    this.coast(p, dt, kind !== null)
    this.steer(p, dt, w.keys)
    this.roll(p, dt, w)
    const stirred = w.keys.any || Math.abs(this.zoomTo - this.zoom.value) > 0.01 || (!!hand && Math.hypot(hand.to.x - hand.from.x, hand.to.y - hand.from.y) > 0.3)
    this.lens.value = p.fov
    p.fov = this.lens.step(stirred ? this.neutral() : p.fov, 0.9, dt)
    if (!kind || !hand) return

    const [right, up] = this.slopes(hand.from, p.fov)
    if (!this.hold) this.hold = { kind, at: this.anchor(p, right, up, kind), base: { ...p }, extra: 0 }
    else {
      const { hold } = this
      if (kind !== 'swing' && Math.hypot(p.east - start[0], p.north - start[1], p.up - start[2]) > 1e-6) {
        // The camera is still coasting: the hand moves with it and holds what is now under it, just as far away.
        const reach = Math.hypot(hold.at[0] - start[0], hold.at[1] - start[1], hold.at[2] - start[2])
        hold.at = ahead(p, lineOf(p, right, up), reach)
      }
      if (kind === 'pinch' || !same(p, this.left)) hold.base = { ...p }
    }
    const before = { ...p }
    let turn = 0
    let tilt = 0
    if (w.pinch) {
      const { at } = this.hold
      const near = Math.max(w.pinch.spread, 0.2)
      const reach = lineTo(p, at)[1]
      towardsPoint(p, at, Math.max(1 / near, Math.min(1, 2.5 / reach)))
      this.round(p, this.hold, -w.pinch.twist, w.pinch.lift * TILT)
      this.hold.base = { ...p }
      this.pull(p, this.hold, ...this.slopes(w.pinch.to, p.fov))
    } else if (kind === 'swing') {
      turn = (hand.to.x - hand.from.x) * TURN
      tilt = (hand.from.y - hand.to.y) * TILT
      this.round(p, this.hold, turn, tilt)
    } else this.pull(p, this.hold, ...this.slopes(hand.to, p.fov))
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
      this.spin.speed += recent.reduce((s, r) => s + r.turn, 0) / time
      this.tip.speed += recent.reduce((s, r) => s + r.tilt, 0) / time
      return
    }
    const v = each((k) => recent.reduce((s, r) => s + r.by[k], 0) / time)
    // A flick close to the horizon covers miles in a frame.
    const most = 20 + 6 * Math.max(0, p.up - this.land.at(p.east, p.north))
    const cut = Math.min(1, most / Math.max(1e-6, Math.hypot(v.east, v.north, v.up)))
    for (const k of AXES) this.glide[k].speed += k === 'east' || k === 'north' || k === 'up' ? v[k] * cut : v[k]
  }

  private coast(p: CameraPose, dt: number, held: boolean): void {
    // What the visitor set going stops under the hand; what a flight left behind still takes its time.
    const rate = held ? (this.rate === COAST ? HELD : Math.max(4, this.rate)) : this.rate
    for (const k of AXES) p[k] += this.glide[k].step(0, rate, dt)
    p.pitch = clamp(p.pitch, LOWEST, HIGHEST)
    if (this.pivot) {
      this.round(p, this.pivot, this.spin.step(0, rate, dt), this.tip.step(0, rate, dt))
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
    const { zoom } = this
    const go = (at: Point, amount: number, rate: number) => {
      const last = this.zoomAt
      const busy = Math.abs(this.zoomTo - zoom.value) > 0.004
      if (!busy || !last || last.out !== amount > 0 || Math.hypot(at.x - last.from.x, at.y - last.from.y) > 4) this.zoomAt = this.towards(p, at, amount > 0)
      // The new point lies elsewhere: the difference in speed goes on for a moment by itself.
      if (busy && last && this.zoomAt && last !== this.zoomAt)
        for (const [i, k] of (['east', 'north', 'up'] as const).entries()) this.glide[k].speed += (this.zoomAt.at[i]! - last.at[i]!) * zoom.speed
      this.zoomTo = clamp(this.zoomTo + amount, zoom.value - 1.6, zoom.value + 1.6)
      this.zoomRate = rate
    }
    if (w.wheel) go(w.wheel.at, w.wheel.amount, 11)
    if (w.double) go(w.double, -1.05, 5)
    if (!this.zoomAt) return
    const before = zoom.value
    const { at, keep, from } = this.zoomAt
    const [, reach] = lineTo(p, at)
    towardsPoint(p, at, Math.max(Math.exp(zoom.step(this.zoomTo, this.zoomRate, dt) - before), Math.min(1, 2.5 / reach)))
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
    if (!out || -d[2] >= Math.sin(CLIMB)) return { at: ahead(p, d, reach), from, keep: null, out }
    // Backwards from a shallow view: up as well, while the point under the pointer stays where it is on the screen.
    const flat = Math.max(1e-6, Math.hypot(d[0], d[1]))
    const c = Math.cos(CLIMB) / flat
    return { at: ahead(p, [d[0] * c, d[1] * c, -Math.sin(CLIMB)], reach), from, keep: hit && d[2] < 0 ? hit.at : null, out }
  }

  /** Farthest point worth swinging round or going to in one go: near the horizon the ground itself is miles away. */
  private arm(p: Readonly<CameraPose>): number {
    return 50 + 8 * Math.max(0, p.up - this.land.at(p.east, p.north))
  }

  private anchor(p: Readonly<CameraPose>, right: number, up: number, kind: Hold['kind']): Vec {
    const d = lineOf(p, right, up)
    const hit = this.land.meet(p, d)
    if (kind === 'pull') return hit ? hit.at : ahead(p, d, 1e5)
    return ahead(p, d, Math.min(hit?.reach ?? Infinity, this.arm(p)))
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
    if (height > 0) {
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
      sink *= smoothstep(0, 0.15 * Math.max(1, Math.hypot(hold.at[0] - p.east, hold.at[1] - p.north)), room)
      hold.extra += tilt - sink
    }
    swingRound(p, hold.at, turn, sink)
    p.pitch += tilt - sink
  }
}

const ahead = (p: Readonly<CameraPose>, d: Readonly<Vec>, reach: number): Vec => [p.east + d[0] * reach, p.north + d[1] * reach, p.up + d[2] * reach]

/** Where a line of sight meets level ground one metre below: east and north, drawn in towards the horizon. */
function over(d: Readonly<Vec>): [number, number] {
  const flat = Math.hypot(d[0], d[1])
  if (flat < 1e-9) return [0, 0]
  const real = d[2] < 0 ? flat / -d[2] : Infinity
  const far = real < NEAR ? real : NEAR + (FAR - NEAR) * (1 - Math.exp((NEAR - real) / (FAR - NEAR)))
  return [(d[0] / flat) * far, (d[1] / flat) * far]
}

const same = (a: Readonly<CameraPose>, b: Readonly<CameraPose> | null): boolean => !!b && AXES.every((k) => k === 'fov' || Math.abs(a[k] - b[k]) < 1e-9)

/** Moves the camera to `share` of its distance from a point. */
function towardsPoint(p: CameraPose, at: Readonly<Vec>, share: number): void {
  p.east = at[0] + (p.east - at[0]) * share
  p.north = at[1] + (p.north - at[1]) * share
  p.up = at[2] + (p.up - at[2]) * share
}
