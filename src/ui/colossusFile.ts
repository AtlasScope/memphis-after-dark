/** The file on Colossus: what has been said about it, by whom and when. Written by pipeline/models/colossus/facts.py. */
import { fromLocal } from '../core/time'

export type Standing = 'official' | 'court' | 'company_claim' | 'reported' | 'study' | 'alleged' | 'measured' | 'computed'

export interface Fact {
  id: string
  topic: string
  text: string
  status: Standing
  date: string
  source: string
  url: string
}

/** Something people disagree about, with the same room for either side. */
export interface Dispute {
  title: string
  sides: { who: string; text: string }[]
  /** Where the matter stands. */
  open: string
}

export interface Milestone {
  date: string
  text: string
  status: Standing
  url: string
}

export interface Series {
  data: [date: string, value: number][]
}

export interface ColossusFile {
  asOf: string
  names: string
  note: string
  status: Record<Standing, string>
  topics: Record<string, string>
  facts: Fact[]
  debate: Dispute[]
  timeline: Milestone[]
  series: { colossus1_it_power_mw: Series; colossus2_it_power_mw: Series }
}

/** Who stands behind a statement, in the words the desk prints. */
export const STANDING: Record<Standing, string> = {
  official: 'Public record',
  court: 'Court ruling',
  company_claim: 'Company statement',
  reported: 'Press report',
  study: 'Study or estimate',
  alleged: 'Allegation',
  measured: 'Measured for this city',
  computed: 'Calculated for this city',
}

/** Noon in Memphis on a day written "2026-10-30". */
export function noonOf(date: string): number {
  const [y, m, d] = date.split('-').map(Number)
  return fromLocal(y!, m!, d!, 12)
}

/** A value that holds until the next date it changes. Nothing before the first. */
export function valueAt(series: Series, ms: number): number {
  let v = 0
  for (const [date, value] of series.data) if (noonOf(date) <= ms) v = value
  return v
}

/** Place in the timeline of the last thing that had happened by the end of a day, -1 before the first. */
export function reached(timeline: readonly Milestone[], day: string): number {
  let i = -1
  while (i + 1 < timeline.length && timeline[i + 1]!.date <= day) i++
  return i
}
