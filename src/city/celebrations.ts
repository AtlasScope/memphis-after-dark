/**
 * Fireworks over Memphis: when there are any, where they go up, and every single shell of every show.
 *
 * Dates, hours and places are those the organizers published, where they published them. Nobody publishes what is fired,
 * so the program of each show is made up here from its date: the same night always looks and sounds the same. How high and
 * how wide shells of a caliber go follows the rule of thumb of the trade, 120 feet up and 90 feet across per inch
 * (Poulton and Kosanke, Fire Engineering).
 */
import { clamp, lerp } from '../core/math'
import { hash01, hash32, mulberry32 } from '../core/random'
import { fromLocal, localParts } from '../core/time'
import { sunCrossing } from './evening'
import type { Source } from './places'
import type { Basis, Happening, ViewSpec } from './types'

export type Kind = 'peony' | 'chrysanthemum' | 'willow' | 'brocade' | 'palm' | 'ring' | 'crossette' | 'strobe' | 'crackle' | 'salute' | 'comet' | 'mine' | 'confetti'

/**
 * Light of burning metal salts, linear, the strongest channel at 1: strontium, calcium, sodium, barium, copper and what they
 * give together; charcoal glows like any hot body; magnesium and titanium burn white.
 */
export const COLORS: readonly (readonly [red: number, green: number, blue: number])[] = [
  [1, 0.045, 0.02], // 0 red
  [1, 0.2, 0.012], // 1 orange
  [1, 0.42, 0.075], // 2 gold
  [1, 0.66, 0.05], // 3 yellow
  [0.1, 1, 0.12], // 4 green
  [0.06, 0.88, 0.8], // 5 aqua
  [0.07, 0.17, 1], // 6 blue
  [0.55, 0.075, 1], // 7 purple
  [1, 0.17, 0.46], // 8 pink
  [0.9, 0.95, 1], // 9 silver
  [1, 0.74, 0.42], // 10 warm white
]
const RED = 0
const ORANGE = 1
const GOLD = 2
const YELLOW = 3
const GREEN = 4
const AQUA = 5
const BLUE = 6
const PURPLE = 7
const PINK = 8
const SILVER = 9
const WHITE = 10
/** How strong a star of each color is: blue is the hardest to make bright, metal the easiest. */
export const STRENGTH: readonly number[] = [1, 1, 0.75, 1.1, 0.95, 0.75, 0.42, 0.5, 0.85, 1.9, 1.7]

type Place = readonly [x: number, y: number, z: number]

export interface Shell {
  /** Seconds from the start of the show until it leaves the mortar, and from there until it bursts. */
  at: number
  rise: number
  kind: Kind
  inches: number
  /** Mortar and burst, scene coordinates. */
  from: Place
  to: Place
  /** How far the stars get, meters, and how long they burn, seconds. */
  radius: number
  life: number
  /** Numbers in COLORS: the stars, and what they turn into or hold inside. */
  color: number
  second: number
  seed: number
}

type Pair = readonly [first: number, second: number]

interface Site {
  /** Where the mortars stand in a row: east, north, height. */
  front: readonly (readonly [number, number, number])[]
  place?: string
  view: ViewSpec
}

const SITES = {
  // The walled lawn at the south end of Mud Island River Park. Which part of that edge is not published.
  island: {
    front: [
      [52, 84, 14.5],
      [58, 30, 14.5],
      [66, -34, 14.5],
      [84, -96, 14],
    ],
    place: 'mud-island',
    view: { from: [70, -540, 28], to: [70, 60, 140], fov: 62 },
  },
  // Not published; from here the crowd at Beale and Second has them above the stage, and the river doubles them.
  landing: {
    front: [
      [40, -432, 9],
      [66, -402, 9],
      [90, -376, 9],
    ],
    place: 'beale-street',
    view: { from: [690, -592, 30], to: [574, -553, 41], fov: 50 },
  },
  ballpark: {
    front: [
      [1040, -270, 14],
      [1062, -254, 14],
    ],
    place: 'autozone-park',
    view: { from: [1190, -440, 46], to: [1040, -250, 78], fov: 58 },
  },
  liberty: {
    front: [
      [7300, -2420, 33],
      [7360, -2400, 33],
    ],
    place: 'liberty-stadium',
    view: { from: [7900, -3000, 60], to: [7400, -2480, 130], fov: 58 },
  },
  graceland: {
    front: [
      [2800, -11180, 35],
      [2850, -11160, 35],
    ],
    view: { from: [3330, -10560, 60], to: [2860, -11120, 110], fov: 58 },
  },
  tomLee: {
    front: [
      [-560, -1400, 17],
      [-600, -1460, 17],
    ],
    view: { from: [-120, -880, 34], to: [-560, -1410, 110], fov: 58 },
  },
} as const satisfies Record<string, Site>
export type SiteName = keyof typeof SITES

