/** The air of a place, as what is left of a single clap: a few early echoes, then a tail whose colours fade at their own speed. */
import { Biquad, between, db, edges, gauss, loudness, rng, scale, type Clip } from './core'

export type Room = 'studio' | 'river' | 'street' | 'bridge'

interface Shape {
  seconds: number
  /** How loud a steady sound comes back when all of it is sent in, dB against the sound itself. */
  answer: number
  /** Before the first echo, seconds. */
  wait: number
  /** Time to fall by 60 dB in bands centred on 125, 500, 2000 and 6000 Hz. */
  fall: readonly [number, number, number, number]
  /** Loudness of the bands in the tail, dB. */
  tint: readonly [number, number, number, number]
  /** Seconds over which the tail builds up. */
  bloom: number
  tail: number
  /** Single echoes: seconds, loudness, and the frequency above which they are dull. */
  echoes: readonly (readonly [at: number, level: number, bright: number])[]
}

const SHAPES: Record<Room, Shape> = {
  // An old picture house with a sloping floor and drapes, which is what the best rooms in Memphis were.
  studio: {
    seconds: 1.6,
    answer: 1.5,
    wait: 0.013,
    fall: [1.55, 1.3, 1.05, 0.62],
    tint: [-3, 0, -1.5, -6],
    bloom: 0.012,
    tail: 1,
    echoes: [
      [0.0131, 0.5, 5200],
      [0.0187, -0.42, 4600],
      [0.0263, 0.36, 4300],
      [0.0341, 0.3, 3600],
      [0.0472, -0.24, 3200],
      [0.0613, 0.18, 2800],
    ],
  },
  // Open water: almost nothing comes back, and what does has been a long way.
  river: {
    seconds: 1.8,
    answer: 0,
    wait: 0.05,
    fall: [2, 1.7, 1.1, 0.4],
    tint: [0, 0, -5, -16],
    bloom: 0.22,
    tail: 1,
    echoes: [
      [0.21, 0.2, 1500],
      [0.47, 0.16, 1200],
      [0.83, -0.1, 900],
    ],
  },
  // Brick on both sides: quick, hard, uneven returns.
  street: {
    seconds: 1.2,
    answer: 3,
    wait: 0.018,
    fall: [1.2, 1.15, 0.85, 0.45],
    tint: [-5, 0, 0, -7],
    bloom: 0.02,
    tail: 0.8,
    echoes: [
      [0.021, 0.6, 5200],
      [0.043, -0.42, 4200],
      [0.071, 0.5, 3600],
      [0.092, 0.26, 3200],
      [0.142, -0.3, 2600],
      [0.213, 0.2, 2000],
    ],
  },
  // Water below, steel and concrete thirty metres above: a clap goes up and down between them.
  bridge: {
    seconds: 2,
    answer: 4,
    wait: 0.03,
    fall: [2.4, 1.9, 1.2, 0.5],
    tint: [2, 0, -4, -12],
    bloom: 0.06,
    tail: 0.8,
    echoes: [
      [0.172, 0.62, 2400],
      [0.344, -0.34, 1700],
      [0.516, 0.2, 1200],
    ],
  },
}

/** Noise of the colour a city has: falling towards the treble, with not much left above three kilohertz. */
function dusk(x: Float32Array, rate: number): Float32Array {
  const y = new Float32Array(x.length)
  let a = 0
  let b = 0
  let c = 0
  for (let i = 0; i < x.length; i++) {
    const v = x[i]!
    a = 0.99765 * a + 0.099046 * v
    b = 0.963 * b + 0.2965164 * v
    c = 0.57 * c + 1.0526913 * v
    y[i] = a + b + c + 0.1848 * v
  }
  return Biquad.low(rate, 3000, 0.6).run(y)
}

/** How much louder such a noise comes back from a room than it went in, dB. */
export function answerOf(channels: readonly Float32Array[], rate: number): number {
  const clap = new Float32Array(channels[0]!.length)
  clap[0] = 1
  const straight = dusk(clap, rate)
  return loudness(channels.map((x) => dusk(x, rate)), rate) - loudness([straight, straight], rate)
}

export function room(name: Room, rate: number, shorter: number): Clip {
  const s = SHAPES[name]
  const n = Math.round(s.seconds * shorter * rate)
  const channels = [0, 1].map((side) => {
    const r = rng(name.length * 101 + side * 7 + 3)
    const out = new Float32Array(n)
    const bands = [Biquad.low(rate, 250, 0.6), Biquad.band(rate, 500, 0.6), Biquad.band(rate, 2000, 0.6), Biquad.high(rate, 4500, 0.6)]
    const start = Math.round(s.wait * rate)
    bands.forEach((filter, b) => {
      const k = Math.pow(10, -3 / (s.fall[b]! * rate))
      let g = Math.pow(10, s.tint[b]! / 20)
      for (let i = start; i < n; i++) {
        const t = (i - start) / rate
        out[i]! += filter.step(gauss(r)) * g * (1 - Math.exp(-t / s.bloom))
        g *= k
      }
    })
    let e = 0
    for (const v of out) e += v * v
    scale([out], s.tail / Math.sqrt(e))
    for (const [at, level, bright] of s.echoes) {
      // Each ear is a little nearer to one wall than to the other; rough walls smear an echo over a few milliseconds.
      const from = Math.round((at * (1 + (side ? 0.035 : -0.035) * between(r, 0.4, 1)) + 0.0004) * rate)
      const dull = Biquad.low(rate, bright, 0.6)
      const width = 0.0012 + at * 0.03
      const wide = Math.round(width * 5 * rate)
      let p = 0
      const bit = new Float32Array(wide)
      for (let i = 0; i < wide; i++) {
        bit[i] = dull.step((i === 0 ? 2 : 0) + gauss(r) * 0.4 * Math.exp(-i / (width * rate)))
        p += bit[i]! ** 2
      }
      const g = level / Math.sqrt(p)
      for (let i = 0; i < wide && from + i < n; i++) out[from + i]! += bit[i]! * g
    }
    return edges(out, rate, 0.0002, 0.15)
  })
  scale(channels, db(s.answer - answerOf(channels, rate)))
  return { rate, channels }
}
