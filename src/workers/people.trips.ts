/**
 * Everybody outside Beale Street: from door to door along the sidewalks, round the parks, and to a bench and back.
 * Which trips there are in a minute follows from the number of people in src/city/people.ts and from fixed seeds, so the
 * same minute always has the same people in it.
 */
import { AREAS, felt, museumOpen, outdoors, people, rinkOpen, throngs, type AreaId, type Throng } from '../city/people'
import type { Levers } from '../city/levers'
import type { Signal } from '../city/network'
import { roadClock, type RoadDay } from '../city/road'
import { open } from '../city/beale'
import { bump } from '../city/people'
import { hash01, hash32, mulberry32 } from '../core/random'
import { Cast, type Air, type Errand, type Kind, type Look, type Thing } from './people.cast'
import { append, routeOf, STROLL, WHEELS, type Light, type Net, type Raw, type Route, type Spot } from './people.graph'
import { travel, whenAt, type Deed, type Go, type Person, type Stay } from './people.motion'
import type { DoorKind, Places, Seat, SeatKind } from './people.places'

export interface Town {
  net: Net
  places: Places
  signals: readonly Signal[]
  cast: Cast
  clip: (name: string) => number
  /** Height of the river: whoever walks lower than that stays at home. */
  river: number
}

/** A place where people come out: a door, or a place behind which nobody sees them, with the way from there to the sidewalk. */
export interface Gate extends Spot {
  kind: DoorKind | 'event'
  weight: number
  lead?: readonly Spot[]
}

const AIR = new Map<string, Air>()
/** The air at a moment, as clothes know it: by the half hour. */
export function airAt(ms: number, l: Readonly<Levers>, dark: boolean): Air {
  const half = Math.floor(ms / 1800000)
  const key = `${half}${l.weather}${Math.round(l.windSpeed)}${dark ? 1 : 0}`
  let a = AIR.get(key)
  if (!a) {
    if (AIR.size > 500) AIR.clear()
    AIR.set(key, (a = { felt: felt(half * 1800000, l), wet: l.weather === 'rain' || l.weather === 'storm', dark, sun: 0 }))
  }
  return a
}

const MARK = 0x5bd1e995
/** A number for a person or a group out of several. */
export const seedOf = (a: number, b: number, c: number): number => hash32(Math.imul(a, 73856093) ^ Math.imul(b, 19349663) ^ Math.imul(c, 83492791) ^ MARK) & 0x3fffffff

/** One of a list by weight, with a number between 0 and 1. */
export function choose<T>(list: readonly T[], weight: (x: T) => number, r: number): T | undefined {
  let sum = 0
  for (const x of list) sum += weight(x)
  r *= sum
  for (const x of list) if ((r -= weight(x)) < 0) return x
  return list[list.length - 1]
}

// ---- what somebody carries and how they walk -------------------------------------------------------------------------

export interface Role {
  look: () => Look
  low: number
  high: number
  rest: number
  things: readonly Thing[]
}

export interface Wear {
  kind?: Kind
  /** Metres a second of the group, which decides the gait. */
  pace: number
  steps: boolean
  alone: boolean
  /** Cups go round where drinking in the street is allowed. */
  cups?: boolean
  family?: boolean
  /** Somebody who asks for silence: no phone, no laughing. */
  quiet?: boolean
  /** The lead of a dog. */
  lead?: 'lead small' | 'lead large'
}

/** Where a dog at heel walks beside its owner: ahead and to the right, metres. The leads in pipeline/models/people/things.py end there. */
const HEEL = { ahead: 0.45, right: 0.5 } as const
/** How far things reach out ahead of the person: they have to stay on the sidewalk while the light is red. */
const REACH: Partial<Record<Thing, number>> = { stroller: 1.15, bicycle: 0.95, wheelchair: 0.5, 'lead small': 0.95, 'lead large': 1.05 }

export function role(town: Town, seed: number, errand: Errand, air: Air, w: Wear): Role {
  const { cast, clip } = town
  const h = (k: number): number => hash01(seed, k, 911)
  if (errand === 'ride') {
    const c = clip('ride')
    return { look: () => cast.person(seed, errand, air, ['bicycle'], w.kind ?? 'grown'), low: c, high: c, rest: clip('look'), things: ['bicycle'] }
  }
  if (errand === 'run') {
    const c = clip(w.pace > 2.9 ? 'run' : 'jog')
    return { look: () => cast.person(seed, errand, air, [], w.kind ?? 'grown'), low: c, high: c, rest: clip('hang'), things: [] }
  }
  const things: Thing[] = []
  let gait = w.pace > 1.5 ? 'stride' : w.pace > 1.14 ? 'walk' : 'stroll'
  let high = ''
  const { who, old } = Cast.nature(mulberry32(seed), errand, w.kind)
  const first = { child: who === 'child', old }
  if (first.old) gait = w.pace < 1.05 ? 'old' : gait
  if (w.lead) {
    things.push(w.lead)
    high = 'lead'
  } else if (first.old && !w.steps && h(1) < 0.16) {
    things.push('cane')
    gait = high = 'walk with cane'
  } else if (w.alone && !w.steps && h(2) < 0.008) {
    things.push('wheelchair')
    gait = high = 'wheel'
  } else if (w.family && !w.steps && !first.child && !first.old && h(3) < 0.3) {
    things.push('stroller')
    high = 'push'
  } else if (air.wet && !first.child && h(4) < 0.58) {
    things.push('umbrella')
    high = 'umbrella'
  } else if (w.cups && !first.child && h(5) < 0.34) {
    things.push('cup')
    if (h(6) < 0.4) high = 'drink'
  } else if (w.alone && !w.quiet && !first.child && h(7) < 0.17) {
    things.push('phone')
    high = h(8) < 0.7 ? 'phone' : 'call'
  } else if (!w.alone && !w.quiet && h(9) < 0.2) high = 'talk'
  else if (air.felt < 5 && h(10) < 0.42) high = 'pockets'
  const female = who === 'woman'
  if (gait === 'walk' && female && h(11) < 0.5) gait = 'walk woman'
  if (gait === 'stroll' && !female && errand === 'night' && h(12) < 0.25) gait = 'swagger'
  if (gait !== 'wheel' && !first.child && !w.lead && things[0] !== 'stroller') {
    if (female ? h(13) < 0.46 : h(13) < 0.06) {
      things.push('bag')
      if (!high && h(14) < 0.3) high = 'strap'
    } else if (h(15) < (errand === 'ward' ? 0.3 : errand === 'night' ? 0.03 : 0.13)) things.push('backpack')
  }
  const look = (): Look => cast.person(seed, errand, air, things, w.kind)
  const low = clip(gait)
  return { look, low, high: high ? clip(high) : low, rest: clip(gait === 'wheel' ? 'wheel' : h(16) < 0.12 && errand === 'night' ? 'stand wide' : h(16) < 0.6 ? 'stand' : 'stand easy'), things }
}

