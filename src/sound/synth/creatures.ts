/** What sings, saws, croaks and honks through the year. */
import { Biquad, TAU, add, addLoop, bands, between, edges, gauss, levelled, loopSize, noiseLoop, rng, struck, wander, type Clip, type Rng } from './core'

function spread(out: readonly Float32Array[], x: Float32Array, at: number, gain: number, pan: number): void {
  const a = ((pan + 1) * Math.PI) / 4
  addLoop(out[0]!, x, at, gain * Math.cos(a))
  addLoop(out[1]!, x, at, gain * Math.sin(a))
}

/**
 * Field crickets in the grass: bright little pulses in groups, every insect at its own steady rate. And in the bushes the
 * narrow-winged tree cricket, the one on record around Memphis: a soft trill that stops for a breath every few seconds.
 */
export function crickets(rate: number): Clip {
  const n = loopSize(11, rate)
  const out = [new Float32Array(n), new Float32Array(n)]
  const r = rng(301)
  for (let k = 0; k < 5; k++) {
    const w = (TAU * between(r, 2520, 2900)) / rate
    // Seventy strokes of the wing a second, and nothing between two of them.
    const beat = between(r, 66, 73) / rate
    const gain = 0.3 * (0.12 + 0.88 * Math.pow(r(), 2.2))
    const pan = between(r, -1, 1)
    const from = r() * n
    let at = 0
    while (at < n) {
      const breath = between(r, 0.12, 0.4) * rate
      const x = new Float32Array(Math.max(1, Math.round(Math.min(n - at, between(r, 1.6, 5) * rate) - breath)))
      for (let i = 0; i < x.length; i++) {
        const u = ((i * beat) % 1) / 0.62
        if (u < 1) x[i] = Math.sin(w * i) * Math.sin(Math.PI * u)
      }
      spread(out, edges(x, rate, 0.1, 0.02), from + at, gain, pan)
      at += x.length + breath
    }
  }
  for (let k = 0; k < 10; k++) {
    const f = between(r, 4300, 4900)
    const near = Math.pow(r(), 2.2)
    const chirps = Math.round(between(r, 2.2, 3.3) * (n / rate))
    const pulses = 3 + Math.floor(r() * 2)
    const gap = 0.033 * rate
    const length = Math.round(0.018 * rate)
    const pan = between(r, -1, 1)
    const from = r() * n
    for (let c = 0; c < chirps; c++) {
      if (r() < 0.02) continue
      for (let p = 0; p < pulses; p++) {
        const x = new Float32Array(length)
        const g = Math.min(1, 0.45 + p * 0.25)
        for (let i = 0; i < length; i++) x[i] = Math.sin((TAU * f * (1 - 0.02 * (i / length)) * i) / rate) * Math.sin((Math.PI * i) / length) * g
        spread(out, x, from + (c * n) / chirps + p * gap, 0.12 + 0.88 * near, pan)
      }
    }
  }
  return levelled(rate, out)
}

/**
 * The katydids of the South in July: two camps in the trees, answering each other all night. After a recording from the
 * Ohio valley: a hoarse band from two to six kilohertz with a dip in the middle, and behind the near ones hundreds that
 * nobody can tell apart.
 */
