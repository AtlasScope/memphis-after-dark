/** Machines that never stop: gas turbines behind their silencers, and the fans that carry the heat of computers away. */
import { between, breathe, levelled, loopSize, noiseLoop, rng, spectrum, addTones, wander, type Clip } from './core'

/** A yard full of gas turbines from a few hundred metres: a breath without end, and in it the ring of the generators. */
export function turbines(rate: number): Clip {
  const n = loopSize(9, rate)
  const x = noiseLoop(n, rate, 251, spectrum([
    [24, -13],
    [48, -4],
    [95, 0],
    [190, -2],
    [380, -6],
    [800, -12],
    [1600, -19],
    [3200, -28],
    [7000, -46],
  ]))
  // All of them run in step with the grid, so nothing beats; what moves is the wind between here and there.
  addTones(x, rate, 252, [
    [60, -17],
    [120, -12],
    [187, -15],
    [240, -20],
    [374, -21],
    [748, -30],
    [2990, -41],
  ])
  x.forEach((c, i) => breathe(c, wander(n, rate, 253 + i, 0.12, 0.8), 1.5))
  return levelled(rate, x)
}

/** Hundreds of fans that all mean to turn at one speed and never quite do. */
export function fans(rate: number): Clip {
  const n = loopSize(9, rate)
  const x = noiseLoop(n, rate, 261, spectrum([
    [40, -17],
    [95, -9],
    [200, -3],
    [450, 0],
    [900, -4],
    [1800, -12],
    [4000, -25],
    [7500, -40],
  ]))
  const r = rng(262)
  addTones(x, rate, 263, Array.from({ length: 14 }, () => between(r, 93, 101)).flatMap((f) => [
    [f, between(r, -27, -21)],
    [2 * f, between(r, -32, -26)],
    [3 * f, between(r, -40, -33)],
  ] as const))
  x.forEach((c, i) => breathe(c, wander(n, rate, 264 + i, 0.1, 0.6), 0.7))
  return levelled(rate, x)
}
