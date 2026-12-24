import { describe, expect, test } from 'vitest'
import { City } from '../src/city/City'
import { fillMissing } from '../src/city/provisional'
import { fromLocal } from '../src/core/time'
import { Conductor, type Cue } from '../src/sound/conductor'
import { Ears, kindOf } from '../src/sound/ears'
import { chordAt, keyOf, moodOf, tones } from '../src/sound/harmony'
import { LICKS } from '../src/sound/licks'
import { Limiter } from '../src/sound/limiter'
import { airCutoff, heard } from '../src/sound/loudness'
import { cook } from '../src/sound/recipes'
import { compose, type Moment, type Music } from '../src/sound/score'
import { Shore, roughEdge } from '../src/sound/shore'
import { LOOP_LUFS, loudness, midiHz, momentary, peakOf, type Clip } from '../src/sound/synth/core'
import { barAfter, barAt, bpmAt, type Bar } from '../src/sound/tempo'
import { Watch } from '../src/sound/watch'
import type { Followable, World } from '../src/world/World'

const evening = fromLocal(2026, 12, 24, 18)
const quiet: Moment = { hour: 18, stage: 10, rising: 0, tow: 0, train: 0, rails: 0.4, traffic: 0.5, flights: [], outage: 0, crowd: 0.4, newYear: false }

/** Whole choruses from a moment on. */
function choruses(from: number, count: number, m: Partial<Moment>): Music[] {
  let bar = barAt(from)
  while (bar.place !== 0) bar = barAfter(bar)
  return Array.from({ length: count * 12 }, () => {
    const music = compose(bar, { ...quiet, ...m })
    bar = barAfter(bar)
    return music
  })
}
const count = (list: Music[], ...parts: string[]): number => list.reduce((n, m) => n + m.notes.filter((x) => parts.includes(x.part)).length, 0)

describe('bars', () => {
  test('follow each other without gaps through two days, clock changes included', () => {
    for (const from of [fromLocal(2026, 12, 24), fromLocal(2026, 3, 8), fromLocal(2026, 11, 1)]) {
      let bar = barAt(from)
      let gap = 0
      let wrong = 0
      while (bar.start < from + 48 * 3600000) {
        const next = barAfter(bar)
        gap = Math.max(gap, Math.abs(bar.start + bar.length - next.start))
        if (next.place !== (bar.place + 1) % 12 || next.id <= bar.id) wrong++
        bar = next
      }
      expect(gap).toBeLessThan(1)
      expect(wrong).toBe(0)
    }
  })

  test('are slow, and slowest in the small hours', () => {
    for (let h = 0; h < 24; h++) {
      expect(bpmAt(evening + h * 3600000)).toBeGreaterThanOrEqual(56)
      expect(bpmAt(evening + h * 3600000)).toBeLessThanOrEqual(72)
    }
    expect(bpmAt(fromLocal(2026, 12, 24, 3))).toBeLessThan(bpmAt(fromLocal(2026, 12, 24, 17)))
  })
})

