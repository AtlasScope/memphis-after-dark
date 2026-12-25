/**
 * Where birds stand, graze and float: the edge of the water, squares where people drop crumbs, lawns, the still water of the
 * harbor. Which places are taken, and when their birds come and leave, follows from the date alone; where exactly each bird
 * stands, from the ground and the river.
 */
import { sunCrossing } from '../../city/evening'
import type { Levers } from '../../city/levers'
import { fliesIn, season, WADERS, type Species } from '../../city/nature'
import { clamp, smoothstep } from '../../core/math'
import { hash01, hash32 } from '../../core/random'
import { fromLocal, localParts } from '../../core/time'

export interface Perch {
  id: string
  species: Species
  /** On the water instead of on its feet. */
  float: boolean
  /** Middle of the place in the scene. */
  x: number
  y: number
  z: number
  count: number
  /** x, y, z and heading of each bird. */
  spots: Float32Array
  /** How wide and how high they circle when something startles them, meters. */
  around: number
  high: number
  /** How close a visitor may come to any of them. */
  shy: number
  /** Scene time from which to which they are down. Before and after it they are on the wing. */
  from: number
  until: number
  /** True where something startles them every few minutes. */
  nervous: boolean
  own: number
  /** The same for the shader, where numbers are short. */
  seed: number

  // What changes from one picture to the next: see bring()
  /** Seconds on a clock of its own. */
  t: number
  /** 0 on the ground, 1 on the wing by its own habits, and how much that changes in a second. */
  up: number
  rising: number
  /** How far away they still are, or again, meters, and how fast that changes; and the share that is shown. */
  off: number
  leaving: number
  shown: number
}

/** What the places are asked of the world: height of the ground and of the water, meters in the scene. */
export interface Lie {
  ground(east: number, north: number): number
  water(east: number, north: number): number
}

interface Place {
  species: Species
  e: number
  n: number
  /** Reach of the place east and north, meters, and what is left free in its middle: a fountain, a monument. */
  wide: number
  deep: number
  free: number
  most: number
  around: number
  high: number
}
const PLACES: readonly Place[] = [
  // Court Square, on the paving round the fountain
  { species: 'pigeon', e: 749, n: 114, wide: 10.2, deep: 10.2, free: 6.3, most: 30, around: 30, high: 17 },
  { species: 'pigeon', e: 787, n: -557, wide: 11, deep: 8, free: 0, most: 18, around: 22, high: 13 },
  { species: 'pigeon', e: 793, n: 449, wide: 24, deep: 18, free: 6, most: 24, around: 38, high: 18 },
  { species: 'pigeon', e: 544, n: 243, wide: 13, deep: 16, free: 0, most: 16, around: 26, high: 14 },
  { species: 'pigeon', e: 515, n: -552, wide: 6, deep: 4.5, free: 0, most: 12, around: 18, high: 13 },
  // The old cobblestones of the landing
  { species: 'pigeon', e: 304, n: -92, wide: 9, deep: 24, free: 0, most: 26, around: 34, high: 12 },
  // Lawns: Tom Lee Park, the island
  { species: 'canadaGoose', e: -292, n: -1010, wide: 24, deep: 30, free: 0, most: 14, around: 120, high: 26 },
  { species: 'canadaGoose', e: 68, n: 40, wide: 18, deep: 34, free: 0, most: 11, around: 110, high: 28 },
  { species: 'canadaGoose', e: -640, n: -1640, wide: 16, deep: 22, free: 0, most: 9, around: 110, high: 26 },
]
/** Gulls rest on the still water of the harbor and its mouth. */
const RAFTS: readonly (readonly [e: number, n: number, wide: number, deep: number, most: number])[] = [
  [205, 300, 26, 90, 34],
  [150, -290, 30, 34, 26],
  [255, 1250, 26, 90, 30],
  [330, 2300, 24, 90, 22],
]

