/**
 * Mighty Lights: what the LEDs on the Hernando de Soto and Harahan bridges do at any moment, as pure functions of time.
 *
 * Known from the operator and the visitor bureau: shows of about ten minutes start at the top and the middle of every
 * hour after sundown, on both bridges in concert, the last at 10:30 pm; in between the steel glows in one colour, often
 * that of a cause, and the hangers are dark; holidays and big local events have shows of their own. The Coast Guard's
 * Light List says the lights burn from dusk to dawn; a traffic camera saw the M in its still colour at 6:34 am.
 * No list of nights and colours is published, so which colour burns on an ordinary night is made up here (`simulated`),
 * and so are the figures of the shows.
 */
import { hash01 } from '../core/random'
import { fromLocal, localParts, localWeekday } from '../core/time'
import { clamp, smoothstep } from '../core/math'
import { sunCrossing } from './evening'
import type { Levers } from './levers'
import type { Basis } from './types'

/** How hard the red, green and blue diodes are driven, 0 to 1. Blue at full power is a dim light: that is what blue is. */
export type Rgb = readonly [red: number, green: number, blue: number]

const RED: Rgb = [1, 0.015, 0.01]
const AMBER: Rgb = [1, 0.3, 0.01]
const GOLD: Rgb = [1, 0.5, 0.05]
const GREEN: Rgb = [0.02, 0.9, 0.08]
const TEAL: Rgb = [0.01, 0.62, 0.55]
const AZURE: Rgb = [0.04, 0.36, 1]
const BLUE: Rgb = [0.02, 0.08, 1]
const VIOLET: Rgb = [0.3, 0.03, 1]
const PURPLE: Rgb = [0.52, 0.03, 0.86]
const MAGENTA: Rgb = [1, 0.02, 0.5]
const WHITE: Rgb = [1, 0.9, 0.78]
/** Seen on the M by the state's traffic cameras on December 24, 2026, all evening and again before dawn. */
const LAVENDER: Rgb = [0.6, 0.46, 1]
/** And on the Harahan the same evening. */
const ROSE: Rgb = [1, 0.45, 0.6]
/** High-pressure sodium, the bulbs that drew the M before the LEDs. */
const SODIUM: Rgb = [1, 0.42, 0.06]

const RAINBOW = [RED, AMBER, GOLD, GREEN, TEAL, AZURE, BLUE, VIOLET, MAGENTA]
const FREE = [BLUE, TEAL, VIOLET, AMBER, AZURE, MAGENTA, GREEN, RED, WHITE]

export interface Theme {
  /** For the interface: what the colours stand for. */
  name: string
  colors: readonly Rgb[]
  /** The still colour between the shows. */
  wash: Rgb
  basis: Basis
}

const DAY = 86400000
/** First night with LEDs on each bridge, and the years the M was drawn in sodium bulbs. */
export const M_BULBS = fromLocal(1986, 9, 5, 12)
export const M_LEDS = fromLocal(2018, 10, 27, 12)
export const HARAHAN_LEDS = fromLocal(2016, 10, 22, 12)
/** The flood of 2011 kept the M dark for about two months; it was lit again on June 21. The first night is counted back. */
const FLOOD_DARK = [fromLocal(2011, 4, 21, 12), fromLocal(2011, 6, 21, 12)] as const
/** Shows moved from every hour to every half hour. */
const HALF_HOURS = fromLocal(2019, 3, 13, 12)

/** Easter by the anonymous Gregorian rule: Mardi Gras is 47 days before it. */
function easter(year: number): number {
  const a = year % 19
  const b = Math.floor(year / 100)
  const c = year % 100
  const d = (19 * a + b - Math.floor(b / 4) - Math.floor((b - Math.floor((b + 8) / 25) + 1) / 3) + 15) % 30
  const e = (32 + 2 * (b % 4) + 2 * Math.floor(c / 4) - d - (c % 4)) % 7
  const f = d + e - 7 * Math.floor((a + 11 * d + 22 * e) / 451) + 114
  return Date.UTC(year, Math.floor(f / 31) - 1, (f % 31) + 1)
}

interface Day {
  year: number
  month: number
  day: number
  weekday: number
  number: number
  noon: number
}
/** The day an evening belongs to: the hours after midnight still count to the day before. */
function dayOf(ms: number): Day {
  const p = localParts(ms - DAY / 2)
  const noon = fromLocal(p.year, p.month, p.day, 12)
  return { year: p.year, month: p.month, day: p.day, weekday: localWeekday(noon), number: Math.round(Date.UTC(p.year, p.month - 1, p.day) / DAY), noon }
}

