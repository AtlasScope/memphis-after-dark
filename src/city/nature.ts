/**
 * What lives over and beside the Mississippi at Memphis: who is about in which month, at which hour and in which weather,
 * when flocks cross the city, when fireflies flash and when mist lies on the river.
 *
 * The months come from bird counts: 540,000 records of the eBird Observation Dataset (Cornell Lab of Ornithology, on
 * GBIF.org, CC BY 4.0) within thirty kilometers of downtown from 2005 to 2026, each kind as a share of all birds seen in
 * that month. How large flocks get comes from counts beside the river. Which flock flies when, and where, is made up here
 * from the date. Everything is a pure function of time and levers; world/Birds.ts draws it and the ear may read it too.
 */
import { clamp, curve, lerp, smoothstep } from '../core/math'
import { hash01, hash32 } from '../core/random'
import { fromLocal, localParts } from '../core/time'
import { sunPosition } from '../geo/astronomy'
import { ORIGIN } from '../geo/projection'
import { humidity } from './colossus'
import { openingMoment, sunCrossing } from './evening'
import { DEFAULT_LEVERS, type Levers } from './levers'
import type { Source } from './places'
import { temperatureC } from './power'
import type { Basis } from './types'

export type Species =
  | 'gull'
  | 'cormorant'
  | 'pelican'
  | 'snowGoose'
  | 'canadaGoose'
  | 'crane'
  | 'heron'
  | 'egret'
  | 'eagle'
  | 'vulture'
  | 'kite'
  | 'peregrine'
  | 'tern'
  | 'swift'
  | 'martin'
  | 'nighthawk'
  | 'pigeon'
  | 'crow'
  | 'starling'
  | 'bat'
  | 'carp'

export interface Creature {
  /** As one says it of several, and of one. */
  name: string
  one: string
  /** How often it is met month by month, against its best month. */
  year: readonly number[]
  /** One true sentence or two for the pointer. */
  text: string
  basis: Basis
}

