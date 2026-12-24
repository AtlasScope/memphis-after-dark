/** An electric bass with old flat-wound strings, played with the fingers: all weight and very little twang. */
import { Biquad, Saturator, TAU, edges, midiHz, type Clip } from './core'
import { playString, type StringMake } from './string'

export const BASS_STRINGS = [28, 33, 38, 43] as const

export interface BassNote {
  midi: number
  force: number
  /** Seconds the note is held before the hand stops it. */
  hold: number
}

export function bass(note: BassNote, rate: number, seed: number): Clip {
  // Notes are taken low on the thick strings, up to the seventh fret: that is where the warmth is.
  const open = BASS_STRINGS.find((s) => note.midi - s <= 7) ?? BASS_STRINGS[3]
  const make: StringMake = {
    ring: 5.6,
    ref: 28,
    ringSlope: 0.75,
    dull: 0.38,
    open: Math.min(open, note.midi),
    pickAt: 0.24,
    pickupAt: 0.17,
    edge: 1.1,
    scrape: 0.05,
    stop: 0.13,
  }
  const length = Math.min(note.hold + 0.45, 6)
  const x = playString([{ at: 0, midi: note.midi, force: note.force, hold: note.hold }], length, rate, seed, make)
  // A little of the plain fundamental underneath, moving with the string.
  const w = (TAU * midiHz(note.midi)) / rate
  const fade = Math.exp(-1 / (1.5 * rate))
  let g = 0.16 * (0.4 + 0.6 * note.force)
  for (let i = 0; i < x.length; i++) {
    const rise = Math.min(1, i / (0.012 * rate))
    if (i > note.hold * rate) g *= Math.exp(-1 / (0.045 * rate))
    x[i]! += Math.sin(w * i) * g * rise
    g *= fade
  }
  Biquad.low(rate, 1500, 0.75).run(x)
  // The valve stage gives the lowest notes the overtones by which small loudspeakers can hear them.
  new Saturator(2.6, 0.36).run(x)
  Biquad.high(rate, 30, 0.7).run(x)
  Biquad.peak(rate, 82, 0.9, 2).run(x)
  Biquad.peak(rate, 260, 1, -1).run(x)
  Biquad.peak(rate, 780, 1, 5).run(x)
  Biquad.low(rate, 2600, 0.7).run(x)
  for (let i = 0; i < x.length; i++) x[i]! *= 0.55
  return { rate, channels: [edges(x, rate, 0.001, 0.06)] }
}
