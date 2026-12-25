/**
 * What the guitar knows. Phrases are written out by hand, as a player learns them, because a blues made of random notes
 * from the right scale is still random notes. Time is in beats of three, pitch in semitones above the tonic at the
 * top of the treble staff's bottom line (E4 in E).
 */
import type { Mood } from './harmony'

export interface LickNote {
  /** Beats from the first downbeat of the phrase; negative for a pickup. */
  at: number
  beats: number
  pitch: number
  /** 0..1. */
  force: number
  /** Pitch gesture: [beats after the note, semitones]. */
  bend?: readonly (readonly [number, number])[]
  /** Semitones of finger vibrato. */
  shake?: number
  legato?: boolean
}

/**
 * call: the first line and its repeat, two bars. answer: one bar tucked in behind it. close: the last line, over the five
 * and four chords. turn: the last two bars, which lead round to the top.
 */
export type Role = 'call' | 'answer' | 'close' | 'turn'

export interface Lick {
  name: string
  role: Role
  moods: readonly Mood[]
  /** 0 can be muttered at three in the morning, 1 wants a full room. */
  heat: number
  notes: readonly LickNote[]
}

type Extra = Omit<LickNote, 'at' | 'beats' | 'pitch' | 'force'>
const n = (at: number, beats: number, pitch: number, force: number, extra: Extra = {}): LickNote => ({ at, beats, pitch, force, ...extra })

/** Thirds of a beat. */
const T = 1 / 3
const U = 2 / 3

/** The blue third: between minor and major, leaned on rather than hit. */
const blue = (by = 0.45): Extra => ({ bend: [[0, 0], [0.22, by]] })
/** Pushed up to pitch from below and held there. */
const push = (by: number, reach = 0.26): Extra => ({ bend: [[0, 0], [reach, by]] })
/** Pushed up, held, and let down again. */
const cry = (by: number, held: number, down: number): Extra => ({ bend: [[0, 0], [0.24, by], [held, by], [down, 0]] })
/** Slid into from a fret or two away. */
const slide = (from: number): Extra => ({ bend: [[0, from], [0.16, 0]] })
const hammer: Extra = { legato: true }

const ANY: readonly Mood[] = ['dominant', 'minor', 'dawn']
const DAY: readonly Mood[] = ['dominant', 'dawn']
const BLUE: readonly Mood[] = ['dominant', 'minor']

/** Two notes a sixth apart, moving together. */
const sixth = (at: number, beats: number, low: number, high: number, force: number, extra: Extra = {}): LickNote[] => [
  n(at, beats, low, force * 0.9, extra),
  n(at + 0.012, beats, high, force, extra),
]
/** A small chord, brushed from the low string up. */
const chord = (at: number, beats: number, pitches: readonly number[], force: number, extra: Extra = {}): LickNote[] =>
  pitches.map((p, i) => n(at + i * 0.018, beats, p, force * (1 - 0.06 * i), extra))