const HOUR = 3600000
/** Heron and egret keep to a place for this long. */
const WATCH = 2.5 * HOUR
const CELL = 150
/** Meters of water's edge that a cell with an edge holds on average. */
const EDGE = 170
const FISHER = { around: 55, high: 15, shy: 24 } as const

/** Meters a second on the way here and away, and how far they get before nobody can see them any more. */
const PACE = 11
const SIGHT = 900

/** The share of its flight up to the circle that a flock does in a second: wide circles take their time. Down it goes slower. */
export const tempo = (p: Pick<Perch, 'around'>): number => 6.5 / p.around
export const DOWN = 0.7
/** Seconds between the ground and the edge of sight. */
const coming = (around: number): number => 1 / (DOWN * tempo({ around })) + 3 + SIGHT / PACE

const every = (seed: number): number => 240 + 260 * hash01(seed, 1)
/** Rises to 1 when something startles a flock on the ground, and falls when it settles again: every few minutes. */
function startled(p: Perch, ms: number): number {
  const s = (ms / 1000 + 5000 * hash01(p.own, 2)) % every(p.own)
  const stay = 10 + 9 * hash01(p.own, 3)
  return clamp(s * tempo(p)) * clamp(1 - (s - stay) * DOWN * tempo(p))
}
/** How far up they are by their own habits: they arrive, are startled now and then, and leave. */
function aloft(p: Perch, ms: number): number {
  const s = Math.max(p.from - ms, ms - p.until) / 1000
  return Math.max(clamp(s * DOWN * tempo(p)), p.nervous ? startled(p, ms) : 0)
}

/** Brings the birds of a place to where they are at this moment. */
export function bring(p: Perch, ms: number): void {
  p.t = (ms / 1000 + 7200 * hash01(p.own, 4)) % 7200
  p.up = aloft(p, ms)
  p.rising = (aloft(p, ms + 40) - aloft(p, ms - 40)) / 0.08
  const s = Math.max(p.from - ms, ms - p.until) / 1000 - 1 / (DOWN * tempo(p)) - 3
  p.off = Math.max(0, s * PACE)
  p.leaving = s <= 0 ? 0 : ms > p.until ? PACE : -PACE
  p.shown = 1 - smoothstep(0.7 * SIGHT, SIGHT, p.off)
}

type Daylight = (altitude: number) => readonly [from: number, until: number]
/** From when to when on the local day of `ms` the sun stands above an altitude in degrees. Every quarter of a degree is asked once. */
function daylight(ms: number): Daylight {
  const known: (readonly [from: number, until: number])[] = []
  return (altitude) => {
    const k = Math.round(altitude * 4)
    return (known[k + 90] ??= [sunCrossing(ms, k / 4, true), sunCrossing(ms, k / 4)])
  }
}

/** Where the ground meets the water near a place: ankle deep. Null where there is no edge. */
function edgeNear(lie: Lie, e: number, n: number, seed: number): readonly [e: number, n: number, y: number, facing: number] | null {
  const wet = (x: number, y: number) => lie.ground(x, y) < lie.water(x, y)
  const first = wet(e, n)
  for (let k = 0; k < 8; k++) {
    const a = 2 * Math.PI * (hash01(seed, 5) + k / 8)
    const [s, c] = [Math.sin(a), Math.cos(a)]
    for (const far of [35, 75]) {
      if (wet(e + s * far, n + c * far) === first) continue
      let [near, past] = [far === 35 ? 0 : 35, far]
      for (let i = 0; i < 9; i++) {
        const mid = (near + past) / 2
        if (lie.ground(e + s * mid, n + c * mid) < lie.water(e, n) - 0.12 === first) near = mid
        else past = mid
      }
      const at = first ? near : past
      const [x, y] = [e + s * at, n + c * at]
      const up = lie.ground(x, y)
      // Looks at the water, more or less
      return Math.abs(up - lie.water(x, y)) < 0.4 ? [x, y, up, a + (first ? Math.PI : 0) + (hash01(seed, 6) - 0.5) * 2.2] : null
    }
  }
  return null
}

