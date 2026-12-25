/**
 * The working day of the river port and what stands behind it: which docks work, when the refinery's flares grow, when the
 * steel mill's arc burns, what the cranes of the container yard are lifting. Pure functions of the moment and the levers.
 *
 * Hardly any of this is published hour by hour. What each dock handles and how fast is on record, so are the mill's tons and
 * the railway's lifts in a year; the hours are typical ones for the trade. `BEHIND` says which is which.
 */
import { clamp, lerp, saturate, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { zoneOffset } from '../core/time'
import type { Levers } from './levers'
import type { Basis } from './types'

const HOUR = 3600
const DAY = 86400

/** Where the numbers of this file come from, for whoever shows them. */
export const BEHIND = {
  docks: {
    basis: 'simulated',
    note: 'What is handled here and how fast comes from the Corps of Engineers’ port series; the hours are typical for the trade.',
  },
  flare: {
    basis: 'simulated',
    note: 'The state’s permit says that since 2009 a compressor recovers the gas and the flares burn more than their pilots only when it is overwhelmed. The dates are invented.',
  },
  furnace: {
    basis: 'simulated',
    note: 'An arc furnace; 891,000 tons a year make a heat about every 55 minutes. The minutes are invented.',
  },
  cranes: {
    basis: 'simulated',
    note: 'Cranes, tracks and containers stand where the aerial picture of 10 June 2025 shows them. Which box is lifted when is invented.',
  },
} as const satisfies Record<string, { basis: Basis; note: string }>

const offsets = new Map<number, number>()
/** Milliseconds on the clock of Memphis. It changes against UTC on the hour at most, and asking the calendar is slow: so answers are kept. */
function local(ms: number): number {
  const hour = Math.floor(ms / 3600000)
  let o = offsets.get(hour)
  if (o === undefined) {
    if (offsets.size > 400) offsets.clear()
    o = zoneOffset(hour * 3600000)
    offsets.set(hour, o)
  }
  return ms + o
}

/** Days since 1970 on the calendar of Memphis. */
const dayNumber = (ms: number) => Math.floor(local(ms) / 1000 / DAY)
/** 0 = Sunday. */
const weekday = (day: number) => (day + 4) % 7

/**
 * From the evening before Thanksgiving, Christmas and New Year's Day until the morning after, when yards, docks and mill
 * stand still. That they rest is assumed; the railways publish no hours for it.
 */
export function holiday(ms: number): boolean {
  const now = new Date(local(ms))
  // From 20:00 the hours count for the next day, until 06:00 for the one before.
  const h = now.getUTCHours()
  const rests = (shift: number) => {
    const d = new Date(now.getTime() + shift * DAY * 1000)
    const m = d.getUTCMonth()
    const n = d.getUTCDate()
    return (m === 11 && n === 25) || (m === 0 && n === 1) || (m === 10 && d.getUTCDay() === 4 && n > 21 && n < 29)
  }
  return rests(0) || (h >= 20 && rests(1)) || (h < 6 && rests(-1))
}

// Docks

export type Trade = 'grain' | 'bulk' | 'stone' | 'cement' | 'liquid'

export interface DockWork {
  /** A barge lies here and is being worked. */
  busy: boolean
  /** Brightness of the working lamps, 0 to 1; they burn only when it is dark. */
  lamps: number
  /** How much runs through the spout or the bucket at the moment, 0 to 1. */
  flow: number
  /** Dust in the air, 0 to 1. */
  dust: number
}

/** Seconds a barge of 1,500 tons takes, seconds until the next one lies ready, and how often there is one. */
const TURN: Record<Trade, readonly [work: number, pause: number, share: number]> = {
  // 17,000 bushels of corn an hour are 476 tons.
  grain: [3.2 * HOUR, 0.7 * HOUR, 0.8],
  // Buckets of 4 to 6 cubic yards into a hopper: 350 to 500 tons an hour.
  bulk: [4 * HOUR, 1.1 * HOUR, 0.55],
  stone: [3 * HOUR, 1 * HOUR, 0.6],
  // Blown through a pipe at 85 tons an hour: a barge lies here for two shifts.
  cement: [17 * HOUR, 6 * HOUR, 0.62],
  liquid: [8 * HOUR, 3 * HOUR, 0.64],
}

/** Whether people work at a dock of this kind at this hour. */
export function openHours(kind: Trade, ms: number): boolean {
  if (kind === 'liquid') return true
  if (holiday(ms)) return false
  const now = new Date(local(ms))
  const h = now.getUTCHours() + now.getUTCMinutes() / 60
  const day = now.getUTCDay()
  if (kind === 'grain') {
    // Corn and soybeans come in from the middle of September; then the elevators load day and night.
    const date = (now.getUTCMonth() + 1) * 100 + now.getUTCDate()
    if (date >= 915 && date <= 1130) return day !== 0 || h >= 12
    return day !== 0 && h >= 6 && h < (day === 6 ? 14 : 19)
  }
  if (kind === 'cement') return day !== 0 && h >= 5 && h < 21
  return day > 0 && day < 6 && h >= 7 && h < 17.5
}

/** Rain spoils grain, fertilizer and cement, and no bucket or boom swings in a gale. */
function weatherAllows(kind: Trade, levers: Readonly<Levers>): boolean {
  if (levers.weather === 'storm' || levers.windSpeed > 15.5) return false
  return kind === 'liquid' || kind === 'stone' || (levers.weather !== 'rain' && levers.weather !== 'snow')
}

/**
 * What happens at one dock. `seed` tells docks of one kind apart, `power` is false in an outage, `dark` is how far the lamps
 * of the city are on, 0 to 1.
 */
export function dockAt(kind: Trade, seed: number, ms: number, levers: Readonly<Levers>, power = true, dark = 1): DockWork {
  const [work, pause, share] = TURN[kind]
  const turn = work + pause
  const at = ms / 1000 + hash01(seed, 7) * turn
  const barge = Math.floor(at / turn)
  const since = at - barge * turn
  const busy = power && since < work && hash01(seed, barge, 3) < share && openHours(kind, ms) && weatherAllows(kind, levers)
  if (!busy) return { busy: false, lamps: 0, flow: 0, dust: 0 }
  // The barge is shifted along under the spout every three quarters of an hour, so that it does not lie down by the head.
  const spell = since % 2700
  const pours = kind === 'liquid' ? 1 : smoothstep(120, 150, spell) * (1 - smoothstep(2580, 2610, spell))
  // A bucket brings one heap after another, a spout runs evenly.
  const swing = kind === 'bulk' || kind === 'stone' ? smoothstep(0.55, 0.62, (since / 34) % 1) * (1 - smoothstep(0.75, 0.95, (since / 34) % 1)) : 1
  const flow = pours * swing * smoothstep(0, 60, since) * (1 - smoothstep(work - 60, work, since))
  const raises = { grain: 0.7, bulk: 0.5, stone: 1, cement: 0, liquid: 0 }[kind]
  return { busy, lamps: dark, flow, dust: flow * raises * lerp(1, 0.5, saturate(levers.windSpeed / 12)) }
}

// The refinery's flares

/** How often a day brings a time of heavier flaring at one of the two stacks. */
const UPSETS = 0.09

/**
 * Length of the flame over a flare in metres. Mostly pilots and a little gas that purges the pipe; a few times a month, for
 * some hours, more than the compressor can take back; and when the refinery loses its power, everything its units hold.
 */
export function flameAt(stack: number, ms: number, power = true): number {
  const day = dayNumber(ms)
  const breath = 0.5 + 0.28 * Math.sin(ms / 41000 + stack * 2.1) + 0.22 * Math.sin(ms / 17300 + stack)
  let length = 3.4 + 1.8 * breath
  for (const d of [day - 1, day]) {
    if (hash01(d, stack, 91) > UPSETS) continue
    const from = (d + hash01(d, stack, 92)) * DAY
    const lasts = lerp(1.5, 7, hash01(d, stack, 93)) * HOUR
    const now = local(ms) / 1000 - from
    if (now < 0 || now > lasts) continue
    const size = lerp(7, 17, hash01(d, stack, 94))
    length += size * smoothstep(0, 400, now) * (1 - smoothstep(lasts - 2400, lasts, now)) * lerp(0.75, 1.1, breath)
  }
  return power ? length : Math.max(length, 30 + 7 * breath)
}

// The steel mill

export interface Heat {
  /** The arc itself, 0 to 1, without its flicker. */
  arc: number
  /** Glow of the open furnace and of the steel that runs into the ladle, 0 to 1. */
  glow: number
}

/** Seconds from one tap to the next: 110 tons a heat and one day in seven for repairs make the year's 891,000 tons. */
const TAP = 55 * 60

/** What the arc furnace of the steel mill on Paul R. Lowry Road does. */
export function furnaceAt(ms: number, power = true): Heat {
  const now = local(ms) / 1000
  const day = Math.floor(now / DAY)
  const h = (now - day * DAY) / HOUR
  // Wednesday is the day for repairs.
  if (!power || holiday(ms) || (weekday(day) === 3 && h >= 6 && h < 20)) return { arc: 0, glow: 0 }
  const s = now % TAP
  const m = s / 60
  const between = (a: number, b: number) => smoothstep(a, a + 0.25, m) * (1 - smoothstep(b - 0.2, b, m))
  // Two baskets of scrap. The arc bores into each of them with a roar, then burns calmly under the foaming slag.
  const first = between(4, 21) * lerp(1, 0.62, smoothstep(8, 13, m))
  const second = between(24, 44) * lerp(0.95, 0.45, smoothstep(28, 34, m))
  // The roof swings aside for the baskets; at the end the furnace tips and pours.
  const open = between(0.5, 3.4) * 0.55 + between(21.4, 23.6) * 0.8
  const pour = between(46.5, 50.5)
  return { arc: Math.max(first, second), glow: Math.max(open, pour, Math.max(first, second) * 0.25) }
}

// The container yard

export interface Crane {
  /** Over the tracks, or stacking beside them. */
  kind: 'big' | 'small'
  /** Where it stood in the picture: metres along the tracks, and its trolley across them. */
  t: number
  s: number
  /** Half way between its rails, and the height of the ground there. */
  middle: number
  y: number
  /** Boxes it handles: index in the yard's list; place in the stack and on a chassis in the truck lane, each with the height of the roof there. */
  jobs: readonly (readonly [box: number, t: number, s: number, h: number, laneT: number, laneS: number, laneH: number])[]
}

export interface Lift {
  /** The crane along the tracks, its trolley across them, and the spreader, whose underside is the roof of the box it holds. */
  t: number
  s: number
  h: number
  /** Which of its jobs hangs below, or -1. */
  held: number
  /** One bit for every job whose box is on its chassis. */
  out: number
  busy: boolean
}

/** Height of the spreader on the way, above the ground under the crane. */
export const HIGH = 15.6

/** Seconds of one move, and of the wait after each round. */
const MOVE = 190
const WAIT = 160

/** Share of the cranes at work at an hour: the yard never closes, and is busiest when trains must leave in the evening. */
export function yardActivity(ms: number): number {
  const h = ((local(ms) / 1000) % DAY) / HOUR
  const share = h < 5 ? 0.45 : h < 10 ? 0.85 : h < 16 ? 0.7 : h < 22 ? 0.9 : 0.6
  const d = weekday(dayNumber(ms))
  return d === 0 || d === 6 ? share * 0.65 : share
}

/** From a to b like a motor drives it: a steady pull at both ends, an even run between. */
function drive(p: number): number {
  const x = clamp(p)
  const e = 0.24
  const v = 1 / (1 - e)
  if (x < e) return (v * x * x) / (2 * e)
  if (x > 1 - e) return 1 - (v * (1 - x) * (1 - x)) / (2 * e)
  return v * (x - e / 2)
}

/**
 * A crane at work. In one round it takes its boxes from the stacks and sets each on a chassis, in the next half of the round
 * it puts them back: so every round begins and ends with the yard as the picture shows it, and any moment follows from the
 * clock alone. In a gale, a storm or an outage it stands where it stood.
 */
export function craneAt(crane: Crane, index: number, ms: number, levers: Readonly<Levers>, power = true): Lift {
  const n = crane.jobs.length
  const rest: Lift = { t: crane.t, s: crane.s, h: HIGH, held: -1, out: 0, busy: false }
  if (!n || !power || levers.weather === 'storm' || levers.windSpeed > 17) return rest
  const half = n * MOVE + WAIT
  const at = ms / 1000 + hash01(index, 71) * half * 2
  const round = Math.floor(at / (half * 2))
  const start = Math.round(ms / 1000 - (at - round * half * 2)) * 1000
  if (hash01(index, round, 5) > yardActivity(start) || holiday(start) || holiday(start + half * 2000)) return rest
  const u = at - round * half * 2
  const back = u >= half
  const v = back ? u - half : u
  const k = Math.min(n - 1, Math.floor(v / MOVE))
  const w = v - k * MOVE
  const all = (1 << n) - 1
  const done = (1 << k) - 1
  const place = (job: number, lane: boolean): readonly [t: number, s: number, h: number] => {
    const j = crane.jobs[job]!
    return lane ? [j[4], j[5], j[6]] : [j[1], j[2], j[3]]
  }
  const [at0, as0, ah] = place(k, back)
  const [bt, bs, bh] = place(k, !back)
  // It comes from where it set down the last box; the first way of all starts at its place of rest.
  const [pt, ps, ph] = k ? place(k - 1, !back) : back ? [...place(n - 1, true).slice(0, 2), HIGH] as [number, number, number] : [crane.t, crane.s, HIGH]
  const out = { busy: true, held: -1, out: back ? all & ~done : done }
  if (w >= MOVE) {
    // The wait: up again, and after the last box home.
    const x = w - MOVE
    const p = back ? drive((x - 14) / 60) : 0
    return { ...out, t: lerp(bt, crane.t, p), s: lerp(bs, crane.s, p), h: lerp(bh, HIGH, drive(x / 20)), out: back ? 0 : all }
  }
  const up = lerp(ph, HIGH, drive(w / 18))
  if (w < 58) {
    const p = drive((w - 12) / 44)
    return { ...out, t: lerp(pt, at0, p), s: lerp(ps, as0, p), h: up }
  }
  if (w < 90) return { ...out, t: at0, s: as0, h: lerp(HIGH, ah, drive((w - 58) / 25)) }
  const both = { ...out, held: k, out: out.out & ~(1 << k) }
  if (w < 114) return { ...both, t: at0, s: as0, h: lerp(ah, HIGH, drive((w - 90) / 22)) }
  if (w < 158) {
    const p = drive((w - 114) / 44)
    return { ...both, t: lerp(at0, bt, p), s: lerp(as0, bs, p), h: HIGH }
  }
  if (w < 183) return { ...both, t: bt, s: bs, h: lerp(HIGH, bh, drive((w - 158) / 24)) }
  return { ...out, t: bt, s: bs, h: bh, out: back ? out.out & ~(1 << k) : out.out | (1 << k) }
}
