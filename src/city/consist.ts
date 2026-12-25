/**
 * What a train is made of. Lengths are those of real cars between the faces of their couplers. Which cars a train gets
 * follows from its kind, its railroad and its number alone, so a train looks the same to everybody who meets it.
 */
import { hash01 } from '../core/random'

export type Railroad = 'UP' | 'BNSF' | 'CN' | 'NS' | 'CSX' | 'Amtrak'
export type Kind = 'stack' | 'auto' | 'mixed' | 'coal' | 'empty' | 'grain' | 'tank' | 'steel' | 'passenger'

/** Metres between coupler faces, metres between the middles of the trucks, and tonnes without and with a load. */
export const STOCK = {
  gevo: { length: 22.3, trucks: 13.9, empty: 196, loaded: 196 },
  sd70: { length: 22.6, trucks: 14.6, empty: 192, loaded: 192 },
  gp38: { length: 18.0, trucks: 10.4, empty: 118, loaded: 118 },
  charger: { length: 21.9, trucks: 13.1, empty: 122, loaded: 122 },
  sleeper: { length: 25.91, trucks: 18.1, empty: 72, loaded: 76 },
  diner: { length: 25.91, trucks: 18.1, empty: 75, loaded: 79 },
  lounge: { length: 25.91, trucks: 18.1, empty: 73, loaded: 78 },
  coach: { length: 25.91, trucks: 18.1, empty: 71, loaded: 79 },
  /** One 53-foot well, with one box or two on top of each other. */
  well: { length: 21.6, trucks: 16.9, empty: 24, loaded: 74 },
  autorack: { length: 28.6, trucks: 19.8, empty: 46, loaded: 70 },
  hopper: { length: 18.0, trucks: 12.9, empty: 28, loaded: 129 },
  tank: { length: 18.2, trucks: 13.3, empty: 34, loaded: 129 },
  gondola: { length: 17.7, trucks: 12.7, empty: 29, loaded: 120 },
  coal: { length: 16.2, trucks: 12.3, empty: 19, loaded: 129 },
  boxcar: { length: 17.7, trucks: 12.4, empty: 31, loaded: 95 },
  hicube: { length: 20.7, trucks: 14.2, empty: 38, loaded: 110 },
  lumber: { length: 24.4, trucks: 18.3, empty: 28, loaded: 110 },
  coil: { length: 15.9, trucks: 9.9, empty: 32, loaded: 129 },
} as const
export type CarType = keyof typeof STOCK

export interface Car {
  type: CarType
  /** Metres from the front of the train to the front of this car, and half its length. */
  at: number
  half: number
  /** Facing the other way: engines at the end of a train. */
  back: boolean
  /** 0 empty, 1 full; for wells the number of boxes on top of each other over two. */
  load: number
  /** Decides colour, number, dirt and graffiti. */
  seed: number
  /** Whose colours an engine wears. */
  owner: Railroad
}

export interface Consist {
  railroad: Railroad
  kind: Kind
  cars: readonly Car[]
  /** Metres from the first coupler to the last. */
  length: number
  engines: number
  /** Metric tons, engines included. */
  tonnes: number
}

export const isEngine = (t: CarType): boolean => t === 'gevo' || t === 'sd70' || t === 'gp38' || t === 'charger'

/** Shares of car types in mixed freight: hoppers, tank cars and gondolas lead, as in the pictures taken from the bluff. */
const MIXED: readonly (readonly [CarType, number])[] = [
  ['hopper', 0.27],
  ['tank', 0.24],
  ['gondola', 0.13],
  ['boxcar', 0.13],
  ['hicube', 0.08],
  ['lumber', 0.06],
  ['coil', 0.05],
  ['coal', 0.04],
]

/** Cars of a kind that follow each other in blocks, because a yard sorts them by where they go. */
const RUNS: Record<Kind, number> = { stack: 9, auto: 30, mixed: 3.4, coal: 200, empty: 200, grain: 200, tank: 200, steel: 7, passenger: 1 }
const SINGLE: Partial<Record<Kind, CarType>> = { stack: 'well', auto: 'autorack', coal: 'coal', empty: 'coal', grain: 'hopper', tank: 'tank' }

/** Cars in a usual train of each kind, from the shortest to the longest. */
const COUNT: Record<Kind, readonly [number, number]> = { stack: [55, 120], auto: [34, 72], mixed: [28, 125], coal: [100, 130], empty: [100, 130], grain: [80, 110], tank: [60, 96], steel: [35, 90], passenger: [7, 7] }

