/**
 * Beale Street between Second and Fourth, with Handy Park. Streams run along the street on lines of their own, knots of
 * people stand between the lines: large ones before the doors of clubs, small ones everywhere. Lines, doorways and knots
 * are laid out once so that nothing is in the way of anything; who uses them when follows from src/city/people.ts.
 *
 * Two layouts: while cars drive, everybody keeps to the sidewalks; once the street is closed it belongs to the people.
 * On the last night of the year a third one lies on top: a crowd that faces the stage at Second Street.
 */
import { HOUSES, open } from '../city/beale'
import { onBeale, streetIsTheirs } from '../city/people'
import type { Levers } from '../city/levers'
import { roadClock, roadDay, roadMoment, type RoadDay } from '../city/road'
import { hash01, mulberry32 } from '../core/random'
import type { Errand, Look } from './people.cast'
import { append, routeOf, type Light, type Raw, type Route, type Spot } from './people.graph'
import { travel, whenAt, type Deed, type Go, type Person, type Stay } from './people.motion'
import { airAt, choose, role, rows, seedOf, Trips, type Gate, type Town } from './people.trips'

/** The middle of the street, east and north. */
const MIDDLE = [
  [588, -556.8],
  [640, -573],
  [700, -592.5],
  [742, -604.5],
  [780, -610.5],
  [900, -625],
  [962, -632.4],
] as const

interface House {
  no: number
  id: string
  east: number
  north: number
  trade: string
  /** Metres along the street, and to the right of its middle. */
  s: number
  d: number
}

/** A place where a few people can stand together. */
interface Site {
  s: number
  d: number
  east: number
  north: number
  up: number
  radius: number
  /** Nearest line and house. */
  line: number
  house: number
  /** How sought after it is. */
  worth: number
  /** Which way one looks who stands here alone, or NaN. */
  heading: number
  id: number
}

interface Line {
  /** Metres to the right of the middle, sampled every metre along the street. */
  d: Float32Array
  /** 1: people walk east here, -1: west, 0: both ways. */
  way: number
  road: boolean
}

interface Layout {
  lines: Line[]
  sites: Site[]
  worth: number
  capacity: number
}

const STREET = 9.6
const BUCKET = 60
/** The stage of Handy Park: its middle and the way the audience looks. */
const STAGE = { east: 789.6, north: -542.8, floor: 18.95 }

export class Beale {
  private readonly length: number
  private readonly at: Float32Array
  private readonly houses: House[]
  private readonly quiet: Layout
  private readonly wide: Layout
  private readonly ends: Gate[]
  private readonly buckets = new Map<number, Person[]>()
  private readonly stays = new Map<number, Person[] | null>()
  private readonly routes = new Map<string, Route | null>()
  private readonly ways = new Map<string, { raw: Raw; kerbs: Light[] } | null>()
  private readonly full: Site[]
  private readonly fans: Site[]
  /** Tables of the yard at Silky O'Sullivan's. */
  private readonly yard: Trips
  private mean = 0

  constructor(
    private readonly town: Town,
    private readonly levers: Readonly<Levers>,
    private readonly limit: number,
  ) {
    // The middle, one point a metre
    const raw = MIDDLE.flatMap(([e, n]) => [e, n, 0, 9, 0])
    const m = routeOf(raw, [], 6)
    this.length = Math.floor(m.length)
    this.at = new Float32Array((this.length + 1) * 3)
    for (let i = 0; i <= this.length; i++) this.at.set([m.east[i]!, m.north[i]!, m.turn[i]!], i * 3)
    this.houses = Object.entries(HOUSES).flatMap(([id, h]) => {
      const [east, north] = h.door
      if (h.trade === 'always' || east < 590 || east > 960 || (id.startsWith('handy-') && id !== 'handy-park-gifts')) return []
      const [s, d] = this.local(east, north)
      return Math.abs(d) < 15 ? [{ no: 0, id, east, north, trade: h.trade, s, d }] : []
    })
    this.houses.forEach((h, i) => (h.no = i))
    this.yard = new Trips('beale', town, levers, limit)
    this.quiet = this.layout(false)
    this.wide = this.layout(true)
    this.full = this.crowdSites()
    this.fans = this.audience()
    const { doors } = town.places
    this.ends = doors.filter((g) => {
      const west = Math.hypot(g.east - 592, g.north + 558)
      const east = Math.hypot(g.east - 955, g.north + 632)
      return (west < 420 || east < 300) && g.kind !== 'office' && g.kind !== 'health' && g.kind !== 'faith'
    })
  }

  private readonly doors = new Map<number, boolean>()
  /** Whether a house lets guests in, by ten minutes: the calendar behind it is slow. */
  private lets(h: House, ms: number): boolean {
    const slot = Math.floor(ms / 600000)
    const key = slot * 64 + h.no
    let v = this.doors.get(key)
    if (v === undefined) {
      if (this.doors.size > 20000) this.doors.clear()
      this.doors.set(key, (v = open(h.id, slot * 600000)))
    }
    return v
  }

  // ---- the plan of the street -----------------------------------------------------------------------------------------

  /** Metres along the street and to the right of its middle. */
  private local(east: number, north: number): [number, number] {
    let best = 0
    let least = 1e9
    for (let i = 0; i <= this.length; i++) {
      const d = (this.at[i * 3]! - east) ** 2 + (this.at[i * 3 + 1]! - north) ** 2
      if (d < least) {
        least = d
        best = i
      }
    }
    const h = this.at[best * 3 + 2]!
    const [de, dn] = [east - this.at[best * 3]!, north - this.at[best * 3 + 1]!]
    return [best + de * Math.sin(h) + dn * Math.cos(h), de * Math.cos(h) - dn * Math.sin(h)]
  }

