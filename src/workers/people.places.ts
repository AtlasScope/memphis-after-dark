/** Doors, seats, bus stops, posts and the paving of Beale Street, as pipeline/people_places.py writes them. */
import type { AreaId } from '../city/people'
import type { Spot } from './people.graph'

export type SeatKind = 'bench' | 'table' | 'rail' | 'view' | 'lawn' | 'quiet' | 'fish' | 'busk' | 'watch'
export type DoorKind = 'office' | 'food' | 'night' | 'shop' | 'stay' | 'sight' | 'health' | 'faith' | 'park' | 'home'

export interface Seat extends Spot {
  area: AreaId
  what: SeatKind
  /** The way one looks, radians clockwise from north. */
  heading: number
}
export interface Door extends Spot {
  kind: DoorKind
  /** How many people use it, compared with others. */
  weight: number
}
export interface Stop extends Spot {
  /** Where the bus stands. */
  toEast: number
  toNorth: number
  /** Minutes after midnight at which buses leave: on weekdays, Saturdays and Sundays. */
  times: number[][]
}

/** Something round that nobody can walk through. */
export interface Post {
  east: number
  north: number
  radius: number
}

/** Ground on small squares, NaN where a wall, a post or a parked thing is. */
export class Field {
  constructor(
    readonly west: number,
    readonly south: number,
    readonly step: number,
    readonly cols: number,
    readonly rows: number,
    readonly up: Float32Array,
  ) {}

  at(east: number, north: number): number {
    const c = Math.floor((east - this.west) / this.step)
    const r = Math.floor((north - this.south) / this.step)
    return c < 0 || r < 0 || c >= this.cols || r >= this.rows ? NaN : this.up[r * this.cols + c]!
  }

  /** Whether a circle fits. */
  free(east: number, north: number, radius: number): boolean {
    const n = Math.ceil(radius / this.step)
    for (let y = -n; y <= n; y++) for (let x = -n; x <= n; x++) if (Math.hypot(x, y) * this.step <= radius + 0.05 && Number.isNaN(this.at(east + x * this.step, north + y * this.step))) return false
    return true
  }

  /** Height of the ground, read from the nearest open square. */
  height(east: number, north: number): number {
    for (let r = 0; r < 7; r++) {
      let sum = 0
      let n = 0
      for (let y = -r; y <= r; y++) {
        for (let x = -r; x <= r; x++) {
          if (Math.max(Math.abs(x), Math.abs(y)) !== r) continue
          const h = this.at(east + x * this.step, north + y * this.step)
          if (h === h) {
            sum += h
            n++
          }
        }
      }
      if (n) return sum / n
    }
    return NaN
  }
}

export interface Places {
  seats: Seat[]
  doors: Door[]
  posts: Post[]
  stops: Stop[]
  field: Field
}

interface Packed {
  areas: AreaId[]
  what: SeatKind[]
  kinds: DoorKind[]
  spots: number[][]
  doors: number[][]
  posts: number[][]
  stops: [number, number, number, number, number, number[], number[], number[]][]
  beale: { west: number; south: number; step: number; cols: number; rows: number; runs: number[][]; up: number[]; unit: number }
}

/** Undoes the differences. */
function sums(d: readonly number[], scale = 1): number[] {
  let v = 0
  return d.map((x) => (v += x) / scale)
}

export function readPlaces(raw: unknown): Places {
  const p = raw as Packed
  const [area, what, e, n, up, turn] = [sums(p.spots[0]!), sums(p.spots[1]!), sums(p.spots[2]!, 20), sums(p.spots[3]!, 20), sums(p.spots[4]!, 50), sums(p.spots[5]!)]
  const seats = e.map((east, i): Seat => ({ area: p.areas[area[i]!]!, what: p.what[what[i]!]!, east, north: n[i]!, up: up[i]!, heading: (turn[i]! * 2 * Math.PI) / 180 }))
  const [de, dn, du, dk, dw] = [sums(p.doors[0]!, 10), sums(p.doors[1]!, 10), sums(p.doors[2]!, 50), sums(p.doors[3]!), sums(p.doors[4]!, 10)]
  const doors = de.map((east, i): Door => ({ east, north: dn[i]!, up: du[i]!, kind: p.kinds[dk[i]!]!, weight: dw[i]! }))
  const [pe, pn, pr] = [sums(p.posts[0]!, 10), sums(p.posts[1]!, 10), sums(p.posts[2]!, 50)]
  const posts = pe.map((east, i): Post => ({ east, north: pn[i]!, radius: pr[i]! }))
  const stops = p.stops.map((s): Stop => ({ east: s[0] / 10, north: s[1] / 10, up: s[2] / 10, toEast: s[3] / 10, toNorth: s[4] / 10, times: [sums(s[5]), sums(s[6]), sums(s[7])] }))
  const b = p.beale
  const heights = new Float32Array(b.cols * b.rows).fill(NaN)
  let level = 0
  let k = 0
  b.runs.forEach((runs, r) => {
    let c = 0
    for (let i = 0; i + 1 < runs.length; i += 2) {
      const from = c + runs[i]!
      const to = from + runs[i + 1]!
      for (let q = from; q < to; q++) heights[r * b.cols + q] = (level += b.up[k++]!) * b.unit
      c = to
    }
  })
  return { seats, doors, posts, stops, field: new Field(b.west, b.south, b.step, b.cols, b.rows, heights) }
}
