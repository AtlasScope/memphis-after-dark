/** Where a band plays tonight: in the clubs of Beale Street, in the park between them, and in the bandshell of Overton Park. */
import { HOUSES, open } from '../city/beale'
import { showLight } from '../city/gameNights'
import { localHour } from '../core/time'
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
