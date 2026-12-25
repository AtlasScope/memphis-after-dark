/** What calls on the wing: geese and cranes in their lines, crows on their way to bed, gulls behind the tows. */
import { Biquad, TAU, add, between, db, gauss, levelled, loopSize, rng, spread, type Clip, type Rng } from './core'

/** How loud the partials of a voice are, from the first on, decibels. */
type Voice = readonly number[]

// Read from recordings: snow geese in flight, a pair of Canada geese going over a lake, a crow, a crane in a clearing.
const SNOW: Voice = [-13, 0, -12, -11, -19, -21, -22, -26, -29, -32]
const LOW: Voice = [-5, 0, -4, -24, -26, -30, -34]
const HIGH: Voice = [-5, 0, -21, -27, -32, -36]
const CROW: Voice = [-30, -20, 0, -13, -20, -24, -25, -27, -28, -29, -30, -32]
const CRANE: Voice = [0, -7, -13, -13, -14, -19]
// This one is not measured.
const GULL: Voice = [-7, 0, -2, -5, -9, -14, -18, -22]

/** Opens in the first part of a call and closes in the last, both given as shares of its length. */
const arc = (u: number, open: number, close: number): number => Math.sin((Math.PI / 2) * Math.min(1, u / open, (1 - u) / close)) ** 2

/** One note of a voice. `pitch` in hertz and `shape` run along it from 0 to 1; `rough` is the crackle in the throat. */
function note(rate: number, r: Rng, seconds: number, voice: Voice, pitch: (u: number) => number, shape: (u: number) => number, rough: number): Float32Array {
  const x = new Float32Array(Math.round(seconds * rate))
  const gains = voice.map(db)
  const from = voice.map(() => TAU * r())
  const throat = Biquad.low(rate, 150, 0.7)
  const norm = Math.sqrt(rate / 340)
  let phase = 0
  for (let i = 0; i < x.length; i++) {
    const u = i / x.length
    const f = pitch(u)
    phase += (TAU * f) / rate
    let v = 0
    for (let k = 0; k < gains.length && (k + 1) * f < 0.46 * rate; k++) v += gains[k]! * Math.sin((k + 1) * phase + from[k]!)
    x[i] = v * shape(u) * (1 + rough * norm * throat.step(gauss(r)))
  }
  return x
}

/** A whole line of them: every bird has its own voice and its own place, and speaks when it likes. */
function line(rate: number, seed: number, birds: number, every: readonly [number, number], say: (r: Rng, own: number) => Float32Array): Clip {
  const n = loopSize(11, rate)
  const out = [new Float32Array(n), new Float32Array(n)]
  const r = rng(seed)
  for (let b = 0; b < birds; b++) {
    const own = (b + 0.5) / birds
    const near = 0.18 + 0.82 * Math.pow(r(), 2)
    const pan = between(r, -0.6, 0.6)
    for (let t = r() * every[1]; t < n / rate; t += between(r, ...every)) spread(out, say(r, own), t * rate, near * between(r, 0.5, 1), pan)
  }
  return levelled(rate, out)
}

/** Snow geese: thin, high yelps from the whole line, and none of them ever quiet for long. One in six is still young, or simply low. */
export const snowGeese = (rate: number): Clip =>
  line(rate, 361, 38, [1.2, 3.8], (r, own) => {
    const f = own > 0.84 ? between(r, 300, 325) : 415 + 90 * own + between(r, -14, 14)
    return note(rate, r, between(r, 0.07, 0.19), SNOW, (u) => f * (1.02 - 0.07 * u) * (0.94 + 0.06 * Math.min(1, u / 0.12)), (u) => arc(u, 0.09, 0.3), 0.25)
  })