export function katydids(rate: number): Clip {
  const n = loopSize(11, rate)
  const out = noiseLoop(n, rate, 312, bands([
    [1300, -40],
    [2000, -9],
    [2600, 0],
    [3300, -4],
    [4000, -8],
    [5100, -5],
    [6300, -14],
    [9000, -40],
  ]))
  const r = rng(311)
  const calls = Math.round((n / rate) * 0.95)
  const beat = n / calls
  out.forEach((x, c) => {
    // The far ones keep time as well, only not together, so what arrives is a slow pulse.
    const sway = wander(n, rate, 313 + c, 1.2, 7)
    let e = 0
    for (const v of x) e += v * v
    const g = 0.055 / Math.sqrt(e / n)
    for (let i = 0; i < n; i++) x[i]! *= g * (1 + 0.28 * Math.sin((TAU * 2 * i) / beat + c) + 0.16 * sway[i]!)
  })
  for (let k = 0; k < 16; k++) {
    const camp = k % 2
    const near = Math.pow(r(), 1.8)
    const f = between(r, 2350, 2950)
    const pan = between(r, -1, 1)
    const late = between(r, -0.05, 0.05)
    for (let c = 0; c < calls; c++) {
      if (r() < 0.12) continue
      const parts = r() < 0.7 ? 3 : 2
      let t = 0
      for (let p = 0; p < parts; p++) {
        const length = Math.round((p === parts - 1 ? 0.115 : 0.085) * between(r, 0.92, 1.08) * rate)
        const x = new Float32Array(length)
        // A file of teeth drawn over a scraper: forty or so clicks, each ringing the wing, none quite like the last.
        const teeth = p === parts - 1 ? 46 : 34
        for (let q = 0; q < teeth; q++) {
          const s = Math.round(((q + between(r, -0.45, 0.45)) / teeth) * length)
          const g = Math.sin((Math.PI * (q + 1)) / (teeth + 1)) * between(r, 0.35, 1)
          const ring = f * between(r, 0.94, 1.06)
          const wing = f * between(r, 1.9, 2.15)
          for (let i = Math.max(0, -s); s + i < length && i < 0.005 * rate; i++) x[s + i]! += g * (Math.sin((TAU * ring * i) / rate) * Math.exp(-i / (0.0011 * rate)) + 0.8 * Math.sin((TAU * wing * i) / rate) * Math.exp(-i / (0.0006 * rate)))
        }
        spread(out, edges(x, rate, 0.004, 0.008), ((c + camp * 0.5 + late + between(r, -0.015, 0.015)) * n) / calls + t, 0.1 + 0.9 * near, pan)
        t += length + between(r, 0.1, 0.13) * rate
      }
    }
  }
  for (const x of out) {
    Biquad.low(rate, 7000, 0.6).runLoop(x)
    Biquad.high(rate, 1700, 0.8).runLoop(x)
    Biquad.high(rate, 1700, 0.8).runLoop(x)
  }
  return levelled(rate, out)
}

/** Green treefrogs in the willows: nasal, tireless and never together. */
export function treefrogs(rate: number): Clip {
  const n = loopSize(11, rate)
  const out = [new Float32Array(n), new Float32Array(n)]
  const r = rng(321)
  for (let k = 0; k < 11; k++) {
    const near = Math.pow(r(), 1.7)
    const f = between(r, 860, 1020)
    const pan = between(r, -1, 1)
    const calls = Math.round((n / rate) * between(r, 1.0, 1.45))
    const from = r() * n
    // Bouts with rests between them.
    const rest = r()
    for (let c = 0; c < calls; c++) {
      if ((c / calls + rest) % 1 > 0.72) continue
      const length = Math.round(0.15 * rate)
      const x = new Float32Array(length)
      const beat = 300 * between(r, 0.97, 1.03)
      for (let i = 0; i < length; i++) {
        const t = i / rate
        const u = i / length
        const buzz = 0.62 + 0.38 * Math.cos(TAU * beat * t)
        const pitch = 1 + 0.03 * u
        x[i] = (Math.sin(TAU * f * pitch * t) + 0.42 * Math.sin(TAU * f * 2 * pitch * t + 1) + 0.75 * Math.sin(TAU * f * 3 * pitch * t + 2)) * buzz * Math.min(1, u * 9) * Math.pow(1 - u, 0.7)
      }
      spread(out, x, from + ((c + between(r, -0.06, 0.06)) * n) / calls, 0.1 + 0.9 * near, pan)
    }
  }
  return levelled(rate, out)
}

/** Upland chorus frogs, the first voices of the year: a thumbnail drawn along the teeth of a comb, over and over. */
export function combs(rate: number): Clip {
  const n = loopSize(11, rate)
  const out = [new Float32Array(n), new Float32Array(n)]
  const r = rng(341)
  const tooth = new Float32Array(Math.round(0.017 * rate))
  for (let k = 0; k < 17; k++) {
    const near = Math.pow(r(), 1.6)
    const f = between(r, 2250, 2700)
    const pan = between(r, -1, 1)
    const calls = Math.round((n / rate) * between(r, 0.5, 0.75))
    const from = r() * n
    const gap = between(r, 0.034, 0.044) * rate
    for (let c = 0; c < calls; c++) {
      if (r() < 0.12) continue
      const teeth = 15 + Math.floor(r() * 7)
      const at = from + ((c + between(r, -0.07, 0.07)) * n) / calls
      for (let q = 0; q < teeth; q++) {
        // Every tooth is a little higher and a little louder than the one before.
        const u = q / teeth
        const w = (TAU * f * (1 + 0.28 * u)) / rate
        for (let i = 0; i < tooth.length; i++) tooth[i] = Math.sin(w * i) * Math.exp(-i / (0.0042 * rate)) * (1 - Math.exp(-i / (0.0008 * rate))) * (0.3 + 0.7 * u)
        spread(out, tooth, at + q * gap, 0.08 + 0.92 * near, pan)
      }
    }
  }
  return levelled(rate, out)
}

