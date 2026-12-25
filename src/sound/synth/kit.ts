/** A small drum kit played with brushes and a soft beater, plus a shaker. Every stroke is a little different. */
import { Biquad, Saturator, TAU, between, betweenLog, edges, gauss, rng, type Clip, type Rng } from './core'

function burst(n: number, r: Rng): Float32Array {
  const x = new Float32Array(n)
  for (let i = 0; i < n; i++) x[i] = gauss(r)
  return x
}

function clip(x: Float32Array, rate: number, level: number): Clip {
  let p = 0
  for (let i = 0; i < x.length; i++) p = Math.max(p, Math.abs(x[i]!))
  for (let i = 0; i < x.length; i++) x[i]! *= level / (p + 1e-9)
  return { rate, channels: [edges(x, rate, 0.0004, 0.02)] }
}

/** A wide old bass drum with a felt beater: a push of air rather than a thump. */
export function kick(rate: number, seed: number): Clip {
  const r = rng(seed)
  const x = new Float32Array(Math.round(0.55 * rate))
  const base = between(r, 50, 52)
  let phase = 0
  for (let i = 0; i < x.length; i++) {
    const t = i / rate
    const f = base * (1 + 1.15 * Math.exp(-t / 0.018) + 0.12 * Math.exp(-t / 0.09))
    phase += (TAU * f) / rate
    const rise = 1 - Math.exp(-t / 0.0022)
    x[i] = Math.sin(phase) * rise * Math.exp(-t / 0.115) + 0.16 * Math.sin(phase * 1.59 + 0.6) * rise * Math.exp(-t / 0.05)
  }
  const felt = Biquad.low(rate, 900, 0.7)
  for (let i = 0; i < 0.02 * rate; i++) x[i]! += felt.step(gauss(r)) * 0.5 * Math.exp(-i / (0.004 * rate))
  new Saturator(1.5, 0.12).run(x)
  Biquad.high(rate, 28).run(x)
  return clip(x, rate, 0.8)
}

/** A tap with the brush: the wires land one after another, and the snares answer underneath. */
export function brushTap(rate: number, seed: number): Clip {
  const r = rng(seed)
  const x = new Float32Array(Math.round(0.4 * rate))
  // Forty-odd wires arrive within about fifteen milliseconds of each other.
  const wires = burst(x.length, r)
  const land = new Float32Array(x.length)
  for (let k = 0; k < 44; k++) {
    const at = Math.round((0.0005 + 0.014 * Math.pow(r(), 1.2)) * rate)
    const g = between(r, 0.4, 1)
    const fall = between(r, 0.0025, 0.007) * rate
    for (let i = 0; i < fall * 6; i++) if (at + i < x.length) land[at + i]! += g * Math.exp(-i / fall)
  }
  const hiss = Biquad.band(rate, between(r, 3000, 3700), 0.45)
  const top = Biquad.low(rate, 8200, 0.6)
  for (let i = 0; i < x.length; i++) x[i] = top.step(hiss.step(wires[i]! * land[i]!)) * 0.5
  // The shell and head, tuned low.
  for (const [f, g, fall] of [
    [178, 0.52, 0.062],
    [283, 0.2, 0.04],
    [336, 0.24, 0.05],
    [512, 0.1, 0.025],
  ] as const) {
    const w = (TAU * f * between(r, 0.993, 1.007)) / rate
    for (let i = 0; i < x.length; i++) {
      const t = i / rate
      x[i]! += Math.sin(w * i) * g * (1 - Math.exp(-t / 0.0025)) * Math.exp(-t / fall)
    }
  }
  const snares = burst(x.length, r)
  const low = Biquad.high(rate, 1700, 0.7)
  const high = Biquad.low(rate, 7000, 0.7)
  for (let i = 0; i < x.length; i++) {
    const t = i / rate
    x[i]! += high.step(low.step(snares[i]!)) * 0.13 * (1 - Math.exp(-t / 0.004)) * Math.exp(-t / between(r, 0.069, 0.071))
  }
  // Single wires stand out too sharply; tape would have rounded them.
  let p = 0
  for (const v of x) p = Math.max(p, Math.abs(v))
  new Saturator(2.6 / p, 0).run(x)
  return clip(x, rate, 0.6)
}