describe('the score', () => {
  test('is the same whenever the same bar of the same city is played', () => {
    const bar = barAt(evening)
    const m = { ...quiet, crowd: 0.9, flights: [{ beat: 1, height: 0.5, pan: 0, descending: true, ground: false }] }
    expect(compose(bar, m)).toEqual(compose({ ...bar }, structuredClone(m)))
  })

  test('stays in the bar and in reach of the instruments', () => {
    for (const m of [quiet, { ...quiet, hour: 2, traffic: 0.05, crowd: 0 }, { ...quiet, hour: 23, train: 1, tow: 1, stage: 47, crowd: 1 }, { ...quiet, hour: 6, stage: -12 }])
      for (const x of choruses(evening, 6, m)) {
        for (const n of x.notes) {
          expect(n.beat).toBeGreaterThan(-0.3)
          expect(n.beat).toBeLessThan(4.1)
          expect(n.force).toBeGreaterThan(0)
          expect(n.force).toBeLessThanOrEqual(1.05)
          if (n.part === 'bass') expect(n.midi).toBeGreaterThanOrEqual(26)
          if (n.part === 'bass') expect(n.midi).toBeLessThanOrEqual(55)
          if (n.part === 'vibes') expect(n.midi).toBeGreaterThanOrEqual(53)
          if (n.part === 'vibes') expect(n.midi).toBeLessThanOrEqual(89)
        }
        for (const n of x.phrase?.notes ?? []) {
          expect(Number.isFinite(n.at + n.midi + n.hold)).toBe(true)
          expect(n.string).toBeGreaterThanOrEqual(0)
          expect(n.string).toBeLessThanOrEqual(5)
        }
        // Nobody has more hands than two.
        for (const h of x.organ) expect(h.keys.length).toBeLessThanOrEqual(3)
      }
  })

  test('puts traffic into the cymbals and trains into the snare', () => {
    expect(count(choruses(evening, 4, { traffic: 0.95 }), 'hat', 'shaker')).toBeGreaterThan(1.8 * count(choruses(evening, 4, { traffic: 0.1 }), 'hat', 'shaker'))
    expect(count(choruses(evening, 4, { train: 1 }), 'tap')).toBeGreaterThan(3 * count(choruses(evening, 4, {}), 'tap'))
  })

  test('gives every aircraft one note', () => {
    const flights = [0.4, 1.9, 3.2].map((beat, i) => ({ beat, height: 0.9 - i * 0.3, pan: 0, descending: true, ground: false }))
    const [bar] = choruses(evening, 1, { flights })
    const notes = bar!.notes.filter((n) => n.part === 'vibes')
    expect(notes).toHaveLength(3)
    // Coming down is heard as coming down.
    expect(notes[0]!.midi).toBeGreaterThan(notes[1]!.midi)
    expect(notes[1]!.midi).toBeGreaterThan(notes[2]!.midi)
  })

  test('takes the organ away with the current', () => {
    expect(choruses(evening, 1, {}).some((x) => x.organ.some((h) => h.keys.length > 0))).toBe(true)
    expect(choruses(evening, 1, { outage: 1 }).every((x) => x.organ.every((h) => h.keys.length === 0))).toBe(true)
  })

  test('lets the guitar talk when Beale Street is busy and leaves the small hours alone', () => {
    const phrases = (m: Partial<Moment>): number => choruses(evening, 10, m).filter((x) => x.phrase).length
    expect(phrases({ hour: 23, crowd: 0.95 })).toBeGreaterThan(2 * phrases({ hour: 3, crowd: 0.02 }))
    // Even at its busiest it leaves room: a phrase in fewer than three bars out of four.
    expect(phrases({ hour: 23, crowd: 1 })).toBeLessThan(90)
  })

  test('is tuned by the river', () => {
    expect(keyOf(10)).toBe(28)
    expect(keyOf(-12)).toBe(26)
    expect(keyOf(48)).toBe(31)
    for (const x of choruses(evening, 2, { stage: 35 }).filter((m) => m.bar.place === 0)) expect((x.notes.find((n) => n.part === 'bass')!.midi - x.key) % 12).toBe(0)
  })

  test('lets the bass land on the root of the chord', () => {
    for (const x of choruses(evening, 6, {})) {
      const first = x.notes.find((n) => n.part === 'bass' && n.beat < 0.3)
      if (first) expect(tones(chordAt(x.mood, x.bar.chorus, x.bar.place, 0)).map((t) => t % 12)).toContain((((first.midi - x.key) % 12) + 12) % 12)
    }
  })

  test('knows what time it is', () => {
    const at = (hour: number): Set<string> => new Set(Array.from({ length: 40 }, (_, i) => moodOf(hour, i)))
    expect([...at(20)]).toEqual(['dominant'])
    expect([...at(3)]).toEqual(['minor'])
    expect([...at(6)]).toEqual(['dawn'])
    expect(new Set(LICKS.map((l) => l.name)).size).toBe(LICKS.length)
  })
})