  private world(s: number, d: number): [east: number, north: number, heading: number] {
    const k = Math.max(0, Math.min(this.length - 1, Math.floor(s)))
    const f = s - k
    const i = k * 3
    const { at } = this
    const h = at[i + 2]! + (at[i + 5]! - at[i + 2]!) * f
    return [at[i]! + (at[i + 3]! - at[i]!) * f + Math.cos(h) * d, at[i + 1]! + (at[i + 4]! - at[i + 1]!) * f - Math.sin(h) * d, h]
  }

  private height(east: number, north: number): number {
    const h = this.town.places.field.height(east, north)
    return h === h ? h : 18.4
  }

  /** Whether cars cross here: B.B. King Boulevard stays open. */
  private static crossing(east: number): boolean {
    return east > 734.5 && east < 751.5
  }

  private layout(road: boolean): Layout {
    const { field } = this.town.places
    const n = this.length + 1
    // Whoever walks past a club gives way to those who stand before it
    const hot = this.houses.filter((h) => h.trade === 'club' || h.trade === 'bar')
    const make = (base: number, way: number, onRoad: boolean, seed: number, sway: number): Line => {
      const d = new Float32Array(n)
      const r = mulberry32(seed)
      const waves = [0, 1, 2].map(() => [r() * 6.28, 0.5 + r()] as const)
      for (let s = 0; s < n; s++) {
        let v = base + sway * (Math.sin(s / 11 + waves[0]![0]) * 0.5 * waves[0]![1] + Math.sin(s / 23 + waves[1]![0]) * waves[1]![1] * 0.6 + Math.sin(s / 6.3 + waves[2]![0]) * 0.22)
        for (const h of hot) {
          const side = Math.sign(h.d) * STREET
          const R = (road ? 4.4 : 1.9) * (h.trade === 'club' ? 1 : 0.75)
          const L = road ? 6.5 : 4.5
          const delta = v - side
          v = side + Math.sign(delta || -side) * Math.sqrt(delta * delta + R * R * Math.exp(-(((s - h.s) / L) ** 2)))
        }
        // The sidewalk ends at the kerb while cars drive
        d[s] = onRoad ? Math.max(-5.2, Math.min(5.2, v)) : road ? v : Math.sign(base) * Math.max(6.35, Math.min(8.2, Math.abs(v)))
      }
      return { d, way, road: onRoad }
    }
    const lines = road ? [make(-7.3, 0, false, 11, 0.35), make(-3.7, -1, true, 12, 0.8), make(-0.9, -1, true, 13, 0.9), make(1.7, 1, true, 14, 0.9), make(4.5, 1, true, 15, 0.7), make(7.5, 0, false, 16, 0.3)] : [make(-7.2, 0, false, 21, 0.25), make(7.4, 0, false, 22, 0.25)]
    // Lines go round what stands in the street
    for (const l of lines) {
      const next = l.d.slice()
      for (let s = 0; s < n; s++) {
        const [e, no] = this.world(s, l.d[s]!)
        if (field.free(e, no, 0.5)) continue
        for (let k = 1; k < 16; k++) {
          const off = (k % 2 ? 1 : -1) * Math.ceil(k / 2) * 0.25
          const [e2, n2] = this.world(s, l.d[s]! + off)
          if (field.free(e2, n2, 0.5)) {
            next[s] = l.d[s]! + off
            break
          }
        }
      }
      for (let round = 0; round < 3; round++) for (let s = 1; s < n - 1; s++) l.d[s] = (next[s - 1]! + 2 * next[s]! + next[s + 1]!) / 4, next[s] = l.d[s]!
    }
    // Knots wherever there is room between lines, doorways, walls and posts
    const sites: Site[] = []
    const r = mulberry32(road ? 501 : 502)
    const grid = new Map<number, Site[]>()
    const key = (s: number, d: number): number => Math.floor(s / 3) * 64 + Math.floor((d + 20) / 3)
    for (let k = 0; k < 16000; k++) {
      const s = 3 + r() * (n - 8)
      const d = (r() * 2 - 1) * (STREET - 0.4)
      if (!road && Math.abs(d) < 6.2) continue
      const [east, north, turn] = this.world(s, d)
      if (Beale.crossing(east) || Beale.crossing(east - 1) || Beale.crossing(east + 1)) continue
      let room = 9
      let line = 0
      for (let i = 0; i < lines.length; i++) {
        const gap = Math.abs(d - lines[i]!.d[Math.round(s)]!) - (road ? 0.62 : 0.55)
        if (gap < room) {
          room = gap
          line = i
        }
      }
      let house = 0
      let near = 1e9
      for (let i = 0; i < this.houses.length; i++) {
        const h = this.houses[i]!
        // The way out of a door stays free, all across the street
        if (Math.sign(d) === Math.sign(h.d) || road) room = Math.min(room, Math.abs(s - h.s) - 0.75)
        const far = Math.hypot(s - h.s, d - h.d)
        if (far < near) {
          near = far
          house = i
        }
      }
      if (room < 0.32) continue
      for (let y = -1; y <= 1; y++) for (let x = -1; x <= 1; x++) for (const q of grid.get(key(s + x * 3, d + y * 3)) ?? []) room = Math.min(room, Math.hypot(q.s - s, q.d - d) - q.radius - 0.12)
      if (room < 0.32) continue
      // Large knots first, then the gaps are filled
      const least = k < 5000 ? 0.92 : k < 10000 ? 0.62 : 0.32
      if (room < least) continue
      let radius = Math.min(room, 1.25)
      while (radius >= least && !field.free(east, north, radius + 0.12)) radius -= 0.15
      if (radius < Math.max(0.3, least - 0.16)) continue
      const h = this.houses[house]!
      const club = h.trade === 'club' ? 1 : h.trade === 'bar' ? 0.8 : h.trade === 'food' ? 0.55 : 0.2
      const site: Site = { s, d, east, north, up: this.height(east, north), radius, line, house, worth: 0.18 + club * Math.exp(-near / 5.5) * 1.7 + 0.12 * r(), heading: turn + (d > 0 ? Math.PI : 0) + (r() - 0.5) * 2.2, id: sites.length + (road ? 5000 : 1000) }
      sites.push(site)
      const cell = grid.get(key(s, d))
      if (cell) cell.push(site)
      else grid.set(key(s, d), [site])
    }
    return { lines, sites, worth: sites.reduce((a, x) => a + x.worth, 0), capacity: sites.reduce((a, x) => a + capacity(x), 0) }
  }

