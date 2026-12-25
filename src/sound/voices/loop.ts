/** An endless sound. It starts when it is first needed, follows level, tone and place, and is let go once it has been silent for a while. */
import { Dial, type Strip } from '../graph'
import { OPEN } from '../loudness'
import type { Booth } from './booth'

export interface Sounding {
  /** Gain; 1 is the common level of all loops. */
  level: number
  /** Low-pass, hertz. */
  cutoff?: number
  /** -1 .. 1. */
  pan?: number
  /** Speed of the tape: pitch and pace together. */
  rate?: number
  /** Share sent into the air of the place. */
  wet?: number
  /** Seconds by which the echo from the ground is late: it cancels some notes and lifts others, and glides as a thing flies over. */
  mirror?: number
}

interface Options {
  /** Two copies running at slightly different speeds, so that the ear never finds the seam. */
  twin?: boolean
  /** Fixed offset of speed, for the second of two engines. */
  detune?: number
  /** Seconds in which level and place follow. */
  glide?: number
}

interface Live {
  sources: AudioBufferSourceNode[]
  nodes: AudioNode[]
  level: Dial
  tone: Dial
  pan: Dial
  wet: Dial
  mirror: Dial | null
  rates: Dial[]
}

const SILENT = 2e-4
const REST = 3

export class Loop {
  private live: Live | null = null
  private quiet = 0

  constructor(
    private readonly booth: Booth,
    private readonly buffer: () => AudioBuffer | null,
    private readonly strip: Strip,
    private readonly o: Options = {},
  ) {}

  get sounding(): boolean {
    return this.live !== null
  }

  set(s: Sounding, now: number): void {
    const wanted = s.level > SILENT
    if (!this.live) {
      if (!wanted) return
      const b = this.buffer()
      if (!b) return
      this.live = this.start(b, s, now)
    }
    const { live } = this
    const glide = this.o.glide ?? 0.12
    live.level.to(wanted ? s.level : 0, now, glide)
    live.wet.to(s.wet ?? 0, now, glide)
    if (s.cutoff !== undefined) live.tone.to(s.cutoff, now, glide)
    if (s.pan !== undefined) live.pan.to(s.pan, now, glide)
    if (s.mirror !== undefined) live.mirror?.to(s.mirror, now, 0.1)
    if (s.rate !== undefined) for (const r of live.rates) r.to(s.rate, now, 0.07)
    if (wanted) this.quiet = 0
    else if (!this.quiet) this.quiet = now
    else if (now - this.quiet > REST) this.stop()
  }

  /** Lets go at once; call it only when the level has been down for a moment. */
  stop(): void {
    const { live } = this
    if (!live) return
    for (const s of live.sources) {
      s.stop()
      s.disconnect()
    }
    for (const n of live.nodes) n.disconnect()
    this.live = null
    this.quiet = 0
  }

  private start(b: AudioBuffer, s: Sounding, now: number): Live {
    const { booth, strip, o } = this
    const { ctx } = booth
    const pan = booth.pan(s.pan ?? 0, strip.dry)
    const wet = booth.gain(s.wet ?? 0, strip.wet)
    const level = booth.gain(0, pan)
    level.connect(wet)
    const tone = booth.filter('lowpass', s.cutoff ?? OPEN, 0.62, level)
    const nodes: AudioNode[] = [pan, wet, level, tone]
    let mirror: Dial | null = null
    if (s.mirror !== undefined && !booth.light) {
      const late = ctx.createDelay(0.02)
      late.delayTime.value = s.mirror
      const off = booth.gain(0.62, level)
      tone.connect(late).connect(off)
      nodes.push(late, off)
      mirror = new Dial(late.delayTime, 0.1)
    }
    const sources: AudioBufferSourceNode[] = []
    const rates: Dial[] = []
    const copies = o.twin && !booth.light ? 2 : 1
    for (let i = 0; i < copies; i++) {
      const source = ctx.createBufferSource()
      source.buffer = b
      source.loop = true
      const speed = (o.detune ?? 1) * (i ? 0.927 : 1)
      source.playbackRate.value = (s.rate ?? 1) * speed
      // Different loops, and different visits, start at different places.
      source.start(now, ((now * 0.618 + i * 0.5 + b.duration * 0.31) % 1) * b.duration)
      if (copies > 1) {
        const share = booth.gain(Math.SQRT1_2, tone)
        source.connect(share)
        nodes.push(share)
      } else source.connect(tone)
      sources.push(source)
      if (s.rate !== undefined) rates.push(new Dial(source.playbackRate, 0.07, speed))
    }
    return { sources, nodes, level: new Dial(level.gain), tone: new Dial(tone.frequency), pan: new Dial(pan.pan), wet: new Dial(wet.gain), mirror, rates }
  }
}
