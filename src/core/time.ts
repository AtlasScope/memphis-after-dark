/** Clock helpers for Central Time, daylight saving included. */
export const TIME_ZONE = 'America/Chicago'

const partsFormat = new Intl.DateTimeFormat('en-US', {
  timeZone: TIME_ZONE,
  hourCycle: 'h23',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
})

export interface LocalParts {
  year: number
  month: number
  day: number
  hour: number
  minute: number
  second: number
}

export function localParts(ms: number): LocalParts {
  const out: Record<string, number> = {}
  for (const p of partsFormat.formatToParts(ms)) if (p.type !== 'literal') out[p.type] = Number(p.value)
  return out as unknown as LocalParts
}

/** Offset of Central Time from UTC in milliseconds at the given instant. */
export function zoneOffset(ms: number): number {
  const p = localParts(ms)
  return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) - Math.floor(ms / 1000) * 1000
}

/** Epoch milliseconds for a wall-clock time in Memphis. */
export function fromLocal(year: number, month: number, day: number, hour = 0, minute = 0, second = 0): number {
  const guess = Date.UTC(year, month - 1, day, hour, minute, second)
  let ms = guess - zoneOffset(guess)
  ms = guess - zoneOffset(ms)
  return ms
}

/** Hours since local midnight, 0..24. */
export function localHour(ms: number): number {
  const p = localParts(ms)
  return p.hour + p.minute / 60 + (p.second + (ms % 1000) / 1000) / 3600
}

/** 0 = Sunday. */
export function localWeekday(ms: number): number {
  const p = localParts(ms)
  return new Date(Date.UTC(p.year, p.month - 1, p.day)).getUTCDay()
}

export function dayOfYear(ms: number): number {
  const p = localParts(ms)
  return Math.round((Date.UTC(p.year, p.month - 1, p.day) - Date.UTC(p.year, 0, 1)) / 86400000) + 1
}

const timeFormat = new Intl.DateTimeFormat('en-US', { timeZone: TIME_ZONE, hour: 'numeric', minute: '2-digit' })
const dateFormat = new Intl.DateTimeFormat('en-US', { timeZone: TIME_ZONE, weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' })
export const formatTime = (ms: number) => timeFormat.format(ms)
export const formatDate = (ms: number) => dateFormat.format(ms)