/** Where the people of a group walk: to the right of its middle, behind its first, and how much further behind at a door. */
export function rows(n: number, seed: number): [side: number, back: number, late: number][] {
  const j = (k: number): number => hash01(seed, k, 313) - 0.5
  if (n === 1) return [[0, 0, 0]]
  const out: [number, number, number][] = []
  for (let i = 0; i < n; i++) {
    const row = Math.floor(i / 2)
    const alone = i === n - 1 && n % 2 === 1
    out.push([(alone ? 0.3 * j(9) * 2 : i % 2 ? 0.37 : -0.37) + 0.08 * j(i), row * 1.02 + 0.16 * j(i + 20) + 0.08, i % 2 ? 0.55 : 0])
  }
  return out
}

/** A group's place on a walk: its right half, not always the same line. */
export function lane(route: Route, n: number, seed: number): number {
  const half = median(route)
  const own = n > 1 ? 0.37 : 0
  return Math.max(0.06, Math.min(half - 0.3 - own, 0.24 + own + hash01(seed, 71, 3) * Math.max(0, half - 0.75 - own)))
}
const halves = new WeakMap<Route, number>()
function median(r: Route): number {
  let m = halves.get(r)
  if (m === undefined) halves.set(r, (m = Float32Array.from(r.half).sort()[r.half.length >> 1]!))
  return m
}

// ---- the parts of the city ----------------------------------------------------------------------------------------------

/** Where in the city people go round in circles instead of from door to door. */
const PARKS = new Set<AreaId>(['river', 'bridge', 'mudisland', 'overton'])
const NUMBER: Record<AreaId, number> = { beale: 0, arena: 1, main: 2, southmain: 3, river: 4, bridge: 5, mudisland: 6, north: 7, medical: 8, overton: 9, square: 10, cooper: 11, crosstown: 12, stax: 13, graceland: 14 }
/** Share of the people who sit or stand somewhere; those on the way there and back come on top. */
const SITTING: Partial<Record<AreaId, number>> = { beale: 0.05, arena: 0.5, main: 0.12, southmain: 0.06, river: 0.34, bridge: 0.22, mudisland: 0.2 }
/** Seconds that the longest way takes. */
const LONGEST: Partial<Record<AreaId, number>> = { river: 2700, bridge: 3000, overton: 1900, mudisland: 1500, arena: 1100 }
/** Where the page sets feet on the ground that it draws. */
const OUTER = new Set<AreaId>(['overton', 'square', 'cooper', 'crosstown', 'stax', 'graceland', 'river', 'mudisland'])
const BUCKET = 60
/** The most that the seats of a part fill up. */
const MOST = 0.72
/** Midnight of an ordinary day, from which mean times are taken: 14 October 2026. */
const SAMPLE = 1791954000

/** How much a kind of door is used at an hour. */
function use(kind: Gate['kind'], hour: number, d: RoadDay): number {
  const free = d.weekday === 0 || d.weekday === 6
  switch (kind) {
    case 'office':
      return free ? 0.06 : 0.05 + bump(hour, 6.5, 8, 16.5, 18.5)
    case 'food':
      return 0.12 + 0.8 * bump(hour, 10.8, 11.8, 13, 14.5) + 0.9 * bump(hour, 16.8, 18.5, 20.5, 22.5) + 0.3 * bump(hour, 6.5, 7.5, 9.5, 11)
    case 'night':
      return hour < 12 ? 1.2 * (1 - hour / 4 > 0 ? 1 - hour / 4 : 0) : 1.4 * bump(hour, 17, 20, 25, 26)
    case 'shop':
      return 0.03 + bump(hour, 9, 10.5, 17.5, 19.5)
    case 'stay':
      return 0.3 + 0.7 * bump(hour, 7, 9, 21, 24)
    case 'sight':
      return 0.02 + bump(hour, 9, 10, 16, 17.5)
    case 'health':
      return 0.15 + bump(hour, 5.8, 6.8, 17, 20)
    case 'faith':
      return d.weekday === 0 ? 5 * bump(hour, 8.4, 9.4, 12, 13) : 0.03
    case 'park':
      return 0.5 + 0.5 * bump(hour, 6, 8, 18, 23)
    case 'home':
      return 0.35 + 0.65 * bump(hour, 6, 8, 21, 24)
    case 'event':
      return 0
  }
}

/** FedExForum: its doors at the plaza and where the terraces let one through to the boulevard, and those on Beale Street. */
const FORUM: readonly Gate[] = [
  { east: 783.6, north: -688.2, up: 19, kind: 'event', weight: 1.2, lead: [{ east: 768.2, north: -682.0, up: 18.5 }, { east: 738.0, north: -672.0, up: 17.3 }] },
  { east: 780.9, north: -692.8, up: 19, kind: 'event', weight: 1.2, lead: [{ east: 765.0, north: -689.6, up: 18.5 }, { east: 735.0, north: -679.4, up: 17.3 }] },
  { east: 778.0, north: -697.9, up: 19, kind: 'event', weight: 1.2, lead: [{ east: 761.9, north: -697.2, up: 18.5 }, { east: 732.1, north: -686.8, up: 17.3 }] },
  { east: 772.3, north: -707.7, up: 19, kind: 'event', weight: 1, lead: [{ east: 758.8, north: -704.8, up: 18.5 }, { east: 729.0, north: -694.2, up: 17.3 }] },
  { east: 798.6, north: -680, up: 19, kind: 'event', weight: 0.8 },
]
const way = (up: number, ...at: readonly (readonly [number, number])[]): Spot[] => at.map(([east, north]) => ({ east, north, up }))
/** AutoZone Park: from the doors of the stands over the plaza, between its benches, through the three openings of the gate at Union and B.B. King. */
const DIAMOND: readonly Gate[] = [
  { east: 882.9, north: -258.9, up: 17.9, kind: 'event', weight: 1, lead: way(17.9, [844.9, -250], [837.7, -251.2], [834.1, -253]) },
  { east: 882.3, north: -260.8, up: 17.9, kind: 'event', weight: 1, lead: way(17.9, [845.4, -251.6], [839.5, -256.2], [836.3, -257.7]) },
  { east: 881.6, north: -262.7, up: 17.9, kind: 'event', weight: 1, lead: way(17.9, [857.3, -260.7], [850.2, -261.6], [847.2, -260.5], [842.3, -260.7], [839, -262.3]) },
]
/** The doors of the Peabody on Union Avenue. */
const PEABODY: Gate = { east: 736.1, north: -234.4, up: 19.1, kind: 'event', weight: 1 }
const THRONGS: Record<Throng['to'], readonly Gate[]> = { forum: FORUM, ballpark: DIAMOND, peabody: [PEABODY] }

