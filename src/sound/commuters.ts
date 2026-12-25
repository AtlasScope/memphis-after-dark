/**
 * Whoever drives past on the main streets and motorways outside downtown. The simulation keeps no single cars there, only
 * strands of lanes and for every vehicle a short list of times and places; where it is follows from the two before and after.
 */
import { WINDOW } from '../workers/traffic.core'
import { CELL, CELLS, type Strands, type WideWindow } from '../workers/traffic.wide'
import { NODE, glide, nodePlace, nodeRest, nodeTime } from '../world/traffic/glide'
import type { Followable } from '../world/World'
import { ENGINE, silent, vehicle } from './drivers'
import type { Place } from './listener'

type Minutes = Pick<WideWindow, 'first' | 'rows' | 'nodes' | 'starts' | 'ends'>
type Lines = Pick<Strands, 'first' | 'step' | 'points' | 'cellFirst' | 'cellStrand' | 'cellFrom' | 'cellTo'>

/** What the traffic system knows about the wide city. */
export interface Strips {
  readonly s: Lines
  window(index: number): Minutes | undefined
}

/** Seconds before and after a moment over which speed is measured, so that it does not jump where a course has a corner. */
const HALF = 0.4

export class Commuters {
  constructor(private readonly strips: () => Strips | null) {}

  /** Whoever can be heard within `reach` metres of a place. */
  near(ms: number, x: number, z: number, reach: number): Followable[] {
    const strips = this.strips()
    const index = Math.floor(ms / 1000 / WINDOW)
    const w = strips?.window(index)
    if (!strips || !w) return []
    const now = ms / 1000 - index * WINDOW
    const tick = (now + NODE.before) * NODE.ticks
    const out: Followable[] = []
    for (const [a, [from, to]] of passing(strips.s, x, z, reach)) {
      const end = w.first[a + 1]!
      const lo = after(w.ends, w.first[a]!, end, tick)
      const hi = after(w.starts, lo, end, tick + 1e-3)
      for (let r = lo; r < hi; r++) {
        const metres = driven(w, r, now)
        if (metres === null || metres < from || metres > to) continue
        const p = place(strips.s, a, metres - ENGINE.back)
        // Where fewer drive on than came, those with the highest numbers have turned off.
        if (Math.hypot(p.x - x, p.z - z) > reach || p.share < (w.rows[r * 4 + 2]! & 65535) / 65536 + 0.01) continue
        const driver = this.driver(w, a, r)
        if (!silent(driver, pace(w, r, now, metres))) out.push(driver)
      }
    }
    return out
  }

  private driver(w: Minutes, a: number, r: number): Followable {
    const word = w.rows[r * 4]!
    const number = w.rows[r * 4 + 3]!
    let known = w
    return vehicle(`road-w${a}-${number}`, (word >>> 21) & 31, word >>> 26, (ms): Place | null => {
      const strips = this.strips()
      const index = Math.floor(ms / 1000 / WINDOW)
      const w = strips?.window(index)
      if (!strips || !w) return null
      if (w !== known) {
        known = w
        const end = w.first[a + 1]!
        for (r = w.first[a]!; r < end && w.rows[r * 4 + 3] !== number; ) r++
        if (r === end) r = -1
      }
      const now = ms / 1000 - index * WINDOW
      const metres = r < 0 ? null : driven(w, r, now)
      if (metres === null) return null
      const p = place(strips.s, a, metres - ENGINE.back)
      return { x: p.x, y: p.y + ENGINE.up, z: p.z, heading: Math.atan2(p.dx, -p.dz), speed: pace(w, r, now, metres) }
    })
  }
}

/** Strands that come within reach of a place, each with the metres from which to which it does. */
function passing(s: Lines, x: number, z: number, reach: number): Map<number, [from: number, to: number]> {
  const out = new Map<number, [number, number]>()
  const at = (v: number): number => Math.min(CELLS - 1, Math.max(0, Math.floor(v / CELL + CELLS / 2)))
  for (let j = at(z - reach); j <= at(z + reach); j++)
    for (let i = at(x - reach); i <= at(x + reach); i++) {
      const k = j * CELLS + i
      for (let e = s.cellFirst[k]!; e < s.cellFirst[k + 1]!; e++) {
        const a = s.cellStrand[e]!
        const step = s.step[a]!
        const last = Math.min(s.first[a + 1]! - s.first[a]! - 1, Math.ceil(s.cellTo[e]! / step))
        for (let n = Math.floor(s.cellFrom[e]! / step); n <= last; n++) {
          const q = (s.first[a]! + n) * 4
          if (Math.hypot(s.points[q]! - x, s.points[q + 2]! - z) > reach + step) continue
          const known = out.get(a)
          if (!known) out.set(a, [(n - 1) * step, (n + 1) * step])
          else {
            known[0] = Math.min(known[0], (n - 1) * step)
            known[1] = Math.max(known[1], (n + 1) * step)
          }
        }
      }
    }
  return out
}

/** Metres that the front bumper of vehicle `r` has come by second `now` of the window, or null if it is not under way. */
function driven({ rows, nodes }: Minutes, r: number, now: number): number | null {
  const tick = (now + NODE.before) * NODE.ticks
  let n = rows[r * 4 + 1]!
  const last = n + ((rows[r * 4]! >>> 16) & 31)
  while (n < last - 1 && (nodes[n + 1]! & 8191) < tick) n++
  const p = nodes[n]!
  const q = nodes[n + 1]!
  if ((p & 8191) > tick || (q & 8191) < tick) return null
  const t = nodeTime(p)
  const from = nodePlace(p)
  return from + glide(now - t, nodeTime(q) - t, nodePlace(q) - from, nodeRest(p), nodeRest(q))
}

function pace(w: Minutes, r: number, now: number, metres: number): number {
  const just = driven(w, r, now - HALF)
  const soon = driven(w, r, now + HALF)
  if (just === null && soon === null) return 0
  return Math.max(0, ((soon ?? metres) - (just ?? metres)) / (just === null || soon === null ? HALF : 2 * HALF))
}

const spot = { x: 0, y: 0, z: 0, dx: 0, dz: 0, share: 0 }
/** The point of a strand, the way it runs there and how many of its vehicles come by, 0..1. */
function place(s: Lines, a: number, metres: number): typeof spot {
  const first = s.first[a]!
  const d = metres / s.step[a]!
  const k = Math.min(s.first[a + 1]! - first - 2, Math.max(0, Math.floor(d)))
  const f = d - k
  const i = (first + k) * 4
  const q = s.points
  spot.dx = q[i + 4]! - q[i]!
  spot.dz = q[i + 6]! - q[i + 2]!
  spot.x = q[i]! + spot.dx * f
  spot.y = q[i + 1]! + (q[i + 5]! - q[i + 1]!) * f
  spot.z = q[i + 2]! + spot.dz * f
  spot.share = q[i + 3]! + (q[i + 7]! - q[i + 3]!) * Math.min(1, Math.max(0, f))
  return spot
}

/** First place from lo to hi at which a list that only grows is not below x. */
function after(list: Uint16Array, lo: number, hi: number, x: number): number {
  while (lo < hi) {
    const m = (lo + hi) >> 1
    if (list[m]! < x) lo = m + 1
    else hi = m
  }
  return lo
}
