/**
 * What one person does between leaving one door and entering another: pieces of walking and of staying, one after the
 * other, each a pure function of time. Nothing here remembers the second before.
 */
import { crossingOf, type Signal } from '../city/network'
import { hash01 } from '../core/random'
import { along, halfAt, short, type Route } from './people.graph'
import type { Look } from './people.cast'

/** How far along a way somebody is: straight lines between corners, in seconds since 1970 and metres. */
export interface Course {
  route: Route
  t: number[]
  s: number[]
  /** Seconds at which one stands at a kerb and at which one goes on, two numbers each. */
  halts: number[]
}

export interface Go {
  go: true
  t0: number
  t1: number
  course: Course
  /** Metres behind the first of the group, and to the right of the middle of the way. */
  back: number
  aside: number
  /** How much further behind at a door, so that two do not go through it at once. 1: it begins at a door, 2: it ends at one. */
  late: number
  door: number
  /** Loops of legs and arms on the way, and while waiting. */
  low: number
  high: number
  rest: number
}
export interface Stay {
  go: false
  t0: number
  t1: number
  east: number
  north: number
  up: number
  heading: number
  /** What is done here: loops change every so often. Pairs of lower and upper loop, and their shares. */
  doing: readonly Deed[]
  /** Seconds that one of them lasts at least; up to twice as long. */
  slot: number
  /** Height of the feet over the ground given by `up`. */
  lift?: number
}
export type Deed = readonly [low: number, high: number, share: number]

export interface Person {
  seed: number
  /** Asked for only when somebody is seen: most of those who are planned have left again by then. */
  look: () => Look
  pieces: (Go | Stay)[]
  /** Alive between these, seconds since 1970. */
  from: number
  to: number
  /** 0 to 1: the higher, the sooner somebody is left out where not all can be drawn. */
  rank: number
  group: number
  /** The ground there is drawn from a coarser survey: the page puts the feet on it. */
  loose: boolean
  /** The seed of whoever leads this dog: both step aside together. */
  heels?: number
}

/** Seconds in which somebody turns round at the end of a way or sits down. */
export const TURN = 1.4
const EASE = 0.55

/**
 * The course of a group along a way that begins at a moment: they stop at every kerb whose light is against them.
 * Without a signal they look left and right.
 */
export function travel(route: Route, start: number, pace: number, signals: readonly Signal[], seed: number, overrun = 6): Course {
  const t = [start]
  const s = [0]
  const halts: number[] = []
  let now = start
  let at = 0
  for (let k = 0; k < route.kerbs.length; k++) {
    const kerb = route.kerbs[k]!
    const stop = Math.max(at, kerb.from - 0.9)
    now += (stop - at) / pace
    at = stop
    t.push(now)
    s.push(at)
    const need = (kerb.to - kerb.from + 1.5) / (pace * 1.12)
    const signal = signals[kerb.signal]
    let wait = 0
    if (signal) {
      const left = crossingOf(signal, kerb.axis, now * 1000)
      if (left !== 0 && !(left > need)) {
        while (wait < 150 && crossingOf(signal, kerb.axis, (now + wait) * 1000) !== 0) wait++
        wait += 0.3 + 1.3 * hash01(seed, k, 5)
      }
    } else if (hash01(seed, k, 6) < 0.45) wait = 1 + 3 * hash01(seed, k, 7)
    if (wait > 0.9) {
      halts.push(now, now + wait)
      now += wait
      t.push(now)
      s.push(at)
    }
    // Nobody dawdles on the crossing
    now += (kerb.to - at) / (pace * 1.12)
    at = kerb.to
    t.push(now)
    s.push(at)
  }
  now += (route.length + overrun - at) / pace
  t.push(now)
  s.push(route.length + overrun)
  return { route, t, s, halts }
}

/** Moves a course in time without changing it: only where no signal is on the way. */
export function begins(c: Course, start: number): Course {
  const d = start - c.t[0]!
  return { ...c, t: c.t.map((v) => v + d), halts: c.halts.map((v) => v + d) }
}

function line(c: Course, t: number): number {
  const { t: T, s } = c
  const n = T.length - 1
  if (t <= T[0]!) return s[0]! + (t - T[0]!) * 1.1
  if (t >= T[n]!) return s[n]!
  let i = 0
  while (T[i + 1]! < t) i++
  const d = T[i + 1]! - T[i]!
  return d > 1e-6 ? s[i]! + ((s[i + 1]! - s[i]!) * (t - T[i]!)) / d : s[i + 1]!
}

/** Metres gone at a moment: speeding up and slowing down take a second. */
export const metresAt = (c: Course, t: number): number => (line(c, t - EASE) + 2 * line(c, t) + line(c, t + EASE)) / 4