  /** Single places close together for the last night of the year, all of them looking west. */
  private crowdSites(): Site[] {
    const { field } = this.town.places
    const out: Site[] = []
    const r = mulberry32(77)
    let row = 0
    for (let s = 7; s < this.length - 20; s += 0.68, row++) {
      for (let d = -9 + (row % 2) * 0.38; d < 9; d += 0.76) {
        const [a, b] = [s + (r() - 0.5) * 0.26, d + (r() - 0.5) * 0.26]
        // Three lanes stay open for those who come and go
        const lane = Math.min(Math.abs(b + 7.4), Math.abs(b - 7.4), Math.abs(b - 0.6 * Math.sin(a / 17)))
        if (lane < 0.62) continue
        const [east, north, turn] = this.world(a, b)
        if (Beale.crossing(east) || !field.free(east, north, 0.3)) continue
        const line = b < -3.7 ? 0 : b > 3.7 ? 2 : 1
        out.push({ s: a, d: b, east, north, up: this.height(east, north), radius: 0.3, line, house: 0, worth: Math.exp(-a / 210), heading: turn + Math.PI + (r() - 0.5) * 0.7, id: 20000 + out.length })
      }
    }
    return out
  }

  /** Before the stage in Handy Park, in a fan. */
  private audience(): Site[] {
    const { field } = this.town.places
    const out: Site[] = []
    const r = mulberry32(91)
    for (let k = 0; k < 900 && out.length < 90; k++) {
      const a = Math.PI + (r() - 0.5) * 1.7
      const far = 9.5 + 14 * r() ** 1.3
      const [east, north] = [STAGE.east + Math.sin(a) * far, STAGE.north + Math.cos(a) * far]
      if (out.some((q) => Math.hypot(q.east - east, q.north - north) < 1.25) || !field.free(east, north, 0.5)) continue
      out.push({ s: 0, d: 0, east, north, up: this.height(east, north), radius: 0.45, line: 0, house: 0, worth: 1, heading: Math.atan2(STAGE.east - east, STAGE.north - north), id: 30000 + out.length })
    }
    return out
  }

  // ---- ways -------------------------------------------------------------------------------------------------------------

  private feast(): Layout {
    const flat = (base: number, sway: number): Line => ({ d: Float32Array.from({ length: this.length + 1 }, (_, s) => base + sway * Math.sin(s / 17)), way: 0, road: true })
    return { lines: [flat(-7.4, 0), flat(0, 0.6), flat(7.4, 0)], sites: this.full, worth: 0, capacity: this.full.length }
  }
  private readonly feastPlan: { v: Layout | null } = { v: null }

  private plan(which: number): Layout {
    return which === 2 ? (this.feastPlan.v ??= this.feast()) : which === 1 ? this.wide : this.quiet
  }

  /** Points from one place on the street to another along a line, with the light at B.B. King Boulevard. */
  private piece(raw: Raw, kerbs: Light[], line: Line, from: number, to: number): void {
    const step = Math.sign(to - from) || 1
    let mark = 0
    for (let s = Math.round(from); step > 0 ? s <= to : s >= to; s += step * 2) {
      const [e, n] = this.world(s, line.d[Math.max(0, Math.min(this.length, s))]!)
      const over = Beale.crossing(e)
      if (over && !mark) mark = kerbs.push(this.light)
      raw.push(e, n, this.height(e, n), line.road ? 1.15 : 0.95, over ? mark : 0)
      if (!over) mark = 0
    }
  }

  private known: Light | null = null
  /** The signal of the crosswalk over B.B. King Boulevard. */
  private get light(): Light {
    if (!this.known) {
      const { walks } = this.town.net
      let best = 1e9
      this.known = { signal: -1, axis: 0 }
      for (let i = 0; i < walks.count; i++) {
        if (walks.kind[i] !== 2 || walks.signal[i]! < 0) continue
        const p = walks.path(i)
        const k = p.length - 4
        const d = Math.hypot((p[0]! + p[k]!) / 2 - 743, (p[1]! + p[k + 1]!) / 2 + 598.5)
        if (d < best) {
          best = d
          this.known = { signal: walks.signal[i]!, axis: walks.axis[i]! }
        }
      }
    }
    return this.known
  }

