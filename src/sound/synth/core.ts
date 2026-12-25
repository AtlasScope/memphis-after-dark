/** Building blocks for making sound out of numbers. Pure functions: the same seed always gives the same samples. */
import { mulberry32 } from '../../core/random'
import { inverse } from './fft'

/** A finished piece of sound: one Float32Array per channel. */
export interface Clip {
  rate: number
  channels: Float32Array[]
}

export type Rng = () => number

export const TAU = Math.PI * 2
/** Decibels to a gain. */
export const db = (x: number): number => Math.pow(10, x / 20)
export const midiHz = (m: number): number => 440 * Math.pow(2, (m - 69) / 12)

export const rng = (seed: number): Rng => mulberry32(Math.imul(seed + 1, 0x9e3779b1))
/** Normally distributed, unit variance. */
export function gauss(r: Rng): number {
  return Math.sqrt(-2 * Math.log(r() + 1e-12)) * Math.cos(TAU * r())
}
export const between = (r: Rng, a: number, b: number): number => a + (b - a) * r()
/** Even on a scale of ratios, as pitches and sizes in nature are. */
export const betweenLog = (r: Rng, a: number, b: number): number => a * Math.pow(b / a, r())
export const pick = <T>(r: Rng, list: readonly T[]): T => list[Math.floor(r() * list.length)]!

/** Second-order filter after the RBJ cookbook, transposed direct form II. */
export class Biquad {
  private z1 = 0
  private z2 = 0

  constructor(
    private b0: number,
    private b1: number,
    private b2: number,
    private a1: number,
    private a2: number,
  ) {}

  private static from(b0: number, b1: number, b2: number, a0: number, a1: number, a2: number): Biquad {
    return new Biquad(b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0)
  }

  private static angle(rate: number, f: number, q: number): [cos: number, alpha: number] {
    const w = (TAU * Math.min(f, rate * 0.49)) / rate
    return [Math.cos(w), Math.sin(w) / (2 * q)]
  }

  static low(rate: number, f: number, q = Math.SQRT1_2): Biquad {
    const [c, a] = Biquad.angle(rate, f, q)
    return Biquad.from((1 - c) / 2, 1 - c, (1 - c) / 2, 1 + a, -2 * c, 1 - a)
  }

  static high(rate: number, f: number, q = Math.SQRT1_2): Biquad {
    const [c, a] = Biquad.angle(rate, f, q)
    return Biquad.from((1 + c) / 2, -1 - c, (1 + c) / 2, 1 + a, -2 * c, 1 - a)
  }

  /** Peak gain 1. */
  static band(rate: number, f: number, q: number): Biquad {
    const [c, a] = Biquad.angle(rate, f, q)
    return Biquad.from(a, 0, -a, 1 + a, -2 * c, 1 - a)
  }

  static peak(rate: number, f: number, q: number, gainDb: number): Biquad {
    const [c, a] = Biquad.angle(rate, f, q)
    const g = Math.pow(10, gainDb / 40)
    return Biquad.from(1 + a * g, -2 * c, 1 - a * g, 1 + a / g, -2 * c, 1 - a / g)
  }

  static shelfLow(rate: number, f: number, gainDb: number): Biquad {
    const [c, a] = Biquad.angle(rate, f, Math.SQRT1_2)
    const g = Math.pow(10, gainDb / 40)
    const s = 2 * Math.sqrt(g) * a
    return Biquad.from(g * (g + 1 - (g - 1) * c + s), 2 * g * (g - 1 - (g + 1) * c), g * (g + 1 - (g - 1) * c - s), g + 1 + (g - 1) * c + s, -2 * (g - 1 + (g + 1) * c), g + 1 + (g - 1) * c - s)
  }

  static shelfHigh(rate: number, f: number, gainDb: number): Biquad {
    const [c, a] = Biquad.angle(rate, f, Math.SQRT1_2)
    const g = Math.pow(10, gainDb / 40)
    const s = 2 * Math.sqrt(g) * a
    return Biquad.from(g * (g + 1 + (g - 1) * c + s), -2 * g * (g - 1 + (g + 1) * c), g * (g + 1 + (g - 1) * c - s), g + 1 - (g - 1) * c + s, 2 * (g - 1 - (g + 1) * c), g + 1 - (g - 1) * c - s)
  }

