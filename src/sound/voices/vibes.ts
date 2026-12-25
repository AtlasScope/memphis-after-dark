/** RUNWAY in the band: a vibraphone, one note for every height an aircraft passes. */
import type { Note } from '../score'
import type { Booth } from './booth'
import { Dial } from '../graph'

export class Vibes {
  private readonly out: GainNode
  private readonly echo: DelayNode
  private readonly time: Dial
  private readonly across: Dial

  constructor(private readonly booth: Booth) {
    const { ctx } = booth
    const strip = booth.graph.band.runway
    // Discs turn slowly in the tubes under the bars, all on one shaft: the whole instrument breathes together.
    const breath = booth.gain(0.86)
    const motor = ctx.createOscillator()
    motor.frequency.value = 3.3
    motor.connect(booth.gain(0.17)).connect(breath.gain)
    motor.start()
    breath.connect(strip.dry)
    breath.connect(booth.gain(0.5, strip.wet))
    this.out = booth.gain(0.72, breath)
    // Echoes two thirds of a beat apart, darker each time, crossing from side to side.
    this.echo = ctx.createDelay(1.5)
    this.echo.delayTime.value = 0.66
    this.time = new Dial(this.echo.delayTime, 0.2)
    const across = ctx.createDelay(1.5)
    across.delayTime.value = 0.66
    const dull = booth.filter('lowpass', 1900, 0.6)
    const thin = booth.filter('highpass', 260, 0.6)
    this.out.connect(booth.gain(0.3, dull))
    dull.connect(thin).connect(this.echo)
    this.echo.connect(booth.pan(-0.55, breath))
    this.echo.connect(across)
    across.connect(booth.pan(0.55, breath))
    across.connect(booth.gain(0.36, dull))
    this.across = new Dial(across.delayTime, 0.2)
  }

  tempo(beat: number, now: number): void {
    this.time.to((beat * 2) / 3, now)
    this.across.to((beat * 2) / 3, now)
  }

  private buffer(n: Note, priority: number): AudioBuffer | null {
    return this.booth.bakery.get('vibes', { midi: n.midi, force: n.force > 0.5 ? 0.6 : 0.4 }, priority)
  }

  prepare(n: Note): void {
    this.buffer(n, 2)
  }

  play(n: Note, at: number): void {
    const b = this.buffer(n, 0)
    if (!b) return
    this.booth.shot(b, at, 0.4 + n.force, this.booth.pan(n.pan * 0.6, this.out), { own: true })
  }
}