  /** From a door, an end of the street or a knot to another one, along a line. */
  private route(which: number, line: number, a: House | Gate | Site, b: House | Gate | Site): Route | null {
    const key = `${which}.${line}:${a.east},${a.north}:${b.east},${b.north}`
    let r = this.routes.get(key)
    if (r !== undefined) return r
    r = null
    const l = this.plan(which).lines[line]!
    const raw: Raw = []
    const kerbs: Light[] = []
    const out = (g: House | Gate | Site): number | null => ('s' in g ? g.s : null)
    const [from, to] = [out(a), out(b)]
    const far = (g: House | Gate | Site): number => (Math.hypot(g.east - 592, g.north + 558) < Math.hypot(g.east - 955, g.north + 632) ? 5 : this.length - 7)
    const s0 = from ?? far(a)
    const s1 = to ?? far(b)
    const own = (g: House | Gate | Site): void => {
      raw.push(g.east, g.north, 'up' in g ? g.up : this.height(g.east, g.north), 0.7, 0)
    }
    const net = (p: Spot, q: Spot): boolean => {
      const { net: n } = this.town
      const key2 = `${p.east},${p.north}>${q.east},${q.north}`
      let w = this.ways.get(key2)
      if (w === undefined) {
        const [x, y] = [n.anchor(p.east, p.north, 90), n.anchor(q.east, q.north, 90)]
        w = x && y ? n.way(x, y, 1) : null
        this.ways.set(key2, w)
      }
      if (w) append(raw, kerbs, w)
      return !!w
    }
    const corner = (s: number): Spot => {
      const [east, north] = this.world(s, l.d[Math.round(s)]!)
      return { east, north, up: this.height(east, north) }
    }
    let ok = true
    own(a)
    if (from === null) ok = net(a as Gate, corner(s0))
    const dir = Math.sign(s1 - s0) || 1
    // Off the door and into the stream at a slant
    const lead = (g: House | Gate | Site, s: number): number => ('trade' in g ? 0.8 : 's' in g ? Math.min(1.2, Math.abs(g.d - l.d[Math.round(s)]!)) : 0)
    if (Math.abs(s1 - s0) > 3) this.piece(raw, kerbs, l, s0 + dir * lead(a, s0), s1 - dir * lead(b, s1))
    if (ok) {
      if (to === null) ok = net(corner(s1), b as Gate)
      own(b)
    }
    if (ok && raw.length > 10) r = routeOf(raw, kerbs, 3)
    if (this.routes.size > 5000) for (const k of [...this.routes.keys()].slice(0, 1200)) this.routes.delete(k)
    this.routes.set(key, r)
    return r
  }

  /** Somebody's origin or destination: a house that is open, or beyond the ends of the street. */
  private goal(seed: number, ms: number, beyond: number): House | Gate {
    const r = hash01(seed, 1, 201)
    if (r < beyond && this.ends.length) {
      const { hour } = roadClock(ms)
      const night = hour > 17 || hour < 5
      return choose(
        Array.from({ length: 7 }, (_, k) => this.ends[Math.floor(hash01(seed, k, 203) * this.ends.length)]!),
        (g) => g.weight * (g.kind === 'park' ? 3 : g.kind === 'stay' ? 2 : g.kind === 'shop' || g.kind === 'sight' ? (night ? 0.05 : 0.6) : 1),
        hash01(seed, 9, 203),
      )!
    }
    const pull = (h: House): number => (this.lets(h, ms) || this.lets(h, ms + 1200000) ? (h.trade === 'club' ? 1.6 : h.trade === 'bar' ? 1.1 : h.trade === 'food' ? 1 : 0.6) : 0.004)
    return choose(this.houses, pull, hash01(seed, 2, 201))!
  }

  private walked(seed: number, start: number, which: number): Person[] {
    const ms = start * 1000
    const { hour } = roadClock(ms)
    const a = this.goal(seed + 11, ms, 0.52)
    const b = this.goal(seed + 23, ms, 0.52)
    if (a === b) return []
    const plan = this.plan(which)
    const s = (g: House | Gate): number => ('s' in g ? g.s : g.east < 780 ? 0 : this.length)
    const dir = Math.sign(s(b) - s(a)) || 1
    if (Math.abs(s(a) - s(b)) < 6) return []
    // Most keep to the right
    const line = choose(
      plan.lines.map((l, i) => [l, i] as const),
      ([l]) => (l.way === 0 ? 0.8 : l.way === dir ? 1.25 : 0.22),
      hash01(seed, 3, 201),
    )![1]
    const route = this.route(which, line, a, b)
    if (!route || route.length < 8) return []
    const night = hour > 17.5 || hour < 5
    const errand: Errand = night ? 'night' : 'visit'
    const pace = 0.82 + 0.42 * hash01(seed, 4, 201)
    const r = hash01(seed, 5, 201)
    const n = r < 0.14 ? 1 : r < 0.58 ? 2 : r < 0.77 ? 3 : r < 0.93 ? 4 : 5
    const course = travel(route, start, pace, this.town.signals, seed)
    const mid = (hash01(seed, 6, 201) - 0.4) * 0.95
    const air = airAt(ms, this.levers, night)
    const child = !night && n > 2 && hash01(seed, 7, 201) < 0.4
    return rows(n, seed).map(([side, back, late], i): Person => {
      const own = seedOf(seed, i, 9)
      const q = role(this.town, own, errand, air, { kind: child && i === n - 1 ? 'child' : night ? 'grown' : undefined, pace, steps: false, alone: n === 1, cups: hour > 11 || hour < 5 })
      const go: Go = { go: true, t0: whenAt(course, back + late), t1: whenAt(course, route.length + back + late), course, back, aside: mid + side, late, door: 3, low: q.low, high: q.high, rest: q.rest }
      return { seed: own, look: q.look, pieces: [go], from: go.t0, to: go.t1, rank: hash01(seed, 13, 31), group: seed, loose: false }
    })
  }

  // ---- how many ------------------------------------------------------------------------------------------------------------

  /** Which layout holds at a moment. */
  private which(t: number): number {
    return streetIsTheirs(t * 1000, this.levers) ? 1 : 0
  }

  /** How many of the people are there because a year ends. */
  private revelry(t: number): number {
    const { day, hour } = roadClock(t * 1000)
    const eve = hour < 6 ? roadDay(day.index - 1) : day
    if (!(this.levers.event === 'newyear' || (eve.month === 12 && eve.date === 31))) return 0
    return Math.max(0, onBeale(t * 1000, this.levers) - 2700)
  }

