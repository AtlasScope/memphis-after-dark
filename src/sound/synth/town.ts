/** Streets, bridges and people. */
import { Biquad, LOOP_LUFS, TAU, addLoop, bands, between, breathe, edges, gauss, levelled, loopSize, noiseLoop, pick, rng, spectrum, spread, struck, wander, type Clip } from './core'

/**
 * Everything in a city that is too far away to name, shaped like a recording from the bluff in South Memphis: a low shoulder
 * of engines, a dip where the ground swallows the sound, and over it the tyres of a thousand cars.
 */
export function hum(rate: number): Clip {
  const n = loopSize(11, rate)
  const x = noiseLoop(n, rate, 201, bands([
    [31, -14],
    [63, -5],
    [90, -2.5],
    [130, -3.5],
    [200, -8],
    [280, -10],
    [400, -9],
    [630, -6.5],
    [850, -6.5],
    [1100, -9],
    [1600, -14.5],
    [2500, -21],
    [4000, -27],
    [6000, -34],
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

/** A highway heard from a few hundred metres: single cars rise out of the rush and sink back. After the spectrum that noise barriers are tested with. */
export function highway(rate: number): Clip {
  const n = loopSize(11, rate)
  const x = noiseLoop(n, rate, 211, bands([
    [31, -14],
    [50, -7],
    [80, -4.5],
    [125, -5.5],
    [200, -7.5],
    [280, -9.5],
    [400, -9],
    [630, -8],
    [850, -7],
    [1100, -8],
    [1600, -11],
    [2500, -15.5],
    [4000, -20.5],
    [6300, -26.5],
    [10000, -36],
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
  // Rumble moves the meter more than the ear.
  return levelled(rate, x, LOOP_LUFS + 2)
}

/** One vehicle's tyres on a dry road. */
export function tyres(rate: number): Clip {
  const n = loopSize(5.5, rate)
  const [x] = noiseLoop(n, rate, 221, bands([
    [40, -20],
    [125, -9],
    [250, -6],
    [400, -5],
    [630, -2.5],
    [850, 0],
    [1100, 0],
    [1600, -3.5],
    [2500, -8.5],
    [4000, -14.5],
    [6300, -21],
    [10000, -30],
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

/** Forty pairs of blades on ice: every push a scrape that swells and breaks off. */
export function skates(rate: number): Clip {
  const n = loopSize(5.5, rate)
  const out = [new Float32Array(n), new Float32Array(n)]
  const r = rng(241)
  for (let k = 0; k < 40; k++) {
    const near = 0.12 + 0.88 * r() ** 2.4
    const pan = between(r, -0.9, 0.9)
    const tone = between(r, 2100, 3900)
    // A whole number of pushes, about one a second, so that the loop closes.
    const pushes = Math.round((n / rate) * between(r, 0.85, 1.25))
    for (let p = 0; p < pushes; p++) {
      const x = new Float32Array(Math.round(between(r, 0.2, 0.42) * rate))
      const edge = Biquad.band(rate, tone * between(r, 0.88, 1.12), 0.9)
      const ice = Biquad.band(rate, tone * 0.24, 1.6)
      for (let i = 0; i < x.length; i++) {
        const u = i / x.length
        const g = gauss(r)
        x[i] = (edge.step(g) + 0.45 * ice.step(g)) * Math.pow(u, 1.3) * Math.min(1, (1 - u) / 0.14)
      }
      spread(out, x, ((p + between(r, -0.12, 0.12) + k * 0.618) / pushes) * n, near * between(r, 0.5, 1), pan)
    }
  }
  return levelled(rate, out)
}

/** Somebody stops: both blades across the ice, chattering, and the snow flies. */
export function halt(rate: number, seed: number): Clip {
  const r = rng(seed + 257)
  const x = new Float32Array(Math.round(between(r, 0.42, 0.75) * rate))
  const edge = Biquad.band(rate, between(r, 2900, 4300), 0.8)
  const ice = Biquad.band(rate, between(r, 700, 950), 1.4)
  const chatter = between(r, 38, 62)
  for (let i = 0; i < x.length; i++) {
    const u = i / x.length
    const g = gauss(r)
    // The blades bite harder as the skater slows, and the chatter slows with them.
    const bite = 1 + 0.45 * Math.sin((TAU * chatter * (i - (0.3 * i * i) / x.length)) / rate)
    x[i] = (edge.step(g) + 0.5 * ice.step(g)) * bite * Math.min(1, u / 0.18) * Math.pow(1 - u, 0.8)
  }
  return struck(rate, [edges(x, rate, 0.004, 0.05)])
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
  // Short thumps that all begin upwards leave an offset behind.
  Biquad.high(rate, 30).run(x)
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

const AAH = [820, 1300, 2600] as const
const YEAH = [480, 1900, 2550] as const
const OOH = [430, 880, 2350] as const

/** The same people at the moment they have waited for all night: long open vowels, whistles, clapping. */
export function cheer(rate: number): Clip {
  const n = loopSize(9, rate)
  const r = rng(271)
  const out = [new Float32Array(n), new Float32Array(n)] as [Float32Array, Float32Array]
  const place = (x: Float32Array, at: number, pan: number, gain: number): void => {
    const a = ((pan + 1) * Math.PI) / 4
    addLoop(out[0], x, at, gain * Math.cos(a))
    addLoop(out[1], x, at, gain * Math.sin(a))
  }
  for (let person = 0; person < 30; person++) {
    const woman = person % 2 === 1
    const size = woman ? 1.16 : 1
    const base = woman ? between(r, 330, 480) : between(r, 190, 300)
    const near = Math.pow(r(), 1.4)
    const pan = between(r, -0.9, 0.9)
    for (let t = r() * 1.5; t < n / rate; t += between(r, 0.2, 1.1)) {
      const length = between(r, 0.7, 2.2)
      const [from, to] = pick(r, [[AAH, AAH], [YEAH, AAH], [OOH, OOH]] as const)
      const call = new Float32Array(Math.round(length * rate))
      const bands = from.map((f) => Biquad.band(rate, f * size, 6))
      const lift = between(r, 0.88, 1.15)
      let phase = r()
      for (let i = 0; i < call.length; i++) {
        const u = i / call.length
        if (i % 64 === 0 && u < 0.4) for (let k = 0; k < 3; k++) bands[k]!.tune(rate, lerp(from[k]!, to[k]!, u / 0.4) * size, 6)
        // Up to the note, held a little unsteadily, and down as the breath runs out.
        phase += (base * lift * (0.86 + 0.18 * Math.min(1, u * 7) - 0.2 * u ** 3 + 0.012 * Math.sin(35 * u * length))) / rate
        if (phase > 1) phase -= 1
        // Shouting shuts the vocal folds harder than talking does.
        const source = (phase < 0.45 ? Math.sin((Math.PI * phase) / 0.45) * (phase / 0.45) : 0) - 0.17 + (r() - 0.5) * 0.12
        call[i] = (bands[0]!.step(source) + 0.9 * bands[1]!.step(source) + 0.55 * bands[2]!.step(source)) * Math.min(1, u * length * 14) * Math.min(1, (1 - u) * 3.2)
      }
      Biquad.low(rate, 1600 + 3600 * near, 0.6).run(call)
      place(call, t * rate, pan, 0.25 + 0.75 * near)
      place(call, (t + 0.06 + 0.03 * near) * rate, -pan, 0.2)
      t += length
    }
  }
  let loud = 0
  for (const v of out[0]) loud += v * v
  loud = Math.sqrt(loud / n)
  for (let k = 0; k < 5; k++) {
    // Two fingers in the mouth.
    const whistle = new Float32Array(Math.round(between(r, 0.4, 0.8) * rate))
    const [low, high] = [between(r, 1700, 2100), between(r, 2700, 3300)]
    let phase = 0
    for (let i = 0; i < whistle.length; i++) {
      const u = i / whistle.length
      phase += (TAU * (low + (high - low) * Math.sin(Math.PI * Math.min(1, u * 1.35)))) / rate
      whistle[i] = Math.sin(phase) * Math.sin(Math.PI * u) ** 0.6
    }
    place(whistle, r() * n, between(r, -0.8, 0.8), loud * between(r, 0.18, 0.5))
  }
  for (let k = 0; k < 260; k++) {
    const clap = new Float32Array(Math.round(0.03 * rate))
    const palm = Biquad.band(rate, between(r, 850, 1900), 1.1)
    for (let i = 0; i < clap.length; i++) clap[i] = palm.step(gauss(r)) * Math.exp(-i / (0.006 * rate)) * Math.min(1, i / 6)
    place(clap, r() * n, between(r, -1, 1), loud * between(r, 0.3, 1.5))
  }
  return levelled(rate, out)
}

const lerp = (a: number, b: number, t: number): number => a + (b - a) * t
