/** Moments worth jumping to on one evening: the light, the regulars, and what the open scenario adds. */
import type { Moment } from '../city/calendar'
import { openingMoment, sunCrossing } from '../city/evening'

export type MomentKind = 'sky' | 'city' | 'event'
export interface Mark extends Moment {
  kind: MomentKind
}

/** Upper edge of the sun on the horizon, refraction included. */
const HORIZON = -0.833

/**
 * Marks inside [from, to), in order. `from` is a local noon; `own` are the moments of an open scenario, `habits` what
 * is on in the city this evening, `above` what there is to see in the sky.
 */
export function marksFor(from: number, to: number, own: readonly Moment[] = [], habits: readonly Moment[] = [], above: readonly Moment[] = []): Mark[] {
  const out: Mark[] = []
  const add = (m: Moment, kind: MomentKind) => {
    if (m.ms >= from && m.ms < to) out.push({ ...m, ms: Math.round(m.ms / 1000) * 1000, kind })
  }
  const sun = (ms: number, label: string) => add({ ms, label, basis: 'observed' }, 'sky')
  sun(sunCrossing(from, HORIZON), 'Sunset')
  sun(openingMoment(from), 'Blue hour')
  sun(sunCrossing(from + 86400000, HORIZON, true), 'Sunrise')
  // What the scenario tells itself is not told twice.
  const fresh = (m: Moment) => !own.some((o) => Math.abs(o.ms - m.ms) < 60000)
  for (const m of habits) if (fresh(m)) add(m, 'city')
  for (const m of above) if (fresh(m)) add(m, 'sky')
  for (const m of own) add(m, 'event')
  return out.sort((a, b) => a.ms - b.ms)
}

/** The closest mark after (or before) a moment, looking into the neighbouring days when this one has none left. */
export function nextMark(ms: number, by: 1 | -1, marks: (ms: number) => Mark[]): Mark | null {
  for (let i = 0; i < 3; i++) {
    const list = marks(ms + by * i * 86400000)
    const found = by > 0 ? list.find((m) => m.ms > ms + 999) : list.findLast((m) => m.ms < ms - 999)
    if (found) return found
  }
  return null
}
