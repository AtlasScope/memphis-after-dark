/**
 * How many people are out where, as a pure function of the clock and the levers, and the channel that reports it.
 *
 * What this rests on. Nobody publishes how many people stand in a street of Memphis at a given minute. Published are:
 * 5 million visits to Beale Street in 2023; about 22 million visits to downtown in 2025 and 68,400 jobs there (Downtown
 * Memphis Commission); 17,794 seats at FedExForum; 2,927 people at an average game of the Redbirds in 2025 (Stats Crew) and
 * 8,876 on 4 July 2026 (Minor League Baseball); 7,000 and more employees of St. Jude and 24,000 people who work in the
 * Medical District, whose shifts change at seven and seven; opening hours (Big River Crossing six to ten, National Civil
 * Rights Museum nine to five except on Tuesdays, Graceland from nine). The curves between those numbers are drawn by hand
 * from what kind of place it is, and are estimates by an order of size, not counts. Weather: leisure in the open rests on
 * the felt temperature with its best between 17 and 27 degrees, and rain sends two out of three home; both are assumptions.
 */
import { clamp, curve, smoothstep } from '../core/math'
import { sunPosition } from '../geo/astronomy'
import { ORIGIN } from '../geo/projection'
import type { City } from './City'
import { crowd } from './beale'
import { sunCrossing } from './evening'
import { DEFAULT_LEVERS, type Levers } from './levers'
import { temperatureC } from './power'
import { ARENA, arena, ARENA_CARS, roadClock, roadDay, roadMoment, shut, type RoadDay } from './road'
import { tipOff } from './gameNights'
import type { Channel, Happening, Reading, ViewSpec } from './types'

export type AreaId = 'beale' | 'arena' | 'main' | 'southmain' | 'river' | 'bridge' | 'mudisland' | 'north' | 'medical' | 'overton' | 'square' | 'cooper' | 'crosstown' | 'stax' | 'graceland'

export interface Area {
  name: string
  /** Middle and reach, metres. */
  east: number
  north: number
  radius: number
  /** Where people gather in it: east, north, how far they spread, and their share. */
  hearts: readonly (readonly [east: number, north: number, spread: number, share: number])[]
}

type L = Readonly<Levers>

export const AREAS: Readonly<Record<AreaId, Area>> = {
  beale: { name: 'Beale Street', east: 778, north: -600, radius: 215, hearts: [[660, -578, 45, 0.5], [785, -600, 35, 0.27], [880, -622, 45, 0.23]] },
  arena: { name: 'FedExForum', east: 800, north: -720, radius: 520, hearts: [[800, -680, 130, 1]] },
  main: { name: 'Main Street', east: 690, north: 60, radius: 900, hearts: [[640, 60, 160, 0.4], [600, -230, 130, 0.35], [760, 420, 170, 0.25]] },
  southmain: { name: 'South Main', east: 190, north: -1130, radius: 620, hearts: [[150, -1180, 140, 0.5], [90, -1370, 90, 0.25], [270, -850, 130, 0.25]] },
  river: { name: 'Tom Lee Park and the bluff', east: -280, north: -960, radius: 860, hearts: [[-240, -900, 90, 0.4], [-440, -1130, 110, 0.35], [80, -460, 110, 0.25]] },
  bridge: { name: 'Big River Crossing', east: -1560, north: -1640, radius: 900, hearts: [[-1330, -1862, 160, 0.6], [-1680, -1527, 240, 0.4]] },
  mudisland: { name: 'Mud Island', east: 90, north: 320, radius: 520, hearts: [[90, 300, 130, 1]] },
  north: { name: 'St. Jude and Uptown', east: 1420, north: 980, radius: 620, hearts: [[1500, 980, 220, 1]] },
  medical: { name: 'Medical District', east: 2020, north: -120, radius: 780, hearts: [[2010, -100, 260, 0.75], [2020, -640, 80, 0.25]] },
  overton: { name: 'Overton Park', east: 6020, north: 340, radius: 700, hearts: [[6010, 60, 130, 0.4], [6250, 330, 150, 0.35], [5980, 540, 90, 0.25]] },
  square: { name: 'Overton Square', east: 6250, north: -650, radius: 420, hearts: [[6270, -650, 90, 1]] },
  cooper: { name: 'Cooper-Young', east: 6310, north: -2330, radius: 420, hearts: [[6305, -2330, 80, 1]] },
  crosstown: { name: 'Crosstown Concourse', east: 4180, north: 680, radius: 330, hearts: [[4180, 700, 60, 1]] },
  stax: { name: 'Stax', east: 2610, north: -3260, radius: 280, hearts: [[2612, -3260, 40, 1]] },
  graceland: { name: 'Graceland', east: 3370, north: -11000, radius: 460, hearts: [[3300, -10990, 90, 1]] },
}
export const AREA_IDS = Object.keys(AREAS) as AreaId[]