/** Both ends of Big River Crossing: in Tennessee and in Arkansas. */
const CROSSING: readonly [Spot, Spot] = [
  { east: -1161.2, north: -2023.2, up: 33.5 },
  { east: -2215, north: -1015.6, up: 17.2 },
]

/** Car parks of Mud Island, which no sidewalk of the map reaches: who comes here comes by car. */
const ISLAND: readonly Gate[] = [
  { east: 265, north: 533, up: 9.2, kind: 'park', weight: 3 },
  { east: 253, north: 552, up: 9.5, kind: 'park', weight: 1 },
  { east: 198, north: 779, up: 14.6, kind: 'park', weight: 2 },
  { east: 313, north: 893, up: 11.9, kind: 'park', weight: 1 },
]

/** Silky O'Sullivan's yard behind the standing front of the Gallina Building: the east end of the front, along it, out of it. */
const YARD = { east: 720.2, north: -608.1, up: 17.95, along: [-0.94995, 0.31242], out: [0.31242, 0.94995], gates: [3.7, 9.8, 16] } as const
/** The way out of the yard for somebody who sits there, or nothing for seats elsewhere on Beale Street: those are behind doors. */
function gate(p: Spot): Spot[] | undefined {
  const { along: a, out: o } = YARD
  const [de, dn] = [p.east - YARD.east, p.north - YARD.north]
  const [s, d] = [de * a[0] + dn * a[1], de * o[0] + dn * o[1]]
  if (s < 1 || s > 20 || d > -3 || d < -26) return undefined
  const g = YARD.gates.reduce((x, y) => (Math.abs(y - s) < Math.abs(x - s) ? y : x))
  return [-1.6, 1.9].map((v) => ({ east: YARD.east + a[0] * g + o[0] * v, north: YARD.north + a[1] * g + o[1] * v, up: YARD.up }))
}

interface Party {
  people: Person[]
}

export class Trips {
  private readonly no: number
  private readonly doors: Gate[]
  private readonly seats: Seat[][]
  private readonly buckets = new Map<number, Party[]>()
  private readonly visits = new Map<number, Person[] | null>()
  private readonly routes = new Map<string, Route | null>()
  private readonly longest: number
  /** Seconds that people of one group spend on their way, summed over the group, on average: by time of the day. */
  private readonly means = new Map<number, number>()
  /** Seconds on the way for every second on a seat. */
  private along = -1
  private readonly room: number

  constructor(
    readonly area: AreaId,
    private readonly town: Town,
    private readonly levers: Readonly<Levers>,
    /** The most people that are ever drawn here. */
    private readonly limit: number,
  ) {
    this.no = NUMBER[area]
    this.longest = LONGEST[area] ?? 900
    const a = AREAS[area]
    const near = (p: Spot, reach: number): boolean => Math.hypot(p.east - a.east, p.north - a.north) < reach
    const { doors, seats } = town.places
    const all = doors.filter((d) => near(d, a.radius + (PARKS.has(area) ? 700 : 120)) && this.dry(d.up))
    if (PARKS.has(area)) {
      // Whoever comes to a park on foot lives, works or parks within a quarter of an hour of it
      const far = town.net.reach(area === 'bridge' ? [CROSSING[0]] : a.hearts.map(([east, north]) => ({ east, north, up: 0 })), 1300)
      this.doors = [...all, ...(area === 'mudisland' ? ISLAND : [])].filter((d) => d.kind !== 'office' && d.kind !== 'health' && d.kind !== 'faith' && far(d) < 950)
    } else this.doors = all
    let sum = 0
    this.draw = Float64Array.from(this.doors, (d) => {
      let pull = 0
      if (PARKS.has(area) || area === 'arena') pull = 1
      else for (const [e, n, spread, share] of a.hearts) pull = Math.max(pull, Math.sqrt(share) * Math.exp(-((d.east - e) ** 2 + (d.north - n) ** 2) / (2 * (spread * 1.25) ** 2)))
      return (sum += d.weight * (0.12 + pull))
    })
    this.seats = clusters(
      atTheWater(seats, town.river).filter((s) => s.area === area && s.what !== 'busk' && this.dry(s.up) && (area !== 'beale' || gate(s))),
      this.no,
    )
    this.room = this.seats.reduce((n, s) => n + s.length, 0)
  }

  private dry(up: number): boolean {
    return up > this.town.river + 0.35
  }

  /** The way between two gates, over places in between where somebody goes round a park. */
  private route(key: string, a: Gate | Seat, b: Gate | Seat, taste: number, over: readonly Spot[] = []): Route | null {
    let r = this.routes.get(key)
    if (r !== undefined) return r
    r = this.find(a, b, taste, over)
    if (r?.up.some((up) => !this.dry(up))) r = null
    if (this.routes.size > 3000) for (const k of [...this.routes.keys()].slice(0, 800)) this.routes.delete(k)
    this.routes.set(key, r)
    return r
  }

  private readonly ways = new Map<string, { raw: Raw; kerbs: Light[] } | null>()
  /** One piece of the net, kept because many people use it. */
  private way(p: Spot, q: Spot, taste: number): { raw: Raw; kerbs: Light[] } | null {
    const key = `${p.east},${p.north}>${q.east},${q.north}:${taste}`
    let w = this.ways.get(key)
    if (w === undefined) {
      const { net } = this.town
      const [x, y] = [net.anchor(p.east, p.north, 90), net.anchor(q.east, q.north, 90)]
      w = x && y ? net.way(x, y, taste) : null
      if (this.ways.size > 2500) for (const k of [...this.ways.keys()].slice(0, 600)) this.ways.delete(k)
      this.ways.set(key, w)
    }
    return w
  }

