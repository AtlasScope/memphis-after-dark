/** Everything about the city a visitor can change. Together with the time this fixes the whole scene. */
import { clamp } from '../core/math'

export type WeatherKind = 'clear' | 'fair' | 'overcast' | 'rain' | 'storm' | 'fog' | 'snow'

export interface Levers {
  /** River stage on the Memphis gauge in feet, or null for the usual stage on this date. */
  stage: number | null
  weather: WeatherKind
  /** Wind: where it comes from in degrees, and metres per second. */
  windFrom: number
  windSpeed: number
  /** Hernando de Soto Bridge open to traffic. */
  i40: boolean
  /** Memphis-Arkansas Bridge open to traffic. */
  i55: boolean
  /** River closed to vessels at the bridges. */
  riverClosed: boolean
  /** Share of the city without power, 0..1. */
  outage: number
  /** What is on tonight. */
  event: 'none' | 'grizzlies' | 'newyear'
}

export const DEFAULT_LEVERS: Readonly<Levers> = {
  stage: null,
  weather: 'fair',
  windFrom: 200,
  windSpeed: 3,
  i40: true,
  i55: true,
  riverClosed: false,
  outage: 0,
  event: 'none',
}

export const RECORD_LOW = -12.06
export const RECORD_HIGH = 48.7

const WEATHERS: WeatherKind[] = ['clear', 'fair', 'overcast', 'rain', 'storm', 'fog', 'snow']
const EVENTS: Levers['event'][] = ['none', 'grizzlies', 'newyear']

/** Compact text for the address bar; only differences from `base` are written. */
export function packLevers(l: Levers, base: Readonly<Levers> = DEFAULT_LEVERS): string {
  const out: string[] = []
  if (l.stage !== base.stage) out.push(`s${l.stage === null ? 'n' : l.stage.toFixed(1)}`)
  if (l.weather !== base.weather) out.push(`w${WEATHERS.indexOf(l.weather)}`)
  if (l.windFrom !== base.windFrom || l.windSpeed !== base.windSpeed) out.push(`b${Math.round(l.windFrom)}-${l.windSpeed.toFixed(1)}`)
  if (l.i40 !== base.i40) out.push(`h${l.i40 ? 1 : 0}`)
  if (l.i55 !== base.i55) out.push(`m${l.i55 ? 1 : 0}`)
  if (l.riverClosed !== base.riverClosed) out.push(`r${l.riverClosed ? 1 : 0}`)
  if (l.outage !== base.outage) out.push(`o${l.outage.toFixed(2)}`)
  if (l.event !== base.event) out.push(`e${EVENTS.indexOf(l.event)}`)
  return out.join('_')
}

/** Reads what `packLevers` wrote; anything malformed is ignored. */
export function unpackLevers(text: string, base: Readonly<Levers> = DEFAULT_LEVERS): Levers {
  const l: Levers = { ...base }
  for (const part of text.split('_')) {
    const v = part.slice(1)
    const n = Number(v)
    switch (part[0]) {
      case 's':
        if (v === 'n') l.stage = null
        else if (v !== '' && Number.isFinite(n)) l.stage = clamp(n, RECORD_LOW, RECORD_HIGH)
        break
      case 'w':
        l.weather = WEATHERS[n] ?? l.weather
        break
      case 'b': {
        const [from, speed] = v.split('-').map(Number)
        if (Number.isFinite(from) && Number.isFinite(speed)) {
          l.windFrom = ((from! % 360) + 360) % 360
          l.windSpeed = clamp(speed!, 0, 40)
        }
        break
      }
      case 'h':
        l.i40 = v === '1'
        break
      case 'm':
        l.i55 = v === '1'
        break
      case 'r':
        l.riverClosed = v === '1'
        break
      case 'o':
        if (Number.isFinite(n)) l.outage = clamp(n)
        break
      case 'e':
        l.event = EVENTS[n] ?? l.event
        break
    }
  }
  return l
}