// ---- the day and the air ----------------------------------------------------------------------------------------------

/** Days on which offices stay shut, and those on which nearly everybody stays at home. */
const SHUT_DAYS = new Set(['memorial', 'july4', 'labor', 'thanksgiving', 'christmas', 'blackFriday', 'boxingDay'])
const homeDay = (d: RoadDay): number => (d.holiday === 'christmas' ? 0.22 : d.holiday === 'thanksgiving' ? 0.3 : 1)

/** The evening a small hour belongs to, and hours counted on from it. */
function evening(ms: number): { day: RoadDay; hour: number } {
  const c = roadClock(ms)
  return c.hour < 6 ? { day: roadDay(c.day.index - 1), hour: c.hour + 24 } : c
}

const COMFORT = [
  [-12, 0.1],
  [-3, 0.22],
  [4, 0.4],
  [10, 0.68],
  [17, 1],
  [27, 1],
  [32, 0.8],
  [36, 0.58],
  [40, 0.4],
] as const
const WET: Record<Levers['weather'], readonly [leisure: number, errand: number]> = { clear: [1, 1], fair: [1, 1], overcast: [0.9, 1], rain: [0.32, 0.72], storm: [0.08, 0.35], fog: [0.75, 0.95], snow: [0.45, 0.55] }

/** Air that people feel: heat is worse in moist air, cold is worse in wind. */
export function felt(ms: number, l: L = DEFAULT_LEVERS): number {
  const t = temperatureC(ms, l)
  if (t < 10) return t - 0.32 * Math.sqrt(Math.max(0, l.windSpeed - 1)) * ((10 - t) / 10) * 3
  return t + 0.16 * Math.max(0, t - 25)
}

/** Share of the usual number of people who come out because they like to, and because they have to. */
export function outdoors(ms: number, l: L = DEFAULT_LEVERS): { leisure: number; errand: number } {
  const c = curve(COMFORT, felt(ms, l))
  const [a, b] = WET[l.weather]
  const { hour } = roadClock(ms)
  // Without street lamps few go out on foot who need not
  const lamps = hour > 7 && hour < 17 ? 1 : 1 - 0.6 * l.outage
  return { leisure: c * a * lamps, errand: (0.62 + 0.38 * c) * b * lamps }
}

const suns = new Map<number, { rise: number; set: number }>()
/** Sunrise and sunset of a local day. */
export function sunOf(day: RoadDay): { rise: number; set: number } {
  let s = suns.get(day.index)
  if (!s) {
    const noon = roadMoment(day.index, 12)
    if (suns.size > 400) suns.clear()
    suns.set(day.index, (s = { rise: sunCrossing(noon, -0.8, true), set: sunCrossing(noon, -0.8) }))
  }
  return s
}
const altitude = (ms: number): number => sunPosition(ms, ORIGIN.lat, ORIGIN.lon).altitude
/** Rises from a to b, falls from c to d. */
export const bump = (x: number, a: number, b: number, c: number, d: number): number => smoothstep(a, b, x) * (1 - smoothstep(c, d, x))
/** Families in the parks: spring and autumn weekends are the fullest. */
const SEASON = [
  [1, 0.45],
  [3, 0.85],
  [4.5, 1],
  [6, 0.85],
  [7.5, 0.7],
  [9.3, 0.9],
  [10.7, 1],
  [12, 0.55],
  [13, 0.45],
] as const
const season = (d: RoadDay): number => curve(SEASON, d.month + d.date / 31)

