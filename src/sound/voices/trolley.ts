/** A Main Street trolley: gears, a compressor under the floor, and the gong. And the tram to Mud Island, which has none of them. */
import { clamp } from '../../core/math'
import { hash01 } from '../../core/random'
import type { Followable } from '../../world/World'
import type { Here } from '../listener'
import { SPEED_OF_SOUND, airCutoff, fall, heard } from '../loudness'
import type { Booth } from './booth'
import { Loop } from './loop'
import { Mover, farWet, trace } from './mover'
import { Slots } from './slots'
import { numberOf } from './tow'

/** Seconds before a car moves off at which the gong is struck for the first time, see src/city/trolley.ts. */
const WARNING = 1.4
/** Whether a car is moving, or will be in a moment. */
export const leaving = (car: Followable, ms: number, rate: number): boolean => (car.pose(ms + WARNING * 1000 * rate)?.speed ?? 0) > 0

export class Trolley extends Mover {
  private readonly motor: Loop
  private readonly pump: Loop
  private readonly own: number
  private readonly corners = new Slots(26000)
  /** The gong has been struck, or the car is under way. */
  private off = true

  constructor(what: Followable, booth: Booth) {
    super(what, booth)
    const strip = booth.graph.field.rail
    this.own = numberOf(what.id)
    this.motor = new Loop(booth, () => booth.bakery.get('loop', { name: 'streetcar' }), strip)
    this.pump = new Loop(booth, () => booth.bakery.get('loop', { name: 'compressor' }), strip, { glide: 0.4 })
    // Ordered in good time: the first thing a car does is ring.
    this.strike()
  }

  update(h: Here, share: number): void {
    const p = trace(this.what, h)
    const speed = p?.speed ?? 0
    const d = p?.distance ?? 1e4
    const pan = p?.pan ?? 0
    if (!p) share = 0
    this.loud = p ? fall(52 + 14 * clamp(speed / 9), d) - d / 300 : 0
    const cutoff = airCutoff(d) * (1 - 0.3 * (p?.behind ?? 0))
    this.motor.set({ level: heard(this.loud) * clamp(speed / 0.8) * share, pan, cutoff, rate: (0.42 + 0.075 * speed) * (p?.doppler ?? 1), wet: farWet(d) + 0.12 * h.canyon }, h.now)
    this.pump.set({ level: heard(fall(49, d) - d / 300) * (1 - clamp(speed / 0.8)) * share, pan, cutoff, wet: farWet(d) }, h.now)
    // Two strokes on the gong before the car moves off, and at some of the corners.
    const off = leaving(this.what, h.ms, h.rate)
    if (p && h.events && share > 0.5) {
      if (off && !this.off) this.gong(h, h.now + d / SPEED_OF_SOUND, d, pan)
      if (speed > 3) this.corners.due({ ...h, ms: h.ms + this.own * 53 }, (slot, at) => hash01(slot, this.own, 21) < 0.45 && this.gong(h, at, d, pan))
    }
    this.off = off
  }

  private strike(): AudioBuffer | null {
    return this.booth.bakery.get('gong', { seed: this.own % 2 }, 2)
  }

  private gong(h: Here, at: number, d: number, pan: number): void {
    if (d > 900) return
    const b = this.strike()
    if (!b) return
    const { rail } = this.booth.graph.field
    const side = this.booth.pan(pan, rail.dry)
    side.connect(this.booth.gain(0.3 + 0.3 * h.canyon, rail.wet))
    const tone = this.booth.filter('lowpass', airCutoff(d), 0.6, side)
    this.booth.shot(b, at, heard(fall(70, d) - d / 200) * 0.8, tone, { rate: 0.97 + 0.06 * hash01(this.own, 22), steady: true, own: true })
  }

  stop(): void {
    this.motor.stop()
    this.pump.stop()
  }
}

/** The cars to Mud Island hang under the footbridge and are drawn by a cable: no motor on board, only small wheels in a steel beam. */
export class Tram extends Mover {
  private readonly wheels: Loop

  constructor(what: Followable, booth: Booth) {
    super(what, booth)
    this.wheels = new Loop(booth, () => booth.bakery.get('loop', { name: 'rolling' }), booth.graph.field.rhythm, { glide: 0.3 })
  }

  update(h: Here, share: number): void {
    const p = trace(this.what, h)
    const d = p?.distance ?? 1e4
    const speed = Math.abs(p?.speed ?? 0)
    this.loud = p ? fall(55, d) - d / 300 : 0
    this.wheels.set({ level: heard(this.loud) * clamp(speed / 2.5) * share, pan: p?.pan ?? 0, rate: 0.5 + 0.07 * speed, cutoff: airCutoff(d), wet: farWet(d) + 0.1 }, h.now)
  }

  stop(): void {
    this.wheels.stop()
  }
}
