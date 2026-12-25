/** A horse in harness: four iron shoes on the asphalt. The carriage behind it rolls on rubber and says nothing. */
import { clamp } from '../../core/math'
import { hash01 } from '../../core/random'
import type { Followable } from '../../world/World'
import type { Here } from '../listener'
import { SPEED_OF_SOUND, airCutoff, fall, heard } from '../loudness'
import type { Booth } from './booth'
import { Mover, farWet, trace } from './mover'
import { numberOf } from './tow'

/** dB(A) thirty metres away, over the length of a step. */
const LOUD = 49
/** Metres a stride and beats in it: at a walk the feet come down one by one, at a trot in pairs. */
const WALK = { stride: 1.75, beats: 4 }
const TROT = { stride: 2.7, beats: 2 }
/** Seconds that are handed over in advance. */
const NOTICE = 0.13

export class Carriage extends Mover {
  private readonly own: number
  private walked = 0
  private trodden = 0
  private last = 0

  constructor(what: Followable, booth: Booth) {
    super(what, booth)
    this.own = numberOf(what.id)
    for (let k = 0; k < 4; k++) this.shoe(k)
  }

  private shoe(seed: number): AudioBuffer | null {
    return this.booth.bakery.get('hoof', { seed }, 3)
  }

  update(h: Here, share: number): void {
    const p = trace(this.what, h)
    const speed = p?.speed ?? 0
    const d = p?.distance ?? 1e4
    const level = fall(LOUD, d) - d / 250
    this.loud = speed > 0.3 ? level : 0
    const gone = this.last ? Math.max(0, h.now - this.last) : 0
    this.last = h.now
    if (!p || !h.events || speed < 0.3 || share < 0.05) {
      this.trodden = this.walked
      return
    }
    this.walked += speed * gone * h.rate
    const until = this.walked + speed * h.rate * NOTICE
    if (this.trodden < this.walked - 1) this.trodden = this.walked
    const { stride, beats } = speed > 2.8 ? TROT : WALK
    const step = stride / beats
    const { rhythm } = this.booth.graph.field
    for (let n = Math.floor(this.trodden / step) + 1; n * step <= until; n++) {
      const b = this.shoe(n % 4)
      if (!b) continue
      const pan = this.booth.pan(clamp(p.pan, -0.9, 0.9), rhythm.dry)
      const tone = this.booth.filter('lowpass', airCutoff(d), 0.6, pan)
      tone.connect(this.booth.gain(farWet(d) + 0.3 * h.canyon, rhythm.wet))
      // No horse is a clock.
      const late = 0.03 * hash01(n, this.own, 41)
      this.booth.shot(b, h.now + (n * step - this.walked) / (speed * h.rate) + late + d / SPEED_OF_SOUND, heard(level) * share * (0.75 + 0.5 * hash01(n, this.own, 42)), tone, { rate: 0.95 + 0.1 * hash01(n % 4, this.own, 43), steady: true, own: true })
    }
    this.trodden = until
  }

  stop(): void {
    // Every step ends by itself.
  }
}