// ---- one curve a place --------------------------------------------------------------------------------------------------

type Shape = readonly (readonly [number, number])[]
const MAIN_WORK: Shape = [[0, 60], [1, 35], [3, 12], [5, 25], [6.5, 160], [8, 420], [9.5, 330], [11, 430], [12.3, 620], [13.5, 500], [15, 380], [17, 480], [18.5, 380], [20, 310], [22, 180], [23, 90], [24, 60]]
const MAIN_FREE: Shape = [[0, 110], [2, 50], [4, 12], [7, 40], [9, 150], [11, 300], [13, 380], [15, 380], [17, 400], [19, 420], [21, 330], [23, 190], [24, 110]]
const SOUTH_WORK: Shape = [[0, 30], [2, 10], [5, 6], [7, 50], [9, 80], [12, 160], [14, 110], [17, 150], [19, 220], [21, 180], [23, 80], [24, 30]]
const SOUTH_FREE: Shape = [[0, 60], [2, 25], [5, 4], [8, 40], [10, 130], [12, 180], [15, 190], [18, 290], [20, 330], [22, 220], [24, 60]]
const WARDS: Shape = [[0, 40], [3, 25], [6, 90], [6.9, 390], [7.4, 380], [8.5, 330], [12, 400], [15, 300], [17, 370], [18.4, 240], [19, 300], [19.6, 130], [22, 60], [24, 40]]
const CAMPUS: Shape = [[0, 12], [4, 8], [6, 60], [6.8, 205], [7.3, 190], [8.5, 120], [12, 165], [14, 95], [17, 140], [18.6, 110], [19, 175], [19.7, 50], [22, 18], [24, 12]]
const DINNER: Shape = [[0, 0.32], [1.5, 0.14], [3, 0.02], [7, 0.05], [9, 0.18], [12.5, 0.45], [15, 0.4], [17.5, 0.62], [19.7, 1], [21.5, 0.9], [23, 0.6], [24, 0.32]]
const VISITORS: Shape = [[8, 0], [9, 0.35], [10.5, 0.9], [13, 1], [15, 0.8], [16.5, 0.3], [17.5, 0]]

const busyNight = (d: RoadDay): number => [0.55, 0.45, 0.5, 0.58, 0.72, 1, 1][d.weekday]!

/** People in the open at the arena: those on their way in and out. They walk about seven minutes. */
export function arenaWalkers(ms: number, l: L = DEFAULT_LEVERS): { coming: number; leaving: number } {
  const p = arena(ms, l)
  const k = (ARENA.people / ARENA_CARS) * 0.12
  return { coming: p.coming * k * 0.8, leaving: p.leaving * k }
}

/** How many of a crowd pass in an hour if all of them do so while this rises from a to b and falls from c to d. */
const flow = (x: number, a: number, b: number, c: number, d: number): number => (2 * bump(x, a, b, c, d)) / (c + d - a - b)

/** Tuesday 31 March 2026, on which weeks at home and on the road begin to take turns. */
const FIRST_HOME_WEEK = 20543
/** Games of 2026 with fireworks after the last out: src/city/celebrations.ts. */
const FIREWORKS = new Set([516, 606, 620, 703, 704, 718, 725, 808, 822])
/** Hours that a game of baseball lasts. */
const INNINGS = 2.7
/**
 * Hour of the first pitch at AutoZone Park, or null: Tuesday to Sunday of every other week from April to September, as the
 * floodlights have it (src/world/Festive.ts), and the known evenings with fireworks.
 */
