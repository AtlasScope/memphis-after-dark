/**
 * Evenings and events that can be put on the desk. Each one says what it is, where it starts and what it changes,
 * and names the source of every claim it makes.
 */
import { fromLocal, localParts } from '../core/time'
import { eventOn, type Moment } from './calendar'
import { openingMoment, sunCrossing } from './evening'
import { DEFAULT_LEVERS, RECORD_LOW, type Levers } from './levers'
import type { Source } from './places'
import { POWER_SCENARIOS, stormSpans } from './powerStories'
import type { ViewSpec } from './types'

export type { Moment } from './calendar'

/**
 * simulation: computed from typical patterns. reconstruction: a dated event rebuilt from sources.
 * observation: a dated record shown as it was measured. live: read from a public service a moment ago, see src/app/live.ts.
 */
export type ScenarioKind = 'simulation' | 'reconstruction' | 'observation' | 'live'

/** Levers that hold from one moment to another. */
export interface Span {
  from: number
  until: number
  levers: Partial<Levers>
}

export interface Scenario {
  id: string
  title: string
  /** Short enough for a tape label. */
  tag: string
  kind: ScenarioKind
  /** When it happened, or when it plays. */
  when: string
  /** One or two plain, true sentences. */
  text: string
  /** The moment it opens on. `now` is the visitor's own time. */
  at(now: number): number
  /** Scene seconds per real second to start with. */
  rate: number
  /** Changes that hold for as long as the scenario is on. */
  levers: Partial<Levers>
  /** Changes tied to the calendar, so that winding the tape back undoes them. Later spans win. */
  spans?: readonly Span[]
  view: ViewSpec
  /** Points worth jumping to, on the tape and in the list. `now` as above, for evenings that move with the calendar. */
  moments?: (now: number) => readonly Moment[]
  sources: readonly Source[]
}

const NWS: Source = { name: 'National Weather Service, Memphis gauge', url: 'https://water.noaa.gov/gauges/MEMT1' }

const HOUR = 3600000
const DAY = 24 * HOUR

