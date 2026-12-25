/**
 * Who walks by, step by step: the very feet that are drawn, each of them heard as its heel comes down. In every loop of
 * walking or running the left heel lands as a round begins and the right one half a round later
 * (pipeline/models/people/motion.py), and how far somebody has walked says where in the round they are.
 */
import type { Clip } from '../workers/people.decode'
import { ACT, ACTS, LOOK, POINT, POINTS, WINDOW, type PeopleWindow } from '../workers/people.window'

/** Places in the list of skeletons. */
export const CHILD = 2
const DOG = 3

export interface Footfall {
  /** Scene time in seconds. */
  t: number
  x: number
  y: number
  z: number
  metres: number
  /** Number of the person in the crowd, and of the step on their way. */
  who: number
  step: number
  /** What the legs are doing, and which skeleton they belong to. */
  gait: string
  body: number
}

/** Metres that person `i` has walked `s` seconds into the window, along the same smooth curve as in the picture. */
function walked({ points }: PeopleWindow, i: number, s: number): number {
  const at = Math.min(Math.floor(s), WINDOW - 1)
  const f = s - at
  const p = (i * POINTS + at) * POINT + 3
  const [a, b, c, d] = [points[p]!, points[p + POINT]!, points[p + 2 * POINT]!, points[p + 3 * POINT]!]
  return b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))
}

/** Everybody on foot during half a minute, and the loops they move in. */
export interface Walkers {
  window: PeopleWindow
  clips: readonly Pick<Clip, 'name' | 'stride'>[]
}

/** The heels that come down after `from` and no later than `to`, in seconds of scene time, of the `most` people nearest to the ear and within `reach` metres. */
export function footfalls({ window: w, clips }: Walkers, from: number, to: number, ear: { x: number; y: number; z: number }, reach: number, most: number): Footfall[] {
  const begin = w.index * WINDOW
  const a = Math.max(0, from - begin)
  const b = Math.min(WINDOW, to - begin)
  if (!(b > a)) return []
  const at = Math.min(Math.floor(b), WINDOW - 1)
  const { points, span, acts, look } = w
  const near: { i: number; x: number; y: number; z: number; metres: number }[] = []
  for (let i = 0; i < w.n; i++) {
    if (b < span[i * 2]! || a > span[i * 2 + 1]!) continue
    const p = (i * POINTS + at + 1) * POINT
    const x = points[p]! + (points[p + POINT]! - points[p]!) * (b - at)
    const z = points[p + 2]! + (points[p + 2 + POINT]! - points[p + 2]!) * (b - at)
    // Thousands may be out, and nearly all of them are too far away.
    if (Math.abs(x - ear.x) > reach || Math.abs(z - ear.z) > reach) continue
    const y = points[p + 1]! + (points[p + 1 + POINT]! - points[p + 1]!) * (b - at)
    const metres = Math.hypot(x - ear.x, y - ear.y, z - ear.z)
    if (metres < reach) near.push({ i, x, y, z, metres })
  }
  const out: Footfall[] = []
  for (const { i, ...place } of near.sort((p, q) => p.metres - q.metres).slice(0, most)) {
    let o = i * ACTS * ACT
    for (let k = 1; k < ACTS && acts[i * ACTS * ACT + k * ACT]! <= b; k++) o += ACT
    const clip = clips[acts[o + 1]!]
    const body = look[i * LOOK + 6]!
    // Whoever stands, sits, rides or dances does not get anywhere by it, and paws make no sound.
    const round = body === DOG ? 0 : (clip?.stride[body] ?? 0) * look[i * LOOK]!
    if (!clip || !round) continue
    const before = (2 * walked(w, i, a)) / round
    const after = (2 * walked(w, i, b)) / round
    for (let step = Math.floor(before) + 1; step <= after; step++) out.push({ ...place, t: begin + a + ((step - before) / (after - before)) * (b - a), who: w.who[i]!, step, gait: clip.name, body })
  }
  return out
}
