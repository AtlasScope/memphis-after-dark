/** Wind, leaves, jets and thunder: what air does by itself. */
import { LOOP_LUFS, TAU, addLoop, addNWave, bands, between, breathe, db, edges, gauss, levelled, loopSize, noiseLoop, rng, spectrum, struck, wander, Biquad, type Clip } from './core'

export function wind(rate: number): Clip {
  const n = loopSize(11, rate)
  const x = noiseLoop(n, rate, 71, spectrum([
    [20, -4],
    [50, 0],
    [130, -5],
    [350, -11],
    [900, -20],
    [2500, -34],
    [6000, -52],
  ]))
  x.forEach((c, i) => breathe(c, wander(n, rate, 72 + i, 0.09, 0.9), 3.6))
  return levelled(rate, x)
}

/** Wind in full summer trees. */
export function leaves(rate: number): Clip {
  const n = loopSize(8, rate)
  const x = noiseLoop(n, rate, 81, spectrum([
    [200, -34],
    [800, -14],
    [2200, -3],
    [4500, 0],
    [8000, -5],
    [14000, -16],
  ]))
  x.forEach((c, i) => {
    breathe(c, wander(n, rate, 82 + i, 0.12, 1.2), 4)
    breathe(c, wander(n, rate, 92 + i, 7, 26), 1.6)
  })
  return levelled(rate, x)
}

/** Jet exhaust tearing at still air, between two landings on record: one right behind the fence, one half a mile up. */
export function roar(rate: number): Clip {
  const n = loopSize(11, rate)
  const [x] = noiseLoop(n, rate, 101, bands([
    [25, -14],
    [50, -5],
    [80, -2],
    [160, 0],
    [315, 0],
    [500, -1.5],
    [800, -3.5],
    [1250, -6],
    [2000, -10],
    [3150, -15],
    [5000, -21],
    [10000, -34],
  ]))
  // Pockets of warmer and cooler air bend the sound away and back again.
  breathe(x, wander(n, rate, 102, 0.25, 4), 2.2)
  // Rumble moves the meter more than the ear.
  return levelled(rate, [x], LOOP_LUFS + 2)
}

/** The big fan at the front of a turning engine: its blades, twice its blades, and the turbine behind. */
export function whine(rate: number): Clip {
  const n = loopSize(5.5, rate)
  const x = new Float32Array(n)
  const seconds = n / rate
  const drift = wander(n, rate, 111, 0.3, 2)
  for (const [f, g] of [
    [1870, 1],
    [1896, 0.55],
    [2810, 0.16],
    [3740, 0.42],
    [3785, 0.24],
    [5210, 0.1],
  ] as const) {
    const k = Math.round(f * seconds)
    for (let i = 0; i < n; i++) x[i]! += Math.sin((TAU * k * i) / n + 0.7 * drift[i]!) * g
  }
  breathe(x, wander(n, rate, 112, 0.6, 7), 2.4)
  const [halo] = noiseLoop(n, rate, 113, spectrum([
    [900, -40],
    [1500, -9],
    [1900, 0],
    [2500, -10],
    [3700, -5],
    [4600, -18],
    [9000, -46],
  ]))
  let a = 0
  let b = 0
  for (let i = 0; i < n; i++) {
    a += x[i]! ** 2
    b += halo[i]! ** 2
  }
  const g = Math.sqrt(a / b) * 0.8
  for (let i = 0; i < n; i++) x[i]! += halo[i]! * g
  return levelled(rate, [x])
}

const SOUND = 343

/**
 * Thunder, worked out from the shape of the stroke. Every few metres of the crooked channel snaps at the same moment, but
 * the pieces lie at different distances, so the snaps arrive strung out over seconds: claps where the channel runs
 * across the line of hearing, rumble where it runs along it.
 */
