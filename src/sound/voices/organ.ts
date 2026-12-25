/**
 * POWER in the band: a tonewheel organ through a rotating speaker. Three keys, nine drawbars in three groups that open
 * with the load on the grid. Without mains the wheels run down and the pitch sinks with them.
 */
import { smoothstep } from '../../core/math'
import type { Hold } from '../score'
import { midiHz, rng } from '../synth/core'
import { Dial } from '../graph'
import type { Booth } from './booth'

const KEYS = 3
/** Drawbars as harmonics of the note an octave below the key: 16', 5 1/3', 8' | 4', 2 2/3' | 2', 1 3/5', 1 1/3', 1'. */
const GROUPS: readonly (readonly (readonly [harmonic: number, level: number])[])[] = [
  [
    [1, 0.62],
    [3, 0.26],
    [2, 1],
  ],
  [
    [4, 1],
    [6, 0.5],
  ],
  [
    [8, 0.8],
    [10, 0.35],
    [12, 0.35],
    [16, 0.6],
  ],
]

/** Level of each group when fully drawn: three keys together stay in the straight part of the preamplifier. */
const DRAWN = [0.1, 0.074, 0.066] as const

interface Key {
  midi: number
  tones: OscillatorNode[]
  gate: GainNode[]
}

export class Organ {
  private readonly keys: Key[] = []
  private readonly bars: Dial[]
  private readonly pedal: Dial
  private readonly click: AudioBuffer
  private readonly clicks: GainNode
  private readonly mains: Dial
  private readonly wheel: ConstantSourceNode
  private readonly wheelDial: Dial
  private readonly rotors: { horn: Dial[]; drum: Dial[] }

  constructor(private readonly booth: Booth) {
    const { ctx } = booth
    const strip = booth.graph.band.power
    const pre = booth.gain(0)
    this.pedal = new Dial(pre.gain, 0.5)
    const drive = ctx.createWaveShaper()
    drive.curve = valve()
    const mains = booth.gain(1)
    this.mains = new Dial(mains.gain, 0.9)
    // The curve leans to one side, as a single valve does; the capacitor after it takes the offset away.
    const capacitor = booth.filter('highpass', 38)
    pre.connect(drive).connect(capacitor).connect(mains)
    // The wheels lose speed when the current goes, and everything on them goes flat together.
    this.wheel = ctx.createConstantSource()
    this.wheel.offset.value = 0
    this.wheelDial = new Dial(this.wheel.offset, 1.1)
    this.wheel.start()

    const waves = GROUPS.map((group) => {
      const imag = new Float32Array(18)
      for (const [h, level] of group) imag[h] = level
      return ctx.createPeriodicWave(new Float32Array(18), imag, { disableNormalization: true })
    })
    const groups = GROUPS.map((_, i) => booth.gain(i === 0 ? DRAWN[0] : 0, pre))
    this.bars = groups.map((g) => new Dial(g.gain, 1.6))
    for (let k = 0; k < KEYS; k++) {
      const key: Key = { midi: 0, tones: [], gate: [] }
      for (let g = 0; g < GROUPS.length; g++) {
        const o = ctx.createOscillator()
        o.setPeriodicWave(waves[g]!)
        o.frequency.value = 110
        slowDetune(o)
        booth.dragCents.connect(o.detune)
        this.wheel.connect(o.detune)
        const gate = booth.gain(0, groups[g]!)
        o.connect(gate)
        o.start()
        key.tones.push(o)
        key.gate.push(gate)
      }
      this.keys.push(key)
    }

    this.click = keyClick(ctx)
    this.clicks = booth.gain(0.03, pre)
    this.rotors = this.leslie(mains, strip.dry, strip.wet)
  }

