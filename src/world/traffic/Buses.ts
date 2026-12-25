/**
 * The buses of the timetable on the page. Downtown the simulation drives them (Core.ts); outside they follow the timetable
 * along their line, a little late if downtown was slow. Both take over from each other at the edge of downtown.
 */
import { busId, halt, setOut, timeAt, type BusLines } from '../../workers/traffic.buses'
import type { ModelInfo } from '../../workers/traffic.decode'
import { STATE, type Bodies } from './Bodies'
import type { Core, Scene } from './Core'
import { MODEL } from './fleet'
import { glide } from './glide'
import { paintOf } from './paint'
import { signTexture } from './signs'

/** Seconds a bus stands at its first stop before it sets off, and after the last one. */
const BEFORE = 90
const AFTER = 40
/** Seconds in which a delay is made up for. */
const RECOVER = 900
/** Longest trip of the timetable, with room for delays. */
const LONGEST = 11400
/** Numbers in `Bodies.who` from here on are buses outside downtown. */
export const BUS = 1 << 24

export interface Ride {
  day: number
  trip: number
  /** Seconds since 1970. */
  at: number
  pattern: number
  way: number
  /** Stops where somebody gets on or off: when it comes, when it leaves (seconds after the start), and where. */
  halts: Float64Array
  end: number
}

export interface BusPose {
  x: number
  y: number
  z: number
  heading: number
  pitch: number
  speed: number
  /** Metres along the way, whether the simulation drives, and how much of the bus is shown. */
  metres: number
  inside: boolean
  fade: number
}

export class Buses {
  /** Trips that may be on the road, for the present minute. */
  private rides: Ride[] = []
  private minute = NaN
  private readonly known = new Map<number, Ride>()
  readonly signs
  /** Sign with the destination of each pattern; those of the lines come first. */
  private readonly to: Uint8Array
  private readonly info: ModelInfo
  private readonly p = { x: 0, y: 0, z: 0 }
  private readonly pose: BusPose = { x: 0, y: 0, z: 0, heading: 0, pitch: 0, speed: 0, metres: 0, inside: false, fade: 1 }

  /** 0 to 1, for changes that nobody could follow. */
  level = 1

  /** Metres from bumper to bumper. */
  get length(): number {
    return this.info.size[0]
  }

  constructor(
    readonly b: BusLines,
    models: readonly ModelInfo[],
  ) {
    this.info = models[MODEL.citybus]!
    const texts: [string, string][] = b.lines.map(([n, name]) => [n, n === '100' ? 'Main Street' : name])
    const known = new Map<string, number>()
    this.to = Uint8Array.from(b.line, (l, p) => {
      const key = `${l}:${b.head[p]}`
      let k = known.get(key)
      if (k === undefined) {
        known.set(key, (k = texts.length))
        texts.push([b.lines[l]![0], `to ${b.names[b.head[p]!]!.replace(/ at .*/, '')}`])
      }
      return k
    })
    this.signs = signTexture(texts)
  }

  /** What the sign of a trip shows at the moment: the line and the destination take turns. */
  sign(trip: number, t: number): number {
    const p = this.b.pattern[trip]!
    return Math.floor(t / 3.5) % 2 ? this.to[p]! : this.b.line[p]!
  }

  ride(day: number, trip: number, at: number): Ride {
    const key = day * 4096 + trip
    let r = this.known.get(key)
    if (r) return r
    const { b } = this
    const pattern = b.pattern[trip]!
    const lo = b.stopFirst[pattern]!
    const hi = b.stopFirst[pattern + 1]! - 1
    const halts = [0, 0, b.stopAt[lo]!]
    for (let i = lo + 1; i <= hi; i++) {
      const stands = halt(trip, day, i - lo, i === hi)
      if (stands === 0) continue
      const n = halts.length
      const far = b.stopAt[i]! - halts[n - 1]!
      const comes = Math.max(b.stopTime[i]!, halts[n - 2]! + far / 11 + 8)
      halts.push(comes, comes + stands, b.stopAt[i]!)
    }
    r = { day, trip, at, pattern, way: b.way[pattern]!, halts: Float64Array.from(halts), end: halts[halts.length - 2]! }
    if (this.known.size > 600) this.known.clear()
    this.known.set(key, r)
    return r
  }