function choose(d: Day, event: Levers['event']): Theme {
  const pick = (name: string, colors: readonly Rgb[], basis: Basis, wash = colors[d.number % colors.length]!): Theme => ({ name, colors, wash, basis })
  if (event === 'newyear') return pick('New Year', [GOLD, WHITE, AZURE], 'simulated', GOLD)
  if (event === 'grizzlies') return pick('Grizzlies night', [AZURE, GOLD, BLUE], 'simulated', AZURE)
  // Named by the visitor bureau or in the press; the exact shades are ours
  if (d.month === 7 && d.day === 4) return pick('Independence Day', [RED, WHITE, BLUE], 'reconstructed')
  if (Date.UTC(d.year, d.month - 1, d.day) === easter(d.year) - 47 * DAY) return pick('Mardi Gras', [PURPLE, GREEN, GOLD], 'reconstructed', PURPLE)
  if (d.month === 1 && d.weekday === 1 && d.day > 14 && d.day < 22) return pick('Martin Luther King Jr. Day', [GOLD, WHITE, AMBER], 'reconstructed', WHITE)
  const race = d.weekday === 6 ? d.day : d.weekday === 5 ? d.day + 1 : 99 // the first Saturday in December and the eve
  if (d.month === 12 && race <= 7) return pick('St. Jude Memphis Marathon', [RED, WHITE, MAGENTA], 'reconstructed', RED)
  if ((d.month === 12 && d.day === 31) || (d.month === 1 && d.day === 1)) return pick('New Year', [GOLD, WHITE, AZURE], 'simulated', GOLD)
  // The cameras of that Christmas Eve showed lavender at rest, and deep blue, lilac, white and green in the shows. The
  // other nights of the season are taken to be like it
  if (d.month === 12 && d.day > 10) return pick('the holidays', [LAVENDER, BLUE, WHITE, GREEN, MAGENTA], d.year === 2026 && d.day === 24 ? 'observed' : 'simulated', LAVENDER)
  const some = hash01(d.number, 11) < 0.55
  if (d.month === 2 && some) return pick('Black History Month', [RED, GREEN, GOLD], 'reconstructed')
  if (d.month === 5 && some && (d.weekday === 0 || d.weekday > 4)) return pick('Memphis in May', [MAGENTA, GOLD, TEAL], 'reconstructed')
  if (d.month === 6 && some) return pick('Pride Month', RAINBOW, 'reconstructed')
  if (d.month === 10 && some) return pick('Domestic Violence Awareness Month', [PURPLE, VIOLET, WHITE], 'reconstructed', PURPLE)
  if (d.month === 11 && some) return pick('Pancreatic Cancer Awareness Month', [PURPLE, VIOLET, WHITE], 'reconstructed', PURPLE)
  const first = Math.floor(hash01(d.number, 23) * FREE.length)
  const step = 1 + Math.floor(hash01(d.number, 29) * (FREE.length - 2))
  const wash = FREE[first]!
  return { name: 'Tonight in one color', colors: [wash, FREE[(first + step) % FREE.length]!, FREE[(first + 2 * step) % FREE.length]!], wash, basis: 'simulated' }
}

const MINUTE = 60000
/** A show lasts this long. */
const SHOW = 10 * MINUTE

export interface Night {
  /** Lights on, at dusk. */
  from: number
  /** Dark again, at dawn. */
  until: number
  /** Start of every show. */
  shows: number[]
}

function hours(d: Day, event: Levers['event']): Night {
  const from = sunCrossing(d.noon, -0.83) + 2 * MINUTE
  const at = (hour: number, minute = 0) => fromLocal(d.year, d.month, d.day, hour, minute)
  const shows: number[] = []
  const step = d.noon >= HALF_HOURS ? 30 : 60
  for (let t = at(16); t <= at(22, 30); t += step * MINUTE) if (t >= from) shows.push(t)
  if (step === 60) shows.push(at(22, 30))
  // Invented for the lever: one more at the stroke of midnight
  if (event === 'newyear') shows.push(at(23, 59) + MINUTE)
  // On December 25, 2026 they still burned at 6:34 am, with the sun seven degrees below the horizon; after that the sky
  // was too bright for the camera to tell
  return { from, until: sunCrossing(from + 0.6 * DAY, -3, true), shows }
}