  private bucket(b: number): Person[] {
    let list = this.buckets.get(b)
    if (list) return list
    list = []
    this.buckets.set(b, list)
    const t = b * BUCKET
    const all = onBeale(t * 1000, this.levers)
    const usual = Math.min(all, 2900)
    this.mean ||= this.measure()
    const which = this.which(t)
    // Half of the way that people have lies beyond the ends of the street
    const n = Math.floor((usual * 0.6 * BUCKET) / this.mean + hash01(b, 4, 211))
    const keep = Math.min(1, this.limit / Math.max(all, 1))
    for (let k = 0; k < n; k++) {
      const seed = seedOf(b, k, 401)
      if (hash01(seed, 15, 31) >= keep) continue
      const people = this.walked(seed, t + BUCKET * hash01(seed, 17, 31), which)
      const end = people.reduce((m, p) => Math.max(m, p.to), 0)
      if (which === 1 && !streetIsTheirs(end * 1000, this.levers)) continue
      list.push(...people)
    }
    return list
  }

  private measure(): number {
    let sum = 0
    const at = 1791602400 // a Friday night in October 2026
    for (let k = 0; k < 50; k++) for (const p of this.walked(seedOf(k, 3, 402), at + k * 40, 1)) sum += p.to - p.from
    return Math.max(60, sum / 50)
  }

  // ---- those who stand -----------------------------------------------------------------------------------------------------

  private long(site: Site): number {
    return 420 * (1 + 1.4 * hash01(site.id, 3, 221))
  }

  private deeds(seed: number, alone: boolean, night: boolean, cup: boolean, music: number, cold: boolean): readonly Deed[] {
    const c = this.town.clip
    const d = (low: string, high: string, share: number): Deed => [c(low), c(high), share]
    const low = ['stand', 'stand easy', 'stand wide'][Math.floor(hash01(seed, 1, 231) * 3)]!
    const dance = night ? music * (hash01(seed, 2, 231) < 0.4 ? 3 : 0.5) : 0
    const warm: Deed[] = cold ? [d(low, 'pockets', 1.6), d(low, 'cold', 0.8)] : []
    const list = alone
      ? [d(low, 'look', 2), d(low, 'phone', cup ? 0 : 3), d(low, 'crossed', 1), d('stand easy', 'photo', cup ? 0 : 1), d(low, cup ? 'drink' : 'hang', 2)]
      : [d(low, 'talk', 3.4), d(low, 'laugh', 1.5), d('stand', 'look', 1.3), d('stand easy', cup ? 'drink' : 'crossed', cup ? 2.4 : 1), d(low, cup ? 'talk' : 'phone', 1), d('stand', 'point', 0.35)]
    return [...list, ...warm, d('bounce', 'groove', dance), d('two-step', 'groove', dance), d('sway', cup ? 'drink' : 'clap', dance * 0.7)].filter((x) => x[2] > 0)
  }

  /** A knot during one slot of its place. */
  private knot(plan: Layout, which: number, site: Site, slot: number): Person[] | null {
    const key = site.id * 262144 + (slot % 262144)
    let v = this.stays.get(key)
    if (v !== undefined) return v
    v = this.gather(plan, which, site, slot)
    this.stays.set(key, v)
    return v
  }

  private gather(plan: Layout, which: number, site: Site, slot: number): Person[] | null {
    const long = this.long(site)
    const begin = (slot + hash01(site.id, 5, 221)) * long
    const mid = begin + long / 2
    if (this.which(begin) !== which || this.which(begin + long) !== which) return null
    const all = Math.min(onBeale(mid * 1000, this.levers), 2900)
    const seed = seedOf(slot, site.id, 403)
    const keep = Math.min(1, this.limit / Math.max(onBeale(mid * 1000, this.levers), 1))
    const share = (all * 0.84) / plan.capacity
    // The best places fill first
    const wish = 1 - Math.exp(-share * (0.35 + 1.5 * site.worth) * 1.25)
    if (hash01(seed, 1, 223) >= wish || hash01(seed, 15, 31) >= keep) return null
    const { hour } = roadClock(mid * 1000)
    const night = hour > 17.5 || hour < 5
    const most = capacity(site)
    const n = Math.max(1, Math.min(most, Math.round(most * (0.55 + 0.6 * hash01(seed, 2, 223)))))
    const house = this.houses[site.house]!
    const a = hash01(seed, 3, 223) < 0.55 && this.lets(house, begin * 1000) ? house : this.goal(seed + 5, begin * 1000, 0.45)
    const b = hash01(seed, 4, 223) < 0.5 && this.lets(house, begin * 1000) ? house : this.goal(seed + 6, begin * 1000, 0.5)
    const there = this.route(which, site.line, a, site)
    const back = this.route(which, site.line, site, b)
    if (!there || !back) return null
    const pace = 0.85 + 0.3 * hash01(seed, 5, 223)
    const { signals } = this.town
    const come = travel(there, begin - Math.min(there.length / pace, long * 0.8), pace, signals, seed, 4)
    const leave = travel(back, begin + long - 14 - 30 * hash01(seed, 6, 223), pace, signals, seed + 1)
    const air = airAt(mid * 1000, this.levers, night)
    const child = !night && n > 2 && hash01(seed, 7, 223) < 0.35
    const music = house.trade === 'club' && this.lets(house, mid * 1000) && Math.hypot(site.s - house.s, site.d - house.d) < 9 ? 1 : 0.15
    const ring = n === 1 ? 0 : Math.min(site.radius - 0.12, 0.3 + 0.115 * n)
    const turn = hash01(seed, 8, 223) * 6.283
    const line = rows(n, seed)
    const out: Person[] = []
    for (let i = 0; i < n; i++) {
      const own = seedOf(seed, i, 10)
      const u = turn + ((i + 0.24 * (hash01(own, 1, 225) - 0.5)) / n) * 6.283
      const r = ring * (0.94 + 0.16 * hash01(own, 2, 225))
      const [east, north] = [site.east + Math.sin(u) * r, site.north + Math.cos(u) * r]
      const q = role(this.town, own, night ? 'night' : 'visit', air, { kind: child && i === n - 1 ? 'child' : night ? 'grown' : undefined, pace, steps: false, alone: false, cups: hour > 11 || hour < 5 })
      const [side, behind, late] = line[i]!
      const base = { back: behind, late, low: q.low, high: q.high, rest: q.rest }
      const go: Go = { ...base, go: true, course: come, t0: whenAt(come, behind + late), t1: whenAt(come, there.length - r * 0.5 + behind * 0.6), aside: side, door: 1 }
      const off: Go = { ...base, go: true, course: leave, t0: whenAt(leave, behind * 0.6 + 0.1), t1: whenAt(leave, back.length + behind + late), aside: side, door: 2 }
      if (go.t1 + 25 > off.t0) return null
      const cup = q.things.includes('cup')
      const wet = q.things.includes('umbrella')
      const stay: Stay = {
        go: false,
        t0: go.t1,
        t1: off.t0,
        east,
        north,
        up: this.height(east, north),
        heading: n === 1 ? site.heading : u + Math.PI + 0.5 * (hash01(own, 3, 225) - 0.5),
        doing: wet ? [[q.rest, this.town.clip('umbrella'), 1]] : q.low === this.town.clip('wheel') ? [[q.low, q.low, 1]] : this.deeds(own, n === 1, night, cup, music, air.felt < 6),
        slot: 9,
      }
      out.push({ seed: own, look: q.look, pieces: [go, stay, off], from: go.t0, to: off.t1, rank: hash01(seed, 13, 31), group: seed, loose: false })
    }
    return out
  }

