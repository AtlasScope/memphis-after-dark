/** One car or truck going by. */
import { clamp } from '../../core/math'
import { hash01 } from '../../core/random'
import type { Followable } from '../../world/World'
import type { Here } from '../listener'
import { airCutoff, fall, heard } from '../loudness'
import type { Booth } from './booth'
import { Loop } from './loop'
import { Mover, farWet, trace } from './mover'
import { numberOf } from './tow'

export class Wheels extends Mover {
  private readonly tyres: Loop
  private readonly spray: Loop
  private readonly engine: Loop | null
  private readonly own: number

  constructor(what: Followable, booth: Booth, truck: boolean) {
    super(what, booth)
    const strip = booth.graph.field.road
    this.own = numberOf(what.id)
    this.tyres = new Loop(booth, () => booth.bakery.get('loop', { name: 'tyres' }), strip, { glide: 0.06 })
    this.spray = new Loop(booth, () => booth.bakery.get('loop', { name: 'spray' }), strip, { glide: 0.06 })
    this.engine = truck ? new Loop(booth, () => booth.bakery.get('engine', { name: 'truck' }), strip, { glide: 0.08 }) : null
  }

  update(h: Here, share: number): void {
    const p = trace(this.what, h)
    const d = p?.distance ?? 1e4
    const v = p?.speed ?? 0
    if (!p) share = 0
    const heavy = this.engine ? 6 : 0
    const level = fall(59 + heavy + 26 * Math.log10(Math.max(v, 1) / 14), d) - d / 250
    const cutoff = airCutoff(d)
    const pan = p?.pan ?? 0
    const wet = farWet(d) + 0.15 * h.canyon
    const rate = (0.72 + 0.02 * v) * (0.94 + 0.12 * hash01(this.own, 31)) * (p?.doppler ?? 1)
    const rolling = clamp(v / 2)
    this.tyres.set({ level: heard(level) * rolling * share, pan, cutoff, rate, wet }, h.now)
    const soaked = Math.min(1, h.rain * 1.6)
    this.spray.set({ level: soaked > 0.05 ? heard(level + 2) * rolling * soaked * share : 0, pan, cutoff, rate, wet }, h.now)
    // Two or three gears between standing and cruising.
    const gear = v < 1 ? 0.5 : 0.62 + 0.4 * ((v / 7) % 1)
    const motor = fall(66 + 5 * clamp(v / 10), d) - d / 400
    this.engine?.set({ level: heard(motor) * share * 0.8, pan, cutoff, rate: gear * (p?.doppler ?? 1), wet }, h.now)
    this.loud = p ? Math.max(level * rolling, this.engine ? motor : 0) : 0
  }

  stop(): void {
    this.tyres.stop()
    this.spray.stop()
    this.engine?.stop()
  }
}