export interface Show {
  id: string
  site: SiteName
  name: string
  /** Scene time of the first shell; length in seconds. */
  ms: number
  lasts: number
  seed: number
  basis: Basis
  text: string
  source: Source
  view: ViewSpec
  /** Calibers in inches, from the usual to the largest. */
  inches: readonly number[]
  colors: readonly Pair[]
  /** How richly it is fired, 0 to 1. */
  pace: number
}

const FLAG: readonly Pair[] = [
  [RED, SILVER],
  [SILVER, BLUE],
  [BLUE, SILVER],
  [RED, BLUE],
  [GOLD, RED],
  [RED, WHITE],
  [PURPLE, SILVER],
  [GREEN, PINK],
  [ORANGE, BLUE],
]
const HOLIDAY: readonly Pair[] = [
  [RED, GREEN],
  [GREEN, SILVER],
  [GOLD, RED],
  [SILVER, GOLD],
  [GOLD, GREEN],
  [BLUE, SILVER],
  [PURPLE, GOLD],
]
const PARTY: readonly Pair[] = [
  [GOLD, SILVER],
  [AQUA, PINK],
  [PURPLE, GOLD],
  [BLUE, GOLD],
  [SILVER, PURPLE],
  [PINK, WHITE],
  [GREEN, PURPLE],
  [GOLD, AQUA],
]
const ELVIS: readonly Pair[] = [
  [PINK, SILVER],
  [GOLD, WHITE],
  [BLUE, SILVER],
  [RED, YELLOW],
  [PINK, GOLD],
]

const MINUTE = 60
const source = (name: string, url: string): Source => ({ name, url })
const REDBIRDS = source('Memphis Redbirds, 2026 promotions', 'https://www.milb.com/memphis/tickets/fireworks')
const DIAMOND = source('Memphis Redbirds, Deck the Diamond', 'https://www.milb.com/memphis/events/deck-the-diamond/calendar')
const DOWNTOWN = source('Downtown Memphis, Independence Day on the River', 'https://downtownmemphis.com/events/independence-day-on-the-river')
const BEALE = source('Memphis Travel, New Year’s Eve on Beale Street', 'https://www.memphistravel.com/new-years-eve-memphis')
const TRAVEL = source('Memphis Travel, Fourth of July', 'https://www.memphistravel.com/fourth-july-memphis')

type Plan = Omit<Show, 'id' | 'seed' | 'view'>

