/** An electric bass with old flat-wound strings, played with the fingers: more weight than twang. */
import { Biquad, Saturator, edges, type Clip } from './core'
import { playString, type StringMake } from './string'

const BASS_STRINGS = [28, 33, 38, 43] as const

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
  Biquad.low(rate, 1500, 0.75).run(x)
  // The valve stage gives the lowest notes the overtones by which small loudspeakers can hear them. The octave has to be
  // as strong as the fundamental: a bass that is all fundamental fills the mix and still is not there on a telephone.
  new Saturator(3.4, 0.42).run(x)
  Biquad.high(rate, 38, 0.7).run(x)
  Biquad.peak(rate, 60, 0.8, -2).run(x)
  Biquad.peak(rate, 170, 0.7, 3).run(x)
  Biquad.peak(rate, 700, 0.9, 4).run(x)
  Biquad.low(rate, 2600, 0.7).run(x)
  for (let i = 0; i < x.length; i++) x[i]! *= 0.47
  return { rate, channels: [edges(x, rate, 0.001, 0.06)] }
}