  private find(a: Gate | Seat, b: Gate | Seat, taste: number, over: readonly Spot[]): Route | null {
    const lead = (g: Gate | Seat): readonly Spot[] => ('lead' in g && g.lead) || []
    const first = [a, ...lead(a)]
    const last = [...lead(b)].reverse().concat([b])
    const raw: Raw = []
    const kerbs: Light[] = []
    for (const p of first) raw.push(p.east, p.north, p.up, first.length > 1 ? 1.6 : 0.7, 0)
    const stops = [first[first.length - 1]!, ...over, last[0]!]
    for (let i = 0; i + 1 < stops.length; i++) {
      const w = this.way(stops[i]!, stops[i + 1]!, taste)
      if (!w) return null
      append(raw, kerbs, w)
    }
    for (const p of last) raw.push(p.east, p.north, p.up, last.length > 1 ? 1.6 : 0.7, 0)
    return routeOf(raw, kerbs)
  }

  /** Whether a way has stairs: the ups and downs of a ramp are gentler. */
  private steep(r: Route): boolean {
    for (let i = 3; i < r.up.length; i += 2) if (Math.abs(r.up[i]! - r.up[i - 3]!) > 0.75) return true
    return false
  }

  private errand(seed: number, hour: number, d: RoadDay): Errand {
    const r = hash01(seed, 3, 17)
    const free = d.weekday === 0 || d.weekday === 6
    switch (this.area) {
      case 'medical':
      case 'north':
        return r < 0.42 ? 'ward' : r < 0.74 && !free ? 'work' : 'walk'
      case 'river':
      case 'bridge':
      case 'mudisland':
      case 'overton': {
        const early = bump(hour, 5, 6, 8.2, 10) + 0.5 * bump(hour, 16.5, 17.2, 18.5, 20)
        const run = 0.12 + 0.62 * Math.min(1, early)
        return r < run ? 'run' : r < run + 0.1 ? 'ride' : 'visit'
      }
      case 'graceland':
      case 'stax':
        return 'visit'
      default:
        if (d.weekday === 0 && hour > 8.5 && hour < 13.5 && r < 0.2) return 'church'
        if (hour >= 18 || hour < 4) return r < 0.6 ? 'night' : 'walk'
        return !free && hour > 6.5 && r < 0.55 ? 'work' : 'walk'
    }
  }

  private size(seed: number, errand: Errand): number {
    const r = hash01(seed, 5, 19)
    const at = (...p: number[]): number => {
      let k = 0
      while (k < p.length && r >= p[k]!) k++
      return k + 1
    }
    switch (errand) {
      case 'work':
      case 'ward':
        return at(0.7, 0.93)
      case 'run':
        return at(0.8)
      case 'ride':
        return at(0.7)
      case 'night':
        return at(0.17, 0.6, 0.79, 0.94)
      case 'game':
      case 'innings':
        return at(0.07, 0.5, 0.68, 0.92)
      case 'visit':
        return at(0.26, 0.68, 0.83, 0.95)
      default:
        return at(0.46, 0.82, 0.93)
    }
  }

  /** Sums of how much every door draws people: those near the heart of a part more than those at its rim. */
  private readonly draw: Float64Array
  /** A door by its use at this hour, within some metres of another one. */
  private door(seed: number, hour: number, d: RoadDay, from?: Spot, least = 70, most = 800): Gate | undefined {
    const list: Gate[] = []
    const { doors, draw } = this
    if (!doors.length) return undefined
    for (let k = 0; k < 26 && list.length < 9; k++) {
      const x = hash01(seed, k, 23) * draw[doors.length - 1]!
      let lo = 0
      let hi = doors.length - 1
      while (lo < hi) {
        const m = (lo + hi) >> 1
        if (draw[m]! > x) hi = m
        else lo = m + 1
      }
      const g = doors[lo]!
      if (from) {
        const far = Math.hypot(g.east - from.east, g.north - from.north)
        if (far < least || far > most) continue
      }
      list.push(g)
    }
    return choose(list, (g) => use(g.kind, hour, d) * (from ? Math.exp(-Math.hypot(g.east - from.east, g.north - from.north) / 420) : 1), hash01(seed, 99, 23))
  }

  private placesOn: Spot[] | null = null
  /** Some dozens of places on the paths of a park, most of them where people like to be. Few, so that pieces of ways are found once for many. */
  private get sights(): readonly Spot[] {
    if (this.placesOn) return this.placesOn
    const { net } = this.town
    const from = this.doors.slice(0, 40)
    const far = net.reach(from.length ? from : [CROSSING[0]], 4000)
    const out: Spot[] = []
    const { hearts } = AREAS[this.area]
    for (let k = 0; k < 400 && out.length < 40; k++) {
      let p: Spot
      if (this.area === 'bridge') {
        // Along the river crossing itself: some turn back half way, some go to Arkansas
        const f = 0.16 + 0.84 * hash01(k, 2, 29) ** 1.3
        p = { east: CROSSING[0].east + (CROSSING[1].east - CROSSING[0].east) * f, north: CROSSING[0].north + (CROSSING[1].north - CROSSING[0].north) * f, up: 0 }
      } else {
        const h = choose(hearts, (x) => x[3], hash01(k, 1, 29))!
        const r = h[2] * 1.4 * Math.sqrt(-2 * Math.log(Math.max(hash01(k, 2, 29), 1e-4)))
        const b = hash01(k, 3, 29) * 6.2832
        p = { east: h[0] + r * Math.cos(b), north: h[1] + r * Math.sin(b), up: 0 }
      }
      if (far(p) < 4000) out.push(p)
    }
    return (this.placesOn = out)
  }

  /** Places to pass on a way through the park that is no longer than somebody has time for. */
  private tour(seed: number, n: number, a: Spot, b: Spot, metres: number): Spot[] {
    const { sights } = this
    const out: Spot[] = []
    if (!sights.length) return out
    let from = a
    let left = metres
    for (let k = 0; k < n; k++) {
      for (let i = 0; i < 7; i++) {
        const p = sights[Math.floor(hash01(seed, k, i + 40) * sights.length)]!
        const there = Math.hypot(p.east - from.east, p.north - from.north) * 1.35
        if (there < 30 || there + Math.hypot(b.east - p.east, b.north - p.north) * 1.35 > left) continue
        out.push(p)
        from = p
        left -= there
        break
      }
    }
    return out
  }