  // ---- the last night of the year ---------------------------------------------------------------------------------------------

  /** First and last moment of the evening at which so many people have come for the turn of the year. */
  private evenings = new Map<number, Float32Array>()
  private revel(day: number): Float32Array {
    let v = this.evenings.get(day)
    if (!v) {
      const zero = roadMoment(day, 16) / 1000
      v = Float32Array.from({ length: 157 }, (_, i) => this.revelry(zero + i * 300) / 9200)
      this.evenings.set(day, v)
    }
    return v
  }

  private guest(site: Site, day: number): Person | null {
    const key = -(site.id * 40000 + (day % 40000))
    const v = this.stays.get(key)
    if (v !== undefined) return v?.[0] ?? null
    const p = this.invite(site, day)
    this.stays.set(key, p ? [p] : null)
    return p
  }

  private invite(site: Site, day: number): Person | null {
    const seed = seedOf(day, site.id, 405)
    // Twelve thousand would stand here; what the screen can draw is taken evenly from them, the front rows first
    if (hash01(seed, 1, 241) >= site.worth * 1.25) return null
    if (hash01(seed, 15, 31) >= Math.min(1, (this.limit * 0.72) / (this.full.length * 0.62))) return null
    const curve = this.revel(day)
    const zero = roadMoment(day, 16) / 1000
    const u = 0.02 + 0.96 * hash01(seed, 2, 241)
    let first = -1
    let last = -1
    for (let i = 0; i < curve.length; i++)
      if (curve[i]! > u) {
        if (first < 0) first = i
        last = i
      }
    if (first < 0 || last - first < 4) return null
    const from = zero + (first + hash01(seed, 3, 241)) * 300
    const to = zero + (last + 0.9 * hash01(seed, 4, 241)) * 300
    const a = this.goal(seed + 5, from * 1000, 0.75)
    const b = this.goal(seed + 6, to * 1000, 0.85)
    const there = this.route(2, site.line, a, site)
    const back = this.route(2, site.line, site, b)
    if (!there || !back) return null
    const pace = 0.7 + 0.3 * hash01(seed, 5, 241)
    const come = travel(there, from - there.length / pace, pace, this.town.signals, seed, 2)
    const leave = travel(back, to, pace, this.town.signals, seed + 1, 2)
    const air = airAt(from * 1000, this.levers, true)
    const q = role(this.town, seed, 'night', air, { kind: 'grown', pace, steps: true, alone: false, cups: true })
    const c = this.town.clip
    const cup = q.things.includes('cup')
    const base = { back: 0, late: 0, aside: 0.1, low: q.low, high: q.high, rest: q.rest }
    const go: Go = { ...base, go: true, course: come, t0: come.t[0]!, t1: whenAt(come, there.length - 0.05), door: 1 }
    const off: Go = { ...base, go: true, course: leave, t0: leave.t[0]!, t1: whenAt(leave, back.length), door: 2 }
    const midnight = roadMoment(day + 1, 0) / 1000
    const at = { east: site.east, north: site.north, up: site.up, heading: site.heading }
    const lively = hash01(seed, 6, 241)
    const calm: Deed[] = [[c('stand'), c('look'), 2], [c('stand easy'), c('talk'), 2.6], [c('stand easy'), c(cup ? 'drink' : 'phone'), 1.6], [c('stand'), c(cup ? 'look' : 'photo'), 1], [c('bounce'), c('groove'), 0.6 + lively], [c('sway'), c('look'), 0.8], [c('stand'), c(air.felt < 6 ? 'cold' : 'laugh'), 1]]
    const wild: Deed[] = [[c('bounce'), c('hands up'), 2 + 2 * lively], [c('stand wide'), c(cup ? 'hands up' : 'photo'), 2.4], [c('bounce'), c('clap'), 1.5], [c('stand'), c('greet'), 0.8], [c('bounce'), c('laugh'), 1]]
    const cut = [midnight - 45 - 20 * hash01(seed, 7, 241), midnight + 180 + 240 * hash01(seed, 8, 241)]
    const stays: Stay[] = []
    let t = go.t1
    for (const [end, doing] of [
      [cut[0]!, calm],
      [cut[1]!, wild],
      [off.t0, calm],
    ] as const) {
      const e = Math.min(end, off.t0)
      if (e - t < 5) continue
      stays.push({ go: false, t0: t, t1: e, ...at, doing, slot: doing === wild ? 7 : 11 })
      t = e
    }
    if (!stays.length) return null
    stays[stays.length - 1]!.t1 = off.t0
    return { seed, look: q.look, pieces: [go, ...stays, off], from: go.t0, to: off.t1, rank: hash01(seed, 13, 31), group: seed, loose: false }
  }