/** All that holds from one noon to the next. */
interface Evening {
  from: number
  until: number
  event: Levers['event']
  night: Night
  theme: Theme
  /** The theme of the Harahan: the same, but at rest it may glow in a colour of its own. */
  crossing: Theme
}
/** The last evenings asked for: local time is slow to work out, and every frame asks. */
const evenings: Evening[] = []
function eveningOf(ms: number, event: Levers['event']): Evening {
  for (const e of evenings) if (ms >= e.from && ms < e.until && e.event === event) return e
  const d = dayOf(ms)
  const noon = (day: number) => fromLocal(d.year, d.month, day) + DAY / 2
  const theme = choose(d, event)
  const crossing = theme.wash === LAVENDER ? { ...theme, wash: ROSE } : theme
  const e: Evening = { from: noon(d.day), until: noon(d.day + 1), event, night: hours(d, event), theme, crossing }
  if (evenings.unshift(e) > 12) evenings.pop()
  return e
}

/** When the lights of the evening around `ms` burn. */
export const nightOf = (ms: number, event: Levers['event'] = 'none'): Night => eveningOf(ms, event).night
/** The colours of a night. */
export const themeOf = (ms: number, event: Levers['event'] = 'none'): Theme => eveningOf(ms, event).theme

export interface Programme {
  /** Dark, the sodium bulbs of 1986 to 2018, one still colour, or a show. */
  kind: 'dark' | 'bulbs' | 'still' | 'show'
  /** Fades in at sundown and out at dawn. */
  level: number
  theme: Theme
  /** Seconds into the show, and how long until it ends. */
  t: number
  left: number
  /** Seed of the show. */
  seed: number
}

/**
 * The lights give way to boats and trains. Whoever knows about them may set a function of time here that gives the share
 * of light left, 0 to 1.
 */
export const dimmers: Partial<Record<'m' | 'harahan', (ms: number) => number>> = {}
/** What a pilot gets for three clicks on marine channel 28, from the Light List (nos. 10255 and 10305). */
export const CALLED = { m: { left: 0, minutes: 15 }, harahan: { left: 0.5, minutes: 30 } } as const
/** The share of light left at `ms` when a pilot clicked at `call`: a dimmer in the making. */
export function dimmedBy(bridge: 'm' | 'harahan', call: number, ms: number): number {
  const { left, minutes } = CALLED[bridge]
  const s = (ms - call) / 1000
  return 1 - (1 - left) * smoothstep(0, 2, s) * (1 - smoothstep(minutes * 60 - 4, minutes * 60, s))
}

/** What a bridge does at a moment. Fills and returns `out` when given one. */
export function programmeAt(
  bridge: 'm' | 'harahan',
  ms: number,
  event: Levers['event'] = 'none',
  out: Programme = { kind: 'dark', level: 0, theme: themeOf(ms, event), t: 0, left: 0, seed: 0 },
): Programme {
  const { night, theme, crossing } = eveningOf(ms, event)
  out.kind = 'dark'
  out.theme = bridge === 'm' ? theme : crossing
  out.level = out.t = out.left = out.seed = 0
  const led = ms >= (bridge === 'm' ? M_LEDS : HARAHAN_LEDS)
  if (!led) {
    if (bridge === 'harahan' || ms < M_BULBS || (ms > FLOOD_DARK[0] && ms < FLOOD_DARK[1])) return out
    // The bulbs burned from dusk; how long into the night is not recorded
    out.level = smoothstep(night.from, night.from + 6 * MINUTE, ms) * (1 - smoothstep(night.until - MINUTE, night.until, ms))
    if (out.level > 0) out.kind = 'bulbs'
    return out
  }
  out.level = smoothstep(night.from, night.from + MINUTE / 2, ms) * (1 - smoothstep(night.until - MINUTE / 2, night.until, ms)) * clamp(dimmers[bridge]?.(ms) ?? 1)
  if (out.level <= 0) return out
  out.kind = 'still'
  for (let i = 0; i < night.shows.length; i++) {
    const since = ms - night.shows[i]!
    if (since < 0 || since > SHOW) continue
    out.kind = 'show'
    out.t = since / 1000
    out.left = (SHOW - since) / 1000
    out.seed = Math.floor(night.shows[i]! / MINUTE)
  }
  return out
}

/** Start of the next show after `ms`, or null when the last one of the night has begun. */
export function nextShow(ms: number, event: Levers['event'] = 'none'): number | null {
  for (const at of [ms, ms + 0.7 * DAY]) for (const s of nightOf(at, event).shows) if (s > ms) return s
  return null
}

