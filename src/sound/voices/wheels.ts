/** One car, truck or motorcycle going by. */
import { clamp } from '../../core/math'
import { hash01 } from '../../core/random'
import type { Followable } from '../../world/World'
import type { Here } from '../listener'
import { SPEED_OF_SOUND, airCutoff, fall, heard } from '../loudness'
import type { Booth } from './booth'
import { Loop } from './loop'
import { Mover, farWet, trace } from './mover'
import { numberOf } from './tow'

interface Motor {
  /** dB(A) thirty metres away while it idles, and how much louder it is when it has to pull. */
  loud: number
  strain: number
  /** How much louder the tyres are than a car's, dB. */
  tyres: number
  /** Speed of the recipe when the engine idles, in the lowest and in the highest turns of a gear. */
  turns: readonly [idle: number, low: number, high: number]
}

const MOTORS = {
  car: { loud: 40, strain: 13, tyres: 0, turns: [0.4, 0.6, 1.1] },
  truck: { loud: 58, strain: 8, tyres: 6, turns: [0.5, 0.62, 1.02] },
  motorcycle: { loud: 60, strain: 9, tyres: -6, turns: [0.45, 0.62, 1.1] },
} satisfies Record<string, Motor>

/** Metres a second from one gear to the next, and by what part of that somebody slows down before changing back. */
const GEAR = 7
const SLACK = 0.25

/** Which gear an engine is in at `v` metres a second: at a steady speed nobody changes back and forth. */
export const shift = (gear: number, v: number): number => (v / GEAR > gear + 1 || v / GEAR < gear - SLACK ? Math.floor(v / GEAR) : gear)

/** Under way (1) or standing (-1). Who creeps forward in a queue is still doing what they did before; 0 is not known yet. */
export const footing = (before: number, v: number): number => (v > 1 ? 1 : v < 0.15 ? -1 : before)

export class Wheels extends Mover {
  private readonly tyres: Loop
  private readonly spray: Loop
  private readonly engine: Loop | null
  private readonly own: number
  private readonly motor: Motor
  private gear = Infinity
  private going = 0

  constructor(what: Followable, booth: Booth, kind: keyof typeof MOTORS) {
    super(what, booth)
    const strip = booth.graph.field.road
    const { bakery } = booth
    this.own = numberOf(what.id)
    this.motor = MOTORS[kind]
    this.tyres = new Loop(booth, () => bakery.get('loop', { name: 'tyres' }), strip, { glide: 0.06 })
    this.spray = new Loop(booth, () => bakery.get('loop', { name: 'spray' }), strip, { glide: 0.06 })
    // A phone does without the engines of cars.
    this.engine = kind === 'car' && booth.light ? null : new Loop(booth, () => (kind === 'motorcycle' ? bakery.get('loop', { name: kind }) : bakery.get('engine', { name: kind })), strip, { glide: 0.08 })
  }

  update(h: Here, share: number): void {
    const p = trace(this.what, h)
    const d = p?.distance ?? 1e4
    const v = p?.speed ?? 0
    if (!p) share = 0
    const { loud, strain, tyres, turns } = this.motor
    const level = fall(59 + tyres + 26 * Math.log10(Math.max(v, 1) / 14), d) - d / 250
    const cutoff = airCutoff(d)
    const pan = p?.pan ?? 0
    const wet = farWet(d) + 0.15 * h.canyon
    const own = 0.94 + 0.12 * hash01(this.own, 31)
    const doppler = p?.doppler ?? 1
    const rate = (0.72 + 0.02 * v) * own * doppler
    const rolling = clamp(v / 2)
    this.tyres.set({ level: heard(level) * rolling * share, pan, cutoff, rate, wet }, h.now)
    const soaked = Math.min(1, h.rain * 1.6)
    this.spray.set({ level: soaked > 0.05 ? heard(level + 2) * rolling * soaked * share : 0, pan, cutoff, rate, wet }, h.now)
    // A delivery van is no eighteen-wheeler, and every engine is loudest when it pulls away.
    const size = this.motor === MOTORS.truck && this.what.length < 9 ? 4 : 0
    const pull = clamp((p?.push ?? 0) / 1.5)
    const motor = fall(loud - size + 5 * clamp(v / 10) + strain * pull, d) - d / 400
    this.gear = shift(this.gear, v)
    const revs = v < 1 ? turns[0] : turns[1] + (turns[2] - turns[1]) * clamp(v / GEAR - this.gear)
    this.engine?.set({ level: heard(motor) * share * 0.8, pan, cutoff, rate: revs * own * doppler, wet }, h.now)
    this.loud = p ? Math.max(level * rolling, this.engine ? motor : 0) : 0
    if (this.motor === MOTORS.truck && size === 0) this.brakes(h, v, d, pan, share)
  }

  /** What is heavy brakes with air. It lets go of it once the wheels stand still, and of a little more before they turn again. */
  private brakes(h: Here, v: number, d: number, pan: number, share: number): void {
    // Ordered in good time, by the first bus or truck that comes near.
    const b = this.booth.bakery.get('brake', { seed: this.own % 3 }, 3)
    const going = footing(this.going, v)
    if (b && this.going && going !== this.going && h.events && share > 0.5) {
      const stopped = going < 0
      this.booth.event(b, h.now + d / SPEED_OF_SOUND + (stopped ? 0.35 : 0.02), this.booth.graph.field.road, {
        level: heard(fall(stopped ? 66 : 60, d) - d / 150),
        pan,
        cutoff: airCutoff(d),
        wet: farWet(d) + 0.2 * h.canyon,
        rate: stopped ? 0.9 + 0.2 * hash01(this.own, 32) : 1.25,
      })
    }
    this.going = going
  }

  stop(): void {
    this.tyres.stop()
    this.spray.stop()
    this.engine?.stop()
  }
}
