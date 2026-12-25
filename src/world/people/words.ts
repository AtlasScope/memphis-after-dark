/** What is said about somebody under the pointer: where they are and what they are doing, never who they are. */
import { AREAS, people, type AreaId } from '../../city/people'
import type { Levers } from '../../city/levers'
import type { Someone } from './Stage'

const PLACE: Partial<Record<AreaId, string>> = { arena: 'near FedExForum', main: 'downtown', river: 'by the river', bridge: 'on Big River Crossing', north: 'near St. Jude', medical: 'in the Medical District', mudisland: 'on Mud Island', overton: 'in Overton Park', square: 'at Overton Square', cooper: 'in Cooper-Young', crosstown: 'at Crosstown', stax: 'near Stax', graceland: 'at Graceland' }
const where = (a: AreaId): string => PLACE[a] ?? `on ${AREAS[a].name}`

const DOING: readonly (readonly [test: RegExp, words: string])[] = [
  [/fish/, 'Fishing'],
  [/photo/, 'Taking a photograph'],
  [/two-step|sway|bounce|groove|hands up/, 'Dancing'],
  [/guitar|horn/, 'Playing in a band'],
  [/swing/, 'On a swing'],
  [/wheel/, 'Out in a wheelchair'],
  [/paddle/, 'Out on the water'],
  [/ride/, 'On a bicycle'],
  [/jog|run/, 'Out for a run'],
  [/push/, 'Out with a stroller'],
  [/lead/, 'Walking a dog'],
  [/lean/, 'Leaning on a railing'],
  [/sit/, 'Sitting down'],
  [/clap/, 'Listening to music'],
  [/call|phone/, 'On the phone'],
  [/drink/, 'Having a drink'],
  [/talk|laugh|greet/, 'Talking with friends'],
]

export function title(s: Someone): string {
  if (s.skeleton === 3) return `A dog ${where(s.area)}`
  const both = `${s.low} ${s.high}`
  for (const [test, words] of DOING) if (test.test(both)) return `${words} ${where(s.area)}`
  return `${s.speed > 0.4 ? 'Walking' : 'Standing'} ${where(s.area)}`
}

export function detail(s: Someone, ms: number, l: Readonly<Levers>): string {
  const n = people(s.area, ms, l)
  const round = n >= 1000 ? Math.round(n / 100) * 100 : n >= 100 ? Math.round(n / 10) * 10 : Math.round(n)
  const all = round > 4 ? ` About ${round.toLocaleString('en-US')} people are out ${where(s.area)} at this minute, an estimate.` : ''
  return `Simulated${s.speed > 0.4 ? `, at ${(s.speed * 2.237).toFixed(1)} mph` : ''}.${all}`
}
