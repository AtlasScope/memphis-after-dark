/** Railways: wheels, joints, bridges, horns and bells. And a horse, for its shoes. */
import { smoothstep } from '../../core/math'
import { Biquad, LOOP_LUFS, Saturator, TAU, add, bands, between, breathe, db, edges, gauss, levelled, loopSize, noiseLoop, rng, spectrum, struck, wander, addLoop, type Clip } from './core'

/**
 * Loaded cars on steel rail at walking-to-running pace, shaped like freight trains recorded in two cities in Indiana: as much
 * weight below as rush above. Meant to be sped up and slowed down with the train.
 */
export function rolling(rate: number): Clip {
  const n = loopSize(11, rate)
  const x = noiseLoop(n, rate, 151, bands([
    [31, -12],
    [50, -5],
    [80, -1.5],
    [125, -2],
    [200, -4],
    [315, -5.5],
    [500, -7.5],
    [800, -10],
    [1250, -11.5],
    [2000, -12.5],
    [3150, -14],
    [4500, -16.5],
    [6300, -20.5],
    [8000, -25],
    [11000, -33],
  ]))
  const r = rng(152)
  // No two cars weigh the same.
  x.forEach((c, i) => breathe(c, wander(n, rate, 153 + i, 0.3, 3.5), 3.7))
  // Some wheels have worn flat in one place, and knock once a turn while their car goes by.
  for (let k = 0; k < 5; k++) {
    const from = r() * n
    const turns = Math.round(between(r, 7, 13))
    const pan = between(r, 0.2, 0.8)
    const gain = between(r, 0.5, 1) * 2.4
    for (let j = 0; j < turns; j++) {
      const hit = new Float32Array(Math.round(0.07 * rate))
      const f = between(r, 88, 96)
      const swell = Math.sin((Math.PI * (j + 0.5)) / turns)
      for (let i = 0; i < hit.length; i++) hit[i] = Math.sin((TAU * f * i) / rate) * Math.exp(-i / (0.014 * rate)) * swell
      const at = from + j * 0.262 * rate
      const level = rms(x[0])
      addLoop(x[0], hit, at, gain * level * (1 - pan))
      addLoop(x[1], hit, at, gain * level * pan)
    }
  }
  // Rumble moves the meter more than the ear.
  return levelled(rate, x, LOOP_LUFS + 3)
}

function rms(x: Float32Array): number {
  let e = 0
  for (const v of x) e += v * v
  return Math.sqrt(e / x.length)
}

/** One axle over a gap in the rail. */
export function clack(rate: number, seed: number): Clip {
  const r = rng(seed)
  const x = new Float32Array(Math.round(0.22 * rate))
  const heavy = seed % 2 ? 1 : 0.7
  for (const [f, g, fall] of [
    [86, 0.9 * heavy, 0.034],
    [152, 0.6, 0.026],
    [388, 0.42, 0.016],
    [742, 0.4, 0.011],
    [1180, 0.3, 0.008],
    [1910, 0.18, 0.005],
    [2960, 0.1, 0.003],
  ] as const) {
    const w = (TAU * f * between(r, 0.95, 1.05)) / rate
    for (let i = 0; i < x.length; i++) x[i]! += Math.sin(w * i) * g * Math.exp(-i / (fall * rate)) * (1 - Math.exp(-i / (0.0007 * rate)))
  }
  const grit = Biquad.band(rate, 1700, 0.6)
  for (let i = 0; i < 0.03 * rate; i++) x[i]! += grit.step(gauss(r)) * 0.5 * Math.exp(-i / (0.004 * rate))
  new Saturator(1.3, 0.1).run(x)
  Biquad.high(rate, 34).run(x)
  return struck(rate, [edges(x, rate, 0.0004, 0.05)])
}