describe('the conductor', () => {
  /** Runs an hour's worth of ticks and collects the bars it hands out. */
  function run(seconds: number, clock: (t: number) => number, tied: (t: number) => boolean, jitter = 0): Cue[] {
    const c = new Conductor()
    const cues: Cue[] = []
    for (let t = 0, k = 0; t < seconds; t += 0.05, k++) {
      const ms = clock(t) + Math.sin(k * 2.7) * jitter
      for (let q = c.next(t, t + 3, ms, tied(t)); q; q = c.next(t, t + 3, ms, tied(t))) cues.push(q)
    }
    return cues
  }

  test('keeps the bars on the clock of the city', () => {
    const cues = run(120, (t) => evening + t * 1000, () => true, 12)
    expect(cues.length).toBeGreaterThan(30)
    for (const q of cues.slice(1)) expect(Math.abs(evening + q.at * 1000 - q.bar.start)).toBeLessThan(80)
    for (let i = 1; i < cues.length; i++) expect(Math.abs(cues[i]!.at - cues[i - 1]!.at - cues[i - 1]!.length)).toBeLessThan(0.051)
  })

  test('plays on in time when the clock stands still, races or is pulled about', () => {
    for (const clock of [() => evening, (t: number) => evening + t * 3.6e6, (t: number) => evening + Math.sin(t) * 4e7]) {
      const cues = run(60, clock, () => false)
      for (let i = 1; i < cues.length; i++) {
        expect(cues[i]!.at).toBeCloseTo(cues[i - 1]!.at + cues[i - 1]!.length, 6)
        expect(cues[i]!.bar.place).toBe((cues[i - 1]!.bar.place + 1) % 12)
      }
    }
  })

  test('finds its way back to the clock after a jump, without two bars at once', () => {
    const clock = (t: number): number => evening + t * 1000 + (t > 30 ? 5321000 : 0)
    const cues = run(90, clock, (t) => t < 30 || t > 33)
    for (let i = 1; i < cues.length; i++) expect(cues[i]!.at - cues[i - 1]!.at).toBeGreaterThan(cues[i - 1]!.length - 0.75)
    for (const q of cues.slice(-8)) expect(Math.abs(clock(q.at) - q.bar.start)).toBeLessThan(80)
  })

  test('goes on with its song after a stall when the clock is not its own', () => {
    const c = new Conductor()
    const first = c.next(0, 3, evening, false)!
    const second = c.next(20, 23, evening, false)!
    expect(second.bar.place).toBe((first.bar.place + 1) % 12)
    expect(second.at).toBe(20)
  })

  test('starts afresh when nobody listened for a while', () => {
    const c = new Conductor()
    c.next(0, 3, evening, true)
    const q = c.next(600, 603, evening + 600000, true)!
    expect(Math.abs(q.at - 600)).toBeLessThan(5)
  })
})

describe('watching the clock', () => {
  const run = (pace: (t: number) => number, seconds: number, w = new Watch(), start = 0): Watch => {
    let ms = evening
    for (let t = start; t < start + seconds; t += 0.05) {
      ms += pace(t) * 50
      w.look(t, ms)
    }
    return w
  }

  test('normal speed ties the band to the city, uneven frames or not', () => {
    const w = run((t) => 1 + 0.3 * Math.sin(t * 40), 4)
    expect(w.tied).toBe(true)
    expect(w.drag).toBeLessThan(0.05)
  })

  test('a pause and a fast clock let it go, without pulling the tape for long', () => {
    expect(run(() => 0, 4).tied).toBe(false)
    const fast = run(() => 60, 5)
    expect(fast.tied).toBe(false)
    expect(fast.drag).toBeLessThan(0.05)
  })

  test('the fastest setting is not taken for a hand on the slider, however uneven the frames', () => {
    expect(run((t) => 3600 * (1 + 0.35 * Math.sin(t * 60)), 5).drag).toBeLessThan(0.25)
  })

  test('a hand on the tape is felt for as long as it pulls, and let go of soon after', () => {
    const w = run((t) => 9000 * Math.sin(t * 5), 3)
    expect(w.drag).toBeGreaterThan(0.5)
    expect(run(() => 40000, 3).drag).toBeGreaterThan(0.9)
    let ms = evening
    for (let t = 3; t < 6; t += 0.05) w.look(t, (ms += 50))
    expect(w.drag).toBeLessThan(0.05)
    expect(w.tied).toBe(true)
  })
})

