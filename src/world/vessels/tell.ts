/** What to say about a vessel: who she is, what she pushes, where she is bound, and how we know. */
import { formatDate } from '../../core/time'
import type { Basis } from '../../city/types'
import { recordedAt, type Boat, type Choice, type RawVessel } from '../../sim/river'
import { count } from '../../sim/tow'
import type { Hull } from './Yard'

const KINDS: Record<string, string> = {
  towboat: 'Towboat',
  harbour: 'Harbor tug',
  tender: 'Coast Guard buoy tender',
  dredge: 'Dredge',
  cruise: 'River cruise ship',
  excursion: 'Excursion riverboat',
  pleasure: 'Pleasure boat',
  patrol: 'Patrol boat',
}
export const mph = (v: number): number => Math.round(v * 2.23694)
const kindOf = (raw: RawVessel): string => (raw.kind === 'harbour' && raw.model === 'cruiser' ? 'Crew boat' : KINDS[raw.kind]!)

export function titleOf(hull: Hull): string {
  if (hull.raw.kind === 'excursion') return `${hull.name} riverboat`
  return hull.name || kindOf(hull.raw)
}

/** The day a recording was made, as people write it. */
export const recordedOn = (choice: Choice): string => formatDate(recordedAt(choice))

/** The dredge is at work on days when the far end of her pipe was recorded too. */
export const worksHere = (boat: Boat): boolean => boat.raw.kind === 'dredge' && boat.day.vessels.some((v) => v.model === 'pontoon')

export function describe(boat: Boat, hull: Hull, choice: Choice, changed: boolean): { title: string; detail: string; basis: Basis } {
  const { raw } = boat
  if (worksHere(boat)) {
    const what =
      raw.model === 'pontoon'
        ? 'The far end of the floating pipe through which the dredge Hurley gives the sand back to the river.'
        : 'Dredge of the Corps of Engineers, hauling herself up a bar to cut the channel through it. The floating pipe behind her carries the sand aside.'
    return { title: titleOf(hull), detail: `${what} Recorded on ${recordedOn(choice)}.`, basis: 'observed' }
  }
  const speed = Math.hypot(boat.at.ve, boat.at.vn)
  const kind = kindOf(raw)
  const parts: string[] = []
  const tow = hull.tow
  const load = tow ? `${count(tow.barges.length)} ${tow.barges[0]!.kind === 'tank' ? 'tank barge' : 'barge'}${tow.barges.length === 1 ? '' : 's'}` : ''
  const way = raw.way ? (raw.way > 0 ? 'Northbound' : 'Southbound') : ''
  const rest = raw.kind === 'excursion' || raw.kind === 'cruise' || raw.kind === 'tender' ? 'tied up' : raw.way ? 'waiting' : 'at rest'
  if (speed < 0.35) parts.push(`${hull.name ? kind : 'She is'} ${rest}${load ? ` with ${load}` : ''}.`)
  else {
    const pace = mph(speed) < 1 ? 'barely moving' : `${mph(speed)} mile${mph(speed) === 1 ? '' : 's'} an hour`
    parts.push(`${way || kind}${load ? ` with ${load}` : way && raw.kind === 'towboat' ? ' without barges' : ''}, ${pace}.`)
  }
  if (tow && tow.barges.length > 5) parts.push(tow.barges.length >= 15 ? `The tow is ${Math.round(((tow.reach + hull.astern) * 3.28084) / 50) * 50} feet long.` : '')
  parts.push(`Recorded on ${recordedOn(choice)}${changed ? '; lane and speed follow the river stage you set' : ''}.`)
  if (tow?.barges.length) parts.push(raw.tow!.basis === 'sent' ? 'Size of the tow from her own broadcast.' : 'The size of the tow is typical, not recorded.')
  return { title: titleOf(hull), detail: parts.filter(Boolean).join(' '), basis: changed ? 'simulated' : 'observed' }
}

/** Barges at anchor are not in any record; an aerial photograph shows them. */
export function describeRaft(owner: string, barges: number, kind: string): { title: string; detail: string; basis: Basis } {
  const what = kind === 'tank' ? 'tank barge' : kind === 'deck' ? 'deck barge' : 'covered or open barge'
  return {
    title: `${owner} fleet`,
    detail: `${count(barges)[0]!.toUpperCase()}${count(barges).slice(1)} ${what}${barges === 1 ? '' : 's'} moored here, waiting for a tow. Places and colors as in the aerial photograph of June 2025.`,
    basis: 'reconstructed',
  }
}
