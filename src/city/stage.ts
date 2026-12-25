/** River stage on the Memphis gauge: the recorded level for any day since 1885, otherwise the usual one. */
import { curve, smoothstep } from '../core/math'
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

/** Days the river takes between a reading and the usual level where the record ends or has a gap: it never steps. */
const EASE = 5

/** Recorded stage where there is one, else the median for the time of year, reached from the nearest readings. */
export function usualStage(ms: number): number {
  const read = recordedStage(ms)
  if (read !== null) return read
  const usual = curve(USUAL, dayOfYear(ms))
  const d = ms / DAY - 14 / 24 - first
  const last = nearest(Math.floor(d), -1)
  const next = nearest(Math.floor(d), 1)
  // A reading holds for a day.
  const since = last ? d - last.day - 1 : EASE
  const until = next ? next.day - d : EASE
  const ease = Math.min(EASE, since + until)
  const back = last ? (last.ft - usual) * (1 - smoothstep(0, ease, since)) : 0
  return usual + back + (next ? (next.ft - usual) * (1 - smoothstep(0, ease, until)) : 0)
}

/** The closest reading before or after a day without one. */
function nearest(day: number, way: -1 | 1): { day: number; ft: number } | null {
  for (let i = day + way; Math.abs(i - day) <= EASE; i += way) {
    const v = levels?.[i]
    if (v !== undefined && v !== MISSING) return { day: i, ft: v / 100 }
  }
  return null
}