export const LICKS: readonly Lick[] = [
  {
    name: 'evening',
    role: 'call',
    moods: DAY,
    heat: 0.2,
    notes: [
      n(-U, T, -5, 0.5),
      n(-T, T, -3, 0.55),
      n(0, 1.8, 0, 0.72, { shake: 0.32 }),
      n(2, 0.6, 3, 0.66, blue()),
      n(2 + U, 0.3, 0, 0.5),
      n(3, 0.62, -2, 0.55),
      n(3 + U, 2.6, 0, 0.62, { shake: 0.3 }),
    ],
  },
  {
    name: 'push',
    role: 'call',
    moods: BLUE,
    heat: 0.55,
    notes: [
      n(0, 1.55, 5, 0.82, cry(2, 1.15, 1.45)),
      n(1 + U, 0.3, 3, 0.55),
      n(2, 0.6, 0, 0.62),
      n(2 + U, 0.3, -2, 0.5),
      n(3, 2.9, 0, 0.7, { shake: 0.4 }),
    ],
  },
  {
    name: 'top of the stairs',
    role: 'call',
    moods: BLUE,
    heat: 0.8,
    notes: [
      n(-T, T, 10, 0.6),
      n(0, 0.95, 12, 0.85, { shake: 0.3 }),
      n(1, 0.6, 10, 0.62),
      n(1 + U, 0.3, 12, 0.7),
      n(2, 0.6, 10, 0.66),
      n(2 + U, 0.3, 7, 0.55),
      n(3, 0.9, 5, 0.62),
      n(4, 0.62, 3, 0.66, blue(0.5)),
      n(4 + U, 2.1, 0, 0.66, { shake: 0.34 }),
    ],
  },
  {
    name: 'low talk',
    role: 'call',
    moods: ANY,
    heat: 0.1,
    notes: [
      n(0, 0.62, -12, 0.7),
      n(U, 0.14, -9, 0.55),
      n(U + 0.14, 0.2, -8, 0.4, hammer),
      n(1, 0.6, -5, 0.6),
      n(1 + U, 0.3, -2, 0.52),
      n(2, 1.25, -5, 0.6, { shake: 0.2 }),
      n(3 + T, 0.3, -7, 0.45),
      n(3 + U, 0.3, -9, 0.5, blue(0.4)),
      n(4, 2.4, -12, 0.64, { shake: 0.16 }),
    ],
  },
  {
    name: 'sixths',
    role: 'call',
    moods: DAY,
    heat: 0.35,
    notes: [
      ...sixth(0, 1.25, -5, 4, 0.6, slide(-1)),
      ...sixth(1 + T, 0.3, -7, 2, 0.46),
      ...sixth(1 + U, 0.3, -8, 0, 0.5),
      ...sixth(2, 1.5, -8, 0, 0.56),
      ...sixth(3 + U, 0.3, -7, 2, 0.46),
      ...sixth(4, 2.2, -5, 4, 0.58, slide(-1)),
    ],
  },
  {
    name: 'long gone',
    role: 'call',
    moods: ['minor'],
    heat: 0.3,
    notes: [
      n(-T, T, 7, 0.52),
      n(0, 0.95, 10, 0.7),
      n(1, 1.25, 12, 0.76, { shake: 0.34 }),
      n(2 + T, 0.3, 10, 0.55),
      n(2 + U, 0.3, 7, 0.55),
      n(3, 0.62, 7, 0.6),
      n(3 + U, 0.3, 5, 0.5),
      n(4, 0.62, 3, 0.6),
      n(4 + U, 0.3, 0, 0.5),
      n(5, 0.62, -2, 0.55),
      n(5 + U, 2, 0, 0.6, { shake: 0.26 }),
    ],
  },
  {
    name: 'half asleep',
    role: 'call',
    moods: ['minor', 'dawn'],
    heat: 0,
    notes: [
      n(0, 0.62, 0, 0.5),
      n(U, 0.3, 2, 0.42),
      n(1, 1.7, 7, 0.58, { shake: 0.2 }),
      n(3, 0.62, 5, 0.46),
      n(3 + U, 0.3, 2, 0.42),
      n(4, 2.8, 0, 0.52, { shake: 0.18 }),
    ],
  },
  {
    name: 'two and a sigh',
    role: 'call',
    moods: ['minor'],
    heat: 0.15,
    notes: [
      n(0, 0.62, 0, 0.6),
      n(U, 0.3, 3, 0.55),
      n(1, 0.62, 5, 0.62, push(0.5, 0.3)),
      n(1 + U, 0.3, 3, 0.5),
      n(2, 1.4, 0, 0.6, { shake: 0.26 }),
      n(3 + U, 0.3, -2, 0.48),
      n(4, 2, -5, 0.55, { shake: 0.22 }),
    ],
  },
  {
    name: 'morning',
    role: 'call',
    moods: ['dawn'],
    heat: 0.1,
    notes: [
      n(-T, T, -5, 0.45),
      n(0, 0.95, 0, 0.58),
      n(1, 0.62, 2, 0.5),
      n(1 + U, 0.3, 4, 0.5),
      n(2, 1.6, 7, 0.62, { shake: 0.2 }),
      n(3 + U, 0.3, 4, 0.45),
      n(4, 0.62, 2, 0.5),
      n(4 + U, 0.3, 0, 0.45),
      n(5, 2.4, -3, 0.52, { shake: 0.18 }),
    ],
  },

  {
    name: 'aside',
    role: 'answer',
    moods: ANY,
    heat: 0.3,
    notes: [n(1 + U, 0.3, 3, 0.55, blue(0.4)), n(2, 0.6, 0, 0.5), n(2 + U, 0.3, -2, 0.45), n(3, 0.95, -5, 0.5, { shake: 0.2 })],
  },
  {
    name: 'two chords',
    role: 'answer',
    moods: ['dominant'],
    heat: 0.45,
    notes: [...chord(1 + U, 0.13, [-2, 4, 7], 0.52), ...chord(2 + U, 0.13, [-2, 4, 7], 0.46), ...chord(3, 0.5, [-3, 2, 7], 0.42)],
  },
  {
    name: 'down the stairs',
    role: 'answer',
    moods: BLUE,
    heat: 0.7,
    notes: [
      n(1, 0.3, 12, 0.62),
      n(1 + T, 0.3, 10, 0.55, hammer),
      n(1 + U, 0.3, 7, 0.55),
      n(2, 0.3, 5, 0.58),
      n(2 + T, 0.3, 3, 0.5, hammer),
      n(2 + U, 0.3, 0, 0.5),
      n(3, 0.3, -2, 0.5),
      n(3 + T, 1, 0, 0.55, { shake: 0.24 }),
    ],
  },
  {
    name: 'from the cellar',
    role: 'answer',
    moods: DAY,
    heat: 0.4,
    notes: [
      n(2, 0.3, -12, 0.6),
      n(2 + T, 0.15, -9, 0.52),
      n(2 + T + 0.15, 0.17, -8, 0.4, hammer),
      n(2 + U, 0.3, -5, 0.52),
      n(3, 0.3, -3, 0.55),
      n(3 + T, 0.3, -5, 0.48),
      n(3 + U, 0.4, -2, 0.52),
    ],
  },

  {
    name: 'tell it',
    role: 'close',
    moods: ANY,
    heat: 0.2,
    notes: [
      n(-T, T, 5, 0.52),
      n(0, 1.25, 7, 0.72, { shake: 0.3 }),
      n(1 + T, 0.3, 5, 0.52),
      n(1 + U, 0.3, 3, 0.55, blue(0.35)),
      n(2, 0.6, 5, 0.58),
      n(2 + U, 0.3, 3, 0.5),
      n(3, 0.9, 0, 0.56),
      n(4, 0.95, 5, 0.64),
      n(5, 0.62, 3, 0.56),
      n(5 + U, 0.3, 0, 0.5),
      n(6, 0.3, -2, 0.5),
      n(6 + T, 1.35, 0, 0.6, { shake: 0.3 }),
    ],
  },
  {
    name: 'shout',
    role: 'close',
    moods: BLUE,
    heat: 0.65,
    notes: [
      n(0, 1.55, 10, 0.92, { ...push(2, 0.3), shake: 0.4 }),
      n(1 + U, 0.3, 10, 0.62),
      n(2, 0.6, 7, 0.62),
      n(2 + U, 0.3, 10, 0.6),
      n(3, 0.95, 7, 0.66, { shake: 0.2 }),
      n(4, 1.25, 5, 0.8, push(2, 0.3)),
      n(5 + T, 0.3, 5, 0.55),
      n(5 + U, 0.3, 3, 0.55),
      n(6, 1.6, 0, 0.7, { shake: 0.42 }),
    ],
  },
  {
    name: 'let it go',
    role: 'close',
    moods: ['minor', 'dawn'],
    heat: 0,
    notes: [
      n(0, 0.95, 0, 0.52),
      n(1, 1.6, 8, 0.6, { shake: 0.2 }),
      n(3, 0.95, 7, 0.5),
      n(4, 0.62, 5, 0.52),
      n(4 + U, 0.3, 3, 0.46),
      n(5, 0.95, 2, 0.48),
      n(6, 1.8, -1, 0.52, { shake: 0.16 }),
    ],
  },

  {
    name: 'walk down',
    role: 'turn',
    moods: DAY,
    heat: 0.35,
    notes: [
      n(0, 0.9, 0, 0.6),
      ...[1, 2, 3].flatMap((beat) =>
        [0, 1, 2].flatMap((third) => [n(beat + third * T, 0.3, -1 - beat, 0.5 - 0.05 * third), n(beat + third * T + 0.01, 0.3, 0, 0.42 - 0.05 * third)]),
      ),
      n(4, 0.95, -5, 0.52),
      n(4.01, 0.95, 0, 0.5),
      ...chord(5 + T, 0.28, [-12, -6, -4, 0], 0.5),
      ...chord(5 + U, 1.7, [-13, -7, -5, -1], 0.56),
    ],
  },
  {
    name: 'climb back',
    role: 'turn',
    moods: ANY,
    heat: 0.15,
    notes: [
      n(2, 0.3, -12, 0.55),
      n(2 + T, 0.15, -9, 0.5),
      n(2 + T + 0.15, 0.17, -8, 0.36, hammer),
      n(2 + U, 0.3, -5, 0.5),
      n(3, 0.3, -3, 0.52),
      n(3 + T, 0.3, -2, 0.5),
      n(3 + U, 0.3, -1, 0.5),
      n(4, 0.95, 0, 0.58, { shake: 0.2 }),
      ...chord(5 + U, 1.6, [-13, -7, -5, -1], 0.46),
    ],
  },
  {
    name: 'one chord',
    role: 'turn',
    moods: ANY,
    heat: 0,
    notes: [...chord(5 + U, 2.1, [-13, -7, -2, 2], 0.42)],
  },
  {
    name: 'dark stairs',
    role: 'turn',
    moods: ['minor'],
    heat: 0.2,
    notes: [
      n(0, 0.62, 0, 0.55),
      n(U, 0.3, -2, 0.48),
      n(1, 0.62, -2, 0.5),
      n(1 + U, 0.3, -4, 0.46),
      n(2, 1.6, -5, 0.55, { shake: 0.22 }),
      ...chord(5 + U, 1.9, [-13, -7, -2, 2], 0.4),
    ],
  },
]

/** Auld Lang Syne (traditional, 18th century), for the first minutes of the first of January on Beale Street. */
export const AULD_LANG_SYNE: Lick = {
  name: 'auld lang syne',
  role: 'call',
  moods: ANY,
  heat: 0,
  notes: [
    n(-1, 0.9, -5, 0.6),
    n(0, 1.5, 0, 0.72, { shake: 0.2 }),
    n(1 + U, 0.3, 0, 0.55),
    n(2, 0.9, 0, 0.62),
    n(3, 0.9, 4, 0.66, slide(-1)),
    n(4, 1.5, 2, 0.68, { shake: 0.2 }),
    n(5 + U, 0.3, 0, 0.55),
    n(6, 0.9, 2, 0.62),
    n(7, 0.9, 4, 0.66),
    n(8, 1.5, 0, 0.68),
    n(9 + U, 0.3, 0, 0.55),
    n(10, 0.9, 4, 0.66),
    n(11, 0.9, 7, 0.72),
    n(12, 2.9, 9, 0.8, { shake: 0.34 }),
  ],
}