  /** Moves a band-pass to another place while it is sounding. */
  tune(rate: number, f: number, q: number): void {
    const [c, a] = Biquad.angle(rate, f, q)
    const n = 1 / (1 + a)
    this.b0 = a * n
    this.b1 = 0
    this.b2 = -a * n
    this.a1 = -2 * c * n
    this.a2 = (1 - a) * n
  }

  step(x: number): number {
    const y = this.b0 * x + this.z1
    this.z1 = this.b1 * x - this.a1 * y + this.z2
    this.z2 = this.b2 * x - this.a2 * y
    return y
  }

  run(x: Float32Array): Float32Array {
    for (let i = 0; i < x.length; i++) x[i] = this.step(x[i]!)
    return x
  }

  /** Filters a loop so that its end still runs into its beginning: the first pass only settles the filter. */
  runLoop(x: Float32Array): Float32Array {
    for (let i = 0; i < x.length; i++) this.step(x[i]!)
    return this.run(x)
  }
}

/** Soft saturation, tanh(x), averaged between samples so that it does not fold harmonics back down as whistles. */
export class Saturator {
  private x = 0
  private f = 0

  constructor(
    private drive: number,
    /** Pushes the curve off centre, which adds even harmonics as a valve does. */
    private bias = 0,
  ) {
    this.x = bias
    this.f = Saturator.integral(bias)
  }

  private static integral(x: number): number {
    const a = Math.abs(x)
    // ln(cosh(x)) without overflow.
    return a + Math.log1p(Math.exp(-2 * a)) - Math.LN2
  }

  step(input: number): number {
    const x = input * this.drive + this.bias
    const f = Saturator.integral(x)
    const d = x - this.x
    const y = Math.abs(d) < 1e-5 ? Math.tanh((x + this.x) / 2) : (f - this.f) / d
    this.x = x
    this.f = f
    return y - Math.tanh(this.bias)
  }

  run(x: Float32Array): Float32Array {
    for (let i = 0; i < x.length; i++) x[i] = this.step(x[i]!)
    return x
  }
}

export const seconds = (s: number, rate: number): number => Math.max(1, Math.round(s * rate))
/** Loop lengths are powers of two so that noise can be drawn straight from its spectrum. */
export const loopSize = (s: number, rate: number): number => 2 ** Math.round(Math.log2(s * rate))

/**
 * Two unrelated channels of endless noise with a given spectrum: `shape(f)` is the amplitude at f hertz.
 * Because the noise is drawn from its own spectrum it repeats without a seam.
 */
export function noiseLoop(n: number, rate: number, seed: number, shape: (f: number) => number): [Float32Array, Float32Array] {
  const r = rng(seed)
  const re = new Float64Array(n)
  const im = new Float64Array(n)
  for (let k = 1; k < n; k++) {
    const f = (Math.min(k, n - k) * rate) / n
    const a = shape(f)
    if (a <= 0) continue
    const m = a * Math.sqrt(-Math.log(r() + 1e-12))
    const p = TAU * r()
    re[k] = m * Math.cos(p)
    im[k] = m * Math.sin(p)
  }
  inverse(re, im)
  const left = new Float32Array(n)
  const right = new Float32Array(n)
  for (let i = 0; i < n; i++) {
    left[i] = re[i]!
    right[i] = im[i]!
  }
  return [left, right]
}

/** A log-log curve through [hertz, decibels] points, as an amplitude. The natural way to write down a spectrum. */
export function spectrum(points: readonly (readonly [number, number])[]): (f: number) => number {
  const xs = points.map((p) => Math.log(p[0]))
  return (f) => {
    const x = Math.log(f)
    let i = 1
    while (i < xs.length - 1 && xs[i]! < x) i++
    const a = points[i - 1]!
    const b = points[i]!
    const t = (x - xs[i - 1]!) / (xs[i]! - xs[i - 1]!)
    return db(a[1] + (b[1] - a[1]) * t)
  }
}

/**
 * The same for levels of third octaves, which is how a sound level meter shows them and how nearly every table gives them.
 * A band holds more hertz the higher it lies, so written per hertz the same sound falls by three decibels more an octave.
 */
export function bands(points: readonly (readonly [number, number])[]): (f: number) => number {
  const level = spectrum(points)
  return (f) => level(f) * Math.sqrt(1000 / f)
}