const pick = (list: readonly (readonly [CarType, number])[], x: number): CarType => {
  for (const [t, w] of list) if ((x -= w) < 0) return t
  return list[0]![0]
}

/**
 * The cars of one train.
 * `longest`: room in the timetable, metres. `seed`: number of the train. `turned`: seen from its other end, as after a
 * stay in a yard from which it leaves the way it came.
 */
export function consist(railroad: Railroad, kind: Kind, longest: number, seed: number, both = false): Consist {
  const r = (k: number, j = 0) => hash01(seed, k, j)
  const cars: Car[] = []
  let at = 0
  let tonnes = 0
  let engines = 0
  const add = (type: CarType, load: number, back = false, owner = railroad) => {
    const s = STOCK[type]
    cars.push({ type, at, half: s.length / 2, back, load, seed: Math.floor(hash01(seed, cars.length, 77) * 1e9), owner })
    at += s.length
    tonnes += s.empty + (s.loaded - s.empty) * load
    if (isEngine(type)) engines++
  }
  if (kind === 'passenger') {
    add('charger', 1)
    for (const t of ['sleeper', 'sleeper', 'diner', 'lounge', 'coach', 'coach', 'coach'] as const) add(t, 0.6)
    return { railroad, kind, cars, length: at, engines, tonnes }
  }
  const heavy = kind === 'coal' || kind === 'grain' || kind === 'tank' || kind === 'steel'
  const [lo, hi] = COUNT[kind]
  // Most trains are of middling length, few are very long.
  let count = Math.round(lo + (hi - lo) * Math.pow(r(1), 1.5))
  const sample = SINGLE[kind] ?? 'hopper'
  const front = kind === 'mixed' && count < 45 ? 1 + Math.floor(r(2) * 1.6) : 2 + (r(2) < (kind === 'stack' ? 0.45 : 0.2) ? 1 : 0)
  // One train in four has engines at its end as well, long and heavy ones nearly always; trains that go back the way they
  // came have them on both ends.
  const rear = both ? Math.min(front, 2) : r(3) < (heavy ? 0.85 : count > 95 ? 0.7 : 0.12) ? 1 + (heavy && r(4) < 0.3 ? 1 : 0) : 0
  const engine = (k: number): [CarType, Railroad] => {
    // Railroads lend each other engines all the time.
    const guests: Railroad[] = ['UP', 'BNSF', 'NS', 'CSX', 'CN']
    const owner = r(5, k) < 0.16 ? guests[Math.floor(r(6, k) * guests.length)]! : railroad
    const old = kind === 'mixed' && count < 50 && r(7) < 0.35
    const gevo = owner === 'BNSF' ? 0.8 : owner === 'UP' ? 0.5 : owner === 'CN' ? 0.55 : owner === 'NS' ? 0.45 : 0.7
    return [old ? 'gp38' : r(8, k) < gevo ? 'gevo' : 'sd70', owner]
  }
  for (let k = 0; k < front; k++) {
    const [t, owner] = engine(k)
    add(t, 1, k > 0 && r(9, k) < 0.5, owner)
  }
  const room = longest - rear * STOCK.sd70.length - at
  if (kind === 'mixed' || kind === 'steel') {
    let left = count
    for (let block = 0; left > 0; block++) {
      if (at >= room) break
      const type = kind === 'steel' && r(10, block) < 0.7 ? (r(11, block) < 0.7 ? 'coil' : 'gondola') : pick(MIXED, r(12, block))
      const n = Math.min(left, 1 + Math.floor(-Math.log(1 - 0.98 * r(13, block)) * RUNS[kind]))
      const load = r(14, block) < 0.55 ? 1 : 0
      for (let i = 0; i < n; i++) if (at + STOCK[type].length < longest - rear * STOCK.sd70.length) add(type, load)
      left -= n
    }
  } else {
    count = Math.min(count, Math.floor(room / STOCK[sample].length))
    let load = 1
    for (let i = 0; i < count; i++) {
      if (kind === 'stack') {
        const x = r(15, i)
        load = x < 0.8 ? 1 : x < 0.95 ? 0.5 : 0
      } else load = kind === 'empty' ? 0 : 1
      add(sample, load)
    }
  }
  for (let k = 0; k < rear; k++) {
    const [t, owner] = engine(20 + k)
    add(t, 1, true, owner)
  }
  return { railroad, kind, cars, length: at, engines, tonnes }
}

/** The same train seen from its other end. */
export function turned(c: Consist): Consist {
  return { ...c, cars: c.cars.map((v) => ({ ...v, at: c.length - v.at - STOCK[v.type].length, back: !v.back })).toReversed() }
}
