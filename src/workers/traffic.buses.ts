/**
 * The buses of the timetable. Downtown they are trips of the simulation, with their stops, and wait in the same queues as
 * everybody else; outside they keep to the timetable (src/world/traffic/Buses.ts). Both follow the same ways.
 */
import { lengthOfPath, type Columns, type Network, type Path } from '../city/network'
import { roadDay, roadMoment, type RoadDay } from '../city/road'
import { hash01 } from '../core/random'
import { KIND } from '../world/traffic/fleet'
import type { Scripted } from './traffic.core'
import { bend, type Streets } from './traffic.streets'

export interface BusLines {
  /** Number and name of each line, as MATA writes them. */
  lines: [string, string][]
  names: string[]
  /** Way k: points first[k] to first[k + 1], four numbers each: east, up, minus north, metres from the start. */
  first: Int32Array
  points: Float32Array
  /** Parts of a way that the simulation looks after: first run of each way, then from and to in metres, and its route. */
  runFirst: Int32Array
  runs: Float32Array
  runRoute: Int32Array
  /** Patterns: line, way, name of the destination, first stop. */
  line: Uint8Array
  way: Uint8Array
  head: Uint16Array
  stopFirst: Int32Array
  stopName: Uint16Array
  /** Metres along the way and seconds after the start of the trip. */
  stopAt: Float32Array
  stopTime: Float32Array
  /** Trips: 0 on weekdays, 1 on Saturdays, 2 on Sundays; pattern; seconds after midnight; number of the block of the bus. */
  day: Uint8Array
  pattern: Uint8Array
  start: Int32Array
  bus: Int32Array
}

/** Which timetable is in force: on Christmas Day and New Year's Day that of a Sunday, as the feed of MATA says. */
export const serviceOn = (d: RoadDay): number => (d.weekday === 0 || (d.month === 12 && d.date === 25) || (d.month === 1 && d.date === 1) ? 2 : d.weekday === 6 ? 1 : 0)

/** Seconds that a bus stands at a stop, 0 where nobody wants to get on or off. At the end everybody gets off. */
export function halt(trip: number, day: number, stop: number, last: boolean): number {
  const x = hash01(trip * 257 + stop, day, 77)
  return last ? 22 : x < 0.42 ? 9 + (x / 0.42) * 17 : 0
}

/** Calls for every trip that sets off between two moments (seconds since 1970): its number, the day, the moment. */
export function setOut(b: Pick<BusLines, 'day' | 'start'>, from: number, to: number, each: (trip: number, day: number, at: number) => void): void {
  for (let day = Math.floor(from / 86400) - 2; day <= Math.floor(to / 86400) + 1; day++) {
    const midnight = roadMoment(day, 0) / 1000
    if (midnight > to || midnight + 108000 < from) continue
    const service = serviceOn(roadDay(day))
    for (let k = 0; k < b.start.length; k++) {
      const at = midnight + b.start[k]!
      if (b.day[k] === service && at >= from && at < to) each(k, day, at)
    }
  }
}

/** A trip downtown is known by its day, its number and the part of its way. */
export const busId = (day: number, trip: number, run: number): number => (day & 1023) * 16384 + trip * 4 + run

/** Seconds after the start of a trip at which the timetable expects the bus at a metre of its way. */
export function timeAt(b: BusLines, pattern: number, metre: number): number {
  const lo = b.stopFirst[pattern]!
  const hi = b.stopFirst[pattern + 1]! - 1
  let i = lo
  while (i < hi - 1 && b.stopAt[i + 1]! < metre) i++
  const f = (metre - b.stopAt[i]!) / Math.max(b.stopAt[i + 1]! - b.stopAt[i]!, 1)
  return b.stopTime[i]! + (b.stopTime[i + 1]! - b.stopTime[i]!) * Math.min(1, Math.max(0, f))
}

export interface Buses {
  page: BusLines
  /** Trips through downtown that set off between two moments, in seconds since 1970. */
  scripted(from: number, to: number): Scripted[]
}

