/**
 * Where the bars fall. Every local hour holds a whole number of twelve-bar choruses, so the band's place in the song is
 * a function of the time of day alone: come back to 7:42 pm and the same bar is being played.
 */
import { localHour } from '../core/time'

export const BEATS = 4
export const FORM = 12
const HOUR = 3600000

/** Choruses an hour, by local hour. 70 is 56 beats a minute, 90 is 72: the small hours drag, rush hour steps out. */
const CHORUSES = [74, 72, 71, 70, 71, 73, 77, 82, 85, 84, 83, 84, 86, 85, 84, 84, 86, 88, 86, 82, 80, 79, 78, 76] as const

export interface Bar {
  /** Never repeats, and is the seed for everything left to chance in this bar. */
  id: number
  /** The same for the twelve bars of a chorus. */
  chorus: number
  /** 0..11 in the twelve-bar form. */
  place: number
  /** Scene time of the downbeat, epoch milliseconds, and the bar's length. */
  start: number
  length: number
}

let known = { index: NaN, hour: 0 }

/** Local hour of a whole UTC hour. Central Time is always whole hours away, so the two change together. */
function hourOf(index: number): number {
  if (known.index !== index) known = { index, hour: Math.round(localHour(index * HOUR)) % 24 }
  return known.hour
}

export const bpmAt = (ms: number): number => CHORUSES[hourOf(Math.floor(ms / HOUR))]! * 0.8

export function barAt(ms: number): Bar {
  const index = Math.floor(ms / HOUR)
  const choruses = CHORUSES[hourOf(index)]!
  const length = HOUR / (choruses * FORM)
  const n = Math.min(choruses * FORM - 1, Math.floor((ms - index * HOUR) / length))
  return { id: index * 1200 + n, chorus: index * 100 + Math.floor(n / FORM), place: n % FORM, start: index * HOUR + n * length, length }
}

/** The bar that follows in scene time. */
export const barAfter = (b: Bar): Bar => barAt(b.start + b.length * 1.5)

/** The next bar when the clock is not running at normal speed: the song goes on from where it is, at the tempo of the hour on show. */
export function barOnward(b: Bar, ms: number): Bar {
  const place = (b.place + 1) % FORM
  return { id: b.id + 1, chorus: place === 0 ? b.chorus + 1 : b.chorus, place, start: ms, length: (60000 / bpmAt(ms)) * BEATS }
}
