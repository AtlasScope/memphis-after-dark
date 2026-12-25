/**
 * The mixing desk: a strip for every channel in each of the two layers, the air of each place, the band's room, and one
 * way out through a gentle compressor and a limiter.
 *
 *   field strips ─ dry ──────────────┐
 *                └ wet ─ river, street, bridge air ─┴ field ─ balance ─┐
 *   band strips ─ dry ──────────────┐                                  ├ glue ─ volume ─ limiter ─ out
 *               └ wet ─ studio room ┴ band ─ tape ─ duck ─ balance ────┘
 *
 * The visitor's volume sits before the limiter, so that nothing can come after it and break its promise.
 */
import { CHANNELS, type ChannelId } from '../city/types'
// oxlint-disable-next-line import/default -- Vite compiles the worklet and hands back its address
import limiterUrl from './limiter.worklet.ts?worker&url'
import { OPEN } from './loudness'

export interface Strip {
  dry: GainNode
  wet: GainNode
}

/** Weather, birds and insects belong to no channel. */
export type FieldId = ChannelId | 'nature'
export const FIELD: readonly FieldId[] = [...CHANNELS, 'nature']

/** Sets the whole mix to about -16 LUFS where the volume slider rests. */
const MIX = 0.72

/** Moves a parameter towards a value without steps, and leaves it alone while nothing changes. */
export class Dial {
  private last: number

  constructor(
    readonly param: AudioParam,
    private readonly tau = 0.08,
    /** Every value is multiplied by this on its way to the parameter. */
    private readonly times = 1,
  ) {
    this.last = param.value / times
  }

  to(value: number, now: number, tau = this.tau): void {
    if (Math.abs(value - this.last) <= 5e-4 * Math.max(Math.abs(value), Math.abs(this.last)) + 1e-7) return
    this.last = value
    this.param.setTargetAtTime(value * this.times, now, tau)
  }

  get value(): number {
    return this.last
  }
}

export type AirName = 'river' | 'street' | 'bridge'

/** An echo costs more than anything else here, so a kind of air that nobody can hear is unplugged. */
class Air {
  private readonly level: GainNode
  private readonly dial: Dial
  private plugged = false
  private heard = 0

  constructor(
    ctx: BaseAudioContext,
    from: AudioNode,
    private readonly room: AudioNode,
  ) {
    this.level = ctx.createGain()
    this.level.gain.value = 0
    this.dial = new Dial(this.level.gain, 0.5)
    from.connect(this.level)
  }

  set(value: number, now: number): void {
    if (value > 0.004) {
      this.heard = now
      if (!this.plugged) this.level.connect(this.room)
      this.plugged = true
    } else if (this.plugged && now - this.heard > 4) {
      this.level.disconnect()
      this.plugged = false
    }
    this.dial.to(value, now)
  }
}

export class Graph {
  readonly field: Record<FieldId, Strip>
  readonly band: Record<ChannelId, Strip>
  /** How much of each kind of outdoor air is around. */
  readonly air: Record<AirName, Air>
  readonly fieldLevel: GainNode
  readonly bandLevel: GainNode
  readonly duck: GainNode
  /** Closes while the tape is pulled by hand. */
  readonly tape: BiquadFilterNode
  readonly master: GainNode
  readonly volume: GainNode
  /** What guards the way out, once the circuit is closed. */
  guard: 'limiter' | 'compressor' | null = null
  private readonly meters: Record<ChannelId, AnalyserNode>
  private readonly rooms: Record<AirName | 'studio', ConvolverNode>
  private readonly samples = new Float32Array(512)