export function firstPitch(d: RoadDay): number | null {
  const md = d.month * 100 + d.date
  if (d.year === 2026 && FIREWORKS.has(md)) return 18.58
  if (d.year < 2000 || md < 401 || md > 920 || d.weekday === 1) return null
  const known = d.year * 10000 + md
  if (known === 20110510) return 19.08
  if ((known >= 20210511 && known <= 20210516) || (known >= 20030722 && known <= 20030805)) return null
  if (Math.floor((d.index - FIRST_HOME_WEEK) / 7) % 2 !== 0) return null
  return d.weekday === 0 ? 14.08 : 19.08
}
/** Spectators by weekday, from Sunday, so that they come to the average of 2025. */
const STANDS = [2700, 0, 2000, 2000, 2500, 3700, 4700] as const
const WASHED: Record<Levers['weather'], number> = { clear: 1, fair: 1, overcast: 0.95, rain: 0.3, storm: 0.05, fog: 0.9, snow: 0 }

/** People who all go to one door or come from it, on foot at a moment. */
export interface Throng {
  to: 'forum' | 'ballpark' | 'peabody'
  east: number
  north: number
  coming: number
  leaving: number
}

/** Crowds with one errand in a part of the city: a game of basketball or baseball, the ducks of the Peabody at eleven and at five. */
export function throngs(area: AreaId, ms: number, l: L = DEFAULT_LEVERS): Throng[] {
  const out: Throng[] = []
  const add = (to: Throng['to'], east: number, north: number, coming: number, leaving: number): void => {
    if (coming + leaving > 0.3) out.push({ to, east, north, coming, leaving })
  }
  const { day, hour } = roadClock(ms)
  if (area === 'arena') {
    const a = arenaWalkers(ms, l)
    const k = l.weather === 'storm' ? 0.8 : 1
    add('forum', 780, -693, a.coming * k, a.leaving * k)
  } else if (area === 'main') {
    const start = firstPitch(day)
    if (start !== null) {
      const show = day.year === 2026 && FIREWORKS.has(day.month * 100 + day.date)
      // Seven minutes on foot, for three in four: the others park next door
      const many = (show ? 8200 : STANDS[day.weekday]!) * WASHED[l.weather] * 0.088
      const end = start + INNINGS + (show ? 0.25 : 0)
      add('ballpark', 842, -256, many * flow(hour, start - 1.4, start - 0.5, start - 0.1, start + 0.7), many * flow(hour, end - 0.8, end - 0.05, end + 0.12, end + 0.6))
    }
    // The lobby fills with people of the house and of the street: these are the latter
    const many = (day.weekday === 0 || day.weekday === 6 || day.holiday !== null ? 170 : 110) * outdoors(ms, l).errand * homeDay(day) * 0.085
    const march = hour < 14 ? 11 : 17
    add('peabody', 736, -234, many * flow(hour, march - 0.75, march - 0.4, march - 0.2, march), many * flow(hour, march + 0.1, march + 0.25, march + 0.4, march + 0.8))
  }
  return out
}
const onFoot = (list: readonly Throng[]): number => list.reduce((n, t) => n + t.coming + t.leaving, 0)

const FEAST_FROM = 0.95
const crowds = new Map<number, number>()
/** The curve of beale.ts by the minute, kept because it is asked thousands of times. */
function street(ms: number, l: L): number {
  const minute = Math.floor(ms / 60000)
  const key = minute * 24 + ['none', 'grizzlies', 'newyear'].indexOf(l.event) * 8 + ['clear', 'fair', 'overcast', 'rain', 'storm', 'fog', 'snow'].indexOf(l.weather)
  let v = crowds.get(key)
  if (v === undefined) {
    if (crowds.size > 20000) crowds.clear()
    crowds.set(key, (v = crowd(minute * 60000, l)))
  }
  return v
}
/** People in the open on Beale Street between Second and Fourth. A usual evening follows the curve of beale.ts, a feast fills it. */
export function onBeale(ms: number, l: L = DEFAULT_LEVERS): number {
  const c = street(ms, l)
  return (2900 * Math.min(c, 1) + 9100 * smoothstep(FEAST_FROM, 1, c)) * (0.55 + 0.45 * curve(COMFORT, felt(ms, l))) ** 0.5 * (1 - 0.7 * l.outage)
}