  /** One group that sets out in a minute. */
  private party(seed: number, start: number, hour: number, d: RoadDay, dark: boolean, trip?: { from: Gate; to: Gate; errand: Errand }): Party | null {
    const { town, area } = this
    const errand = trip?.errand ?? this.errand(seed, hour, d)
    let route: Route | null
    if (trip) route = this.route(`${trip.from.east},${trip.from.north},${trip.to.east},${trip.to.north},${seed % 3}`, trip.from, trip.to, (seed % 3) + 1)
    else {
      const a = this.door(seed + 1, hour, d)
      if (!a) return null
      if (PARKS.has(area)) {
        const b = hash01(seed, 7, 31) < 0.5 ? a : this.door(seed + 2, hour, d, a, 0, 600)
        const n = errand === 'run' || errand === 'ride' ? 3 : hash01(seed, 8, 31) < 0.5 ? 1 : 2
        const over = b ? this.tour(seed, area === 'bridge' ? 1 : n, a, b, this.longest * (errand === 'ride' ? 3.6 : errand === 'run' ? 2.3 : 0.95)) : []
        route = b && over.length ? this.find(a, b, errand === 'ride' || (errand === 'visit' && hash01(seed, 18, 31) < 0.6) ? WHEELS : STROLL, over) : null
        if (route?.up.some((up) => !this.dry(up))) return null
      } else {
        const b = this.door(seed + 2, hour, d, a)
        route = b ? this.route(`${a.east},${a.north},${b.east},${b.north},${seed % 2}`, a, b, (seed % 2) + 1) : null
      }
    }
    if (!route || route.length < 12) return null
    const steps = this.steep(route)
    if (errand === 'ride' && steps) return null
    const n = this.size(seed, errand)
    const family = errand === 'visit' && hour > 8 && hour < 20.5 && n > 2 && hash01(seed, 9, 31) < 0.6
    const game = errand === 'game' || errand === 'innings'
    const children = family ? Math.min(n - 1, 1 + Math.floor(hash01(seed, 10, 31) * 2)) : game && n > 2 && hash01(seed, 9, 31) < (errand === 'game' ? 0.3 : 0.6) ? 1 : 0
    const air = airAt(start * 1000, this.levers, dark)
    const hurry = trip ? 1.06 : 1
    const pace = (errand === 'ride' ? 3.9 + 1.5 * hash01(seed, 11, 31) : errand === 'run' ? 2.45 + 0.95 * hash01(seed, 11, 31) : errand === 'work' || errand === 'ward' ? 1.26 + 0.36 * hash01(seed, 11, 31) : family ? 0.92 + 0.2 * hash01(seed, 11, 31) : 0.98 + 0.4 * hash01(seed, 11, 31)) * hurry
    if (route.length / pace > this.longest) return null
    const course = travel(route, start, pace, town.signals, seed)
    const out: Person[] = []
    const rank = hash01(seed, 13, 31)
    const loose = OUTER.has(area)
    const dog = n < 3 && !steps && (errand === 'walk' || errand === 'visit') && area !== 'graceland' && area !== 'stax' && hash01(seed, 14, 31) < (PARKS.has(area) ? 0.2 : 0.035)
    const large = hash01(seed, 19, 31) < 0.5
    const lead = !dog ? undefined : large ? 'lead large' : 'lead small'
    const group = rows(n, seed).map((place, i) => {
      const child = i >= n - children
      const own = seedOf(seed, i, 7)
      return { place, own, r: role(town, own, errand, air, { kind: child ? 'child' : game || dog || (family && i < 2) ? 'grown' : undefined, pace, steps, alone: n === 1, family: family && i === 0 && children > 0, lead: i ? undefined : lead }) }
    })
    // The dog has the outer side of its owner to itself
    const mid = lane(route, n, seed) - (dog ? 0.4 : 0)
    const flip = dog ? -1 : 1
    const reach = Math.max(...group.map(({ r }) => Math.max(0, ...r.things.map((x) => REACH[x] ?? 0))))
    group.forEach(({ place: [side, back, late], own, r }, i) => {
      const wide = errand === 'ride' ? 1.35 : 1
      const go: Go = { go: true, t0: 0, t1: 0, course, back: reach + back * wide * (errand === 'ride' ? 2 : 1), aside: mid + side * wide * flip, low: r.low, high: r.high, rest: r.rest, late, door: 3 }
      go.t0 = whenAt(course, go.back + late)
      go.t1 = whenAt(course, route.length + go.back + late)
      out.push({ seed: own, look: r.look, pieces: [go], from: go.t0, to: go.t1, rank, group: seed, loose })
      if (i || !dog) return
      const c = town.clip('dog walk')
      const hound: Go = { ...go, back: go.back - HEEL.ahead, aside: go.aside + HEEL.right, low: c, high: c, rest: town.clip('dog stand'), late: 0 }
      out.push({ seed: own + 5, look: () => town.cast.hound(own + 5, large), pieces: [hound], from: go.t0, to: go.t1, rank, group: seed, loose, heels: own })
    })
    return { people: out }
  }

  /** Groups that set out in a minute of the clock. */
  private bucket(b: number): Party[] {
    let list = this.buckets.get(b)
    if (list) return list
    list = []
    this.buckets.set(b, list)
    const ms = b * BUCKET * 1000
    const { day, hour } = roadClock(ms)
    const dark = hour < 7 || hour > 18
    const l = this.levers
    const all = people(this.area, ms, l)
    if (all < 0.3) return list
    const keep = Math.min(1, this.limit / (all * 1.05))
    for (const t of throngs(this.area, ms, l)) {
      const gates = THRONGS[t.to]
      for (const out of [true, false]) {
        // On their way for about seven minutes to a game, for five to the ducks
        const groups = ((out ? t.leaving : t.coming) * BUCKET) / (t.to === 'peabody' ? 306 : 430) / 2.7
        const n = Math.floor(groups + hash01(b, out ? 1 : 2, 41 + t.to.length))
        for (let k = 0; k < n; k++) {
          const seed = seedOf(b, k * 2 + (out ? 1 : 0), 92 + t.to.length)
          if (hash01(seed, 15, 31) >= keep) continue
          const gate = choose(gates, (g) => g.weight, hash01(seed, 16, 31))!
          const far = this.door(seed + 3, hour, day, gate, t.to === 'forum' ? 130 : 60, t.to === 'forum' ? 760 : 520)
          const p = far && this.party(seed, b * BUCKET + BUCKET * hash01(seed, 17, 31), hour, day, dark, { from: out ? gate : far, to: out ? far : gate, errand: t.to === 'peabody' ? 'visit' : hash01(seed, 3, 17) > 0.93 ? 'walk' : t.to === 'forum' ? 'game' : 'innings' })
          if (p) list.push(p)
        }
      }
    }
    const target = this.everyday(ms) * Math.max(0.2, 1 - (this.room ? this.sitting(ms) * (1 + this.way2seats()) : 0))
    const n = Math.floor((target * BUCKET) / this.lasting(day, hour) + hash01(b, this.no, 43))
    for (let k = 0; k < n; k++) {
      const seed = seedOf(b, k, this.no + 7)
      if (hash01(seed, 15, 31) >= keep) continue
      const p = this.party(seed, b * BUCKET + BUCKET * hash01(seed, 17, 31), hour, day, dark)
      if (p) list.push(p)
    }
    return list
  }

