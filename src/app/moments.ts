/** Moments worth jumping to on one evening: the light, the regulars, and what the open scenario adds. */
import { fromLocal, localParts } from '../core/time'
import { openingMoment, sunCrossing } from '../city/evening'
import type { Moment } from '../city/scenarios'

export type MomentKind = 'sky' | 'city' | 'event'
export interface Mark extends Moment {
  kind: MomentKind
}

/** Upper edge of the sun on the horizon, refraction included. */
const HORIZON = -0.833

interface Regular {
  hour: number
  minute: number
  label: string
  /** First day it was true, so that old dates do not get new habits. */
  since: readonly [number, number, number]
}

const REGULARS: readonly Regular[] = [
  { hour: 17, minute: 0, label: 'The Peabody ducks go up to the roof', since: [1982, 1, 1] },
  { hour: 22, minute: 30, label: 'The last light show of the night on the M bridge', since: [2018, 10, 27] },
  { hour: 22, minute: 45, label: 'The night train to Chicago calls at Central Station', since: [2026, 1, 1] },
  { hour: 6, minute: 55, label: 'The morning train to New Orleans calls at Central Station', since: [2026, 1, 1] },
  { hour: 11, minute: 0, label: 'The Peabody ducks come down to the fountain', since: [1982, 1, 1] },
]

/**
 * Marks inside [from, to), in order. `from` is a local noon; `own` are the moments of an open scenario, `habits` what
 * the systems of the city add for this evening, `above` what there is to see in the sky.
 */
export function marksFor(from: number, to: number, own: readonly Moment[] = [], habits: readonly Moment[] = [], above: readonly Moment[] = []): Mark[] {
  const out: Mark[] = []
  const add = (ms: number, label: string, kind: MomentKind, basis: Moment['basis'] = 'simulated') => {
    if (ms >= from && ms < to) out.push({ ms: Math.round(ms / 1000) * 1000, label, kind, basis })
  }
  const next = from + 86400000
  add(sunCrossing(from, HORIZON), 'Sunset', 'sky', 'observed')
  add(openingMoment(from), 'Blue hour', 'sky', 'observed')
  add(sunCrossing(next, HORIZON, true), 'Sunrise', 'sky', 'observed')
  for (const r of REGULARS) {
    const p = localParts(r.hour >= 12 ? from : next)
    const ms = fromLocal(p.year, p.month, p.day, r.hour, r.minute)
    if (ms >= fromLocal(...r.since)) add(ms, r.label, 'city')
  }
  for (const m of habits) add(m.ms, m.label, 'city', m.basis)
  // What the scenario tells itself is not told twice.
  for (const m of above) if (!own.some((o) => Math.abs(o.ms - m.ms) < 60000)) add(m.ms, m.label, 'sky', m.basis)
  for (const m of own) add(m.ms, m.label, 'event', m.basis)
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