/** What a calendar day has, from noon to noon: whatever happens after midnight belongs to the evening before. */
function plansOf(year: number, month: number, day: number): Plan[] {
  const md = month * 100 + day
  const at = (hour: number, minute = 0) => fromLocal(year, month, day, hour, minute)
  const out: Plan[] = []
  // On the river since 2025, before that until 2021, with a gap of three years. The hour of 2021 is taken from 2019.
  if (md === 704 && (year >= 2025 || year === 2019 || year === 2021))
    out.push({
      site: 'island',
      name: 'Independence Day over the river',
      ms: year < 2025 ? at(21, 15) : at(21),
      lasts: 17 * MINUTE,
      basis: year > 2026 ? 'simulated' : 'reconstructed',
      text: year === 2026 ? 'From the edge of Mud Island River Park at nine, after the drones. More than 15,000 people watched downtown. The shells are of our own choosing.' : 'From the edge of Mud Island River Park. The shells are of our own choosing.',
      source: DOWNTOWN,
      inches: [3, 4, 4, 5, 5, 6, 8],
      colors: FLAG,
      pace: 0.85,
    })
  if (year === 2026 && (md === 702 || md === 703))
    out.push({
      site: md === 702 ? 'liberty' : 'graceland',
      name: md === 702 ? 'The city’s own fireworks at Liberty Park' : 'Fireworks to the music of Elvis at Graceland',
      ms: md === 702 ? sunCrossing(at(12), -5) : at(21),
      lasts: 11 * MINUTE,
      basis: 'reconstructed',
      text: md === 702 ? 'At dusk, two days before the Fourth. Where the mortars stood is a guess.' : 'On the third of July. The hour and the place of the mortars are guesses.',
      source: TRAVEL,
      inches: [3, 3, 4, 4, 5],
      colors: md === 702 ? FLAG : ELVIS,
      pace: 0.55,
    })
  if (year === 2026 && [516, 606, 620, 703, 704, 718, 725, 808, 822].includes(md))
    out.push({
      site: 'ballpark',
      name: 'Fireworks after the Redbirds game',
      // First pitch at 6:35, about two and three quarter hours of baseball
      ms: at(21, md === 703 || md === 704 ? 50 : 24),
      lasts: (md === 704 ? 10 : 7) * MINUTE,
      basis: 'reconstructed',
      text: 'After the last out, on nine evenings of the season of 2026. When that out fell is a guess.',
      source: REDBIRDS,
      inches: [2, 2.5, 2.5, 3, 3],
      colors: FLAG,
      pace: 0.6,
    })
  // The club's calendar names December 19, 26, 31 and January 2. It begins on the 19th; the Saturdays before are taken to be alike.
  if ((year === 2026 && [1121, 1128, 1205, 1212, 1219, 1226, 1231].includes(md)) || (year === 2027 && md === 102))
    out.push({
      site: 'ballpark',
      name: 'Fireworks over AutoZone Park',
      ms: at(20),
      lasts: 460,
      basis: 'simulated',
      text:
        md > 1120 && md < 1219
          ? 'At eight, while the ballpark is lit up for the holidays. Announced for the Saturdays from December 19 on; that this one had some too is assumed.'
          : 'At eight on December 19, 26 and 31 and on January 2, while the ballpark is lit up for the holidays.',
      source: DIAMOND,
      inches: [2, 2.5, 2.5, 3, 3],
      colors: HOLIDAY,
      pace: 0.55,
    })
  if (md === 1231 && year >= 2024)
    out.push({
      site: 'landing',
      name: 'Midnight fireworks for Beale Street',
      ms: fromLocal(year + 1, 1, 1),
      lasts: 345,
      basis: 'simulated',
      text: 'The city promises fireworks and confetti at midnight but does not say from where. Here they go up from the landing at the foot of Beale Street.',
      source: BEALE,
      inches: [3, 3, 4, 4, 5],
      colors: PARTY,
      pace: 0.8,
    })
  if (year === 2026 && md === 522)
    out.push({
      site: 'tomLee',
      name: 'Memphis Hope Fest closes with fireworks',
      ms: at(20, 10),
      lasts: 6 * MINUTE,
      basis: 'reconstructed',
      text: 'At the end of a free afternoon in Tom Lee Park. The place of the mortars is a guess.',
      source: source('Memphis Travel, events', 'https://www.memphistravel.com/events'),
      inches: [2.5, 3, 3, 4],
      colors: PARTY,
      pace: 0.55,
    })
  return out
}

const HOUR = 3600000
const DAY = 24 * HOUR
const days = new Map<number, readonly Show[]>()

/** The shows of the day an hour belongs to, counted from noon to noon. */
function showsOfDay(noon: number): readonly Show[] {
  let list = days.get(noon)
  if (!list) {
    const p = localParts(noon)
    list = plansOf(p.year, p.month, p.day).map((s) => {
      const id = `fireworks-${s.site}-${p.year * 10000 + p.month * 100 + p.day}`
      return { ...s, id, seed: hash32(p.year * 10000 + p.month * 100 + p.day + SITES[s.site].front[0][0] * 7), view: SITES[s.site].view }
    })
    if (days.size > 40) days.clear()
    days.set(noon, list)
  }
  return list
}
let noons = [0, 0]
function noonBefore(ms: number): number {
  // Asked for in every frame, so the slow way through the time zone is taken once a day
  if (ms < noons[0]! || ms >= noons[1]!) {
    const p = localParts(ms - 12 * HOUR)
    noons = [0, 1].map((i) => fromLocal(p.year, p.month, p.day + i, 12))
    if (ms >= noons[1]!) noons = [1, 2].map((i) => fromLocal(p.year, p.month, p.day + i, 12))
  }
  return noons[0]!
}

