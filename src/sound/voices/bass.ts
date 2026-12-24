/** RIVER in the band: the bass. */
import type { Note } from '../score'
import type { Booth } from './booth'

export class Bass {
  private readonly out: GainNode
  private sounding: GainNode | null = null

  constructor(private readonly booth: Booth) {
    const strip = booth.graph.band.river
    this.out = booth.gain(0.56, strip.dry)
    this.out.connect(booth.gain(0.06, strip.wet))
  }

  private buffer(n: Note, priority: number): AudioBuffer | null {
    return this.booth.bakery.get('bass', { midi: n.midi, force: n.force > 0.66 ? 0.8 : 0.55 }, priority)
  }

  prepare(n: Note): void {
    this.buffer(n, 1)
  }

  play(n: Note, at: number, beat: number): void {
    const b = this.buffer(n, 0)
    if (!b) return
    // One player, one line: the last note stops when the next begins.
    if (this.sounding) this.sounding.gain.setTargetAtTime(0, at, 0.012)
    const hold = n.beats * beat
    const { gain } = this.booth.shot(b, at, 0.35 + 0.75 * n.force, this.out, { seconds: hold + 0.5 })
    gain.gain.setTargetAtTime(0, at + hold, 0.055)
    this.sounding = gain
  }
}
