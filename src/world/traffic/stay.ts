/**
 * Which car stands on a stall, as a function of the time alone. The time is cut into stays, for each stall at other moments:
 * a day long at offices and houses, an hour or two at shops. Each stay belongs to one car, and the car is there while the
 * car park is fuller than the stall's place in the order in which it fills up. So car parks fill from the door on, everybody
 * comes and goes at his own time, and the number of cars follows the curves of src/city/road.ts. traffic.park.glsl has the
 * same in GLSL.
 */
import { parked, type ParkingUse } from '../../city/road'
import type { Levers } from '../../city/levers'
import { hash32 } from '../../core/random'
import { USES } from '../../workers/traffic.stalls'

/** Length of a stay in hours, share of it by which stalls differ, hours after local midnight when long stays change, minutes in between. */
const STAYS: Record<ParkingUse, readonly [hours: number, spread: number, change: number, gap: number]> = {
  office: [24, 0.09, 3, 25],
  home: [24, 0.12, 12.5, 40],
  visit: [2.1, 1, 0, 6],
  medical: [6, 1, 0, 12],
  shop: [0.95, 1, 0, 4],
  hotel: [24, 0.12, 12.5, 60],
  arena: [24, 0.06, 4, 20],
  hub: [12, 0.06, 7, 20],
  church: [24, 0.06, 4, 20],
  school: [24, 0.06, 3, 20],
  works: [8, 0.1, 6.6, 15],
}

/** What a picture needs to know about each use: eight numbers. */
export class Stays {
  /** How full, how much of that changes during a fade, share of a stay that has passed, share of a stay that a fade takes. */
  readonly full = new Float32Array(USES.length * 4)
  /** Number of the stay, share by which stalls differ, share of a stay between two cars, nothing. */
  readonly turn = new Float32Array(USES.length * 4)

  /** `fade` is how many seconds of scene time it takes for a car to come or go. */
  update(ms: number, l: Readonly<Levers>, zone: number, fade: number): void {
    USES.forEach((use, u) => {
      const [hours, spread, change, gap] = STAYS[use]
      const p = parked(use, ms, l)
      const q = parked(use, ms + 60000, l)
      const long = hours * 3600
      const t = (ms / 1000 - zone - change * 3600) / long
      const j = Math.floor(t)
      const pause = (gap * 60) / long
      const i = u * 4
      this.full[i] = p / (1 - pause)
      this.full[i + 1] = Math.max((Math.abs(q - p) / 60) * fade, 1e-4)
      this.full[i + 2] = t - j
      this.full[i + 3] = fade / long
      this.turn[i] = j & 65535
      this.turn[i + 1] = spread
      this.turn[i + 2] = pause
    })
  }
}

/** The car on a stall: how much of it is there (0 to 1) and the number that says which car it is. */
export const stay = { shown: 0, car: 0 }

const bits = new Float32Array(1)
const word = new Uint32Array(bits.buffer)
const raw = (v: number): number => {
  bits[0] = v
  return word[0]!
}

/** A number for a stall that depends on its place only. */
export const stallHash = (x: number, z: number): number => hash32(raw(x) ^ Math.imul(raw(z), 73856093))

/** Uniform for the sum of six tenths of one uniform number and four tenths of another. */
export function evenly(far: number, x: number): number {
  const z = 0.6 * far + 0.4 * x
  return z < 0.4 ? (z * z) / 0.48 : z < 0.6 ? (z - 0.2) / 0.6 : 1 - ((1 - z) * (1 - z)) / 0.48
}

export function occupant(s: Stays, use: number, far: number, h: number): void {
  const i = use * 4
  const z = s.full[i + 2]! + s.turn[i + 1]! * ((h & 65535) / 65536)
  const over = z >= 1 ? 1 : 0
  const x = z - over
  const g = hash32(h ^ Math.imul((s.turn[i]! + over) & 65535, 19349663))
  const share = Math.min(1, x / s.full[i + 3]!, (1 - s.turn[i + 2]! - x) / s.full[i + 3]!)
  const there = (s.full[i]! - evenly(far, (g & 65535) / 65536)) / s.full[i + 1]!
  stay.shown = Math.max(0, Math.min(share, there, 1))
  stay.car = hash32(g ^ 0x9e3779b9)
}