export function buildBuses(net: Network, streets: Streets, file: Columns): Buses {
  const c = (name: string): ArrayLike<number> => file.get(name)
  const starts = (name: string): Int32Array => {
    const n = c(name)
    const out = new Int32Array(n.length + 1)
    for (let i = 0; i < n.length; i++) out[i + 1] = out[i]! + n[i]!
    return out
  }
  const itemFirst = starts('shape.items')
  const item = c('item')
  const freeFirst = starts('free.points')
  const [fx, fy, fh] = [c('free.x'), c('free.y'), c('free.h')]
  const ways = itemFirst.length - 1

  /** Metres at which each item of a way begins, and its length. */
  const itemAt = new Float32Array(item.length)
  const itemLength = new Float32Array(item.length)
  const first = new Int32Array(ways + 1)
  const parts: Float32Array[] = []
  let free = 0
  for (let k = 0; k < ways; k++) {
    const line: number[] = []
    let metres = 0
    let [x0, z0] = [NaN, NaN]
    const add = (x: number, y: number, z: number): void => {
      const d = Math.hypot(x - x0, z - z0)
      if (d < 0.05) return
      if (d > 0) metres += d
      const n = line.length
      // A point in the middle of a straight stretch says nothing new
      if (n >= 8 && metres - line[n - 5]! < 60) {
        const [ax, az, bx, bz] = [line[n - 4]! - line[n - 8]!, line[n - 2]! - line[n - 6]!, x - line[n - 4]!, z - line[n - 2]!]
        const [ay, by] = [line[n - 3]! - line[n - 7]!, y - line[n - 3]!]
        const [a, b] = [Math.hypot(ax, az), Math.hypot(bx, bz)]
        if (Math.abs(ax * bz - az * bx) < 0.012 * a * b && ax * bx + az * bz > 0 && Math.abs(ay * b - by * a) < 0.012 * a * b) line.length = n - 4
      }
      line.push(x, y, z, metres)
      x0 = x
      z0 = z
    }
    const path = (p: Path): void => {
      for (let i = 0; i < p.length; i += 4) add(p[i]!, p[i + 2]!, -p[i + 1]!)
    }
    for (let i = itemFirst[k]!; i < itemFirst[k + 1]!; i++) {
      const lane = item[i]! - 1
      if (lane < 0) {
        itemAt[i] = metres
        for (let j = freeFirst[free]!; j < freeFirst[free + 1]!; j++) add(fx[j]!, fh[j]!, -fy[j]!)
        free++
      } else {
        const before = i > itemFirst[k]! ? item[i - 1]! - 1 : -1
        if (before >= 0) {
          let own = -1
          for (let q = net.link.first[before]!; q < net.link.first[before + 1]!; q++) if (net.link.to[q] === lane) own = q
          path(own >= 0 ? net.linkPath(own) : bend(net.lanePath(before), net.lanePath(lane)))
        }
        itemAt[i] = metres
        path(net.lanePath(lane))
      }
      itemLength[i] = metres - itemAt[i]!
    }
    parts.push(Float32Array.from(line))
    first[k + 1] = first[k]! + line.length / 4
  }
  const points = new Float32Array(first[ways]! * 4)
  parts.forEach((p, k) => points.set(p, first[k]! * 4))

  const stopFirst = starts('pattern.stops')
  const n = stopFirst[stopFirst.length - 1]!
  const way = Uint8Array.from(c('pattern.shape'))
  const stopAt = new Float32Array(n)
  const stopItem = c('stop.item')
  const metre = c('stop.at')
  for (let p = 0; p < way.length; p++) {
    const from = itemFirst[way[p]!]!
    let last = 0
    for (let i = stopFirst[p]!; i < stopFirst[p + 1]!; i++) {
      // A stop that the search has put a little behind the one before it
      stopAt[i] = last = Math.max(last + 1, itemAt[from + stopItem[i]!]! + metre[i]!)
    }
  }

  // Where each lane of a run begins on the route of the simulation
  const runFirst = starts('shape.runs')
  const total = runFirst[ways]!
  const runs = new Float32Array(total * 2)
  const [route, runItem, runCount] = [Int32Array.from(c('run.route'), (k) => k + streets.routes.buses), c('run.first'), c('run.count')]
  const { segFirst, segPiece, segAt, segFrom } = streets
  const laneAt: Float32Array[] = []
  // A copy, because the page takes the course of the streets away
  const lengthOf = Float32Array.from(route, (r) => streets.routeLength[r]!)
  for (let k = 0; k < ways; k++) {
    for (let r = runFirst[k]!; r < runFirst[k + 1]!; r++) {
      const i0 = itemFirst[k]! + runItem[r]!
      const i1 = i0 + runCount[r]! - 1
      runs[r * 2] = itemAt[i0]!
      runs[r * 2 + 1] = itemAt[i1]! + lengthOfPath(net.lanePath(item[i1]! - 1))
      const at: number[] = []
      for (let s = segFirst[route[r]!]!; s < segFirst[route[r]! + 1]!; s++) if (segPiece[s]! < streets.lanes) at.push(segAt[s]! - segFrom[s]!)
      laneAt.push(Float32Array.from(at))
    }
  }

  const page: BusLines = {
    lines: file.info.lines as [string, string][],
    names: file.info.names as string[],
    first,
    points,
    runFirst,
    runs,
    runRoute: route,
    line: Uint8Array.from(c('pattern.line')),
    way,
    head: Uint16Array.from(c('pattern.head')),
    stopFirst,
    stopName: Uint16Array.from(c('stop.name')),
    stopAt,
    stopTime: Float32Array.from(c('stop.time')),
    day: Uint8Array.from(c('trip.day')),
    pattern: Uint8Array.from(c('trip.pattern')),
    start: Int32Array.from(c('trip.start')),
    bus: Int32Array.from(c('trip.bus')),
  }

  /** Places of the stops of a pattern on a run, with the plan for the whole run. */
  const plans = new Map<number, Float32Array>()
  const planOf = (p: number, r: number): Float32Array => {
    const key = p * 1024 + r
    let plan = plans.get(key)
    if (!plan) {
      const begin = timeAt(page, p, runs[r * 2]!)
      const list = [0, 0]
      for (let i = stopFirst[p]!; i < stopFirst[p + 1]!; i++) {
        const j = stopItem[i]! - runItem[r]!
        if (j < 0 || j >= runCount[r]!) continue
        const at = laneAt[r]![j]! + metre[i]!
        if (at > list[list.length - 2]! + 1) list.push(at, Math.max(page.stopTime[i]! - begin, list[list.length - 1]!))
      }
      const end = lengthOf[r]!
      if (end > list[list.length - 2]! + 1) list.push(end, Math.max(timeAt(page, p, runs[r * 2 + 1]!) - begin, list[list.length - 1]! + 1))
      plans.set(key, (plan = Float32Array.from(list)))
    }
    return plan
  }

  return {
    page,
    scripted(from, to) {
      const out: Scripted[] = []
      // A trip may have begun hours before it comes downtown
      setOut(page, from - 10800, to, (trip, day, at) => {
        const p = page.pattern[trip]!
        const k = way[p]!
        for (let r = runFirst[k]!; r < runFirst[k + 1]!; r++) {
          const run = r - runFirst[k]!
          const starts = at + timeAt(page, p, runs[r * 2]!)
          if (starts < from || starts >= to) continue
          const stops: Scripted['stops'][number][] = []
          for (let i = stopFirst[p]! + 1; i < stopFirst[p + 1]!; i++) {
            const j = stopItem[i]! - runItem[r]!
            if (j < 0 || j >= runCount[r]!) continue
            const stands = halt(trip, day, i - stopFirst[p]!, i === stopFirst[p + 1]! - 1)
            const place = Math.min(laneAt[r]![j]! + metre[i]!, lengthOf[r]! - 1)
            // Without passengers a stop is only a place to wait for the timetable
            if (place > (stops[stops.length - 1]?.at ?? 0) + 2) stops.push({ at: place, leaves: at + page.stopTime[i]! - (stands ? 0 : 40), stands })
          }
          const after = run > 0 ? { id: busId(day, trip, run - 1), seconds: Math.max(5, timeAt(page, p, runs[r * 2]!) - timeAt(page, p, runs[r * 2 - 1]!)) } : null
          out.push({ id: busId(day, trip, run), kind: KIND.bus, route: route[r]!, starts, stops, plan: planOf(p, r), after })
        }
      })
      return out
    },
  }
}
