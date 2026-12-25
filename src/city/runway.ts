/** The RUNWAY channel: how busy the sky over Memphis is, taken from recorded nights. */
import { clamp } from '../core/math'
import type { City } from './City'
import type { Channel, Happening, Reading, ViewSpec } from './types'
import { DAY } from '../world/air/night'
import { archiveSeconds, compass, countBetween, evening, infoFor, movementsPerHour, type Flow, type NightIndex, type NightInfo } from '../world/air/nights'

/** Aircraft movements an hour that read as fully busy: the outbound peak of an ordinary December night. */
const FULL = 88
const SLOT = 600
const at = (hour: number, minute = 0) => (((hour - 18 + 24) % 24) * 60 + minute) * 60
const TEN = at(22)
const SIX = at(6)

const RIVER_EDGE: ViewSpec = { from: [-650, -900, 24], to: [1600, 1700, 420], fov: 52 }
const HUB: ViewSpec = { from: [6420, -9480, 210], to: [7420, -9020, 24], fov: 46 }
const NORTH_END: ViewSpec = { from: [7300, -9900, 60], to: [7946, -10900, 34], fov: 44 }
const SOUTH_END: ViewSpec = { from: [7300, -14100, 70], to: [7985, -13300, 48], fov: 44 }

const landing: Record<Flow, ViewSpec> = { south: RIVER_EDGE, storm: RIVER_EDGE, north: SOUTH_END, calm: SOUTH_END }

/** What the traffic layer can add once positions are loaded. */
export interface Sky {
  /** Aircraft in the air, or null while the recording is not loaded. */
  aloft(ms: number): number | null
}

const heading = (runways: string): string => {
  const ways = new Set(
    runways
      .split(' ')
      .filter(Boolean)
      .map((r) => (r.startsWith('18') ? 'south' : r.startsWith('36') ? 'north' : r === '27' ? 'west' : 'east')),
  )
  return [...ways].join(' and ')
}

/** Runways in use around a moment; quiet half hours look back to the last landing. */
export function runwaysAt(list: readonly string[], t: number): string {
  const i = Math.floor(t / 1800)
  for (let k = 0; k < 8; k++) {
    const r = list[(i - k + 48) % 48]
    if (r) return r
  }
  return ''
}

export function runwayChannel(city: City, index: NightIndex, sky: Sky): Channel {
  const now = (): NightInfo => infoFor(index, city.levers)

  const readings = (ms: number): Reading[] => {
    const n = now()
    const t = archiveSeconds(ms)
    const recorded = `Recorded on ${evening(n)}.`
    const aloft = sky.aloft(ms) ?? Math.round(n.aloft[Math.floor(t / SLOT) % 144]!)
    const night = t >= TEN && t < SIX
    const landed = night ? countBetween(n.arr, TEN, t) : countBetween(n.arr, Math.max(0, t - 3600), t)
    const runways = runwaysAt(n.landing, t)
    const wind = n.wind[Math.floor(t / 3600)] ?? n.wind.find((w) => w) ?? null
    const why = !wind || wind[1] < 4 ? 'The air was nearly still, so any direction works.' : `The wind was from the ${compass(wind[0])} at ${Math.round(wind[1] * 1.151)} miles an hour; aircraft land into it.`
    return [
      { label: 'In the air now', value: `${aloft} aircraft`, basis: 'observed', note: `Within 55 miles of the airport. ${recorded}` },
      { label: night ? 'Landed since 10 pm' : 'Landed in the last hour', value: String(landed), basis: 'observed', note: recorded },
      { label: `Landing to the ${heading(runways)}`, value: runways.split(' ').join(', '), basis: 'observed', note: `${why} ${recorded}` },
      { label: 'Landings and take-offs', value: `${Math.round(movementsPerHour(n, t))} an hour`, basis: 'observed', note: recorded },
    ]
  }

  return {
    id: 'runway',
    name: 'Runway',
    color: '#A78BFA',
    unit: 'aircraft movements an hour',
    activity: (ms) => clamp(movementsPerHour(now(), archiveSeconds(ms)) / FULL, 0, 1.2),
    readings,
    happenings: (from, to) => happenings(now(), from, to),
  }
}

interface Moment {
  key: string
  t: number
  until?: number
  title: string
  detail: string
  view: ViewSpec
  basis?: Happening['basis']
}

const fedex = (slots: readonly (readonly number[])[]) => slots[0]!

/** First moment inside a window from which on at least `n` FedEx aircraft move in twenty minutes. */
function begins(slots: readonly number[], from: number, to: number, n: number): number | null {
  for (let i = Math.ceil(from / SLOT); i < to / SLOT; i++) if (slots[i]! + (slots[i + 1] ?? 0) >= n && slots[i]! > 0) return i * SLOT
  return null
}

function peak(slots: readonly number[], from: number, to: number): { t: number; n: number } {
  let best = { t: from, n: 0 }
  for (let i = Math.ceil(from / SLOT); i < to / SLOT; i++) {
    const n = slots[i]! + (slots[i + 1] ?? 0)
    if (n > best.n) best = { t: i * SLOT, n }
  }
  return best
}