  /** How long people are on their way here at an hour, from some dozens of trips of that time of the day. */
  private lasting(d: RoadDay, hour: number): number {
    const free = d.weekday === 0 || d.weekday === 6
    const part = hour < 4 ? 0 : hour < 6.5 ? 1 : hour < 10 ? 2 : hour < 15.5 ? 3 : hour < 19 ? 4 : 5
    const key = part * 2 + (free ? 1 : 0)
    let mean = this.means.get(key)
    if (mean === undefined) {
      const at = [2, 5.2, 8, 12.5, 17.2, 21][part]!
      let sum = 0
      const many = 60
      for (let k = 0; k < many; k++) {
        const p = this.party(seedOf(k, key, this.no + 90), SAMPLE + at * 3600 + k * 41, at, { ...d, weekday: free ? 6 : 3 }, false)
        if (p) for (const q of p.people) sum += q.to - q.from
      }
      this.means.set(key, (mean = Math.max(60, sum / many)))
    }
    return mean
  }

  /** Those here who do not go to a game or come from one. */
  private everyday(ms: number): number {
    return throngs(this.area, ms, this.levers).reduce((n, t) => n - t.coming - t.leaving, people(this.area, ms, this.levers))
  }
  /** Share of them who sit or stand somewhere. */
  private sitting(ms: number): number {
    const share = SITTING[this.area] ?? 0
    // More of them than there are seats never sit
    return share && Math.min(share, (MOST * this.room * 0.62) / Math.max(1, this.everyday(ms)))
  }
  private way2seats(): number {
    if (this.along < 0) {
      let way = 0
      let seat = 0
      for (let c = 0, n = 0; c < this.seats.length && n < 45; c += Math.max(1, Math.floor(this.seats.length / 45)), n++) {
        const v = this.seats[c]![0]!.what === 'fish' ? null : this.stay(c, Math.floor(SAMPLE / this.long(c)), true)
        for (const p of v ?? []) for (const q of p.pieces) if (q.go) way += q.t1 - q.t0
          else seat += q.t1 - q.t0
      }
      this.along = seat ? way / seat : 0
    }
    return this.along
  }

  // ---- seats ----------------------------------------------------------------------------------------------------------

  private doing(what: SeatKind, seed: number, air: Air, two: boolean): readonly Deed[] {
    const c = this.town.clip
    const d = (low: string, high: string, share: number): Deed => [c(low), c(high), share]
    const cold = air.felt < 8
    switch (what) {
      case 'bench': {
        const low = ['sit', 'sit easy', 'sit crossed'][Math.floor(hash01(seed, 1, 51) * 3)]!
        return two ? [d(low, 'talk', 3), d(low, 'lap', 3), d(low, 'look', 1), d(low, 'laugh', 1), d(low, 'phone', 0.6)] : [d(low, 'lap', 3), d(low, 'phone', 3), d(low, 'look', 1), d('sit', cold ? 'cold' : 'lap', 1)]
      }
      case 'table':
        return [d('sit', 'talk', two ? 3 : 0), d('sit', 'lap', 2), d('sit', 'drink', 1.4), d('sit', 'phone', two ? 0.5 : 2), d('sit', 'laugh', two ? 1 : 0)]
      case 'rail':
        return [d('lean', 'lean', 6), d('stand', 'photo', 1.6), d('lean', 'lean', 2), d('stand easy', 'point', two ? 0.8 : 0)]
      case 'lawn':
        return [d('sit low', 'lap', 3), d('sit low', 'talk', two ? 2.5 : 0), d('sit low', 'phone', 1), d('sit low', 'look', 1)]
      case 'quiet':
        return [d('stand', 'hang', 3), d('stand', 'back', 1.4), d('stand easy', 'pockets', 1), d('stand', 'crossed', 1)]
      case 'fish':
        return [d('fish', 'fish', 1)]
      default:
        return [d('stand', cold ? 'pockets' : 'hang', 2), d('stand easy', 'photo', 1.6), d('stand', 'look', 1.4), d('stand easy', 'crossed', 1), d('stand', 'point', two ? 0.8 : 0), d('stand easy', 'talk', two ? 1.6 : 0)]
    }
  }

  /** Whether a seat is wanted at a moment: 0 to 1. */
  private wanted(kind: SeatKind, ms: number): number {
    const l = this.levers
    if (kind === 'quiet') return museumOpen(ms) ? 0.42 * Math.min(1, outdoors(ms, l).errand) : 0
    if (kind === 'fish') {
      const { hour } = roadClock(ms)
      return 0.75 * outdoors(ms, l).leisure * bump(hour, 5.5, 7, 18.5, 21)
    }
    if (kind === 'watch') return rinkOpen(ms) ? 0.7 : 0
    if (this.area === 'beale' && !open('silky-osullivans', ms + 1200e3)) return 0
    return Math.min(MOST, (this.everyday(ms) * (SITTING[this.area] ?? 0)) / Math.max(this.room * 0.62, 1)) * (l.weather === 'rain' && kind !== 'rail' && kind !== 'view' ? 0.1 : 1)
  }

  /** A visit: there, a while, and off again. */
  private visit(c: number, slot: number): Person[] | null {
    const key = c * 1048576 + (slot % 1048576)
    let v = this.visits.get(key)
    if (v !== undefined) return v
    v = this.stay(c, slot)
    this.visits.set(key, v)
    return v
  }

  private long(c: number): number {
    const what = this.seats[c]![0]!.what
    return (what === 'fish' ? 5400 : what === 'quiet' ? 420 : PARKS.has(this.area) ? 1500 : 840) * (1 + 0.9 * hash01(c, this.no, 53))
  }

