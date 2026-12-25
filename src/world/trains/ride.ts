/** Cars on the rails: each rests on the middles of its two trucks, and those follow the track. */
import type { Ray } from 'three'
import type { Path } from '../../city/network'
import type { RailWays } from '../../city/railWays'

/** Points on one way, found quickly when they are asked for one after the other. */
export class Rail {
  private i = 0
  /** Last place found: east, top of the rail, minus north. */
  x = 0
  y = 0
  z = 0

  constructor(readonly points: Path) {}

  get long(): number {
    return this.points[this.points.length - 1]!
  }

  at(metres: number): this {
    const p = this.points
    const last = p.length / 4 - 2
    let i = this.i
    // Near the last answer, or else by halving.
    if (metres < p[Math.max(0, i - 6) * 4 + 3]! || metres > p[Math.min(last, i + 6) * 4 + 7]!) {
      let hi = last + 1
      i = 0
      while (hi - i > 1) {
        const m = (i + hi) >> 1
        if (p[m * 4 + 3]! <= metres) i = m
        else hi = m
      }
    } else {
      while (i > 0 && p[i * 4 + 3]! > metres) i--
      while (i < last && p[i * 4 + 7]! <= metres) i++
    }
    this.i = i
    const a = i * 4
    // Past both ends the line goes on straight, so that a train can leave the map.
    const k = (metres - p[a + 3]!) / (p[a + 7]! - p[a + 3]! || 1e-6)
    this.x = p[a]! + (p[a + 4]! - p[a]!) * k
    this.y = p[a + 2]! + (p[a + 6]! - p[a + 2]!) * k
    this.z = -(p[a + 1]! + (p[a + 5]! - p[a + 1]!) * k)
    return this
  }
}

/** Middle of a car at the height of the rail, with the direction in which it points along the way. */
export interface Pose {
  x: number
  y: number
  z: number
  heading: number
  pitch: number
}
export const pose = (): Pose => ({ x: 0, y: 0, z: 0, heading: 0, pitch: 0 })

/** Puts a car with its middle at `metres` onto the rail; `half` is the distance from there to each truck. */
export function seat(rail: Rail, metres: number, half: number, out: Pose): Pose {
  rail.at(metres - half)
  const { x, y, z } = rail
  rail.at(metres + half)
  const dx = rail.x - x
  const dy = rail.y - y
  const dz = rail.z - z
  out.x = x + dx / 2
  out.y = y + dy / 2
  out.z = z + dz / 2
  out.heading = Math.atan2(dx, -dz)
  out.pitch = Math.atan2(dy, Math.hypot(dx, dz))
  return out
}

/** The same on a way that may be a ring, for the few trolleys. */
export function seatOn(ways: RailWays, name: string, metres: number, half: number, out: Pose): Pose {
  const a = ways.place(name, metres - half)
  const b = ways.place(name, metres + half)
  const de = b.east - a.east
  const dn = b.north - a.north
  out.x = a.east + de / 2
  out.y = (a.up + b.up) / 2
  out.z = -(a.north + dn / 2)
  out.heading = Math.atan2(de, dn)
  out.pitch = Math.atan2(b.up - a.up, Math.hypot(de, dn))
  return out
}

/** World position of a place in the car's own axes (x right, y up from the rail, z back). */
export function spot(p: Pose, x: number, y: number, z: number, out: [number, number, number] = [0, 0, 0]): [number, number, number] {
  const c = Math.cos(p.heading)
  const s = Math.sin(p.heading)
  const cp = Math.cos(p.pitch)
  const sp = Math.sin(p.pitch)
  // Nose up: what lies ahead (-z) rises.
  const up = y * cp - z * sp
  const back = y * sp + z * cp
  out[0] = p.x + x * c - back * s
  out[1] = p.y + up
  out[2] = p.z + x * s + back * c
  return out
}

/** Smooth noise along a line, -1 to 1: what sways a car as it runs over the same metre of track. */
export function sway(x: number): number {
  const i = Math.floor(x)
  const f = x - i
  const a = noise(i)
  return (a + (noise(i + 1) - a) * f * f * (3 - 2 * f)) * 2 - 1
}
function noise(i: number): number {
  let h = Math.imul(i ^ 0x5bf03635, 0x9e3779b1)
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b)
  return ((h ^ (h >>> 13)) >>> 0) / 4294967296
}

/** A car as a box on the rails, for pointing at it. */
export interface Box {
  x: number
  y: number
  z: number
  heading: number
  half: number
  high: number
}

/** Metres along a ray to a car, seen as a box, or null. */
export function through({ origin, direction }: Ray, s: Box, side: number): number | null {
  const c = Math.cos(s.heading)
  const n = Math.sin(s.heading)
  const x = origin.x - s.x
  const z = origin.z - s.z
  let near = 0
  let far = Infinity
  const slab = (o: number, d: number, a: number, b: number) => {
    if (Math.abs(d) < 1e-9) {
      if (o < a || o > b) far = -1
      return
    }
    const t = [(a - o) / d, (b - o) / d]
    near = Math.max(near, Math.min(t[0]!, t[1]!))
    far = Math.min(far, Math.max(t[0]!, t[1]!))
  }
  slab(x * c + z * n, direction.x * c + direction.z * n, -side, side)
  slab(origin.y - s.y, direction.y, -side + 1.4, s.high + side - 1.6)
  slab(-x * n + z * c, -direction.x * n + direction.z * c, -s.half, s.half)
  return near < far ? near : null
}
