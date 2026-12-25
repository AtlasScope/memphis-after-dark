/** Finds places along the routes of the simulation: a small walk from the last answer and one multiplication. */
import type { Course } from '../../workers/traffic.streets'

const SHORT = 0.3

export class Track {
  /** The last place asked for: east, up and south in metres, the way the road runs there, and the segment of the route. */
  x = 0
  y = 0
  z = 0
  dx = 0
  dz = 0
  seg = 0

  constructor(readonly course: Course) {}

  /** Goes to metre s of a route. `seg` is where to begin looking; beyond the ends the road just goes on straight. */
  at(route: number, s: number, seg: number): void {
    const { segFirst, segAt, segPiece, segFrom, step, first, points } = this.course
    const lo = segFirst[route]!
    const hi = segFirst[route + 1]! - 1
    if (seg < lo || seg > hi) seg = this.search(route, s)
    while (seg < hi && s >= segAt[seg + 1]!) seg++
    while (seg > lo && s < segAt[seg]!) seg--
    const piece = segPiece[seg]!
    const a = first[piece]!
    const last = first[piece + 1]! - a - 2
    const d = (segFrom[seg]! + s - segAt[seg]!) / step[piece]!
    let k = Math.floor(d)
    if (k < 0) k = 0
    else if (k > last) k = last
    const f = d - k
    const i = (a + k) * 3
    const x = points[i]!
    const y = points[i + 1]!
    const z = points[i + 2]!
    this.dx = points[i + 3]! - x
    this.dz = points[i + 5]! - z
    this.x = x + this.dx * f
    this.y = y + (points[i + 4]! - y) * f
    this.z = z + this.dz * f
    this.seg = seg
    if (step[piece]! < SHORT) this.way(seg < hi ? seg + 1 : seg - 1, lo, hi)
  }

  /** Between two pieces of a street lie a few centimetres that may point anywhere: there the road runs as in the next piece. */
  private way(seg: number, lo: number, hi: number): void {
    const { segPiece, segFrom, step, first, points } = this.course
    if (seg < lo || seg > hi) return
    const piece = segPiece[seg]!
    if (step[piece]! < SHORT) return
    const k = Math.min(Math.floor(segFrom[seg]! / step[piece]!), first[piece + 1]! - first[piece]! - 2)
    const i = (first[piece]! + k) * 3
    this.dx = points[i + 3]! - points[i]!
    this.dz = points[i + 5]! - points[i + 2]!
  }

  /** The segment of a route with metre s in it. */
  search(route: number, s: number): number {
    const { segFirst, segAt } = this.course
    let lo = segFirst[route]!
    let hi = segFirst[route + 1]! - 1
    while (lo < hi) {
      const m = (lo + hi + 1) >> 1
      if (segAt[m]! <= s) lo = m
      else hi = m - 1
    }
    return lo
  }
}
