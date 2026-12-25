/**
 * Which vehicles there are, how long they are and how they drive. The simulation in the worker needs the lengths, the
 * drawing the rest, and both have to agree on what a number between 0 and 1 stands for.
 *
 * Shares of kinds: vehicle classes counted by the states (car, light truck, bus, single truck, tractor with trailer) come
 * from the counts; the split of cars into bodies follows what is registered in the South, rounded by us.
 */

/** In the order of public/data/models/vehicles.bin. */
export const MODELS = ['sedan', 'hatch', 'crossover', 'suv', 'minivan', 'pickup', 'worktruck', 'van', 'police', 'tractor', 'dryvan', 'reefer', 'flatbed', 'tank', 'container', 'boxtruck', 'dump', 'parcel', 'citybus', 'schoolbus', 'ambulance', 'motorcycle', 'carriage', 'pedicab'] as const
export type Model = (typeof MODELS)[number]
export const MODEL = Object.fromEntries(MODELS.map((m, i) => [m, i])) as Record<Model, number>

/** What pulls and what is pulled: the trailer is 0 for everything that is one piece. */
export interface Make {
  model: number
  trailer: number
  /** Bumper to bumper, metres. */
  length: number
  /** Metres a second squared, setting off and at speed. */
  pull: number
  /** Drives a little faster or slower than others. */
  pace: number
}

const LENGTH: Partial<Record<Model, number>> = { sedan: 4.88, hatch: 4.36, crossover: 4.63, suv: 5.35, minivan: 5.17, pickup: 5.89, worktruck: 5.8, van: 5.98, police: 4.63, boxtruck: 10.6, dump: 8.3, parcel: 7.45, citybus: 12.35, schoolbus: 11, ambulance: 6.95, motorcycle: 2.34, carriage: 6.35, pedicab: 2.75 }
/** Front of the tractor to the end of its trailer. */
const RIG: Partial<Record<Model, number>> = { dryvan: 21.51, reefer: 21.51, flatbed: 19.99, tank: 18.26, container: 17.96 }

type Share = readonly (readonly [Model, number])[]
const CARS: Share = [
  ['crossover', 0.285],
  ['sedan', 0.262],
  ['pickup', 0.158],
  ['suv', 0.122],
  ['hatch', 0.052],
  ['minivan', 0.046],
  ['van', 0.036],
  ['worktruck', 0.028],
  ['motorcycle', 0.004],
  ['police', 0.005],
  ['ambulance', 0.002],
]
const SINGLES: Share = [
  ['boxtruck', 0.46],
  ['parcel', 0.24],
  ['dump', 0.2],
  ['schoolbus', 0.1],
]
const RIGS: Share = [
  ['dryvan', 0.52],
  ['reefer', 0.15],
  ['container', 0.17],
  ['flatbed', 0.1],
  ['tank', 0.06],
]

/** Number for `make` when the bells ring (`school` in src/city/road.ts, 0 to 1): then almost every second truck is a school bus, else none. */
export const bell = (x: number, school: number): number => {
  const s = 0.45 * school
  return x < 1 - s ? (0.9 * x) / (1 - s) : 0.9 + (0.1 * (x - 1 + s)) / s
}

export const KIND = { car: 0, single: 1, rig: 2, bus: 3, carriage: 4, pedicab: 5 } as const

function choose(from: Share, x: number): Model {
  let sum = 0
  for (const [, w] of from) sum += w
  let y = x * sum
  for (const [m, w] of from) if ((y -= w) < 0) return m
  return from[0]![0]
}

const made = new Map<number, Make>()
/** The vehicle for a kind and a number from 0 to 1. The same numbers always give the same vehicle. */
export function make(kind: number, x: number): Make {
  // 512 steps are finer than any share above and keep the list of answers short
  const k = Math.floor(x * 512)
  const key = kind * 512 + k
  let m = made.get(key)
  if (!m) {
    const at = (k + 0.5) / 512
    const spread = ((k * 0.754877666) % 1) - 0.5
    if (kind === KIND.rig) {
      const t = choose(RIGS, at)
      m = { model: MODEL.tractor, trailer: MODEL[t], length: RIG[t]!, pull: 0.75, pace: 0.97 + spread * 0.06 }
    } else if (kind === KIND.single) {
      const t = choose(SINGLES, at)
      m = { model: MODEL[t], trailer: 0, length: LENGTH[t]!, pull: 1.15, pace: 0.97 + spread * 0.1 }
    } else if (kind === KIND.bus) m = { model: MODEL.citybus, trailer: 0, length: LENGTH.citybus!, pull: 1.05, pace: 0.95 }
    // Between a walk and a slow trot on the bigger streets, and what a strong pair of legs can pull
    else if (kind === KIND.carriage) m = { model: MODEL.carriage, trailer: 0, length: LENGTH.carriage!, pull: 0.5, pace: 0.175 }
    else if (kind === KIND.pedicab) m = { model: MODEL.pedicab, trailer: 0, length: LENGTH.pedicab!, pull: 0.7, pace: 0.26 }
    else {
      const t = choose(CARS, at)
      m = { model: MODEL[t], trailer: 0, length: LENGTH[t]!, pull: t === 'motorcycle' ? 2.6 : 1.9 + spread * 0.7, pace: 1.03 + spread * 0.2 }
    }
    made.set(key, m)
  }
  return m
}

/** Bumper to bumper, or nose to wheel. */
export const lengthOf = (m: Model): number => LENGTH[m] ?? RIG[m] ?? 5
