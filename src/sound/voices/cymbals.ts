/** ROAD in the band: hi-hat and shaker, as busy as the streets. */
import type { Note } from '../score'
import type { Booth } from './booth'

const HATS = 5

export class Cymbals {
  private readonly hats: AudioNode
  private readonly gourd: AudioNode
  private count = 0

  constructor(private readonly booth: Booth) {
    const strip = booth.graph.band.road
    const place = (level: number, pan: number, wet: number): GainNode => {
      const g = booth.gain(level, booth.pan(pan, strip.dry))
      g.connect(booth.gain(wet, strip.wet))
      return g
    }
    this.hats = place(0.78, 0.3, 0.16)
    this.gourd = place(0.62, -0.38, 0.2)
  }

  prepare(): void {
    const { bakery } = this.booth
    for (let s = 0; s < HATS; s++) bakery.get('hat', { seed: s, open: 0 }, 3)
    bakery.get('hat', { seed: 9, open: 0.6 }, 4)
    for (let s = 0; s < 2; s++) bakery.get('foot', { seed: s }, 3)
    for (let s = 0; s < 4; s++) bakery.get('shaker', { seed: s, accent: s % 2 === 0 }, 4)
  }

  play(n: Note, at: number): void {
    const { booth } = this
    const { bakery } = booth
    const turn = this.count++
    const vary = 0.96 + 0.08 * ((turn * 0.618) % 1)
    if (n.part === 'shaker') {
      const accent = n.force > 0.3
      const b = bakery.get('shaker', { seed: (turn % 2) * 2 + (accent ? 0 : 1), accent })
      // The seeds land a moment after the hand turns, so the hand goes early.
      if (b) booth.shot(b, at - 0.045, 0.15 + n.force, this.gourd, { rate: vary })
      return
    }
    const b = n.part === 'open' ? bakery.get('hat', { seed: 9, open: 0.6 }) : n.part === 'foot' ? bakery.get('foot', { seed: turn % 2 }) : bakery.get('hat', { seed: turn % HATS, open: 0 })
    if (b) booth.shot(b, at, n.force, this.hats, { rate: vary })
  }
}
