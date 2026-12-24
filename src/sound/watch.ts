/** Judges from outside how the visitor treats time: letting it run, holding it still, or pulling it by hand. */
import { clamp, smoothstep } from '../core/math'

/** Seconds of steady running before the band trusts the clock again. */
const TRUST = 0.7
/** The highest speed the transport offers, in seconds of scene time a second. */
const FASTEST = 3600

export class Watch {
  /** Scene time runs along with real time, so the bars can belong to the clock. */
  tied = false
  /** 0..1: how hard the tape is being pulled right now. */
  drag = 0
  private last: { now: number; ms: number } | null = null
  private pace = 1
  private smooth = 1
  private swift = 1
  private steady = 0

  /** Call it with a real clock in seconds and the scene time in milliseconds. */
  look(now: number, ms: number): void {
    const l = this.last
    if (!l) {
      this.last = { now, ms }
      return
    }
    const dt = now - l.now
    if (dt < 0.004) return
    const step = (ms - l.ms) / 1000
    this.last = { now, ms }
    const pace = step / dt
    // Speeds are compared by ratio when they are high and by difference when they are low.
    const change = Math.abs(Math.asinh(pace) - Math.asinh(this.pace))
    this.pace = pace
    // No setting of the clock runs this fast: it can only be a hand on the slider. Averaged, so that uneven frames at the
    // fastest setting are not taken for one.
    this.swift += (Math.abs(pace) - this.swift) * (1 - Math.exp(-dt / 0.3))
    const hand = smoothstep(FASTEST * 1.1, FASTEST * 1.6, this.swift)
    this.drag = Math.max(this.drag * Math.exp(-dt / 0.45), smoothstep(0.55, 1.7, change), hand)
    // Held within bounds, or a second of scrubbing would take many seconds to forget.
    this.smooth += (clamp(pace, -1, 3) - this.smooth) * (1 - Math.exp(-dt / 0.6))
    const jumped = Math.abs(step - dt) > 0.4
    this.steady = jumped || Math.abs(this.smooth - 1) > 0.08 ? 0 : this.steady + dt
    this.tied = this.steady > TRUST
  }

  /** After a pause in which nobody was looking. */
  reset(): void {
    this.last = null
    this.steady = 0
    this.tied = false
    this.drag = 0
    this.pace = this.smooth = this.swift = 1
  }
}
