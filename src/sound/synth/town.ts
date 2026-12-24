/** Streets, bridges and people. */
import { Biquad, TAU, addLoop, between, breathe, edges, gauss, levelled, loopSize, noiseLoop, pick, rng, spectrum, struck, wander, type Clip } from './core'

/** Everything in a city that is too far away to name. */
export function hum(rate: number): Clip {
  const n = loopSize(11, rate)
  const x = noiseLoop(n, rate, 201, spectrum([
    [22, -12],
    [55, -3],
    [110, 0],
    [240, -3],
    [520, -8],
    [1000, -13],
    [2200, -24],
    [6000, -44],
  ]))
  x.forEach((c, i) => breathe(c, wander(n, rate, 202 + i, 0.09, 0.5), 1.4))
  return levelled(rate, x)
}

/** Sixty-cycle current makes iron ring at twice its beat, in every transformer in town. */
export function mains(rate: number): Clip {
  const n = Math.round(rate)
  const x = new Float32Array(n)
  for (const [h, g, p] of [
    [60, 0.12, 0],
    [120, 1, 0.3],
    [240, 0.42, 1.2],
    [360, 0.3, 2.1],
    [480, 0.13, 0.4],
    [600, 0.12, 1.7],
    [840, 0.05, 2.6],
  ] as const)
    for (let i = 0; i < n; i++) x[i]! += Math.sin((TAU * h * i) / rate + p) * g
  return levelled(rate, [x])
}

/** A highway heard from a few hundred metres: single cars rise out of the rush and sink back. */
export function highway(rate: number): Clip {
  const n = loopSize(11, rate)
  const x = noiseLoop(n, rate, 211, spectrum([
    [40, -14],
    [110, -6],
    [300, -5],
    [800, 0],
    [1500, -3],
    [2800, -11],
    [6000, -24],
    [11000, -42],
  ]))
  const r = rng(212)
  const env = [new Float32Array(n).fill(0.42), new Float32Array(n).fill(0.42)]
  for (let k = 0; k < 20; k++) {
    const length = between(r, 2.4, 6)
    const size = Math.pow(r(), 1.5) * 0.85 + 0.15
    const to = r() < 0.5 ? 1 : -1
    const at = r() * n
    for (const side of [0, 1] as const) {
      const pass = new Float32Array(Math.round(length * rate))
      for (let i = 0; i < pass.length; i++) {
        const u = (i / pass.length) * 2 - 1
        const rise = 1 / (1 + (u * 4.2) ** 2) - 1 / (1 + 4.2 ** 2)
        const a = ((u * to * 0.8 + 1) * Math.PI) / 4
        pass[i] = rise * size * (side ? Math.sin(a) : Math.cos(a)) * 1.3
      }
      addLoop(env[side]!, pass, at, 1)
    }
  }
  x.forEach((c, s) => {
    for (let i = 0; i < n; i++) c[i]! *= env[s]![i]!
  })
  return levelled(rate, x)
}

/** One vehicle's tyres on a dry road. */
export function tyres(rate: number): Clip {
  const n = loopSize(5.5, rate)
  const [x] = noiseLoop(n, rate, 221, spectrum([
    [40, -16],
    [120, -8],
    [400, -5],
    [850, 0],
    [1300, -2],
    [2600, -10],
    [6000, -24],
    [11000, -40],
  ]))
  breathe(x, wander(n, rate, 222, 1, 14), 1)
  return levelled(rate, [x])
}

/** The same tyres throwing water. */
export function spray(rate: number): Clip {
  const n = loopSize(5.5, rate)
  const [x] = noiseLoop(n, rate, 231, spectrum([
    [100, -18],
    [600, -7],
    [1600, -2],
    [3600, 0],
    [8000, -5],
    [14000, -16],
  ]))
  breathe(x, wander(n, rate, 232, 1, 18), 1.4)
  return levelled(rate, [x])
}

/** Two axles over the finger joint of a long bridge, heard from under the deck. */
export function joint(rate: number, seed: number): Clip {
  const r = rng(seed)
  const x = new Float32Array(Math.round(0.75 * rate))
  const gap = between(r, 0.09, 0.13) * rate
  for (const at of [0, gap]) {
    for (const [f, g, fall] of [
      [47, 1, 0.09],
      [71, 0.8, 0.07],
      [118, 0.5, 0.05],
      [196, 0.3, 0.03],
      [420, 0.16, 0.014],
    ] as const) {
      const w = (TAU * f * between(r, 0.96, 1.04)) / rate
      for (let i = 0; at + i < x.length; i++) x[Math.round(at) + i]! += Math.sin(w * i) * g * Math.exp(-i / (fall * rate)) * (1 - Math.exp(-i / (0.0015 * rate)))
    }
    const slap = Biquad.band(rate, 620, 0.6)
    for (let i = 0; i < 0.04 * rate; i++) x[Math.round(at) + i]! += slap.step(gauss(r)) * 0.5 * Math.exp(-i / (0.007 * rate))
  }
  return struck(rate, [edges(x, rate, 0.0005, 0.12)])
}