/** After its last shell a show still hangs in the air: falling embers, and smoke that takes a minute to leave. */
export const LINGER = 80

/** Shows whose first shell goes up inside [from, to). */
export function showsBetween(from: number, to: number): Show[] {
  const out: Show[] = []
  for (let noon = noonBefore(from); noon < to; ) {
    for (const s of showsOfDay(noon)) if (s.ms >= from && s.ms < to) out.push(s)
    const p = localParts(noon + DAY)
    noon = fromLocal(p.year, p.month, p.day, 12)
  }
  return out.sort((a, b) => a.ms - b.ms)
}

const none: readonly Show[] = []
/** Shows under way at a moment, smoke included. */
export function showsAt(ms: number): readonly Show[] {
  const all = showsOfDay(noonBefore(ms))
  return all.length ? all.filter((s) => ms >= s.ms && ms < s.ms + (s.lasts + LINGER) * 1000) : none
}

// The program

const FOOT = 0.3048
const UP_PER_INCH = 120 * FOOT
const OUT_PER_INCH = 45 * FOOT
const G = 9.81

/** How long stars burn (s), how wide they get and how high they are sent, each against a peony of the same caliber. */
const SHAPE: Record<Kind, readonly [life: number, wide: number, high: number]> = {
  peony: [1.9, 1, 1],
  chrysanthemum: [2.5, 1.06, 1.02],
  willow: [5.6, 1.02, 1.08],
  brocade: [4.6, 1.22, 1.1],
  palm: [3, 1.12, 0.95],
  ring: [2, 0.9, 1],
  crossette: [2.1, 1.05, 0.86],
  strobe: [4.6, 0.92, 0.92],
  crackle: [2.5, 0.9, 0.86],
  salute: [0.55, 0.42, 0.86],
  comet: [0.9, 0.2, 0.62],
  mine: [2, 1, 0],
  confetti: [38, 0.6, 0],
}