/** The turning points of one recorded night, read from its counts. */
export function moments(n: NightInfo): Moment[] {
  const out: Moment[] = []
  const arr = fedex(n.arr)
  const dep = fedex(n.dep)
  const inFrom = begins(arr, at(21, 30), at(0), 5)
  const inPeak = peak(arr, at(21, 30), at(2))
  const outFrom = begins(dep, at(2, 20), at(5), 5)
  const outPeak = peak(dep, at(2, 20), at(7))
  const inbound = countBetween(n.arr, at(21, 30), at(2), 0)
  const outbound = countBetween(n.dep, at(2, 20), at(7), 0)
  // How close they follow each other in the two busiest hours, on each of the runways in use.
  const strips = n.landing[at(23, 30) / 1800]!.split(' ').length
  const minutes = Math.round((120 * strips) / Math.max(countBetween(n.arr, at(22, 30), at(0, 30)), 1))
  const pace = ['minute', 'minute', 'two minutes', 'three minutes', 'four minutes'][minutes] ?? 'few minutes'
  if (inFrom !== null) out.push({ key: 'inbound', t: inFrom, until: at(1, 10), title: 'The inbound bank begins', detail: `${inbound} FedEx aircraft land before two in the morning. Around midnight one comes down every ${pace} on each runway.`, view: landing[n.flow] })
  if (inPeak.n) out.push({ key: 'inpeak', t: inPeak.t, until: inPeak.t + 1200, title: 'Most landings of the night', detail: `${inPeak.n} FedEx aircraft touch down within twenty minutes.`, view: landing[n.flow] })
  if (outFrom !== null) {
    out.push({ key: 'full', t: Math.min(at(2), outFrom - 1800), title: 'The ramp is full', detail: `About ${Math.round(inbound * 0.92)} freighters stand at the hub together while their loads are sorted.`, view: HUB, basis: 'reconstructed' })
    out.push({ key: 'outbound', t: outFrom, until: at(5, 50), title: 'The outbound bank begins', detail: `${outbound} FedEx aircraft leave again before seven, sorted and reloaded.`, view: n.flow === 'north' ? RIVER_EDGE : NORTH_END })
    out.push({ key: 'outpeak', t: outPeak.t, until: outPeak.t + 1200, title: 'Most take-offs of the night', detail: `${outPeak.n} FedEx aircraft lift off within twenty minutes.`, view: n.flow === 'north' ? RIVER_EDGE : NORTH_END })
  }
  const dayIn = peak(arr, at(8), at(13))
  const dayOut = peak(dep, at(15), at(17, 40))
  if (dayIn.n > 2) out.push({ key: 'dayin', t: dayIn.t, until: dayIn.t + 3600, title: 'The day sort lands', detail: `${countBetween(n.arr, at(8), at(14), 0)} FedEx aircraft come in between eight and two, a third of the night bank.`, view: HUB })
  if (dayOut.n > 2) out.push({ key: 'dayout', t: dayOut.t, until: dayOut.t + 2400, title: 'The day sort leaves', detail: `${countBetween(n.dep, at(14), at(17, 59), 0)} FedEx aircraft take off before six in the evening.`, view: NORTH_END })
  // A change of landing direction, or a pause while a storm passes, shows as a gap or a switch in the record.
  const used = n.landing.map(heading)
  for (let i = 1; i < 30; i++) {
    const before = used[i - 1]!
    const after = used[i]!
    if (before && after && before !== after && !after.includes(before) && !before.includes(after))
      out.push({ key: `turn${i}`, t: i * 1800, title: 'The airport turns round', detail: `Aircraft now land to the ${after} instead of the ${before}.`, view: NORTH_END })
  }
  if (n.flow === 'storm') {
    const all = n.arr[0]!.map((v, i) => v + n.arr[1]![i]! + n.arr[2]![i]!)
    for (let i = at(23) / SLOT; i < at(3) / SLOT; i++)
      if (all[i] === 0 && all[i + 1] === 0 && all[i - 1]! > 0) {
        out.push({ key: 'pause', t: i * SLOT, until: (i + 3) * SLOT, title: 'Lightning stops the landings', detail: 'Nothing lands for 28 minutes. Aircraft wait in circles until the storm has passed.', view: landing.storm })
        break
      }
  }
  return out.sort((a, b) => a.t - b.t)
}

function happenings(n: NightInfo, from: number, to: number): Happening[] {
  const out: Happening[] = []
  const list = moments(n)
  // The recorded day repeats on every date, so look at each day the window touches.
  for (let day = from - DAY * 1000; day <= to + DAY * 1000; day += DAY * 1000) {
    const start = day - archiveSeconds(day) * 1000
    for (const m of list) {
      const ms = start + m.t * 1000
      if (ms < from || ms >= to || out.some((h) => h.id === `runway-${m.key}-${Math.round(ms / 60000)}`)) continue
      out.push({
        id: `runway-${m.key}-${Math.round(ms / 60000)}`,
        channel: 'runway',
        ms,
        ...(m.until !== undefined ? { until: start + m.until * 1000 } : {}),
        title: m.title,
        detail: `${m.detail} Recorded on ${evening(n)}.`,
        basis: m.basis ?? 'observed',
        view: m.view,
      })
    }
  }
  return out.sort((a, b) => a.ms - b.ms)
}
