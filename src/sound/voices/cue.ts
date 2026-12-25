/** A finished sound that is played once and keeps moving while it lasts: a horn on an engine, a flock of geese overhead. */
import { Dial, type Strip } from '../graph'
import { OPEN } from '../loudness'
import type { Booth } from './booth'
import type { Sounding } from './loop'

export class Cue {
  private readonly source: AudioBufferSourceNode
  private readonly nodes: AudioNode[]
  private readonly level: Dial
  private readonly tone: Dial
  private readonly pan: Dial
  private readonly wet: Dial
  private readonly rate: Dial
  over = false

  constructor(booth: Booth, buffer: AudioBuffer, strip: Strip, at: number, s: Sounding, offset = 0) {
    const pan = booth.pan(s.pan ?? 0, strip.dry)
    const wet = booth.gain(s.wet ?? 0, strip.wet)
    const level = booth.gain(s.level, pan)
    level.connect(wet)
    const tone = booth.filter('lowpass', s.cutoff ?? OPEN, 0.6, level)
    const source = booth.ctx.createBufferSource()
    source.buffer = buffer
    source.playbackRate.value = s.rate ?? 1
    source.connect(tone)
    source.start(at, offset)
    source.onended = () => this.stop()
    this.source = source
    this.nodes = [source, tone, level, wet, pan]
    this.level = new Dial(level.gain, 0.12)
    this.tone = new Dial(tone.frequency, 0.12)
    this.pan = new Dial(pan.pan, 0.12)
    this.wet = new Dial(wet.gain, 0.12)
    this.rate = new Dial(source.playbackRate, 0.07)
  }

  set(s: Sounding, now: number): void {
    if (this.over) return
    this.level.to(s.level, now)
    if (s.cutoff !== undefined) this.tone.to(s.cutoff, now)
    if (s.pan !== undefined) this.pan.to(s.pan, now)
    if (s.wet !== undefined) this.wet.to(s.wet, now)
    if (s.rate !== undefined) this.rate.to(s.rate, now)
  }

  stop(): void {
    if (this.over) return
    this.over = true
    this.source.onended = null
    this.source.stop()
    for (const n of this.nodes) n.disconnect()
  }
}