  /** Everybody who may be on the road at a moment, in seconds since 1970. */
  on(t: number): readonly Ride[] {
    const minute = Math.floor(t / 60)
    if (minute !== this.minute) {
      this.minute = minute
      this.rides = []
      setOut(this.b, minute * 60 - LONGEST, minute * 60 + 60 + BEFORE, (trip, day, at) => {
        const r = this.ride(day, trip, at)
        if (minute * 60 < at + r.end + RECOVER) this.rides.push(r)
      })
    }
    return this.rides
  }

  /**
   * Where the front of a bus is at a moment, or null before and after its trip. `core` knows about the part downtown: while
   * the bus is there, `inside` is set and the place has to come from the simulation.
   */
  private place(r: Ride, t: number, core: Core): boolean {
    const { b, pose } = this
    const { runFirst, runs } = b
    const T = t - r.at
    let late = 0
    let left = 0
    let from = 0
    let to = Infinity
    for (let k = runFirst[r.way]!; k < runFirst[r.way + 1]!; k++) {
      const id = busId(r.day, r.trip, k - runFirst[r.way]!)
      const begins = timeAt(b, r.pattern, runs[k * 2]!)
      const ends = timeAt(b, r.pattern, runs[k * 2 + 1]!)
      // Where a trip begins downtown the simulation decides when there is room for the bus
      const starts = k === runFirst[r.way] && runs[k * 2]! < 40
      if (T < begins - 2) {
        if (starts) return false
        to = runs[k * 2]!
        break
      }
      const s = core.bus(id, t)
      if (s.alive) {
        pose.inside = true
        return true
      }
      if (!Number.isNaN(s.gone) && s.gone <= t + 1) {
        late = s.gone - r.at - ends
        left = s.gone
      } else if (T < ends + 20) {
        // Waits at the edge of downtown for a gap
        if (starts) return false
        to = runs[k * 2]!
        break
      }
      from = runs[k * 2 + 1]!
      if (from >= b.stopAt[b.stopFirst[r.pattern + 1]! - 1]! - 1) return false
    }
    pose.inside = false
    // Until the next part downtown the delay stays, after the last one it goes
    if (left && to === Infinity) late *= Math.max(0, 1 - (t - left) / RECOVER)
    const u = T - late
    if (u < -BEFORE || u > r.end + AFTER) return false
    const metres = Math.min(Math.max(this.along(r, u), from), to)
    pose.speed = metres > from && metres < to ? Math.max(0, this.along(r, u + 0.5) - this.along(r, u - 0.5)) : 0
    pose.metres = metres
    pose.fade = Math.min(1, (u + BEFORE) / 2.5, (r.end + AFTER - u) / 2.5)
    return true
  }

  /** Metres after u seconds of the timetable. */
  private along(r: Ride, u: number): number {
    const h = r.halts
    let lo = 0
    let hi = h.length / 3 - 1
    if (u <= 0) return h[2]!
    while (lo < hi) {
      const m = (lo + hi + 1) >> 1
      if (h[m * 3]! <= u) lo = m
      else hi = m - 1
    }
    const i = lo * 3
    if (u <= h[i + 1]! || i + 3 >= h.length) return h[i + 2]!
    return h[i + 2]! + glide(u - h[i + 1]!, h[i + 3]! - h[i + 1]!, h[i + 5]! - h[i + 2]!, true, true)
  }

  private at(way: number, metres: number): void {
    const { first, points } = this.b
    const { p } = this
    let lo = first[way]!
    let hi = first[way + 1]! - 1
    while (hi - lo > 1) {
      const m = (lo + hi) >> 1
      if (points[m * 4 + 3]! <= metres) lo = m
      else hi = m
    }
    const a = lo * 4
    const f = (metres - points[a + 3]!) / Math.max(points[a + 7]! - points[a + 3]!, 1e-3)
    p.x = points[a]! + (points[a + 4]! - points[a]!) * f
    p.y = points[a + 1]! + (points[a + 5]! - points[a + 1]!) * f
    p.z = points[a + 2]! + (points[a + 6]! - points[a + 2]!) * f
  }

