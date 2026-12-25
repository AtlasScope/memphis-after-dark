/** An electric guitar with a warm neck pickup into a small open-backed amplifier. Whole phrases are played at once. */
import { Biquad, Saturator, TAU, edges, type Clip } from './core'
import { playString, type StringMake, type Touch } from './string'

export interface GuitarNote extends Touch {
  /** 0 is the low E string, 5 the high E. */
  string: number
}

export interface GuitarTone {
  /** 1 through the amplifier, 0 just the body of the instrument in the room. */
  amp: number
  /** Depth and speed of the amplifier's tremolo. */
  tremolo: number
  tremoloRate: number
}

export const STRINGS = [40, 45, 50, 55, 59, 64] as const

const make = (string: number): StringMake => ({
  ring: 6.4,
  ref: 52,
  ringSlope: 0.6,
  dull: [0.3, 0.27, 0.24, 0.21, 0.16, 0.14][string]!,
  open: STRINGS[string]!,
  pickAt: 0.165,
  pickupAt: 0.235,
  edge: 0.24,
  scrape: 0.12,
  stop: 0.11,
})

/** Smooths peaks the way a small valve amplifier does when its supply sags; it also lets quiet tails sing on. */
function sag(x: Float32Array, rate: number, threshold: number, ratio: number): Float32Array {
  const up = 1 - Math.exp(-1 / (0.006 * rate))
  const down = 1 - Math.exp(-1 / (0.16 * rate))
  let env = 0
  for (let i = 0; i < x.length; i++) {
    const a = Math.abs(x[i]!)
    env += (a > env ? up : down) * (a - env)
    if (env > threshold) x[i]! *= Math.pow(env / threshold, 1 / ratio - 1)
  }
  return x
}

function amplifier(x: Float32Array, rate: number, seed: number, tone: GuitarTone): Float32Array {
  // Pickup and cable resonate together just above the voice of the string, then everything falls away.
  Biquad.low(rate, 3600, 1.5).run(x)
  Biquad.high(rate, 80, 0.7).run(x)
  Biquad.peak(rate, 420, 0.8, -3).run(x)
  // Treble reaches the valves stronger than bass: the note sings while the low strings stay clear.
  Biquad.shelfHigh(rate, 1100, 7).run(x)
  sag(x, rate, 0.13, 2.4)
  new Saturator(2.7, 0.18).run(x)
  Biquad.high(rate, 40).run(x)
  // One twelve-inch loudspeaker in an open cabinet.
  Biquad.high(rate, 84, 1.05).run(x)
  Biquad.peak(rate, 150, 1, 1.8).run(x)
  Biquad.shelfHigh(rate, 1300, 3).run(x)
  Biquad.peak(rate, 2600, 1, 4.5).run(x)
  Biquad.low(rate, 5200, 0.85).run(x)
  Biquad.low(rate, 6800, 0.62).run(x)
  if (tone.tremolo > 0) {
    const w = (TAU * tone.tremoloRate) / rate
    const phase = (seed % 97) / 97
    for (let i = 0; i < x.length; i++) x[i]! *= 1 - tone.tremolo * (0.5 + 0.5 * Math.sin(w * i + TAU * phase))
  }
  return x
}

/** The same strings with the power off: what the wood gives back. */
function body(x: Float32Array, rate: number): Float32Array {
  const dry = x.slice()
  const modes = [
    [108, 9, 0.5],
    [204, 14, 0.9],
    [392, 18, 0.55],
    [540, 16, 0.5],
    [880, 12, 0.4],
    [1450, 7, 0.35],
  ] as const
  x.fill(0)
  for (const [f, q, g] of modes) {
    const b = Biquad.band(rate, f, q)
    for (let i = 0; i < x.length; i++) x[i]! += b.step(dry[i]!) * g
  }
  const air = Biquad.high(rate, 700)
  const top = Biquad.low(rate, 5200)
  for (let i = 0; i < x.length; i++) x[i]! += top.step(air.step(dry[i]!)) * 0.34
  return x
}

/** Renders a phrase, `length` seconds long, tails included. */
export function guitar(notes: readonly GuitarNote[], length: number, rate: number, seed: number, tone: GuitarTone): Clip {
  const mix = new Float32Array(Math.ceil(length * rate))
  for (let s = 0; s < STRINGS.length; s++) {
    const mine = notes.filter((n) => n.string === s)
    if (!mine.length) continue
    const x = playString(mine, length, rate, seed * 7 + s, make(s))
    for (let i = 0; i < x.length; i++) mix[i]! += x[i]!
  }
  const out = new Float32Array(mix.length)
  if (tone.amp > 0) {
    const x = amplifier(mix.slice(), rate, seed, tone)
    for (let i = 0; i < x.length; i++) out[i]! += x[i]! * tone.amp * 0.52
  }
  if (tone.amp < 1) {
    const x = body(mix, rate)
    for (let i = 0; i < x.length; i++) out[i]! += x[i]! * (1 - tone.amp) * 0.5
  }
  return { rate, channels: [edges(out, rate, 0.0005, 0.25)] }
}