/** An old riveted truss with a train on it: every member sings its own low note. */
export function steel(rate: number): Clip {
  const n = loopSize(11, rate)
  const drive = noiseLoop(n, rate, 161, spectrum([
    [25, -6],
    [60, 0],
    [200, -2],
    [600, -7],
    [1500, -14],
    [5000, -30],
  ]))
  const r = rng(162)
  const out = drive.map((d) => {
    const x = new Float32Array(n)
    for (const [f, q, g] of [
      [41, 7, 1],
      [58, 9, 1.1],
      [77, 11, 0.9],
      [103, 13, 0.85],
      [131, 14, 0.7],
      [172, 16, 0.6],
      [229, 18, 0.5],
      [306, 20, 0.42],
      [411, 22, 0.32],
      [553, 24, 0.24],
      [742, 22, 0.16],
    ] as const) {
      const y = Biquad.band(rate, f * between(r, 0.96, 1.04), q).runLoop(d.slice())
      for (let i = 0; i < n; i++) x[i]! += y[i]! * g * Math.sqrt(q)
    }
    for (let i = 0; i < n; i++) x[i]! += d[i]! * 0.5
    return x
  }) as [Float32Array, Float32Array]
  // Loose plates and lattice rattle when a heavy car passes.
  for (const x of out) {
    const level = rms(x)
    for (let k = 0; k < 70; k++) {
      const hit = new Float32Array(Math.round(0.03 * rate))
      const f = between(r, 900, 2400)
      for (let i = 0; i < hit.length; i++) hit[i] = Math.sin((TAU * f * i) / rate) * Math.exp(-i / (0.0035 * rate))
      const at = r() * n
      for (let j = 0; j < 4; j++) addLoop(x, hit, at + j * between(r, 0.02, 0.045) * rate, level * between(r, 0.15, 0.6) * Math.pow(0.7, j))
    }
  }
  return levelled(rate, out)
}

/** A flange scraping through a curve at walking pace: a few high notes that catch and let go. */
export function squeal(rate: number): Clip {
  const n = loopSize(11, rate)
  const x = new Float32Array(n)
  const seconds = n / rate
  for (const [f, g, seed] of [
    [1810, 0.8, 171],
    [2690, 0.5, 172],
    [3470, 0.6, 173],
    [4920, 0.25, 174],
  ] as const) {
    const k = Math.round(f * seconds)
    const drift = wander(n, rate, seed, 0.4, 5)
    const grip = wander(n, rate, seed + 40, 0.2, 1.6)
    const rough = wander(n, rate, seed + 80, 60, 140)
    for (let i = 0; i < n; i++) {
      const on = Math.max(0, Math.min(1, (grip[i]! - 0.25) * 1.4))
      x[i]! += Math.sin((TAU * k * i) / n + 1.6 * drift[i]!) * g * on * on * (1 + 0.35 * rough[i]!)
    }
  }
  return levelled(rate, [x])
}

const TABLE = 2048
/** What the bells of a locomotive's horn let out of the pulses behind them, by pitch. After two horns on record: the second partials are the loudest. */
const BRASS = spectrum([
  [280, -8],
  [400, -4],
  [520, -2],
  [650, 0],
  [800, -2],
  [1000, -8],
  [1250, -14],
  [2000, -22],
  [3000, -27],
  [6000, -38],
])

/** A blast of air horns: bells in hertz, and when each blast starts and how long it lasts, in seconds. `size` is how much bigger they are than a locomotive's. */
function blow(rate: number, bells: readonly number[], blasts: readonly (readonly [at: number, length: number])[], seed: number, size: number): Float32Array {
  const r = rng(seed)
  const last = blasts[blasts.length - 1]!
  const x = new Float32Array(Math.round((last[0] + last[1] + 0.9) * rate))
  const air = new Float32Array(x.length)
  for (const hz of bells) {
    const tune = between(r, 0.996, 1.004)
    const level = between(r, 0.8, 1.1)
    const drift = wander(x.length, rate, seed + Math.round(hz), 0.5, 6)
    // Air never streams evenly through a nozzle. Its trembling runs the upper partials into each other; without it a horn is an organ.
    const shake = wander(x.length, rate, seed + Math.round(hz) + 7, 6, 42)
    // One turn of the wave is drawn twice: open, and with only its first two partials for when the horn is filling or emptying.
    const full = new Float32Array(TABLE + 1)
    const soft = new Float32Array(TABLE + 1)
    for (let h = 1; h * hz < Math.min(rate * 0.45, 6500 / size); h++) {
      const a = BRASS(h * hz * size) * between(r, 0.75, 1.2)
      for (let i = 0; i <= TABLE; i++) {
        const v = a * Math.sin((TAU * h * i) / TABLE)
        full[i]! += v
        if (h < 3) soft[i]! += v
      }
    }
    for (const [from, length] of blasts) {
      const s = Math.round(from * rate)
      const e = Math.min(x.length, s + Math.round((length + 0.42) * rate))
      const speak = between(r, 0.035, 0.09)
      let phase = r()
      for (let i = s; i < e; i++) {
        const t = (i - s) / rate
        const off = t - length
        // Air takes a moment to fill the horn and to leave it: the note scoops up and sags away.
        const bend = -0.03 * Math.exp(-t / 0.045) - (off > 0 ? 0.022 * (1 - Math.exp(-off / 0.12)) : 0)
        phase += (hz * tune * (1 + bend + 0.0009 * drift[i]! + 0.0028 * shake[i]!)) / rate
        phase -= Math.floor(phase)
        const g = level * (1 - Math.exp(-t / speak)) * (off > 0 ? Math.exp(-off / 0.075) : 1) * (1 + 0.05 * drift[i]! + 0.15 * shake[(i + 5000) % x.length]!)
        air[i]! += g
        const open = off > 0 ? Math.exp(-off / 0.05) : 1 - 0.7 * Math.exp(-t / 0.06)
        const k = Math.floor(phase * TABLE)
        const u = phase * TABLE - k
        const a = full[k]! + (full[k + 1]! - full[k]!) * u
        const b = soft[k]! + (soft[k + 1]! - soft[k]!) * u
        x[i]! += (b + (a - b) * open) * g
      }
    }
  }
  // The air that rushes past the diaphragms.
  const throat = Biquad.band(rate, 1000 / size, 0.5)
  const lips = Biquad.band(rate, 2700 / size, 0.6)
  for (let i = 0; i < x.length; i++) {
    const w = r() - 0.5
    x[i]! += (0.19 * throat.step(w) + 0.24 * lips.step(w)) * air[i]!
  }
  return x
}