export function thunder(rate: number, seed: number, km: number): Clip {
  const r = rng(seed)
  const near = km * 1000
  // The channel comes down from the cloud, then wanders off sideways inside it.
  const top = between(r, 3800, 6200)
  const step = 14
  const points: [x: number, y: number, z: number][] = []
  let p: [number, number, number] = [near, 0, 0]
  let lean: [number, number, number] = [0, 1, 0]
  const side = r() * TAU
  const reach = between(r, 0.4, 1) * 3800
  const count = Math.round((top + reach) / step)
  for (let i = 0; i < count; i++) {
    points.push(p)
    const up = i * step < top
    const goal: [number, number, number] = up ? [0, 1, 0] : [Math.cos(side) * 0.96, 0.05, Math.sin(side) * 0.96]
    const loose = 0.55
    lean = [lean[0] * loose + goal[0] * (1 - loose) + gauss(r) * 0.42, lean[1] * loose + goal[1] * (1 - loose) + gauss(r) * 0.3, lean[2] * loose + goal[2] * (1 - loose) + gauss(r) * 0.42]
    const l = Math.hypot(...lean)
    p = [p[0] + (lean[0] / l) * step, p[1] + (lean[1] / l) * step, p[2] + (lean[2] / l) * step]
  }
  const seconds = Math.min(11, 3.6 + (top + reach) / SOUND / 1.7)
  const n = Math.round(seconds * rate)
  const channels = [-1, 1].map((ear) => {
    const out = new Float32Array(n)
    const first = near - 30
    for (let i = 0; i < points.length - 1; i++) {
      const [ax, ay, az] = points[i]!
      const [bx, by, bz] = points[i + 1]!
      // Two microphones a few steps apart, so that no clap reaches both alike.
      const z0 = (az + bz) / 2 - ear * 7
      const mx = (ax + bx) / 2
      const my = (ay + by) / 2
      const d = Math.hypot(mx, my, z0)
      const along = Math.abs(((bx - ax) * mx + (by - ay) * my + (bz - az) * z0) / (d * step))
      const at = ((d - first) / SOUND) * rate
      if (at < 0 || at > n - 1) continue
      // Every piece of the hot channel sends out one N-shaped wave: a jump, a fall through zero, a jump back. It
      // stretches slowly on its way, and the air rounds its corners.
      const half = 0.0042 * Math.pow(d / 1000, 0.25) * between(r, 0.8, 1.25) * rate
      const round = (0.00008 + 0.00005 * (d / 1000)) * rate
      const g = (near / d) * (1 - 0.8 * along) * between(r, 0.5, 1.5) * (r() < 0.5 ? 1 : -1)
      addNWave(out, at, half, round, g)
    }
    // Hills, clouds and the ground go on throwing it back after the last of it has passed.
    const tail = Math.round(2.4 * rate)
    const dull = Biquad.low(rate, 420 / (1 + km * 0.12), 0.6)
    const echo = new Float32Array(tail)
    for (let i = 0; i < tail; i++) echo[i] = gauss(r) * Math.exp((-i / tail) * 4.6)
    const wet = new Float32Array(n)
    // A sparse set of returns is as good as a full convolution for something this rough.
    for (let k = 0; k < 90; k++) {
      const lag = Math.round(Math.pow(r(), 1.5) * (tail - 1))
      const g = echo[lag]! * 0.16
      for (let i = lag; i < n; i++) wet[i]! += out[i - lag]! * g
    }
    for (let i = 0; i < n; i++) out[i] = out[i]! * 0.8 + dull.step(wet[i]!)
    // Kilometres of air: half the loudness gone at 500 hertz after four of them, at 150 after thirteen.
    Biquad.low(rate, 2000 / km, 0.5).run(out)
    // What lies below the reach of any headphones would only push the limiter.
    Biquad.high(rate, 36).run(out)
    Biquad.high(rate, 30, 0.6).run(out)
    return edges(out, rate, 0.002, 1.6)
  })
  return struck(rate, channels)
}

