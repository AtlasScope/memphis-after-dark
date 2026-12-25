/**
 * Beale Street's clock: which house is open, whether its sign burns, and how full the street is.
 *
 * What this rests on. `published`: the weekly hours each house prints on the street's own site, bealestreet.com, read on
 * 25 December 2026. "Till" at Silky O'Sullivan's is taken as two in the morning, four at weekends. `assumed`: no hours are
 * printed, so the usual hours of such a house. Tennessee lets the bars of this street pour until five in the morning.
 * Christmas: B.B. King's announced that it opens at four on 25 December 2026 and stayed shut on Christmas Eve the year
 * before; what the others do on those two days is an assumption. The crowd is a drawn curve and not a count: Friday and
 * Saturday towards midnight are the fullest, summer beats winter, and the street's own festivals beat both. Home games of
 * the Grizzlies come from gameNights.ts.
 */
import { clamp, curve, smoothstep } from '../core/math'
import { fromLocal, localHour, localParts } from '../core/time'
import { tipOff } from './gameNights'
import type { Levers } from './levers'

export type Trade = 'club' | 'bar' | 'food' | 'shop' | 'museum' | 'always'
/** Opening and closing in hours after midnight; closing may lie beyond 24. */
type Span = readonly [opens: number, closes: number] | null
/** Sunday first. */
type Week = readonly [Span, Span, Span, Span, Span, Span, Span]

export interface House {
  name: string
  /** Its door on the street: metres east and north of the origin. */
  door: readonly [east: number, north: number]
  trade: Trade
  week: Week
  basis: 'published' | 'assumed'
}

/** The same hours from Sunday to Thursday and others on Friday and Saturday, with exceptions by weekday. */
function week(plain: Span, weekend: Span, other: Partial<Record<0 | 1 | 2 | 3 | 4 | 5 | 6, Span>> = {}): Week {
  return [0, 1, 2, 3, 4, 5, 6].map((d) => {
    const own = other[d as 0]
    return own === undefined ? (d > 4 ? weekend : plain) : own
  }) as unknown as Week
}

const house = (name: string, door: House['door'], trade: Trade, hours: Week, basis: House['basis'] = 'published'): House => ({ name, door, trade, week: hours, basis })
const ALWAYS: Week = week([0, 24], [0, 24])
const NEVER: Week = week(null, null)

export const HOUSES = {
  'blues-city-cafe': house('Blues City Cafe', [608.8, -553.1], 'food', week([11, 25], [11, 27]), 'assumed'),
  'blues-city-band-box': house('Blues City Band Box', [615.7, -555.4], 'club', week([19, 25], [19, 27]), 'assumed'),
  'blues-city-general-store': house('Blues City General Store', [622.6, -557.7], 'shop', week([10, 22], [10, 22])),
  'music-hall-of-fame': house('Memphis Music Hall of Fame', [573.1, -542.5], 'museum', week([10, 17], [10, 17]), 'assumed'),
  // Shut for good, as far as the listings of December 2026 tell; the discs still hang there.
  'club-152': house('Club 152', [641.1, -563.6], 'club', NEVER),
  'beale-sweets': house('Beale Sweets Sugar Shack', [652.5, -567.3], 'shop', week([11, 20], [10, 22], { 0: [10, 20], 5: [11, 22] })),
  'kings-palace-cafe': house("King's Palace Cafe", [677.5, -574.2], 'food', week([11, 22], [11, 24])),
  'absinthe-room': house('Absinthe Room', [685.9, -576.7], 'bar', week([11, 22], [11, 25])),
  'tap-room': house('Tap Room', [692.6, -578.8], 'bar', week([11, 22], [11, 24])),
  'strange-cargo': house('Strange Cargo', [701.6, -581.7], 'shop', week([10, 20], [10, 22])),
  'blues-hall': house('Blues Hall', [715.3, -586.4], 'club', week([16, 24], [16, 26])),
  'rum-boogie-cafe': house('Rum Boogie Cafe', [727.6, -590.5], 'club', week([11, 23], [11, 24])),
  'bb-kings': house("B.B. King's Blues Club", [605.5, -572], 'club', week([11, 24], [11, 24])),
  'memphis-music': house('Memphis Music', [626, -578.6], 'shop', week([10, 20], [10, 22])),
  'walking-pants': house('Walking Pants Curiosities', [636.2, -581.6], 'shop', week([10, 22], [10, 22], { 0: [12, 21], 2: null })),
  'king-lawlers': house("King Jerry Lawler's", [654.5, -587.1], 'bar', week([14, 22], [14, 24])),
  'a-schwab': house('A. Schwab', [671, -592.7], 'shop', week([11, 17], [11, 20], { 5: [11, 19] })),
  'the-pig': house('The Pig on Beale', [685.8, -597.7], 'food', week([11, 22], [11, 24], { 1: null, 2: null })),
  'silky-osullivans': house("Silky O'Sullivan's", [723.7, -609.4], 'club', week([11.5, 26], [11.5, 28], { 0: [11, 26], 1: [16, 26], 6: [11, 28] })),
  'insomnia-cookies': house('Insomnia Cookies', [763.8, -598.9], 'food', week([11, 24], [12, 24], { 0: [12, 24], 5: [11, 24] })),
  'club-handy': house('Club Handy', [802.8, -603.5], 'club', week([13, 23], [13, 29])),
  // Counters towards the plaza, taken to open when a band plays in the park: in winter on Fridays and Saturdays.
  'handy-park-bar': house('Handy Park bar', [764.2, -581.2], 'bar', week(null, [18, 24]), 'assumed'),
  'handy-park-gifts': house('Handy Park gift shop', [768, -599.4], 'shop', week([10, 20], [10, 22]), 'assumed'),
  alfreds: house("Alfred's on Beale", [768.7, -617.3], 'club', week([11, 27], [11, 29])),
  dyers: house("Dyer's Burgers", [788.9, -619.8], 'food', week([11, 22], [11, 26])),
  'wet-willies': house("Wet Willie's", [799.8, -621.1], 'bar', week([12, 23], [12, 25])),
  'tin-roof': house('Tin Roof', [834.1, -626.9], 'club', week([16, 27], [11, 28], { 0: [11, 25], 1: null, 2: [16, 26] })),
  peoples: house("People's on Beale", [872.9, -630], 'bar', week([16, 26], [13, 27], { 0: [13, 26], 4: [13, 26] })),
  'docks-off-5th': house('Docks Off 5th', [839.5, -608.1], 'food', week([11, 22], [11, 26]), 'assumed'),
  // One theatre has been shut since a fire in June 2025, the other opens for single evenings only.
  'old-daisy': house('Historic Daisy Theatre', [886.7, -631.6], 'club', NEVER, 'assumed'),
  'new-daisy': house('New Daisy Theatre', [900.4, -614.5], 'club', week(null, [19, 25]), 'assumed'),
  withers: house('Withers Collection Museum', [901.4, -633.3], 'museum', week([16, 21], [16, 23], { 1: null, 2: null }), 'assumed'),
  'eel-etc': house('Eel Etc. Fashions', [908.9, -634.6], 'shop', week([11, 19], [11, 19])),
  'handy-house': house('W.C. Handy Memphis Home', [951.2, -591.4], 'museum', week([11, 16], [11, 16], { 0: null, 1: null }), 'assumed'),
  police: house('Entertainment District Unit', [920.8, -617.5], 'always', ALWAYS, 'assumed'),
  arch: house('Beale Street arches', [938.7, -629.6], 'always', ALWAYS, 'assumed'),
  street: house('Beale Street', [720, -599], 'always', ALWAYS, 'assumed'),
} as const satisfies Record<string, House>