describe('listening to the city', () => {
  const city = new City()
  fillMissing(city)
  const world = (list: Followable[]): World => ({ ctx: { city }, followables: () => list }) as unknown as World
  const thing = (f: Partial<Followable>): Followable => ({ id: 'x', channel: 'runway', title: '', detail: '', basis: 'simulated', length: 50, pose: () => null, ...f })
  const bar: Bar = barAt(evening)

  test('knows a tow from a trolley', () => {
    expect(kindOf(thing({ channel: 'river', title: 'Towboat with 15 barges' }))).toBe('tow')
    expect(kindOf(thing({ channel: 'river', title: 'Excursion riverboat' }))).toBe('riverboat')
    expect(kindOf(thing({ channel: 'rail', title: 'Main Street trolley', length: 14 }))).toBe('trolley')
    expect(kindOf(thing({ channel: 'rail', title: 'Freight train', length: 1900 }))).toBe('train')
    expect(kindOf(thing({ channel: 'road', title: 'Truck' }))).toBe('truck')
    expect(kindOf(thing({ channel: 'power' }))).toBe(null)
  })

  test('hears an aircraft come down step by step and touch the ground', () => {
    const height = (ms: number): number => 48 + Math.max(0, 600 - ((ms - evening) / 1000) * 4)
    const jet = thing({ pose: (ms) => ({ x: 7000, y: height(ms), z: 9000, heading: 3, speed: 70 }) })
    const ears = new Ears(world([jet]))
    let notes = 0
    let ground = 0
    let b = barAt(evening)
    while (b.start < evening + 200000) {
      const f = ears.moment(b, b.start, b.length).flights
      notes += f.length
      ground += f.filter((x) => x.ground).length
      b = barAfter(b)
    }
    expect(ground).toBe(1)
    expect(notes).toBeGreaterThanOrEqual(3)
    expect(notes).toBeLessThanOrEqual(5)
  })

  test('hears a train on the old bridges and not one across town', () => {
    const at = (x: number, z: number): number => new Ears(world([thing({ channel: 'rail', title: 'Freight train', length: 1500, pose: () => ({ x, y: 30, z, heading: 0, speed: 0 }) })])).moment(bar, evening, 3000).train
    expect(at(-1540, 1800)).toBeGreaterThan(0.95)
    expect(at(6000, 1800)).toBe(0)
  })

  test('manages without anybody to listen to', () => {
    const m = new Ears(world([])).moment(bar, evening, 3400)
    expect(m.traffic).toBeGreaterThan(0.3)
    expect(Object.values(m).every((v) => typeof v !== 'number' || Number.isFinite(v))).toBe(true)
  })
})

describe('levels', () => {
  test('louder in the street is louder in the headphones, and never too loud', () => {
    for (let l = 0; l < 130; l++) expect(heard(l + 1)).toBeGreaterThanOrEqual(heard(l))
    expect(heard(5)).toBe(0)
    expect(heard(140)).toBeLessThan(3)
    expect(airCutoff(5000)).toBeLessThan(airCutoff(300))
  })

  test('knows land from water', () => {
    expect(new Shore().ready).toBe(false)
    expect(roughEdge(-450, 300).distance).toBeLessThan(0)
    expect(roughEdge(900, 0).distance).toBeGreaterThan(500)
  })

  test('nothing gets past the limiter, and quiet music passes untouched', () => {
    const rate = 48000
    const n = rate * 1.5
    const loud = [0, 1].map((c) => Float32Array.from({ length: n }, (_, i) => (i > 20000 && i < 30000 ? 3 : 0.3) * Math.sin(i * (0.21 + c * 0.013)) + (i === 25000 ? 5 : 0)))
    const out = [new Float32Array(n), new Float32Array(n)]
    const l = new Limiter(rate)
    for (let i = 0; i < n; i += 128) l.process(loud.map((c) => c.subarray(i, i + 128)), out.map((c) => c.subarray(i, i + 128)))
    expect(peakOf(out)).toBeLessThanOrEqual(0.8701)
    expect(peakOf(out)).toBeGreaterThan(0.8)
    for (let i = 2000; i < 19000; i += 97) expect(out[0]![i]).toBeCloseTo(loud[0]![i - l.latency]!, 4)
    // It lets go again.
    for (let i = 65000; i < n; i += 97) expect(Math.abs(out[0]![i]! - loud[0]![i - l.latency]!)).toBeLessThan(0.002)
  })
})

