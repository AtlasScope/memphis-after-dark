/** Buses near enough to be heard. They keep to their timetable all over the city, so they are asked for by the ride and not found on the street. */
import type { BusPose, Ride } from '../world/traffic/Buses'
import type { Core } from '../world/traffic/Core'
import type { Followable } from '../world/World'
import { ENGINE } from './drivers'

/** What the traffic system knows about the rides of the moment. */
export interface Timetable {
  readonly length: number
  on(seconds: number): readonly Ride[]
  find(ride: Ride, seconds: number, core: Core): Pick<BusPose, 'x' | 'y' | 'z' | 'heading' | 'speed'> | null
}

export function busesNear(timetable: Timetable, core: Core, ms: number, x: number, z: number, reach: number): Followable[] {
  const out: Followable[] = []
  for (const ride of timetable.on(ms / 1000)) {
    const p = timetable.find(ride, ms / 1000, core)
    if (!p || Math.hypot(p.x - x, p.z - z) > reach) continue
    out.push({
      id: `road-bus-${ride.day}-${ride.trip}`,
      channel: 'road',
      title: 'Bus',
      detail: '',
      basis: 'simulated',
      length: timetable.length,
      pose: (at) => {
        const q = timetable.find(ride, at / 1000, core)
        return q && { x: q.x, y: q.y + ENGINE.up, z: q.z, heading: q.heading, speed: q.speed }
      },
    })
  }
  return out
}