/** One slow circle of the brush on a coated head, about a beat long. It swells and leans, and never starts or stops. */
export function brushSwirl(rate: number, seed: number): Clip {
  const r = rng(seed)
  const x = burst(Math.round(1.25 * rate), r)
  const n = x.length
  const grain = Biquad.band(rate, 2500, 0.55)
  const coat = Biquad.band(rate, 5200, 0.8)
  const floor = Biquad.high(rate, 700, 0.7)
  let rough = 0
  for (let i = 0; i < n; i++) {
    const t = i / n
    const turn = 0.5 - 0.5 * Math.cos(TAU * Math.pow(t, 0.82))
    rough += 0.02 * (gauss(r) - rough)
    x[i] = floor.step(grain.step(x[i]!) + 0.45 * turn * coat.step(x[i]!)) * Math.pow(turn, 1.15) * (1 + 1.6 * rough)
  }
  return clip(x, rate, 0.5)
}

/** The stick laid across the rim. */
export function rim(rate: number, seed: number): Clip {
  const r = rng(seed)
  const x = new Float32Array(Math.round(0.16 * rate))
  for (const [f, g, fall] of [
    [415, 0.8, 0.016],
    [782, 0.55, 0.011],
    [1690, 0.6, 0.008],
    [2540, 0.25, 0.005],
  ] as const) {
    const w = (TAU * f * between(r, 0.985, 1.015)) / rate
    for (let i = 0; i < x.length; i++) x[i]! += Math.sin(w * i) * g * Math.exp(-i / (fall * rate))
  }
  const knock = Biquad.band(rate, 1500, 0.6)
  for (let i = 0; i < 0.01 * rate; i++) x[i]! += knock.step(gauss(r)) * 0.8 * Math.exp(-i / (0.0012 * rate))
  Biquad.low(rate, 5000).run(x)
  return clip(x, rate, 0.6)
}

/** Two cymbals: a crowd of unrelated modes, dark for a pair of old hats. `open` 0 is closed with the foot. */
export function hat(rate: number, seed: number, open: number): Clip {
  const r = rng(seed)
  const length = 0.09 + 0.6 * open
  const x = new Float32Array(Math.round(length * rate))
  const fall = 0.021 + 0.13 * open
  for (let k = 0; k < 46; k++) {
    const f = betweenLog(r, 2300, 11500)
    const w = (TAU * f) / rate
    const g = between(r, 0.4, 1) * Math.pow(f / 5200, f < 5200 ? 0.9 : -0.8)
    const d = fall * between(r, 0.6, 1.25) * Math.pow(5000 / f, 0.35) * rate
    const p = r() * TAU
    for (let i = 0; i < Math.min(x.length, d * 7); i++) x[i]! += Math.sin(w * i + p) * g * Math.exp(-i / d)
  }
  const wash = Biquad.high(rate, 4200, 0.7)
  for (let i = 0; i < x.length; i++) x[i]! += wash.step(gauss(r)) * 2.6 * Math.exp(-i / (fall * 0.55 * rate))
  Biquad.high(rate, 2600, 0.7).run(x)
  Biquad.low(rate, 9200, 0.6).run(x)
  return clip(x, rate, 0.55)
}

/** The hats closed with the foot: a soft chick with some air in it. */
export function hatFoot(rate: number, seed: number): Clip {
  const x = hat(rate, seed, 0.02).channels[0]!
  const r = rng(seed + 500)
  const air = Biquad.band(rate, 1250, 0.9)
  for (let i = 0; i < x.length; i++) {
    const t = i / rate
    // Two cymbals take a moment to meet.
    x[i] = (x[i]! * 0.7 + air.step(gauss(r)) * 0.36 * Math.exp(-t / 0.009)) * (1 - Math.exp(-t / 0.0013))
  }
  return clip(x, rate, 0.5)
}

/** A gourd with a few dozen seeds in it: each stroke is the seeds crossing and piling up on the far side. */
export function shaker(rate: number, seed: number, accent: boolean): Clip {
  const r = rng(seed)
  const x = new Float32Array(Math.round(0.17 * rate))
  const lean = accent ? 0.042 : 0.052
  for (let k = 0; k < 420; k++) {
    // Arrival times bunch towards the end of the throw.
    const at = lean + 0.017 * gauss(r) * (r() < 0.35 ? 1.9 : 1)
    if (at < 0 || at > 0.14) continue
    const i0 = Math.round(at * rate)
    const f = betweenLog(r, 3300, 7600)
    const w = (TAU * f) / rate
    const g = between(r, 0.1, 1)
    for (let i = 0; i < 0.0035 * rate && i0 + i < x.length; i++) x[i0 + i]! += Math.sin(w * i) * g * Math.exp(-i / (0.0007 * rate))
  }
  Biquad.high(rate, 2400).run(x)
  Biquad.low(rate, 9000, 0.6).run(x)
  return clip(x, rate, accent ? 0.5 : 0.36)
}
