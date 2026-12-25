/** The arithmetic of the tape: one day from local noon to local noon, its light, and how a hand moves it. */
import { clamp } from '../core/math'
import { fromLocal, localParts } from '../core/time'
import { sunPosition } from '../geo/astronomy'
import { ORIGIN } from '../geo/projection'
import type { ChannelId } from '../city/types'

/** The six tracks from top to bottom, lettered and colored as on the desk. The loading screen shows them before the systems have arrived. */
export const TRACKS: Readonly<Record<ChannelId, { name: string; color: string }>> = {
  river: { name: 'River', color: '#6FB7C9' },
  rail: { name: 'Rail', color: '#D9A066' },
  road: { name: 'Road', color: '#F2C14E' },
  runway: { name: 'Runway', color: '#A78BFA' },
  power: { name: 'Power', color: '#F26B3A' },
  rhythm: { name: 'Rhythm', color: '#E05C8A' },
}

export interface TapeDay {
  /** Local noon at each end; 23 or 25 hours apart when the clocks change. */
  from: number
  to: number
}

/** The noon-to-noon stretch a moment lies in. */
export function tapeDay(ms: number): TapeDay {
  const p = localParts(ms)
  const shift = p.hour < 12 ? -1 : 0
  return { from: fromLocal(p.year, p.month, p.day + shift, 12), to: fromLocal(p.year, p.month, p.day + shift + 1, 12) }
}

/** The calendar day an evening belongs to: 1 am still counts as last night. */
export const eveningOf = (ms: number): number => tapeDay(ms).from

export const shareOf = (d: TapeDay, ms: number): number => (ms - d.from) / (d.to - d.from)
export const momentAt = (d: TapeDay, share: number): number => d.from + clamp(share) * (d.to - d.from)

/** Every full hour on the tape, with its local hour. Handles the hour that is skipped or repeated. */
export function hourMarks(d: TapeDay): { ms: number; hour: number }[] {
  const out: { ms: number; hour: number }[] = []
  for (let ms = d.from; ms <= d.to; ms += 3600000) out.push({ ms, hour: localParts(ms).hour })
  return out
}

/** "noon", "3 pm", "midnight". */
export function hourLabel(hour: number, short = false): string {
  if (hour === 0) return short ? '12' : 'midnight'
  if (hour === 12) return short ? '12' : 'noon'
  return short ? String(hour % 12) : `${hour % 12} ${hour < 12 ? 'am' : 'pm'}`
}

/** Colours of the sky over the city for a sun altitude in degrees, as the strip along the tape shows them. */
const SKY: readonly (readonly [altitude: number, r: number, g: number, b: number])[] = [
  [-18, 14, 21, 38],
  [-12, 21, 33, 62],
  [-7, 38, 62, 112],
  [-4, 78, 98, 148],
  [-1.5, 188, 120, 92],
  [1, 226, 152, 84],
  [6, 214, 186, 138],
  [14, 158, 188, 206],
  [40, 142, 182, 210],
]

export function skyColor(altitude: number): [number, number, number] {
  let i = 1
  while (i < SKY.length - 1 && altitude > SKY[i]![0]) i++
  const a = SKY[i - 1]!
  const b = SKY[i]!
  const k = clamp((altitude - a[0]) / (b[0] - a[0]))
  return [a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k]
}

/** The sky along the day as evenly spaced colours. */
export function skyStops(d: TapeDay, count: number): [number, number, number][] {
  return Array.from({ length: count }, (_, i) => skyColor(sunPosition(momentAt(d, i / (count - 1)), ORIGIN.lat, ORIGIN.lon).altitude))
}

/** How much a drag slows down with the hand's distance from the tape, for finding one exact minute. */
export function fineness(pixelsAbove: number): number {
  if (pixelsAbove > 170) return 1 / 16
  if (pixelsAbove > 70) return 1 / 4
  return 1
}

/** Scene milliseconds per real second pushed when the hand is held against an end of the tape. */
export function edgePush(x: number, width: number): number {
  const reach = Math.min(36, width * 0.06)
  const depth = x < reach ? (x - reach) / reach : x > width - reach ? (x - width + reach) / reach : 0
  return clamp(depth, -1.5, 1.5) * 3 * 3600000
}

/** A flick that dies away: remembers the last moves of a hand and lets the tape run on for a moment. */
export class Flick {
  /** Scene milliseconds per real second. */
  speed = 0
  private trail: { t: number; ms: number }[] = []

  begin(t: number, ms: number): void {
    this.speed = 0
    this.trail = [{ t, ms }]
  }

  move(t: number, ms: number): void {
    this.trail.push({ t, ms })
    while (this.trail.length > 2 && t - this.trail[0]!.t > 90) this.trail.shift()
  }

  /** Starts the run-out. A hand that had already stopped leaves the tape where it is. */
  release(t: number): void {
    const a = this.trail[0]
    const b = this.trail.at(-1)
    this.speed = !a || !b || b.t - a.t < 8 || t - b.t > 80 ? 0 : ((b.ms - a.ms) / (b.t - a.t)) * 1000
    this.trail = []
  }

  /** Scene milliseconds to move in this frame. */
  step(dt: number): number {
    if (!this.speed) return 0
    const move = this.speed * dt
    this.speed *= Math.exp(-dt / 0.35)
    if (Math.abs(this.speed) < 45000) this.speed = 0
    return move
  }
}
