/**
 * What is on in Memphis: events that keep an hour and have a place to see them from. The scene follows the same dates
 * (world/Festive.ts, gameNights.ts, rail.ts), so whoever goes there finds what the list promises.
 */
import { formatTime, fromLocal, localParts } from '../core/time'
import { tipOff } from './gameNights'
import type { Levers } from './levers'
import type { Source } from './places'
import { calls } from './rail'
import type { Basis, ViewSpec } from './types'

export interface Moment {
  ms: number
  /** The minute it goes by, where one should be there a little sooner to see it begin. */
  known?: number
  label: string
  basis: Basis
  /** Id of the place where it can be seen. */
  place?: string
  /** A better view of it than the usual one of that place. */
  view?: ViewSpec
  /** One true sentence about it, where the one about the place would miss the point. */
  text?: string
}

export const knownAs = (m: Moment): number => m.known ?? m.ms

type Day = readonly [year: number, month: number, day: number]

export interface Occasion {
  what: Omit<Moment, 'ms' | 'basis'>
  /** Every time it happens between two moments. */
  at: (from: number, to: number) => readonly number[]
  source: Source
}

const SATURDAY = 6

/** The same hour on every date from the first to the last, or on one weekday only. */
const every =
  (hour: number, minute: number, first: Day, last?: Day, weekday?: number) =>
  (from: number, to: number): number[] => {
    const out: number[] = []
    const p = localParts(from)
    for (let i = 0; ; i++) {
      const ms = fromLocal(p.year, p.month, p.day + i, hour, minute)
      if (ms >= to) return out
      const on = weekday === undefined || new Date(Date.UTC(p.year, p.month - 1, p.day + i)).getUTCDay() === weekday
      if (on && ms >= from && ms >= fromLocal(...first) && (!last || ms < fromLocal(last[0], last[1], last[2] + 1))) out.push(ms)
    }
  }

const once = (ms: number) => (from: number, to: number) => (ms >= from && ms < to ? [ms] : [])

/** Home games of the season whose schedule is published. */
const tipOffs = (from: number, to: number): number[] =>
  every(
    12,
    0,
    [2026, 10, 1],
    [2027, 4, 30],
  )(from - 86400000, to).flatMap((noon) => {
    const p = localParts(noon)
    const hour = tipOff(p)
    const ms = hour === null ? 0 : fromLocal(p.year, p.month, p.day, Math.floor(hour), Math.round((hour % 1) * 60))
    return ms >= from && ms < to ? [ms] : []
  })

export const OCCASIONS: readonly Occasion[] = [
  {
    what: { label: 'The Peabody ducks go up to the roof', place: 'peabody' },
    at: every(17, 0, [1982, 1, 1]),
    source: { name: 'The Peabody Memphis', url: 'https://peabodymemphis.com/peabody-ducks' },
  },
  {
    what: { label: 'The Peabody ducks come down to the fountain', place: 'peabody' },
    at: every(11, 0, [1982, 1, 1]),
    source: { name: 'The Peabody Memphis', url: 'https://peabodymemphis.com/peabody-ducks' },
  },
  {
    what: { label: 'The last light show of the night on the M bridge', place: 'm-bridge' },
    at: every(22, 30, [2018, 10, 27]),
    source: { name: 'Signify, Mighty Lights', url: 'https://www.signify.com/en-us/blog/archive/showcase/mighty-lights' },
  },
  {
    what: {
      label: 'Fireworks over AutoZone Park',
      place: 'autozone-park',
      view: { from: [1190, -440, 46], to: [1040, -250, 78], fov: 58 },
      text: 'On Saturdays at eight while the ballpark is lit up for the holidays, until January 3.',
    },
    at: every(20, 0, [2026, 11, 21], [2027, 1, 3], SATURDAY),
    source: { name: 'Memphis Redbirds, Deck the Diamond', url: 'https://www.milb.com/memphis/events/deck-the-diamond/calendar' },
  },
  {
    what: { label: 'Tip-off at FedExForum', place: 'fedexforum' },
    at: tipOffs,
    source: { name: 'NBA schedule', url: 'https://www.nba.com/grizzlies/schedule' },
  },
  {
    what: {
      label: 'A record drops at Beale and Second',
      place: 'beale-street',
      view: { from: [690, -592, 30], to: [599, -561, 29], fov: 46 },
      text: 'A giant record comes down at midnight, in place of the disco ball of earlier years.',
    },
    at: once(fromLocal(2027, 1, 1)),
    source: { name: 'Downtown Memphis', url: 'https://downtownmemphis.com/events/new-years-eve-on-beale-street' },
  },
  {
    what: { label: 'The Liberty Bowl kicks off', place: 'liberty-stadium', text: 'LSU plays Iowa State. It is the 68th time this game is held.' },
    at: once(fromLocal(2027, 1, 2, 18, 30)),
    source: { name: 'LSU Athletics', url: 'https://lsusports.net/news/2026/12/06/lsu-to-face-iowa-state-in-2027-liberty-bowl' },
  },
]

/** The timetable of 2026; the hours of earlier years were different. */
const TIMETABLE = fromLocal(2026, 1, 1)

/** Along the platform from its south end, with the M bridge far behind; the front of the station is on the other side. */
const PLATFORM: ViewSpec = { from: [4, -1562, 43], to: [36, -1430, 36], fov: 50 }

/** The City of New Orleans as it comes in, not as it is printed: it can be late, and in the winter of 2027 there is work on the line. */
const trains = (from: number, to: number): Moment[] =>
  calls(from, to)
    .filter((c) => c.arrives >= TIMETABLE)
    .map((c) => ({
      // Early enough to see it roll along the platform.
      ms: c.arrives - 30000,
      known: c.arrives,
      label: c.number === '58' ? 'The night train to Chicago comes in' : 'The morning train to New Orleans comes in',
      basis: 'simulated',
      place: 'central-station',
      view: PLATFORM,
      text: `Amtrak's City of New Orleans, once a day each way. It stays until ${formatTime(c.leaves)}.`,
    }))

/** Everything between two moments, in order. */
export function occasions(from: number, to: number): Moment[] {
  const out = trains(from, to)
  for (const { what, at } of OCCASIONS) for (const ms of at(from, to)) out.push({ ...what, ms, basis: 'simulated' })
  return out.sort((a, b) => a.ms - b.ms)
}

/** What a date puts on the desk by itself: from four in the afternoon until three, the last night of the year needs no lever. */
export function eventOn(ms: number): Levers['event'] {
  // Four in the afternoon in Memphis is two hours before midnight in Greenwich.
  const d = new Date(ms + 2 * 3600000)
  return d.getUTCMonth() === 0 && d.getUTCDate() === 1 && d.getUTCHours() < 11 && d.getUTCFullYear() > 2010 ? 'newyear' : 'none'
}