  private stay(c: number, slot: number, sample = false): Person[] | null {
    const { town } = this
    const seats = this.seats[c]!
    const long = this.long(c)
    const begin = slot * long
    const seed = seedOf(slot, c, this.no + 300)
    const what = seats[0]!.what
    const want = this.wanted(what, (begin + long * 0.4) * 1000)
    if (!sample && (hash01(seed, 1, 57) >= want || (want > 0.02 && hash01(seed, 15, 31) >= Math.min(1, this.limit / people(this.area, begin * 1000, this.levers) + 0.05)))) return null
    const { day, hour } = roadClock(begin * 1000)
    const air = airAt(begin * 1000, this.levers, hour < 7 || hour > 18)
    const quiet = what === 'quiet'
    const n = quiet ? (hash01(seed, 2, 57) < 0.6 ? seats.length : 1) : Math.min(seats.length, hash01(seed, 2, 57) < 0.36 ? 1 : 2 + Math.floor(hash01(seed, 3, 57) * 1.4))
    // Where to stop: half a step in front of the seat
    const front = (s: Seat, d: number): Spot => ({ east: s.east + Math.sin(s.heading) * d, north: s.north + Math.cos(s.heading) * d, up: s.up })
    const step = what === 'rail' || what === 'view' || quiet || what === 'fish' ? -0.9 : 0.75
    const spots = seats.slice(0, n).map((s) => front(s, step))
    const middle: Seat & { lead?: readonly Spot[] } = { ...seats[0]!, east: mean(spots.map((s) => s.east)), north: mean(spots.map((s) => s.north)) }
    if (this.area === 'beale') middle.lead = gate(middle)
    const a = this.door(seed + 1, hour, day, middle, 60, PARKS.has(this.area) ? 900 : 420)
    const b = hash01(seed, 4, 57) < 0.45 ? a : this.door(seed + 2, hour, day, middle, 60, PARKS.has(this.area) ? 900 : 420)
    if (!a || !b) return null
    const taste = PARKS.has(this.area) ? STROLL : 1
    const there = this.route(`${a.east},${a.north}>${c}`, a, middle, taste)
    const back = this.route(`${c}>${b.east},${b.north}`, middle, b, taste)
    if (!there || !back) return null
    const errand: Errand = quiet || PARKS.has(this.area) ? 'visit' : hour > 18 ? 'night' : 'walk'
    const pace = 0.95 + 0.3 * hash01(seed, 5, 57)
    if (there.length / pace > long * 1.8 || back.length / pace > long * 1.8) return null
    const come = travel(there, begin - there.length / pace, pace, town.signals, seed, 5)
    const leave = travel(back, begin + long - 20 - 40 * hash01(seed, 6, 57), pace, town.signals, seed + 1)
    const out: Person[] = []
    rows(n, seed).forEach(([side, behind, late], i) => {
      const s = seats[i]!
      const own = seedOf(seed, i, 8)
      const child = !quiet && n > 2 && i === 2 && hour > 8 && hour < 20
      const r = role(town, own, errand, air, { kind: child ? 'child' : undefined, pace, steps: true, alone: n === 1, quiet })
      const base = { course: come, back: behind, low: r.low, high: r.high, rest: r.rest, late }
      const go: Go = { ...base, go: true, t0: whenAt(come, behind + late), t1: whenAt(come, there.length + behind), aside: lane(there, n, seed) + side, door: 1 }
      const off: Go = { ...base, go: true, course: leave, t0: whenAt(leave, behind), t1: whenAt(leave, back.length + behind + late), aside: lane(back, n, seed) + side, door: 2 }
      if (go.t1 + 40 > off.t0) return
      const things = r.things.includes('umbrella') ? this.wetly(what) : this.doing(what, own, air, n > 1)
      const sit: Stay = { go: false, t0: go.t1, t1: off.t0, east: s.east, north: s.north, up: s.up, heading: s.heading + (what === 'view' || quiet ? 0.5 * (hash01(own, 7, 57) - 0.5) : 0), doing: things, slot: quiet ? 16 : 10 }
      let look = r.look
      if (what === 'fish') look = () => town.cast.person(own, 'walk', air, ['rod'], 'man')
      else if (!quiet && !r.things.length && hash01(own, 8, 57) < 0.6) look = () => town.cast.person(own, errand, air, [what === 'table' ? 'cup' : 'phone'], child ? 'child' : undefined)
      if (what === 'fish') {
        go.high = off.high = town.clip('walk')
        go.low = off.low = town.clip('walk')
      }
      out.push({ seed: own, look, pieces: [go, sit, off], from: go.t0, to: off.t1, rank: hash01(seed, 13, 31), group: seed, loose: what === 'lawn' || what === 'view' || what === 'fish' })
    })
    return out
  }

  private wetly(what: SeatKind): readonly Deed[] {
    const c = this.town.clip
    return [[c(what === 'bench' || what === 'table' ? 'sit' : 'stand'), c('umbrella'), 1]]
  }

  // ---- bus stops --------------------------------------------------------------------------------------------------------

  /** People at the bus stops of this part: they come some minutes before the bus of the timetable. */
  private waiting(from: number, to: number, out: Person[]): void {
    const { town, area } = this
    const a = AREAS[area]
    if (PARKS.has(area) || area === 'arena') return
    for (let k = 0; k < town.places.stops.length; k++) {
      const s = town.places.stops[k]!
      if (Math.hypot(s.east - a.east, s.north - a.north) > a.radius) continue
      // Two parts of the city overlap: the stop belongs to the first that knows it
      if (area !== 'main' && Math.hypot(s.east - AREAS.main.east, s.north - AREAS.main.north) < AREAS.main.radius) continue
      if (area === 'medical' && Math.hypot(s.east - AREAS.north.east, s.north - AREAS.north.north) < AREAS.north.radius) continue
      for (const at of [from, from + 86400]) {
        const { day, hour } = roadClock(at * 1000)
        const zero = Math.round(at - hour * 3600)
        if (at !== from && zero > to) break
        const table = s.times[day.weekday === 0 || day.holiday === 'christmas' ? 2 : day.weekday === 6 ? 1 : 0]!
        for (const minute of table) {
          const go = zero + minute * 60
          if (go + 700 < from || go - 1300 > to) continue
          const n = Math.floor(2.1 * hash01(go, k, 81) * outdoors(go * 1000, this.levers).errand * (minute > 360 && minute < 1140 ? 1.3 : 0.6))
          for (let i = 0; i < Math.min(n, 4); i++) this.passenger(s, k, go, i, out)
        }
      }
    }
  }

