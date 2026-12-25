/**
 * The city writes the music. `compose` turns one bar and what the city is doing during it into notes, and nothing else:
 * the same bar of the same evening always gives the same notes.
 */
import { clamp, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { rng } from './synth/core'
import { STRINGS, type GuitarNote } from './synth/guitar'
import { chordAt, keyOf, moodOf, tones, type Chord, type Mood } from './harmony'
import { AULD_LANG_SYNE, LICKS, type Lick, type LickNote, type Role } from './licks'
import { BEATS, FORM, type Bar } from './tempo'

/** One aircraft passing a height, touching down or leaving the ground inside the bar. */
export interface Flight {
  /** 0..4. */
  beat: number
  /** 0 on the ground .. 1 about three kilometres up. */
  height: number
  /** -1 in the west .. 1 in the east. */
  pan: number
  /** Coming down, going up. */
  descending: boolean
  /** Wheels on or off the runway. */
  ground: boolean
}

/** What the city is doing during a bar. */
export interface Moment {
  hour: number
  /** River stage in feet, and feet a day it is rising (or falling, below zero). */
  stage: number
  rising: number
  /** 0..1: a tow at the bridges. */
  tow: number
  /** 0..1: a train on the old bridges. */
  train: number
  /** 0..1: how busy the railways are. */
  rails: number
  /** 0..1. */
  traffic: number
  flights: readonly Flight[]
  /** 0..1 of the city without power. */
  outage: number
  /** 0..1: people out on Beale Street. */
  crowd: number
  /** The first minutes of a new year, with a party on. */
  newYear: boolean
  /** The guitar has the floor to itself and may not leave it empty. */
  lead: boolean
}

export type Part = 'bass' | 'kick' | 'tap' | 'swirl' | 'rim' | 'hat' | 'open' | 'foot' | 'shaker' | 'vibes'

export interface Note {
  part: Part
  /** Beats from the start of the bar, already a little off the grid, as hands are. */
  beat: number
  beats: number
  /** MIDI number, 0 for the drums. */
  midi: number
  force: number
  pan: number
}

/** What the organ holds from a beat on; no keys means hands off. */
export interface Hold {
  beat: number
  keys: readonly number[]
  /** Foot on the swell pedal, 0..1. */
  swell: number
}

export interface Phrase {
  name: string
  /** Beats from the start of the bar to time zero of the notes; negative when the phrase starts with a pickup. */
  beat: number
  /** Seconds and MIDI numbers, ready for the guitar. */
  notes: readonly GuitarNote[]
  /** Seconds, tail included. */
  seconds: number
}

export interface Music {
  bar: Bar
  /** Seconds a beat. */
  beat: number
  key: number
  mood: Mood
  notes: readonly Note[]
  organ: readonly Hold[]
  phrase: Phrase | null
}

const T = 1 / 3
const U = 2 / 3

export function compose(bar: Bar, m: Moment): Music {
  const beat = bar.length / 1000 / BEATS
  const mood = moodIn(bar, m)
  const key = keyOf(m.stage)
  const stop = stopTime(bar, m, mood)
  const notes = [...bassLine(bar, m, mood, key, stop), ...drums(bar, m, mood, stop), ...cymbals(bar, m, stop), ...bars(bar, m, mood, key)]
  // Nobody hits the grid. The backbeat lies furthest back, the way Memphis rhythm sections play it.
  const r = rng(bar.id * 13 + 5)
  for (const n of notes) n.beat += ((LATE[n.part] ?? 0) + (r() - 0.5) * 0.012) / beat
  notes.sort((a, b) => a.beat - b.beat)
  return { bar, beat, key, mood, notes, organ: organ(bar, m, mood, key, stop), phrase: guitar(bar, m, mood, key, beat) }
}

const moodIn = (bar: Bar, m: Moment): Mood => (m.newYear ? 'toast' : moodOf(m.hour, bar.chorus))

/** Seconds behind the beat. */
const LATE: Partial<Record<Part, number>> = { bass: 0.009, tap: 0.017, rim: 0.015, kick: 0.003, vibes: 0.01, hat: 0.002, foot: 0.012, shaker: -0.002 }

/** Once in a while, on a busy night, the band drops out for the first four bars and leaves the guitar alone with the downbeats. */
function stopTime(bar: Bar, m: Moment, mood: Mood): boolean {
  return bar.place < 4 && mood === 'dominant' && m.crowd > 0.45 && hash01(bar.chorus, 21) < 0.22
}

type Step = readonly [beat: number, beats: number, semitones: number, force: number]

/** MIDI number of the lowest note on the bass. */
const LOWEST = 26

/** Bass lines from resting to walking, as distances above the root of the chord. `A` marks the step that leads into the next chord. */
const A = 99
const REST: readonly (readonly Step[])[] = [
  [[0, 3.7, 0, 0.76]],
  [
    [0, 3.4, 0, 0.76],
    [3 + U, 0.3, A, 0.5],
  ],
  [
    [0, 1.75, 0, 0.76],
    [2, 1.7, 0, 0.56],
  ],
]
const EASY: readonly (readonly Step[])[] = [
  [
    [0, 1.6, 0, 0.78],
    [1 + U, 0.28, 0, 0.42],
    [2, 1.3, 7, 0.62],
    [3 + U, 0.3, A, 0.55],
  ],
  [
    [0, 1.9, 0, 0.78],
    [2, 0.95, -5, 0.62],
    [3, 0.62, -3, 0.56],
    [3 + U, 0.3, A, 0.56],
  ],
  [
    [0, 1.6, 0, 0.78],
    [1 + U, 0.28, 7, 0.5],
    [2, 0.95, 10, 0.6],
    [3, 0.62, 7, 0.56],
    [3 + U, 0.3, A, 0.54],
  ],
]
const WALK: readonly (readonly Step[])[] = [
  [
    [0, 0.94, 0, 0.78],
    [1, 0.94, 4, 0.66],
    [2, 0.94, 7, 0.7],
    [3, 0.62, 9, 0.64],
    [3 + U, 0.3, A, 0.56],
  ],
  [
    [0, 0.94, 0, 0.78],
    [1, 0.62, 12, 0.66],
    [1 + U, 0.28, 10, 0.5],
    [2, 0.94, 9, 0.66],
    [3, 0.62, 7, 0.62],
    [3 + U, 0.3, A, 0.56],
  ],
  [
    [0, 0.94, 0, 0.78],
    [1, 0.94, 7, 0.64],
    [2, 0.62, 9, 0.66],
    [2 + U, 0.28, 10, 0.5],
    [3, 0.94, A, 0.66],
  ],
]

function bassLine(bar: Bar, m: Moment, mood: Mood, key: number, stop: boolean): Note[] {
  // The lowest string is tuned down to D: anything that would fall below it is played an octave up.
  const note = (beat: number, beats: number, midi: number, force: number): Note => ({ part: 'bass', beat, beats, midi: midi < LOWEST ? midi + 12 : midi, force, pan: 0 })
  const here = chordAt(mood, bar.chorus, bar.place, 0)
  const half = chordAt(mood, bar.chorus, bar.place, 2)
  const next = bar.place === FORM - 1 ? { ...here, root: 0 } : chordAt(mood, bar.chorus, bar.place + 1, 0)
  const root = (c: Chord): number => key + c.root
  if (stop) return [note(0, 0.55, root(here), 0.86)]
  // A rising river climbs into the next chord, a falling one comes down on it.
  const lead = (from: number): number => (next.root === from ? (m.rising >= 0 ? -5 : -2) : next.root - from + (m.rising >= 0 ? -1 : 1))
  if (half !== here) {
    const step = next.root === half.root ? -5 : next.root - half.root + (m.rising >= 0 ? -1 : 1)
    return [note(0, 1.75, root(here), 0.76), note(2, 1.5, root(half), 0.68), note(3 + U, 0.3, root(half) + step, 0.52)]
  }
  const r = rng(bar.id * 7 + 1)
  // High water moves more than low; a tow at the bridges sets the whole line walking.
  const moving = 0.12 + 0.34 * smoothstep(-6, 40, m.stage) + 0.62 * m.tow + 0.3 * (r() - 0.5)
  const lines = moving > 0.62 ? WALK : moving > 0.3 ? EASY : REST
  const line = lines[Math.floor(r() * lines.length)]!
  const minor = here.quality === 'minor'
  return line.map(([beat, beats, s, force]) => {
    const step = s === A ? lead(here.root) : minor && s === 4 ? 3 : minor && s === 9 ? 8 : s
    return note(beat, beats, root(here) + step, clamp(force + 0.1 * (r() - 0.5) + 0.08 * m.tow))
  })
}

function drums(bar: Bar, m: Moment, mood: Mood, stop: boolean): Note[] {
  const out: Note[] = []
  const r = rng(bar.id * 17 + 3)
  const hit = (part: Part, beat: number, force: number): void => void out.push({ part, beat, beats: 0, midi: 0, force: clamp(force * (0.92 + 0.16 * r())), pan: 0 })
  if (stop) {
    hit('kick', 0, 0.8)
    hit('tap', 0, 0.62)
    if (bar.place === 3) for (const b of [2, 2 + U, 3, 3 + T, 3 + U]) hit('tap', b, 0.3 + 0.12 * (b - 2))
    return out
  }
  const sleepy = mood === 'minor' ? 1 : 0
  const life = clamp(0.3 + 0.7 * m.rails)
  // Brushes go round for as long as anything runs on rails.
  for (let b = 0; b < BEATS; b++) hit('swirl', b, (0.42 + 0.16 * life) * (b % 2 ? 1 : 0.8) * (1 - 0.45 * m.train))
  hit('kick', 0, 0.6)
  if (r() < 0.55 - 0.3 * sleepy) hit('kick', 2, 0.42)
  if (r() < 0.32 - 0.2 * sleepy) hit('kick', 1 + U, 0.34)
  if (sleepy) {
    if (bar.place % 2 === 1 || r() < 0.4) hit('rim', 3, 0.42)
  } else {
    hit('tap', 1, 0.42 + 0.12 * life)
    hit('tap', 3, 0.46 + 0.12 * life)
    if (r() < 0.3) hit('tap', 3 + U, 0.2)
  }
  if (bar.place === FORM - 1) for (const b of [2 + U, 3 + T, 3 + U]) hit('tap', b, 0.2 + 0.06 * (b - 2))
  if (m.train > 0.06) {
    // A train on the bridge: the snare takes up its chug, two swung strokes to every half beat, and swells as it comes.
    for (let b = 0; b < BEATS; b++) {
      hit('tap', b, 0.3 * m.train)
      hit('tap', b + T, 0.2 * m.train)
      hit('tap', b + 0.5, 0.78 * m.train)
      hit('tap', b + 0.5 + T, 0.24 * m.train)
      hit('kick', b, 0.62 * m.train)
      if (m.train > 0.55 && r() < 0.5) hit('kick', b + 0.5 + T, 0.3 * m.train)
    }
  }
  return out
}

function cymbals(bar: Bar, m: Moment, stop: boolean): Note[] {
  const out: Note[] = []
  const r = rng(bar.id * 19 + 7)
  const t = m.traffic
  const hit = (part: Part, beat: number, force: number, pan = 0): void => void out.push({ part, beat, beats: 0, midi: 0, force: clamp(force * (0.86 + 0.28 * r())), pan })
  if (t > 0.05) for (const b of [1, 3]) hit('foot', b, 0.24 + 0.3 * smoothstep(0.05, 0.4, t))
  if (stop) return out
  // Empty streets leave the cymbals alone. Then come the long and the short of each beat, and at rush hour every third of it.
  const ride = smoothstep(0.16, 0.45, t)
  const full = smoothstep(0.58, 1, t)
  for (let b = 0; b < BEATS; b++) {
    if (ride > 0.05) hit('hat', b, 0.42 * ride * (b % 2 ? 1.15 : 0.9))
    if (ride > 0.25 || r() < ride) hit('hat', b + U, 0.27 * ride + 0.05)
    if (full > 0.05 && r() < 0.35 + 0.65 * full) hit('hat', b + T, 0.24 * full)
  }
  if (t > 0.6) {
    const s = smoothstep(0.6, 1.05, t)
    for (let b = 0; b < BEATS; b++) for (const [k, f] of [[0, 0.4], [T, 0.2], [U, 0.55]] as const) hit('shaker', b + k, (0.25 + 0.75 * s) * f)
  }
  if (t > 0.3 && bar.place % 4 === 3 && r() < 0.5) hit('open', 3 + U, 0.3)
  return out
}

/** The vibraphone: each aircraft plays the note its height stands for, picked from the chord of the moment. */
function bars(bar: Bar, m: Moment, mood: Mood, key: number): Note[] {
  const out: Note[] = []
  const taken = new Set<number>()
  for (const f of m.flights) {
    let slot = Math.round(clamp(f.beat, 0, BEATS - 0.01) / T)
    while (taken.has(slot) && slot < BEATS * 3 + 6) slot++
    taken.add(slot)
    const beat = slot * T
    const chord = chordAt(mood, bar.chorus, bar.place, Math.min(3, beat))
    const ladder = rungs(chord, key + 36, key + 61)
    const i = Math.round(clamp(f.height) * (ladder.length - 1))
    const force = f.ground ? 0.56 : 0.34 + 0.12 * (1 - f.height)
    out.push({ part: 'vibes', beat, beats: 5, midi: ladder[i]!, force, pan: f.pan })
    if (f.ground) {
      // Wheels down is two notes falling home, wheels up two notes rising.
      const j = clamp(i + (f.descending ? -1 : 1) * 2, 0, ladder.length - 1)
      out.push({ part: 'vibes', beat: beat + (f.descending ? U : T), beats: 5, midi: ladder[j]!, force: 0.42, pan: f.pan })
    }
  }
  return out
}

/** Every note of a chord between two pitches. */
function rungs(chord: Chord, low: number, high: number): number[] {
  const out: number[] = []
  const set = new Set(tones(chord))
  for (let p = low; p <= high; p++) if (set.has((((p - low) % 12) + 12) % 12)) out.push(p)
  return out
}

function organ(bar: Bar, m: Moment, mood: Mood, key: number, stop: boolean): Hold[] {
  // A Hammond needs mains. As districts go dark it thins, and past two thirds of the city there is nobody left on the wheel.
  if (m.outage > 0.66) return [{ beat: 0, keys: [], swell: 0 }]
  // The pedal follows the shape of the chorus: it leans in towards the ninth bar and settles again.
  const shape = 0.55 + 0.3 * Math.sin((Math.PI * (bar.place + 0.5)) / FORM) + 0.15 * hash01(bar.chorus, bar.place, 31)
  const hands = (c: Chord): number[] => c.hands.map((s) => key + 24 + s)
  const here = chordAt(mood, bar.chorus, bar.place, 0)
  const half = chordAt(mood, bar.chorus, bar.place, 2)
  if (stop) return [{ beat: 0, keys: hands(here), swell: 0.8 }, { beat: 0.5, keys: [], swell: 0.8 }]
  const out: Hold[] = [{ beat: 0, keys: hands(here), swell: shape }]
  if (half !== here) out.push({ beat: 2, keys: hands(half), swell: shape })
  return out
}

/** Bars of the form in which each kind of phrase may begin. */
const CUES: Readonly<Record<number, Role>> = { 0: 'call', 2: 'answer', 4: 'call', 6: 'answer', 8: 'close', 10: 'turn' }

/** Which phrase the guitar starts in a bar, if any. Silence is the usual answer, and more so the emptier the street. */
function phraseFor(bar: Bar, m: Moment, mood: Mood): Lick | null {
  if (mood === 'toast' && bar.place < 4) return bar.place ? null : AULD_LANG_SYNE
  const role = CUES[bar.place]
  if (!role) return null
  const c = clamp(m.crowd)
  // Left alone with the downbeats the guitar has to speak up, and to answer itself before the drums lead back in.
  const alone = bar.place < 4 && stopTime({ ...bar, place: 0 }, m, mood)
  const again = bar.place === 4 || bar.place === 6
  const chance = {
    call: again ? 0.12 + 0.8 * smoothstep(0.08, 0.5, c) : 0.42 + 0.55 * smoothstep(0, 0.35, c),
    answer: 0.72 * smoothstep(0.3, 0.85, c),
    close: 0.4 + 0.55 * smoothstep(0, 0.4, c),
    turn: 0.5 + 0.4 * c,
  }[role]
  if (!alone && hash01(bar.id, 41) > (m.lead ? 0.6 + 0.4 * chance : chance)) return null
  // The second line of a blues says the first one again.
  const heat = stopTime({ ...bar, place: 0 }, m, mood) && role === 'call' ? 1 : c
  return pickLick(role, heat, mood, bar.chorus, role === 'answer' ? bar.place : 0, m.lead)
}

/** `now`: only phrases that speak up at once, not those that begin with a rest. */
function pickLick(role: Role, crowd: number, mood: Mood, chorus: number, salt: number, now = false): Lick | null {
  const fit = LICKS.filter((l) => l.role === role && l.moods.includes(mood === 'toast' ? 'dominant' : mood) && l.heat <= crowd + 0.22 && (!now || l.notes[0]!.at < 2))
  if (!fit.length) return null
  // Hotter phrases come forward as the room fills.
  const weight = (l: Lick): number => 1 / (0.12 + Math.abs(l.heat - crowd))
  let x = hash01(chorus, 42, salt) * fit.reduce((s, l) => s + weight(l), 0)
  for (const l of fit) if ((x -= weight(l)) <= 0) return l
  return fit[fit.length - 1]!
}

function guitar(bar: Bar, m: Moment, mood: Mood, key: number, beat: number): Phrase | null {
  const lick = phraseFor(bar, m, mood) ?? (m.lead ? thumb(bar, mood, handsFull(bar, m, mood), handsWanted(bar, m)) : null)
  return lick && phrased(lick, bar, m, mood, key, beat)
}

/**
 * The phrases are written over the tonic. Where the chord under them has moved on, a few notes have to move with it, as a player's
 * fingers do without being asked: a half step off, held for a beat, is the difference between blue and wrong.
 */
function fitted(notes: readonly LickNote[], chord: (beat: number) => Chord): LickNote[] {
  return notes.map((n, i) => {
    const c = chord(Math.max(0, n.at))
    // Where the finger comes to rest. Less than a half step is only colour.
    const push = n.bend?.find(([, by]) => Math.abs(by) >= 1 && by !== n.bend![0]![1])?.[1] ?? 0
    const on = (((Math.round(n.pitch + push) - c.root) % 12) + 12) % 12
    const held = n.beats > 0.9
    let by = 0
    if (c.root === 5) {
      // Over the fourth its seventh takes the place of its major seventh, and over the minor fourth the third goes down too.
      if (on === 11 || (on === 4 && c.quality === 'minor')) by = -1
      // Over the fifth the tonic may pass but not stay: down to the third.
    } else if (c.root === 7) by = on === 5 && held ? -1 : 0
    else if (c.root === 2) by = on === 6 ? 1 : 0
    // Over the flat sixth its own root when coming from below, its seventh when coming from above.
    else if (c.root === 8 && on === 11 && held) by = i && notes[i - 1]!.pitch > n.pitch ? -1 : 1
    if (!by) return n
    return push ? { ...n, bend: n.bend!.map(([t, v]) => [t, v === push ? v + by : v] as const) } : { ...n, pitch: n.pitch + by }
  })
}

/** A lick as this guitarist plays it in this bar. */
function phrased(lick: Pick<Lick, 'name' | 'notes'>, bar: Bar, m: Moment, mood: Mood, key: number, beat: number): Phrase {
  const r = rng(bar.id * 23 + 9)
  const tonic = key + 36
  const first = Math.min(...lick.notes.map((n) => n.at))
  const loud = 0.86 + 0.18 * m.crowd
  // Behind the beat by a breath, the same breath for the whole phrase.
  const lean = 0.012 + 0.014 * r()
  const over = fitted(lick.notes, (at) => chordAt(mood, bar.chorus, bar.place + Math.floor(at / BEATS), at % BEATS))
  const notes = fret(over, tonic, (n) => ({
    at: (n.at - first) * beat + lean + 0.007 * (r() - 0.5),
    hold: n.beats * beat * 0.97,
    force: clamp(n.force * loud * (0.94 + 0.12 * r()), 0.12, 1),
    ...(n.bend ? { bend: n.bend.map(([t, s]) => [t * beat, s] as const) } : {}),
    ...(n.shake ? { vibrato: n.shake * (0.85 + 0.3 * r()) } : {}),
    ...(n.legato ? { legato: true } : {}),
  }))
  const end = Math.max(...notes.map((n) => n.at + n.hold))
  return { name: lick.name, beat: first, notes, seconds: end + LETTING_GO }
}

/** Seconds in which a phrase may ring on after its last note. */
export const LETTING_GO = 0.9

/** What is left of a phrase for a guitarist who can only come in `from` so many beats after the downbeat. */
export function comeIn(p: Phrase, beat: number, from: number): Phrase | null {
  const notes = p.notes.filter((n) => p.beat + n.at / beat >= from)
  if (!notes.length) return null
  // On a beat, not between two.
  const start = Math.floor(p.beat + notes[0]!.at / beat)
  const late = (start - p.beat) * beat
  return { ...p, beat: start, notes: notes.map((n) => ({ ...n, at: n.at - late })), seconds: p.seconds - late }
}

/**
 * What a guitarist who was resting and is suddenly alone can still make of a bar: the rest of the phrase that belongs in it, or
 * else thumb and chords from the next beat. `from` is the first beat he can reach.
 */
export function joinIn(bar: Bar, m: Moment, from: number): Music | null {
  const music = compose(bar, m)
  const { beat, key, mood, phrase } = music
  const rest = phrase && comeIn(phrase, beat, from)
  if (rest && rest.beat <= from + 1) return { ...music, notes: [], organ: [], phrase: rest }
  const lick = from < BEATS && thumb(bar, mood, 0, handsWanted(bar, m))
  const own = lick && comeIn(phrased(lick, bar, m, mood, key, beat), beat, from)
  return own || rest ? { ...music, notes: [], organ: [], phrase: own || rest } : null
}

/** Beats of this bar for which both hands are still busy with a phrase that began one bar ago, or up to three. */
function handsFull(bar: Bar, m: Moment, mood: Mood): number {
  let free = 0
  for (let back = 1; back <= Math.min(bar.place, 3); back++) {
    const before = phraseFor({ ...bar, id: bar.id - back, place: bar.place - back }, m, mood)
    if (before) free = Math.max(free, Math.max(...before.notes.map((n) => n.at + n.beats * 0.6)) - BEATS * back)
  }
  return free
}

/** Beat of this bar at which they are wanted again, for what leads into a phrase that begins in the next. */
function handsWanted(bar: Bar, m: Moment): number {
  const place = (bar.place + 1) % FORM
  const next = { ...bar, id: bar.id + 1, place, chorus: place ? bar.chorus : bar.chorus + 1 }
  return BEATS + Math.min(0, ...(phraseFor(next, m, moodIn(next, m))?.notes.map((n) => n.at) ?? []))
}

/** With nobody else in the room the thumb keeps the bass going and the fingers answer on two and four. */
function thumb(bar: Bar, mood: Mood, free: number, wanted: number): Pick<Lick, 'name' | 'notes'> | null {
  const notes = [0, 2].flatMap((b): LickNote[] => {
    const c = chordAt(mood, bar.chorus, bar.place, b)
    const root = c.root > 7 ? c.root - 36 : c.root - 24
    const low = b && c === chordAt(mood, bar.chorus, bar.place, 0) ? (root < -16 ? root + 7 : root - 5) : root
    return [{ at: b, beats: 1.2, pitch: Math.max(-24, low), force: b ? 0.4 : 0.5 }, ...c.hands.map((h) => ({ at: b + 1, beats: 0.34, pitch: h - 12, force: 0.26 }))]
  })
  const left = notes.filter((n) => n.at >= free && n.at + 0.3 <= wanted)
  return left.length ? { name: 'thumb', notes: left } : null
}

/** Finds a string for every note: the usual one for its pitch, further down when a higher note already has it. */
function fret(notes: readonly LickNote[], tonic: number, play: (n: LickNote) => Omit<GuitarNote, 'midi' | 'string'>): GuitarNote[] {
  const out: GuitarNote[] = []
  let last = 3
  for (let i = 0; i < notes.length; ) {
    let j = i + 1
    // Notes within a sixteenth of a beat of each other are one stroke across several strings.
    while (j < notes.length && !notes[j]!.legato && notes[j]!.at - notes[i]!.at < 0.07) j++
    const group = notes.slice(i, j).sort((a, b) => b.pitch - a.pitch)
    let above: number = STRINGS.length
    for (const n of group) {
      const midi = tonic + n.pitch
      const usual = midi >= 67 ? 5 : midi >= 62 ? 4 : midi >= 57 ? 3 : midi >= 52 ? 2 : midi >= 47 ? 1 : 0
      const string = n.legato ? last : Math.max(0, Math.min(usual, above - 1))
      above = string
      last = string
      out.push({ ...play(n), midi, string })
    }
    i = j
  }
  return out.sort((a, b) => a.at - b.at)
}
