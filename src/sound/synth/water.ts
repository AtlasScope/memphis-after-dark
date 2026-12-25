/** The river, the rain on it, and what propellers and paddles do to it. */
import { TAU, addLoop, between, betweenLog, breathe, gauss, levelled, loopSize, noiseLoop, pick, rng, spectrum, wander, type Clip, type Rng } from './core'

/** Bubbles are most of what water has to say. One closing under the surface rings at 3.26 / radius and rises a little as it goes. */
function bubble(rate: number, r: Rng, radius: number, rise = 0.1): Float32Array {
  const f0 = 3.26 / radius
  const damping = 0.13 / radius + 0.0072 * Math.pow(radius, -1.5)
  const n = Math.min(Math.round((6 / damping) * rate), Math.round(0.25 * rate))
  const x = new Float32Array(n)
  const up = rise * damping
  let phase = r() * TAU
  for (let i = 0; i < n; i++) {
    const t = i / rate
    phase += (TAU * f0 * (1 + up * t)) / rate
    x[i] = Math.sin(phase) * Math.exp(-damping * t) * Math.min(1, i / (0.0006 * rate))
  }
  return x
}

function panned(out: readonly Float32Array[], x: Float32Array, at: number, gain: number, pan: number): void {
  const a = ((pan + 1) * Math.PI) / 4
  addLoop(out[0]!, x, at, gain * Math.cos(a) * Math.SQRT2)
  addLoop(out[1]!, x, at, gain * Math.sin(a) * Math.SQRT2)
}

/** A mile of water going past: felt more than heard. */
export function wash(rate: number): Clip {
  const n = loopSize(11, rate)
  const x = noiseLoop(
    n,
    rate,
    11,
    spectrum([
      [20, -16],
      [55, -5],
      [140, 0],
      [380, -4],
      [1000, -11],
      [2800, -23],
      [9000, -44],
    ]),
  )
  x.forEach((c, i) => breathe(c, wander(n, rate, 12 + i, 0.09, 0.8), 2.2))
  return levelled(rate, x)
}

/** Small waves arriving at a stone bank, one after another and never quite in time. */
export function laps(rate: number): Clip {
  const n = loopSize(22, rate)
  const out = [new Float32Array(n), new Float32Array(n)]
  const r = rng(21)
  const hiss = noiseLoop(n, rate, 22, spectrum([
    [120, -20],
    [500, -4],
    [1100, 0],
    [2400, -5],
    [6000, -16],
    [11000, -30],
  ]))
  const swell = [new Float32Array(n), new Float32Array(n)]
  // Waves run about a second apart along the bank and break a little to one side of each other.
  for (let t = 0; t < n / rate - 0.4; t += between(r, 0.55, 1.5)) {
    const size = Math.pow(r(), 1.4) * 0.85 + 0.15
    const pan = between(r, -0.9, 0.9)
    const rise = between(r, 0.05, 0.16)
    const fall = between(r, 0.14, 0.42)
    const env = new Float32Array(Math.round((rise + fall * 5) * rate))
    for (let i = 0; i < env.length; i++) {
      const s = i / rate
      env[i] = s < rise ? Math.sin((s / rise) * (Math.PI / 2)) ** 2 : Math.exp(-(s - rise) / fall)
    }
    panned(swell, env, t * rate, size * 0.5, pan)
    const count = Math.round(6 + 26 * size)
    for (let k = 0; k < count; k++) {
      const when = t + rise * 0.6 + Math.pow(r(), 1.6) * fall * 2.6
      const radius = betweenLog(r, 0.0016, 0.0075)
      panned(out, bubble(rate, r, radius, between(r, 0.05, 0.35)), when * rate, size * between(r, 0.05, 0.4) * Math.pow(radius / 0.004, 0.8), pan + between(r, -0.25, 0.25))
    }
  }
  // Between the waves the water still runs back through the stones.
  for (let k = 0; k < (n / rate) * 9; k++) panned(out, bubble(rate, r, betweenLog(r, 0.0012, 0.004), between(r, 0.05, 0.3)), r() * n, 0.02 + 0.09 * Math.pow(r(), 3), between(r, -1, 1))
  for (let c = 0; c < 2; c++) for (let i = 0; i < n; i++) out[c]![i]! += hiss[c]![i]! * (0.045 + swell[c]![i]!) * 0.55
  return levelled(rate, out, -23)
}