/** When the first of a group has gone so far. */
export function whenAt(c: Course, metres: number): number {
  const { t, s } = c
  const n = s.length - 1
  if (metres <= s[0]!) return t[0]! + (metres - s[0]!) / 1.1
  if (metres >= s[n]!) return t[n]!
  let i = 0
  while (s[i + 1]! < metres) i++
  const d = s[i + 1]! - s[i]!
  return t[i]! + (d > 1e-6 ? ((t[i + 1]! - t[i]!) * (metres - s[i]!)) / d : 0)
}

/** East, up, north, heading, metres walked, room to the left and to the right, 1 while on the way. */
export const PLACE = 8
const A = new Float64Array(4)

function goAt(g: Go, t: number, out: Float64Array): void {
  const { route } = g.course
  let s = metresAt(g.course, t) - g.back
  // At a door everybody goes through the middle, one after the other
  const end = Math.min(1, Math.max(0, Math.min(g.door & 1 ? s : 9, g.door & 2 ? route.length + g.late - s : 9) / 3))
  s -= g.late * (1 - end)
  const half = halfAt(route, s)
  const aside = Math.sign(g.aside) * Math.min(Math.abs(g.aside), Math.max(0.05, half - 0.28)) * end
  along(route, s, aside, A)
  out[0] = A[0]!
  out[1] = A[1]!
  out[2] = A[2]!
  out[3] = A[3]!
  out[4] = s - aside * (A[3]! - route.turn[0]!)
  out[5] = half + aside
  out[6] = half - aside
  out[7] = 1
}

const B = new Float64Array(PLACE)
const smooth = (x: number): number => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x))

/** Where somebody is. Between a way and a stay they turn and step into place. */
export function place(p: Person, t: number, out: Float64Array): void {
  const { pieces } = p
  let k = 0
  let walked = 0
  while (k < pieces.length - 1 && pieces[k]!.t1 <= t) {
    const q = pieces[k++]!
    walked += q.go ? metresAt(q.course, q.t1) - q.back : 1.4
  }
  const q = pieces[k]!
  if (q.go) {
    goAt(q, t, out)
    out[4] = out[4]! + walked
    return
  }
  out[0] = q.east
  out[1] = q.up
  out[2] = q.north
  out[3] = q.heading
  out[4] = walked + 0.7 * smooth((t - q.t0) / TURN) + 0.7 * smooth((t - q.t1 + TURN) / TURN)
  out[5] = out[6] = out[7] = 0
  const before = pieces[k - 1]
  const after = pieces[k + 1]
  if (before?.go && t < q.t0 + TURN) mix(before, q.t0, smooth((t - q.t0) / TURN), out)
  else if (after?.go && t > q.t1 - TURN) mix(after, q.t1, smooth((q.t1 - t) / TURN), out)
}

/** From where a way ends to where one stays. */
function mix(way: Go, t: number, k: number, out: Float64Array): void {
  goAt(way, t, B)
  out[0] = B[0]! + (out[0]! - B[0]!) * k
  out[1] = B[1]! + (out[1]! - B[1]!) * k
  out[2] = B[2]! + (out[2]! - B[2]!) * k
  out[3] = B[3]! + short(out[3]! - B[3]!) * k
}

/** What somebody does between two moments: adds begin, lower loop, upper loop and height of the feet. */
export function deeds(p: Person, from: number, to: number, add: (t: number, low: number, high: number, lift: number) => void): void {
  for (const q of p.pieces) {
    if (q.t1 < from - 60 || q.t0 > to) continue
    if (q.go) {
      add(q.t0, q.low, q.high, 0)
      const { halts } = q.course
      const late = q.back / 1.2
      for (let i = 0; i < halts.length; i += 2) {
        if (halts[i + 1]! - halts[i]! < 1.6 || halts[i + 1]! + late > q.t1) continue
        add(halts[i]! + Math.min(late, 0.8) - 0.1, q.rest, q.high === q.low ? -1 : q.high, 0)
        add(halts[i + 1]! + Math.min(late, 0.8) - 0.1, q.low, q.high, 0)
      }
      continue
    }
    const lift = q.lift ?? 0
    // Slots of a clock of one's own, so that every window finds the same ones
    const first = q.t0 + TURN * 0.55
    const last = q.t1 - TURN * 0.7
    let t = first
    let n = 0
    let before = -1
    const total = q.doing.reduce((a, d) => a + d[2], 0)
    while (t < last && n < 4000) {
      const long = q.slot * (1 + hash01(p.seed, n, 61))
      if (t + long > from - 60 && t < to) {
        let r = hash01(p.seed, n, 62) * total
        let d = q.doing[q.doing.length - 1]!
        for (const e of q.doing) if ((r -= e[2]) < 0) {
          d = e
          break
        }
        const code = d[0] * 4096 + d[1]
        if (code !== before || n === 0) add(t, d[0], d[1], lift)
        before = code
      }
      t += long
      n++
    }
    const next = p.pieces[p.pieces.indexOf(q) + 1]
    if (next?.go) add(last, next.low, next.high, 0)
  }
}