/** Whether the National Civil Rights Museum at the Lorraine Motel has visitors: nine to five, not on Tuesdays. */
export function museumOpen(ms: number): boolean {
  const { day, hour } = roadClock(ms)
  return hour >= 9.2 && hour < 17 && day.weekday !== 2 && day.holiday !== 'thanksgiving' && day.holiday !== 'christmas' && day.holiday !== 'christmasEve'
}

/** The rink on the field of AutoZone Park, 17 December 2026 to 3 January 2027, half past four to ten. */
export function rinkOpen(ms: number): boolean {
  const { day, hour } = roadClock(ms)
  const md = day.month * 100 + day.date
  return ((day.year === 2026 && md >= 1217) || (day.year === 2027 && md <= 103)) && day.holiday !== 'christmas' && hour >= 16.5 && hour < 22
}

/** People in the open in a part of the city. */
export function people(area: AreaId, ms: number, l: L = DEFAULT_LEVERS): number {
  const { day, hour } = roadClock(ms)
  const free = day.weekday === 0 || day.weekday === 6 || (day.holiday !== null && SHUT_DAYS.has(day.holiday))
  const { leisure, errand } = outdoors(ms, l)
  const home = homeDay(day) * (day.holiday === 'christmasEve' && hour > 15 ? 0.5 : 1)
  switch (area) {
    case 'beale':
      return onBeale(ms, l)
    case 'arena':
      return onFoot(throngs(area, ms, l)) + 25 * curve(DINNER, hour) * errand
    case 'main':
      return home * (free ? curve(MAIN_FREE, hour) * (0.35 * errand + 0.65 * leisure) : curve(MAIN_WORK, hour) * (0.75 * errand + 0.25 * leisure)) + (rinkOpen(ms) ? 70 : 0) + onFoot(throngs(area, ms, l))
    case 'southmain': {
      // Trolley Night: the last Friday of the month
      const party = day.weekday === 5 && day.date > 24 && hour > 17 && hour < 22.5 ? 1.5 : 1
      return home * party * (free || day.weekday === 5 ? curve(SOUTH_FREE, hour) : curve(SOUTH_WORK, hour)) * (0.45 * errand + 0.55 * leisure)
    }
    case 'river': {
      const sun = sunOf(day)
      const h = (ms - sun.rise) / 3600000
      const up = altitude(ms)
      const day_ = smoothstep(-4, 6, up)
      const weekend = free ? 1 : 0.32
      const runners = 42 * bump(h, -0.7, 0.1, 1.2, 2.6) + 30 * bump(hour, 16.6, 17.4, 18.6, 19.8)
      const watchers = ms > sun.set - 3 * 3600000 ? 270 * bump(-up, -11, -3, 2.5, 7) * (free || day.weekday === 5 ? 1 : 0.6) : 0
      return (runners * (0.4 + 0.6 * leisure) + (90 * day_ + 520 * weekend * season(day) * bump(hour, 10.5, 14.5, 17, 19.5) * day_ + watchers) * leisure * (0.45 + 0.55 * season(day))) * (0.35 + 0.65 * home) + 10 * errand
    }
    case 'bridge': {
      if (hour < 6.1 || hour >= 21.8) return 0
      const up = altitude(ms)
      return leisure * (free ? 1 : 0.55) * (0.5 + 0.5 * season(day)) * (118 * smoothstep(-8, 4, up) * bump(hour, 6, 9.5, 18, 21.5) + (ms > sunOf(day).set - 3 * 3600000 ? 60 * bump(-up, -11, -3, 3, 9) : 0) + 14)
    }
    case 'mudisland':
      return leisure * home * smoothstep(-3, 8, altitude(ms)) * (free ? 120 : 55) * season(day) * bump(hour, 7, 11, 17.5, 20)
    case 'north':
      return home * errand * curve(CAMPUS, hour) * (free ? 0.42 : 1)
    case 'medical':
      return errand * (0.6 + 0.4 * home) * curve(WARDS, hour) * (free ? 0.4 : 1)
    case 'overton': {
      const md = day.month * 100 + day.date
      const shell = ((md >= 509 && md <= 627) || (md >= 904 && md <= 1011)) && day.weekday >= 4 ? 260 * (bump(hour, 18, 18.9, 19.4, 20) + bump(hour, 21.6, 21.95, 22.2, 22.8)) : 0
      return leisure * (home * smoothstep(-3, 8, altitude(ms)) * (free ? 350 : 130) * season(day) * bump(hour, 6.5, 13, 17, 20) + shell + 6)
    }
    case 'square':
      return home * busyNight(evening(ms).day) * curve(DINNER, hour) * 240 * (0.4 * errand + 0.6 * leisure)
    case 'cooper':
      return home * busyNight(evening(ms).day) * curve(DINNER, hour) * 260 * (0.4 * errand + 0.6 * leisure)
    case 'crosstown':
      return home * errand * (free ? 70 : 120) * curve([[5, 0.05], [8, 0.7], [12.3, 1], [15, 0.6], [17.5, 0.9], [20.5, 0.6], [23, 0.08], [24, 0.04]], hour)
    case 'stax':
      return home * errand * (day.weekday === 1 ? 6 : 22) * curve([[8.5, 0.1], [10, 0.7], [13, 1], [16.5, 0.7], [18, 0.1]], hour)
    case 'graceland': {
      if (day.holiday === 'christmas' || day.holiday === 'thanksgiving') return 4
      const summer = 0.55 + 0.45 * bump(day.month + day.date / 31, 4.5, 6, 8.6, 9.5)
      return errand * 150 * summer * curve(VISITORS, hour) + 3
    }
  }
}