/** Five chimes of a common American locomotive horn, B major with an added sixth. */
const FIVE_CHIME = [311, 370, 415, 490, 622] as const

/**
 * Long, long, short, long: the call for a street crossing, in seconds before the engine is there. The rule wants it to
 * begin fifteen to twenty seconds ahead and the last blast to be held until the engine is on the street. The first row is
 * the pattern that `blows` in src/city/rail.ts goes by; the second is for streets that follow close on one another.
 */
const CALLS = {
  full: [
    [18, 14],
    [12.6, 8.6],
    [7.2, 6],
    [4.8, -0.6],
  ],
  brisk: [
    [10.2, 8],
    [7.4, 5.2],
    [4.6, 3.9],
    [3.3, -0.6],
  ],
} as const
/** Seconds the last blast goes on once the engine is on the street. */
const OVER = 0.6
/** Seconds by which it may be later still. */
const HELD = 1.2

/** The blasts of a call, in seconds from its beginning. No two engineers blow it quite alike. */
export function callTimes(seed: number, brisk: boolean): { blasts: [at: number, length: number][]; end: number } {
  const r = rng(seed * 5 + 1)
  const pattern = CALLS[brisk ? 'brisk' : 'full']
  const start = pattern[0][0] + 0.2
  const blasts = pattern.map(([a, b], i): [number, number] => {
    const at = start - a + between(r, -0.12, 0.12)
    return [at, start - b + (i < 3 ? between(r, -0.12, 0.12) : 0) - at]
  })
  return { blasts, end: start + OVER }
}

/**
 * Which call to blow when the engine will be on the street in `left` seconds, how long to wait before it, and from which
 * blast on. Where there is no time even for the short one, as much of its end as fits.
 */
export function callFor(seed: number, left: number): { brisk: boolean; wait: number; from: number; end: number } | null {
  const time = left + OVER
  for (const brisk of [false, true]) {
    const { end } = callTimes(seed, brisk)
    if (end < time + HELD) return { brisk, wait: Math.max(0, time - end), from: 0, end }
  }
  const { blasts, end } = callTimes(seed, true)
  const first = blasts.find(([at]) => end - at < time + HELD)
  return first ? { brisk: true, wait: Math.max(0, time - (end - first[0])), from: first[0], end } : null
}

export function crossingCall(rate: number, seed: number, brisk: boolean): Clip {
  const x = blow(rate, FIVE_CHIME, callTimes(seed, brisk).blasts, seed + 180, 1)
  scaleTo(x, 0.5)
  new Saturator(1.4, 0.08).run(x)
  Biquad.high(rate, 180).run(x)
  return struck(rate, [edges(x, rate, 0.002, 0.3)])
}