/** Fowler's toads on the wet sand, the voice met most often on a warm night around Memphis: a nasal bleat of about two seconds. */
export function toads(rate: number): Clip {
  const n = loopSize(11, rate)
  const out = [new Float32Array(n), new Float32Array(n)]
  const r = rng(371)
  const singers = 7
  for (let k = 0; k < singers; k++) {
    const near = Math.pow(r(), 1.7)
    const f = between(r, 1850, 2150)
    const beat = between(r, 118, 152)
    const pan = between(r, -1, 1)
    const calls = k % 3 ? 1 : 2
    for (let c = 0; c < calls; c++) {
      const length = between(r, 1.3, 2.5)
      const x = new Float32Array(Math.round(length * rate))
      let phase = 0
      let pulse = 0
      for (let i = 0; i < x.length; i++) {
        const t = i / rate
        // The pitch climbs into the note and sags again before the breath is gone.
        const bend = 0.93 + 0.07 * Math.min(1, t / 0.25) - 0.035 * (t / length)
        phase += (TAU * f * bend) / rate
        pulse += (beat * bend) / rate
        const q = pulse % 1
        x[i] = (Math.sin(phase) + 0.2 * Math.sin(2 * phase + 0.6)) * Math.exp(-3.4 * q) * (1 - Math.exp(-20 * q)) * Math.min(1, t / 0.14) * Math.min(1, (length - t) / 0.1)
      }
      spread(out, x, ((k + 0.8 * r()) / singers + c * between(r, 0.42, 0.58)) * n, 0.1 + 0.9 * near, pan)
    }
  }
  return levelled(rate, out)
}

/** Cricket frogs at the edge of a pond: two pebbles clicked together, slowly, then faster and faster, then a rest. */
export function pebbles(rate: number): Clip {
  const n = loopSize(11, rate)
  const out = [new Float32Array(n), new Float32Array(n)]
  const r = rng(381)
  const singers = 14
  for (let k = 0; k < singers; k++) {
    const near = Math.pow(r(), 1.9)
    const w = (TAU * between(r, 3560, 3820)) / rate
    const pan = between(r, -1, 1)
    const clicks = 16 + Math.floor(r() * 14)
    let at = ((k + r()) / singers) * n
    for (let c = 0; c < clicks; c++) {
      const u = c / clicks
      // Toward the end every click is two or three in one.
      const grains = 1 + Math.round(2.4 * u)
      const x = new Float32Array(Math.round((grains * 0.011 + 0.018) * rate))
      for (let g = 0; g < grains; g++) {
        const s = Math.round(g * 0.011 * rate)
        for (let i = 0; s + i < x.length; i++) x[s + i]! += (Math.sin(w * i) + 0.3 * Math.sin(0.62 * w * i)) * Math.exp(-i / (0.0032 * rate)) * (1 - Math.exp(-i / (0.0005 * rate)))
      }
      spread(out, edges(x, rate, 0.0002, 0.004), at, (0.08 + 0.92 * near) * (0.55 + 0.45 * Math.sin(Math.PI * Math.sqrt(u))), pan)
      at += (0.46 - 0.25 * u) * between(r, 0.94, 1.06) * rate
    }
  }
  return levelled(rate, out)
}