function compose(s: Show): Shell[] {
  const r = mulberry32(s.seed)
  const out: Shell[] = []
  const site: Site = SITES[s.site]
  const { front } = site
  const big = s.inches[s.inches.length - 1]!
  const range = (a: number, b: number) => a + (b - a) * r()
  const int = (n: number) => Math.floor(r() * n)
  const pick = <T>(list: readonly T[]): T => list[int(list.length)]!
  const first = front[0]!
  const last = front[front.length - 1]!
  const long = Math.hypot(last[0] - first[0], last[1] - first[1])
  /** The way the row of mortars runs. Shells lean along it, so that whoever looks at it from the side sees them side by side. */
  const run = [(last[0] - first[0]) / long, (last[1] - first[1]) / long] as const

  /**
   * Sends one up so that it opens at `when`: whoever arranges fireworks thinks in bursts, not in launches. Comets and mines
   * leave the ground at that moment. `u`: where in the row, 0 to 1; `lean`: how far off the vertical along the row, radians.
   */
  const put = (when: number, kind: Kind, inches: number, u: number, lean: number, pair: Pair) => {
    const [life, wide, high] = SHAPE[kind]
    const x = clamp(u) * (front.length - 1)
    const i = Math.min(Math.floor(x), front.length - 2)
    const a = front[i]!
    const b = front[i + 1]!
    const e = lerp(a[0], b[0], x - i) + range(-3, 3)
    const n = lerp(a[1], b[1], x - i) + range(-3, 3)
    const y = lerp(a[2], b[2], x - i)
    const up = kind === 'mine' ? 0.5 : UP_PER_INCH * inches * high * range(0.9, 1.1)
    const along = Math.tan(lean + range(-0.035, 0.035)) * up
    const side = range(-0.07, 0.07) * up
    const rise = kind === 'mine' ? 0.02 : 0.25 + 0.95 * Math.sqrt(up / G)
    out.push({
      at: kind === 'comet' || kind === 'mine' ? when : Math.max(when - rise, 0),
      rise,
      kind,
      inches,
      from: [e, y, -n],
      to: [e + run[0] * along - run[1] * side, y + up, -(n + run[1] * along + run[0] * side)],
      radius: OUT_PER_INCH * inches * wide * range(0.92, 1.08),
      life: life * (0.72 + 0.075 * inches) * range(0.94, 1.08),
      color: pair[0],
      second: pair[1],
      seed: int(65536),
    })
  }
  const swap = (p: Pair): Pair => [p[1], p[0]]
  const usual = () => pick(s.inches.slice(0, -1))
  const small = s.inches[0]!

  /** One idea each. They return how long it takes, in seconds. */
  const acts: ((t: number) => number)[] = [
    // One after the other, with time to look at each
    (t) => {
      const n = 3 + int(3)
      const pair = pick(s.colors)
      const kind = pick<Kind>(['peony', 'chrysanthemum', 'brocade'])
      for (let i = 0; i < n; i++) put(t + i * 2.1 + range(0, 0.4), i === n - 1 ? 'brocade' : kind, i === n - 1 ? big : usual(), range(0.25, 0.75), range(-0.12, 0.12), i % 2 ? swap(pair) : pair)
      return n * 2.1 - 0.3
    },
    // Left and right together
    (t) => {
      const n = 4 + int(3)
      const kind = pick<Kind>(['peony', 'chrysanthemum', 'ring', 'crossette'])
      for (let i = 0; i < n; i++) {
        const pair = pick(s.colors)
        const inches = usual()
        const at = t + i * 1.5
        put(at, kind, inches, range(0, 0.2), -range(0.08, 0.2), pair)
        put(at + range(0, 0.12), kind, inches, range(0.8, 1), range(0.08, 0.2), r() < 0.5 ? pair : swap(pair))
      }
      return n * 1.5 + 0.2
    },
    // Fans of comets from three places, and stars that split above them
    (t) => {
      const n = 3 + int(2)
      for (let k = 0; k < n; k++) {
        const pair = pick(s.colors)
        const u = range(0.1, 0.9)
        const way = r() < 0.5 ? 1 : -1
        const m = 5 + int(3)
        for (let i = 0; i < m; i++) put(t + k * 2.2 + i * 0.11, 'comet', 2.5, u, way * (i / (m - 1) - 0.5) * 0.95, pair)
        put(t + k * 2.2 + 1.7, 'crossette', usual(), u, range(-0.1, 0.1), swap(pair))
        if (r() < 0.6) put(t + k * 2.2 + 2.3, 'crossette', usual(), range(0, 1), range(-0.15, 0.15), pair)
      }
      return n * 2.2 + 1.2
    },
    // Gold that hangs in the air and comes down like the branches of a tree
    (t) => {
      const n = 3 + int(3)
      for (let i = 0; i < n; i++) put(t + i * range(1.2, 1.9), 'willow', i % 2 ? usual() : big, (i + 0.5) / n, range(-0.14, 0.14), [GOLD, r() < 0.4 ? pick(s.colors)[0] : GOLD])
      return n * 1.7 + 1.4
    },
    // A meadow of small ones at every height
    (t) => {
      const n = 12 + int(8)
      const kind = pick<Kind>(['peony', 'crackle', 'strobe', 'peony'])
      const pair = pick(s.colors)
      for (let i = 0; i < n; i++) put(t + i * 0.38 + range(0, 0.2), kind, small * range(0.8, 1.15), r(), range(-0.3, 0.3), i % 3 ? pair : swap(pair))
      return n * 0.38 + 0.6
    },
    // Reports: white light, and a bang that is felt
    (t) => {
      const n = 7 + int(6)
      for (let i = 0; i < n; i++) put(t + i * 0.24 + range(0, 0.08), 'salute', 3, i / (n - 1), range(-0.1, 0.1), [SILVER, SILVER])
      for (let i = 0; i < 2; i++) put(t + n * 0.24 + 0.4 + i * 0.8, 'strobe', usual(), range(0.2, 0.8), range(-0.1, 0.1), [SILVER, SILVER])
      return n * 0.24 + 2.6
    },
    (t) => {
      const n = 3 + int(2)
      for (let i = 0; i < n; i++) {
        const pair = pick(s.colors)
        put(t + i * 1.7, 'palm', usual(), range(0.1, 0.9), range(-0.18, 0.18), [GOLD, pair[0]])
        put(t + i * 1.7 + 0.7, 'ring', usual(), range(0.1, 0.9), range(-0.1, 0.1), pair)
      }
      return n * 1.7 + 0.5
    },
    // Fountains of stars from the ground, then the sky answers
    (t) => {
      const pair = pick(s.colors)
      for (let i = 0; i < 5; i++) put(t + Math.abs(i - 2) * 0.3, 'mine', 4, i / 4, (i - 2) * 0.09, i % 2 ? pair : swap(pair))
      for (let i = 0; i < 4; i++) put(t + 1.5 + i * 0.7, 'chrysanthemum', usual(), range(0, 1), range(-0.2, 0.2), i % 2 ? pair : swap(pair))
      return 4.6
    },
  ]

  if (s.site === 'landing')
    // Paper, blown from cannons beside the stage at Beale and Second
    for (let i = 0; i < 9; i++) {
      const along = (i - 2) * 13
      const side = i % 2 ? 6 : -6
      const x = 599 + 0.952 * along + 0.305 * side
      const z = 560.5 + 0.305 * along - 0.952 * side
      out.push({ at: 1.5 + i * 0.35 + (i > 5 ? 40 : 0), rise: 0.02, kind: 'confetti', inches: 1, from: [x, 21.6, z], to: [x, 21.6, z], radius: 13, life: 34, color: pick([GOLD, SILVER, AQUA, PINK]), second: SILVER, seed: int(65536) })
    }

  /** A second voice below the large shells, so that the sky is filled from the ground up. */
  const under = (t: number, took: number) => {
    const pair = pick(s.colors)
    const way = int(3)
    if (way === 0)
      // Comets that cross
      for (let x = 0.3; x < took; x += 1.3) for (const side of [0.12, 0.88]) put(t + x, 'comet', 2.2, side, (0.5 - side) * range(0.7, 1), pair)
    else if (way === 1) for (let x = 0; x < took; x += range(0.35, 0.75)) put(t + x, r() < 0.8 ? 'peony' : 'crackle', small * range(0.62, 0.85), r(), range(-0.3, 0.3), r() < 0.5 ? pair : swap(pair))
    else for (let x = 0.2, i = 0; x < took; x += 1.15, i++) put(t + x, 'mine', 3.2, [0.1, 0.5, 0.9, 0.5][i % 4]!, 0, i % 2 ? pair : swap(pair))
  }
  /** The ideas above that leave room below them. */
  const airy = [true, true, false, true, false, false, true, false]

  const finale = clamp(s.lasts * 0.12, 34, 62)
  const start = s.lasts - finale
  let before = -1
  // The first one alone, so that everybody looks up; at midnight there is no waiting.
  const wait = 0.3 + 1.1 * Math.sqrt((UP_PER_INCH * big) / G)
  if (s.site === 'landing') for (let i = 0; i < 12; i++) put(3.4 + i * 0.32, i % 3 ? 'peony' : 'brocade', usual(), r(), range(-0.2, 0.2), pick(s.colors))
  else put(wait, 'brocade', big, 0.5, 0, [GOLD, SILVER])
  let t = s.site === 'landing' ? 8 : wait + 2.4
  while (t < start - 5) {
    let k = int(acts.length)
    if (k === before) k = (k + 1 + int(acts.length - 1)) % acts.length
    before = k
    const from = out.length
    const took = acts[k]!(t)
    if (airy[k] && r() < s.pace - 0.1) under(t, took)
    // A rich idea gets more time than a plain one, all the more in a small show
    t += took * clamp(((out.length - from) / took / (s.pace * 2.6)) ** 0.35, 0.8, 1.12)
  }

  // The end: faster and faster, at every height at once, a breath of darkness, and gold down to the water.
  t = start + 1.5
  for (const last = s.lasts - 7; t < last; ) {
    const p = (t - start) / (last - start)
    const roll = r()
    const kind: Kind = roll < 0.3 ? 'peony' : roll < 0.5 ? 'chrysanthemum' : roll < 0.5 + 0.18 * p ? 'salute' : roll < 0.76 ? 'crackle' : roll < 0.86 ? 'strobe' : roll < 0.93 ? 'brocade' : 'mine'
    const inches = kind === 'salute' ? 3 : kind === 'mine' ? 4 : p > 0.6 && r() < 0.35 ? big : usual()
    put(t, kind, inches, r(), range(-0.26, 0.26), kind === 'salute' ? [SILVER, SILVER] : kind === 'brocade' ? [GOLD, SILVER] : pick(s.colors))
    t += range(0.5, 1.4) / lerp(2.2, 6.2, p * p)
  }
  t += 1.6
  for (let i = 0; i < 9; i++) {
    const u = i / 8
    put(t + range(0, 0.25), i % 2 ? 'willow' : 'brocade', i % 2 ? usual() : big, u, (u - 0.5) * 0.62, [i % 2 ? GOLD : WHITE, GOLD])
    put(t + 0.9 + i * 0.21, 'salute', 3, r(), range(-0.2, 0.2), [SILVER, SILVER])
  }
  return out.sort((a, b) => a.at - b.at)
}