export class Perches {
  // Both with the height of the ground they were looked for on: it changes while the finer map is still on its way
  private edges = new Map<string, { ground: number; edge: ReturnType<typeof edgeNear> }>()
  private spots = new Map<string, { ground: number; at: Float32Array }>()
  private today = { from: 0, until: 0, light: daylight(0) }

  constructor(private lie: Lie) {}

  /** Every place that is taken now within reach of a visitor. `all`: look at every edge at once, for a still picture. */
  around(ms: number, levers: Readonly<Levers>, east: number, north: number, reach: number, all: boolean): Perch[] {
    const out: Perch[] = []
    if (ms < this.today.from || ms >= this.today.until) {
      const { year, month, day } = localParts(ms)
      this.today = { from: fromLocal(year, month, day), until: fromLocal(year, month, day + 1), light: daylight(ms) }
    }
    this.waders(ms, levers, east, north, Math.min(reach, 1100), all, out)
    if (fliesIn(levers) > 0.2)
      PLACES.forEach((p, i) => {
        if (Math.hypot(p.e - east, p.n - north) > reach) return
        const seed = hash32(i * 977 + 5)
        const pigeon = p.species === 'pigeon'
        // They go to roost at dusk. Pigeons come in other numbers every hour, changed while something has startled them, and
        // geese graze here for an hour and then somewhere else.
        const long = every(seed) * 8000
        const shift = (5000 * hash01(seed, 2) - 1.4 / tempo(p)) * 1000
        const spell = Math.floor((ms + shift) / long)
        let [from, until] = this.today.light(-3 + 3.5 * hash01(seed, 7))
        if (!pigeon) {
          if (hash01(seed, spell, 8) > 0.55) return
          const travel = coming(p.around) * 1000
          from = Math.max(from, spell * long - shift + travel)
          until = Math.min(until, (spell + 1) * long - shift - travel)
        }
        const count = Math.round(p.most * (pigeon ? 1 : season(p.species, ms)) * (0.5 + 0.5 * hash01(seed, spell, 9)))
        if (count > 0) this.perch(`${p.species}-place-${i}-${count}`, p.species, false, p, count, seed, ms, p.around, p.high, pigeon ? 3.6 : 9, from, until, pigeon, out)
      })
    const gulls = season('gull', ms) * fliesIn(levers)
    RAFTS.forEach(([e, n, wide, deep, most], i) => {
      const count = Math.round(most * gulls * 0.8)
      if (count < 2 || Math.hypot(e - east, n - north) > reach) return
      const seed = hash32(i * 1013 + 77)
      this.perch(`gull-raft-${i}-${count}`, 'gull', true, { e, n, wide, deep, free: 0 }, count, seed, ms, 60, 14, 18, 0, Infinity, false, out)
    })
    return out
  }

