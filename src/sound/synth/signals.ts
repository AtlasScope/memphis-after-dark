/** Sounds made to be heard far away: a church bell and a warning siren. */
import { TAU, breathe, edges, gauss, levelled, loopSize, noiseLoop, rng, spectrum, struck, addTones, wander, Biquad, type Clip } from './core'

/** Pitch of the bell as the ear takes it, hertz: D above middle C, a bell of more than a ton. */
export const STRIKE = 293.7

/**
 * A bell tuned the way founders tune them, one stroke. Under the note lies the hum an octave below, over it the minor
 * third that makes every church bell a little sad, then fifth and octave; what is higher only makes the blow.
 */
export function bell(rate: number): Clip {
  const r = rng(311)
  const n = Math.round(8.5 * rate)
  const x = new Float32Array(n)
  for (const [ratio, gain, fall] of [
    [0.5, 0.5, 2.8],
    [1, 0.5, 2.2],
    [1.2, 0.6, 2],
    [1.5, 0.2, 1.2],
    [2, 0.9, 1.35],
    [2.52, 0.2, 0.7],
    [2.66, 0.17, 0.62],
    [3.01, 0.44, 0.8],
    [4.17, 0.4, 0.46],
    [5.43, 0.26, 0.3],
    [6.8, 0.17, 0.2],
    [8.2, 0.1, 0.13],
  ] as const) {
    // No bell is perfectly round, so every tone is two, a hair apart, and the whole thing breathes as it dies away.
    for (const side of [-1, 1]) {
      const w = (TAU * STRIKE * ratio * (1 + side * 0.00055)) / rate
      const p = r() * TAU
      const g = gain * (side < 0 ? 0.8 : 0.2)
      for (let i = 0; i < n; i++) x[i]! += Math.sin(w * i + p) * g * Math.exp(-i / (fall * rate))
    }
  }
  const iron = Biquad.band(rate, 2600, 0.9)
  for (let i = 0; i < n; i++) {
    const t = i / rate
    x[i] = x[i]! * (1 - Math.exp(-t / 0.0011)) + (t < 0.03 ? iron.step(gauss(r)) * 0.9 * Math.exp(-t / 0.004) : 0)
  }
  Biquad.high(rate, 60).run(x)
  return struck(rate, [edges(x, rate, 0.0004, 1.2)])
}

/** Pitch of the siren loop, hertz. The larger kind turns at this pitch, the more common one at 790. */
export const ROTOR = 500

/** An outdoor warning siren at full speed. A rotor chops the air of a blower into something between a triangle and a square. */
export function siren(rate: number): Clip {
  const n = loopSize(4, rate)
  const [x] = noiseLoop(n, rate, 271, spectrum([
    [150, -24],
    [500, -8],
    [1000, 0],
    [2000, -5],
    [4500, -17],
    [7500, -34],
  ]))
  addTones([x], rate, 272, [
    [ROTOR, 17],
    [2 * ROTOR, 8.5],
    [3 * ROTOR, 7],
    [4 * ROTOR, -1],
    [5 * ROTOR, -2],
    [6 * ROTOR, -9],
    [7 * ROTOR, -11],
  ])
  breathe(x, wander(n, rate, 273, 0.4, 2.5), 0.5)
  return levelled(rate, [x])
}
