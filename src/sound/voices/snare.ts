/** RAIL in the band: bass drum, snare and brushes, down to the train beat. */
import type { Note } from '../score'
import type { Booth } from './booth'

const TAPS = 6
const SWIRLS = 3

export class Snare {
  private readonly kick: GainNode
  private readonly snare: AudioNode
  private readonly stir: AudioNode
  private count = 0

  constructor(private readonly booth: Booth) {
    const strip = booth.graph.band.rail
    const place = (level: number, pan: number, wet: number): GainNode => {
      const p = booth.pan(pan, strip.dry)
      const g = booth.gain(level, p)
      g.connect(booth.gain(wet, strip.wet))
      return g
    }
    this.kick = place(0.72, 0, 0.05)
    this.snare = place(0.92, -0.08, 0.3)
    this.stir = place(0.62, -0.16, 0.12)
  }

  prepare(): void {
    const { bakery } = this.booth
    for (let s = 0; s < 2; s++) bakery.get('kick', { seed: s }, 2)
    for (let s = 0; s < TAPS; s++) bakery.get('tap', { seed: s }, 2)
    for (let s = 0; s < SWIRLS; s++) bakery.get('swirl', { seed: s }, 2)
    bakery.get('rim', { seed: 0 }, 2)
  }

  play(n: Note, at: number, beat: number): void {
    const { booth } = this
    const { bakery } = booth
    const turn = this.count++
    if (n.part === 'kick') {
      const b = bakery.get('kick', { seed: turn % 2 })
      if (b) booth.shot(b, at, n.force, this.kick)
    } else if (n.part === 'rim') {
      const b = bakery.get('rim', { seed: 0 })
      if (b) booth.shot(b, at, n.force * 0.8, this.snare, { rate: 0.97 + 0.06 * ((turn * 0.618) % 1) })
    } else if (n.part === 'swirl') {
      const b = bakery.get('swirl', { seed: turn % SWIRLS })
      // The circle takes a little longer than the beat, so that one stroke runs into the next.
      if (b) booth.shot(b, at - 0.12, n.force, this.stir, { rate: b.duration / (beat * 1.32) })
    } else {
      const b = bakery.get('tap', { seed: turn % TAPS })
      if (!b) return
      // A light stroke is dull as well as quiet.
      const tone = booth.filter('lowpass', 1500 + 9500 * n.force * n.force + 1500 * n.force, 0.6, this.snare)
      booth.shot(b, at, 0.12 + 1.05 * n.force, tone, { rate: 0.965 + 0.07 * ((turn * 0.618) % 1), own: true })
    }
  }
}