type Out = [number, number, number]
const mixTo = (o: Out, c: Rgb, k: number, gain = 1) => {
  o[0] += (c[0] * gain - o[0]) * k
  o[1] += (c[1] * gain - o[1]) * k
  o[2] += (c[2] * gain - o[2]) * k
}
/** The palette as an endless band with soft edges. */
function along(p: readonly Rgb[], x: number, o: Out, gain = 1, soft = 0.35): void {
  const n = p.length
  const w = (((x % 1) + 1) % 1) * n
  const i = Math.floor(w)
  const k = smoothstep(1 - soft, 1, w - i)
  const a = p[i % n]!
  const b = p[(i + 1) % n]!
  for (let c = 0; c < 3; c++) o[c] = (a[c]! + (b[c]! - a[c]!) * k) * gain
}
const wrap = (x: number) => x - Math.floor(x)

/**
 * The figures. `x` runs along a bridge from Arkansas (0) to Memphis (1), `y` upward in the same measure, about 0.09 at
 * the top of an arch, `t` in seconds; every one answers for any point, so chords, hangers and the Harahan all join in.
 */
type Figure = (p: readonly Rgb[], x: number, y: number, t: number, seed: number, o: Out) => void
const HIGH = 0.09
const figures: Figure[] = [
  // Broad bands drifting across the river
  (p, x, y, t, _, o) => along(p, x * 1.2 - y * 2 - t * 0.045, o, 0.9),
  // Comets run up and down the chords, one behind the other
  (p, x, y, t, _, o) => {
    const a = x * 4 - t * 0.42 - y * 2.5
    const head = wrap(-a)
    along(p, Math.floor(-a) / p.length + 0.01, o, 0.05 + Math.exp(-head * 5.5) * smoothstep(0, 0.07, head), 0.01)
  },
  // Two waves meet at the middle pier
  (p, x, y, t, _, o) => along(p, Math.abs(x - 0.5) * 2.4 + t * 0.11 + y * 1.5, o, 0.35 + 0.65 * (0.5 + 0.5 * Math.cos(Math.abs(x - 0.5) * 38 + t * 2.2)) ** 2),
  // Light rises from the roadway into the arches and sinks again
  (p, x, y, t, _, o) => {
    const c = t / 9
    const k = wrap(c)
    const top = HIGH * 1.15 * (k < 0.7 ? smoothstep(0, 0.6, k) : 1 - smoothstep(0.75, 1, k)) + 0.004 * Math.sin(x * 60 + t * 2)
    const lit = clamp((top - y) / 0.004 + 0.5)
    along(p, Math.floor(c) / p.length + 0.01 + (y / HIGH) * 0.25, o, 0.04 + 0.96 * lit)
  },
  // A quiet ground with stars in the hangers
  (p, x, y, t, seed, o) => {
    along(p, t * 0.012, o, 0.16, 1)
    const i = Math.floor(x * 190)
    const j = Math.floor(y * 620)
    const beat = t * 0.9 + hash01(i, j, seed)
    const on = hash01(i + 977 * j, Math.floor(beat), seed)
    if (on < 0.2) mixTo(o, WHITE, Math.sin(wrap(beat) * Math.PI) ** 3)
  },
  // The hangers as the needles of a mixing desk, to a beat
  (p, x, y, t, seed, o) => {
    const i = Math.floor(x * 46)
    const beat = t * 1.8
    const hit = Math.exp(-wrap(beat) * 2.4) * smoothstep(0, 0.14, wrap(beat))
    const lift = (0.25 + 0.75 * hash01(i, Math.floor(beat), seed)) * hit + 0.3 * (0.5 + 0.5 * Math.sin(i * 0.7 + t * 1.3))
    along(p, y / HIGH / 1.35 + 0.02, o, 0.05 + 0.95 * clamp((lift - y / HIGH) * 9 + 0.5), 0.2)
  },
  // Rings spread from places on the arches like rain on the river
  (p, x, y, t, seed, o) => {
    along(p, t * 0.02, o, 0.1, 1)
    for (let k = 0; k < 4; k++) {
      const c = t / 3.4 + k / 4
      const n = Math.floor(c)
      const r = wrap(c)
      const d = Math.hypot(x - hash01(n, k, seed), (y - HIGH * hash01(n, k + 7, seed)) * 0.8)
      const ring = Math.exp(-(((d - r * 0.3) / 0.018) ** 2)) * (1 - r)
      if (ring > 0.01) mixTo(o, p[(n + k) % p.length]!, clamp(ring * 1.4))
    }
  },
  // The whole bridge breathes, slowly
  (p, _x, y, t, _s, o) => {
    const c = t / 7
    along(p, Math.floor(c) / p.length + 0.01, o, 0.06 + 0.94 * Math.sin(wrap(c) * Math.PI) ** 2 * (1 - 0.35 * (y / HIGH)), 0.01)
  },
]
/** Bursts that open over the arches and fall. */
const fireworks: Figure = (p, x, y, t, seed, o) => {
  o[0] = o[1] = o[2] = 0
  for (let k = 0; k < 6; k++) {
    const c = t / 2.2 + k / 6
    const n = Math.floor(c)
    const r = wrap(c)
    const cx = hash01(n, k, seed)
    const cy = HIGH * (0.35 + 0.6 * hash01(n, k + 13, seed)) - 0.03 * r * r
    const d = Math.hypot(x - cx, y - cy)
    const reach = 0.075 * Math.sqrt(r)
    const spark = d < reach ? 0.25 + 0.75 * hash01(Math.floor(x * 184), Math.floor(y * 620), n) : 0
    const edge = Math.exp(-(((d - reach) / 0.008) ** 2))
    mixTo(o, k % 2 ? WHITE : p[n % p.length]!, clamp((spark * 0.7 + edge) * (1 - r) ** 1.3) * smoothstep(0, 0.05, r))
  }
}