/** First three resonances of the mouth for a handful of vowels. */
const VOWELS = [
  [730, 1090, 2440],
  [270, 2290, 3010],
  [530, 1840, 2480],
  [570, 840, 2410],
  [300, 870, 2240],
  [660, 1720, 2410],
  [490, 1350, 1690],
  [440, 1020, 2240],
] as const

/** A street full of people talking. No words: only voices, breath and now and then a laugh. */
export function crowd(rate: number): Clip {
  const n = loopSize(11, rate)
  const r = rng(241)
  const out = [new Float32Array(n), new Float32Array(n)] as [Float32Array, Float32Array]
  const hop = 64
  for (let person = 0; person < 16; person++) {
    const woman = person % 2 === 1
    const size = woman ? 1.16 : 1
    const base = woman ? between(r, 175, 235) : between(r, 95, 140)
    const near = Math.pow(r(), 1.3)
    const pan = between(r, -1, 1)
    const voice = new Float32Array(n)
    // Talk comes in runs of syllables with rests between them; the pitch falls through each run.
    let t = r() * 2
    while (t < n / rate + 1.5) {
      const laugh = r() < 0.06
      const count = laugh ? 4 + Math.floor(r() * 4) : 3 + Math.floor(r() * 9)
      const lift = between(r, 0.9, 1.35) * (laugh ? 1.45 : 1)
      const force = between(r, 0.5, 1)
      let vowel = pick(r, VOWELS)
      for (let s = 0; s < count; s++) {
        const length = laugh ? 0.17 : between(r, 0.09, 0.26)
        const next = laugh ? vowel : pick(r, VOWELS)
        const from = Math.round(t * rate)
        const span = Math.round(length * rate)
        const pitch = base * lift * (1.12 - (0.28 * s) / count) * between(r, 0.94, 1.08)
        const bands = vowel.map((f) => Biquad.band(rate, f * size, 8))
        let phase = r()
        for (let i = 0; i < span; i++) {
          const u = i / span
          if (i % hop === 0 && !laugh && vowel !== next) for (let k = 0; k < 3; k++) bands[k]!.tune(rate, lerp(vowel[k]!, next[k]!, u) * size, 8)
          phase += (pitch * (1 + 0.05 * Math.sin(Math.PI * u))) / rate
          if (phase > 1) phase -= 1
          // Vocal folds: open for a while, then shut quickly.
          const open = phase < 0.62 ? Math.sin((Math.PI * phase) / 0.62) ** 2 * (phase / 0.62) : 0
          const breath = (r() - 0.5) * (laugh ? 1 : 0.2)
          const source = open - 0.25 + breath
          const env = laugh ? Math.exp(-u * 3) * Math.min(1, u * 20) : Math.sin(Math.PI * Math.pow(u, 0.8))
          const y = (bands[0]!.step(source) + 0.85 * bands[1]!.step(source) + 0.5 * bands[2]!.step(source)) * env
          voice[(from + i) % n]! += y * force
        }
        // A consonant between some of the syllables.
        if (!laugh && r() < 0.55) {
          const burst = Biquad.band(rate, between(r, 2200, 4600), 1.2)
          const m = Math.round(between(r, 0.02, 0.07) * rate)
          for (let i = 0; i < m; i++) voice[(from + span + i) % n]! += burst.step(gauss(r)) * 0.05 * force * Math.sin((Math.PI * i) / m)
        }
        vowel = next
        t += length * between(r, 0.92, 1.1)
      }
      t += between(r, 0.4, 2.6)
    }
    // Those farther off are quieter and duller.
    Biquad.low(rate, 1500 + 3500 * near, 0.6).runLoop(voice)
    const g = 0.25 + 0.75 * near
    const a = ((pan * 0.9 + 1) * Math.PI) / 4
    addLoop(out[0], voice, 0, g * Math.cos(a))
    addLoop(out[1], voice, 0, g * Math.sin(a))
    // The far wall answers everyone.
    addLoop(out[0], voice, 0.047 * rate, g * 0.22 * Math.sin(a))
    addLoop(out[1], voice, 0.061 * rate, g * 0.22 * Math.cos(a))
  }
  const floor = noiseLoop(n, rate, 242, spectrum([
    [80, -14],
    [250, -3],
    [600, 0],
    [1600, -7],
    [4000, -18],
  ]))
  let a = 0
  let b = 0
  for (let i = 0; i < n; i++) {
    a += out[0][i]! ** 2
    b += floor[0][i]! ** 2
  }
  const g = Math.sqrt(a / b) * 0.42
  out.forEach((c, s) => {
    for (let i = 0; i < n; i++) c[i]! += floor[s]![i]! * g
    // People who have to talk over a band push their voices up around a kilohertz.
    Biquad.peak(rate, 1050, 0.8, 5).runLoop(c)
  })
  return levelled(rate, out)
}

const lerp = (a: number, b: number, t: number): number => a + (b - a) * t
