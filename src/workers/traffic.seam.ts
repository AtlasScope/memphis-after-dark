/**
 * Where two half-hour blocks of the simulation meet, both know most of the same trips, but not at the same place: one car
 * caught a green light that it missed in the other. During the first window of a block every trip therefore changes from
 * the old to the new version at its own moment: where both agree best, so that the car only drives a little faster or
 * waits a little for some seconds. Those who never come near each other fade out here and in there, one by one.
 */
import { hash32 } from '../core/random'
import { TRIP, type CoreWindow } from './traffic.core'

/** Seconds that a change takes, and metres that can be made up in it without anybody noticing. */
const CHANGE = 12
const NEAR = 14
/** Metres that somebody who stands may be put back in that time, so slowly that nobody sees it. */
const BACK = 0.9

const key = (w: CoreWindow, k: number): number => w.route[k]! * 4294967296 + w.id[k]!

/** The window `after` with everybody coming out of `before`. Both cover the same seconds. */
export function seam(before: CoreWindow, after: CoreWindow, seconds: number): CoreWindow {
  const clock = performance.now()
  const known = new Map<number, number>()
  for (let k = 0; k < before.count; k++) known.set(key(before, k), k)
  interface Part {
    w: CoreWindow
    k: number
    from: number
    metres: Float32Array
    flags: number
  }
  const parts: Part[] = []
  const slice = (w: CoreWindow, k: number, from: number, to: number, flags: number): void => {
    const b = w.begin[k]!
    const f = w.first[k]!
    const a = Math.max(from, b)
    const e = Math.min(to, b + w.first[k + 1]! - f)
    if (e - a > 1) parts.push({ w, k, from: a, metres: w.metres.subarray(f + a - b, f + e - b), flags })
  }
  /** Some moment that belongs to the trip, not too near the ends. */
  const moment = (w: CoreWindow, k: number): number => 8 + (hash32(w.id[k]! ^ 0x5bd1e995) % Math.max(1, seconds - 24))
  const all = seconds + 9
  for (let k = 0; k < after.count; k++) {
    const id = key(after, k)
    const o = known.get(id)
    if (o === undefined) {
      if (after.flags[k]! & TRIP.begins) slice(after, k, 0, all, after.flags[k]!)
      else slice(after, k, moment(after, k), all, after.flags[k]! | TRIP.fadesIn | TRIP.begins)
      continue
    }
    known.delete(id)
    const fa = before.first[o]! - before.begin[o]!
    const fb = after.first[k]! - after.begin[k]!
    const from = Math.max(before.begin[o]!, after.begin[k]!)
    const to = Math.min(before.begin[o]! + before.first[o + 1]! - before.first[o]!, after.begin[k]! + after.first[k + 1]! - after.first[k]!)
    if (before.begin[o]! > seconds - 24) {
      slice(after, k, 0, all, after.flags[k]!)
      continue
    }
    let best = Infinity
    let at = -1
    const mid = moment(after, k)
    // Where the new version is when the window ends: nobody may be farther along by then
    const goal = after.metres[Math.min(fb + seconds, after.first[k + 1]! - 1)]!
    for (let q = from; q < Math.min(to, seconds - CHANGE); q++) {
      if (before.metres[fa + q]! > goal + BACK) break
      const off = Math.abs(before.metres[fa + q]! - after.metres[fb + q]!) + Math.abs(q - mid) * 0.004
      if (off < best) {
        best = off
        at = q
      }
    }
    if (best > NEAR) {
      // Two different cars, as far as anybody can see
      const end = before.begin[o]! + before.first[o + 1]! - before.first[o]!
      const cut = Math.min(Math.max(mid, before.begin[o]! + 2), end)
      slice(before, o, 0, cut, (before.flags[o]! & (TRIP.begins | TRIP.bus)) | (cut < end || !(before.flags[o]! & TRIP.ends) ? TRIP.fadesOut : 0) | TRIP.ends)
      const start = Math.max(cut, after.begin[k]!)
      slice(after, k, start, all, start > after.begin[k]! || !(after.flags[k]! & TRIP.begins) ? after.flags[k]! | TRIP.fadesIn | TRIP.begins : after.flags[k]!)
      continue
    }
    const begin = Math.min(before.begin[o]!, after.begin[k]!)
    const end = after.begin[k]! + after.first[k + 1]! - after.first[k]!
    const metres = new Float32Array(end - begin)
    let last = -1
    for (let q = begin; q < end; q++) {
      const a = q < to && q >= before.begin[o]! ? before.metres[fa + q]! : NaN
      const b = q >= after.begin[k]! ? after.metres[fb + q]! : NaN
      let m: number
      if (q <= at || Number.isNaN(b)) m = Number.isNaN(a) ? b : a
      else {
        const u = Math.min(1, (q - at) / CHANGE)
        m = Number.isNaN(a) ? b : a + (b - a) * u * u * (3 - 2 * u)
        if (q <= seconds) m = Math.min(m, Math.max(goal, last))
      }
      // Nobody drives back: he waits until the other version of himself has come
      last = metres[q - begin] = Math.max(m, last - BACK / (CHANGE - 1))
    }
    parts.push({ w: after, k, from: begin, metres, flags: (after.flags[k]! & ~TRIP.begins) | (begin > 0 ? TRIP.begins : 0) })
  }
  for (const o of known.values()) {
    if (before.flags[o]! & TRIP.ends) slice(before, o, 0, all, before.flags[o]!)
    else slice(before, o, 0, moment(before, o), before.flags[o]! | TRIP.fadesOut | TRIP.ends)
  }

  // A bus that has left keeps the delay it had, and loses the difference between the two versions during this window
  const gone: number[] = []
  const old = new Map<number, number>()
  for (let i = 0; i < before.gone.length; i += 3) old.set(before.gone[i]!, before.gone[i + 2]!)
  for (let i = 0; i < after.gone.length; i += 3) {
    const id = after.gone[i]!
    const at = after.gone[i + 2]!
    gone.push(id, at >= after.from ? at : (old.get(id) ?? at), at)
    old.delete(id)
  }
  for (const [id, at] of old) if (at < after.from) gone.push(id, at, at)

  const n = parts.length
  const out: CoreWindow = {
    from: after.from,
    count: n,
    id: new Uint32Array(n),
    route: new Int32Array(n),
    model: new Uint8Array(n),
    trailer: new Uint8Array(n),
    begin: new Int16Array(n),
    first: new Int32Array(n + 1),
    metres: new Float32Array(parts.reduce((s, p) => s + p.metres.length, 0)),
    flags: new Uint8Array(n),
    gone: Float64Array.from(gone),
    took: 0,
  }
  parts.forEach((p, i) => {
    out.id[i] = p.w.id[p.k]!
    out.route[i] = p.w.route[p.k]!
    out.model[i] = p.w.model[p.k]!
    out.trailer[i] = p.w.trailer[p.k]!
    out.begin[i] = p.from
    out.flags[i] = p.flags
    out.metres.set(p.metres, out.first[i]!)
    out.first[i + 1] = out.first[i]! + p.metres.length
  })
  out.took = performance.now() - clock
  return out
}