export type PlaceId = keyof typeof HOUSES

interface Day {
  /** Month and day as one number, 1224 for Christmas Eve. */
  md: number
  year: number
  month: number
  day: number
  weekday: number
}

function dayOf(ms: number): Day {
  const p = localParts(ms)
  return { md: p.month * 100 + p.day, year: p.year, month: p.month, day: p.day, weekday: new Date(Date.UTC(p.year, p.month - 1, p.day)).getUTCDay() }
}

/** These few keep the lights on when everybody else has gone home for Christmas. */
const FAITHFUL = new Set<string>(['alfreds', 'club-handy', 'silky-osullivans', 'peoples', 'king-lawlers'])

function hoursOn(id: string, h: House, d: Day): Span {
  if (h.trade === 'always') return [0, 24]
  const usual = h.week[d.weekday]!
  if (d.md === 1224) {
    if (id === 'bb-kings' || !usual) return null
    const last = h.trade === 'shop' || h.trade === 'museum' ? 16 : FAITHFUL.has(id) ? 26 : h.trade === 'food' ? 20 : 21
    return [usual[0], Math.min(usual[1], last)]
  }
  if (d.md === 1225) return id === 'bb-kings' ? [16, 23] : FAITHFUL.has(id) ? [18, 26] : null
  // The last night of the year ends when the last guest leaves.
  if (d.md === 1231 && usual && (h.trade === 'club' || h.trade === 'bar')) return [usual[0], 29]
  return usual
}

/** One minute is as fine as opening hours get, and Intl is slow: remember the last one asked for. */
let known = { minute: NaN, hour: 0, today: null as Day | null, before: null as Day | null }
function clock(ms: number): { hour: number; today: Day; before: Day } {
  const minute = Math.floor(ms / 60000)
  if (known.minute !== minute) {
    const p = localParts(ms)
    known = { minute, hour: p.hour + p.minute / 60, today: dayOf(ms), before: dayOf(fromLocal(p.year, p.month, p.day, 12) - 86400000) }
  }
  return known as { hour: number; today: Day; before: Day }
}

function within(id: string, ms: number, longer: (span: Span, d: Day) => Span): boolean {
  const h = (HOUSES as Record<string, House>)[id]
  if (!h) return false
  const { hour, today, before } = clock(ms)
  const now = longer(hoursOn(id, h, today), today)
  if (now && hour >= now[0] && hour < now[1]) return true
  const late = longer(hoursOn(id, h, before), before)
  return !!late && hour + 24 < late[1]
}

