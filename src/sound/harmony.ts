/** Key and changes. Everything is counted in semitones above the tonic, so the river can move the whole band. */
import { clamp, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { FORM } from './tempo'

/** The lowest E on a bass. */
const E1 = 28

/**
 * The river tunes the band: E at the levels it keeps for most of the year, a semitone up for every twelve feet of water.
 * D at the record low, G at the crest of 2011.
 */
export const keyOf = (stageFt: number): number => E1 + clamp(Math.round((stageFt - 12) / 12), -2, 3)

/**
 * dominant: plain blues sevenths, for the day and evening. minor: the small hours.
 * dawn: gospel changes, with the fourth turning minor on its way home. toast: the first minutes of a new year.
 */
export type Mood = 'dominant' | 'minor' | 'dawn' | 'toast'

export function moodOf(hour: number, chorus: number): Mood {
  // The change of mood is spread over an hour, chorus by chorus, rather than thrown like a switch.
  const small = smoothstep(0.4, 1.6, hour) * (1 - smoothstep(4.2, 5, hour))
  const dawn = smoothstep(4.6, 5.4, hour) * (1 - smoothstep(7, 8, hour))
  const h = hash01(chorus, 11)
  if (dawn > h) return 'dawn'
  return small > h ? 'minor' : 'dominant'
}

export type Quality = 'seventh' | 'minor' | 'sixth' | 'triad'

export interface Chord {
  /** Semitones above the tonic, 0..11. */
  root: number
  quality: Quality
  /** Two or three notes for the organ, semitones above the tonic an octave and more below middle C's octave. */
  hands: readonly number[]
}

// Voicings move as little as they can from chord to chord: that is what makes a held organ sound led and not switched.
const I7: Chord = { root: 0, quality: 'seventh', hands: [4, 7, 10] }
const IV7: Chord = { root: 5, quality: 'seventh', hands: [3, 9, 12] }
const V7: Chord = { root: 7, quality: 'seventh', hands: [5, 7, 11] }
const VI7: Chord = { root: 9, quality: 'seventh', hands: [1, 7, 11] }
const II7: Chord = { root: 2, quality: 'minor', hands: [2, 5, 9] }
const i7: Chord = { root: 0, quality: 'minor', hands: [3, 7, 10] }
const iv7: Chord = { root: 5, quality: 'minor', hands: [3, 8, 12] }
const bVI7: Chord = { root: 8, quality: 'seventh', hands: [6, 8, 12] }
const I6: Chord = { root: 0, quality: 'sixth', hands: [4, 7, 9] }
const IV: Chord = { root: 5, quality: 'triad', hands: [5, 9, 12] }
const iv6: Chord = { root: 5, quality: 'minor', hands: [5, 8, 12] }
const vi7: Chord = { root: 9, quality: 'minor', hands: [4, 7, 12] }

/** Two chords a bar: the first and second half. */
type Changes = readonly (readonly [Chord, Chord])[]

const plain: Changes = [
  [I7, I7],
  [IV7, IV7],
  [I7, I7],
  [I7, I7],
  [IV7, IV7],
  [IV7, IV7],
  [I7, I7],
  [I7, I7],
  [V7, V7],
  [IV7, IV7],
  [I7, I7],
  [I7, V7],
]
/** The way round that jump-blues bands took: through the sixth and the second. */
const uptown: Changes = [
  [I7, I7],
  [IV7, IV7],
  [I7, I7],
  [I7, I7],
  [IV7, IV7],
  [IV7, iv7],
  [I7, I7],
  [VI7, VI7],
  [II7, II7],
  [V7, V7],
  [I7, IV7],
  [I7, V7],
]
const small: Changes = [
  [i7, i7],
  [i7, i7],
  [i7, i7],
  [i7, i7],
  [iv7, iv7],
  [iv7, iv7],
  [i7, i7],
  [i7, i7],
  [bVI7, bVI7],
  [V7, V7],
  [i7, i7],
  [i7, V7],
]
const church: Changes = [
  [I6, I6],
  [IV, IV],
  [I6, I6],
  [I6, I6],
  [IV, IV],
  [iv6, iv6],
  [I6, I6],
  [vi7, vi7],
  [II7, II7],
  [V7, V7],
  [I6, IV],
  [I6, V7],
]

/** Auld Lang Syne has chords of its own. The blues takes over again where its first line ends. */
const toast: Changes = [[I6, I6], [V7, V7], [I7, I7], [IV, IV], ...plain.slice(4)]

export function changes(mood: Mood, chorus: number): Changes {
  if (mood === 'toast') return toast
  if (mood === 'minor') return small
  if (mood === 'dawn') return church
  return hash01(chorus, 12) < 0.3 ? uptown : plain
}

/** Chord at a beat of a bar. */
export function chordAt(mood: Mood, chorus: number, place: number, beat: number): Chord {
  return changes(mood, chorus)[((place % FORM) + FORM) % FORM]![beat < 2 ? 0 : 1]
}

/** Notes that sit well over a chord, for whoever only has one note to play: its own tones and the ninth. */
export function tones(c: Chord): number[] {
  const third = c.quality === 'minor' ? 3 : 4
  const top = c.quality === 'sixth' || c.quality === 'triad' ? 9 : 10
  return [0, 2, third, 7, top].map((s) => (c.root + s) % 12).sort((a, b) => a - b)
}
