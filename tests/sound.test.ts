import { readFileSync } from 'node:fs'
import { describe, expect, test, vi } from 'vitest'
import { City } from '../src/city/City'
import { colossus1 } from '../src/city/power'
import { powerChannel } from '../src/city/powerChannel'
import { fillMissing } from '../src/city/provisional'
import { CROSSINGS, blows, closings } from '../src/city/rail'
import { railChannel } from '../src/city/railChannel'
import { roadChannel } from '../src/city/road'
import { flocksAt, passages } from '../src/city/nature'
import { density, rhythmChannel } from '../src/city/people'
import { trolleyAt, trolleys } from '../src/city/trolley'
import { fromLocal } from '../src/core/time'
import { Conductor, type Cue } from '../src/sound/conductor'
import { nextCrossing, ringing } from '../src/sound/crossings'
import { Commuters, type Strips } from '../src/sound/commuters'
import { Drivers, type Minutes, type Roads } from '../src/sound/drivers'
import { Ears, kindOf } from '../src/sound/ears'
import { chordAt, keyOf, moodOf, tones } from '../src/sound/harmony'
import { LICKS } from '../src/sound/licks'
import { Limiter } from '../src/sound/limiter'
import { bearing, type Here } from '../src/sound/listener'
import { Masking, SPEED_OF_SOUND, airCutoff, fall, heard } from '../src/sound/loudness'
import { cook } from '../src/sound/recipes'
import { DEFAULT_LEVERS } from '../src/city/levers'
import { BEALE, toSegment, type Point } from '../src/sound/places'
import { SHOES } from '../src/sound/synth/steps'
import { footfalls, type Footfall } from '../src/sound/walkers'
import { ACT, ACTS, LOOK, POINT, POINTS, blankWindow } from '../src/workers/people.window'
import { comeIn, compose, joinIn, type Moment, type Music } from '../src/sound/score'
import { Shore, roughEdge } from '../src/sound/shore'
import { bikeNight, playing } from '../src/sound/stages'
import { LOOP_LUFS, loudness, midiHz, momentary, peakOf, type Clip } from '../src/sound/synth/core'
import { barAfter, barAt, bpmAt, type Bar } from '../src/sound/tempo'
import { trace } from '../src/sound/voices/mover'
import { drawbars } from '../src/sound/voices/organ'
import { wakeAt } from '../src/sound/voices/river'
import { engineRoom } from '../src/sound/voices/tow'
import { footing, shift } from '../src/sound/voices/wheels'
import { leaving } from '../src/sound/voices/trolley'
import { rejoice } from '../src/sound/voices/beale'
import { portDin, sources } from '../src/sound/voices/port'
import { RINK, aloft, applause, cheering, gatherings, murmur, skating } from '../src/sound/voices/evenings'
import { talking } from '../src/sound/voices/flocks'
import { splash } from '../src/sound/voices/fountains'
import { quacking, sinceTest, sirensAround, spin, strokes } from '../src/sound/voices/hours'
import { fromHere } from '../src/sound/voices/weather'
import { singing } from '../src/sound/voices/wildlife'
import { din } from '../src/sound/voices/works'
import { callFor, callTimes } from '../src/sound/synth/iron'
import { answerOf } from '../src/sound/synth/rooms'
import { Track } from '../src/sound/track'
import { Watch } from '../src/sound/watch'
import { Sound } from '../src/sound/Sound'
import { TRIP, WINDOW } from '../src/workers/traffic.core'
import type { Course } from '../src/workers/traffic.streets'
import { CELL, CELLS } from '../src/workers/traffic.wide'
import { MODEL } from '../src/world/traffic/fleet'
import { NODE } from '../src/world/traffic/glide'
import type { SitesFile } from '../src/world/industry/sites'
import type { Followable, World } from '../src/world/World'

// Whole choruses and minutes of sound are made here; a busy machine needs time for them.
vi.setConfig({ testTimeout: 30000 })

