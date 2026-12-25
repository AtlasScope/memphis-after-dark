/** Where a band plays tonight: in the clubs of Beale Street, in the park between them, and in the bandshell of Overton Park. And when the motorcycles come. */
import { HOUSES, open } from '../city/beale'
import { showLight } from '../city/gameNights'
import { smoothstep } from '../core/math'
import { localHour, localParts } from '../core/time'
import type { Point } from './places'

export interface Stage {
  name: string
  at: Point
  /** Metres above the gauge zero. */
  up: number
  /** dB(A) thirty metres away. */
  loud: number
  outdoors: boolean
}

/** Beale Street between Second and Fourth, metres above the gauge zero. */
export const STREET = 19

const CLUBS: readonly { id: string; stage: Stage }[] = Object.entries(HOUSES)
  .filter(([, h]) => h.trade === 'club')
  .map(([id, h]) => ({ id, stage: { name: h.name, at: h.door, up: STREET + 2, loud: 71, outdoors: false } }))
const PARK: Stage = { name: 'Handy Park', at: [789.5, -542.7], up: 19, loud: 75, outdoors: true }
const SHELL: Stage = { name: 'Overton Park Shell', at: [5941, 77], up: 29, loud: 82, outdoors: true }

/** The first song at seven and the last one half an hour before the doors shut: an assumption, no house publishes more than its opening hours. */
const FIRST = 19
const LAST_CALL = 1800000

/** Every stage with a band on it. In the rain nobody plays outdoors. */
export function playing(ms: number, dry: boolean): Stage[] {
  const hour = localHour(ms)
  // Two rounds and not one: the opening hours remember the minute they were last asked about.
  const out = (hour >= FIRST || hour < 5 ? CLUBS : [])
    .filter(({ id }) => open(id, ms))
    .filter(({ id }) => open(id, ms + LAST_CALL))
    .map(({ stage }) => stage)
  if (dry && open('handy-park-bar', ms)) out.push(PARK)
  if (dry && showLight('shell', ms, 1, 0)[3] > 0.5) out.push(SHELL)
  return out
}

/**
 * 0..1: motorcycles on Beale Street. In 2026 they come on the fourth Wednesday of the month from April to September, from six
 * to ten (https://bealestreet.com/bike-night-on-beale); in the years before it was every Wednesday of these months.
 */
export function bikeNight(ms: number): number {
  const p = localParts(ms)
  if (p.month < 4 || p.month > 9 || new Date(Date.UTC(p.year, p.month - 1, p.day)).getUTCDay() !== 3) return 0
  if (p.year >= 2026 && (p.day < 22 || p.day > 28)) return 0
  const hour = p.hour + p.minute / 60
  return smoothstep(17.6, 19, hour) * (1 - smoothstep(21.6, 22.7, hour))
}