/** Twice the square of how far around its door a crowd spreads, 130 metres, as for the hearts below. */
const THRONG = 2 * 130 * 130 + 2500
/** People that one would count within fifty metres of a place: for the murmur of the street, or for how empty it feels. */
export function density(place: readonly [east: number, north: number], ms: number, l: L = DEFAULT_LEVERS): number {
  let sum = 0
  for (const id of AREA_IDS) {
    const a = AREAS[id]
    if (Math.hypot(place[0] - a.east, place[1] - a.north) > a.radius + 500) continue
    let near = 0
    for (const [e, n, spread, share] of a.hearts) {
      const w = 2 * spread * spread + 2500
      near += share * (2500 / w) * Math.exp(-((place[0] - e) ** 2 + (place[1] - n) ** 2) / w)
    }
    const crowds = throngs(id, ms, l)
    if (near > 1e-4) sum += near * (people(id, ms, l) - onFoot(crowds))
    for (const t of crowds) sum += (t.coming + t.leaving) * (2500 / THRONG) * Math.exp(-((place[0] - t.east) ** 2 + (place[1] - t.north) ** 2) / THRONG)
  }
  return sum
}

/** Places on foot from which the crowd looks best: east, north, and the way to look in degrees from north. Nobody else stands there. */
export const STANDING: readonly { id: string; name: string; at: readonly [east: number, north: number]; look: number; best: string }[] = [
  { id: 'beale-west', name: 'Beale at Second', at: [607, -561], look: 108, best: 'Friday and Saturday from nine to two' },
  { id: 'beale-club', name: 'Outside the clubs', at: [652, -578], look: 100, best: 'Friday and Saturday from nine to two' },
  { id: 'handy-park', name: 'Handy Park', at: [783.6, -603.5], look: 8, best: 'when a band plays' },
  { id: 'forum', name: 'Outside FedExForum', at: [760, -660], look: 60, best: 'the half hour after a game' },
  { id: 'bluff-sunset', name: 'Tom Lee Park', at: [-240, -860], look: 285, best: 'the half hour before sunset' },
  { id: 'crossing', name: 'Big River Crossing', at: [-1262, -1927], look: 42, best: 'six in the morning to ten at night' },
]

