/** The small fountains in squares and gardens. Their pumps stop when the power does. */
import { smoothstep } from '../../core/math'
import { bearing, type Bearing, type Here } from '../listener'
import { airCutoff, fall, heard } from '../loudness'
import { FOUNTAINS } from '../places'
import type { Booth } from './booth'
import { Loop } from './loop'

/** dB(A) thirty metres away: close by one has to speak up a little, across the street it is gone. */
const SPLASH = 47
/** Metres. */
const EARSHOT = 220

/** The fountain within earshot and how loud it is at the ear, dB(A). They stand kilometres apart, so there is never more than one. */
export function splash(h: Here): (Bearing & { level: number }) | null {
  const f = FOUNTAINS.find((one) => Math.hypot(one.at[0] - h.east, one.at[1] - h.north) < EARSHOT)
  const runs = 1 - smoothstep(0.1, 0.4, h.outage)
  if (!f || runs === 0) return null
  const p = bearing(h, f.at[0], f.height, -f.at[1])
  return { ...p, level: (fall(SPLASH, p.distance) - p.distance / 40) * runs }
}

export class Fountains {
  private readonly water: Loop

  constructor(booth: Booth) {
    this.water = new Loop(booth, () => booth.bakery.get('loop', { name: 'fountain' }), booth.graph.field.nature, { glide: 0.3 })
  }

  update(h: Here, still: number): void {
    const p = splash(h)
    // Right beside it the water is all around.
    this.water.set(p ? { level: heard(p.level) * still, pan: p.pan * smoothstep(3, 20, p.distance), cutoff: airCutoff(p.distance), wet: 0.12 + 0.2 * h.canyon } : { level: 0 }, h.now)
  }
}