/** A slow, seamless wander with unit variance, made of whole cycles between `lo` and `hi` hertz. */
export function wander(n: number, rate: number, seed: number, lo: number, hi: number): Float32Array {
  const r = rng(seed)
  const out = new Float32Array(n)
  const first = Math.max(1, Math.round((lo * n) / rate))
  const last = Math.max(first, Math.round((hi * n) / rate))
  const parts: [step: number, phase: number, gain: number][] = []
  // Too many partials would be slow and add nothing: sixteen spread over the range already never sound regular.
  const count = Math.min(16, last - first + 1)
  let power = 0
  for (let i = 0; i < count; i++) {
    const k = count === last - first + 1 ? first + i : Math.round(first * Math.pow(last / first, (i + r()) / count))
    const g = 1 / Math.sqrt(1 + i * 0.35)
    parts.push([(TAU * k) / n, TAU * r(), g])
    power += (g * g) / 2
  }
  const norm = 1 / Math.sqrt(power)
  // The wander is slow, so every 64th value is computed and the rest drawn as straight lines.
  const hop = 64
  const at = (i: number): number => {
    let s = 0
    for (const [step, phase, g] of parts) s += g * Math.sin(step * i + phase)
    return s * norm
  }
  let a = at(0)
  for (let i = 0; i < n; i += hop) {
    const b = at(i + hop)
    for (let j = 0; j < hop && i + j < n; j++) out[i + j] = a + ((b - a) * j) / hop
    a = b
  }
  return out
}

/** Multiplies by a wander in decibels: loudness in nature varies by ratios. */
export function breathe(x: Float32Array, w: Float32Array, depthDb: number): Float32Array {
  const k = (depthDb * Math.LN10) / 20
  for (let i = 0; i < x.length; i++) x[i]! *= Math.exp(k * w[i]!)
  return x
}

/** Adds steady tones to a loop, each as so many decibels against the noise; every tone fits a whole number of times. */
export function addTones(x: readonly Float32Array[], rate: number, seed: number, list: readonly (readonly [hertz: number, level: number])[]): void {
  const n = x[0]!.length
  const r = rng(seed)
  for (const c of x) {
    let power = 0
    for (const v of c) power += v * v
    const loud = Math.sqrt((2 * power) / n)
    for (const [hertz, level] of list) {
      const w = (TAU * Math.round((hertz * n) / rate)) / n
      const g = loud * Math.pow(10, level / 20)
      const p = r() * TAU
      for (let i = 0; i < n; i++) c[i]! += Math.sin(w * i + p) * g
    }
  }
}

/** Adds `x` to a loop, running round the end to the beginning. */
export function addLoop(out: Float32Array, x: Float32Array, at: number, gain: number): void {
  const n = out.length
  let j = ((Math.round(at) % n) + n) % n
  for (let i = 0; i < x.length; i++) {
    out[j]! += x[i]! * gain
    if (++j === n) j = 0
  }
}

/** Adds a sound to a stereo loop at a place between left (-1) and right (1). */
export function spread(out: readonly Float32Array[], x: Float32Array, at: number, gain: number, pan: number): void {
  const a = ((pan + 1) * Math.PI) / 4
  addLoop(out[0]!, x, at, gain * Math.cos(a))
  addLoop(out[1]!, x, at, gain * Math.sin(a))
}

/**
 * The wave that something sends out which grows faster than sound can follow, a stroke of lightning or a bursting shell:
 * a jump, a straight fall through zero, a jump back. All lengths in samples; `round` is how much the air has worn its corners.
 */
export function addNWave(out: Float32Array, at: number, half: number, round: number, gain: number): void {
  const span = Math.ceil(half + 3 * round)
  const s = Math.floor(at)
  for (let j = Math.max(0, s - span); j <= Math.min(out.length - 1, s + span); j++) {
    const t = j - at
    out[j]! += -(t / half) * 0.5 * (Math.tanh((t + half) / round) - Math.tanh((t - half) / round)) * gain
  }
}

export function add(out: Float32Array, x: Float32Array, at: number, gain = 1): void {
  const s = Math.max(0, Math.round(at))
  const n = Math.min(x.length, out.length - s)
  for (let i = 0; i < n; i++) out[s + i]! += x[i]! * gain
}