describe('the workshop', { timeout: 30000 }, () => {
  const finite = (c: Clip): boolean => c.channels.every((x) => x.every(Number.isFinite))

  test('makes loops that close without a seam and are equally loud', () => {
    for (const name of ['wash', 'wind', 'mains', 'tyres', 'streetcar'] as const) {
      const c = cook('loop', { name }, 48000)
      expect(finite(c)).toBe(true)
      expect(Math.abs(loudness(c.channels, c.rate) - LOOP_LUFS)).toBeLessThan(0.6)
      for (const x of c.channels) {
        let step = 0
        for (let i = 1; i < x.length; i++) step = Math.max(step, Math.abs(x[i]! - x[i - 1]!))
        expect(Math.abs(x[0]! - x[x.length - 1]!)).toBeLessThanOrEqual(step * 1.05)
      }
    }
  })

  test('makes the same sound twice, and no sound that would upset a loudspeaker', () => {
    const a = cook('engine', { name: 'tow' }, 48000)
    expect(cook('engine', { name: 'tow' }, 48000).channels[0]).toEqual(a.channels[0])
    for (const c of [a, cook('clack', { seed: 1 }, 48000), cook('gong', { seed: 0 }, 48000), cook('bird', { name: 'wren', seed: 1 }, 48000), cook('tap', { seed: 2 }, 48000), cook('hat', { seed: 1, open: 0 }, 48000)]) {
      expect(finite(c)).toBe(true)
      let sum = 0
      for (const v of c.channels[0]!) sum += v
      expect(Math.abs(sum / c.channels[0]!.length)).toBeLessThan(0.006)
    }
    expect(Math.abs(momentary(cook('gong', { seed: 0 }, 48000).channels, 24000) - LOOP_LUFS)).toBeLessThan(0.5)
  })

  /** Cents off a pitch, from how far its phase drifts in thirty milliseconds. Right for errors below sixteen hertz. */
  function off(x: Float32Array, rate: number, near: number): number {
    const w = Math.round(rate * 0.4)
    const phase = (from: number): number => {
      let re = 0
      let im = 0
      for (let i = 0; i < w; i++) {
        const v = x[from + i]! * (0.5 - 0.5 * Math.cos((2 * Math.PI * i) / w))
        const a = (2 * Math.PI * near * (from + i)) / rate
        re += v * Math.cos(a)
        im -= v * Math.sin(a)
      }
      return Math.atan2(im, re)
    }
    const from = Math.round(rate * 0.25)
    const step = Math.round(rate * 0.03)
    const d = phase(from + step) - phase(from)
    const hz = (Math.atan2(Math.sin(d), Math.cos(d)) / (2 * Math.PI)) * (rate / step)
    return 1200 * Math.log2((near + hz) / near)
  }

  test('measures pitch correctly', () => {
    for (const cents of [-20, 0, 7]) {
      const f = 196 * Math.pow(2, cents / 1200)
      const x = Float32Array.from({ length: 48000 }, (_, i) => Math.sin((2 * Math.PI * f * i) / 48000))
      expect(off(x, 48000, 196)).toBeCloseTo(cents, 0)
    }
  })

  test('keeps guitar and bass in tune', () => {
    for (const [string, midi] of [
      [0, 40],
      [2, 55],
      [5, 71],
    ] as const) {
      const c = cook('guitar', { notes: [{ at: 0, midi, string, force: 0.6, hold: 0.9 }], seconds: 1.2, seed: 1, tone: { amp: 1, tremolo: 0, tremoloRate: 5 } }, 48000)
      expect(Math.abs(off(c.channels[0]!, c.rate, midiHz(midi)))).toBeLessThanOrEqual(5)
    }
    const b = cook('bass', { midi: 28, force: 0.6 }, 48000)
    expect(Math.abs(off(b.channels[0]!, b.rate, midiHz(28)))).toBeLessThanOrEqual(8)
  })
})
