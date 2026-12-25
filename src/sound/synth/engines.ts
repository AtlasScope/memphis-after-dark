/** Engines, built up from their explosions. */
import { Biquad, TAU, addLoop, between, breathe, gauss, levelled, noiseLoop, rng, spectrum, wander, type Clip } from './core'

export interface Engine {
  /** Full firing cycles a second: rpm / 60 for a two-stroke, rpm / 120 for a four-stroke. */
  cycle: number
  cylinders: number
  /** How unequal the cylinders sound, 0..1. Old engines and shared exhausts are uneven, and that is the throb. */
  uneven: number
  /** The pipe or stack: what each explosion rings in, hertz and quality. */
  stack: readonly (readonly [hz: number, q: number, gain: number])[]
  /** Valve gear, gears and injectors against exhaust, 0..1. */
  clatter: number
  /** Turbocharger whistle, hertz, 0 for none. */
  turbo: number
  /** Above this it is dull, hertz. */
  bright: number
}

export type EngineName = 'tow' | 'emd' | 'ge' | 'truck' | 'excursion' | 'generator'

const ENGINES: Record<EngineName, Engine> = {
  // Two-stroke V16 at 900 rpm behind a ton of steel deckhouse: a drone with a slow roll in it.
  tow: {
    cycle: 15,
    cylinders: 16,
    uneven: 0.62,
    stack: [
      [58, 2.2, 1],
      [92, 2.4, 0.8],
      [146, 2, 0.55],
      [240, 1.6, 0.34],
      [420, 1.2, 0.2],
    ],
    clatter: 0.16,
    turbo: 0,
    bright: 1400,
  },
  // The same family of engine on rails, with a turbocharger and nothing much around it.
  emd: {
    cycle: 13.6,
    cylinders: 16,
    uneven: 0.5,
    stack: [
      [66, 2, 0.9],
      [118, 2.2, 1],
      [215, 1.8, 0.6],
      [390, 1.4, 0.4],
      [820, 1.1, 0.2],
    ],
    clatter: 0.34,
    turbo: 2350,
    bright: 3200,
  },
  // A four-stroke twelve: fewer, bigger explosions. Railwaymen call them chuggers.
  ge: {
    cycle: 7.5,
    cylinders: 12,
    uneven: 0.8,
    stack: [
      [48, 1.8, 1],
      [90, 2, 0.95],
      [170, 1.8, 0.6],
      [330, 1.4, 0.36],
      [700, 1.1, 0.18],
    ],
    clatter: 0.3,
    turbo: 1900,
    bright: 2800,
  },
  truck: {
    cycle: 11.8,
    cylinders: 6,
    uneven: 0.6,
    stack: [
      [72, 2.4, 1],
      [140, 2, 0.8],
      [260, 1.6, 0.5],
      [600, 1.2, 0.25],
    ],
    clatter: 0.4,
    turbo: 3100,
    bright: 3600,
  },
  excursion: {
    cycle: 10,
    cylinders: 6,
    uneven: 0.4,
    stack: [
      [70, 2.6, 1],
      [130, 2.2, 0.7],
      [250, 1.7, 0.35],
    ],
    clatter: 0.18,
    turbo: 0,
    bright: 1500,
  },
  // Emergency sets behind a hospital wall: 1,800 turns a minute, because that makes sixty cycles.
  generator: {
    cycle: 15,
    cylinders: 12,
    uneven: 0.35,
    stack: [
      [90, 3, 1],
      [180, 2.4, 0.8],
      [360, 1.6, 0.3],
    ],
    clatter: 0.22,
    turbo: 0,
    bright: 1600,
  },
}