  /** Finds each bird of a place its spot, unless they are too far away at the moment. */
  private perch(id: string, species: Species, float: boolean, place: Pick<Place, 'e' | 'n' | 'wide' | 'deep' | 'free'>, count: number, seed: number, ms: number, around: number, high: number, shy: number, from: number, until: number, nervous: boolean, out: Perch[]): void {
    if (until - from < 5 * 60000 || Math.max(from - ms, ms - until) > coming(around) * 1000) return
    const { lie } = this
    const { e, n } = place
    const level = float ? lie.water(e, n) : lie.ground(e, n)
    const key = float ? `${id}@${Math.round(level * 5)}` : id
    const known = this.spots.get(key)
    let spots: Float32Array
    if (known && Math.abs(known.ground - level) < 0.02) {
      spots = known.at
      if (!float) for (let i = 0; i < spots.length; i += 4) spots[i + 1] = lie.ground(spots[i]!, -spots[i + 2]!)
    } else {
      const found: number[] = []
      for (let k = 0; found.length < count * 4 && k < count * 6; k++) {
        const a = 2 * Math.PI * hash01(seed, k, 11)
        const r = Math.sqrt(hash01(seed, k, 12))
        const x = e + Math.cos(a) * (place.free + (place.wide - place.free) * r)
        const y = n + Math.sin(a) * (place.free + (place.deep - place.free) * r)
        const ground = lie.ground(x, y)
        // Not on a wall or a roof, not in the water, and those who swim not on land
        if (float ? ground > level - 0.5 : Math.abs(ground - level) > Math.max(1.2, 0.22 * Math.hypot(x - e, y - n)) || ground < lie.water(x, y) + 0.05) continue
        found.push(x, float ? level : ground, -y, 2 * Math.PI * hash01(seed, k, 13))
      }
      if (this.spots.size > 80) this.spots.clear()
      this.spots.set(key, { ground: level, at: (spots = new Float32Array(found)) })
    }
    this.put({ id, species, float, x: e, y: level, z: -n, count: spots.length / 4, spots, around, high, shy, from, until, nervous, own: seed }, ms, out)
  }

  private put(p: Omit<Perch, 'seed' | 't' | 'up' | 'rising' | 'off' | 'leaving' | 'shown'>, ms: number, out: Perch[]): void {
    const perch: Perch = { ...p, seed: p.own & 4095, t: 0, up: 0, rising: 0, off: 0, leaving: 0, shown: 0 }
    bring(perch, ms)
    out.push(perch)
  }

  private waders(ms: number, levers: Readonly<Levers>, east: number, north: number, reach: number, all: boolean, out: Perch[]): void {
    if (levers.weather === 'storm' || reach < 100) return
    const heron = WADERS.heron * season('heron', ms)
    const egret = WADERS.egret * season('egret', ms)
    const travel = coming(FISHER.around)
    const { lie } = this
    let looks = all ? 1e9 : 10
    for (let i = Math.floor((east - reach) / CELL); i <= (east + reach) / CELL; i++)
      for (let j = Math.floor((north - reach) / CELL); j <= (north + reach) / CELL; j++) {
        const cell = hash32((i + 500) * 1009 + j + 500)
        const s = ms / WATCH + hash01(cell, 1)
        const watch = Math.floor(s)
        const seed = hash32(cell + watch * 31)
        const roll = (hash01(seed, 2) * 1000) / EDGE
        if (roll > heron + egret) continue
        // They fish by day and in the half light, and come and go on the wing
        const [first, last] = this.today.light(-9 + 6 * hash01(seed, 7))
        const from = Math.max(first, (watch - hash01(cell, 1)) * WATCH + travel * 1000)
        const until = Math.min(last, (watch + 1 - hash01(cell, 1)) * WATCH - travel * 1000)
        if (until - from < 10 * 60000 || Math.max(from - ms, ms - until) > travel * 1000) continue
        const [e, n] = [(i + hash01(seed, 3)) * CELL, (j + hash01(seed, 4)) * CELL]
        const level = lie.water(e, n)
        const key = `${i},${j},${watch},${Math.round(level * 5)}`
        const ground = lie.ground(e, n)
        let known = this.edges.get(key)
        if (!known || Math.abs(known.ground - ground) > 0.02 || (known.edge && Math.abs(lie.ground(known.edge[0], known.edge[1]) - known.edge[2]) > 0.05)) {
          if (looks-- <= 0) continue
          if (this.edges.size > 2000) this.edges.clear()
          this.edges.set(key, (known = { ground, edge: edgeNear(lie, e, n, seed) }))
        }
        const { edge } = known
        if (!edge) continue
        const [x, y, up, facing] = edge
        const species = roll < heron ? 'heron' : 'egret'
        this.put({ id: `${species}-${key}`, species, float: false, x, y: up, z: -y, count: 1, spots: new Float32Array([x, up, -y, facing]), ...FISHER, from, until, nervous: false, own: seed }, ms, out)
      }
  }
}
