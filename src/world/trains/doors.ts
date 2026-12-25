/** Where people get on and off at Central Station, for whoever draws them. */
import { clamp } from '../../core/math'
import { doorsOpen, trains, WAYS } from '../../city/rail'
import type { RailWays } from '../../city/railWays'
import { pose, seatOn, spot } from './ride'

export interface Door {
  /** Middle of the sill, in the scene: x east, y up, z minus north. */
  x: number
  y: number
  z: number
  /** Direction in which one steps out, radians clockwise from north. */
  heading: number
  /** 0 shut to 1 folded away. */
  open: number
  /** Number of the car, counted from the engine. */
  car: number
}

/** Seconds that the leaves take. */
const FOLD = 2.6
/** Half the width of a car, and the height of its floor above the rail. */
const SIDE = 1.55
const SILL = 0.52

/** The open doors of the train that stands at the platform; empty while none does. */
export function platformDoors(ways: RailWays, ms: number): Door[] {
  const call = doorsOpen(ms)
  const t = call && trains(ms).find((o) => o.number === call.number)
  if (!t) return []
  const open = clamp(Math.min(ms - call.opens, call.shuts - ms) / (FOLD * 1000), 0, 1)
  // The platform lies east of the track: on the right of the train to the north, on the left of the other.
  const side = t.number === '58' ? 1 : -1
  return t.consist.cars.flatMap((c, car) => {
    if (c.type !== 'sleeper' && c.type !== 'coach') return []
    const p = seatOn(ways, WAYS[t.way]!, t.head - c.at - c.half, 9, pose())
    const [x, y, z] = spot(p, side * SIDE, SILL, 0)
    return [{ x, y, z, heading: p.heading + (side * Math.PI) / 2, open, car }]
  })
}