const evening = fromLocal(2026, 12, 24, 18)
const quiet: Moment = { hour: 18, stage: 10, rising: 0, tow: 0, train: 0, rails: 0.4, traffic: 0.5, flights: [], outage: 0, crowd: 0.4, newYear: false, lead: false }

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

  test('tells the hours apart by what the real channels of the city say', () => {
    const city = new City()
    for (const c of [rhythmChannel(city), railChannel([]), roadChannel(city), powerChannel(city.levers)]) city.add(c)
    const ears = new Ears({ ctx: { city }, followables: () => [], get: (name: string) => (name === 'air' ? {} : undefined) } as unknown as World)
    const played = (from: number): Music[] => {
      const out: Music[] = []
      for (let bar = barAt(from); out.length < 48; bar = barAfter(bar)) out.push(compose(bar, ears.moment(bar, bar.start, bar.length)))
      return out
    }
    const rush = played(fromLocal(2026, 10, 15, 17))
    const night = played(fromLocal(2026, 10, 15, 3))
    const saturday = played(fromLocal(2026, 10, 17, 22, 30))
    const phrases = (list: Music[]): number => list.filter((x) => x.phrase).length
    // Rush hour has every cymbal going, the small hours have none.
    expect(count(rush, 'shaker')).toBeGreaterThan(300)
    expect(count(rush, 'hat')).toBeGreaterThan(300)
    expect(count(night, 'shaker')).toBe(0)
    expect(count(night, 'hat')).toBeLessThan(20)
    // Beale Street on a Saturday gives the guitar three times as much to say as a Thursday before dawn.
    expect(phrases(saturday)).toBeGreaterThan(3 * phrases(night))
    // The organ hums on a mild night and has its full voice in the heat.
    const load = (...at: Parameters<typeof fromLocal>): number => city.channels.get('power')!.activity(fromLocal(...at))
    expect(drawbars(load(2026, 4, 15, 3))[0]).toBeLessThan(0.4)
    expect(drawbars(load(2026, 12, 25, 18))[0]).toBeGreaterThan(0.5)
    expect(drawbars(load(2026, 7, 22, 16))[1]).toBeGreaterThan(0.95)
  })

  test('never leaves a guitar that plays alone silent for long, or asks it for two things at once', () => {
    for (const hour of [3, 6, 20, 0]) {
      const list = choruses(evening, 6, { hour, crowd: 0.02, lead: true, newYear: hour === 0 })
      const strokes: { at: number; end: number; name: string }[] = []
      list.forEach((x, i) => {
        for (const n of x.phrase?.notes ?? []) {
          expect(n.midi).toBeGreaterThanOrEqual(37)
          const at = i * 4 + x.phrase!.beat + n.at / x.beat
          strokes.push({ at, end: at + n.hold / x.beat, name: `${i} ${x.phrase!.name}` })
        }
      })
      strokes.sort((a, b) => a.at - b.at)
      let gap = 0
      let end = 0
      for (const s of strokes) {
        gap = Math.max(gap, s.at - end)
        end = Math.max(end, s.end)
      }
      expect(gap).toBeLessThan(4.5)
      // A thumb pattern never sounds while a phrase is still being played.
      const phrases = new Map<string, number>()
      for (const s of strokes) if (!s.name.endsWith('thumb')) phrases.set(s.name, s.at)
      for (const [name, last] of phrases) {
        const first = strokes.find((s) => s.name === name)!.at
        expect(strokes.filter((s) => s.name.endsWith('thumb') && s.at > first && s.at < last + 0.2)).toEqual([])
      }
    }
  })

  test('never rests a finger on a note that grates against the chord', () => {
    const wrong = new Set<string>()
    let looked = 0
    for (const m of [{ hour: 20, crowd: 0.9 }, { hour: 20, crowd: 0.3 }, { hour: 3, crowd: 0.7 }, { hour: 3, crowd: 0.05 }, { hour: 6, crowd: 0.4 }, { hour: 6, crowd: 0.05 }, { hour: 0, crowd: 1, newYear: true }])
      for (const x of choruses(evening, 80, m))
        for (const n of x.phrase?.notes ?? []) {
          const from = x.phrase!.beat + n.at / x.beat
          const to = from + n.hold / x.beat
          // Where the note settles once it has been pushed. The blue third is neither major nor minor, and right over both.
          const rest = n.midi - x.key + (n.bend?.findLast(([t]) => t < n.hold * 0.7)?.[1] ?? 0)
          if (Math.abs(rest - Math.round(rest)) > 0.3) continue
          for (let half = 2 * Math.floor(from / 2); half < to; half += 2) {
            if (Math.min(to, half + 2) - Math.max(from, half) < 0.95) continue
            const c = chordAt(x.mood, x.bar.chorus, x.bar.place + Math.floor(Math.max(0, half) / 4), Math.max(0, half) % 4)
            const over = (((Math.round(rest) - c.root) % 12) + 12) % 12
            looked++
            // The ninth over a minor chord and the raised ninth over the fifth are meant to rub.
            if ((over === 2 && c.quality === 'minor') || (over === 3 && c.root === 7)) continue
            for (const h of c.hands) if ([1, 11].includes((((Math.round(rest) - h) % 12) + 12) % 12)) wrong.add(`${x.phrase!.name}: ${over} over ${c.root} ${c.quality} in bar ${x.bar.place + 1}`)
          }
        }
    expect(looked).toBeGreaterThan(500)
    expect([...wrong]).toEqual([])
  })

  test('lets a latecomer in on a beat, with every note where it would have been', () => {
    const x = choruses(evening, 3, { crowd: 0.02, lead: true }).find((m) => m.phrase?.name === 'thumb' && m.phrase.notes[0]!.at < 0.2)!
    const late = comeIn(x.phrase!, x.beat, 1.4)!
    const when = (p: typeof late): number[] => p.notes.map((n) => p.beat + n.at / x.beat)
    expect(Number.isInteger(late.beat)).toBe(true)
    expect(late.notes[0]!.at).toBeGreaterThanOrEqual(-0.02)
    const all = when(x.phrase!)
    for (const t of when(late)) {
      expect(t).toBeGreaterThanOrEqual(1.4)
      expect(all.some((a) => Math.abs(a - t) < 1e-6)).toBe(true)
    }
    expect(comeIn(x.phrase!, x.beat, 9)).toBe(null)
  })

  test('a guitar left alone in the middle of a bar joins in at once', () => {
    for (const hour of [3, 18, 22])
      for (const { bar } of choruses(evening, 5, { hour, crowd: 0.3, lead: true }))
        for (const from of [0, 0.7, 1.4, 2.2, 3]) {
          const { phrase, beat, notes, organ } = joinIn(bar, { ...quiet, hour, crowd: 0.3, lead: true }, from)!
          const first = phrase!.beat + phrase!.notes[0]!.at / beat
          expect(first).toBeGreaterThanOrEqual(from)
          expect(first).toBeLessThan(from + 2.1)
          // Everybody else has his part already.
          expect(notes.length + organ.length).toBe(0)
        }
    // With less than a beat to go he waits for the next downbeat, unless a phrase runs on over the bar line.
    for (const { bar, beat } of choruses(evening, 2, { lead: true })) {
      const last = joinIn(bar, { ...quiet, lead: true }, 5)?.phrase
      if (last) expect(last.beat + last.notes[0]!.at / beat).toBeGreaterThanOrEqual(5)
    }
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

  test('has the guitar speak and answer itself when the band drops out', () => {
    const list = choruses(evening + 4 * 3600e3, 60, { hour: 22, crowd: 0.8 })
    let seen = 0
    for (let c = 0; c < list.length; c += 12) {
      const [first, , third] = list.slice(c, c + 3)
      // The band holds one short chord on the downbeat and lets go.
      if (!first!.organ.some((h) => h.beat === 0.5 && !h.keys.length)) continue
      seen++
      expect(first!.phrase).not.toBe(null)
      expect(third!.phrase).not.toBe(null)
    }
    expect(seen).toBeGreaterThan(3)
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

  test('hands out the same bar again when asked to', () => {
    for (const tied of [true, false]) {
      const c = new Conductor()
      c.next(0, 3, evening, tied)
      const second = c.next(1, 5, evening + 1000, tied)!
      c.undo()
      const again = c.next(1.2, 5.2, evening + 1200, tied)!
      expect(again.bar.id).toBe(second.bar.id)
      expect(again.at).toBeCloseTo(second.at, 1)
    }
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

/** A system may answer every question with one and the same object, so everything here does. */
const reusing = (pose: Followable['pose']): Followable['pose'] => {
  const out = { x: 0, y: 0, z: 0, heading: 0, speed: 0 }
  return (ms) => {
    const p = pose(ms)
    return p && Object.assign(out, p)
  }
}

describe('listening to the city', () => {
  const city = new City()
  fillMissing(city)
  const world = (list: Followable[]): World => ({ ctx: { city }, get: () => undefined, followables: () => list }) as unknown as World
  const thing = (f: Partial<Followable>): Followable => ({ id: 'x', channel: 'runway', title: '', detail: '', basis: 'simulated', length: 50, ...f, pose: reusing(f.pose ?? (() => null)) })
  const bar: Bar = barAt(evening)

  test('finds whoever drives past, and stays with them from one stretch of the simulation to the next', () => {
    // One straight road to the east, three kilometres long, with a point every ten metres.
    const n = 301
    const course = {
      lanes: 1,
      first: Int32Array.of(0, n),
      step: Float32Array.of(10),
      length: Float32Array.of(3000),
      points: Float32Array.from({ length: n * 3 }, (_, i) => (i % 3 ? 0 : (i / 3) * 10)),
      turn: Uint8Array.of(0),
      street: Int32Array.of(0),
      segFirst: Int32Array.of(0, 1),
      segPiece: Int32Array.of(0),
      segFrom: Float32Array.of(0),
      segAt: Float32Array.of(0),
      segTo: Float32Array.of(3000),
      routeLength: Float32Array.of(3000),
    } as Course
    const index = Math.floor(evening / 1000 / WINDOW)
    const seam = (index + 1) * WINDOW
    type Trip = { id: number; model: number; trailer?: number; flags?: number; at: (seconds: number) => number }
    const stretch = (i: number, trips: Trip[]): Minutes => {
      const long = WINDOW + 4
      const from = i * WINDOW - 1
      return {
        from,
        count: trips.length,
        id: Uint32Array.from(trips, (t) => t.id),
        route: new Int32Array(trips.length),
        model: Uint8Array.from(trips, (t) => t.model),
        trailer: Uint8Array.from(trips, (t) => t.trailer ?? 0),
        begin: new Int16Array(trips.length),
        first: Int32Array.from({ length: trips.length + 1 }, (_, k) => k * long),
        metres: Float32Array.from({ length: trips.length * long }, (_, k) => trips[Math.floor(k / long)]!.at(from + (k % long))),
        flags: Uint8Array.from(trips, (t) => t.flags ?? 0),
      }
    }
    const car: Trip = { id: 7, model: MODEL.sedan, at: (s) => 1500 + 12 * (s - seam) }
    const rig: Trip = { id: 8, model: MODEL.tractor, trailer: MODEL.dryvan, at: () => 1540 }
    const others: Trip[] = [
      { id: 9, model: MODEL.suv, at: () => 1530 },
      { id: 11, model: MODEL.citybus, flags: TRIP.bus, at: () => 1520 },
      { id: 10, model: MODEL.sedan, at: (s) => 2600 + 5 * (s - seam) },
    ]
    const sheets = new Map([
      [index, stretch(index, [...others, car, rig])],
      [index + 1, stretch(index + 1, [rig, car])],
    ])
    const roads: Roads = { track: { course }, window: (i) => sheets.get(i) }
    const drivers = new Drivers(() => roads)
    // Neither the car that waits without a sound nor the one a kilometre on, nor the bus, which comes from the timetable.
    const near = drivers.near(seam * 1000 - 2000, 1500, 20, 170)
    expect(near.map((f) => [f.title, Math.round(f.length)])).toEqual([
      ['Car', 5],
      ['Truck', 22],
    ])
    const [passing, standing] = near
    let last = passing!.pose(seam * 1000 - 2050)!
    for (let ms = -2000; ms < 2000; ms += 50) {
      const p = { ...passing!.pose(seam * 1000 + ms)! }
      expect(p.x - last.x).toBeCloseTo(0.6, 1)
      expect([p.speed, p.heading]).toEqual([expect.closeTo(12, 1), expect.closeTo(Math.PI / 2, 3)])
      last = p
    }
    expect(standing!.pose(seam * 1000 + 500)!.speed).toBe(0)
    // Whoever is far away is left alone for a while, but not until after he has passed.
    let seen = 0
    for (let ms = -100000; ms < 100000; ms += 450) if (drivers.near(seam * 1000 + ms, 1500, 20, 170).some((f) => f.id === passing!.id)) seen += 0.45
    expect(seen).toBeCloseTo((2 * Math.sqrt(170 ** 2 - 20 ** 2)) / 12, 0)
    // The same minutes simulated again without the car, and minutes that nobody has simulated yet.
    sheets.set(index + 1, stretch(index + 1, [rig]))
    expect(passing!.pose(seam * 1000 + 500)).toBe(null)
    expect(passing!.pose(seam * 1000 + 2 * WINDOW * 1000)).toBe(null)
    expect(new Drivers(() => null).near(evening, 0, 0, 170)).toEqual([])
  })

  test('finds them on the main streets of the wide city too, and does not hear those who have turned off', () => {
    // Three kilometres to the east again. After two of them only three in ten go on.
    const long = 3000
    const step = 20
    const n = long / step + 1
    const many = Math.ceil(long / CELL)
    const corner = (CELLS / 2) * CELLS + CELLS / 2
    const s = {
      first: Int32Array.of(0, n),
      step: Float32Array.of(step),
      points: Float32Array.from({ length: n * 4 }, (_, i) => [(i >> 2) * step, 20, 0, (i >> 2) * step < 2000 ? 1 : 0.3][i % 4]!),
      cellFirst: Int32Array.from({ length: CELLS * CELLS + 1 }, (_, k) => Math.min(many, Math.max(0, k - corner))),
      cellStrand: new Uint16Array(many),
      cellFrom: Float32Array.from({ length: many }, (_, i) => i * CELL),
      cellTo: Float32Array.from({ length: many }, (_, i) => Math.min(long, (i + 1) * CELL)),
    }
    const index = Math.floor(evening / 1000 / WINDOW)
    const seam = (index + 1) * WINDOW
    type Way = readonly (readonly [seconds: number, metres: number, rests?: boolean])[]
    const stretch = (i: number, all: { number: number; model: number; trailer: number; share: number; way: Way }[]): ReturnType<Strips['window']> => {
      const nodes = all.flatMap((v) => v.way.map(([t, m, rests]) => ((Math.round((t + seam - i * WINDOW + NODE.before) * NODE.ticks) | (Math.round(m * NODE.metre) << 13) | (Number(rests ?? false) << 30)) >>> 0)))
      const at = all.map((_, k) => all.slice(0, k).reduce((sum, v) => sum + v.way.length, 0))
      return {
        first: Int32Array.of(0, all.length),
        rows: Uint32Array.from(all.flatMap((v, k) => [((v.way.length - 1) << 16) | (v.model << 21) | (v.trailer << 26), at[k]!, Math.round(v.share * 65536), v.number])),
        nodes: Uint32Array.from(nodes),
        starts: Uint16Array.from(all, (_, k) => nodes[at[k]!]! & 8191),
        ends: Uint16Array.from(all, (_, k) => Math.max(...all.slice(0, k + 1).map((v, j) => nodes[at[j]! + v.way.length - 1]! & 8191))),
      }
    }
    // Seconds are counted from the seam between two stretches.
    const rig = { number: 40, model: MODEL.tractor, trailer: MODEL.dryvan, share: 0.5, way: [[-130, 0], [70, long]] as Way }
    const car = { number: 41, model: MODEL.suv, trailer: 0, share: 0.1, way: [[-100, 0], [100, long]] as Way }
    const waits = { number: 42, model: MODEL.sedan, trailer: 0, share: 0.1, way: [[-90, 0], [-20, 1550, true], [30, 1550, true], [120, long]] as Way }
    const sheets = new Map([
      [index, stretch(index, [rig, car, waits])],
      [index + 1, stretch(index + 1, [rig, waits, car])],
    ])
    const commuters = new Commuters(() => ({ s, window: (i) => sheets.get(i) }))
    const names = (seconds: number, x: number): string[] => commuters.near((seam + seconds) * 1000, x, 30, 170).map((f) => `${f.title} ${f.id.split('-').pop()}`)
    expect(names(-1, 1600)).toEqual(['Car 41'])
    expect(names(1, 1900)).toEqual(['Truck 40'])
    expect(names(10, 2100)).toEqual([])
    expect(names(10, 1650)).toEqual(['Car 41'])
    const [passing] = commuters.near((seam - 2) * 1000, 1600, 30, 170)
    let last = passing!.pose(seam * 1000 - 2050)!
    for (let ms = -2000; ms < 2000; ms += 50) {
      const p = passing!.pose(seam * 1000 + ms)!
      expect(p.x - last.x).toBeCloseTo(0.75, 3)
      expect([p.speed, p.heading, p.y]).toEqual([expect.closeTo(15, 3), expect.closeTo(Math.PI / 2, 3), expect.closeTo(20.7, 2)])
      last = p
    }
    // Whoever has turned off can still be followed, so that it goes away and does not stop in mid-street.
    const [heavy] = commuters.near((seam + 1) * 1000, 1900, 30, 170)
    expect(heavy!.pose((seam + 10) * 1000)!.x).toBeCloseTo(2098.5, 0)
    expect(passing!.pose((seam + 2 * WINDOW) * 1000)).toBe(null)
    expect(new Commuters(() => null).near(evening, 0, 0, 170)).toEqual([])
  })

  test('hears a bus that comes by, and nobody twice', () => {
    const ride = (trip: number, from: number): { day: number; trip: number; from: number } => ({ day: 20804, trip, from })
    const at = { x: 0, y: 0, z: 0, heading: Math.PI / 2, speed: 9 }
    const buses = {
      length: 12.2,
      on: () => [ride(519, -40), ride(520, 900)],
      // One object for all answers, as the city has it.
      find: (r: { from: number }, seconds: number) => Object.assign(at, { x: r.from + 9 * (seconds - evening / 1000), y: 18 }),
    }
    const offered = [thing({ id: 'road-bus-20804-519', title: 'Bus 50, Poplar' }), thing({ id: 'road-12-99', title: 'Blue sedan' }), thing({ id: 'rail-1-2', channel: 'rail', length: 900 })]
    const ears = new Ears({ ...world(offered), get: (name: string) => (name === 'traffic' ? { core: { window: () => undefined }, buses } : undefined) } as unknown as World)
    const here = (up: number): Here => ({ ms: evening, x: 0, z: 10, up }) as Here
    expect(ears.around(here(2)).map((f) => f.id)).toEqual(['road-bus-20804-519', 'rail-1-2'])
    expect(ears.around(here(300)).map((f) => f.id)).toEqual(['rail-1-2'])
    const [bus] = ears.around(here(2))
    expect(kindOf(bus!)).toBe('truck')
    const [a, b] = [bus!.pose(evening), bus!.pose(evening + 1000)]
    expect([a!.x, b!.x, a!.y]).toEqual([-40, -31, expect.closeTo(18.7, 3)])
  })

  test('changes gear when somebody speeds up, but not back and forth at a steady speed', () => {
    let gear = Infinity
    let changes = 0
    const drive = (v: number): void => {
      const next = shift(gear, v)
      if (next !== gear) changes++
      gear = next
    }
    drive(3)
    expect(gear).toBe(0)
    for (let v = 3; v < 16; v += 0.2) drive(v)
    expect([gear, changes]).toEqual([2, 3])
    for (let i = 0; i < 100; i++) drive(14 + 0.8 * Math.sin(i))
    expect([gear, changes]).toEqual([2, 3])
    for (let v = 16; v > 0; v -= 0.2) drive(v)
    expect([gear, changes]).toEqual([0, 5])
  })

  test('lets go of the brakes once a bus has stopped, not at every step in a queue', () => {
    let going = 0
    const changes: number[] = []
    for (const v of [0.6, 3, 9, 4, 0.8, 0.4, 0.9, 0.3, 0, 0, 0.5, 0.8, 0.1, 0, 0.7, 2, 6]) {
      const next = footing(going, v)
      if (going && next !== going) changes.push(next)
      going = next
    }
    expect(changes).toEqual([-1, 1])
  })

  test('takes the cars out of the hum only where they are heard one by one', () => {
    const at = (up: number, traffic?: object): number => new Ears({ ...world([]), get: () => traffic } as unknown as World).singly(up)
    expect(at(2)).toBe(0)
    expect(at(2, { core: null, wide: null })).toBe(0)
    expect([at(2, { core: {} }), at(2, { core: null, wide: {} }), at(200, { core: {}, wide: {} })]).toEqual([1, 1, 0])
  })

  test('knows a tow from a trolley', () => {
    expect(kindOf(thing({ channel: 'river', title: 'Towboat with 15 barges' }))).toBe('tow')
    expect(kindOf(thing({ channel: 'river', title: 'Excursion riverboat' }))).toBe('riverboat')
    expect(kindOf(thing({ channel: 'rail', title: 'Main Street trolley', length: 14 }))).toBe('trolley')
    expect(kindOf(thing({ channel: 'rail', title: 'Freight train', length: 1900 }))).toBe('train')
    expect(kindOf(thing({ channel: 'rhythm', title: 'Mud Island tram', length: 12 }))).toBe('tram')
    expect(kindOf(thing({ id: 'trolley-main-0-18000', channel: 'rail', title: 'Main Street Line', length: 14 }))).toBe('trolley')
    expect(kindOf(thing({ id: 'trolley-barn-455', channel: 'rail', title: 'Trolley 455', length: 14 }))).toBe(null)
    const street = (title: string, length: number) => kindOf(thing({ channel: 'road', title, length }))
    expect([street('Truck', 10), street('City bus', 12), street('Pickup truck', 5.9), street('Motorcycle', 2.3), street('Horse-drawn carriage', 6.4), street('Pedicab', 2.8)]).toEqual(['truck', 'truck', 'car', 'motorcycle', 'carriage', null])
    expect(kindOf(thing({ channel: 'power' }))).toBe(null)
    expect(kindOf(thing({ id: 'people-main-7', channel: 'rhythm', title: 'Waiting for the trolley', length: 1.8 }))).toBe(null)
    // A line of geese is announced on the river's channel and is as long as a tug, but it has no engine.
    expect(kindOf(thing({ id: 'flock-snowGoose-20446-1-2', channel: 'river', title: 'Snow geese', length: 24 }))).toBe(null)
  })

  test('judges a boat by what she does, not by her name', () => {
    const boat = (title: string, detail: string, length: number) => kindOf(thing({ channel: 'river', title, detail, length }))
    expect(boat('Viking Queen', 'Southbound with 35 barges, 11 miles an hour. The tow is 1450 feet long.', 442)).toBe('tow')
    expect(boat('Miss Pat', 'Harbor tug, 8 miles an hour.', 17)).toBe('tow')
    expect(boat('Mary Lynn', 'Northbound, 7 miles an hour.', 43)).toBe('tow')
    expect(boat('Island Queen riverboat', 'Excursion riverboat waiting.', 30)).toBe('riverboat')
    expect(boat('Viking Mississippi', 'Southbound, 16 miles an hour.', 144)).toBe('tow')
    expect(boat('Patrol boat', 'She is at rest.', 10)).toBe('launch')
    expect(boat('Hurley', 'Dredge of the Corps of Engineers, hauling herself up a bar to cut the channel through it.', 106)).toBe('dredge')
    expect(boat('Hurley', 'Dredge at rest.', 106)).toBe('tow')
  })

  test('knows a jet from a propeller', () => {
    for (const title of ['FedEx Boeing 767-300F', 'Republic Airways Embraer 175', 'Business jet', 'Military aircraft']) expect(kindOf(thing({ title }))).toBe('jet')
    for (const title of ['Baron Aviation Cessna Caravan', 'Mountain Air Cargo ATR 72', 'Turboprop', 'Light aircraft']) expect(kindOf(thing({ title }))).toBe('propeller')
    expect(kindOf(thing({ title: 'Air ambulance helicopter' }))).toBe('helicopter')
    expect(kindOf(thing({ channel: 'river', title: 'Pleasure boat', length: 9 }))).toBe('launch')
  })

  test('plays the touchdown when the wheels meet the runway', () => {
    const span = 3600
    const down = bar.start + 0.6 * span
    // Three and a half metres a second, a flare, and then a runway that itself rises a little.
    const y = (ms: number): number => {
      const u = (down - ms) / 1000
      return 33 + (u <= 0 ? -u * 0.15 : u < 6 ? 0.25 * u + 0.27 * u * u : 11.22 + (u - 6) * 3.49)
    }
    const jet = thing({ pose: (ms) => ({ x: 7000, y: y(ms), z: 11000 + ((ms - down) / 1000) * 70, heading: 3, speed: 70 }) })
    const notes = new Ears(world([jet])).moment(bar, bar.start, span).flights
    expect(notes.length).toBe(1)
    expect(notes[0]).toMatchObject({ ground: true, descending: true, height: 0 })
    expect(Math.abs(notes[0]!.beat / 4 - 0.6) * span).toBeLessThan(1000)
    // Before and after it there is nothing to play.
    expect(new Ears(world([jet])).moment(bar, down + 4000, span).flights).toEqual([])
  })

  test('does not invent aircraft once there are real ones', () => {
    const some = Array.from({ length: 30 }, (_, i) => new Ears(world([])).moment({ ...bar, id: bar.id + i }, evening, 3000).flights.length)
    expect(Math.max(...some)).toBeGreaterThan(0)
    const real = { ...world([]), get: (name: string) => (name === 'air' ? {} : undefined) } as unknown as World
    for (let i = 0; i < 30; i++) expect(new Ears(real).moment({ ...bar, id: bar.id + i }, evening, 3000).flights).toEqual([])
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

  test('lets a tow under way move the bass, but not a tug that waits', () => {
    const at = (speed: number, x = -300): number => new Ears(world([thing({ channel: 'river', title: 'Mary Lynn', detail: 'Northbound with fifteen barges.', length: 350, pose: () => ({ x, y: 6, z: -800, heading: 0, speed }) })])).moment(bar, evening, 3000).tow
    expect(at(3)).toBeGreaterThan(0.8)
    expect(at(0.1)).toBe(0)
    expect(at(3, 9000)).toBe(0)
  })

  test('manages without anybody to listen to', () => {
    const m = new Ears(world([])).moment(bar, evening, 3400)
    expect(m.traffic).toBeGreaterThan(0.3)
    expect(Object.values(m).every((v) => typeof v !== 'number' || Number.isFinite(v))).toBe(true)
  })
})

describe('things that move', () => {
  /** At the origin, looking north. */
  const here = (o: Partial<Here> = {}): Here => ({ now: 0, ms: evening, x: 0, y: 0, z: 0, rightX: 1, rightZ: 0, aheadX: 0, aheadZ: -1, rate: 1, ...o }) as Here
  /** Flies west to east at 200 metres a second, 1500 metres north of the listener, and is due north of him at `evening`. */
  const jet: Followable = { id: 'j', channel: 'runway', title: 'Jet', detail: '', basis: 'simulated', length: 50, pose: reusing((ms) => ({ x: ((ms - evening) / 1000) * 200, y: Math.max(0, ms - evening - 60000) / 100, z: -1500, heading: 1.57, speed: 200 })) }

  test('are heard where they were when the sound set out', () => {
    const p = trace(jet, here())!
    // The sound that arrives now left it some four and a half seconds and nine hundred metres ago.
    expect(p.x).toBeLessThan(-850)
    expect(p.pan).toBeLessThan(-0.3)
    expect(p.distance / SPEED_OF_SOUND).toBeCloseTo(-p.x / 200, 0)
  })

  test('rise in pitch as they come and fall as they go', () => {
    expect(trace(jet, here({ ms: evening - 20000 }))!.doppler).toBeGreaterThan(1.3)
    expect(trace(jet, here({ ms: evening + 40000 }))!.doppler).toBeLessThan(0.75)
    // With the city sixty times too fast there is no pitch left to bend.
    expect(trace(jet, here({ rate: 60 }))!.doppler).toBe(1)
  })

  test('show whether they climb', () => {
    expect(trace(jet, here({ ms: evening + 30000 }))!.climb).toBe(0)
    expect(trace(jet, here({ ms: evening + 120000 }))!.climb).toBeCloseTo(10, 3)
  })

  test('are on the side where they are seen', () => {
    expect(bearing(here(), 100, 0, -10).pan).toBeGreaterThan(0.5)
    expect(bearing(here(), -100, 0, -10).pan).toBeLessThan(-0.5)
    expect(bearing(here(), 0, 0, 100).behind).toBeGreaterThan(0.8)
    // Straight overhead there are no sides.
    expect(Math.abs(bearing(here(), 5, 200, 0).pan)).toBeLessThan(0.05)
    // Turned to face east, what was ahead is now on the left.
    expect(bearing(here({ rightX: 0, rightZ: 1, aheadX: 1, aheadZ: 0 }), 0, 0, -100).pan).toBeLessThan(-0.5)
  })
})

describe('a memory of the way', () => {
  let asked = 0
  // A tow in a long bend at four metres a second, passing north on the way, seen for ten minutes.
  const way = (ms: number): { x: number; y: number; z: number; heading: number; speed: number } | null => {
    asked++
    const a = (ms - evening) / 1000 / 700
    return Math.abs(ms - evening) > 300000 ? null : { x: 2800 * Math.cos(a), y: 6, z: 2800 * Math.sin(a), heading: (a + Math.PI * 2) % (Math.PI * 2), speed: 4 }
  }
  const boat: Followable = { id: 'river-1', channel: 'river', title: 'Mary Lynn', detail: '', basis: 'observed', length: 300, pose: reusing(way) }

  test('asks seldom and answers well', () => {
    const t = Track.of(boat)
    asked = 0
    for (let ms = evening - 30000; ms < evening + 30000; ms += 50)
      for (const back of [0, 900, 650]) {
        const p = t.pose(ms - back)!
        const [wanted] = [way(ms - back)!]
        asked--
        expect(Math.hypot(p.x - wanted.x, p.z - wanted.z)).toBeLessThan(0.05)
        expect(Math.abs(Math.sin(p.heading - wanted.heading))).toBeLessThan(1e-3)
      }
    expect(asked).toBeLessThan(20)
  })

  test('hears a tow from her engines, at the far end of the barges', () => {
    const north: Followable = { ...boat, pose: () => ({ x: 10, y: 6, z: 0, heading: 0, speed: 3 }) }
    const p = engineRoom(north).pose(evening)!
    expect(p.x).toBeCloseTo(10, 6)
    expect(p.z).toBeGreaterThan(120)
    expect(engineRoom({ ...north, length: 10 }).pose(evening)!.z).toBeCloseTo(0, 6)
  })

  test('brings the wake to the bank minutes after the boat', () => {
    // North at three metres a second, three hundred metres off a bank at the origin, abreast of it at zero.
    const at = (seconds: number, speed = 3): number => wakeAt(0, 0, { x: -300, z: -seconds * speed, heading: 0, speed })
    expect(at(-60)).toBe(0)
    expect(at(0)).toBe(0)
    let best = 0
    for (let s = 0; s < 900; s++) if (at(s) > at(best)) best = s
    expect(best).toBeGreaterThan(270)
    expect(best).toBeLessThan(300)
    expect(at(best)).toBeGreaterThan(0.6)
    expect(at(600)).toBeLessThan(0.01)
    // Barges that drift make no waves, and the other bank is no different.
    expect(at(best, 0.5)).toBe(0)
    expect(wakeAt(0, 0, { x: 300, z: -best * 3, heading: 0, speed: 3 })).toBeCloseTo(at(best), 9)
  })

  test('leaves coming and going to the thing itself, and aircraft alone', () => {
    const t = Track.of(boat)
    expect(t.pose(evening + 299900)).not.toBe(null)
    expect(t.pose(evening + 300100)).toBe(null)
    expect(Track.of(t)).toBe(t)
    const jet: Followable = { ...boat, channel: 'runway' }
    expect(Track.of(jet)).toBe(jet)
  })

  test('strikes the gong of a trolley when the city does, before the car moves off', () => {
    const from = fromLocal(2019, 7, 12, 12)
    const { id } = trolleys(from).find((t) => t.line === 'main')!
    const car = Track.of({
      ...boat,
      id,
      channel: 'rail',
      length: 14,
      pose: (ms) => {
        const t = trolleyAt(id, ms)
        return t && { x: t.metres, y: 0, z: 0, heading: 0, speed: Math.abs(t.speed) }
      },
    })
    const struck: number[] = []
    const heard: number[] = []
    let off = true
    for (let ms = from; ms < from + 2400000; ms += 125) {
      const now = leaving(car, ms, 1)
      if (now && !off) heard.push(ms)
      off = now
      // Two strokes make one signal.
      if (trolleyAt(id, ms)!.gong && ms - (struck.at(-1) ?? 0) > 3000) struck.push(ms)
    }
    expect(struck.length).toBeGreaterThan(4)
    expect(heard.length).toBe(struck.length)
    struck.forEach((ms, i) => expect(Math.abs(heard[i]! - ms)).toBeLessThan(400))
  })

  test('is kept from one look at the city to the next', () => {
    const w = { ctx: { city: new City() }, get: () => undefined, followables: () => [{ ...boat }] } as unknown as World
    const ears = new Ears(w)
    asked = 0
    for (let i = 0; i < 40; i++) ears.travellers(evening + i * 450)[0]!.pose(evening + i * 450)
    expect(asked).toBeLessThan(9)
  })
})

describe('streets across the tracks', () => {
  // From Adams to Union, southwards along the river at nine metres a second. The engine is at Court Avenue at `evening`.
  const way = [[650, 545], [584, 413], [533, 307], [458, 162], [397, -17], [361, -123], [230, -400], [100, -620]] as const
  const lengths = way.map((p, i) => (i ? Math.hypot(p[0] - way[i - 1]![0], p[1] - way[i - 1]![1]) : 0))
  const upTo = (i: number): number => lengths.slice(0, i + 1).reduce((a, b) => a + b, 0)
  /** Scene time at which the engine is at a corner of the way. */
  const arrival = (i: number): number => evening + ((upTo(i) - upTo(3)) / 9) * 1000
  const train: Followable = {
    id: 't', channel: 'rail', title: 'Freight train', detail: '', basis: 'simulated', length: 270,
    pose: reusing((ms) => {
      let s = upTo(3) + ((ms - evening) / 1000) * 9
      let i = 1
      while (i < way.length - 1 && s > lengths[i]!) s -= lengths[i++]!
      const [a, b] = [way[i - 1]!, way[i]!]
      const u = s / lengths[i]!
      return { x: a[0] + (b[0] - a[0]) * u, y: 15, z: -(a[1] + (b[1] - a[1]) * u), heading: Math.atan2(b[0] - a[0], b[1] - a[1]), speed: 9 }
    }),
  }
  // Court Avenue.
  const court = CROSSINGS.find((c) => Math.hypot(c.east - 458, c.north - 162) < 6)!

  test('are seen coming', () => {
    const next = nextCrossing(train, evening - 12000, 25)!
    expect(next.crossing).toBe(court)
    expect(next.seconds).toBeCloseTo(12, 0)
    // Too far ahead to say, or on the way to none.
    expect(nextCrossing(train, evening - 14000, 10)).toBe(null)
    expect(nextCrossing(train, arrival(5) + 3000, 25)).toBe(null)
    const met = new Set<number>()
    for (let ms = arrival(0); ms < arrival(6); ms += 1000) met.add(nextCrossing(train, ms, 20)?.crossing.id ?? -1)
    met.delete(-1)
    expect(met.size).toBe(5)
  })

  test('ring while the city keeps them shut', () => {
    const all = closings(court.id, evening - 43200000, evening + 43200000)
    expect(all.length).toBeGreaterThan(1)
    // Beside the lamps, where no other bell is as near.
    const heardAt = (ms: number) => ringing(court.east, court.north, ms, 50)
    for (const c of all) {
      expect(heardAt(c.from + 500)).toBe(court)
      expect(heardAt(c.arrives)).toBe(court)
    }
    const open = all.find((c, i) => i + 1 < all.length && all[i + 1]!.from - c.until > 120000)!
    expect(heardAt(open.until + 60000)).toBe(null)
    expect(ringing(-3000, 9000, all[0]!.arrives, 600)).toBe(null)
  })

  test('leave out the streets in Midtown where trains keep quiet', () => {
    const quiet = CROSSINGS.find((c) => c.quiet)!
    const past: Followable = { ...train, pose: (ms) => ({ x: quiet.east + ((ms - evening) / 1000) * 12, y: 30, z: -quiet.north, heading: Math.PI / 2, speed: 12 }) }
    expect(nextCrossing(past, evening - 10000, 14)).toBe(null)
  })

  test('hear the horn when the city says that it blows', () => {
    for (const seed of [0, 1, 2]) {
      const { blasts, end } = callTimes(seed, false)
      const edges = blasts.flatMap(([at, length]) => [at, at + length])
      for (let t = 0; t < end; t += 0.05) {
        if (edges.some((e) => Math.abs(e - t) < 0.3)) continue
        expect(blasts.some(([at, length]) => t > at && t < at + length)).toBe(blows(end - 0.6 - t))
      }
    }
  })

  test('get the whole call, a brisk one where the next street is close, or at least its end', () => {
    for (const seed of [0, 1, 2]) {
      for (const brisk of [false, true]) {
        const [a, b, c, d] = callTimes(seed, brisk).blasts.map((x) => x[1])
        expect(Math.min(a!, b!, d!)).toBeGreaterThan(2.2 * c!)
      }
      for (let left = 4; left < 40; left += 0.5) {
        const call = callFor(seed, left)!
        // The last blast ends when the engine is on the street or a moment later, never before.
        expect(call.wait + call.end - call.from - left).toBeGreaterThan(0.599)
        expect(call.wait + call.end - call.from - left).toBeLessThan(1.81)
        if (left > 10) expect(call.from).toBe(0)
        if (left !== 17) expect(call.brisk).toBe(left < 17)
      }
      expect(callFor(seed, 1)).toBe(null)
    }
  })
})

describe('places with a sound of their own', () => {
  test('the turbines are heard when they stand there and run', () => {
    const at = (year: number, month: number) => din(colossus1(fromLocal(year, month, 24, 20)))
    expect(at(2019, 12)).toEqual({ turbines: 0, fans: 0 })
    expect(at(2024, 12).turbines).toBeGreaterThan(75)
    expect(din(null)).toEqual({ turbines: 0, fans: 0 })
    // Twice the machines, three decibels.
    expect(din({ turbinesRunning: 20, demand: 400 }).turbines - din({ turbinesRunning: 10, demand: 200 }).turbines).toBeCloseTo(3.01, 2)
  })

  test('the port is heard where it stands and when it works', () => {
    const file = JSON.parse(readFileSync('public/data/models/industry.sites.json', 'utf8')) as SitesFile
    const places = sources(file)
    const apart = (a: readonly number[], b: readonly number[]): number => Math.hypot(a[0]! - b[0]!, a[2]! - b[2]!)
    // The units lie between and behind their flares, the sound of the furnace under its own fume.
    for (const f of places.flares) expect(apart(f.at, places.refinery.at)).toBeLessThan(900)
    expect(apart(places.furnace.at, file.furnace.vent)).toBeLessThan(60)
    // Every dock where something falls, and by its number in the list, by which the city tells one from the other.
    expect(new Set(places.docks.map((d) => d.kind))).toEqual(new Set(['grain', 'bulk', 'stone']))
    file.docks.forEach((d, i) => expect(places.docks.some((x) => x.seed === i && x.kind === d.kind)).toBe(['grain', 'bulk', 'stone'].includes(d.kind)))
    const l = DEFAULT_LEVERS
    const monday = fromLocal(2026, 10, 12, 0)
    const hours = (from: number, count: number, levers = l) => Array.from({ length: count * 12 }, (_, i) => portDin(from + i * 300000, levers, places))
    // The furnace roars for more than half of a working night, and the elevator pours in the weeks of the harvest.
    const night = hours(monday, 6)
    expect(night.filter((d) => d.arc > 70).length / night.length).toBeGreaterThan(0.5)
    expect(night.some((d) => d.arc === 0)).toBe(true)
    const grain = places.docks.findIndex((d) => d.kind === 'grain')
    expect(hours(monday, 24).some((d) => d.docks[grain]! > 60)).toBe(true)
    // At Christmas the mill and the docks rest, the refinery never does.
    const feast = hours(fromLocal(2026, 12, 25, 0), 24)
    expect(feast.every((d) => d.arc === 0 && d.docks.every((x) => x === 0) && d.refinery > 80)).toBe(true)
    // Without power everything falls silent but the flares, which burn what the refinery still holds.
    const dark = portDin(monday, { ...l, outage: 1 }, places)
    expect([dark.refinery, dark.arc, ...dark.docks].every((x) => x === 0)).toBe(true)
    dark.flares.forEach((x, i) => expect(x).toBeGreaterThan(portDin(monday, l, places).flares[i]! + 10))
  })

  test('a fountain is heard from the benches around it, and not in a blackout', () => {
    const at = (east: number, north: number, outage = 0) => splash({ x: east, y: 28, z: -north, east, north, rightX: 1, rightZ: 0, aheadX: 0, aheadZ: -1, outage } as Here)
    // Where a visitor to Court Square is put down.
    expect(at(745, 95)!.level).toBeGreaterThan(48)
    expect(at(745, 95)!.pan).toBeGreaterThan(0)
    expect(at(745, 95, 1)).toBe(null)
    expect(at(700, -50)!.level).toBeLessThan(35)
    expect(at(700, -400)).toBe(null)
  })

  test('a street counts the year out and shouts the next one in', () => {
    expect(rejoice(Infinity)).toBe(0)
    expect(rejoice(-11)).toBe(0)
    for (let s = -10; s < 0; s++) expect(rejoice(s + 0.2)).toBeGreaterThan(5 * rejoice(s + 0.7))
    expect(rejoice(-0.8)).toBeGreaterThan(rejoice(-9.8))
    expect(rejoice(1)).toBe(1)
    for (let s = 6; s < 180; s += 5) expect(rejoice(s + 5)).toBeLessThan(rejoice(s))
    expect(rejoice(200)).toBe(0)
  })
})

describe('evenings unlike the others', () => {
  test('every shell can be heard, and none on a quiet evening', () => {
    const midnight = fromLocal(2027, 1, 1)
    const key = (b: { ms: number; x: number }): string => `${b.ms} ${b.x}`
    const all = aloft(midnight, midnight + 330000).map(key)
    expect(all.length).toBeGreaterThan(400)
    expect(new Set(all).size).toBe(all.length)
    expect(aloft(fromLocal(2026, 12, 24, 20), fromLocal(2026, 12, 24, 20, 8))).toEqual([])
    // Asked for piece by piece, as the ear does, nothing is lost and nothing comes twice.
    const pieces = Array.from({ length: 110 }, (_, i) => aloft(midnight + i * 3000, midnight + (i + 1) * 3000)).flat()
    expect(pieces.map(key).sort()).toEqual(all.sort())
  })

  test('on the Fourth the whole city answers the river', () => {
    const at = fromLocal(2026, 7, 4, 21, 10)
    const all = aloft(at, at + 60000)
    const small = all.filter((b) => b.inches < 2)
    expect(small.length).toBeGreaterThan(20)
    expect(small.every((b) => Math.hypot(b.x, b.z) > 1500 || b.y < 100)).toBe(true)
    // The show itself goes up at the river, with kinds that sound different.
    const show = all.filter((b) => b.inches >= 2)
    expect(show.every((b) => Math.hypot(b.x, b.z) < 700)).toBe(true)
    expect(new Set(aloft(at, at + 600000).map((b) => b.kind)).size).toBeGreaterThan(8)
    const people = gatherings(at, 'none').find((g) => g.ends)!
    expect(Math.hypot(people.at[0] + 200, people.at[1] + 800)).toBeLessThan(200)
    expect(people.ends).toBe(fromLocal(2026, 7, 4, 21, 17))
  })

  test('people clap when the last shell has gone', () => {
    expect(applause(-1)).toBe(0)
    expect(applause(0.5)).toBe(0)
    expect(applause(4)).toBe(1)
    expect(applause(12)).toBeLessThan(0.3)
    expect(applause(40)).toBeLessThan(0.001)
  })

  test('people gather where the city turns on the lights', () => {
    // Everybody but the skaters, who are out on all of these evenings until ten.
    const at = (month: number, day: number, hour: number, minute: number, event: 'none' | 'grizzlies' = 'none') => gatherings(fromLocal(month < 3 ? 2027 : 2026, month, day, hour, minute), event).filter((g) => g.at !== RINK.at)
    // The team plays at home on the 29th and nobody does on the 30th, unless the visitor asks for a game.
    expect(at(12, 29, 20, 0).map((g) => g.indoors)).toEqual([true])
    expect(at(12, 30, 20, 0)).toEqual([])
    expect(at(12, 30, 20, 0, 'grizzlies').map((g) => g.indoors)).toEqual([true])
    const out = at(12, 29, 21, 50)
    expect(out.map((g) => g.indoors)).toEqual([false])
    expect(out[0]!.level).toBeGreaterThan(60)
    expect(at(12, 30, 0, 30)).toEqual([])
    // A late start: on 8 December the ball goes up at half past eight and the crowd leaves around eleven.
    expect(at(12, 8, 22, 40).map((g) => g.indoors)).toEqual([true])
    expect(at(12, 8, 23, 20).map((g) => g.indoors)).toEqual([false])
    expect(at(12, 9, 0, 20).map((g) => g.indoors)).toEqual([false])
    expect(at(12, 9, 1, 0)).toEqual([])
    // A concert on the lawn in June.
    expect(at(6, 12, 20, 30).some((g) => g.at[0] > 5900 && g.at[0] < 6000)).toBe(true)
    expect(at(1, 2, 19, 0)[0]!.at).toEqual([7530, -2649])
    // The bowl kicks off at half past six: before that people take their seats, and at four nobody is there yet.
    expect(at(1, 2, 17, 30)[0]!.lively).toBeLessThan(0.1)
    expect(at(1, 2, 16, 0)).toEqual([])
  })

  test('thunder comes from where the bolt stands, however far from downtown one listens', () => {
    const facingNorth = { rightX: 1, rightZ: 0 }
    // Five kilometres east of downtown.
    const bolt = { azimuth: 90, distance: 5 }
    expect(fromHere(bolt, { x: 0, z: 0, ...facingNorth })).toEqual({ km: 5, side: 1 })
    // From the airport it is far to the north and a little to the west.
    const far = fromHere(bolt, { x: 7000, z: 11500, ...facingNorth })
    expect(far.km).toBeCloseTo(11.67, 1)
    expect(far.side).toBeCloseTo(-0.17, 2)
    // Right under it nothing divides by zero.
    expect(fromHere(bolt, { x: 5000, z: 0, ...facingNorth }).km).toBe(0.3)
  })

  test('bands play where the doors are open, and only there', () => {
    const names = (month: number, day: number, hour: number, dry = true): string[] => playing(fromLocal(2026, month, day, hour), dry).map((s) => s.name)
    const friday = names(12, 11, 22)
    for (const name of ["Alfred's on Beale", "B.B. King's Blues Club", "Silky O'Sullivan's", 'Handy Park']) expect(friday).toContain(name)
    expect(names(12, 11, 22, false)).not.toContain('Handy Park')
    // Most houses are shut on Christmas Day; four are not.
    expect(names(12, 25, 21).sort()).toEqual(["Alfred's on Beale", "B.B. King's Blues Club", 'Club Handy', "Silky O'Sullivan's"])
    for (const hour of [5, 9, 13, 17]) expect(names(12, 11, hour)).toEqual([])
    expect(names(6, 12, 20)).toContain('Overton Park Shell')
    expect(names(7, 17, 20)).not.toContain('Overton Park Shell')
    // They stand along the street, a few steps from its middle.
    for (const s of playing(fromLocal(2026, 12, 11, 22), false)) expect(toSegment(s.at[0], s.at[1], BEALE).distance).toBeLessThan(40)
  })

  test('people who are out are heard, and an empty street is not', () => {
    const heardAt = (place: Point, ms: number, up = 1.7): number => murmur(density(place, ms), up)
    const cooperYoung: Point = [6305, -2330]
    const evening = fromLocal(2026, 10, 10, 20)
    expect(heardAt(cooperYoung, evening)).toBeGreaterThan(44)
    expect(heardAt(cooperYoung, evening)).toBeLessThan(62)
    expect(heardAt(cooperYoung, evening, 120)).toBeLessThan(heardAt(cooperYoung, evening) - 10)
    expect(heardAt(cooperYoung, fromLocal(2026, 10, 10, 4, 30))).toBe(0)
    // A pasture on the other bank.
    expect(heardAt([-3500, 500], evening)).toBe(0)
    let last = 0
    for (const n of [2, 4, 8, 16, 60, 250, 1000]) {
      expect(murmur(n, 1.7)).toBeGreaterThanOrEqual(last)
      last = murmur(n, 1.7)
    }
    expect(last).toBeLessThan(76)
  })

  test('the feet that are drawn are the feet that are heard', () => {
    const clips = [
      { name: 'stand', stride: [0, 0, 0, 0] },
      { name: 'walk', stride: [1.5, 1.4, 1, 0.8] },
    ]
    const size = 1.04
    const gone = (s: number): number => 12 + 1.4 * s + 0.2 * Math.sin(s / 3)
    // Somebody who stands on a moving cart, somebody who walks beside it, somebody far away, and a dog.
    const w = blankWindow(1000, 4)
    w.n = 4
    for (let i = 0; i < 4; i++) {
      w.span.set([2, 28], i * 2)
      w.look[i * LOOK] = size
      w.look[i * LOOK + 6] = i === 3 ? 3 : 0
      w.who[i] = 70 + i
      for (let k = 0; k < ACTS; k++) w.acts.set([k ? 1e9 : -1, i === 0 ? 0 : 1, 0, 0, 0], (i * ACTS + k) * ACT)
      for (let s = -1; s < POINTS - 1; s++) w.points.set([(i === 2 ? 300 : -32) + gone(s), 0, 3, i === 0 ? 5 : gone(s), 0], (i * POINTS + s + 1) * POINT)
    }
    const listen = (tick: number): Footfall[] => {
      const out: Footfall[] = []
      for (let t = 30000; t < 30030; t += tick) out.push(...footfalls([{ window: w, clips }], t, t + tick, { x: 0, y: 1.7, z: 0 }, 25, 7))
      return out
    }
    const steps = listen(0.05)
    expect([...new Set(steps.map((s) => s.who))]).toEqual([71])
    expect(Math.abs(steps.length - (2 * (gone(28) - gone(2))) / (1.5 * size))).toBeLessThan(2)
    steps.forEach((s, i) => {
      if (i) expect(s.step).toBe(steps[i - 1]!.step + 1)
      // A heel is down whenever half a round is complete.
      expect(Math.abs((2 * gone(s.t - 30000)) / (1.5 * size) - s.step)).toBeLessThan(0.02)
    })
    // None is lost or heard twice, however seldom one looks.
    const inner = (list: Footfall[]): number[] => list.filter((s) => s.t > 30003 && s.t < 30027).map((s) => s.step)
    for (const tick of [0.013, 0.37, 1.1]) expect(inner(listen(tick))).toEqual(inner(steps))
    // Whoever stands there does not take the place of somebody who walks.
    expect(footfalls([{ window: w, clips }], 30023, 30024, { x: 0, y: 1.7, z: 0 }, 25, 1).map((s) => s.who)).toContain(71)
    expect(footfalls([{ window: w, clips }], 30010, 30011, { x: 300, y: 1.7, z: 0 }, 25, 7).every((s) => s.who === 72)).toBe(true)
    expect(footfalls([{ window: w, clips }], 30010, 30011, { x: 0, y: 1.7, z: 0 }, 25, 0)).toEqual([])
  })

  test('blades are heard where and when people skate', () => {
    const file = JSON.parse(readFileSync('public/data/models/peabody.diamond.area.json', 'utf8')) as { season: number[]; rink: { at: number[]; hours: number[] } }
    expect(RINK.season).toEqual(file.season)
    expect(RINK.hours).toEqual(file.rink.hours)
    expect(Math.hypot(RINK.at[0] - file.rink.at[0]!, RINK.at[1] - file.rink.at[2]!)).toBeLessThan(5)
    expect(skating(fromLocal(2026, 12, 24, 18))).toBe(true)
    expect(gatherings(fromLocal(2026, 12, 24, 18), 'none').map((g) => g.at)).toEqual([RINK.at])
    expect(gatherings(fromLocal(2026, 12, 24, 22, 5), 'none')).toEqual([])
    expect(skating(fromLocal(2027, 1, 3, 21, 59))).toBe(true)
    for (const ms of [fromLocal(2026, 12, 24, 17), fromLocal(2026, 12, 24, 22), fromLocal(2027, 1, 4, 18), fromLocal(2026, 7, 4, 18)]) expect(skating(ms)).toBe(false)
  })

  test('the flocks that are drawn are the flocks that are heard', () => {
    const flat = (): number => 20
    const at = (ms: number, x = 0, y = 22, z = -300) => talking(flocksAt(ms), ms, { x, y, z }, flat)
    // Every line of geese that passes within six hundred metres on a winter's day is heard as it does, and nobody else is louder.
    const day = fromLocal(2026, 12, 24)
    const near = passages(day, day + 24 * 3600000, 0, 300).filter((p) => p.distance < 600 && /Goose/.test(p.flock.species))
    expect(near.length).toBeGreaterThan(1)
    for (const { flock, ms } of near) {
      const lines = at(ms)
      expect(lines.find((l) => l.flock.id === flock.id)!.level).toBeGreaterThan(36)
      // Nine kilometres to the south it is only seen.
      expect(at(ms, 0, 22, 9000).some((l) => l.flock.id === flock.id)).toBe(false)
    }
    // The cranes of December 30, 2025 are heard a minute before they are overhead, and louder then.
    const cranes = (seconds: number): number => at(fromLocal(2025, 12, 30, 8, 26) + seconds * 1000, 677, 40, 327).find((l) => l.flock.species === 'crane')?.level ?? 0
    expect(cranes(-60)).toBeGreaterThan(30)
    expect(cranes(0)).toBeGreaterThan(cranes(-60) + 6)
    // In July there are only the Canada geese that stay.
    for (let h = 0; h < 24; h += 0.25) for (const l of at(fromLocal(2026, 7, 10) + h * 3600000)) expect(l.flock.species).toBe('canadaGoose')
  })

  test('animals sing in their season, in the dark, and only when it is warm enough', () => {
    const choir = ['crickets', 'katydids', 'treefrogs', 'toads', 'pebbles', 'peepers', 'combs', 'cicadas'] as const
    const who = (day: number, celsius: number, sun = -30, hour = 22): string[] => choir.filter((k) => singing(k, { day, celsius, sun, hour }) > 0.3)
    expect(who(359, 6)).toEqual([])
    expect(who(24, 9)).toEqual(['combs'])
    expect(who(24, 1)).toEqual([])
    expect(who(145, 21)).toEqual(['crickets', 'treefrogs', 'toads', 'pebbles'])
    expect(who(145, 9)).toEqual([])
    expect(who(220, 26)).toEqual(['crickets', 'katydids', 'treefrogs', 'pebbles'])
    // A hot afternoon belongs to the cicadas.
    expect(who(220, 33, 55, 14)).toEqual(['cicadas'])
    expect(who(290, 6)).toEqual([])
  })

  test('motorcycles come on the evenings that are announced', () => {
    const at = (year: number, month: number, day: number, hour: number): number => bikeNight(fromLocal(year, month, day, hour))
    expect(at(2026, 6, 24, 20)).toBe(1)
    expect(at(2026, 9, 23, 20)).toBe(1)
    // Not in the week before, not at noon, not in winter; but in earlier years every Wednesday.
    for (const v of [at(2026, 6, 17, 20), at(2026, 6, 25, 20), at(2026, 6, 24, 12), at(2026, 6, 24, 23), at(2026, 12, 23, 20)]) expect(v).toBe(0)
    expect(at(2019, 6, 19, 20)).toBe(1)
  })

  test('a crowd rises at once and sits down slowly', () => {
    let most = 0
    let loud = 0
    const n = 6000
    for (let i = 0; i < n; i++) {
      const [a, b] = [cheering(evening + i * 100, 0.3), cheering(evening + (i + 1) * 100, 0.3)]
      expect(a).toBeGreaterThanOrEqual(0)
      expect(a).toBeLessThanOrEqual(1)
      expect(b - a).toBeLessThan(0.3)
      expect(a - b).toBeLessThan(0.08)
      most = Math.max(most, a)
      if (a > 0.3) loud++
    }
    expect(most).toBeGreaterThan(0.6)
    expect(loud / n).toBeGreaterThan(0.04)
    expect(loud / n).toBeLessThan(0.4)
  })
})

describe('what the city does by the clock', () => {
  test('the church counts the hours and keeps still at night', () => {
    const count = (hour: number): number => strokes(hour).filter((s) => s < 60).length
    expect([8, 9, 13, 20, 21].map(count)).toEqual([8, 9, 1, 8, 9])
    for (const hour of [22, 23, 0, 3, 7]) expect(strokes(hour)).toEqual([])
    // At noon and at six the Angelus follows, eighteen strokes more, and is over long before the half hour strikes.
    for (const [hour, hours] of [[12, 12], [18, 6]] as const) {
      const all = strokes(hour)
      expect(all.length).toBe(hours + 18 + 1)
      expect(all.at(-2)).toBeLessThan(180)
      expect(all.at(-1)).toBe(1800)
    }
  })

  test('the sirens are tested on Wednesdays at half past three, unless the sky could make people believe them', () => {
    const wednesday = fromLocal(2026, 12, 23, 15, 30, 12)
    expect(sinceTest(wednesday, 'clear')).toBe(12)
    expect(sinceTest(wednesday, 'storm')).toBeLessThan(0)
    expect(sinceTest(wednesday - 60000, 'clear')).toBeLessThan(0)
    expect(sinceTest(wednesday + 86400000, 'clear')).toBeLessThan(0)
    expect(spin(0)).toBe(0)
    expect(spin(10)).toBeGreaterThan(0.95)
    expect(spin(110)).toBeLessThan(0.01)
    let last = 0
    for (let s = 0; s < 60; s += 0.5) {
      expect(spin(s)).toBeGreaterThanOrEqual(last)
      last = spin(s)
    }
  })

  test('there is a siren within earshot everywhere in the city, and none in the river', () => {
    for (let k = 0; k < 200; k++) {
      const [e, n] = [700 + (k % 20) * 900, -9000 + Math.floor(k / 20) * 2100]
      const near = sirensAround(e, n)
      expect(near).toHaveLength(3)
      expect(Math.min(...near.map((s) => Math.hypot(s.at[0] - e, s.at[1] - n)))).toBeLessThan(2900)
      for (const s of near) expect(roughEdge(...s.at).distance).toBeGreaterThan(100)
      // A step to the side must not hand a siren to another voice.
      const ids = (list: typeof near): number[] => list.map((s) => s.id)
      expect(ids(near)).toEqual([...ids(near)].sort((a, b) => a - b))
    }
  })

  test('the ducks are on their roof from five to eleven', () => {
    for (const hour of [11, 12, 14.5, 17]) expect(quacking(hour)).toBe(0)
    for (const hour of [17.2, 20, 23.9, 0, 6, 10.5]) expect(quacking(hour)).toBeGreaterThan(0.05)
    expect(quacking(17.2)).toBeGreaterThan(quacking(23))
  })
})

describe('the switch', () => {
  test('a browser without sound says so and stays off', async () => {
    const world = { ctx: { city: new City(), loader: { base: '' } }, followables: () => [] } as unknown as World
    const s = new Sound(world.ctx, world)
    s.setVolume(1.7)
    s.setBalance(-1)
    expect([s.on, s.volume, s.balance]).toEqual([false, 1, 0])
    await expect(s.start()).rejects.toThrow()
    expect(s.on).toBe(false)
    expect(s.level('river')).toBe(0)
    s.stop()
  })
})

describe('levels', () => {
  test('a bang close by covers the faint ones for a moment, and no longer', () => {
    const m = new Masking()
    expect(m.passes(80, 10, 12)).toBe(true)
    expect(m.passes(60, 10.1, 12)).toBe(false)
    expect(m.passes(72, 10.2, 12)).toBe(true)
    expect(m.passes(60, 12.5, 12)).toBe(true)
    // In a street of Midtown at the turn of the year hundreds go up. The loud ones all come through, and never too many at once.
    const from = fromLocal(2027, 1, 1)
    const heardAt = aloft(from, from + 60000)
      .map((s) => {
        const metres = Math.hypot(s.x - 4500, s.z - 2000)
        return { at: s.ms / 1000 + metres / SPEED_OF_SOUND, level: fall(112 + 20 * Math.log10(s.inches / 4), metres) - metres / 170 }
      })
      .filter((s) => s.level > 31)
      .sort((a, b) => a.at - b.at)
    const ear = new Masking()
    const kept = heardAt.filter((s) => ear.passes(s.level, s.at, 12))
    expect(heardAt.length).toBeGreaterThan(1.6 * kept.length)
    expect(kept.length).toBeGreaterThan(40)
    expect(kept.filter((s) => s.level > 80).length).toBeGreaterThan(0.9 * heardAt.filter((s) => s.level > 80).length)
  })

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

  test('the limiter does not nod off in quiet passages: a burst is caught wherever it falls', () => {
    for (const at of [1278, 1279, 1280, 1281, 1285, 1291, 1292, 1300, 1407]) {
      const n = 4096
      const x = [0, 1].map((c) => Float32Array.from({ length: n }, (_, i) => 0.2 * Math.sin(i * (0.17 + c * 0.02)) + (i === at || i === at + 1 ? 1.9 : 0)))
      const small = [new Float32Array(n), new Float32Array(n)]
      const whole = [new Float32Array(n), new Float32Array(n)]
      const l = new Limiter(48000)
      for (let i = 0; i < n; i += 128) l.process(x.map((c) => c.subarray(i, i + 128)), small.map((c) => c.subarray(i, i + 128)))
      // In one piece the burst is always in sight, so nothing is skipped.
      new Limiter(48000).process(x, whole)
      expect(peakOf(small)).toBeLessThanOrEqual(0.8701)
      for (let i = 0; i < n; i++) expect(Math.abs(small[0]![i]! - whole[0]![i]!)).toBeLessThan(1e-6)
    }
  })
})

describe('the workshop', () => {
  const finite = (c: Clip): boolean => c.channels.every((x) => x.every(Number.isFinite))

  test.each(['wash', 'rain', 'wind', 'mains', 'tyres', 'streetcar', 'turbines', 'fans', 'refinery', 'flare', 'arc', 'pour', 'cheer', 'skates', 'siren', 'crickets', 'katydids', 'combs', 'toads', 'pebbles', 'cicadas', 'crossing', 'fountain', 'motorcycle', 'bikes'] as const)('makes a loop of %s that closes without a seam and is as loud as the others', (name) => {
    const c = cook('loop', { name }, 48000)
    expect(finite(c)).toBe(true)
    expect(Math.abs(loudness(c.channels, c.rate) - LOOP_LUFS)).toBeLessThan(0.6)
    for (const x of c.channels) expect(Math.abs(x.reduce((a, b) => a + b, 0) / x.length)).toBeLessThan(1e-5)
    for (const x of c.channels) {
      let step = 0
      for (let i = 1; i < x.length; i++) step = Math.max(step, Math.abs(x[i]! - x[i - 1]!))
      expect(Math.abs(x[0]! - x[x.length - 1]!)).toBeLessThanOrEqual(step * 1.05)
    }
  })

  test('makes the same sound twice', () => {
    const a = cook('engine', { name: 'tow' }, 24000)
    expect(cook('engine', { name: 'tow' }, 24000).channels[0]).toEqual(a.channels[0])
    expect(Math.abs(momentary(cook('gong', { seed: 0 }, 48000).channels, 24000) - LOOP_LUFS)).toBeLessThan(0.5)
  })

  const singles: readonly (readonly [string, () => Clip])[] = [
    ['tow engine', () => cook('engine', { name: 'tow' }, 48000)],
    ...(['clack', 'joint', 'hoof', 'brake', 'halt', 'mortar'] as const).map((name) => [name, () => cook(name, { seed: 1 }, 48000)] as const),
    ...(['gong', 'bell'] as const).map((name) => [name, () => cook(name, { seed: 0 }, 48000)] as const),
    ...SHOES.map((shoe) => [`${shoe} step`, () => cook('step', { shoe, seed: 1 }, 48000)] as const),
    ['shell', () => cook('shell', { seed: 1, salute: false }, 48000)],
    ['salute', () => cook('shell', { seed: 0, salute: true }, 48000)],
    ...(['crackle', 'split', 'sizzle'] as const).map((name) => [name, () => cook('stars', { name, seed: 0 }, 48000)] as const),
    ...(['wren', 'duck', 'crow', 'gull', 'nighthawk', 'swift'] as const).map((name) => [name, () => cook('bird', { name, seed: 0 }, 48000)] as const),
    ['horn', () => cook('horn', { seed: 0, brisk: false }, 48000)],
    ['short horn', () => cook('horn', { seed: 1, brisk: true }, 48000)],
    ['snare', () => cook('tap', { seed: 2 }, 48000)],
    ['cymbal', () => cook('hat', { seed: 1, open: 0 }, 48000)],
  ]
  test.each(singles)('a %s that would not upset a loudspeaker', (_, make) => {
    const c = make()
    expect(finite(c)).toBe(true)
    const [x] = c.channels
    expect(Math.abs(x!.reduce((a, b) => a + b, 0) / x!.length)).toBeLessThan(0.001)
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

  test('gives every room the answer it was meant to have', () => {
    for (const [name, answer] of [
      ['studio', 1.5],
      ['river', 0],
      ['street', 3],
      ['bridge', 4],
    ] as const) {
      const c = cook('room', { name, shorter: 1 }, 48000)
      expect(finite(c)).toBe(true)
      expect(answerOf(c.channels, 48000)).toBeCloseTo(answer, 1)
      // On a telephone the tail is cut short and the clock is slower, which must not make the place louder or quieter.
      for (const rate of [44100, 32000]) expect(answerOf(cook('room', { name, shorter: 0.6 }, rate).channels, rate)).toBeCloseTo(answer, 1)
    }
  })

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
