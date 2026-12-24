/** River stage on the Memphis gauge: the recorded level for any day since 1885, otherwise the usual one. */
import { curve } from '../core/math'
import { dayOfYear } from '../core/time'

const DAY = 86400000
const MISSING = -32768
let first = 0
let levels: Int16Array | null = null

/** Median stage by day of the year, 1997 to 2026, feet. */
const USUAL: readonly (readonly [number, number])[] = [
  [-16, 7.5],
  [15, 13],
  [46, 15.5],
  [74, 20.3],
  [105, 20.2],
  [135, 19.1],
  [166, 16.1],
  [196, 11],
  [227, 4],
  [258, -0.1],
  [288, 0.1],
  [319, 2.1],
  [349, 7.5],
  [380, 13],
]

/** Unpacks data/water/stage.bin (already inflated). */
export function loadStages(buffer: ArrayBuffer): void {
  const v = new DataView(buffer)
  first = v.getInt32(0, true)
  const change = new Int16Array(buffer.slice(8))
  const out = new Int16Array(change.length)
  let level = 0
  for (let i = 0; i < change.length; i++) {
    if (change[i] === MISSING) out[i] = MISSING
    else out[i] = level += change[i]!
  }
  levels = out
}

/** The reading taken at 8 am on the day around `ms`, moving smoothly to the next day's, or null without a record. */
export function recordedStage(ms: number): number | null {
  if (!levels) return null
  const d = ms / DAY - 14 / 24 - first
  const i = Math.floor(d)
  const a = levels[i]
  if (a === undefined || a === MISSING) return null
  const b = levels[i + 1]
  const next = b === undefined || b === MISSING ? a : b
  return (a + (next - a) * (d - i)) / 100
}

/** Recorded stage where there is one, else the median for the time of year. */
export function usualStage(ms: number): number {
  return recordedStage(ms) ?? curve(USUAL, dayOfYear(ms))
}