/** Short ramps at both ends, so that a clip can start and stop without a click. */
export function edges(x: Float32Array, rate: number, inS: number, outS: number): Float32Array {
  const a = Math.min(x.length, Math.round(inS * rate))
  const b = Math.min(x.length, Math.round(outS * rate))
  for (let i = 0; i < a; i++) x[i]! *= 0.5 - 0.5 * Math.cos((Math.PI * i) / a)
  for (let i = 0; i < b; i++) x[x.length - 1 - i]! *= 0.5 - 0.5 * Math.cos((Math.PI * i) / b)
  return x
}

export function peakOf(channels: readonly Float32Array[]): number {
  let p = 0
  for (const x of channels) for (let i = 0; i < x.length; i++) p = Math.max(p, Math.abs(x[i]!))
  return p
}

export function scale(channels: readonly Float32Array[], g: number): void {
  for (const x of channels) for (let i = 0; i < x.length; i++) x[i]! *= g
}

/** Loudness in LUFS after ITU-R BS.1770, without the gate. */
export function loudness(channels: readonly Float32Array[], rate: number): number {
  let sum = 0
  for (const x of channels) {
    const shelf = kShelf(rate)
    const high = kHigh(rate)
    let e = 0
    for (let i = 0; i < x.length; i++) {
      const y = high.step(shelf.step(x[i]!))
      e += y * y
    }
    sum += e / x.length
  }
  // A mono clip is played from both speakers at equal power, which is as loud as one full channel.
  return -0.691 + 10 * Math.log10(sum + 1e-20)
}

function kShelf(rate: number): Biquad {
  const k = Math.tan((Math.PI * 1681.974450955533) / rate)
  const q = 0.7071752369554196
  const vh = Math.pow(10, 3.999843853973347 / 20)
  const vb = Math.pow(vh, 0.4996667741545416)
  const a0 = 1 + k / q + k * k
  return new Biquad((vh + (vb * k) / q + k * k) / a0, (2 * (k * k - vh)) / a0, (vh - (vb * k) / q + k * k) / a0, (2 * (k * k - 1)) / a0, (1 - k / q + k * k) / a0)
}

function kHigh(rate: number): Biquad {
  const k = Math.tan((Math.PI * 38.13547087602444) / rate)
  const q = 0.5003270373238773
  const a0 = 1 + k / q + k * k
  return new Biquad(1, -2, 1, (2 * (k * k - 1)) / a0, (1 - k / q + k * k) / a0)
}

/** Every loop leaves the workshop equally loud, so that levels elsewhere mean the same thing for all of them. */
export const LOOP_LUFS = -23

export function levelled(rate: number, channels: Float32Array[], lufs = LOOP_LUFS, ceiling = 0.89): Clip {
  // A loop can lose its average without anybody hearing a seam, and an offset would only cost headroom.
  for (const c of channels) {
    let mean = 0
    for (let i = 0; i < c.length; i++) mean += c[i]!
    mean /= c.length
    for (let i = 0; i < c.length; i++) c[i]! -= mean
  }
  scale(channels, db(lufs - loudness(channels, rate)))
  const p = peakOf(channels)
  if (p > ceiling) scale(channels, ceiling / p)
  return { rate, channels }
}

/** The loudest two fifths of a second of a clip, LUFS: what the ear goes by when a sound comes and goes. */
export function momentary(channels: readonly Float32Array[], rate: number): number {
  const block = Math.round(0.1 * rate)
  const blocks = Math.ceil(channels[0]!.length / block)
  const energy = new Float64Array(blocks + 3)
  for (const x of channels) {
    const shelf = kShelf(rate)
    const high = kHigh(rate)
    for (let i = 0; i < x.length; i++) {
      const y = high.step(shelf.step(x[i]!))
      energy[Math.floor(i / block)]! += y * y
    }
  }
  let most = 1e-20
  for (let i = 0; i < blocks; i++) most = Math.max(most, (energy[i]! + energy[i + 1]! + energy[i + 2]! + energy[i + 3]!) / (4 * block))
  return -0.691 + 10 * Math.log10(most)
}

/** Single events leave the workshop as loud at their loudest as the loops are all the time. */
export function struck(rate: number, channels: Float32Array[]): Clip {
  scale(channels, db(LOOP_LUFS - momentary(channels, rate)))
  return { rate, channels }
}