/** Dog-day cicadas on a hot afternoon. Each one swells, saws for some seconds and runs down, and there is always another. */
export function cicadas(rate: number): Clip {
  const n = loopSize(11, rate)
  const out = [new Float32Array(n), new Float32Array(n)]
  const r = rng(351)
  const singers = 10
  for (let k = 0; k < singers; k++) {
    const near = Math.pow(r(), 1.8)
    const pan = between(r, -1, 1)
    const f = between(r, 4300, 6100)
    const ring = Biquad.band(rate, f, 5)
    const edge = Biquad.band(rate, f * 1.33, 7)
    const buzz = between(r, 160, 225)
    // Half of them turn the sound round and round, like a scissor grinder at his wheel; the others hold it.
    const turns = k % 2 ? between(r, 1.4, 2) : 0
    const x = new Float32Array(Math.round(between(r, 6, 9.5) * rate))
    let phase = 0
    for (let i = 0; i < x.length; i++) {
      const u = i / x.length
      const turn = turns ? 0.5 - 0.5 * Math.cos((TAU * turns * i) / rate) : 1
      phase += (buzz * (0.92 + 0.08 * turn)) / rate
      const beat = Math.max(0, Math.sin(TAU * phase))
      const e = (r() - 0.5) * (0.18 + beat * beat * beat)
      const swell = Math.min(1, u / 0.32) * Math.min(1, (1 - u) / 0.14)
      x[i] = (ring.step(e) + 0.5 * edge.step(e)) * swell * swell * (0.16 + 0.84 * turn)
    }
    // One begins as another ends: left to chance the whole wood would pant.
    spread(out, x, ((((k * 3) % singers) + 0.7 * r()) / singers) * n, 0.16 + 0.84 * near, pan)
  }
  return levelled(rate, out)
}

/** Snow geese going over in the dark: a long line of thin, high voices, none of them ever quiet for long. */
export function geese(rate: number, seed: number): Clip {
  const r = rng(seed * 7 + 361)
  const x = new Float32Array(17 * rate)
  const birds = Array.from({ length: 34 }, () => ({ f: between(r, 500, 780), gain: 0.25 + 0.75 * r() * r(), at: r() }))
  for (let t = 0.2; t < 16.4; t += between(r, 0.02, 0.2)) {
    // The line passes over from end to end, so the birds that are heard change on the way.
    const from = birds[Math.floor(Math.min(0.999, Math.max(0, t / 17 + between(r, -0.3, 0.3))) * birds.length)]!
    const length = between(r, 0.1, 0.19)
    const s = Math.round(t * rate)
    const n = Math.round(length * rate)
    const g = from.gain * between(r, 0.6, 1) * Math.pow(Math.sin((Math.PI * t) / 17), 1.4)
    const top = between(r, 0.18, 0.34)
    let phase = r()
    for (let i = 0; i < n && s + i < x.length; i++) {
      const u = i / n
      phase += (from.f * (0.84 + top * Math.sin(Math.PI * Math.pow(u, 0.65)))) / rate
      const p = TAU * phase
      const v = 0.45 * Math.sin(p) + Math.sin(2 * p + 0.4) + 0.75 * Math.sin(3 * p + 1.1) + 0.4 * Math.sin(4 * p + 2) + 0.16 * Math.sin(5 * p)
      x[s + i]! += v * g * Math.min(1, (u * length) / 0.014) * Math.min(1, ((1 - u) * length) / 0.05)
    }
  }
  return struck(rate, [edges(x, rate, 0.4, 0.8)])
}

/** Spring peepers: a thousand sleigh bells in a wet field in March. */
export function peepers(rate: number): Clip {
  const n = loopSize(11, rate)
  const out = [new Float32Array(n), new Float32Array(n)]
  const r = rng(331)
  for (let k = 0; k < 26; k++) {
    const near = Math.pow(r(), 2.4)
    const f = between(r, 2750, 3150)
    const pan = between(r, -1, 1)
    const calls = Math.round((n / rate) * between(r, 0.85, 1.25))
    const from = r() * n
    for (let c = 0; c < calls; c++) {
      const length = Math.round(between(r, 0.11, 0.17) * rate)
      const x = new Float32Array(length)
      let phase = 0
      for (let i = 0; i < length; i++) {
        const u = i / length
        phase += (TAU * f * (0.97 + 0.06 * u)) / rate
        x[i] = Math.sin(phase) * Math.sin(Math.PI * Math.pow(u, 0.7))
      }
      spread(out, x, from + ((c + between(r, -0.05, 0.05)) * n) / calls, 0.08 + 0.92 * near, pan)
    }
  }
  return levelled(rate, out)
}

export type Bird = 'sparrow' | 'wren' | 'cardinal' | 'robin' | 'mockingbird' | 'owl' | 'duck'