const composed = new Map<string, readonly Shell[]>()
/** Every shell of a show in the order they leave the ground. */
export function shellsOf(s: Show): readonly Shell[] {
  let list = composed.get(s.id)
  if (!list) {
    if (composed.size > 6) composed.clear()
    composed.set(s.id, (list = compose(s)))
  }
  return list
}

/** Something that goes off in the sky, for whoever wants to hear it. */
export interface Burst {
  /** When it bursts; `rise` seconds earlier it left the mortar. */
  ms: number
  rise: number
  x: number
  y: number
  z: number
  /** Where it was fired. */
  from: Place
  kind: Kind
  /** Caliber in inches: 3 is a small shell of a city show, 8 a very large one. */
  inches: number
  /** How far the stars get, meters, and how long they burn, seconds. */
  radius: number
  life: number
  /** Long gold that comes down slowly and hisses. */
  willow: boolean
}

/** The shells of all shows that burst after `from` and not later than `to`. */
export function bursts(from: number, to: number): Burst[] {
  const out: Burst[] = []
  const all = showsOfDay(noonBefore(to))
  for (const s of all) {
    if (to < s.ms || from > s.ms + (s.lasts + 8) * 1000) continue
    for (const x of shellsOf(s)) {
      const ms = s.ms + (x.at + x.rise) * 1000
      if (ms <= from || ms > to || x.kind === 'confetti') continue
      out.push({ ms, rise: x.rise, x: x.to[0], y: x.to[1], z: x.to[2], from: x.from, kind: x.kind, inches: x.inches, radius: x.radius, life: x.life, willow: x.kind === 'willow' || x.kind === 'brocade' })
    }
  }
  return out
}