// ---- the channel ----------------------------------------------------------------------------------------------------------

/** Share of the walkers whose errand is the evening: how alive the city feels, 0 to about 1. */
export function pulse(ms: number, l: L = DEFAULT_LEVERS): number {
  const a = arenaWalkers(ms, l)
  const beale = Math.min(1, street(ms, l)) * (1 - 0.7 * l.outage)
  const rest = people('main', ms, l) + people('southmain', ms, l) + people('river', ms, l) + people('cooper', ms, l) + people('square', ms, l)
  return clamp(0.86 * beale + (0.13 * (a.coming + a.leaving)) / 3000 + 0.16 * clamp(rest / 1500), 0, 1.05)
}

const n = (v: number, step = 1): string => (Math.round(v / step) * step).toLocaleString('en-US')
const about = (v: number): string => (v >= 1000 ? n(v, 100) : v >= 100 ? n(v, 10) : n(v))
const VIEWS: Record<'beale' | 'midnight' | 'arena' | 'ballpark' | 'bluff' | 'crossing', ViewSpec> = {
  beale: { from: [604, -559, 26], to: [720, -598, 19], fov: 52 },
  midnight: { from: [690, -592, 30], to: [599, -561, 29], fov: 50 },
  arena: { from: [650, -560, 46], to: [800, -690, 18], fov: 48 },
  ballpark: { from: [800, -300, 36], to: [856, -248, 19], fov: 52 },
  bluff: { from: [-205, -840, 27], to: [-470, -1010, 12], fov: 48 },
  crossing: { from: [-1120, -1960, 47], to: [-1500, -1755, 36], fov: 46 },
}

function readings(ms: number, l: L): Reading[] {
  const beale = onBeale(ms, l)
  const out: Reading[] = [{ label: 'On Beale Street', value: `${about(beale)} people`, basis: 'simulated', note: 'People in the open between Second and Fourth. A drawn curve that fits the 5 million visits counted in 2023.' }]
  for (const t of [...throngs('arena', ms, l), ...throngs('main', ms, l)]) {
    const many = t.coming + t.leaving
    if (many < 60 || t.to === 'peabody') continue
    const where = t.to === 'forum' ? 'arena' : 'ballpark'
    out.push({ label: t.leaving > t.coming ? `Walking home from the ${where}` : `Walking to the ${where}`, value: `${about(many)} people`, basis: 'simulated', note: t.to === 'forum' ? 'On foot around FedExForum, from its 17,794 seats and the hour of the game.' : 'On foot around AutoZone Park, from the 2,927 people of an average game in 2025.' })
  }
  const downtown = people('main', ms, l) + people('southmain', ms, l) - onFoot(throngs('main', ms, l))
  out.push({ label: 'Main Street and South Main', value: `${about(downtown)} people`, basis: 'simulated', note: 'People on the sidewalks at this minute, drawn from the kind of day it is.' })
  const river = people('river', ms, l) + people('bridge', ms, l) + people('mudisland', ms, l)
  if (out.length < 4) out.push({ label: 'By the river', value: `${about(river)} people`, basis: 'simulated', note: 'Tom Lee Park, the bluff, Mud Island and Big River Crossing.' })
  return out
}