  constructor(
    readonly ctx: BaseAudioContext,
    /** On a telephone every room gets one echo for both ears: rooms cost more than all the voices together. */
    private readonly light = false,
  ) {
    const gain = (v = 1): GainNode => {
      const g = ctx.createGain()
      g.gain.value = v
      return g
    }
    this.fieldLevel = gain()
    this.bandLevel = gain()
    this.duck = gain()
    this.master = gain(MIX)
    this.volume = gain(0)
    this.tape = ctx.createBiquadFilter()
    this.tape.type = 'lowpass'
    this.tape.frequency.value = OPEN
    this.tape.Q.value = 0.3

    const fieldSum = gain()
    const bandSum = gain()
    fieldSum.connect(this.fieldLevel).connect(this.master)
    bandSum.connect(this.tape).connect(this.duck).connect(this.bandLevel).connect(this.master)

    const room = (out: AudioNode): ConvolverNode => {
      const c = ctx.createConvolver()
      c.normalize = false
      if (!light) {
        c.connect(out)
        return c
      }
      c.channelCount = 1
      c.channelCountMode = 'explicit'
      // A few milliseconds between left and right give one echo the width of two.
      const late = ctx.createDelay(0.05)
      late.delayTime.value = 0.017
      const [left, right] = [ctx.createStereoPanner(), ctx.createStereoPanner()]
      left.pan.value = -0.7
      right.pan.value = 0.7
      c.connect(left).connect(out)
      c.connect(late).connect(right).connect(out)
      return c
    }
    this.rooms = { river: room(fieldSum), street: room(fieldSum), bridge: room(fieldSum), studio: room(bandSum) }
    const outdoors = gain()
    const air = (k: AirName): Air => new Air(ctx, outdoors, this.rooms[k])
    this.air = { river: air('river'), street: air('street'), bridge: air('bridge') }

    this.meters = {} as Record<ChannelId, AnalyserNode>
    for (const id of CHANNELS) {
      const m = ctx.createAnalyser()
      m.fftSize = 512
      this.meters[id] = m
    }
    const strip = (dry: AudioNode, wet: AudioNode, id: FieldId): Strip => {
      const s = { dry: gain(), wet: gain() }
      s.dry.connect(dry)
      s.wet.connect(wet)
      if (id !== 'nature') s.dry.connect(this.meters[id])
      return s
    }
    this.field = {} as Record<FieldId, Strip>
    for (const id of FIELD) this.field[id] = strip(fieldSum, outdoors, id)
    this.band = {} as Record<ChannelId, Strip>
    for (const id of CHANNELS) this.band[id] = strip(bandSum, this.rooms.studio, id)
  }

  /** Loads the limiter and closes the circuit. Until then nothing can be heard. */
  async finish(): Promise<void> {
    const { ctx } = this
    const glue = ctx.createDynamicsCompressor()
    glue.threshold.value = -20
    glue.knee.value = 18
    glue.ratio.value = 2
    glue.attack.value = 0.025
    glue.release.value = 0.3
    this.master.connect(glue).connect(this.volume)
    try {
      await ctx.audioWorklet.addModule(limiterUrl)
      const limiter = new AudioWorkletNode(ctx, 'limiter', { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [2] })
      this.volume.connect(limiter).connect(ctx.destination)
      this.guard = 'limiter'
    } catch {
      // No worklet: a fast compressor and a curve that bends before it breaks do nearly as well.
      const fast = ctx.createDynamicsCompressor()
      fast.threshold.value = -7
      fast.knee.value = 0
      fast.ratio.value = 20
      fast.attack.value = 0.001
      fast.release.value = 0.12
      const trim = ctx.createGain()
      trim.gain.value = 0.68
      const bend = ctx.createWaveShaper()
      bend.curve = softCeiling()
      bend.oversample = '4x'
      this.volume.connect(fast).connect(trim).connect(bend).connect(ctx.destination)
      this.guard = 'compressor'
    }
  }

  setRoom(name: AirName | 'studio', response: AudioBuffer): void {
    let b = response
    if (this.light) {
      b = this.ctx.createBuffer(1, response.length, response.sampleRate)
      b.copyToChannel(response.getChannelData(0), 0)
    }
    this.rooms[name].buffer = b
  }

  /** Peak level of a channel over the last hundredth of a second. */
  level(id: ChannelId): number {
    const { samples } = this
    this.meters[id].getFloatTimeDomainData(samples)
    let p = 0
    for (let i = 0; i < samples.length; i++) p = Math.max(p, Math.abs(samples[i]!))
    return p
  }
}

/** Straight up to two thirds, then a smooth bend that never passes 0.87. */
function softCeiling(): Float32Array<ArrayBuffer> {
  const n = 2049
  const c = new Float32Array(n)
  const knee = 0.6
  const top = 0.87
  for (let i = 0; i < n; i++) {
    const x = (i / (n - 1)) * 2 - 1
    const a = Math.abs(x)
    const y = a < knee ? a : knee + (top - knee) * Math.tanh((a - knee) / (top - knee))
    c[i] = Math.sign(x) * y
  }
  return c
}