// What people fire in their own streets. Forbidden inside the city and done all the same: the police counted 347 complaints on
// one Fourth of July. Across the river in Arkansas it is allowed.

/** Neighborhoods with many houses: middle (east, north) and radius, meters, and their share. */
const STREETS: readonly (readonly [number, number, number, number])[] = [
  [5200, 5200, 2600, 0.15],
  [4300, -3300, 1900, 0.14],
  [9300, 800, 2600, 0.13],
  [7600, -5600, 2700, 0.14],
  [2600, -7400, 2300, 0.11],
  [12500, -2600, 3000, 0.09],
  [-10400, -700, 2100, 0.08],
  [1700, 3000, 1100, 0.06],
  [2500, -3100, 1200, 0.05],
  [4700, 700, 1200, 0.05],
]

interface Restless {
  noon: number
  /** Against the night of the Fourth of July; 0 when people sleep. */
  share: number
  newYear: boolean
  /** Hours after noon when it is dark enough. */
  dusk: number
}
let restless: Restless = { noon: 0, share: 0, newYear: false, dusk: 0 }
function restlessNight(noon: number): Restless {
  if (restless.noon !== noon) {
    const p = localParts(noon)
    const md = p.month * 100 + p.day
    const newYear = md === 1231
    const share = newYear || md === 704 ? 1 : md === 703 ? 0.3 : md === 702 || md === 705 ? 0.14 : md > 624 && md < 710 ? 0.05 : 0
    restless = { noon, share, newYear, dusk: share ? (sunCrossing(noon, -4) - noon) / HOUR : 0 }
  }
  return restless
}