/** Whether guests are let in at a moment of scene time. Unknown places are shut. */
export function open(place: string, ms: number): boolean {
  return within(place, ms, (span) => span)
}

/** When the street goes home, in hours after midnight. */
const homeward = (d: Day): number => (d.md === 1224 || d.md === 1225 ? 23 : d.md === 1231 ? 28 : d.weekday > 4 ? 27 : 24)

/**
 * Whether the sign of a house has current, daylight aside. Signs hang on clocks of their own: they burn until the house
 * shuts, and where it shuts early or stays closed until the street goes home, because the street is an address.
 */
export function signed(place: string, ms: number): boolean {
  const h = (HOUSES as Record<string, House>)[place]
  if (!h || h.week === NEVER) return false
  return within(place, ms, (span, d) => (span ? [Math.min(span[0], 16), Math.max(span[1], homeward(d))] : [16, homeward(d)]))
}

/**
 * How much light is on in the rooms of a house, 0 to 1. When the last guest has left a lamp stays on at the back; shops
 * leave their windows lit as long as their sign burns. `luck` (0 to 1) makes one house differ from the next.
 */
export function indoors(place: string, ms: number, luck = 0.5): number {
  const h = (HOUSES as Record<string, House>)[place]
  if (!h || h.week === NEVER) return 0
  if (open(place, ms)) return 1
  return h.trade === 'shop' && signed(place, ms) ? 0.34 + 0.12 * luck : 0.05 + 0.12 * luck
}

const WEEKDAY: readonly number[] = [0.4, 0.24, 0.26, 0.32, 0.42, 0.84, 1]
/** Share of the evening's peak by hour, counted from noon to the next noon. */
const NIGHT = [
  [12, 0.16],
  [15, 0.22],
  [17, 0.3],
  [19, 0.5],
  [21, 0.78],
  [22.5, 0.97],
  [23.5, 1],
  [25, 0.8],
  [26.5, 0.5],
  [27.5, 0.24],
  [29, 0.07],
  [30, 0.012],
  [33, 0.015],
  [36, 0.16],
] as const
/** Quiet nights end earlier than busy ones. */
const EARLY = [
  [12, 0.2],
  [17, 0.42],
  [19, 0.75],
  [20.5, 1],
  [22, 0.92],
  [23.5, 0.55],
  [25, 0.26],
  [27, 0.08],
  [28.5, 0.01],
  [33, 0.015],
  [36, 0.2],
] as const
const MONTH = [
  [1, 0.55],
  [3, 0.82],
  [4.5, 1],
  [7, 1],
  [9, 0.92],
  [10.5, 0.9],
  [12, 0.66],
  [13, 0.55],
] as const

/** Evenings the street is known for, as a level the crowd does not fall below. */
function feast(d: Day): number {
  if (d.md === 1231) return 1
  if (d.md === 704) return 0.95
  if (d.month === 5 && d.weekday >= 5 && d.day <= 8) return 0.95 // the music festival on the river, first weekend of May
  if (d.md === 1031) return 0.75
  if (d.month === 3 && d.weekday === 6 && d.day >= 11 && d.day <= 17) return 0.8 // the St. Patrick parade
  if (d.month === 1 && d.day >= 20 && d.day <= 31 && d.weekday >= 3 && d.weekday <= 6) return 0.62 // the blues challenge
  if (d.weekday === 3 && d.month >= 4 && d.month <= 9) return 0.55 // bike night
  return 0
}

/** People on Beale Street between Second and Fourth, 0 to 1, where 1 is a festival night. */
export function crowd(ms: number, levers?: Pick<Levers, 'event' | 'weather'>): number {
  const { today, before } = clock(ms)
  const h = localHour(ms)
  const d = h < 12 ? before : today
  const t = h < 12 ? h + 24 : h
  const event = levers?.event ?? 'none'
  let peak = Math.max(0.86 * WEEKDAY[d.weekday]! * curve(MONTH, d.month + d.day / 31), feast(d))
  if (d.md === 1224 || d.md === 1225) peak = 0.13
  if (event === 'newyear') peak = 1
  const busy = smoothstep(0.3, 0.75, peak)
  let v = peak * (curve(EARLY, t) * (1 - busy) + curve(NIGHT, t) * busy)
  // The arena is a block away: along the street before the game, and all at once when it empties two and a half hours later.
  const game = tipOff(d, event)
  if (game !== null) v += 0.16 * smoothstep(game - 2.5, game - 0.8, t) * (1 - smoothstep(game - 0.1, game + 0.6, t)) + 0.36 * smoothstep(game + 2.4, game + 2.9, t) * (1 - smoothstep(game + 3.6, game + 6.5, t))
  if (event === 'newyear') v = Math.max(v, smoothstep(17, 23.4, t) * (1 - smoothstep(24.6, 28, t)))
  const w = levers?.weather
  v *= w === 'storm' ? 0.25 : w === 'rain' ? 0.5 : w === 'snow' ? 0.4 : 1
  return clamp(v)
}