type Slur = readonly [at: number, length: number, from: number, to: number, bow?: number]

/** Draws whistled notes, each gliding between two pitches in hertz. */
function whistle(rate: number, notes: readonly Slur[], overtone: number): Float32Array {
  const end = Math.max(...notes.map(([at, length]) => at + length))
  const x = new Float32Array(Math.round((end + 0.1) * rate))
  for (const [at, length, from, to, bow = 0] of notes) {
    const s = Math.round(at * rate)
    const n = Math.round(length * rate)
    let phase = 0
    for (let i = 0; i < n; i++) {
      const u = i / n
      const f = from * Math.pow(to / from, u) * (1 + bow * Math.sin(Math.PI * u))
      phase += (TAU * f) / rate
      const env = Math.min(1, (u * length) / 0.012) * Math.min(1, ((1 - u) * length) / 0.03) * (0.75 + 0.25 * Math.sin(Math.PI * u))
      x[s + i]! += (Math.sin(phase) + overtone * Math.sin(2 * phase)) * env
    }
  }
  return x
}

/** Where the bill of a duck rings, open and nearly closed, hertz. */
const BILL = [
  [430, 640],
  [1050, 1480],
  [1700, 2650],
] as const

/** One quack: a hard buzz with many overtones, and a bill that opens on it and shuts again. */
function quack(rate: number, r: Rng, seconds: number, pitch: number): Float32Array {
  const n = Math.round(seconds * rate)
  const x = new Float32Array(n)
  const rough = Biquad.low(rate, 90, 0.7)
  const breath = Biquad.band(rate, 1900, 0.8)
  // The gains of the overtones follow the bill, looked at every three milliseconds.
  const step = Math.round(0.003 * rate)
  const many = Math.floor(6800 / pitch)
  const gains = new Float32Array(many + 1)
  let phase = 0
  for (let i = 0; i < n; i++) {
    const u = i / n
    const open = Math.min(1, u / 0.3) * Math.min(1, (1 - u) / 0.22)
    const f = pitch * (0.9 + 0.13 * Math.min(1, u / 0.2) - 0.14 * u * u)
    if (i % step === 0)
      for (let k = 1; k <= many; k++) {
        const h = k * f
        let g = 0.05 / (1 + h / 2500)
        for (const [shut, wide] of BILL) {
          const at = shut + (wide - shut) * open
          g += 1 / (1 + Math.pow((h - at) / (0.13 * at + 60), 2))
        }
        gains[k] = g * (0.45 + 0.55 * open)
      }
    phase += (TAU * f) / rate
    let v = 0
    // Pulses, not a tone: all overtones start together.
    for (let k = 1; k <= many; k++) v += gains[k]! * Math.cos(k * phase)
    const env = Math.min(1, (u * seconds) / 0.009) * Math.min(1, ((1 - u) * seconds) / 0.02)
    x[i] = (v * (1 + 2.2 * rough.step(gauss(r))) + 0.9 * breath.step(gauss(r))) * env
  }
  return x
}