/** Bursts a second over the whole city. Nobody has counted them: a guess, as if one house in fifteen or twenty fired a hundred of them that night. */
function restlessness(ms: number, n: Restless): number {
  const h = (ms - n.noon) / HOUR
  if (n.newYear) {
    const m = (h - 12) * 60
    return m < -240 ? 0 : m < 0 ? 0.05 + 1.2 * Math.exp(m / 12) : 36 * Math.exp(-m / 14) + 0.5 * Math.exp(-m / 90)
  }
  return h < n.dusk - 1 ? 0 : (n.share * 36 * clamp(h - n.dusk + 1)) / (1 + Math.exp((h - 11.9) * 2.4))
}

/** Small ones over the back yards that go up inside [from, to], on the nights when people do that. `at` counts in seconds from `zero`. */
export function backyards(from: number, to: number, zero: number): Shell[] {
  const out: Shell[] = []
  const night = restlessNight(noonBefore(to))
  if (!night.share) return out
  const SLOT = 500
  const TRIES = 22
  for (let k = Math.floor(from / SLOT); k <= Math.floor(to / SLOT); k++) {
    const rate = (restlessness(k * SLOT, night) * SLOT) / 1000
    for (let i = 0; i < TRIES; i++) {
      const id = hash32(k * TRIES + i)
      const h = (n: number) => hash01(id, n, 41)
      if (h(0) * TRIES > rate) continue
      const ms = (k + h(1)) * SLOT
      if (ms < from || ms > to) continue
      let which = 0
      for (let share = h(2); which < STREETS.length - 1 && share > STREETS[which]![3]; which++) share -= STREETS[which]![3]
      const [e, n, radius] = STREETS[which]!
      const d = radius * Math.sqrt(h(3))
      const a = h(4) * 6.283
      const x = e + d * Math.cos(a)
      const z = -(n + d * Math.sin(a))
      const y = e < 0 ? 8 : 30
      const up = 32 + 34 * h(5)
      const kind = (['peony', 'peony', 'chrysanthemum', 'crackle', 'palm', 'willow'] as const)[Math.floor(h(6) * 6)]!
      const color = Math.floor(h(7) * 11)
      out.push({
        at: (ms - zero) / 1000,
        rise: 1.3 + 0.7 * h(8),
        kind,
        inches: 1.75,
        from: [x, y, z],
        to: [x + (h(9) - 0.5) * 12, y + up, z + (h(10) - 0.5) * 12],
        radius: 11 + 7 * h(11),
        life: SHAPE[kind][0] * 0.62,
        color: kind === 'willow' || kind === 'palm' ? GOLD : color,
        second: Math.floor(h(12) * 11),
        seed: id & 65535,
      })
    }
  }
  return out
}

/** The evenings at the ballpark while it is decked out for the holidays: when its gates open and what is special about the day. */
const GATES: readonly (readonly [year: number, month: number, day: number, hour: number, minute: number, until: number, text: string])[] = [
  [2026, 12, 24, 17, 30, 22, 'Christmas Eve is pajama night at the ballpark. Lights and ice skating until ten.'],
  [2026, 12, 25, 17, 30, 22, 'It opens on Christmas Day too: a field full of lights and a rink of 9,600 square feet, until ten.'],
  [2026, 12, 26, 16, 30, 22, 'Lights and skating until ten, and fireworks at eight.'],
  [2026, 12, 31, 16, 30, 20, 'Lights and skating until eight, when the fireworks go up.'],
]

/** What is celebrated between two moments, as entries for the desk. They belong to none of the six channels. */
export function festivities(from: number, to: number): Happening[] {
  const out: Happening[] = showsBetween(from, to).map((s) => ({ id: s.id, channel: 'rhythm', ms: s.ms, until: s.ms + s.lasts * 1000, title: s.name, detail: s.text, basis: s.basis, label: 'Celebration', view: s.view }))
  for (const [year, month, day, hour, minute, until, text] of GATES) {
    const ms = fromLocal(year, month, day, hour, minute)
    if (ms >= from && ms < to) out.push({ id: `diamond-${month * 100 + day}`, channel: 'rhythm', ms, until: fromLocal(year, month, day, until), title: 'AutoZone Park opens for the holidays', detail: text, basis: 'simulated', label: 'Celebration', view: SITES.ballpark.view })
  }
  return out
}