const always = [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
/** Where the numbers in the texts come from. */
export const SOURCE: Source = { name: 'eBird Observation Dataset, Cornell Lab of Ornithology, via GBIF.org (CC BY 4.0)', url: 'https://www.gbif.org/dataset/4fa7b334-ce0d-4e88-aaae-2e0c138d049e' }

export const CREATURES: Readonly<Record<Species, Creature>> = {
  gull: {
    name: 'Ring-billed gulls',
    one: 'Ring-billed gull',
    year: [0.98, 0.7, 0.32, 0.04, 0.01, 0, 0.01, 0.03, 0.1, 0.17, 0.87, 1],
    text: 'They come from the north in November and follow the tows, whose propellers turn up small fish. On December 7, 2008, 550 were counted from Mud Island.',
    basis: 'simulated',
  },
  cormorant: {
    name: 'Double-crested cormorants',
    one: 'Double-crested cormorant',
    year: [0.41, 0.4, 0.84, 0.51, 0.24, 0.33, 0.45, 0.87, 1, 0.9, 0.85, 0.48],
    text: 'In fall they pass low over the river in long lines. In the first hours of November 8, 2024, 1,045 of them flew by Mud Island.',
    basis: 'simulated',
  },
  pelican: {
    name: 'American white pelicans',
    one: 'American white pelican',
    year: [0.3, 0.3, 0.62, 0.14, 0.08, 0.05, 0.03, 0.08, 0.34, 1, 0.9, 0.4],
    text: 'Nine feet from wing tip to wing tip. They circle upward in warm air and glide on to the south. On October 7, 2005, 4,892 were counted over Mud Island in one day.',
    basis: 'simulated',
  },
  snowGoose: {
    name: 'Snow geese',
    one: 'Snow goose',
    year: [0.84, 0.5, 0.12, 0, 0, 0, 0, 0, 0.01, 0.07, 0.45, 1],
    text: 'They winter in the fields of Arkansas and cross the river at dawn, at dusk and by moonlight. On the morning of December 18, 2022, 5,505 passed south of downtown.',
    basis: 'simulated',
  },
  canadaGoose: {
    name: 'Canada geese',
    one: 'Canada goose',
    year: [0.87, 0.81, 1, 0.71, 0.63, 0.6, 0.81, 0.83, 0.64, 0.59, 0.69, 0.75],
    text: 'They stay all year and fly low, from one pond or lawn to the next.',
    basis: 'simulated',
  },
  crane: {
    name: 'Sandhill cranes',
    one: 'Sandhill crane',
    year: [0.6, 0.35, 0.05, 0, 0, 0, 0, 0, 0, 0.05, 0.45, 1],
    text: 'Rare, high up, and heard before they are seen. On December 30, 2025, at 8:26 in the morning, 45 of them flew over downtown.',
    basis: 'simulated',
  },
  heron: {
    name: 'Great blue herons',
    one: 'Great blue heron',
    year: [0.89, 0.58, 0.69, 0.52, 0.49, 0.7, 0.72, 0.98, 0.92, 0.84, 1, 0.98],
    text: 'It stands at the edge of the water as still as a post until a fish comes within reach. They fish here all year.',
    basis: 'simulated',
  },
  egret: {
    name: 'Great egrets',
    one: 'Great egret',
    year: [0.03, 0.01, 0.11, 0.28, 0.32, 0.51, 0.76, 1, 0.93, 0.49, 0.19, 0.13],
    text: 'Most come in late summer, when the river falls and leaves fish in its pools. On July 27, 2019, 200 stood in the bottoms across the river.',
    basis: 'simulated',
  },
  eagle: {
    name: 'Bald eagles',
    one: 'Bald eagle',
    year: [0.93, 0.7, 0.76, 0.43, 0.26, 0.17, 0.15, 0.2, 0.35, 0.6, 1, 0.93],
    text: 'A few hunt over the river all winter. On the morning of October 9, 2025, nine were counted from Mud Island.',
    basis: 'simulated',
  },
  vulture: {
    name: 'Turkey vultures',
    one: 'Turkey vulture',
    year: [0.7, 0.65, 0.95, 0.72, 0.6, 0.77, 0.66, 0.88, 0.94, 1, 0.93, 0.73],
    text: 'They hold their wings in a shallow V, rock from side to side and find their food by smell.',
    basis: 'simulated',
  },
  kite: {
    name: 'Mississippi kites',
    one: 'Mississippi kite',
    year: [0, 0, 0, 0.06, 0.56, 0.64, 0.97, 1, 0.19, 0, 0, 0],
    text: 'They come from South America in May, nest in the old trees of Midtown and pick cicadas and dragonflies out of the air.',
    basis: 'simulated',
  },
  peregrine: {
    name: 'Peregrine falcons',
    one: 'Peregrine falcon',
    year: [0.3, 0.2, 0.3, 0.4, 0.45, 0.05, 0.2, 0.9, 1, 1, 0.7, 0.4],
    text: 'To a falcon the towers are cliffs, and the pigeons between them are why it came.',
    basis: 'simulated',
  },
  tern: {
    name: 'Least terns',
    one: 'Least tern',
    year: [0, 0, 0, 0.01, 0.3, 0.67, 1, 0.9, 0.14, 0, 0, 0],
    text: 'It weighs less than two ounces, nests on the bare sandbars of the Mississippi and dives for small fish beside them. In July 2011, 140 were counted at one bar upriver.',
    basis: 'simulated',
  },
  swift: {
    name: 'Chimney swifts',
    one: 'Chimney swift',
    year: [0, 0, 0.05, 0.62, 0.89, 1, 0.88, 0.64, 0.79, 0.34, 0, 0],
    text: 'They live on the wing and cannot perch, only cling. At dusk they circle and drop into a chimney for the night. A hundred were seen here on September 29, 2017.',
    basis: 'simulated',
  },
  martin: {
    name: 'Purple martins',
    one: 'Purple martin',
    year: [0, 0.06, 0.69, 0.52, 0.53, 1, 0.91, 0.47, 0.07, 0, 0, 0],
    text: 'Dozens hunt over the riverfront on summer evenings. On July 19, 2016 it was about 20,000: they had chosen downtown to sleep in.',
    basis: 'simulated',
  },
  nighthawk: {
    name: 'Common nighthawks',
    one: 'Common nighthawk',
    year: [0, 0, 0, 0.07, 0.74, 1, 0.91, 0.91, 0.45, 0.04, 0, 0],
    text: 'Not a hawk at all. It nests on flat gravel roofs and hunts moths in the light above ballparks and bridges.',
    basis: 'simulated',
  },
  pigeon: {
    name: 'Rock pigeons',
    one: 'Rock pigeon',
    year: always,
    text: 'Their forebears lived on sea cliffs, and a bridge pier or a cornice will do just as well.',
    basis: 'simulated',
  },
  crow: {
    name: 'American crows',
    one: 'American crow',
    year: [0.96, 1, 0.98, 0.72, 0.65, 0.73, 0.66, 0.55, 0.87, 0.96, 0.91, 0.96],
    text: 'On winter afternoons they drift toward the trees where they will sleep, a few at a time and never in a hurry.',
    basis: 'simulated',
  },
  starling: {
    name: 'European starlings',
    one: 'European starling',
    year: [1, 0.9, 0.3, 0.1, 0.1, 0.2, 0.3, 0.5, 0.6, 0.6, 0.9, 1],
    text: 'Before they settle for the night they fly as one body. On January 15, 2019, at 5:19 in the evening, a thousand gathered over the Medical District; on November 8, 2025, it was 5,000 in North Memphis.',
    basis: 'simulated',
  },
  bat: {
    name: 'Bats',
    one: 'Bat',
    year: [0, 0, 0.05, 0.6, 1, 1, 1, 1, 0.8, 0.2, 0, 0],
    text: 'No large colony is known in Memphis, only a few bats around the lamps of the parks.',
    basis: 'simulated',
  },
  carp: {
    name: 'Silver carp',
    one: 'Silver carp',
    year: [0, 0, 0.1, 0.4, 0.9, 1, 1, 1, 0.8, 0.4, 0.05, 0],
    text: 'An invader from Asia. The sound of an engine makes it jump, up to ten feet high.',
    basis: 'simulated',
  },
}

const HOUR = 3600000
const DAY = 24 * HOUR

/** How often a kind is met on a date, against its best month. */
export function season(species: Species, ms: number): number {
  const p = localParts(ms)
  const m = p.month - 1 + (p.day - 15.5) / 30.4
  const a = Math.floor(m)
  const { year } = CREATURES[species]
  return lerp(year[(a + 12) % 12]!, year[(a + 13) % 12]!, m - a)
}

const altitude = (ms: number): number => sunPosition(ms, ORIGIN.lat, ORIGIN.lon).altitude

/** Who sits out the weather: the share that still flies. Whoever needs rising warm air needs sun on the ground. */
const FLIES: Record<Levers['weather'], readonly [usual: number, soaring: number]> = {
  clear: [1, 1],
  fair: [1, 1],
  overcast: [1, 0.35],
  rain: [0.35, 0],
  storm: [0, 0],
  fog: [0.4, 0],
  snow: [0.5, 0],
}
export const fliesIn = (levers: Readonly<Levers>, soaring = false): number => FLIES[levers.weather][soaring ? 1 : 0]

/** How a group holds together: V and slanting lines, one behind the other, loosely, circling a place, as one dense body, or each for itself. */
export type Shape = 'vee' | 'chain' | 'loose' | 'swirl' | 'body' | 'hunt'

/**
 * The way a group takes. It flies straight to a point, may circle there for a while, carried along by the wind, and flies
 * straight on. Those that stay in one place have no speed.
 */
export interface Way {
  /** Scene time at the point, and the point itself: east, north, height. */
  ms: number
  e: number
  n: number
  up: number
  /** Direction of flight before the point, radians clockwise from north; meters a second. */
  heading: number
  speed: number
  /** Circle: radius in meters (0 flies straight through), how often round, 1 to the right or -1 to the left. */
  radius: number
  turns: number
  hand: number
  /** Meters gained a second while circling, and lost a second before and after. */
  climb: number
  sink: number
  /** What carries the circle along, meters a second. */
  driftE: number
  driftN: number
}

export interface Flock {
  /** Stable: the same date always gives the same flocks. */
  id: string
  species: Species
  count: number
  shape: Shape
  way: Way
  /** Meters from one bird to the next along and across the flight, or the width and the height of the crowd. */
  gap: readonly [number, number]
  seed: number
  /** Scene time in which it exists. Before and after it is too far away to be seen, or has settled. */
  from: number
  until: number
  basis: Basis
}

export interface Spot3 {
  e: number
  n: number
  up: number
  /** Direction of flight, radians clockwise from north. */
  heading: number
}

/** Where the leader of a group is at a moment. The same sums are done for every bird in bird.fly.glsl. */
export function alongWay(w: Way, ms: number, out: Spot3 = { e: 0, n: 0, up: 0, heading: 0 }): Spot3 {
  const t = (ms - w.ms) / 1000
  const round = w.radius > 0 && w.speed > 0 ? (w.turns * 2 * Math.PI * w.radius) / w.speed : 0
  const s = Math.sin(w.heading)
  const c = Math.cos(w.heading)
  if (t <= 0 || !w.speed) {
    out.e = w.e + s * w.speed * t
    out.n = w.n + c * w.speed * t
    out.up = w.up + w.sink * Math.min(-t, 240)
    out.heading = w.heading
    return out
  }
  const k = Math.min(t, round)
  const turned = round ? (w.hand * w.speed * k) / w.radius : 0
  // The middle of the circle lies to the side to which it turns
  const h = w.heading + turned
  out.e = w.e + w.driftE * k + w.hand * w.radius * (c - Math.cos(h))
  out.n = w.n + w.driftN * k - w.hand * w.radius * (s - Math.sin(h))
  out.up = w.up + w.climb * k
  out.heading = h
  if (t > round) {
    out.e += Math.sin(h) * w.speed * (t - round)
    out.n += Math.cos(h) * w.speed * (t - round)
    out.up = Math.max(out.up - w.sink * (t - round), w.up * 0.6)
  }
  return out
}

/** Hours around sunrise, sunset or the blue moment a visit begins with. */
type When = readonly [anchor: 'sunrise' | 'sunset' | 'opening', from: number, to: number]

/** What a kind does on a day in its best month. */
interface Habit {
  species: Species
  /** How many groups in that window, and how many birds: usually, and rarely. */
  groups: number
  size: readonly [few: number, usual: number, many: number]
  when: When
  up: readonly [number, number]
  /** Degrees clockwise from north, and how far off it; spring migrants fly the other way. */
  heading: readonly [number, number]
  turnsInSpring?: boolean
  /** Where they pass (east, north, how far off). */
  through: readonly (readonly [number, number, number])[]
  shape: Shape
  gap: readonly [number, number]
  speed: number
  /** Circles in rising air: radius, minutes, meters a second. */
  soars?: readonly [radius: number, minutes: number, climb: number]
  /** For those that stay in one place: for how many minutes. */
  stays?: number
  /** How far away they are first and last seen, meters. */
  reach: number
  /** Only between these months, both included. */
  months?: readonly [number, number]
  /** Comes every evening of the months in which the kind is at least this common, instead of now and then. */
  sure?: number
}

const RIVER: Habit['through'] = [
  [-200, 1200, 500],
  [-700, -800, 500],
  [150, 2400, 400],
]
const HABITS: readonly Habit[] = [
  { species: 'snowGoose', groups: 4.6, size: [22, 64, 170], when: ['sunrise', -0.7, 1.4], up: [170, 380], heading: [150, 24], through: [[-600, 1200, 1500], [200, -700, 1100], [-2200, -1500, 900]], shape: 'vee', gap: [2.1, 1.5], speed: 18, reach: 9000 },
  { species: 'snowGoose', groups: 4.6, size: [26, 72, 180], when: ['sunset', -0.45, 1.5], up: [170, 360], heading: [322, 20], through: [[-300, 1500, 900], [300, -300, 900], [-1700, 800, 900]], shape: 'vee', gap: [2.1, 1.5], speed: 18, reach: 9000 },
  { species: 'snowGoose', groups: 1.6, size: [30, 60, 120], when: ['sunset', 3, 11], up: [260, 480], heading: [186, 14], turnsInSpring: true, through: [[-100, 200, 900], [500, -400, 700]], shape: 'vee', gap: [2.2, 1.6], speed: 19, reach: 9000 },
  { species: 'canadaGoose', groups: 4, size: [5, 11, 26], when: ['sunrise', 0, 3], up: [58, 115], heading: [90, 70], through: [[200, 1900, 600], [-100, -1300, 500], [6300, 500, 900]], shape: 'vee', gap: [2, 1.5], speed: 16, reach: 5000 },
  { species: 'canadaGoose', groups: 4, size: [5, 11, 26], when: ['sunset', -2.6, 0.3], up: [58, 115], heading: [270, 80], through: [[200, 1900, 600], [-100, -1300, 500], [6300, 500, 900]], shape: 'vee', gap: [2, 1.5], speed: 16, reach: 5000 },
  { species: 'crane', groups: 0.35, size: [9, 24, 45], when: ['sunrise', 0.8, 3.5], up: [300, 520], heading: [172, 14], through: [[500, -200, 700], [-300, 700, 700]], shape: 'vee', gap: [2.7, 2], speed: 16, reach: 9000 },
  { species: 'pelican', groups: 7, size: [14, 46, 150], when: ['sunrise', 1.8, 9.8], up: [150, 260], heading: [190, 22], turnsInSpring: true, through: [[-760, -1350, 380], [-150, 1700, 450], [-420, 300, 380], [-900, -1500, 300]], shape: 'chain', gap: [2.6, 1.2], speed: 12.5, soars: [58, 7, 1.15], reach: 9000 },
  { species: 'pelican', groups: 1.6, size: [6, 11, 22], when: ['sunrise', 1, 10], up: [8, 14], heading: [196, 5], through: [[-330, 600, 120], [-620, -700, 120]], shape: 'chain', gap: [3.2, 0.5], speed: 12, reach: 4500 },
  { species: 'cormorant', groups: 5, size: [12, 38, 130], when: ['sunrise', -0.4, 2], up: [6, 20], heading: [196, 8], turnsInSpring: true, through: RIVER, shape: 'vee', gap: [1.9, 0.9], speed: 17, reach: 7000 },
  { species: 'cormorant', groups: 2.6, size: [6, 16, 60], when: ['sunset', -3, 0.1], up: [6, 20], heading: [16, 8], through: RIVER, shape: 'vee', gap: [1.9, 0.9], speed: 17, reach: 7000 },
  { species: 'gull', groups: 7, size: [9, 22, 60], when: ['sunset', -1, 0.55], up: [9, 17], heading: [18, 8], through: RIVER, shape: 'loose', gap: [38, 4.5], speed: 10.5, reach: 4500 },
  { species: 'gull', groups: 5, size: [8, 18, 50], when: ['sunrise', -0.4, 1.2], up: [9, 17], heading: [200, 8], through: RIVER, shape: 'loose', gap: [38, 4.5], speed: 10.5, reach: 4500 },
  { species: 'gull', groups: 5, size: [6, 14, 40], when: ['sunrise', 1.5, 9], up: [50, 120], heading: [180, 180], through: RIVER, shape: 'swirl', gap: [52, 26], speed: 9.5, soars: [40, 6, 0.3], reach: 3500 },
  { species: 'crow', groups: 9, size: [4, 9, 20], when: ['sunset', -1.1, 0.25], up: [46, 90], heading: [66, 16], through: [[-500, 1500, 400], [1500, -2100, 700], [3500, 500, 1800]], shape: 'loose', gap: [90, 12], speed: 10, reach: 3500, months: [10, 3] },
  { species: 'eagle', groups: 5, size: [1, 1, 2], when: ['sunrise', 1.6, 9], up: [70, 170], heading: [200, 60], through: [[-1300, 1700, 500], [-1500, -500, 500], [-900, 3000, 600]], shape: 'loose', gap: [120, 30], speed: 11, soars: [48, 6, 0.55], reach: 4200 },
  { species: 'vulture', groups: 8, size: [2, 4, 9], when: ['sunrise', 2.6, 9.4], up: [80, 200], heading: [180, 180], through: [[-1900, -900, 800], [-900, -3300, 900], [2600, 4300, 1200], [6300, 300, 900]], shape: 'swirl', gap: [85, 70], speed: 11, soars: [44, 8, 0.45], reach: 4200 },
  { species: 'kite', groups: 8, size: [1, 2, 6], when: ['sunrise', 3.2, 12.6], up: [60, 150], heading: [180, 180], through: [[6300, 200, 700], [300, -1300, 500], [4300, -900, 900]], shape: 'swirl', gap: [60, 40], speed: 9, soars: [32, 9, 0.3], reach: 3000 },
  { species: 'peregrine', groups: 2, size: [1, 1, 2], when: ['sunrise', 0.6, 10], up: [150, 185], heading: [180, 180], through: [[720, 250, 180], [820, -60, 160]], shape: 'loose', gap: [40, 14], speed: 13, soars: [46, 5, 0.5], reach: 3000 },
  { species: 'pigeon', groups: 26, size: [12, 24, 60], when: ['sunrise', 0.3, 9.6], up: [24, 44], heading: [12, 7], through: [[250, 120, 50], [230, -420, 50], [-90, 900, 120], [280, 700, 40]], shape: 'loose', gap: [15, 5], speed: 14, soars: [48, 1.6, 0.05], reach: 1100 },
  // A visit begins behind a tow below the M bridge at dusk, and somebody is on the way home then: geese high beyond the
  // arches in winter, cormorants low over the water in spring and fall, egrets in late summer
  { species: 'snowGoose', groups: 1, size: [44, 70, 110], when: ['opening', 0.0022, 0.0028], up: [111, 121], heading: [308, 3], through: [[-118, 680, 16]], shape: 'vee', gap: [2.1, 1.5], speed: 18, reach: 9000, sure: 0.3 },
  { species: 'cormorant', groups: 1, size: [15, 24, 44], when: ['opening', 0.0022, 0.0028], up: [13, 17], heading: [348, 5], through: [[-270, 760, 25]], shape: 'vee', gap: [1.9, 0.9], speed: 17, reach: 7000, sure: 0.5, months: [3, 10] },
  { species: 'egret', groups: 1, size: [5, 9, 16], when: ['opening', 0.0022, 0.0036], up: [36, 48], heading: [286, 6], through: [[-330, 690, 30]], shape: 'loose', gap: [11, 3], speed: 10, reach: 4500, sure: 0.5 },
  { species: 'egret', groups: 4, size: [2, 5, 14], when: ['sunset', -1.2, 0.3], up: [30, 60], heading: [262, 24], through: [[-500, -300, 500], [-900, 1700, 500]], shape: 'loose', gap: [11, 3], speed: 10, reach: 4500 },
  { species: 'heron', groups: 3, size: [1, 1, 2], when: ['sunrise', 0, 12], up: [16, 34], heading: [190, 170], through: [[-500, 300, 500], [-1000, -1100, 400]], shape: 'loose', gap: [30, 6], speed: 10, reach: 3500 },
  // Those that sleep together, at places where they were counted
  { species: 'starling', groups: 1, size: [1100, 2200, 4500], when: ['sunset', -0.05, 0.12], up: [74, 96], heading: [90, 0], through: [[3179, -75, 60]], shape: 'body', gap: [34, 18], speed: 0, stays: 42, reach: 0, months: [11, 2] },
  { species: 'swift', groups: 1, size: [60, 110, 260], when: ['sunset', 0.12, 0.2], up: [66, 74], heading: [0, 0], through: [[775, 297, 0], [1011, -222, 0], [1002, 499, 0]], shape: 'swirl', gap: [29, 24], speed: 0, stays: 52, reach: 0 },
  { species: 'martin', groups: 1, size: [40, 90, 200], when: ['sunset', 0.1, 0.25], up: [52, 66], heading: [0, 0], through: [[510, -466, 0], [200, -965, 0]], shape: 'body', gap: [48, 26], speed: 0, stays: 50, reach: 0, months: [6, 8] },
  // Hunters that stay over one part of town for a while
  { species: 'swift', groups: 9, size: [5, 9, 18], when: ['sunrise', 0.5, 13], up: [80, 130], heading: [0, 0], through: [[745, 95, 220], [600, -520, 220], [300, 1500, 300], [6200, 200, 500]], shape: 'hunt', gap: [95, 26], speed: 0, stays: 95, reach: 0 },
  { species: 'martin', groups: 5, size: [5, 10, 22], when: ['sunrise', 0.5, 12], up: [30, 60], heading: [0, 0], through: [[250, 1200, 200], [-250, -900, 200], [60, 60, 120]], shape: 'hunt', gap: [70, 18], speed: 0, stays: 100, reach: 0 },
  { species: 'tern', groups: 7, size: [4, 9, 24], when: ['sunrise', 0.4, 13], up: [9, 14], heading: [0, 0], through: [[-60, 1950, 160], [-1050, -1900, 200], [-420, 700, 160]], shape: 'hunt', gap: [70, 7], speed: 0, stays: 110, reach: 0, months: [5, 9] },
  { species: 'nighthawk', groups: 5, size: [2, 3, 6], when: ['sunset', -0.4, 2.4], up: [34, 58], heading: [0, 0], through: [[1003, -232, 30], [640, -560, 60], [-100, 760, 60]], shape: 'hunt', gap: [55, 14], speed: 0, stays: 80, reach: 0 },
  { species: 'bat', groups: 5, size: [1, 2, 3], when: ['sunset', 0.35, 3], up: [6.5, 8], heading: [0, 0], through: [[5965, 25, 40], [745, 95, 12], [-120, -760, 40], [6120, 260, 60]], shape: 'hunt', gap: [13, 2.6], speed: 0, stays: 85, reach: 0 },
]

/** Counts of single days that stand in the records, with their hour. How the birds flew is not in them. */
const RECORDED: readonly { species: Species; at: readonly [number, number, number, number, number]; e: number; n: number; up: number; heading: number; count: number; until?: number }[] = [
  { species: 'crane', at: [2025, 12, 30, 8, 26], e: 677, n: -327, up: 340, heading: 168, count: 45 },
  { species: 'crane', at: [2025, 12, 29, 8, 36], e: 677, n: -327, up: 380, heading: 174, count: 40 },
  { species: 'martin', at: [2016, 7, 19, 20, 32], e: 510, n: -466, up: 70, heading: 0, count: 20000, until: 32 },
]

/** Another number, another set of flocks for every day. */
const SALT = 119

const cached = new Map<number, readonly Flock[]>()

/** All groups of a calendar day, whatever the weather. */
export function flocksOfDay(ms: number): readonly Flock[] {
  const p = localParts(ms)
  const noon = fromLocal(p.year, p.month, p.day, 12)
  let list = cached.get(noon)
  if (list) return list
  const day = Math.round(noon / DAY)
  const sunrise = sunCrossing(noon, -0.83, true)
  const anchors = { sunrise, sunset: sunCrossing(noon, -0.83), opening: openingMoment(noon) }
  const out: Flock[] = []
  HABITS.forEach((h, i) => {
    const [first, last] = h.months ?? [1, 12]
    if (first <= last ? p.month < first || p.month > last : p.month < first && p.month > last) return
    const s = season(h.species, noon)
    const wanted = h.groups * s
    const tries = h.groups === 1 ? 1 : Math.ceil(h.groups * 1.5)
    for (let k = 0; k < tries; k++) {
      const seed = hash32((day * 64 + i) * 64 + k + SALT * 7919)
      const r = (n: number) => hash01(seed, n, 17)
      // Every group of the best month either comes or stays away; one place has one gathering
      if (h.sure ? s < h.sure : r(0) * tries > wanted * (h.stays && h.groups === 1 ? 3 : 1)) continue
      const [few, usual, many] = h.size
      const x = r(1)
      const count = Math.max(1, Math.round((x < 0.75 ? lerp(few, usual, x / 0.75) : lerp(usual, many, ((x - 0.75) / 0.25) ** 2)) * (many > 3 ? 0.45 + 0.55 * s : 1)))
      const [anchor, a, b] = h.when
      const t = anchors[anchor] + lerp(a, b, (k + r(2)) / tries) * HOUR
      const [e, n, off] = h.through[h.groups === 1 && h.stays ? day % h.through.length : Math.floor(r(3) * h.through.length)]!
      const spring = h.turnsInSpring && p.month >= 2 && p.month <= 6 ? 180 : 0
      const heading = ((h.heading[0] + spring + (r(4) * 2 - 1) * h.heading[1]) * Math.PI) / 180
      const [radius, minutes, climb] = h.soars ?? [0, 0, 0]
      const turns = radius ? (minutes * 60 * (0.7 + 0.6 * r(5)) * h.speed) / (2 * Math.PI * radius) : 0
      const way: Way = {
        ms: t,
        e: e + (r(6) * 2 - 1) * off,
        n: n + (r(7) * 2 - 1) * off,
        up: lerp(h.up[0], h.up[1], r(8)),
        heading,
        speed: h.speed * (0.94 + 0.12 * r(9)),
        radius: radius * (0.85 + 0.3 * r(10)),
        turns,
        hand: r(11) < 0.5 ? 1 : -1,
        climb: climb * (0.8 + 0.4 * r(12)),
        sink: radius ? 0.35 : 0,
        driftE: 0,
        driftN: 0,
      }
      const circling = way.speed && radius ? ((turns * 2 * Math.PI * way.radius) / way.speed) * 1000 : 0
      const away = way.speed ? (h.reach / way.speed) * 1000 : (h.stays! * 60000) / 2
      out.push({ id: `${h.species}-${day}-${i}-${k}`, species: h.species, count, shape: h.shape, way, gap: h.gap, seed: seed & 65535, from: t - away, until: t + circling + away, basis: 'simulated' })
    }
  })
  for (const x of RECORDED) {
    const t = fromLocal(...x.at)
    if (Math.abs(t - noon) > DAY / 2) continue
    const own = HABITS.find((h) => h.species === x.species)!
    // On that evening it was the whole flock that came, not the usual few
    if (x.until) out.splice(0, out.length, ...out.filter((f) => f.species !== x.species || f.way.speed || f.shape === 'hunt'))
    const away = x.until ? x.until * 60000 : (own.reach / own.speed) * 1000
    const way: Way = { ms: t, e: x.e, n: x.n, up: x.up, heading: (x.heading * Math.PI) / 180, speed: x.until ? 0 : own.speed, radius: 0, turns: 0, hand: 1, climb: 0, sink: 0, driftE: 0, driftN: 0 }
    out.push({ id: `${x.species}-${x.at.join('-')}`, species: x.species, count: x.count, shape: x.until ? 'body' : own.shape, way, gap: x.until ? [210, 60] : own.gap, seed: day & 65535, from: t - away, until: t + away, basis: 'reconstructed' })
  }
  if (cached.size > 8) cached.clear()
  cached.set(noon, (list = out))
  return list
}

/** Weather takes away some groups and leaves the others as they were. Rising air drifts with the wind. */
function inWeather(f: Flock, levers: Readonly<Levers>): boolean {
  return hash01(f.seed, 3, 91) < fliesIn(levers, f.way.radius > 0 && f.species !== 'pigeon' && f.species !== 'gull')
}

/** Every group in the air at a moment. */
export function flocksAt(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): Flock[] {
  const out: Flock[] = []
  // A flock that passes at dusk may still be in sight after midnight, so the neighboring days count as well
  for (const day of [ms - 2 * HOUR, ms + 2 * HOUR]) {
    for (const f of flocksOfDay(day)) if (ms >= f.from && ms < f.until && inWeather(f, levers) && !out.includes(f)) out.push(f)
  }
  if (!out.length || !levers.windSpeed) return out
  const a = (levers.windFrom * Math.PI) / 180
  return out.map((f) => (f.way.climb > 0 ? { ...f, way: { ...f.way, driftE: -Math.sin(a) * levers.windSpeed * 0.7, driftN: -Math.cos(a) * levers.windSpeed * 0.7 } } : f))
}

/** Flocks whose leader passes closest to a point between two moments: for the ear, and for whoever waits for them. */
export function passages(from: number, to: number, e = 0, n = 0, levers: Readonly<Levers> = DEFAULT_LEVERS): { flock: Flock; ms: number; distance: number }[] {
  const out: { flock: Flock; ms: number; distance: number }[] = []
  const seen = new Set<string>()
  for (let day = from - 2 * HOUR; day < to + DAY; day += DAY / 2)
    for (const f of flocksOfDay(day)) {
      if (seen.has(f.id) || !f.way.speed || !inWeather(f, levers)) continue
      seen.add(f.id)
      // Closest on the straight way in or out: good enough for a flock that is heard for half a minute
      const { way: w } = f
      const t = ((e - w.e) * Math.sin(w.heading) + (n - w.n) * Math.cos(w.heading)) / w.speed
      const ms = w.ms + clamp(t, (f.from - w.ms) / 1000, w.radius ? 0 : (f.until - w.ms) / 1000) * 1000
      if (ms < from || ms >= to) continue
      const p = alongWay(w, ms)
      out.push({ flock: f, ms, distance: Math.hypot(p.e - e, p.n - n, p.up) })
    }
  return out.sort((a, b) => a.ms - b.ms)
}

// Those that stay near something else: Birds.ts knows where the boats and the water's edge are

/** Gulls behind a large tow under way, at most. */
export const gullsBehind = (ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): number => 22 * season('gull', ms) * fliesIn(levers) * smoothstep(-6.5, -2, altitude(ms))

/** Herons and egrets on a kilometer of water's edge. They fish by day and in the half light. */
export function wadersPerKilometer(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): { heron: number; egret: number } {
  const awake = levers.weather === 'storm' ? 0 : smoothstep(-9, -3, altitude(ms))
  return { heron: 0.9 * season('heron', ms) * awake, egret: 1.5 * season('egret', ms) * awake }
}

/** Pigeons on the ground where people drop crumbs, 0 to 1: they go to roost at dusk. */
export const pigeonsDown = (ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): number => fliesIn(levers) * smoothstep(-4, 1, altitude(ms))

/** Carp that jump behind a boat with an engine, a minute. Cold water makes them slow. */
export const carpPerMinute = (ms: number): number => 9 * season('carp', ms)

/** Moths and beetles around a lamp, 0 to 1: warm nights from April to October, never in rain. */
export function moths(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): number {
  if (wet(levers)) return 0
  return smoothstep(12, 22, temperatureC(ms, levers)) * (1 - smoothstep(-7, -2, altitude(ms))) * smoothstep(9, 4, levers.windSpeed)
}
export const MOTHS = { title: 'Moths', detail: 'Moths keep their backs to the light, which has always meant the sky. Beside a lamp that turns their flight into circles.' }

/**
 * Fireflies, 0 to 1: Photinus pyralis, the common big dipper. Males fly from about sunset for an hour, in May and June and
 * a little into July; 8 of 12 dated finds around Memphis are from June. Warm and still evenings are best.
 */
export function fireflies(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): number {
  const p = localParts(ms)
  const day = p.month + (p.day - 1) / 31
  const year = curve(
    [
      [5.2, 0],
      [5.7, 0.55],
      [6.15, 1],
      [6.7, 1],
      [7.2, 0.45],
      [7.7, 0],
    ],
    day,
  )
  if (!year || p.hour < 18 || wet(levers)) return 0
  const after = (ms - sunCrossing(ms, -0.83)) / 60000
  const evening = smoothstep(4, 26, after) * (1 - smoothstep(58, 100, after))
  return year * evening * smoothstep(13, 20, temperatureC(ms, levers)) * (1 - smoothstep(4, 8, levers.windSpeed))
}
export const FIREFLY = {
  title: 'Fireflies',
  detail: 'The common big dipper. Every six seconds a male dips and lights up as he climbs again, so that each flash writes a J in the air. A female in the grass answers with one short flash two seconds later.',
}

/** Share of the year's best month, from numbers in the middle of each month. */
function byMonth(months: readonly number[], ms: number): number {
  const p = localParts(ms)
  const m = p.month - 1 + (p.day - 15.5) / 30.4
  const a = Math.floor(m)
  return lerp(months[(a + 12) % 12]!, months[(a + 13) % 12]!, m - a)
}
const wet = (levers: Readonly<Levers>): boolean => levers.weather === 'rain' || levers.weather === 'storm' || levers.weather === 'snow'

/** Dragonflies at the water's edge, 0 to 1. The months follow 859 dated finds within thirty kilometers (iNaturalist and others, on GBIF.org). */
export function dragonflies(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): number {
  if (wet(levers)) return 0
  return byMonth([0, 0, 0.12, 0.6, 0.75, 1, 1, 0.8, 0.55, 0.3, 0.03, 0], ms) * smoothstep(10, 26, altitude(ms)) * smoothstep(16, 25, temperatureC(ms, levers)) * (1 - smoothstep(6, 10, levers.windSpeed))
}
export const DRAGONFLY = { title: 'Dragonflies', detail: 'Each has a stretch of bank of its own. It hangs in the air there, darts after a midge or a rival, and is back in the same place a second later.' }

/** Monarch butterflies on their way, 0 to 1, by 194 dated finds within thirty kilometers: a few going north in April, most going south in September and October. */
export function monarchs(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): number {
  if (wet(levers)) return 0
  return byMonth([0, 0.02, 0.06, 0.35, 0.05, 0.06, 0.12, 0.35, 0.7, 1, 0.1, 0], ms) * smoothstep(6, 18, altitude(ms)) * smoothstep(12, 18, temperatureC(ms, levers)) * (1 - smoothstep(6, 9, levers.windSpeed))
}
/** Where they are bound, clockwise from north in radians: for Canada in spring, for the mountains of Mexico from August on. */
export const monarchsHead = (ms: number): number => (localParts(ms).month < 7 ? 0.6 : 3.9)
export const MONARCH = { title: 'Monarch butterflies', detail: 'They drift southwest one by one, a few miles an hour when the wind is kind. In November they will hang in their millions from the firs of a mountainside in Mexico.' }

/** The Mississippi at Memphis in the middle of each month, Celsius (USGS and Corps of Engineers records, see research on the river). */
const WATER = [3.8, 4.6, 9.9, 15, 19, 25.2, 28.7, 28.5, 25.8, 18, 11.5, 6.5]
export const waterC = (ms: number): number => byMonth(WATER, ms)

export interface Mist {
  /** 0 none, 1 as thick as steam on the river gets here. */
  much: number
  /** Meters it reaches above the water. */
  high: number
  /** Degrees by which the water is warmer than the air. */
  warmer: number
  basis: Basis
}
/**
 * How many degrees warmer than the air the river has to be before it steams, by month. Cold dry air takes up more water, so
 * that winter needs more. Chosen so that as many mornings of each month steam as the weather records of the airport, held
 * against the temperature of the river, say: sixteen a year, most of them from August to November.
 */
const STEAMS = [12.3, 13.5, 11.8, 9, 6.4, 7.6, 9, 7.3, 9.4, 11, 10.3, 12.8]

/**
 * Steam on the river: it needs water much warmer than the air, a clear night that has cooled the land, hardly any wind and
 * damp air. The sun eats it up within two hours. With the weather set to fog it lies there at any hour.
 */
export function mist(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): Mist {
  const warmer = waterC(ms) - temperatureC(ms, levers)
  const sun = altitude(ms)
  const still = 1 - smoothstep(3.2, 7, levers.windSpeed)
  const eaten = 1 - smoothstep(3, 15, sun)
  const open = levers.weather === 'clear' || levers.weather === 'fair' ? 1 : levers.weather === 'overcast' ? 0.35 : levers.weather === 'fog' ? 1 : 0
  const need = byMonth(STEAMS, ms)
  const steam = smoothstep(need - 2.5, need + 2, warmer) * still * eaten * open * smoothstep(0.55, 0.8, humidity(ms, levers))
  const fog = levers.weather === 'fog' ? 0.8 : 0
  const much = Math.max(steam, fog)
  return { much, high: lerp(3.5, 11, much), warmer, basis: 'simulated' }
}
export const MIST = {
  title: 'Mist on the river',
  detail: 'The river is warmer than the morning air. Its breath turns to mist, drifts with the wind and is gone two hours after sunrise.',
}
