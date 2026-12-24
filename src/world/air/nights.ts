/** Which recorded night the sky shows, and what is known about each without loading its positions. */
import { clamp } from '../../core/math'
import { formatDate, zoneOffset } from '../../core/time'
import type { Levers } from '../../city/levers'
import { DAY } from './night'

export type Flow = 'south' | 'north' | 'calm' | 'storm'

export interface NightInfo {
  date: string
  flow: Flow
  text: string
  /** Hourly weather reports from 18:00: direction the wind came from in degrees and knots. */
  wind: ([number, number] | null)[]
  /** Landings and take-offs per ten minutes: FedEx and its feeders, airlines, everyone else. */
  arr: number[][]
  dep: number[][]
  /** Aircraft in the air within 90 km, mean over ten minutes. */
  aloft: number[]
  /** Runways in use per half hour. */
  landing: string[]
  leaving: string[]
}

export interface Strip {
  a: [number, number]
  b: [number, number]
  /** Surface height at even steps, metres above the gauge zero. */
  z: number[]
}

export interface NightIndex {
  strips: Record<string, Strip>
  runways: string[]
  nights: NightInfo[]
  credit: string
}

const SLOT = 600

/** Which way traffic runs follows from the wind; a thunderstorm has its own night. */
export function flowFor(l: Pick<Levers, 'weather' | 'windFrom' | 'windSpeed'>): Flow {
  if (l.weather === 'storm') return 'storm'
  if (l.windSpeed < 1.5) return 'calm'
  // The runways point almost exactly north and south, so only the sign of the headwind matters.
  return Math.cos((l.windFrom * Math.PI) / 180) > 0.02 ? 'north' : 'south'
}

export function infoFor(index: NightIndex, l: Pick<Levers, 'weather' | 'windFrom' | 'windSpeed'>): NightInfo {
  const flow = flowFor(l)
  return index.nights.find((n) => n.flow === flow) ?? index.nights[0]!
}

let zoneFrom = 0
let zoneUntil = 0
let zone = 0

/** Seconds since 18:00 on the clock of Memphis: the time scale of the recordings. */
export function archiveSeconds(ms: number): number {
  // The offset from UTC changes twice a year on the hour, so one lookup serves a whole hour.
  if (ms < zoneFrom || ms >= zoneUntil) {
    zoneFrom = Math.floor(ms / 3600000) * 3600000
    zoneUntil = zoneFrom + 3600000
    zone = zoneOffset(zoneFrom)
  }
  const s = ((ms + zone) / 1000 - 18 * 3600) % DAY
  return s < 0 ? s + DAY : s
}

/** Scene time of an archive second in the same archive day as `ms`. */
export function sceneTime(ms: number, second: number): number {
  return ms + (second - archiveSeconds(ms)) * 1000
}

function smoothed(slots: readonly (readonly number[])[], t: number, who: number | null): number {
  // A window of forty minutes with soft edges: a rate that rises and falls like the traffic does.
  const x = t / SLOT - 0.5
  let sum = 0
  let weight = 0
  for (let k = Math.floor(x) - 2; k <= Math.floor(x) + 3; k++) {
    const d = Math.abs(k - x) / 2.4
    if (d >= 1) continue
    const w = (1 - d * d) ** 2
    const i = ((k % 144) + 144) % 144
    if (who === null) for (const s of slots) sum += s[i]! * w
    else sum += slots[who]![i]! * w
    weight += w
  }
  return (sum / weight) * (3600 / SLOT)
}

/** Landings and take-offs an hour around a moment. */
export function movementsPerHour(n: NightInfo, t: number, who: number | null = null): number {
  return smoothed(n.arr, t, who) + smoothed(n.dep, t, who)
}

export function landingsPerHour(n: NightInfo, t: number, who: number | null = null): number {
  return smoothed(n.arr, t, who)
}

/** Landings between two archive seconds. */
export function countBetween(slots: readonly (readonly number[])[], from: number, to: number, who: number | null = null): number {
  let sum = 0
  for (let i = 0; i < 144; i++) {
    const share = clamp((Math.min(to, (i + 1) * SLOT) - Math.max(from, i * SLOT)) / SLOT)
    if (share <= 0) continue
    if (who === null) for (const s of slots) sum += s[i]! * share
    else sum += slots[who]![i]! * share
  }
  return Math.round(sum)
}

/** "December 21, 2026": recordings are named after the evening they begin. */
export function evening(n: Pick<NightInfo, 'date'>): string {
  const [y, m, d] = n.date.split('-').map(Number)
  return formatDate(Date.UTC(y!, m! - 1, d!, 3)).replace(/^\w+, /, '')
}

const COMPASS = ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest']
export const compass = (deg: number) => COMPASS[Math.round((((deg % 360) + 360) % 360) / 45) % 8]!