  // ---- music ------------------------------------------------------------------------------------------------------------------

  /** Whether a band plays in Handy Park: warm evenings from spring to autumn, and New Year. */
  private band(d: RoadDay, hour: number, ms: number): boolean {
    const l = this.levers
    if (l.weather === 'rain' || l.weather === 'storm' || l.weather === 'snow' || l.outage > 0.5) return false
    const usual = d.month >= 4 && d.month <= 10 && (d.weekday >= 4 || d.weekday === 0)
    const feast = (d.month === 12 && d.date === 31) || l.event === 'newyear'
    return (usual && hour >= 17 && hour < 23) || (feast && hour >= 17 && hour < 24.8) || (usual && ms > 0 && hour >= 13 && hour < 16 && (d.weekday === 6 || d.weekday === 0))
  }

  /** The hours of music that touch some moments: begin and end, seconds since 1970. */
  private sets(from: number, to: number): [number, number][] {
    const out: [number, number][] = []
    const step = 900
    for (let t = Math.floor((from - 14400) / step) * step; t < to + 3600; t += step) {
      const { day, hour } = roadClock(t * 1000)
      const [d, h] = hour < 5 ? [roadDay(day.index - 1), hour + 24] : [day, hour]
      if (!this.band(d, h, t * 1000)) continue
      const last = out[out.length - 1]
      if (last && t - last[1] < 1) last[1] = t + step
      else out.push([t, t + step])
    }
    return out
  }

  private players: [number, Person[]] = [0, []]
  private musicians(from: number, to: number, out: Person[]): void {
    const c = this.town.clip
    for (const [begin, end] of this.sets(from, to)) {
      if (this.players[0] !== begin) {
        const air = airAt(begin * 1000, this.levers, true)
        const list: Person[] = []
        const cast = [
          { x: -2.2, z: 0.4, low: 'stand wide', high: 'guitar', things: ['guitar'] as const, kind: 'man' as const },
          { x: 0.1, z: -0.7, low: 'bounce', high: 'groove', things: [] as const, kind: 'woman' as const },
          { x: 2.1, z: 0.2, low: 'bounce', high: 'horn', things: ['saxophone'] as const, kind: 'man' as const },
          { x: 3.6, z: 1.7, low: 'stand', high: 'guitar', things: ['guitar'] as const, kind: 'man' as const },
        ]
        const face = Math.PI * 0.985
        cast.forEach((m, i) => {
          const seed = seedOf(Math.floor(begin / 86400), i, 407)
          const look = (): Look => this.town.cast.person(seed, 'night', air, m.things, m.kind)
          const [e, n] = [STAGE.east - Math.cos(face) * m.x - Math.sin(face) * m.z, STAGE.north + Math.sin(face) * m.x - Math.cos(face) * m.z]
          list.push({ seed, look, pieces: [{ go: false, t0: begin, t1: end, east: e, north: n, up: STAGE.floor, heading: face + 0.3 * (hash01(seed, 1, 243) - 0.5), doing: [[c(m.low), c(m.high), 1]], slot: 60 }], from: begin, to: end, rank: 0, group: seed, loose: false })
        })
        this.players = [begin, list]
      }
      out.push(...this.players[1])
      for (const site of this.fans) {
        const long = this.long(site)
        for (let slot = Math.floor((from - begin) / long) - 1; slot <= Math.floor((to - begin) / long); slot++) {
          const a = begin + slot * long + 40 * hash01(site.id, slot, 247)
          if (slot < 0 || a + 200 > end) continue
          const p = this.fan(site, a, Math.min(a + long - 25, end + 20 * hash01(site.id, 9, 247)))
          if (p) out.push(p)
        }
      }
    }
  }

