/** Everything the desk prints: times, dates, levels and speeds, always in Memphis time and local units. */
import type { Basis } from '../city/types'
import { localParts, localWeekday } from '../core/time'

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'] as const
const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'] as const
const MINUS = '\u2212'
const two = (n: number) => String(n).padStart(2, '0')

export interface ClockFace {
  /** "7:42" */
  time: string
  /** "pm" */
  half: 'am' | 'pm'
  /** "05" */
  seconds: string
}

export function clockFace(ms: number): ClockFace {
  const p = localParts(ms)
  return { time: `${p.hour % 12 || 12}:${two(p.minute)}`, half: p.hour < 12 ? 'am' : 'pm', seconds: two(p.second) }
}

/** "7:42 pm", "noon" and "midnight" on the dot. */
export function timeText(ms: number, words = false): string {
  const c = clockFace(ms)
  if (words && c.time === '12:00') return c.half === 'pm' ? 'noon' : 'midnight'
  return `${c.time} ${c.half}`
}

/** "7:42:05 pm", for precise scrubbing. */
export function preciseTime(ms: number): string {
  const c = clockFace(ms)
  return `${c.time}:${c.seconds} ${c.half}`
}

/** "Thu, Dec 24", with the year when it is not `thisYear`. */
export function shortDate(ms: number, thisYear?: number): string {
  const p = localParts(ms)
  const base = `${DAYS[localWeekday(ms)]!.slice(0, 3)}, ${MONTHS[p.month - 1]!.slice(0, 3)} ${p.day}`
  return p.year === thisYear ? base : `${base}, ${p.year}`
}

/** "Dec 24", for lists that name the year elsewhere. */
export function dayText(ms: number): string {
  const p = localParts(ms)
  return `${MONTHS[p.month - 1]!.slice(0, 3)} ${p.day}`
}

/** "December 24, 2026", or "December 24" when the year is `thisYear`. */
export function plainDate(ms: number, thisYear?: number): string {
  const p = localParts(ms)
  return `${MONTHS[p.month - 1]} ${p.day}${p.year === thisYear ? '' : `, ${p.year}`}`
}

/** "Thursday, December 24, 2026" */
export const longDate = (ms: number): string => `${DAYS[localWeekday(ms)]}, ${plainDate(ms)}`

/** "7:42 pm, Thursday, December 24, 2026", as spoken by the live region and the tape. */
export const momentText = (ms: number): string => `${timeText(ms)}, ${longDate(ms)}`

export const monthName = (month: number, short = false): string => (short ? MONTHS[month - 1]!.slice(0, 3) : MONTHS[month - 1]!)

/** A number with a real minus sign and thousands separators. */
export function figure(n: number, digits = 0): string {
  const s = Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
  return n < 0 && Number(s.replaceAll(',', '')) !== 0 ? MINUS + s : s
}

export const feet = (n: number, digits = 1): string => `${figure(n, digits)} ft`