  /** The middle of a bus whose front is at `metres`: both axles on the line, in a bend the rear one a little inside. */
  private seat(way: number, metres: number): BusPose {
    const { p, pose, info } = this
    const nose = info.size[0] / 2 + info.axles[0]!
    const base = info.axles[1]! - info.axles[0]!
    this.at(way, metres - nose)
    const { x, y, z } = p
    this.at(way, metres - nose - base)
    const dx = x - p.x
    const dz = z - p.z
    const l = Math.max(Math.hypot(dx, dz), 1e-6)
    const back = -info.axles[0]!
    pose.heading = Math.atan2(dx, -dz)
    pose.pitch = Math.atan2(y - p.y, base)
    pose.x = x - (dx / l) * back
    pose.z = z - (dz / l) * back
    pose.y = y - Math.tan(pose.pitch) * back
    return pose
  }

  /** Where a bus is, wherever that may be. The same object comes back every time. */
  find(r: Ride, t: number, core: Core): BusPose | null {
    if (!this.place(r, t, core)) return null
    if (this.pose.inside) {
      for (let k = this.b.runFirst[r.way]!, n = 0; k < this.b.runFirst[r.way + 1]!; k++, n++) {
        const p = core.whereBus(busId(r.day, r.trip, n), t)
        if (p) return Object.assign(this.pose, p, { metres: this.b.runs[k * 2]! + p.metres, inside: true, fade: 1 })
      }
      return null
    }
    return this.seat(r.way, this.pose.metres)
  }

  /** Adds those outside downtown to the picture. */
  draw(s: Scene, core: Core, bodies: Bodies): void {
    if (this.level <= 0) return
    const rides = this.on(s.t)
    const { pose, p } = this
    for (let i = 0; i < rides.length; i++) {
      const r = rides[i]!
      if (s.t < r.at - BEFORE || s.t > r.at + r.end + AFTER + RECOVER || bodies.n >= bodies.o.moving) continue
      if (!this.place(r, s.t, core) || pose.inside) continue
      this.at(r.way, pose.metres)
      const d = Math.hypot(p.x - s.camera.x, p.y - s.camera.y, p.z - s.camera.z)
      if (d > 9000) continue
      const e = s.edges
      let out = false
      if (d > 90) for (let k = 0; k < 8; k += 4) if (e[k]! * p.x + e[k + 1]! * p.y + e[k + 2]! * p.z + e[k + 3]! < -30) out = true
      if (out) continue
      const { metres, speed, fade } = pose
      this.seat(r.way, metres)
      const seed = ((r.trip * 0.754877666) % 1) * 0.98
      let state = STATE.driver as number
      if (s.gloom || s.sun < 3) state |= STATE.lit | STATE.cabin
      else state |= STATE.day
      if (speed < 0.35) state |= STATE.brake
      const slot = bodies.add(BUS + i, pose.x, pose.y, pose.z, pose.heading, pose.pitch, 0, 0, metres, paintOf(MODEL.citybus, seed), MODEL.citybus, state, fade * this.level, seed, 0, 0, 0, 0, 0, speed)
      bodies.sign(slot, this.sign(r.trip, s.t))
    }
  }

  /** The ride that the simulation knows by a number (see `busId`), near a moment. */
  byId(id: number, t: number): Ride | null {
    const trip = Math.floor((id % 16384) / 4)
    const day = Math.floor(id / 16384)
    return this.on(t).find((r) => r.trip === trip && (r.day & 1023) === day) ?? null
  }

  /** The next stop, and what the sign says in full. */
  tell(r: Ride, metres: number): { title: string; to: string; next: string } {
    const { b } = this
    const [n, name] = b.lines[b.line[r.pattern]!]!
    let i = b.stopFirst[r.pattern]!
    const hi = b.stopFirst[r.pattern + 1]! - 1
    while (i < hi && b.stopAt[i]! < metres - 3) i++
    return { title: n === '100' ? 'Bus 100, Main Street' : `Bus ${Number(n)}, ${name}`, to: b.names[b.head[r.pattern]!]!, next: b.names[b.stopName[i]!]! }
  }
}