  private fan(site: Site, from: number, to: number): Person | null {
    const key = -(site.id * 40000) - 1 - (Math.floor(from / 60) % 39999)
    const v = this.stays.get(key)
    if (v !== undefined) return v?.[0] ?? null
    let p: Person | null = null
    const seed = seedOf(Math.floor(from), site.id, 409)
    const want = Math.min(0.92, 0.12 + onBeale(from * 1000, this.levers) / 1500)
    const near = Math.hypot(site.east - STAGE.east, site.north - STAGE.north)
    if (hash01(seed, 1, 249) < want * (1.25 - near / 40) && hash01(seed, 15, 31) < this.limit / Math.max(onBeale(from * 1000, this.levers), 1)) {
      // In and out through the square that opens to the street
      const gate: Spot = { east: 783.4 + 3 * (hash01(seed, 2, 249) - 0.5), north: -603, up: this.height(783.4, -603) }
      const raw = [gate.east, gate.north, gate.up, 1.5, 0]
      for (let k = 1; k < 5; k++) {
        const f = k / 5
        const e = gate.east + (site.east - gate.east) * f ** 1.5
        const n = gate.north + (site.north - gate.north) * f
        raw.push(e, n, this.height(e, n), 1.5, 0)
      }
      raw.push(site.east, site.north, site.up, 0.6, 0)
      const back: number[] = []
      for (let i = raw.length - 5; i >= 0; i -= 5) back.push(...raw.slice(i, i + 5))
      const pace = 0.9 + 0.2 * hash01(seed, 3, 249)
      const [r1, r2] = [routeOf(raw), routeOf(back)]
      const come = travel(r1, from - r1.length / pace, pace, [], seed, 1)
      const leave = travel(r2, to, pace, [], seed, 1)
      const { hour } = roadClock(from * 1000)
      const q = role(this.town, seed, 'night', airAt(from * 1000, this.levers, hour > 18), { pace, steps: true, alone: false, cups: true })
      const base = { back: 0, late: 0, aside: 0.2, low: q.low, high: q.high, rest: q.rest }
      const go: Go = { ...base, go: true, course: come, t0: come.t[0]!, t1: whenAt(come, r1.length - 0.05), door: 1 }
      const off: Go = { ...base, go: true, course: leave, t0: leave.t[0]!, t1: whenAt(leave, r2.length), door: 2 }
      const c = this.town.clip
      const cup = q.things.includes('cup')
      const moves: Deed[] = [[c('sway'), c('look'), 2], [c('bounce'), c('clap'), 1.6], [c('two-step'), c('groove'), 1.8 * hash01(seed, 4, 249)], [c('stand easy'), c(cup ? 'drink' : 'crossed'), 1.4], [c('stand'), c(cup ? 'look' : 'photo'), 0.9], [c('bounce'), c('groove'), 1.4]]
      if (go.t1 + 20 < off.t0) p = { seed, look: q.look, pieces: [go, { go: false, t0: go.t1, t1: off.t0, east: site.east, north: site.north, up: site.up, heading: site.heading + 0.2 * (hash01(seed, 5, 249) - 0.5), doing: moves, slot: 12 }, off], from: go.t0, to: off.t1, rank: hash01(seed, 13, 31), group: seed, loose: false }
    }
    this.stays.set(key, p ? [p] : null)
    return p
  }

  /** The men at the doors of clubs on busy evenings, and a saxophone at a corner. */
  private fixed(from: number, to: number, out: Person[]): void {
    const { day, hour } = roadClock(from * 1000)
    const eve = hour < 6 ? day.index - 1 : day.index
    const c = this.town.clip
    this.houses.forEach((h, i) => {
      if (h.trade !== 'club') return
      const begin = roadMoment(eve, 19 + 0.5 * hash01(eve, i, 251)) / 1000
      let end = begin
      while (end < begin + 36000 && this.lets(h, (end + 900) * 1000)) end += 900
      if (end <= from || begin >= to || end - begin < 7200) return
      if (onBeale(roadMoment(eve, 21), this.levers) < 500) return
      const key = -(9000000000 + i * 40000 + (eve % 40000))
      let v = this.stays.get(key)
      if (v === undefined) {
        const seed = seedOf(eve, i, 411)
        const inside = Math.sign(h.d)
        const [e, n, turn] = this.world(h.s + 1.25 * (hash01(seed, 1, 253) < 0.5 ? 1 : -1), h.d - inside * 0.75)
        const face = turn + (inside > 0 ? -Math.PI / 2 : Math.PI / 2)
        const look = (): Look => {
          const own = this.town.cast.person(seed, 'night', airAt(begin * 1000, this.levers, true), [], 'man')
          return { ...own, heavy: Math.max(own.heavy, 0.55), size: own.size * 1.03 }
        }
        v = [{ seed, look, pieces: [{ go: false, t0: begin, t1: end, east: e, north: n, up: this.height(e, n), heading: face, doing: [[c('stand wide'), c('crossed'), 3], [c('stand wide'), c('look'), 1.4], [c('stand'), c('talk'), 0.8]], slot: 14 }], from: begin, to: end, rank: 0, group: seed, loose: false }]
        this.stays.set(key, v)
      }
      if (v) out.push(...v)
    })
  }

  collect(from: number, to: number, out: Person[]): void {
    const add = (p: Person | null): void => {
      if (p && p.to > from && p.from < to) out.push(p)
    }
    const last = Math.floor(to / BUCKET)
    const first = Math.floor((from - 1080) / BUCKET)
    for (let b = first; b <= last; b++) this.bucket(b).forEach(add)
    for (const b of this.buckets.keys()) if (b < first - 4 || b > last + 4) this.buckets.delete(b)
    const some: Person[] = []
    const { day, hour } = roadClock(from * 1000)
    const eve = hour < 6 ? day.index - 1 : day.index
    const party = this.revel(eve).some((v) => v > 0.02)
    for (const which of [0, 1]) {
      const plan = this.plan(which)
      if (this.which(from - 1500) !== which && this.which(from) !== which && this.which(to + 900) !== which) continue
      for (const site of plan.sites) {
        // On the last night of the year the dense crowd takes over the middle of the street
        if (party && which === 1 && (site.s < 190 || Math.abs(site.d) < 6)) continue
        const long = this.long(site)
        const shift = hash01(site.id, 5, 221)
        for (let slot = Math.floor(from / long - shift) - 1; slot <= Math.floor(to / long - shift) + 1; slot++) this.knot(plan, which, site, slot)?.forEach(add)
      }
    }
    if (party) for (const site of this.full) add(this.guest(site, eve))
    this.yard.visitors(from, to, add)
    this.musicians(from, to, some)
    this.fixed(from, to, some)
    some.forEach(add)
    if (this.stays.size > 60000) this.stays.clear()
  }

  /** What stands in the way of others: for tests. */
  get plans(): readonly Layout[] {
    return [this.quiet, this.wide]
  }
}

const capacity = (s: Site): number => (s.radius < 0.42 ? 1 : s.radius < 0.62 ? 2 : s.radius < 0.8 ? 3 : s.radius < 0.98 ? 4 : s.radius < 1.12 ? 5 : 6)
