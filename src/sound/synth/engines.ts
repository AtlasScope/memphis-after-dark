/** Engines, built up from their explosions. */
import { Biquad, TAU, addLoop, between, breathe, edges, gauss, levelled, loopSize, noiseLoop, rng, spectrum, struck, wander, type Clip, type Rng } from './core'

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

export type EngineName = 'tow' | 'emd' | 'ge' | 'truck' | 'car' | 'excursion' | 'generator'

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
      [66, 1.6, 1.3],
      [118, 2.2, 1],
      [215, 1.8, 0.6],
      [390, 1.4, 0.4],
      [820, 1.1, 0.2],
    ],
    clatter: 0.28,
    turbo: 2350,
    bright: 3000,
  },
  // A four-stroke twelve: fewer, bigger explosions. Railwaymen call them chuggers.
  ge: {
    cycle: 7.5,
    cylinders: 12,
    uneven: 0.8,
    stack: [
      [48, 1.6, 1.2],
      [90, 1.6, 1.1],
      [170, 1.8, 0.6],
      [330, 1.4, 0.36],
      [700, 1.1, 0.18],
    ],
    clatter: 0.25,
    turbo: 1900,
    bright: 2700,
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
    clatter: 0.36,
    turbo: 3100,
    bright: 2900,
  },
  // Six small cylinders at 2,000 rpm under a lined hood, with a silencer behind them. Heard when it pulls away, hardly ever else.
  car: {
    cycle: 16.7,
    cylinders: 6,
    uneven: 0.22,
    stack: [
      [96, 1.5, 1],
      [190, 1.5, 0.75],
      [370, 1.2, 0.4],
      [760, 1, 0.16],
    ],
    clatter: 0.1,
    turbo: 0,
    bright: 1300,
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
  // Gas tearing out of the stack lies below the valves and gears. Without it an engine is a hum with a rattle on top.
  const gas = Biquad.band(rate, 460, 0.45).runLoop(knock.slice())
  Biquad.band(rate, 1500, 0.5).runLoop(knock)
  for (let i = 0; i < n; i++) knock[i] = 0.55 * knock[i]! + 1.15 * gas[i]!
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

/** A bus or a truck has stopped and lets go of the air that held its brakes: the valve snaps open and the rush runs dry. */
export function airBrake(rate: number, seed: number): Clip {
  const r = rng(seed + 151)
  const x = new Float32Array(Math.round(0.95 * rate))
  const tank = between(r, 0.085, 0.16)
  const rush = Biquad.band(rate, between(r, 2300, 2900), 0.5)
  const edge = Biquad.band(rate, between(r, 5200, 6400), 0.9)
  const pipe = Biquad.band(rate, 640, 1.2)
  for (let i = 0; i < x.length; i++) {
    const t = i / rate
    const w = gauss(r)
    // The high part goes first, as the pressure falls.
    x[i] = (1 - Math.exp(-t / 0.003)) * (rush.step(w) * Math.exp(-t / tank) + 0.8 * edge.step(w) * Math.exp(-t / (tank * 0.6)) + 0.5 * pipe.step(w) * Math.exp(-t / 0.03))
  }
  return struck(rate, [edges(x, rate, 0.0005, 0.1)])
}

/** Where in its cycle the second cylinder of a forty-five degree V-twin fires. Two beats close together and a gap: that is the limp. */
const LIMP = 315 / 720
/** Short open pipes. */
const PIPES = [
  [84, 2, 1],
  [168, 1.9, 0.95],
  [330, 1.5, 1],
  [760, 1.1, 1],
  [1700, 0.8, 0.8],
] as const

/** One big motorcycle for `n` samples. `rpm` and `force` are asked for by the second; a `closed` one ends on a whole cycle, so that it can go round. */
function vtwin(rate: number, r: Rng, n: number, closed: boolean, rpm: (t: number) => number, force: (t: number) => number): Float32Array {
  const beats: [at: number, gain: number][] = []
  let t = 0
  while (t < n / rate) {
    const cycle = (120 / rpm(t)) * (1 + 0.022 * gauss(r))
    beats.push([t, 1 + 0.1 * gauss(r)], [t + cycle * LIMP, 0.8 + 0.1 * gauss(r)])
    t += cycle
  }
  const fit = closed ? n / rate / t : 1
  const width = 0.0009 * rate
  const push = new Float32Array(Math.ceil(width * 9))
  for (let i = 0; i < push.length; i++) push[i] = (i / width) * Math.exp(1 - i / width)
  const rush = new Float32Array(Math.ceil(0.016 * rate))
  const bang = new Float32Array(n)
  const gas = new Float32Array(n)
  for (const [at, gain] of beats) {
    const g = gain * force(at)
    if (g <= 0) continue
    addLoop(bang, push, at * fit * rate, g)
    for (let i = 0; i < rush.length; i++) rush[i] = gauss(r) * Math.exp(-i / (0.0035 * rate))
    addLoop(gas, rush, at * fit * rate, g)
  }
  const x = Biquad.band(rate, 1100, 0.6).runLoop(gas)
  for (let i = 0; i < n; i++) x[i]! *= 0.5
  for (const [f, q, g] of PIPES) {
    const y = Biquad.band(rate, f, q).runLoop(bang.slice())
    for (let i = 0; i < n; i++) x[i]! += y[i]! * g
  }
  // Every bang starts with a needle that nobody hears and every limiter sees: round it off.
  let power = 0
  for (const v of x) power += v * v
  const ease = 1 / (4.5 * Math.sqrt(power / n))
  for (let i = 0; i < n; i++) x[i] = Math.tanh(x[i]! * ease)
  Biquad.high(rate, 34).runLoop(x)
  return Biquad.low(rate, 3800, 0.6).runLoop(x)
}

/** A motorcycle under way. */
export function motorcycle(rate: number): Clip {
  return levelled(rate, [vtwin(rate, rng(401), Math.round(6 * rate), true, () => 2200, () => 1)], -23, 0.95)
}

/** A flick of the wrist: up at once, down by itself. */
const flick = (t: number): number => (t < 0 ? 0 : Math.min(1, t / 0.12) * Math.exp(-Math.max(0, t - 0.12) / 0.35))

/** Beale Street on the evening it belongs to motorcycles: some idle at the kerb, one is revved for the neighbours, and every few seconds one rolls by. */
export function bikes(rate: number): Clip {
  const n = loopSize(14, rate)
  const long = n / rate
  const out = [new Float32Array(n), new Float32Array(n)]
  const r = rng(411)
  for (const [gain, pan, ...revs] of [
    [0.55, -0.7],
    [0.65, 0.35, 0.31, 0.345],
    [0.34, 0.85],
    [0.42, -0.25, 0.8],
  ] as const) {
    const idle = between(r, 860, 1010)
    const phase = r() * TAU
    const wrist = (t: number): number => revs.reduce((v: number, at) => v + flick(t - at * long), 0)
    const x = vtwin(rate, r, n, true, (t) => idle * (1 + 0.02 * Math.sin((TAU * 5 * t) / long + phase)) + 1900 * wrist(t), (t) => 0.6 + 0.9 * wrist(t))
    const a = ((pan + 1) * Math.PI) / 4
    addLoop(out[0]!, x, 0, gain * Math.cos(a))
    addLoop(out[1]!, x, 0, gain * Math.sin(a))
  }
  for (let k = 0; k < 3; k++) {
    const seconds = between(r, 5.5, 7.5)
    const m = Math.round(seconds * rate)
    const shift = 0.42 * seconds
    // First gear up to the clutch, then second from lower down.
    const rpm = (t: number): number => (t < shift ? 1250 + (1200 * t) / shift : 1600 + (800 * (t - shift)) / (seconds - shift))
    const x = vtwin(rate, r, m, false, rpm, (t) => Math.sin(Math.PI * Math.min(1, t / seconds)) ** 2 * (Math.abs(t - shift) < 0.11 ? 0.25 : 1))
    const abreast = between(r, 0.42, 0.56) * seconds
    const side = k % 2 ? -1 : 1
    const from = Math.round(((k + 0.5 * r()) / 3) * n)
    for (let i = 0; i < m; i++) {
      const t = i / rate - abreast
      const a = ((side * Math.tanh(t / 0.9) * 0.85 + 1) * Math.PI) / 4
      const v = x[i]! / Math.hypot(1, t / 1.1)
      out[0]![(from + i) % n]! += v * Math.cos(a)
      out[1]![(from + i) % n]! += v * Math.sin(a)
    }
  }
  return levelled(rate, out)
}