/** Straight quotes and apostrophes from data files, set as a printer would. */
export const curly = (text: string): string =>
  text
    .replace(/"([^"]*)"/gu, '\u201c$1\u201d')
    .replace(/(\w)'/gu, '$1\u2019')
    .replace(/(^|\s)'(?=n\u2019|\d0s)/gu, '$1\u2019')

/** Heights in the models' texts are in metres; the desk speaks feet. */
const inFeet = (metres: number): string => {
  const ft = metres * 3.28084
  return figure(ft < 100 ? Math.round(ft) : Math.round(ft / 5) * 5)
}

/** Words the city's texts spell in more than one way, and how Memphis writes them. Names with a capital stay as they are. */
const LOCAL: readonly (readonly [from: RegExp, to: string | ((...parts: string[]) => string)])[] = [
  [new RegExp(`\\b(\\d{1,2}) (${MONTHS.join('|')})( \\d{4})?\\b`, 'gu'), (_, day, month, year) => `${month} ${day}${year ? `,${year}` : ''}`],
  [/\b(\d+(?:\.\d+)?) (?:metres?|meters?|m)\b(?!\/)/gu, (_, n) => `${inFeet(Number(n))} feet`],
  [/\bthree metres\b/gu, 'ten feet'],
  [/\b([Ss])toreys\b/gu, '$1tories'],
  [/\b([Ss])torey\b/gu, '$1tory'],
  [/(?<!mud |sand )\bflats\b/gu, 'apartments'],
  [/\bFlats\b/gu, 'Apartments'],
  [/\b(colo)u(red|rs?)\b/gu, '$1$2'],
  [/\bgrey\b/gu, 'gray'],
  [/\bcentre\b/gu, 'center'],
  [/\btheatre\b/gu, 'theater'],
  [/\borganisation/gu, 'organization'],
  [/\b(to|up|down|back|after|north|south|east|west)wards\b/gu, '$1ward'],
  [/\b(north|south)-(east|west)/gu, '$1$2'],
  [/\btravell(?=ing|ed|er)/gu, 'travel'],
  [/\b([Tt])he lift\b/gu, '$1he elevator'],
  [/(?<=\w )round (?=an? |the |them\b|lawns\b)/gu, 'around '],
  [/\baerials\b/gu, 'antennas'],
  [/\b([Mm])odelled\b/gu, '$1odeled'],
  [/\bat the pavement\b/gu, 'at the sidewalk'],
  [/\b([Rr])ailway station\b/gu, (_, r) => `${r === 'R' ? 'T' : 't'}rain station`],
  [/\b([Cc])ar park\b/gu, (_, c) => `${c === 'C' ? 'P' : 'p'}arking lot`],
  [/\b(\d[\d.,]*) (million|billion) dollars\b/gu, (_, n, unit) => `$${n} ${unit}`],
]

/** What the systems of the city say, set the way the desk sets it: "6:41 am", "1,600 feet", "May 8, 1925". */
export const house = (text: string): string =>
  LOCAL.reduce((t, [from, to]) => (typeof to === 'string' ? t.replace(from, to) : t.replace(from, to)), curly(text))
    .replace(/(\d)\s?([AP])M\b/gu, (_, digit: string, half: string) => `${digit} ${half.toLowerCase()}m`)
    // The map writes its interstates "I 40".
    .replace(/\bI (?=\d{2,3}\b)/gu, 'I-')
    .replace(/\b(\d)(\d{3})(?= (?:feet|ft|miles|mph|people|tons|passengers|seats|barges|MW)\b)/gu, '$1,$2')

/** A name as the map gives it. Where a building has two, the map keeps them as "Holiday Inn;School of Hospitality". */
export const named = (text: string): string => curly(text).replace(/;(?=\S)/gu, ', ').replace(/ {2,}/gu, ' ')

/** What is told of a thing without the word that the sign beside it says anyway: "Simulated: parked, visitors." */
export const unsigned = (text: string, basis?: string): string => {
  if (!basis || !text.toLowerCase().startsWith(basis)) return text
  const rest = text.slice(basis.length).replace(/^[\s:,.]+/u, '')
  return rest.charAt(0).toUpperCase() + rest.slice(1)
}

const PACE = String.raw`(?:running )?(?:at )?\d[\d.,]* (?:mph|miles an hour)`
/** The same without how fast it goes, where the speed has a place of its own. */
export const unpaced = (text: string): string =>
  text
    .replace(new RegExp(String.raw`(^|\. )${PACE}\.(?: |$)`, 'giu'), '$1')
    .replace(new RegExp(String.raw`, ${PACE}(?=[.,;]|$)`, 'giu'), '')
    .trim()

/** Running text in which no figure is parted from its unit at the end of a line, nor a pair of figures: "6 ft", "9 to 3". */
export const tied = (text: string): string =>
  text.replace(/(\d) (?=(?:ft|feet|miles?|am|pm|MW|mph|percent|tons|pounds|ounces)\b)/gu, '$1\u00a0').replace(/(\d) to (?=\d)/gu, '$1\u00a0to\u00a0')

/** Scene seconds per real second, slowest reverse first. */
export const SPEEDS = [-600, -60, 1, 10, 60, 600, 3600] as const
export type Speed = (typeof SPEEDS)[number]

const SPEED_TEXT: Record<number, [short: string, long: string]> = {
  [-600]: [`${MINUS}10 min/s`, 'Backwards, 10 minutes a second'],
  [-60]: [`${MINUS}1 min/s`, 'Backwards, 1 minute a second'],
  1: ['Real time', 'Real time'],
  10: ['10\u00d7', '10 times real time'],
  60: ['1 min/s', '1 minute a second'],
  600: ['10 min/s', '10 minutes a second'],
  3600: ['1 h/s', '1 hour a second'],
}

export function speedShort(rate: number): string {
  return SPEED_TEXT[rate]?.[0] ?? `${figure(rate)}\u00d7`
}

export function speedLong(rate: number): string {
  return SPEED_TEXT[rate]?.[1] ?? (rate < 0 ? `Backwards, ${figure(-rate)} times real time` : `${figure(rate)} times real time`)
}

/** The next step along the shuttle; from an odd speed it lands on the nearest printed one. */
export function shiftSpeed(rate: number, by: 1 | -1): Speed {
  let i = SPEEDS.indexOf(rate as Speed)
  if (i < 0) {
    const above = SPEEDS.findIndex((s) => s > rate)
    i = above < 0 ? SPEEDS.length - 1 : by > 0 ? above - 1 : above
  }
  return SPEEDS[Math.min(SPEEDS.length - 1, Math.max(0, i + by))]!
}

/** What a number or a movement rests on, in one word. */
export const BASIS: Record<Basis, { word: string; meaning: string }> = {
  observed: { word: 'Observed', meaning: 'A dated record: a gauge reading, a count, a published figure.' },
  live: { word: 'Live', meaning: 'Read from a public service a moment ago.' },
  reconstructed: { word: 'Reconstructed', meaning: 'Put together from published facts: a timetable, a report, dated photographs.' },
  simulated: { word: 'Simulated', meaning: 'Computed here from typical patterns, not measured.' },
}

/** What stands behind a number: the word for it and the note, unless the note begins with that word itself. */
export function grounds(basis: Basis, note = ''): string {
  const { word } = BASIS[basis]
  if (note.toLowerCase().startsWith(word.toLowerCase())) return house(note)
  return note ? `${word}. ${house(note)}` : `${word}.`
}

/** Splits "4,310 vehicles an hour" into its figure and the words after it, so a strip can set them in two sizes. */
export function splitValue(value: string): { figure: string; unit: string } {
  // In a sentence it is "no train" and "one train"; under a row of figures it is a figure.
  const word = /^(no|one) (\S+)$/iu.exec(value.trim())
  if (word) return word[1]!.toLowerCase() === 'no' ? { figure: '0', unit: word[2]!.replace(/s?$/u, 's') } : { figure: '1', unit: word[2]! }
  const m = /^\s*([-\u2212+<>~]?\s?\d[\d.,:]*(?:\s?%)?)\s*(.*)$/u.exec(value)
  return m ? { figure: m[1]!.replace(/\s+/gu, ''), unit: m[2]!.trim() } : { figure: value.trim(), unit: '' }
}

const POINTS = ['north', 'north-northeast', 'northeast', 'east-northeast', 'east', 'east-southeast', 'southeast', 'south-southeast'] as const
const POINTS_2 = ['south', 'south-southwest', 'southwest', 'west-southwest', 'west', 'west-northwest', 'northwest', 'north-northwest'] as const

/** "southwest" for 225 degrees. */
export function compass(degrees: number): string {
  const i = Math.round((((degrees % 360) + 360) % 360) / 22.5) % 16
  return i < 8 ? POINTS[i]! : POINTS_2[i - 8]!
}

export const mph = (metresPerSecond: number): number => metresPerSecond * 2.236936

/** "in 25 min", "2 h ago", "now". */
export function fromNow(ms: number, now: number): string {
  const min = Math.round((ms - now) / 60000)
  if (Math.abs(min) < 1) return 'now'
  const n = Math.abs(min)
  const text = n < 60 ? `${n} min` : n < 2880 ? `${Math.floor(n / 60)} h${n < 600 && n % 60 ? ` ${n % 60} min` : ''}` : `${Math.round(n / 1440)} days`
  return min > 0 ? `in ${text}` : `${text} ago`
}

/** "600 ft" or "2.4 miles" */
export function distance(metres: number): string {
  const ft = metres * 3.28084
  return ft < 2000 ? `${figure(Math.round(ft / 50) * 50)} ft` : `${figure(metres / 1609.344, 1)} miles`
}