const SCENE = 48
const CROSS = 3
const other: Out = [0, 0, 0]
const order: number[] = []

/** The colour a programme gives a point. Writes red, green and blue drive, 0 to 1, into `o`. */
export function lightAt(p: Programme, x: number, y: number, o: Out): void {
  if (p.kind === 'dark') {
    o[0] = o[1] = o[2] = 0
    return
  }
  const still = p.kind === 'bulbs' ? SODIUM : p.theme.wash
  o[0] = still[0]
  o[1] = still[1]
  o[2] = still[2]
  if (p.kind === 'show') {
    // Every show plays all figures once, in an order of its own; festive nights end in fireworks
    const c = p.t / SCENE
    const i = Math.floor(c)
    const into = p.t - i * SCENE
    figure(p, i)(p.theme.colors, x, y, p.t, p.seed, o)
    if (into < CROSS) {
      if (i === 0) for (let a = 0; a < 3; a++) other[a] = still[a]!
      else figure(p, i - 1)(p.theme.colors, x, y, p.t, p.seed, other)
      const k = smoothstep(0, CROSS, into)
      for (let a = 0; a < 3; a++) o[a] = other[a]! + (o[a]! - other[a]!) * k
    }
    mixTo(o, still, 1 - smoothstep(0, CROSS, p.left))
  }
  for (let a = 0; a < 3; a++) o[a] = clamp(o[a]!) * p.level
}

function figure(p: Programme, i: number): Figure {
  if (order[figures.length] !== p.seed) {
    for (let k = 0; k < figures.length; k++) order[k] = k
    for (let k = figures.length - 1; k > 0; k--) {
      const j = Math.floor(hash01(p.seed, k, 5) * (k + 1))
      const a = order[k]!
      order[k] = order[j]!
      order[j] = a
    }
    order[figures.length] = p.seed
  }
  if (i >= 11 && (p.theme.name === 'New Year' || p.theme.name === 'Independence Day')) return fireworks
  return figures[order[i % figures.length]!]!
}

/** Height of the upper and lower chord of the M bridge at a place along it, in the measure of the figures. */
export function archAt(x: number, upper: boolean): number {
  const s = wrap(x * 2) * 2 - 1
  return upper ? HIGH * (0.26 + 0.78 * (1 - s * s)) : HIGH * (-0.12 + 1.02 * (1 - s * s))
}

/** Length of the lit arches of the M bridge, metres: one unit of the figures. */
export const SPAN = 548.64

/** One line for the interface about what the bridges are doing. */
export function describeLights(ms: number, event: Levers['event'] = 'none', bridge: 'm' | 'harahan' = 'm'): { text: string; basis: Basis } | null {
  const p = programmeAt(bridge, ms, event)
  if (bridge === 'm' && ms > FLOOD_DARK[0] && ms < FLOOD_DARK[1]) return { text: 'The lights are out since the flood', basis: 'reconstructed' }
  if (p.kind === 'dark') return null
  if (p.kind === 'bulbs') return { text: 'Lit by 200 sodium bulbs along the M', basis: 'reconstructed' }
  if (p.kind === 'show') return { text: `Light show: ${p.theme.name === 'Tonight in one color' ? 'ten minutes, both bridges together' : p.theme.name}`, basis: p.theme.basis }
  const more = nightOf(ms, event).shows.some((s) => s > ms)
  return { text: p.theme.name === 'Tonight in one color' ? `Lit in one color until ${more ? 'the next show' : 'dawn'}` : `Lit for ${p.theme.name}`, basis: p.theme.basis }
}