const SONGS: Record<Bird, (rate: number, r: Rng) => Float32Array> = {
  // A mallard hen. Now and then the loud call, falling and fading from quack to quack; else a few words to herself.
  duck: (rate, r) => {
    const loud = r() < 0.45
    const pitch = between(r, 268, 325)
    const times = loud ? 5 + Math.floor(r() * 3) : 2 + Math.floor(r() * 2)
    const x = new Float32Array(Math.round((times * 0.34 + 0.4) * rate))
    let t = 0
    for (let k = 0; k < times; k++) {
      const long = loud ? 0.23 * Math.pow(0.92, k) : between(r, 0.1, 0.15)
      add(x, quack(rate, r, long, pitch * (loud ? Math.pow(0.982, k) : between(r, 0.9, 1.02))), t * rate, loud ? Math.pow(0.84, k) : between(r, 0.3, 0.5))
      t += loud ? 0.31 - 0.012 * k : between(r, 0.22, 0.34)
    }
    return x
  },
  // White-throated sparrow, a winter visitor: two long whistles and a few shaken ones, thin and slightly sad.
  sparrow: (rate, r) => {
    const f = between(r, 2700, 3200)
    const high = f * between(r, 1.24, 1.28)
    const notes: Slur[] = [
      [0, 0.52, f, f * 1.002],
      [0.62, 0.58, high, high],
    ]
    let t = 1.3
    for (let k = 0; k < 3; k++) {
      for (let j = 0; j < 3; j++) notes.push([t + j * 0.135, 0.11, high * 1.005, high * 0.995])
      t += 0.5
    }
    return whistle(rate, notes, 0.02)
  },
  // Carolina wren: one figure, thrown out three or four times. The only bird here that sings all winter.
  wren: (rate, r) => {
    const f = between(r, 2300, 2900)
    const notes: Slur[] = []
    const times = 3 + Math.floor(r() * 2)
    for (let k = 0; k < times; k++) {
      const t = k * 0.43
      notes.push([t, 0.1, f * 1.55, f * 1.25], [t + 0.125, 0.1, f, f * 1.42], [t + 0.25, 0.13, f * 1.35, f * 0.92])
    }
    return whistle(rate, notes, 0.07)
  },
  cardinal: (rate, r) => {
    const f = between(r, 3300, 4100)
    const notes: Slur[] = []
    const first = 3 + Math.floor(r() * 2)
    for (let k = 0; k < first; k++) notes.push([k * 0.42, 0.34, f, f * 0.52])
    for (let k = 0; k < 6; k++) notes.push([first * 0.42 + 0.05 + k * 0.17, 0.12, f * 0.62, f * 0.9])
    return whistle(rate, notes, 0.05)
  },
  robin: (rate, r) => {
    const notes: Slur[] = []
    let t = 0
    for (let k = 0; k < 6; k++) {
      const f = between(r, 2000, 2900)
      notes.push([t, 0.13, f, f * between(r, 1.12, 1.35), 0.04], [t + 0.15, 0.14, f * 1.28, f * between(r, 0.86, 1.02), -0.03])
      t += between(r, 0.4, 0.56)
    }
    return whistle(rate, notes, 0.08)
  },
  // The state bird, which steals everybody's songs and gives each one three to six turns, sometimes all night.
  mockingbird: (rate, r) => {
    const notes: Slur[] = []
    let t = 0
    for (let phrase = 0; phrase < 3; phrase++) {
      const f = between(r, 1700, 3400)
      const shape = Array.from({ length: 2 + Math.floor(r() * 2) }, () => [between(r, 0.05, 0.13), between(r, 0.75, 1.4), between(r, 0.75, 1.4)] as const)
      const times = 3 + Math.floor(r() * 3)
      for (let k = 0; k < times; k++) {
        for (const [length, a, b] of shape) {
          notes.push([t, length, f * a, f * b])
          t += length + 0.025
        }
        t += 0.07
      }
      t += between(r, 0.15, 0.35)
    }
    return whistle(rate, notes, 0.1)
  },
  // Barred owl in the bottomland woods across the river: "who cooks for you, who cooks for you-all".
  owl: (rate, r) => {
    const f = between(r, 385, 425)
    const notes: Slur[] = []
    for (const [t, last] of [
      [0, false],
      [1.35, true],
    ] as const) {
      notes.push([t, 0.13, f * 0.98, f], [t + 0.22, 0.13, f, f * 1.01], [t + 0.5, 0.17, f * 1.04, f * 1.02], [t + 0.76, last ? 0.32 : 0.28, f * 1.05, f * 0.95])
      if (last) notes.push([t + 1.12, 0.62, f * 0.94, f * 0.62])
    }
    const x = whistle(rate, notes, 0.16)
    const breath = Biquad.band(rate, f * 1.6, 1.2)
    for (let i = 0; i < x.length; i++) x[i]! += breath.step(gauss(r) * Math.abs(x[i]!)) * 0.1
    return x
  },
}

export function bird(rate: number, name: Bird, seed: number): Clip {
  const song = SONGS[name](rate, rng(seed * 17 + name.length))
  // Leaves, trunks and walls smear a song on its way.
  const r = rng(seed + 900)
  const x = new Float32Array(song.length + Math.round(0.5 * rate))
  add(x, song, 0, 1)
  for (let k = 0; k < 14; k++) add(x, song, Math.pow(r(), 1.4) * 0.42 * rate + 0.012 * rate, 0.2 * Math.exp(-k * 0.13) * (r() < 0.5 ? 1 : -1))
  return struck(rate, [edges(x, rate, 0.002, 0.2)])
}
