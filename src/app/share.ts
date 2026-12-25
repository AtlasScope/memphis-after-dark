/**
 * The address bar as a memory of one moment: where the camera stands, what time it is, how fast it runs and what
 * was changed on the desk. Written after the "#" as readable pairs; anything malformed is ignored, never fatal.
 */
import { clamp } from '../core/math'
import { fromLocal, localParts } from '../core/time'
import { CHANNELS, type ChannelId } from '../city/types'
import { lensFor } from '../view/film'
import type { CameraPose } from '../view/types'

export interface LinkState {
  pose?: CameraPose
  ms?: number
  /** Scene seconds per real second. */
  rate?: number
  playing?: boolean
  /** Changes made by hand, as `packLevers` writes them. */
  levers?: string
  scenario?: string
  solo?: ChannelId
  muted?: ChannelId[]
  /** Id of the thing being followed. */
  follow?: string
  /** The satellites are lifted out of the glow of the city. */
  satellites?: boolean
}

/** The gauge record starts on 2 January 1885; the far end keeps the astronomy honest. */
export const FIRST_MOMENT = fromLocal(1885, 1, 2)
export const LAST_MOMENT = fromLocal(2050, 12, 31, 23, 59, 59)

const two = (n: number) => String(n).padStart(2, '0')
/** Shortest text for a number with at most `digits` decimals. */
const short = (n: number, digits: number) => String(Number(n.toFixed(digits)))
const degrees = (rad: number) => (rad * 180) / Math.PI
const radians = (deg: number) => (deg * Math.PI) / 180

/** Memphis wall clock time, or UTC with a Z in the one hour a year that happens twice. */
export function packTime(ms: number): string {
  const whole = Math.round(ms / 1000) * 1000
  const p = localParts(whole)
  if (fromLocal(p.year, p.month, p.day, p.hour, p.minute, p.second) !== whole) return new Date(whole).toISOString().replace('.000Z', 'Z')
  return `${p.year}-${two(p.month)}-${two(p.day)}T${two(p.hour)}:${two(p.minute)}${p.second ? `:${two(p.second)}` : ''}`
}

export function unpackTime(text: string): number | undefined {
  const m = /^(\d{4})-(\d\d?)-(\d\d?)(?:T(\d\d?):(\d\d)(?::(\d\d))?(Z)?)?$/u.exec(text)
  if (!m) return undefined
  const [y, mo, d, h, mi, s] = [m[1], m[2], m[3], m[4] ?? 12, m[5] ?? 0, m[6] ?? 0].map(Number) as [number, number, number, number, number, number]
  if (mo < 1 || mo > 12 || d < 1 || d > 31 || h > 23 || mi > 59 || s > 59) return undefined
  const ms = m[7] ? Date.UTC(y, mo - 1, d, h, mi, s) : fromLocal(y, mo, d, h, mi, s)
  return clamp(ms, FIRST_MOMENT, LAST_MOMENT)
}

export function packPose(p: CameraPose): string {
  const yaw = ((degrees(p.yaw) % 360) + 360) % 360
  return [short(p.east, 1), short(p.north, 1), short(p.up, 1), short(yaw, 2), short(degrees(p.pitch), 2), short(p.fov, 1)].join(',')
}

export function unpackPose(text: string): CameraPose | undefined {
  const n = text.split(',').map((s) => (s.trim() === '' ? NaN : Number(s)))
  if (n.length < 5 || n.slice(0, 5).some((v) => !Number.isFinite(v))) return undefined
  const [east, north, up, yaw, pitch, fov] = n as [number, number, number, number, number, number | undefined]
  return {
    east: clamp(east, -40000, 40000),
    north: clamp(north, -40000, 40000),
    up: clamp(up, -30, 30000),
    yaw: radians(((yaw % 360) + 360) % 360),
    pitch: radians(clamp(pitch, -89.9, 89.9)),
    fov: Number.isFinite(fov) ? clamp(fov!, 8, 90) : 46,
  }
}

/** The lens a wide screen needs for what this screen shows, so that a link from a phone opens the same on a desk. */
export function wideLens(fov: number, aspect: number): number {
  if (lensFor(fov, aspect) === fov) return fov
  let [low, high] = [5, 75]
  for (let i = 0; i < 30; i++) {
    const middle = (low + high) / 2
    if (lensFor(middle, aspect) < fov) low = middle
    else high = middle
  }
  return (low + high) / 2
}

const isChannel = (s: string): s is ChannelId => (CHANNELS as readonly string[]).includes(s)
const word = (s: string) => /^[\w.:-]{1,80}$/u.test(s)

/** The part of the address after "#", without it. */
export function packState(s: LinkState): string {
  const out: string[] = []
  if (s.pose) out.push(`v=${packPose(s.pose)}`)
  if (s.ms !== undefined) out.push(`t=${packTime(s.ms)}`)
  if (s.rate !== undefined && s.rate !== 1) out.push(`x=${short(s.rate, 2)}`)
  if (s.playing === false) out.push('p=0')
  if (s.scenario) out.push(`s=${s.scenario}`)
  if (s.levers) out.push(`l=${s.levers}`)
  if (s.solo) out.push(`solo=${s.solo}`)
  if (s.muted?.length) out.push(`mute=${s.muted.join('.')}`)
  if (s.follow && word(s.follow)) out.push(`f=${s.follow}`)
  if (s.satellites) out.push('sky=1')
  return out.join('&')
}

/** Reads what `packState` wrote. An empty or foreign hash gives null: nothing was shared. */
export function unpackState(hash: string): LinkState | null {
  const out: LinkState = {}
  for (const pair of hash.replace(/^#/u, '').split('&')) {
    const i = pair.indexOf('=')
    if (i < 1) continue
    let value: string
    try {
      value = decodeURIComponent(pair.slice(i + 1))
    } catch {
      continue
    }
    switch (pair.slice(0, i)) {
      case 'v': {
        const pose = unpackPose(value)
        if (pose) out.pose = pose
        break
      }
      case 't': {
        const ms = unpackTime(value)
        if (ms !== undefined) out.ms = ms
        break
      }
      case 'x': {
        const rate = Number(value)
        if (value !== '' && Number.isFinite(rate) && rate !== 0) out.rate = clamp(rate, -3600, 3600)
        break
      }
      case 'p':
        if (value === '0') out.playing = false
        break
      case 's':
        if (word(value)) out.scenario = value
        break
      case 'l':
        if (/^[\w.-]{1,120}$/u.test(value)) out.levers = value
        break
      case 'solo':
        if (isChannel(value)) out.solo = value
        break
      case 'mute': {
        const muted = value.split('.').filter(isChannel)
        if (muted.length) out.muted = [...new Set(muted)]
        break
      }
      case 'f':
        if (word(value)) out.follow = value
        break
      case 'sky':
        if (value === '1') out.satellites = true
        break
    }
  }
  return Object.keys(out).length ? out : null
}