export const SCENARIOS: readonly Scenario[] = [
  {
    id: 'tonight',
    title: 'Tonight',
    tag: 'Tonight',
    kind: 'simulation',
    when: 'Today, from blue hour',
    text: 'An ordinary evening on today\u2019s date. Sun, moon and stars are where they are over Memphis; the traffic is what a day like this usually brings.',
    at: openingMoment,
    rate: 1,
    levers: {},
    view: { from: [-440, 330, 8], to: [-110, 930, 68], fov: 40 },
    sources: [],
  },
  {
    id: 'crack',
    title: 'The crack',
    tag: 'The crack, 2021',
    kind: 'reconstruction',
    when: 'May 11 to August 2, 2021',
    text: 'On May 11, 2021 inspectors found the steel beam that ties an arch of the I-40 bridge together cracked most of the way through. It took 83 days until every lane was open again. The river closed too, and when it opened on May 14, 62 boats with 1,058 barges were waiting.',
    at: () => fromLocal(2021, 5, 12, 20, 14),
    rate: 1,
    levers: {},
    spans: [
      { from: fromLocal(2021, 5, 11, 14), until: fromLocal(2021, 8, 2, 13), levers: { i40: false } },
      { from: fromLocal(2021, 5, 11, 16, 17), until: fromLocal(2021, 5, 14, 10, 2), levers: { riverClosed: true } },
    ],
    view: { from: [-480, 380, 70], to: [-100, 920, 40], fov: 46 },
    moments: () => [
      { ms: fromLocal(2021, 5, 11, 14), label: 'The I-40 bridge closes that afternoon', basis: 'reconstructed' },
      { ms: fromLocal(2021, 5, 11, 16, 17), label: 'The last tow passes under the bridge', basis: 'observed' },
      { ms: fromLocal(2021, 5, 14, 10, 2), label: 'The first tow passes again, after 66 hours', basis: 'observed' },
      { ms: fromLocal(2021, 8, 2, 13), label: 'The last lanes of the bridge open again', basis: 'reconstructed' },
    ],
    sources: [
      { name: 'Hernando de Soto Bridge (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Hernando_de_Soto_Bridge' },
      { name: 'gCaptain, May 14, 2021', url: 'https://gcaptain.com/mississippi-river-reopens-to-vessel-traffic-in-memphis-as-backed-up-barges-top-1000' },
      { name: 'WREG, August 2, 2021', url: 'https://digital-release.wreg.com/?p=967879' },
      { name: 'MarineCadastre vessel positions, May 2021', url: 'https://hub.marinecadastre.gov/' },
    ],
  },
  {
    id: 'high-water',
    title: 'High water',
    tag: 'High water, 2011',
    kind: 'observation',
    when: 'May 10, 2011',
    text: 'The river crested at 48.03 feet, second only to 1937. Water stood on Riverside Drive, in Tom Lee Park and at the foot of Beale Street; the clubs up the hill stayed dry.',
    at: () => fromLocal(2011, 5, 10, 19, 12),
    rate: 1,
    levers: {},
    spans: [{ from: fromLocal(2011, 5, 9), until: fromLocal(2011, 5, 12), levers: { stage: 48.03 } }],
    view: { from: [-300, -900, 60], to: [330, -330, 14], fov: 50 },
    moments: () => [{ ms: fromLocal(2011, 5, 10, 19, 12), label: 'The crest, 48.03 feet', basis: 'observed' }],
    sources: [
      NWS,
      { name: 'National Weather Service, 2011 flood', url: 'https://www.weather.gov/meg/2011riverflooding' },
      { name: 'NPR', url: 'https://www.npr.org/2011/05/10/136162033/memphis-music-landmarks-spared-from-flooding' },
    ],
  },
  {
    id: 'low-water',
    title: 'Low water',
    tag: 'Low water, 2023',
    kind: 'observation',
    when: 'October 17, 2023',
    text: 'The lowest river ever measured at Memphis: 12.06 feet below the gauge zero, 60 feet lower than in the flood of 2011. Towboats pushed fewer barges, loaded lighter.',
    at: () => fromLocal(2023, 10, 17, 17, 50),
    rate: 1,
    levers: {},
    spans: [{ from: fromLocal(2023, 10, 17), until: fromLocal(2023, 10, 18), levers: { stage: RECORD_LOW } }],
    view: { from: [-60, -420, 40], to: [330, -40, 2], fov: 50 },
    moments: () => [{ ms: fromLocal(2023, 10, 17, 17, 50), label: 'The record low, \u221212.06 feet', basis: 'observed' }],
    sources: [
      NWS,
      { name: 'National Integrated Drought Information System', url: 'https://www.drought.gov/watersheds/mississippi-river-dashboard/drought-lower-mississippi' },
      { name: 'WorldAtlas, on the tows of that fall', url: 'https://www.worldatlas.com/rivers/the-year-the-mississippi-hit-its-lowest-level-ever.html' },
    ],
  },
  {
    id: 'night-launch',
    title: 'Night launch',
    tag: 'Night launch',
    kind: 'reconstruction',
    when: 'December 21, 2026, from 9:45 pm',
    text: 'An ordinary Monday night, flown again from the aircraft\u2019s own position reports: 155 FedEx aircraft landed before two in the morning, changed their loads and took off again before seven. Only where each one parked is worked out.',
    at: () => fromLocal(2026, 12, 21, 22, 36),
    rate: 10,
    levers: {},
    view: { from: [7850, -10120, 120], to: [7480, -8600, 90], fov: 48 },
    moments: () => [
      { ms: fromLocal(2026, 12, 22, 0, 10), label: 'The most landings of the night: nineteen in twenty minutes', basis: 'observed' },
      { ms: fromLocal(2026, 12, 22, 2), label: 'About 140 freighters stand at the hub together', basis: 'reconstructed' },
      { ms: fromLocal(2026, 12, 22, 4, 30), label: 'The most take-offs of the night: thirty in twenty minutes', basis: 'observed' },
    ],
    sources: [{ name: 'adsb.lol, aircraft positions recorded in December 2026', url: 'https://github.com/adsblol/globe_history_2026' }],
  },
  {
    id: 'string-of-lights',
    title: 'A string of lights',
    tag: 'String of lights, 2021',
    kind: 'reconstruction',
    when: 'May 6, 2021',
    text: 'People downtown and in Midtown posted pictures of a string of lights crossing a clear sky. They were probably Starlink satellites launched a few days before. Path and time are rebuilt from sightings elsewhere; how bright they were is assumed.',
    at: () => fromLocal(2021, 5, 6, 21, 32),
    rate: 1,
    levers: { weather: 'clear', windFrom: 40, windSpeed: 1 },
    view: { from: [-60, -640, 24], to: [-647, 146, 218], fov: 60 },
    moments: () => [
      { ms: fromLocal(2021, 5, 6, 21, 40), label: 'About forty of the lights in view at once', basis: 'reconstructed' },
      { ms: fromLocal(2021, 5, 6, 21, 55) + 35000, label: 'A second string climbs in the northwest', basis: 'reconstructed' },
    ],
    sources: [
      { name: 'WREG, May 7, 2021', url: 'https://digital-release.wreg.com/news/aliens-over-memphis-not-quite/' },
      { name: 'SeeSat-L, sixty of them timed in New Jersey that morning', url: 'https://www.satobs.org/seesat/May-2021/0028.html' },
      { name: 'Airport weather reports, Iowa Environmental Mesonet', url: 'https://mesonet.agron.iastate.edu/request/download.phtml?network=TN_ASOS' },
    ],
  },
  {
    id: 'station',
    title: 'The space station overhead',
    tag: 'Space station',
    kind: 'simulation',
    when: 'December 29, 2026, before sunrise',
    text: 'The International Space Station climbs out of the northwest, passes almost straight overhead and goes down in the southeast, all in under seven minutes. Follow it, and the camera looks along. The orbit is the one NASA published on December 18; the clear sky is assumed.',
    at: () => fromLocal(2026, 12, 29, 6, 40),
    rate: 1,
    levers: { weather: 'clear' },
    view: { from: [-60, -640, 24], to: [-730, 1, 399], fov: 60 },
    moments: () => [{ ms: fromLocal(2026, 12, 29, 6, 43) + 23000, label: 'Highest, 83 degrees up', basis: 'simulated' }],
    sources: [{ name: 'NASA, trajectory of the space station', url: 'https://spotthestation.nasa.gov/trajectory_data.cfm' }],
  },
  {
    id: 'grizzlies',
    title: 'Grizzlies let out',
    tag: 'Grizzlies let out',
    kind: 'simulation',
    when: 'December 29, 2026, after the game against the Spurs',
    text: 'More than 16,000 people fill FedExForum on a sold-out night. Tip-off is at seven; watch the streets around Beale when it is over.',
    at: () => fromLocal(2026, 12, 29, 21, 24),
    rate: 10,
    levers: { event: 'grizzlies' },
    view: { from: [735, -545, 62], to: [850, -745, 22], fov: 48 },
    moments: () => [{ ms: fromLocal(2026, 12, 29, 19), label: 'Tip-off', basis: 'reconstructed', place: 'fedexforum' }],
    sources: [
      { name: 'NBA schedule', url: 'https://www.nba.com/grizzlies/game/0022600466-spurs-vs-grizzlies-memphis-tn-12-29-2026' },
      { name: 'FedExForum (Wikipedia)', url: 'https://en.wikipedia.org/wiki/FedExForum' },
    ],
  },
  {
    id: 'hurricane-elvis',
    title: 'Hurricane Elvis',
    tag: 'Hurricane Elvis, 2003',
    kind: 'reconstruction',
    when: 'July 22, 2003',
    text: 'Not a hurricane but a line of storms that crossed the city in half an hour, with a gust of 103 miles an hour downtown. Four in five customers lost their power. That night two in three were still dark and the moon was down: look up for the Milky Way.',
    at: () => fromLocal(2003, 7, 22, 21, 50),
    rate: 1,
    levers: {},
    spans: [
      { from: fromLocal(2003, 7, 22, 5, 30), until: fromLocal(2003, 7, 22, 6, 38), levers: { weather: 'overcast', windFrom: 290, windSpeed: 7 } },
      { from: fromLocal(2003, 7, 22, 6, 38), until: fromLocal(2003, 7, 22, 7, 18), levers: { weather: 'storm', windFrom: 290, windSpeed: 40 } },
      { from: fromLocal(2003, 7, 22, 7, 18), until: fromLocal(2003, 7, 22, 9, 30), levers: { weather: 'rain', windFrom: 300, windSpeed: 9 } },
      { from: fromLocal(2003, 7, 22, 20), until: fromLocal(2003, 7, 23, 6), levers: { weather: 'clear' } },
      { from: fromLocal(2003, 7, 22, 6, 45), until: fromLocal(2003, 7, 22, 7, 15), levers: { outage: 0.4 } },
      // Four in five customers dark at first, and two weeks until the last of them is back
      ...stormSpans(),
    ],
    view: { from: [-330, 380, 24], to: [150, -600, 190], fov: 62 },
    moments: () => [
      { ms: fromLocal(2003, 7, 22, 6, 45), label: 'The wind reaches downtown', basis: 'observed' },
      { ms: fromLocal(2003, 7, 22, 7, 15), label: 'The storm leaves the eastern suburbs', basis: 'observed' },
      { ms: fromLocal(2003, 7, 22, 21, 50), label: 'The first dark night', basis: 'reconstructed' },
      { ms: fromLocal(2003, 7, 29, 21, 45), label: 'A week later 74,000 customers still wait for power', basis: 'reconstructed' },
    ],
    sources: [
      { name: 'National Weather Service Memphis, study of the storm', url: 'https://www.weather.gov/media/meg/research/July22_2003.pdf' },
      { name: '2003 Mid-South derecho (Wikipedia)', url: 'https://en.wikipedia.org/wiki/2003_Mid-south_derecho' },
      { name: 'MLGW, ten years after', url: 'https://www.mlgw.com/news/news_elvis10years' },
    ],
  },
  {
    id: 'new-year',
    title: 'New Year\u2019s Eve on Beale',
    tag: 'New Year\u2019s Eve',
    kind: 'simulation',
    when: 'December 31, 2026, 4 pm to midnight',
    text: 'At midnight a giant record drops at Beale and Second, in place of the disco ball of earlier years.',
    at: () => fromLocal(2026, 12, 31, 23, 56),
    rate: 1,
    levers: {},
    spans: [{ from: fromLocal(2026, 12, 31, 16), until: fromLocal(2027, 1, 1, 3), levers: { event: 'newyear' } }],
    // Down Beale Street from the east: the stage and the record face this way.
    view: { from: [690, -592, 30], to: [599, -561, 29], fov: 46 },
    moments: () => [{ ms: fromLocal(2027, 1, 1), label: 'The record drops', basis: 'simulated' }],
    sources: [{ name: 'Downtown Memphis', url: 'https://downtownmemphis.com/events/new-years-eve-on-beale-street' }],
  },
  ...POWER_SCENARIOS,
]