/** Canada geese: his voice breaks from a low note into a high one, hers is the high one alone, and they take turns. */
export const honkers = (rate: number): Clip =>
  line(rate, 367, 11, [2, 5], (r, own) => {
    const his = own < 0.55
    const f = (his ? 590 + 110 * own : 640 + 110 * own) * between(r, 0.98, 1.02)
    const x = new Float32Array(Math.round(0.42 * rate))
    if (his) add(x, note(rate, r, 0.12, LOW, (u) => f * (0.68 + 0.1 * u), (u) => 0.8 * arc(u, 0.3, 0.12), 0.7), 0)
    add(x, note(rate, r, between(r, 0.14, 0.24), HIGH, (u) => f * (0.93 + 0.08 * Math.min(1, u / 0.1) - 0.1 * u * u), (u) => arc(u, 0.07, 0.45), 0.35), his ? 0.108 * rate : 0)
    return x
  })

/**
 * Sandhill cranes: clicks, sixteen a second and soon twenty-five, that swell for a third of a second. The young ones of
 * the year still whistle.
 */
export const cranes = (rate: number): Clip =>
  line(rate, 373, 15, [4, 9], (r, own) => {
    if (own > 0.8) return note(rate, r, between(r, 0.3, 0.55), [-9, -30], (u) => (2250 + 260 * own) * (1.03 - 0.06 * u), (u) => arc(u, 0.2, 0.3) * (0.6 + 0.4 * Math.sin(TAU * 14 * u)), 0.3)
    const seconds = between(r, 0.72, 1.05)
    const x = new Float32Array(Math.round((seconds + 0.2) * rate))
    const f = 890 + 200 * own
    for (let t = 0; t < seconds; ) {
      const u = t / seconds
      const beat = between(r, 0.94, 1.06) / (15 + 10 * Math.min(1, u * 1.8))
      const loud = db(-22 * Math.max(0, 1 - u / 0.38)) * Math.min(1, (1 - u) / 0.08)
      add(x, note(rate, r, beat * 1.4, CRANE, (v) => f * (0.9 + 0.12 * Math.min(1, v * 3.5)) * (0.97 + 0.05 * Math.sin(Math.PI * u)), (v) => Math.min(1, v / 0.05) * Math.exp(-4.6 * v) * Math.min(1, (1 - v) / 0.1), 0.9), t * rate, loud)
      t += beat
    }
    // Their windpipe lies coiled in the breastbone, longer than the neck, and rings like the tube of a trombone.
    const pipe = Math.round(rate / 115)
    const soft = Biquad.low(rate, 3400, 0.6)
    for (let i = pipe; i < x.length; i++) x[i]! += 0.42 * soft.step(x[i - pipe]!)
    return x
  })

/** Crows on their way to where they sleep: two to four caws, always the same. */
export function caws(rate: number, r: Rng): Float32Array {
  const f = between(r, 445, 505)
  const times = 2 + Math.floor(r() * 3)
  const length = between(r, 0.2, 0.27)
  const x = new Float32Array(Math.round(times * 0.5 * rate))
  for (let k = 0; k < times; k++) add(x, note(rate, r, length, CROW, (u) => f * (0.84 + 0.16 * Math.sin(Math.PI * Math.pow(u, 0.72))), (u) => arc(u, 0.2, 0.55), 0.5), k * 0.43 * rate, 1 - 0.07 * k)
  return x
}

/** A ring-billed gull: one to three cries that leap up and come down more slowly. */
export function cries(rate: number, r: Rng): Float32Array {
  const f = between(r, 880, 1120)
  const times = 1 + Math.floor(r() * 3)
  const x = new Float32Array(Math.round((times * 0.44 + 0.1) * rate))
  for (let k = 0; k < times; k++) {
    const length = between(r, 0.26, 0.38)
    add(x, note(rate, r, length, GULL, (u) => f * (u < 0.18 ? 0.72 + 0.32 * Math.sin((Math.PI / 2) * (u / 0.18)) : 1.04 - 0.24 * ((u - 0.18) / 0.82) ** 1.5), (u) => arc(u, 0.1, 0.5), 0.4), k * 0.44 * rate, 1 - 0.12 * k)
  }
  return x
}
