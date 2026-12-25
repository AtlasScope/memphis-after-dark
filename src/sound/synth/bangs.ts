/** Fireworks: the thump of the mortar, the burst, the answer of the streets around it, and what the stars do afterwards. */
import { Biquad, TAU, addNWave, between, db, edges, gauss, rng, struck, wander, type Clip } from './core'

/** The powder that throws the shell: a cough from the bottom of a pipe. */
export function mortar(rate: number, seed: number): Clip {
  const r = rng(seed + 281)
  const n = Math.round(0.42 * rate)
  const x = new Float32Array(n)
  const pipe = between(r, 58, 72)
  const puff = Biquad.band(rate, 210, 0.8)
  let phase = 0
  for (let i = 0; i < n; i++) {
    const t = i / rate
    phase += (TAU * pipe * (1 + 0.9 * Math.exp(-t / 0.018))) / rate
    x[i] = (Math.sin(phase) * Math.exp(-t / 0.055) + puff.step(gauss(r)) * 1.6 * Math.exp(-t / 0.035)) * (1 - Math.exp(-t / 0.002))
  }
  Biquad.high(rate, 34).run(x)
  return struck(rate, [edges(x, rate, 0.0005, 0.1)])
}

/**
 * A shell some hundred metres away. The charge sends out one short wave of pressure; the ground gives it back a moment
 * later, then the walls of the city do, duller each time. A salute holds flash powder instead of stars: one hard clap.
 */
export function shell(rate: number, seed: number, salute: boolean): Clip {
  const r = rng(seed + (salute ? 296 : 291))
  const n = Math.round(2 * rate)
  const half = (salute ? 0.0015 : 0.0026) * between(r, 0.85, 1.3)
  const ground = between(r, 0.011, 0.034)
  const deep = salute ? between(r, 66, 80) : between(r, 41, 53)
  const body = salute ? 0.6 : 1
  const channels = [0, 1].map((ear) => {
    const x = new Float32Array(n)
    const at = 0.012
    addNWave(x, at * rate, half * rate, 0.00012 * rate, 1)
    addNWave(x, (at + ground) * rate, half * 1.1 * rate, 0.0002 * rate, 0.55)
    // Fronts across the street answer first, towers farther off later; no wall gives back the edge of the bang.
    for (let k = 0; k < 14; k++) {
      const late = 0.09 + 1.25 * Math.pow(r(), 1.4) + ear * 0.006 * r()
      addNWave(x, (at + late) * rate, half * between(r, 1.5, 2.8) * rate, between(r, 0.0006, 0.0014) * rate, 0.34 * Math.exp(-late / 0.55) * between(r, 0.4, 1.2) * (r() < 0.5 ? 1 : -1))
    }
    // The ball of gas itself, and the long breath in the streets afterwards.
    const breath = Biquad.low(rate, 380, 0.6)
    const edge = Biquad.high(rate, 1100, 0.7)
    for (let i = Math.round(at * rate); i < n; i++) {
      const t = i / rate - at
      const rise = 1 - Math.exp(-t / 0.003)
      x[i]! += body * (Math.sin(TAU * deep * t) * 0.5 * Math.exp(-t / 0.13) + Math.sin(TAU * deep * 1.83 * t) * 0.28 * Math.exp(-t / 0.08) + breath.step(gauss(r)) * 0.42 * Math.exp(-t / 0.4)) * rise
      if (t < 0.09) x[i]! += edge.step(gauss(r)) * (salute ? 0.5 : 0.1) * Math.exp(-t / 0.011) * Math.min(1, t / 0.0004)
    }
    return x
  })
  return finished(rate, channels)
}

/** What the stars of some shells have to say after the burst: they crack, or split all at once, or hiss on their way down. */
export type Stars = 'crackle' | 'split' | 'sizzle'

export function stars(rate: number, seed: number, name: Stars): Clip {
  const r = rng(seed + 301)
  const n = Math.round({ crackle: 1.8, split: 0.6, sizzle: 3.4 }[name] * rate)
  const channels = [new Float32Array(n), new Float32Array(n)]
  if (name === 'sizzle')
    // Charcoal and metal burning in the air: a hiss that flutters and sinks.
    channels.forEach((x, ear) => {
      const high = Biquad.high(rate, 2400, 0.7)
      const flutter = wander(n, rate, seed + 303 + ear, 5, 40)
      for (let i = 0; i < n; i++) {
        const t = i / rate
        x[i] = high.step(gauss(r)) * 0.05 * (1 - Math.exp(-t / 0.3)) * Math.exp(-((t / 1.7) ** 2)) * db(4 * flutter[i]!)
      }
    })
  for (let k = { crackle: 240, split: 13, sizzle: 70 }[name]; k > 0; k--) {
    // The stars of a crackling shell burn out within half a second of each other, and each ends in a handful of cracks.
    const t = name === 'crackle' ? 0.42 * r() + 0.12 * r() + 0.62 * Math.pow(r(), 1.3) : name === 'split' ? 0.075 * r() : 0.25 + 2.7 * r()
    const g = name === 'crackle' ? 0.4 * Math.pow(r(), 1.4) : name === 'split' ? between(r, 0.5, 1) : 0.16 * Math.pow(r(), 2) * Math.exp(-t / 1.6)
    const crack = Biquad.band(rate, name === 'split' ? between(r, 1300, 2900) : between(r, 1800, 5600), 1.3)
    const a = (r() * Math.PI) / 2
    const s = Math.round((t + 0.004) * rate)
    const fall = (name === 'split' ? 0.0026 : 0.0016) * rate
    for (let i = 0; i < 0.014 * rate && s + i < n; i++) {
      const v = crack.step(gauss(r)) * Math.exp(-i / fall) * Math.min(1, i / 4) * g
      channels[0]![s + i]! += v * Math.cos(a)
      channels[1]![s + i]! += v * Math.sin(a)
    }
  }
  return finished(rate, channels)
}

function finished(rate: number, channels: Float32Array[]): Clip {
  for (const x of channels) {
    Biquad.high(rate, 30).run(x)
    edges(x, rate, 0.002, 0.35 * Math.min(1, x.length / rate / 2))
  }
  return struck(rate, channels)
}
