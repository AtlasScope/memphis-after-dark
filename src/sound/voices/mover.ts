/** What everything that moves has in common: its sound arrives late, from where it was, and bent by its speed. */
import { clamp } from '../../core/math'
import type { Followable } from '../../world/World'
import { bearing, placeOf, type Bearing, type Here } from '../listener'
import { SPEED_OF_SOUND } from '../loudness'
import type { Booth } from './booth'

export interface Heard extends Bearing {
  x: number
  y: number
  z: number
  /** Metres a second. */
  speed: number
  /** Metres a second upwards. */
  climb: number
  /** Metres a second it gains every second; less than nothing while it brakes. */
  push: number
  heading: number
  /** Factor on every pitch. */
  doppler: number
}

/** Where a thing was when the sound that arrives now left it, or null if it had not appeared yet. */
export function trace(what: Followable, h: Here, back = 0): Heard | null {
  let ms = h.ms - back
  let p = placeOf(what, ms)
  if (!p) return null
  let d = Math.hypot(p.x - h.x, p.y - h.y, p.z - h.z)
  // Near things need no correction; for far ones two steps come within a metre or two.
  if (d > 80 && h.rate !== 0)
    for (let i = 0; i < 2; i++) {
      const q = placeOf(what, h.ms - back - (d / SPEED_OF_SOUND) * 1000)
      if (!q) break
      p = q
      ms = h.ms - back - (d / SPEED_OF_SOUND) * 1000
      d = Math.hypot(p.x - h.x, p.y - h.y, p.z - h.z)
    }
  let doppler = 1
  let climb = 0
  let push = 0
  if (Math.abs(h.rate) <= 4 && p.speed > 1) {
    const q = placeOf(what, ms + 250)
    if (q) {
      // Nothing comes nearer faster than it moves: a place corrected by a metre must not be heard as a jump in pitch.
      const most = 1.1 * Math.max(p.speed, q.speed) + 1
      const away = clamp((Math.hypot(q.x - h.x, q.y - h.y, q.z - h.z) - d) * 4, -most, most)
      climb = (q.y - p.y) * 4
      push = (q.speed - p.speed) * 4
      doppler = clamp(1 / (1 + away / SPEED_OF_SOUND), 0.6, 1.7)
    }
  }
  const out = bearing(h, p.x, p.y, p.z)
  return Object.assign(out, { x: p.x, y: p.y, z: p.z, speed: p.speed, heading: p.heading, climb, push, doppler })
}

/** One voice of the cast. */
export abstract class Mover {
  /** dB(A) at the listener's ear at the last update. */
  loud = 0

  constructor(
    readonly what: Followable,
    protected readonly booth: Booth,
  ) {}

  /** `share` 0..1 fades the whole voice in and out. */
  abstract update(h: Here, share: number): void
  abstract stop(): void
}

/** How much of a sound comes back from the surroundings instead of straight. */
export const farWet = (metres: number): number => clamp(0.1 + metres / 2600, 0.1, 0.55)