export const scenarioById = (id: string | null | undefined): Scenario | undefined => SCENARIOS.find((s) => s.id === id)

/** All levers as a scenario sets them at a moment. */
export function leversAt(s: Scenario | null | undefined, ms: number): Levers {
  const out: Levers = { ...DEFAULT_LEVERS, event: eventOn(ms), ...s?.levers }
  for (const span of s?.spans ?? []) if (ms >= span.from && ms < span.until) Object.assign(out, span.levers)
  return out
}

/** Levels on the Memphis gauge that mean something on the ground, lowest first. */
export interface RiverMark {
  ft: number
  label: string
  /** Dated records are printed on the scale; the rest is read out as the slider passes. */
  date?: readonly [year: number, month: number, day: number]
  /** Told once the river is at or above this level. */
  effect?: string
}

export const RIVER_MARKS: readonly RiverMark[] = [
  { ft: RECORD_LOW, label: 'Record low', date: [2023, 10, 17] },
  { ft: -10.81, label: 'Low of 2022', date: [2022, 10, 21] },
  { ft: -10.7, label: 'Low of 1988', date: [1988, 7, 10] },
  { ft: 0, label: 'Gauge zero', effect: 'The gauge reads zero 184 feet above sea level, so a level below zero is nothing unusual.' },
  { ft: 28, label: 'Action stage', effect: 'Dacus Lake Road, under the I-55 bridge in Arkansas, begins to flood.' },
  { ft: 30, label: 'Mud Island boat ramp', effect: 'The boat ramp at the north end of Mud Island is under water.' },
  { ft: 32, label: 'Arkansas side', effect: 'Most of the land between Memphis and West Memphis is under water.' },
  { ft: 34, label: 'Flood stage', effect: 'Flood stage. Low ground inside the levees is under water.' },
  { ft: 36, label: 'Marina', effect: 'Riverside Park Marina begins to flood.' },
  { ft: 40, label: 'Moderate flood', effect: 'The Wolf and the Loosahatchie back up over wide areas.' },
  { ft: 41.37, label: 'Crest of 2019', date: [2019, 3, 4] },
  { ft: 44, label: 'Mud Island homes', effect: 'Water reaches apartments on Mud Island, north of the I-40 bridge.' },
  { ft: 45, label: 'Foot of Beale', effect: 'The west end of Beale Street is under water.' },
  { ft: 45.8, label: 'Crest of 1927', date: [1927, 4, 23] },
  { ft: 46, label: 'Major flood', effect: 'Riverside Drive floods at Beale Street and water enters Tom Lee Park.' },
  { ft: 47, label: 'Harbor Town', effect: 'The road north out of Harbor Town is under water.' },
  { ft: 48, label: 'Riverside Drive', effect: 'Parts of Riverside Drive are covered.' },
  { ft: 48.03, label: 'Crest of 2011', date: [2011, 5, 10] },
  { ft: 48.7, label: 'Record high', date: [1937, 2, 10] },
]

export const RIVER_MARKS_SOURCE = NWS

/** What the river has reached at a stage, from the weather service's own list of effects. */
export function riverEffect(ft: number): string | null {
  let out: string | null = null
  for (const m of RIVER_MARKS) if (m.effect && ft >= m.ft && (ft >= 28 || m.ft < 28)) out = m.effect
  return ft < 0 ? null : out
}

/** Days with a crest or a low that the weather service lists by name. The daily table reads slightly lower. */
export function notedStage(ms: number): { ft: number; label: string } | null {
  const p = localParts(ms)
  const m = RIVER_MARKS.find((r) => r.date && r.date[0] === p.year && r.date[1] === p.month && r.date[2] === p.day)
  return m ? { ft: m.ft, label: m.label } : null
}

/** Good light for looking at the river on a chosen day: the last hour of sun. */
export const goldenHour = (ms: number): number => Math.round(sunCrossing(ms, 6) / 60000) * 60000

export const DAY_MS = DAY
