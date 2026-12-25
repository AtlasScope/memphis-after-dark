/**
 * Horse carriages and pedicabs for the visitors. They go through the same streets, lights and queues as everybody else, at the
 * pace of a horse or of a strong pair of legs, and wait at their stand between two rounds. Where they go comes from
 * pipeline/traffic_rides.py; when they are out is our own guess: in the evening, longer at the end of the week, not in the rain.
 */
import type { Levers } from '../city/levers'
import { roadDay, roadMoment, type RoadDay } from '../city/road'
import type { Columns } from '../city/network'
import { KIND, make } from '../world/traffic/fleet'
import type { Scripted } from './traffic.core'
import { SEG, type Streets } from './traffic.streets'

/** One way in the file: from the stable to the stand, some rounds that end there, and home. */
interface Way {
  kind: 'carriage' | 'pedicab'
  route: number
  rounds: number
  /** Metres along the lane of the stand, its place among the lanes of the way, and the number of lanes in a round. */
  stand: number
  first: number
  each: number
}

/**
 * A round and the rest after it take half an hour, and everybody sets off two minutes before the full or the half hour. So
 * they all rest while one block of the simulation hands over to the next, and both blocks have them at the same place.
 */
const ROUND = 1800
const EARLY = 120
/** Share of their pace that is left between queues and corners. */
const USUAL = { carriage: 0.95, pedicab: 0.98 }
/** No outing is longer than this. */
export const OUTING = 46000

export interface Rides {
  /** Outings that touch the time between two moments, in seconds since 1970. */
  scripted(from: number, to: number, levers: Readonly<Levers>, flooded: boolean): Scripted[]
}

/** Hour of the first departure from the stand and whether it is a long evening, or null for a day at home. */
function hours(ride: number, d: RoadDay, game: boolean): [hour: number, long: boolean] | null {
  const busy = d.weekday === 5 || d.weekday === 6 || (d.month === 12 && d.date === 31)
  const sunday = d.weekday === 0
  switch (ride) {
    case 0:
      return busy ? [16.5, true] : sunday ? [13, false] : [18, false]
    case 1:
      return busy ? [18.5, true] : sunday ? [14.5, false] : null
    case 2:
      return busy ? [17.5, true] : d.weekday === 1 && !game ? null : [18, false]
  }
  return busy ? [18, true] : game ? [17.5, false] : null
}

export function buildRides(streets: Streets, file: Columns): Rides {
  const ways = (file.info.rides as Way[] | undefined) ?? []
  const { segFirst, segPiece, segAt, segFrom, lanes, rules } = streets
  const plans = ways.map((w) => {
    // Metres at which each visit to the stand happens
    const at: number[] = []
    let n = 0
    for (let s = segFirst[w.route]!; s < segFirst[w.route + 1]!; s++) {
      if (segPiece[s]! >= lanes) continue
      const k = n++ - w.first
      if (k >= 0 && k % w.each === 0 && k / w.each <= w.rounds) at.push(segAt[s]! - segFrom[s]! + w.stand)
    }
    // How long the way to each of them takes without queues
    const pace = make(KIND[w.kind], 0.5).pace * USUAL[w.kind]
    const { segs, first, limit, wait, blocks } = rules
    const reach: number[] = []
    let time = 0
    let q = 0
    let end = 0
    for (let g = first[w.route]!; g < first[w.route + 1]!; g++) {
      const j = g * SEG.size
      const p = segs[j + SEG.piece]! | 0
      const size = segs[j + SEG.to]! - segs[j + SEG.from]!
      const v = limit[p]! * pace
      while (q < at.length && at[q]! <= segs[j + SEG.at]! + size) reach.push(time + (at[q++]! - segs[j + SEG.at]!) / v)
      time += size / v + (p >= blocks ? wait[p - blocks]! : 0)
      end = segs[j + SEG.at]! + size
    }
    return { at, reach, time, end }
  })
  return {
    scripted(from, to, levers, flooded) {
      const out: Scripted[] = []
      if (!ways.length || flooded || levers.weather === 'rain' || levers.weather === 'storm' || levers.weather === 'snow') return out
      for (let day = Math.floor((from - OUTING) / 86400) - 1; day <= Math.floor(to / 86400) + 1; day++) {
        const d = roadDay(day)
        // Ways come in pairs: the short evening and the long one
        for (let ride = 0; ride * 2 < ways.length; ride++) {
          const h = hours(ride, d, levers.event === 'grizzlies')
          if (!h) continue
          const k = ride * 2 + (h[1] ? 1 : 0)
          const { at, reach, time, end } = plans[k]!
          const leaves = roadMoment(day, h[0]) / 1000 - EARLY
          // Out early enough to rest a little before the first round
          const starts = leaves - reach[0]! - 420
          if (starts >= to || leaves + at.length * ROUND + 1800 < from) continue
          const plan = [0, 0]
          at.forEach((metre, i) => {
            const here = i ? leaves - starts + (i - 1) * ROUND + reach[i]! - reach[i - 1]! : reach[0]!
            plan.push(metre, here, metre + 0.01, Math.max(here + 60, leaves - starts + i * ROUND))
          })
          plan.push(end, plan[plan.length - 1]! + time - reach[reach.length - 1]!)
          out.push({
            id: (0x7f000000 + (day & 1023) * 8 + ride) >>> 0,
            kind: KIND[ways[k]!.kind],
            route: ways[k]!.route,
            starts,
            stops: at.map((metre, i) => ({ at: metre, leaves: leaves + i * ROUND, stands: 60 })),
            plan,
            after: null,
          })
        }
      }
      return out
    },
  }
}