  /** The cabinet: above 800 Hz a spinning horn, heard bending towards and away from two microphones; below it a drum that only swells. */
  private leslie(input: AudioNode, dry: AudioNode, wet: AudioNode): { horn: Dial[]; drum: Dial[] } {
    const { booth } = this
    const { ctx } = booth
    const lfo = (hz: number, quarter: boolean): OscillatorNode => {
      const o = ctx.createOscillator()
      if (quarter) o.setPeriodicWave(ctx.createPeriodicWave(new Float32Array([0, 1]), new Float32Array([0, 0])))
      o.frequency.value = hz
      o.start(0)
      return o
    }
    const horn = [lfo(0.8, false), lfo(0.8, true)] as const
    const drum = [lfo(0.67, false), lfo(0.67, true)] as const
    const out = booth.gain(0.3, dry)
    out.connect(booth.gain(0.3, wet))
    const top = booth.filter('highpass', 800, 0.7)
    const low = booth.filter('lowpass', 800, 0.7)
    input.connect(top)
    input.connect(low)
    for (const side of [0, 1] as const) {
      const pan = booth.pan(side ? 0.62 : -0.62, out)
      const d = ctx.createDelay(0.01)
      d.delayTime.value = 0.0016
      horn[side].connect(booth.gain(0.00052)).connect(d.delayTime)
      const facing = booth.gain(0.62)
      horn[side ? 0 : 1].connect(booth.gain(0.24)).connect(facing.gain)
      top.connect(d).connect(facing).connect(pan)
      const swell = booth.gain(0.78)
      drum[side].connect(booth.gain(0.13)).connect(swell.gain)
      low.connect(swell).connect(booth.pan(side ? 0.35 : -0.35, out))
    }
    return { horn: horn.map((o) => new Dial(o.frequency, 0.8)), drum: drum.map((o) => new Dial(o.frequency, 2.2)) }
  }

  /** Continuous state: load 0..1 pulls the drawbars, power 0..1 turns the wheels, and a full room gets the fast rotor at the peak of a chorus. */
  set(load: number, power: number, fast: boolean, now: number): void {
    const [second, third] = drawbars(load)
    this.bars[1]!.to(DRAWN[1] * second, now)
    this.bars[2]!.to(DRAWN[2] * third, now)
    this.mains.to(power, now, power > this.mains.value ? 1.4 : 0.9)
    this.wheelDial.to(power > 0.5 ? -40 * (1 - power) : -1900 * (1 - power), now, power > 0.5 ? 0.7 : 1.5)
    for (const d of this.rotors.horn) d.to(fast ? 6.7 : 0.8, now)
    for (const d of this.rotors.drum) d.to(fast ? 5.7 : 0.67, now)
  }

  hold(h: Hold, at: number): void {
    this.pedal.to(h.swell, at)
    // Fingers move to the nearest new key; a key that both chords share is simply kept down.
    const want = [...h.keys]
    const free: Key[] = []
    for (const k of this.keys) {
      const i = want.indexOf(k.midi)
      if (i >= 0) want.splice(i, 1)
      else free.push(k)
    }
    let finger = 0
    for (const k of free) {
      const next = want.shift() ?? 0
      if (next === k.midi) continue
      const t = at + finger++ * 0.013
      if (k.midi) for (const g of k.gate) g.gain.setTargetAtTime(0, t, 0.006)
      if (next) {
        const down = k.midi ? t + 0.03 : t
        const f = midiHz(next) / 2
        for (const o of k.tones) o.frequency.setValueAtTime(f, down)
        for (const g of k.gate) g.gain.setTargetAtTime(1, down, 0.004)
        this.booth.shot(this.click, down, 1, this.clicks, { rate: 0.8 + 0.1 * finger })
      }
      k.midi = next
    }
  }
}

/** How far the two upper drawbars are out, 0..1. Between a mild night and a July afternoon the load on the grid triples, and the organ goes from a hum to a full voice. */
export function drawbars(load: number): [second: number, third: number] {
  return [0.1 + 0.9 * smoothstep(0.26, 0.56, load), smoothstep(0.36, 0.85, load)]
}

/** Detune is followed in steps of 128 samples where the browser allows it: far cheaper, and nobody can hear the steps. */
function slowDetune(o: OscillatorNode): void {
  try {
    o.detune.automationRate = 'k-rate'
  } catch {
    // Some browsers fix the rate; they still play in tune.
  }
}

/** The preamplifier: almost clean, leaning into its curve when several keys and drawbars add up. */
function valve(): Float32Array<ArrayBuffer> {
  const n = 1025
  const c = new Float32Array(n)
  for (let i = 0; i < n; i++) {
    const x = (i / (n - 1)) * 2 - 1
    c[i] = (Math.tanh(1.7 * x + 0.12) - Math.tanh(0.12)) / 1.5
  }
  return c
}

/** Contacts closing at slightly different moments: a tick the organ was built to avoid and players came to love. */
function keyClick(ctx: BaseAudioContext): AudioBuffer {
  const b = ctx.createBuffer(1, Math.round(ctx.sampleRate * 0.012), ctx.sampleRate)
  const x = b.getChannelData(0)
  const r = rng(77)
  let lp = 0
  let slow = 0
  for (let i = 0; i < x.length; i++) {
    const white = r() * 2 - 1
    lp += 0.35 * (white - lp)
    slow += 0.05 * (lp - slow)
    x[i] = (lp - slow) * Math.exp(-i / (0.0022 * ctx.sampleRate)) * Math.min(1, i / 12)
  }
  return b
}
