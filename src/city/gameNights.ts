/**
 * Evenings at the arena and the ballpark, and the light the two buildings put on for them. A pure function of the clock:
 * the home games of the Memphis Grizzlies in 2026-27 come from the published schedule, other seasons follow its rhythm.
 */
import { smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { fromLocal, localParts, type LocalParts } from '../core/time'
import type { Levers } from './levers'

/** Buildings whose SHOW parts follow the evening; the names stand in peabody.area.json, music.overton.area.json, music.stadium.area.json, music.clark.area.json and airport.area.json. */
export type ShowName = 'arena' | 'ballpark' | 'stadium' | 'shell' | 'crown' | 'terminal'

/** Tip-offs at FedExForum in the season 2026-27, Memphis time: month, day, hour. */
const HOME_2026: readonly (readonly [number, number, number])[] = [
  [10, 21, 19], [10, 31, 19], [11, 2, 19], [11, 4, 19], [11, 6, 19], [11, 11, 19], [11, 14, 19], [11, 19, 19], [11, 25, 19], [11, 29, 15], [12, 8, 20.5],
  [12, 12, 16], [12, 14, 19], [12, 16, 19], [12, 18, 19], [12, 20, 15], [12, 23, 19], [12, 29, 19], [1, 10, 17], [1, 12, 19], [1, 16, 19], [1, 18, 18.5],
  [1, 25, 19], [2, 3, 19], [2, 6, 16.5], [2, 8, 19], [2, 10, 19], [2, 12, 19], [2, 15, 19], [2, 17, 19], [2, 18, 19], [2, 27, 19], [3, 6, 19], [3, 8, 19],
  [3, 15, 19], [3, 20, 19], [3, 22, 19], [3, 25, 19], [3, 30, 19], [4, 6, 19], [4, 7, 19],
]
const DATES = new Map(HOME_2026.map(([m, d, h]) => [m * 100 + d, h]))
/** The arena opened in September 2004. */
const FIRST_SEASON = 2004
/** Hours a game lasts, and how long the building stays bright around it. */
const GAME = 2.4
const BEFORE = 2.25
const AFTER = 1.2

/** Hour of the tip-off on a day, or null when the arena is quiet. */
export function tipOff(p: Pick<LocalParts, 'year' | 'month' | 'day'>, event: Levers['event'] = 'none'): number | null {
  const md = p.month * 100 + p.day
  const season = p.month >= 7 ? p.year : p.year - 1
  const known = season === 2026 ? DATES.get(md) : undefined
  if (known !== undefined) return known
  if (event === 'grizzlies') return 19
  if (season === 2026 || season < FIRST_SEASON || (md > 412 && md < 1021)) return null
  return hash01(Math.round(Date.UTC(p.year, p.month - 1, p.day) / 86400000), season, 5) < 41 / 174 ? 19 : null
}

/** How much of its evening dress the arena wears at a moment: 0.3 on a quiet night, 1 from two hours before a game. */
export function arenaLight(ms: number, event: Levers['event'] = 'none'): number {
  const p = localParts(ms)
  let h = p.hour + p.minute / 60 + p.second / 3600
  // The small hours belong to the evening before.
  const day = h < 5 ? localParts(ms - 6 * 3600000) : p
  if (h < 5) h += 24
  const start = tipOff(day, event)
  const game = start === null ? 0 : smoothstep(start - BEFORE, start - BEFORE + 0.4, h) * (1 - smoothstep(start + GAME + AFTER, start + GAME + AFTER + 0.5, h))
  return 0.3 * (1 - smoothstep(25, 26, h)) * (1 - game) + game
}

/**
 * Stage light of the Overton Park Shell. Its free concerts of 2026 ran from 9 May to 27 June and from 4 September to
 * 11 October; Thursday to Saturday at half past seven is the usual rhythm. One colour flows slowly into the next.
 */
function shellLight(ms: number): [number, number, number, number] {
  const p = localParts(ms)
  const md = p.month * 100 + p.day
  const weekday = new Date(Date.UTC(p.year, p.month - 1, p.day)).getUTCDay()
  const h = p.hour + p.minute / 60 + p.second / 3600
  const season = (md >= 509 && md <= 627) || (md >= 904 && md <= 1011)
  const on = season && weekday >= 4 ? smoothstep(19.4, 19.6, h) * (1 - smoothstep(22, 22.2, h)) : 0
  const tone = (shift: number) => 1 + 0.7 * Math.cos(ms / 19000 + shift)
  return [tone(0), 0.5 * tone(4.2), 1.25 * tone(2.1), on]
}

/**
 * The crown of Clark Tower, relit in December 2021 with lamps that "can do green, pink, red" for holidays and causes.
 * Which colour burns on which evening is a guess: red and green by turns at Christmas, pink in October, else white.
 */
function crownLight(ms: number, lamps: number): [number, number, number, number] {
  const p = localParts(ms)
  const md = p.month * 100 + p.day
  if (md >= 1126 || md <= 106) {
    const red = smoothstep(-0.25, 0.25, Math.sin(ms / 9500))
    return [0.15 + 3.6 * red, 1.33 - 1.08 * red, 0.2 - 0.1 * red, lamps]
  }
  return p.month === 10 ? [1.9, 0.65, 1.3, lamps] : [1.06, 0.99, 0.9, lamps]
}

/** Colour and level of a programme, for `uShow` in the solid shader. floodlit: whether there is a game at the ballpark or the stadium, 0 to 1. */
export function showLight(name: ShowName, ms: number, lamps: number, floodlit: number, event: Levers['event'] = 'none'): [number, number, number, number] {
  if (name === 'ballpark' || name === 'stadium') return [1, 1, 1, floodlit]
  if (name === 'shell') return shellLight(ms)
  if (name === 'crown') return crownLight(ms, lamps)
  // Yellow lamps under the white umbrellas of the airport terminal.
  if (name === 'terminal') return [1.32, 0.97, 0.36, lamps]
  return [1.36, 0.94, 0.52, lamps * arenaLight(ms, event)]
}

/** Whether the audience is in its seats, or its cars on the decks beside, by day as well as under lamps. */
export function crowded(name: ShowName, ms: number, floodlit: number, event: Levers['event'] = 'none'): boolean {
  return (name === 'arena' ? arenaLight(ms, event) : showLight(name, ms, 1, floodlit, event)[3]) > 0.5
}

/** The next game after a moment, for a line of text or a scenario. */
export function nextGame(ms: number): number | null {
  for (let i = 0; i < 200; i++) {
    const p = localParts(ms + i * 86400000)
    const h = tipOff(p)
    if (h === null) continue
    const at = fromLocal(p.year, p.month, p.day, Math.floor(h), Math.round((h % 1) * 60))
    if (at > ms) return at
  }
  return null
}