/** The bell on the mast beside a crossing, struck a little more than three times a second for as long as the street is shut. */
export function crossingBell(rate: number): Clip {
  const n = loopSize(4, rate)
  const x = new Float32Array(n)
  const strokes = 13
  const r = rng(177)
  const one = new Float32Array(Math.round(1.1 * rate))
  for (const [f, g, fall] of [
    [702, 0.4, 0.22],
    [1346, 0.9, 0.17],
    [1361, 0.4, 0.15],
    [1922, 0.7, 0.12],
    [2790, 0.6, 0.075],
    [3680, 0.45, 0.045],
    [4900, 0.3, 0.025],
  ] as const) {
    const w = (TAU * f) / rate
    const p = r() * TAU
    for (let i = 0; i < one.length; i++) one[i]! += Math.sin(w * i + p) * g * Math.exp(-i / (fall * rate)) * Math.min(1, i / (0.0009 * rate))
  }
  edges(one, rate, 0.0005, 0.2)
  // The clapper of an old bell never falls twice in quite the same way.
  for (let k = 0; k < strokes; k++) addLoop(x, one, ((k + between(r, -0.035, 0.035)) * n) / strokes, between(r, 0.8, 1))
  return levelled(rate, [x])
}

/** One prolonged blast and two short ones: a tow under way in fog. */
export function fogSignal(rate: number): Clip {
  const x = blow(
    rate,
    [139, 175, 208],
    [
      [0.05, 4.6],
      [5.9, 1],
      [8.1, 1],
    ],
    190,
    2.3,
  )
  scaleTo(x, 0.5)
  new Saturator(1.3, 0.08).run(x)
  Biquad.high(rate, 70).run(x)
  return struck(rate, [edges(x, rate, 0.002, 0.3)])
}

function scaleTo(x: Float32Array, peak: number): void {
  let p = 1e-9
  for (const v of x) p = Math.max(p, Math.abs(v))
  for (let i = 0; i < x.length; i++) x[i]! *= peak / p
}

/** Seconds between two strokes on the gong of a streetcar, as src/city/trolley.ts strikes it. */
const STROKES = 0.6

/** The foot gong of a streetcar, struck twice. */
export function gong(rate: number, seed: number): Clip {
  const r = rng(seed)
  const one = new Float32Array(Math.round(1.9 * rate))
  for (const [ratio, g, fall] of [
    [1, 0.35, 0.62],
    [2.01, 0.9, 0.5],
    [2.75, 0.62, 0.36],
    [2.79, 0.4, 0.33],
    [4.12, 0.5, 0.22],
    [5.43, 0.34, 0.14],
    [7.05, 0.2, 0.08],
  ] as const) {
    const w = (TAU * 408 * ratio) / rate
    const p = r() * TAU
    for (let i = 0; i < one.length; i++) one[i]! += Math.sin(w * i + p) * g * Math.exp(-i / (fall * rate)) * Math.min(1, i / (0.0008 * rate))
  }
  const x = new Float32Array(Math.round((1.9 + STROKES) * rate))
  add(x, one, 0, 1)
  add(x, one, STROKES * rate, db(-1.5))
  return struck(rate, [edges(x, rate, 0.0005, 0.3)])
}

/** An iron shoe on the street: the knock, the hollow hoof behind it, some weight, and the toe that scrapes along. Fore feet sound higher than hind feet. */
export function hoof(rate: number, seed: number): Clip {
  const r = rng(seed * 13 + 421)
  const x = new Float32Array(Math.round(0.2 * rate))
  const hollow = TAU * (seed % 2 ? 690 : 880) * between(r, 0.96, 1.04)
  const knock = Biquad.band(rate, 2600, 0.8)
  const scrape = Biquad.band(rate, 1900, 0.9)
  for (let i = 0; i < x.length; i++) {
    const t = i / rate
    const body = Math.sin(hollow * t) * Math.exp(-t / 0.014) + 0.5 * Math.sin(1.83 * hollow * t + 1) * Math.exp(-t / 0.008) + 0.14 * Math.sin(TAU * 3350 * t) * Math.exp(-t / 0.012) + 0.4 * Math.sin(TAU * 128 * t) * Math.exp(-t / 0.02)
    x[i] = body * (1 - Math.exp(-t / 0.0004)) + 0.9 * knock.step(gauss(r) * Math.exp(-t / 0.0022)) + 0.1 * scrape.step(gauss(r)) * smoothstep(0.03, 0.05, t) * (1 - smoothstep(0.06, 0.12, t))
  }
  // The curve takes the needle off the knock: ears hear the clop, a limiter only sees the needle.
  return struck(rate, [edges(Biquad.high(rate, 70).run(new Saturator(0.9).run(x)), rate, 0.0002, 0.03)])
}