function happenings(from: number, to: number, l: L): Happening[] {
  const out: Happening[] = []
  const first = roadClock(from).day.index
  const last = roadClock(to).day.index
  for (let index = first - 1; index <= last; index++) {
    const d = roadDay(index)
    const day = `${d.year}-${d.month}-${d.date}`
    const add = (key: string, ms: number, lasts: number, h: Omit<Happening, 'id' | 'ms' | 'channel' | 'basis' | 'until'>): void => {
      if (ms >= from && ms < to) out.push({ ...h, id: `rhythm-${key}-${day}`, channel: 'rhythm', basis: 'simulated', ms, until: ms + lasts * 3600000 })
    }
    const party = l.event === 'newyear' || (d.month === 12 && d.date === 31)
    const quiet = d.holiday === 'christmasEve' || d.holiday === 'christmas'
    const weekend = d.weekday === 5 || d.weekday === 6
    const game = tipOff({ year: d.year, month: d.month, day: d.date }, l.event)
    if (game !== null) {
      add('tipoff', roadMoment(index, game), 0.3, { title: 'Tip-off at FedExForum', detail: 'Up to 17,794 people are in their seats. The sidewalks around the arena are empty for two and a half hours.', view: VIEWS.arena })
      add('letout', roadMoment(index, game + ARENA.game), 0.75, { title: 'Grizzlies let out', detail: `About ${n(ARENA.people, 1000)} people leave FedExForum within the hour, and some of them turn to Beale Street.`, view: VIEWS.arena })
    }
    const pitch = firstPitch(d)
    if (pitch !== null && WASHED[l.weather] > 0.5) add('pitch', roadMoment(index, pitch), 0.3, { title: 'First pitch at AutoZone Park', detail: 'The Redbirds play at home. An average game of 2025 had 2,927 people in its stands, and most of them walk in from the garages around.', view: VIEWS.ballpark })
    if (party) {
      add('filling', roadMoment(index, 21), 2.9, { title: 'Beale Street fills for the new year', detail: `About ${n(onBeale(roadMoment(index, 23.6), l), 1000)} people stand between Second and Fourth by midnight. In 2014 the organisers counted 15,000.`, view: VIEWS.beale })
      add('midnight', roadMoment(index + 1, 0), 0.4, { title: 'Midnight on Beale Street', detail: 'The crowd faces the stage at Second Street as the year turns.', view: VIEWS.midnight })
    } else if (!quiet) {
      if (weekend) add('full', roadMoment(index, 22.5), 2.5, { title: 'Beale Street at its fullest', detail: `About ${n(onBeale(roadMoment(index, 23.5), l), 100)} people are out between Second and Fourth. The street has been closed to cars since eight.`, view: VIEWS.beale })
      if (weekend) add('last', roadMoment(index + 1, 3), 1, { title: 'Last hours on Beale Street', detail: 'Most of Tennessee stops serving at three. The bars of this street may pour until five.', view: VIEWS.beale })
    }
    const sun = sunOf(d)
    const watchers = people('river', sun.set - 600000, l)
    if (watchers > 40) add('sunset', sun.set - 1500000, 0.6, { title: 'Sunset on the bluff', detail: `About ${about(watchers)} people are in Tom Lee Park and along the bluff to see the sun go down over Arkansas.`, view: VIEWS.bluff })
    if (people('bridge', roadMoment(index, 11), l) > 30 && (d.weekday === 0 || d.weekday === 6)) add('crossing', roadMoment(index, 10), 3, { title: 'Out for a walk to Arkansas', detail: 'Big River Crossing is open from six to ten. It is almost a mile over the water, beside the trains.', view: VIEWS.crossing })
  }
  return out.sort((a, b) => a.ms - b.ms)
}

export function rhythmChannel(city: City): Channel {
  return {
    id: 'rhythm',
    name: 'Rhythm',
    color: '#E05C8A',
    unit: 'people out on a festival night',
    activity: (ms) => pulse(ms, city.levers),
    readings: (ms) => readings(ms, city.levers),
    happenings: (from, to) => happenings(from, to, city.levers),
  }
}

/** Whether people may use the roadway of Beale Street: closed to cars, with a quarter of an hour to clear it at the end. */
export function streetIsTheirs(ms: number, l: L = DEFAULT_LEVERS): boolean {
  return shut('beale', ms, l) && shut('beale', ms + 900000, l) && shut('beale', ms - 180000, l)
}