  private passenger(s: Places['stops'][number], k: number, bus: number, i: number, out: Person[]): void {
    const key = -(k * 4 + i + 1) * 1048576 - (Math.floor(bus / 60) % 1048576)
    let v = this.visits.get(key)
    if (v === undefined) {
      v = null
      const { town } = this
      const seed = seedOf(bus / 60, k, 900 + i)
      const come = bus - 100 - 500 * hash01(seed, 1, 83)
      const { day, hour } = roadClock(come * 1000)
      const heading = Math.atan2(s.toEast - s.east, s.toNorth - s.north)
      const place = (i - 1.2) * 0.95 + 0.4 * (hash01(seed, 2, 83) - 0.5)
      const [de, dn] = [Math.cos(heading), -Math.sin(heading)]
      const seat: Seat = { area: this.area, what: 'view', east: s.east + de * place - Math.sin(heading) * 0.5, north: s.north + dn * place - Math.cos(heading) * 0.5, up: s.up, heading }
      const a = this.door(seed + 1, hour, day, seat, 40, 420)
      const b = this.door(seed + 2, hour, day, seat, 40, 420)
      const there = a && this.route(`${a.east},${a.north}>b${k}.${i}`, a, seat, 1)
      const back = b && this.route(`b${k}.${i}>${b.east},${b.north}`, seat, b, 1)
      if (there && back) {
        const pace = 1.2 + 0.3 * hash01(seed, 3, 83)
        const c1 = travel(there, come - there.length / pace, pace, town.signals, seed, 2)
        const c2 = travel(back, bus + 20 + 50 * hash01(seed, 4, 83), pace, town.signals, seed + 1)
        const air = airAt(come * 1000, this.levers, hour < 7 || hour > 18)
        const r = role(town, seed, hour < 18 && hour > 6 ? 'work' : 'walk', air, { pace, steps: true, alone: true })
        const base = { back: 0, late: 0, low: r.low, high: r.high, rest: r.rest }
        const go: Go = { ...base, go: true, course: c1, t0: c1.t[0]!, t1: whenAt(c1, there.length), aside: lane(there, 1, seed), door: 1 }
        const off: Go = { ...base, go: true, course: c2, t0: c2.t[0]!, t1: whenAt(c2, back.length), aside: lane(back, 1, seed), door: 2 }
        const c = town.clip
        const wet = r.things.includes('umbrella')
        const deeds: Deed[] = wet ? [[c('stand'), c('umbrella'), 1]] : r.things.includes('phone') ? [[c('stand'), c('phone'), 3], [c('stand easy'), c('look'), 1]] : [[c('stand'), c('look'), 2], [c('stand easy'), c('crossed'), 1], [c('stand'), c(air.felt < 8 ? 'pockets' : 'hang'), 2]]
        if (go.t1 + 20 < off.t0) v = [{ seed, look: r.look, pieces: [go, { go: false, t0: go.t1, t1: off.t0, east: seat.east, north: seat.north, up: seat.up, heading: heading + 0.5 * (hash01(seed, 5, 83) - 0.7), doing: deeds, slot: 11 }, off], from: go.t0, to: off.t1, rank: hash01(seed, 13, 31), group: seed, loose: false }]
      }
      this.visits.set(key, v)
    }
    if (v) out.push(...v)
  }

  /** Everybody who is out between two moments, seconds since 1970. */
  collect(from: number, to: number, out: Person[]): void {
    const add = (p: Person): void => {
      if (p.to > from && p.from < to) out.push(p)
    }
    const last = Math.floor(to / BUCKET)
    const first = Math.floor((from - this.longest * 1.25) / BUCKET)
    for (let b = first; b <= last; b++) for (const p of this.bucket(b)) p.people.forEach(add)
    for (const b of this.buckets.keys()) if (b < first - 6 || b > last + 6) this.buckets.delete(b)
    this.visitors(from, to, add)
    const buses: Person[] = []
    this.waiting(from, to, buses)
    buses.forEach(add)
  }

  /** Those who come to sit or stand somewhere for a while. */
  visitors(from: number, to: number, add: (p: Person) => void): void {
    if (this.visits.size > 6000) this.visits.clear()
    for (let c = 0; c < this.seats.length; c++) {
      const long = this.long(c)
      for (let slot = Math.floor(from / long) - 2; slot <= Math.floor(to / long) + 2; slot++) this.visit(c, slot)?.forEach(add)
    }
  }
}

const mean = (v: readonly number[]): number => v.reduce((a, b) => a + b, 0) / v.length

/** Whoever fishes stands where the paving meets the river today: between two points of the slope that look the same way. */
function atTheWater(seats: readonly Seat[], river: number): Seat[] {
  const out = seats.filter((s) => s.what !== 'fish')
  const ends = seats.filter((s) => s.what === 'fish')
  for (const high of ends) {
    const low = ends.find((s) => Math.abs(s.heading - high.heading) < 0.01 && s.up < high.up)
    if (!low) continue
    const f = Math.max(0, (high.up - river - 0.5) / (high.up - low.up))
    if (f <= 1 && high.up > river + 0.5) out.push({ ...high, east: high.east + (low.east - high.east) * f, north: high.north + (low.north - high.north) * f, up: high.up + (low.up - high.up) * f })
  }
  return out
}

/** Seats side by side that one group would take. */
function clusters(seats: readonly Seat[], salt: number): Seat[][] {
  const left = new Set(seats)
  const out: Seat[][] = []
  for (const s of seats) {
    if (!left.delete(s)) continue
    const own = [s]
    const reach = s.what === 'quiet' ? 0 : s.what === 'table' ? 1.7 : s.what === 'view' ? 1.4 : s.what === 'rail' ? 1.9 : 0.86
    const r = hash01(Math.round(s.east * 10), Math.round(s.north * 10), salt)
    const want = r < 0.3 ? 1 : r < 0.75 ? 2 : 3
    for (const q of left) {
      if (own.length >= want) break
      if (q.what === s.what && Math.hypot(q.east - own[own.length - 1]!.east, q.north - own[own.length - 1]!.north) < reach) {
        own.push(q)
        left.delete(q)
      }
    }
    // Strangers leave a gap
    if (s.what === 'bench') for (const q of left) if (Math.hypot(q.east - own[own.length - 1]!.east, q.north - own[own.length - 1]!.north) < 0.86 && hash01(Math.round(q.east * 10), salt, 7) < 0.7) left.delete(q)
    out.push(own)
  }
  return out
}