/** Rain on ground, roofs and leaves: a steady rush made of drops that can almost be told apart. */
export function rain(rate: number): Clip {
  const n = loopSize(8, rate)
  const r = rng(31)
  const out = noiseLoop(n, rate, 32, spectrum([
    [80, -30],
    [400, -15],
    [1200, -6],
    [3500, 0],
    [8000, -3],
    [15000, -12],
  ]))
  let e = 0
  for (const v of out[0]) e += v * v
  const level = Math.sqrt(e / n)
  for (let k = 0; k < (n / rate) * 260; k++) {
    const f = betweenLog(r, 900, 6500)
    const fall = betweenLog(r, 0.0006, 0.0035)
    const x = new Float32Array(Math.round(fall * 6 * rate))
    for (let i = 0; i < x.length; i++) x[i] = Math.sin((TAU * f * i) / rate) * Math.exp(-i / (fall * rate))
    panned(out, x, r() * n, level * between(r, 0.8, 4.5) * Math.pow(2000 / f, 0.35), between(r, -1, 1))
  }
  return levelled(rate, out)
}

/** Rain on open water: softer, with the small bubbles that drops leave behind. */
export function rainOnWater(rate: number): Clip {
  const n = loopSize(8, rate)
  const r = rng(41)
  const out = noiseLoop(n, rate, 42, spectrum([
    [100, -26],
    [500, -12],
    [1500, -4],
    [4000, 0],
    [9000, -6],
    [15000, -16],
  ]))
  let e = 0
  for (const v of out[0]) e += v * v
  const level = Math.sqrt(e / n)
  for (let k = 0; k < (n / rate) * 110; k++) panned(out, bubble(rate, r, betweenLog(r, 0.0006, 0.0026), between(r, 0.1, 0.5)), r() * n, level * betweenLog(r, 0.8, 7), between(r, -1, 1))
  return levelled(rate, out)
}

/** A fountain with a bowl or two: the water runs over the rim into the next one down and never falls far. */
export function fountain(rate: number): Clip {
  const n = loopSize(9, rate)
  const r = rng(45)
  const out = noiseLoop(n, rate, 46, spectrum([
    [120, -24],
    [400, -10],
    [1100, -3],
    [2800, 0],
    [5000, -3],
    [8000, -9],
    [12000, -20],
  ]))
  out.forEach((c, i) => breathe(c, wander(n, rate, 47 + i, 0.4, 5), 1.6))
  let e = 0
  for (const v of out[0]) e += v * v
  const level = Math.sqrt(e / n)
  for (let k = 0; k < (n / rate) * 170; k++) {
    // Mostly small ones. The big ones ring longest and would turn the splashing into gurgling.
    const radius = 0.0009 * Math.pow(9, Math.pow(r(), 1.7))
    panned(out, bubble(rate, r, radius, between(r, 0.03, 0.16)), r() * n, level * betweenLog(r, 0.35, 3.2) * Math.pow(0.0018 / radius, 0.7), between(r, -0.6, 0.6))
  }
  return levelled(rate, out)
}

/** Water thrown back by two big propellers, each blade a push. */
export function screws(rate: number): Clip {
  const n = loopSize(11, rate)
  const [x] = noiseLoop(n, rate, 51, spectrum([
    [25, -16],
    [70, -3],
    [180, 0],
    [500, -4],
    [1400, -11],
    [4000, -25],
    [9000, -40],
  ]))
  breathe(x, wander(n, rate, 52, 0.2, 2.2), 2.4)
  const turns = [Math.round((13.8 * n) / rate), Math.round((13.2 * n) / rate)]
  for (let i = 0; i < n; i++) {
    let m = 1
    for (const k of turns) m += 0.17 * Math.sin((TAU * k * i) / n)
    x[i]! *= m
  }
  return levelled(rate, [x])
}

/** A stern wheel: one bucket board after another slaps the river. */
export function paddle(rate: number): Clip {
  const n = loopSize(11, rate)
  const r = rng(61)
  const [x] = noiseLoop(n, rate, 62, spectrum([
    [40, -14],
    [150, -3],
    [500, 0],
    [1500, -5],
    [4000, -15],
    [9000, -30],
  ]))
  const boards = 26
  const env = new Float32Array(n).fill(0.22)
  for (let k = 0; k < boards; k++) {
    const slap = new Float32Array(Math.round(0.42 * rate))
    const size = between(r, 0.7, 1.1)
    for (let i = 0; i < slap.length; i++) slap[i] = size * (1 - Math.exp(-i / (0.012 * rate))) * Math.exp(-i / (0.085 * rate))
    addLoop(env, slap, ((k + between(r, -0.04, 0.04)) * n) / boards, 1)
  }
  for (let i = 0; i < n; i++) x[i]! *= env[i]!
  for (let k = 0; k < 160; k++) addLoop(x, bubble(rate, r, betweenLog(r, 0.002, 0.009), 0.15), ((pick(r, [...Array(boards).keys()]) + between(r, 0.03, 0.4)) * n) / boards, between(r, 0.02, 0.09) * 6 * Math.abs(gauss(r)))
  return levelled(rate, [x])
}
