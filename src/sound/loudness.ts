/** From sound levels in the real city to levels in a pair of headphones. */
import { clamp, smoothstep } from '../core/math'
import { LOOP_LUFS, db } from './synth/core'

/**
 * The gain for a sound that would measure `level` dB(A) at the listener's ear. The street has a range of ninety decibels
 * and an evening with headphones about thirty, so everything is folded together by half: what is louder stays louder,
 * and nothing hurts.
 */
export function heard(level: number): number {
  const lufs = level < 70 ? -34 + (level - 45) * 0.5 : -21.5 + (level - 70) * 0.3
  return db(Math.min(lufs, -15) - LOOP_LUFS) * smoothstep(10, 30, level)
}

/** Level at a distance in metres from a source whose level at 30 metres is known. */
export const fall = (at30: number, metres: number): number => at30 - 20 * Math.log10(Math.max(metres, 6) / 30)

/** Air swallows treble: the frequency above which a sound from so many metres away is gone, hertz. */
export const airCutoff = (metres: number): number => clamp(1900 * Math.pow(Math.max(metres, 1) / 1000, -0.72), 260, 20000)

/** Metres a second. */
export const SPEED_OF_SOUND = 343
