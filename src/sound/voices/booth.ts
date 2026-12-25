/** What every voice needs: the audio context, the desk, the shelf of finished sounds and the tape's speed. */
import type { Bakery } from '../bake'
import type { Graph, Strip } from '../graph'
import { OPEN } from '../loudness'
import type { Sounding } from './loop'

/** One value for every 128 samples is plenty for a tone or a place that glides, and costs a fraction of one for each. */
function coarse(...params: AudioParam[]): void {
  for (const p of params) if ('automationRate' in p) p.automationRate = 'k-rate'
}

export class Booth {
  /** Added to the playback rate of everything that sounds: 0 is normal speed, -0.1 a tenth slower and lower. */
  readonly drag: ConstantSourceNode
  /** The same for oscillators, in cents. */
  readonly dragCents: GainNode
  private pulled = 0

  constructor(
    readonly ctx: BaseAudioContext,
    readonly graph: Graph,
    readonly bakery: Bakery,
    /** True on phones and other small machines: fewer voices, simpler air. */
    readonly light: boolean,
  ) {
    this.drag = ctx.createConstantSource()
    this.drag.offset.value = 0
    this.dragCents = ctx.createGain()
    this.dragCents.gain.value = 1200 / Math.LN2
    this.drag.connect(this.dragCents)
    this.drag.start()
  }

  /** Pulls the tape: everything glides down (or up) in pitch together. */
  pull(by: number, tau: number): void {
    if (Math.abs(by - this.pulled) < 1e-4) return
    this.pulled = by
    this.drag.offset.setTargetAtTime(by, this.ctx.currentTime, tau)
  }

  gain(value = 1, to?: AudioNode): GainNode {
    const g = this.ctx.createGain()
    g.gain.value = value
    if (to) g.connect(to)
    return g
  }

  pan(value: number, to?: AudioNode): StereoPannerNode {
    const p = this.ctx.createStereoPanner()
    p.pan.value = value
    coarse(p.pan)
    if (to) p.connect(to)
    return p
  }

  filter(type: BiquadFilterType, frequency: number, q = Math.SQRT1_2, to?: AudioNode): BiquadFilterNode {
    const f = this.ctx.createBiquadFilter()
    f.type = type
    f.frequency.value = frequency
    coarse(f.frequency, f.Q, f.gain, f.detune)
    f.Q.value = type === 'lowpass' || type === 'highpass' ? 20 * Math.log10(q) : q
    if (to) f.connect(to)
    return f
  }

  /**
   * Plays a finished sound once. Returns its gain, whose level is already set, so that the caller can shape the end.
   * `steady` sounds are left alone when the tape is pulled; `own` says that `to` was made for this sound only.
   */
  shot(buffer: AudioBuffer, at: number, level: number, to: AudioNode, o: { rate?: number | undefined; offset?: number; seconds?: number; steady?: boolean; own?: boolean } = {}): { source: AudioBufferSourceNode; gain: GainNode } {
    const source = this.ctx.createBufferSource()
    source.buffer = buffer
    if (o.rate) source.playbackRate.value = o.rate
    const gain = this.gain(level, to)
    source.connect(gain)
    if (!o.steady) this.drag.connect(source.playbackRate)
    // Strokes that anticipate the beat may already be due.
    const from = Math.max(at, this.ctx.currentTime)
    source.start(from, o.offset ?? 0)
    if (o.seconds) source.stop(from + o.seconds)
    source.onended = () => {
      if (!o.steady) this.drag.disconnect(source.playbackRate)
      source.disconnect()
      gain.disconnect()
      // A filter or panner made for this one sound has nothing left to do.
      if (o.own) to.disconnect()
    }
    return { source, gain }
  }

  /** The same for something that happens at a place in the scene: how loud it arrives, how dull, from which side and with how much of its surroundings. */
  event(buffer: AudioBuffer, at: number, strip: Strip, s: Sounding): void {
    const tone = this.filter('lowpass', s.cutoff ?? OPEN, 0.6, this.pan(s.pan ?? 0, strip.dry))
    tone.connect(this.gain(s.wet ?? 0, strip.wet))
    this.shot(buffer, at, s.level, tone, { rate: s.rate, steady: true, own: true })
  }
}
