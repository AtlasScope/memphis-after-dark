/** Fireworks: the thump of the mortar, the burst, and the answer of the streets around it. */
import { Biquad, TAU, addNWave, between, edges, gauss, rng, struck, type Clip } from './core'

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
 * later, then the walls of the city do, duller each time. Some shells leave a rain of sparks that crack one by one.
 */
export function shell(rate: number, seed: number, crackle: boolean): Clip {
  const r = rng(seed + 291)
  const n = Math.round((crackle ? 3.4 : 2) * rate)
  const half = 0.0026 * between(r, 0.85, 1.3)
  const ground = between(r, 0.011, 0.034)
  const deep = between(r, 41, 53)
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
    for (let i = Math.round(at * rate); i < n; i++) {
      const t = i / rate - at
      const rise = 1 - Math.exp(-t / 0.003)
      x[i]! += (Math.sin(TAU * deep * t) * 0.5 * Math.exp(-t / 0.13) + Math.sin(TAU * deep * 1.83 * t) * 0.28 * Math.exp(-t / 0.08) + breath.step(gauss(r)) * 0.42 * Math.exp(-t / 0.4)) * rise
    }
    return x
  })
  if (crackle)
    for (let k = 0; k < 190; k++) {
      const t = 0.75 + 0.62 * gauss(r) * 0.5 + 0.9 * r()
      if (t < 0.35) continue
      const crack = Biquad.band(rate, between(r, 1700, 5200), 1.4)
      const g = 0.3 * Math.pow(r(), 1.5) * (1 - Math.min(1, Math.max(0, (t - 1.7) / 1.1)))
      const a = (r() * Math.PI) / 2
      const s = Math.round(t * rate)
      for (let i = 0; i < 0.012 * rate && s + i < n; i++) {
        const v = crack.step(gauss(r)) * Math.exp(-i / (0.0016 * rate)) * Math.min(1, i / 4) * g
        channels[0]![s + i]! += v * Math.cos(a)
        channels[1]![s + i]! += v * Math.sin(a)
      }
    }
  for (const x of channels) {
    Biquad.high(rate, 30).run(x)
    edges(x, rate, 0.002, 0.35)
  }
  return struck(rate, channels)
}
