/** Steps on a sidewalk. A step is two small blows, the heel and then the ball of the foot, with the sole rolling between them. */
import { Biquad, TAU, between, betweenLog, edges, gauss, rng, struck, type Clip } from './core'

export const SHOES = ['hard', 'soft', 'run', 'wet', 'snow'] as const
export type Shoe = (typeof SHOES)[number]

/** What a blow rings with: hertz, loudness, and seconds until it has faded to a third. */
type Blow = readonly (readonly [hz: number, loud: number, lasts: number])[]
const HEEL: Blow = [
  [105, 0.45, 0.016],
  [275, 0.8, 0.011],
  [960, 0.7, 0.006],
  [2200, 0.75, 0.0038],
]
const SOLE: Blow = [
  [92, 0.9, 0.024],
  [165, 0.8, 0.016],
  [430, 0.3, 0.008],
]

export function step(rate: number, seed: number, shoe: Shoe): Clip {
  const r = rng(601 + seed * 7 + SHOES.indexOf(shoe) * 101)
  const x = new Float32Array(Math.round(0.36 * rate))
  const own = between(r, 0.9, 1.12)
  const blow = (at: number, parts: Blow, loud: number, attack: number): void => {
    for (const [hz, g, lasts] of parts) {
      const w = (TAU * hz * own * between(r, 0.95, 1.05)) / rate
      for (let i = Math.round(at * rate), k = 0; i < x.length && k < lasts * 7 * rate; i++, k++) x[i]! += loud * g * Math.sin(w * k) * (1 - Math.exp(-k / (attack * rate))) * Math.exp(-k / (lasts * rate))
    }
  }
  const rush = (at: number, attack: number, lasts: number, hz: number, q: number, loud: number): void => {
    const f = Biquad.band(rate, hz * own, q)
    for (let i = Math.round(at * rate), k = 0; i < x.length && k < (attack + lasts * 6) * rate; i++, k++) x[i]! += loud * f.step(gauss(r)) * (1 - Math.exp(-k / (attack * rate))) * Math.exp(-k / (lasts * rate))
  }
  // It has begun a moment before zero, or the first sample would be a corner.
  const heel = 0.002
  const ball = heel + between(r, 0.082, 0.112)
  if (shoe === 'hard') {
    blow(heel, HEEL, 1, 0.0006)
    rush(heel, 0.0008, 0.0035, 3200, 0.8, 0.9)
    blow(ball, SOLE, 0.2, 0.002)
    rush(ball, 0.004, 0.014, 1350, 0.8, 0.55)
  } else if (shoe === 'run') {
    blow(heel, SOLE, 1, 0.0015)
    rush(heel, 0.0015, 0.017, 900, 0.7, 1.2)
    rush(heel + 0.055, 0.01, 0.03, 2100, 0.6, 0.3)
  } else if (shoe === 'snow') {
    // The wet snow of Memphis gives way grain by grain, first under the heel and then, longer, under the ball.
    blow(heel, SOLE, 0.35, 0.004)
    for (let k = 0; k < 80; k++) {
      const first = k % 5 < 2
      const crush = (r() + r() + r()) / 3
      rush(heel + (first ? 0.065 * crush : 0.075 + 0.11 * crush), 0.0005, between(r, 0.0014, 0.0038), betweenLog(r, 620, 3300), 1.2, between(r, 0.25, 1) * (first ? 0.6 : 1))
    }
  } else {
    blow(heel, SOLE, shoe === 'wet' ? 0.7 : 1, 0.0025)
    rush(heel, 0.003, 0.014, 640, 0.7, 0.8)
    rush(ball, 0.008, 0.028, 1700, 0.6, 0.34)
    if (shoe === 'wet') {
      rush(heel, 0.007, 0.04, 3500, 0.5, 0.5)
      for (let k = 0; k < 7; k++) rush(heel + between(r, 0.03, 0.2), 0.0008, 0.003, between(r, 2200, 5200), 6, between(r, 0.4, 1.4))
    }
  }
  // A blow pushes the air one way only; a loudspeaker has nothing to gain from that.
  const even = Biquad.high(rate, 48, 0.7)
  for (let i = 0; i < x.length; i++) x[i] = even.step(x[i]!)
  return struck(rate, [edges(x, rate, 0.0005, 0.06)])
}