export function engine(rate: number, name: EngineName): Clip {
  const e = ENGINES[name]
  const cycles = Math.max(24, Math.round(5.2 * e.cycle))
  const n = Math.round((cycles / e.cycle) * rate)
  const r = rng(name.length * 53 + e.cylinders + Math.round(e.cycle * 7))
  // Fixed character of each cylinder: a slow roll round the crank plus small differences.
  const voice = Array.from({ length: e.cylinders }, (_, k) => 1 + e.uneven * (0.45 * Math.cos((TAU * k) / e.cylinders + 0.4) + 0.3 * Math.cos((2 * TAU * k) / e.cylinders + 1.9) + 0.4 * (k % 2 ? 1 : -1) * 0.5 + 0.28 * gauss(r)))
  const pulse = new Float32Array(n)
  const knock = new Float32Array(n)
  const width = 0.0021 * rate
  const push = new Float32Array(Math.ceil(width * 9))
  for (let i = 0; i < push.length; i++) push[i] = (i / width) * Math.exp(1 - i / width)
  const tick = new Float32Array(Math.ceil(0.009 * rate))
  const step = n / (cycles * e.cylinders)
  for (let k = 0; k < cycles * e.cylinders; k++) {
    const at = (k + gauss(r) * 0.045) * step
    const g = voice[k % e.cylinders]! * (1 + 0.09 * gauss(r))
    addLoop(pulse, push, at, g)
    for (let i = 0; i < tick.length; i++) tick[i] = gauss(r) * Math.exp(-i / (0.0016 * rate))
    addLoop(knock, tick, at + 0.001 * rate, 0.5 + 0.5 * g)
  }
  const x = new Float32Array(n)
  for (const [f, q, g] of e.stack) {
    const y = Biquad.band(rate, f, q).runLoop(pulse.slice())
    for (let i = 0; i < n; i++) x[i]! += y[i]! * g
  }
  // Sixteen even explosions make a whistle of their own. Left at full strength it is the one thing anybody hears.
  Biquad.peak(rate, e.cycle * e.cylinders, 6, e.cylinders > 6 ? -6.5 : -2).runLoop(x)
  let a = 0
  let b = 0
  Biquad.band(rate, 1500, 0.5).runLoop(knock)
  for (let i = 0; i < n; i++) {
    a += x[i]! ** 2
    b += knock[i]! ** 2
  }
  const c = Math.sqrt(a / (b + 1e-12)) * e.clatter
  const slow = wander(n, rate, 7 + cycles, 0.3, 2.5)
  for (let i = 0; i < n; i++) x[i]! += knock[i]! * c
  if (e.turbo) {
    const k = Math.round((e.turbo * n) / rate)
    const g = Math.sqrt(a / n) * 0.05
    for (let i = 0; i < n; i++) x[i]! += g * (Math.sin((TAU * k * i) / n + 0.8 * slow[i]!) + 0.4 * Math.sin((TAU * 2 * k * i) / n))
  }
  breathe(x, slow, 0.7)
  Biquad.low(rate, e.bright, 0.6).runLoop(x)
  Biquad.high(rate, 26).runLoop(x)
  return levelled(rate, [x], -23, 0.95)
}

/** Straight-cut gears under an old streetcar: they growl, and the growl climbs with the speed. */
export function streetcar(rate: number): Clip {
  const n = Math.round(6 * rate)
  const x = new Float32Array(n)
  const [air] = noiseLoop(2 ** 17, rate, 131, spectrum([
    [60, -8],
    [180, 0],
    [500, -4],
    [1300, -12],
    [4000, -28],
    [9000, -44],
  ]))
  const slow = wander(n, rate, 132, 0.4, 3)
  // Teeth meeting, with the wobble of a wheel that is not quite round.
  const teeth = Math.round((318 * n) / rate)
  const turn = Math.round((5.4 * n) / rate)
  for (let i = 0; i < n; i++) {
    const w = (TAU * teeth * i) / n + 0.9 * Math.sin((TAU * turn * i) / n) + 0.35 * slow[i]!
    const wobble = 1 + 0.3 * Math.sin((TAU * turn * i) / n + 1)
    x[i] = wobble * (0.6 * Math.sin(w) + 0.36 * Math.sin(2 * w + 0.3) + 0.24 * Math.sin(3 * w + 1.1) + 0.1 * Math.sin(5 * w)) + 0.35 * Math.sin((TAU * Math.round((57 * n) / rate) * i) / n)
  }
  let a = 0
  let b = 0
  for (let i = 0; i < n; i++) {
    a += x[i]! ** 2
    b += air[i]! ** 2
  }
  // The noise loop is shorter or longer than this one, so its ends are folded into each other.
  const g = Math.sqrt(a / b) * 0.9
  const fold = Math.round(0.4 * rate)
  for (let i = 0; i < n; i++) {
    const t = i / fold
    const v = i < fold ? air[i % air.length]! * Math.sqrt(t) + air[(i + n) % air.length]! * Math.sqrt(1 - t) : air[i % air.length]!
    x[i]! += v * g
  }
  Biquad.low(rate, 2600, 0.6).runLoop(x)
  return levelled(rate, [x])
}

/** Compressor under the floor of a streetcar that stands still. */
export function compressor(rate: number): Clip {
  const n = Math.round(4 * rate)
  const x = new Float32Array(n)
  const r = rng(141)
  const strokes = 34
  const knock = new Float32Array(Math.round(0.09 * rate))
  for (let k = 0; k < strokes; k++) {
    const f = between(r, 96, 104)
    for (let i = 0; i < knock.length; i++) knock[i] = Math.sin((TAU * f * i) / rate) * Math.exp(-i / (0.02 * rate)) * Math.min(1, i / (0.002 * rate)) + gauss(r) * 0.05 * Math.exp(-i / (0.012 * rate))
    addLoop(x, knock, ((k + gauss(r) * 0.02) * n) / strokes, k % 2 ? 0.75 : 1)
  }
  Biquad.low(rate, 1200).runLoop(x)
  return levelled(rate, [x])
}
