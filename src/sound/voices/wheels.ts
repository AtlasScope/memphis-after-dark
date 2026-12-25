/** One car, truck or motorcycle going by. */
import { clamp } from '../../core/math'
import { hash01 } from '../../core/random'
import type { Followable } from '../../world/World'
import type { Here } from '../listener'
import { airCutoff, fall, heard } from '../loudness'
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

export class Wheels extends Mover {
  private readonly tyres: Loop
  private readonly spray: Loop
  private readonly engine: Loop | null
  private readonly own: number
  private readonly motor: Motor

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
    // Two or three gears between standing and cruising.
    const revs = v < 1 ? turns[0] : turns[1] + (turns[2] - turns[1]) * ((v / 7) % 1)
    this.engine?.set({ level: heard(motor) * share * 0.8, pan, cutoff, rate: revs * own * doppler, wet }, h.now)
    this.loud = p ? Math.max(level * rolling, this.engine ? motor : 0) : 0
  }

  stop(): void {
    this.tyres.stop()
    this.spray.stop()
    this.engine?.stop()
  }
}
