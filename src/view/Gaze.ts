/** Eyes on something in the sky: the camera keeps its place and turns with it, and keeps the skyline in the picture while it can. */
import { clamp } from '../core/math'
import type { Followable } from '../world/World'
import type { Sight } from './arc'
import type { Aid, Course } from './courses'
import type { Wishes } from './Hands'
import { STOP } from './Grip'
import { brake, Drive, Spring, swing } from './motion'
import { HIGHEST, RAD, wrap } from './space'
import type { CameraPose } from './types'

/** Lens for a wide screen, degrees: wide enough for the thing and the city below it. */
const LENS = 58
/** How far above the middle of the picture the thing stands, as a share of the lens. */
const RAISED = 0.28
/** The fastest the head turns, radians a second. */
const QUICK = 1.1

export class Gaze implements Course {
  readonly mode = 'follow'
  near = 0
  /** Seconds since the head began to turn, and how many that takes. */
  private since = 0
  private seconds = 0
  /** Bearing of the thing, without a leap at north. */
  private bearing = 0
  private yaw = new Spring()
  private zoom = new Spring()
  private zoomTo = 0
  /** How far beside and above the thing the visitor looks. */
  private aside = new Spring()
  private over = new Spring()
  private spin = new Drive()
  private tip = new Drive()
  private back = false

  constructor(
    readonly target: Followable,
    private aid: Aid,
    private from: Readonly<CameraPose>,
  ) {}

  yields(w: Wishes): boolean {
    return !!(w.keys.ahead || w.keys.right || w.keys.rise)
  }

  sight(dt: number, ms: number, w: Wishes | null): Sight | null {
    const { from, yaw } = this
    const at = this.target.gaze?.(ms, from)
    if (!at) return null
    const fov = this.aid.lens(LENS) * Math.exp(this.zoom.step(this.zoomTo, 9, dt))
    if (!this.seconds) {
      this.bearing = from.yaw
      this.bearing += wrap(at.yaw - from.yaw)
      yaw.set(this.bearing)
      const way = Math.hypot((this.bearing - from.yaw) * Math.cos(from.pitch), at.pitch - from.pitch)
      // The lens needs its time too, even when the head hardly turns.
      this.seconds = clamp(0.9 + 1.1 * way + Math.abs(fov - from.fov) / 12, 1.2, 3.8)
      this.since = this.near === 1 ? this.seconds : 0
    }
    this.bearing += wrap(at.yaw - this.bearing)
    // Overhead a bearing changes in no time: there the head turns at its own pace, and the thing still stays in the picture.
    const was = yaw.value
    const turn = yaw.step(this.bearing, 1.5 + 5 * Math.cos(at.pitch), dt) - was
    // With the clock at sixty times it crosses the sky in seconds: better to let it go ahead than to whip round after it.
    if (Math.abs(turn) > QUICK * dt) yaw.set(was + Math.sign(turn) * QUICK * dt, Math.sign(turn) * QUICK)
    const rise = at.pitch - RAISED * fov * RAD
    if (w && dt > 0) this.look(dt, w, fov, rise)
    this.since += dt
    const x = swing(this.since / this.seconds)
    const mix = (a: number, b: number) => a + (b - a) * x
    const pitch = clamp(rise, -0.1, HIGHEST) + this.over.value
    return { pose: { ...from, yaw: mix(from.yaw, yaw.value + this.aside.value), pitch: mix(from.pitch, pitch), fov: mix(from.fov, fov) }, reach: 250 }
  }

  /** The visitor may look past it, and closer; a double click brings the thing back into the middle, or steps back. */
  private look(dt: number, w: Wishes, fov: number, rise: number): void {
    const { aside, over, spin, tip } = this
    const hand = w.drag ?? w.pinch
    // How far one may look below and above it before the neck hurts.
    const level = clamp(rise, -0.1, HIGHEST)
    const low = -1.2 - level
    const high = HIGHEST - level
    if (hand) {
      this.back = false
      const [x0, y0] = this.aid.slopes(hand.from, fov)
      const [x1, y1] = this.aid.slopes(hand.to, fov)
      const turn = (Math.atan(x0) - Math.atan(x1)) / Math.max(0.35, Math.cos(rise + over.value))
      const lift = Math.atan(y0) - Math.atan(y1)
      aside.value += turn
      over.value += lift
      const keep = Math.exp(-dt / 0.05)
      spin.set(spin.speed * keep + (turn / dt) * (1 - keep))
      tip.set(tip.speed * keep + (lift / dt) * (1 - keep))
    } else if (this.back) {
      aside.step(0, 3, dt)
      over.step(0, 3, dt)
    } else {
      aside.set(aside.value + spin.step(w.keys.turn * 0.9, 6, dt))
      over.set(brake(over.value, over.value + tip.step(0, 6, dt), low, high, STOP, dt))
    }
    aside.value = wrap(aside.value)
    over.value = clamp(over.value, low, high)
    if (w.double) {
      this.back = true
      this.zoomTo = this.zoomTo < -0.4 ? 0 : -0.9
      spin.set(0)
      tip.set(0)
    }
    this.zoomTo = clamp(this.zoomTo + (w.wheel?.amount ?? 0) - (w.pinch ? Math.log(w.pinch.spread) : 0), -1.5, 0.12)
  }
}
