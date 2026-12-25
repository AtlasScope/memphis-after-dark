/** RHYTHM in the band: the guitar. Whole phrases arrive ready played. */
import type { Orders } from '../recipes'
import { LETTING_GO, type Phrase } from '../score'
import type { Booth } from './booth'

export class Guitar {
  private readonly out: GainNode
  /** Audio time at which the last note of the last phrase is let go. */
  until = 0

  constructor(private readonly booth: Booth) {
    const { ctx } = booth
    const strip = booth.graph.band.rhythm
    this.out = booth.gain(0.84)
    this.out.connect(booth.pan(0.14, strip.dry))
    this.out.connect(booth.gain(0.22, strip.wet))
    // One repeat off a second tape machine, an eighth of a second behind: the sound Sam Phillips got at Sun.
    const slap = ctx.createDelay(0.3)
    slap.delayTime.value = 0.124
    const dull = booth.filter('lowpass', 2600, 0.6)
    this.out.connect(slap)
    slap.connect(dull)
    dull.connect(booth.gain(0.24, booth.pan(-0.4, strip.dry)))
    dull.connect(booth.gain(0.14, slap))
  }

  private order(p: Phrase, seed: number, outage: number): Orders['guitar'] {
    // The amplifier needs mains; the strings do not.
    const amp = Math.round((1 - Math.min(1, Math.max(0, (outage - 0.3) / 0.4))) * 4) / 4
    return { notes: p.notes, seconds: p.seconds, seed, tone: { amp, tremolo: 0.16, tremoloRate: 4.7 } }
  }

  prepare(p: Phrase, seed: number, outage: number): void {
    this.booth.bakery.get('guitar', this.order(p, seed, outage), 0)
  }

  play(p: Phrase, at: number, seed: number, outage: number): void {
    const b = this.booth.bakery.get('guitar', this.order(p, seed, outage), 0)
    if (!b) return
    this.booth.shot(b, at, 1, this.out)
    this.until = at + p.seconds - LETTING_GO
  }
}