/** A helicopter with two blades: each one meets the air the last one disturbed, and slaps. */
export function chopper(rate: number): Clip {
  const n = loopSize(5.5, rate)
  const r = rng(121)
  const beats = 72
  const [x] = noiseLoop(n, rate, 122, spectrum([
    [40, -14],
    [150, -4],
    [500, 0],
    [1500, -5],
    [4000, -14],
    [9000, -28],
  ]))
  const env = new Float32Array(n).fill(0.25)
  const thump = new Float32Array(n)
  const period = n / beats
  for (let k = 0; k < beats; k++) {
    const g = (k % 2 ? 0.88 : 1) * between(r, 0.92, 1.08)
    const at = k * period
    const swish = new Float32Array(Math.round(0.06 * rate))
    for (let i = 0; i < swish.length; i++) swish[i] = Math.sin((Math.PI * i) / swish.length) ** 2
    addLoop(env, swish, at, g)
    const slap = new Float32Array(Math.round(0.05 * rate))
    const w = 0.0034 * rate
    for (let i = 0; i < slap.length; i++) {
      const u = (i - 0.018 * rate) / w
      slap[i] = -u * Math.exp(-0.5 * u * u)
    }
    addLoop(thump, slap, at, g)
  }
  let e = 0
  for (const v of x) e += v * v
  const level = Math.sqrt(e / n)
  const tail = Math.round((85 * n) / rate)
  for (let i = 0; i < n; i++) x[i] = (x[i]! / level) * env[i]! * db(-9) + thump[i]! * 0.9 + 0.1 * Math.sin((TAU * tail * i) / n) + 0.05 * Math.sin((2 * TAU * tail * i) / n)
  return levelled(rate, [x])
}

/**
 * A propeller: every blade that passes gives the air a push. On a light aircraft each push comes together with an
 * explosion in one of its cylinders; a commuter's turbines run smoothly, and its two propellers beat against each other.
 */
export function propeller(rate: number, turbines: boolean): Clip {
  const n = loopSize(5.5, rate)
  // Two blades at 2,340 turns a minute, or six at 1,040. An even number, so that half of it fits the loop as well.
  const blades = 2 * Math.round(((turbines ? 104 : 78) * n) / rate / 2)
  const x = new Float32Array(n)
  const slow = wander(n, rate, turbines ? 142 : 141, 0.25, 2.2)
  const row = (count: number, step: number, from: number, to: number, gain: (k: number) => number): void => {
    for (let k = from; k <= to; k += step) {
      const w = (TAU * Math.round(k * count)) / n
      const g = gain(k)
      const turn = k * 0.9
      for (let i = 0; i < n; i++) x[i]! += g * Math.cos(w * i + turn + 0.35 * k * slow[i]!)
    }
  }
  if (turbines) {
    row(blades, 1, 1, 9, (k) => db(-5.2 * (k - 1)))
    // A governor holds the second one almost in step, so the beat is a breath and not a throb.
    row(blades + 3, 1, 1, 9, (k) => db(-5.2 * (k - 1) - 8))
  } else {
    row(blades, 1, 1, 14, (k) => db(-2.7 * Math.abs(k - 2)))
    // Four cylinders are never quite alike, which puts a softer row of tones between the others.
    row(blades / 2, 2, 1, 15, (k) => db(-10 - 1.3 * k))
  }
  const [air] = noiseLoop(n, rate, turbines ? 144 : 143, spectrum([
    [60, -20],
    [250, -6],
    [700, 0],
    [1600, -4],
    [3500, -13],
    [8000, -34],
  ]))
  let a = 0
  let b = 0
  for (let i = 0; i < n; i++) {
    a += x[i]! ** 2
    b += air[i]! ** 2
  }
  const g = Math.sqrt(a / b) * db(turbines ? -5 : -8)
  const w = (TAU * blades) / n
  for (let i = 0; i < n; i++) x[i]! += air[i]! * g * (1 + 0.6 * Math.cos(w * i + 0.9))
  breathe(x, slow, 0.8)
  Biquad.low(rate, turbines ? 3800 : 3000, 0.6).runLoop(x)
  return levelled(rate, [x])
}
