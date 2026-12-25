/** The RAIL channel: how busy the tracks are, what comes next, and what a long train does to the streets. */
import { clamp } from '../core/math'
import { formatTime } from '../core/time'
import { calls, closedBy, closing, CROSSINGS, passages, trainAt, trains, WAYS, type Closing, type Crossing, type Passage, type Train } from './rail'
import { bound, longish, titleOf } from './railWords'
import type { Mast } from './railWays'
import { trolleyReading } from './trolley'
import type { Channel, Happening, Reading, ViewSpec } from './types'

/** Trains an hour on the two old bridges that read as fully busy; the timetable brings about 56 a day over them. */
const FULL = 6
const HOUR = 3600000
const DAY = 24 * HOUR
const BRIDGE = { harahan: 'Harahan Bridge', frisco: 'Frisco Bridge' } as const

const VIEWS: Record<'harahan' | 'frisco' | 'both' | 'station', ViewSpec> = {
  harahan: { from: [-1000, -2118, 50], to: [-1240, -1960, 38], fov: 50 },
  frisco: { from: [-1020, -2235, 47], to: [-1230, -2040, 38], fov: 50 },
  both: { from: [-975, -2152, 53], to: [-1300, -1925, 37], fov: 48 },
  station: { from: [62, -1568, 37], to: [22, -1497, 28], fov: 50 },
}

const days = new Map<number, readonly Passage[]>()
/** Trains over the river that begin to cross on one day of universal time. */
function crossingDay(day: number): readonly Passage[] {
  let list = days.get(day)
  if (!list) {
    if (days.size > 30) days.clear()
    days.set(day, (list = passages(day * DAY, (day + 1) * DAY)))
  }
  return list
}
function over(from: number, to: number): Passage[] {
  const out: Passage[] = []
  for (let d = Math.floor(from / DAY); d <= Math.floor(to / DAY); d++) for (const p of crossingDay(d)) if (p.from >= from && p.from < to) out.push(p)
  return out
}

/** Trains an hour over the river around a moment, counted with a soft window of about an hour and a half. */
function perHour(ms: number): number {
  let n = 0
  for (const p of over(ms - 2 * HOUR, ms + 2 * HOUR)) n += Math.exp(-0.5 * ((p.from - ms) / (0.62 * HOUR)) ** 2)
  return n / (0.62 * Math.sqrt(2 * Math.PI))
}

const COUNTED = 'Simulated from the federal crossing inventory, which gives between 20 and 31 trains a day on the Harahan and about 25 on the Frisco.'

function readings(ms: number): Reading[] {
  const now = over(ms - 2 * HOUR, ms + 1).filter((p) => p.to > ms)
  const list = now.map((p) => trainAt(p.train, ms)).filter((t): t is Train => t !== null)
  const said = list.map((t) => `${titleOf(t)}, ${longish(t.length)}, for ${bound(t.way)}.`).join(' ')
  const next = calls(ms, ms + 2 * DAY)[0]
  const shut = CROSSINGS.filter((c) => closing(c.id, ms))
  const out: Reading[] = [
    {
      label: 'On the two old rail bridges',
      value: list.length === 0 ? 'No train' : list.length === 1 ? 'One train' : `${list.length} trains`,
      basis: 'simulated',
      note: said ? `${said} ${COUNTED}` : COUNTED,
    },
  ]
  if (next) {
    const here = ms >= next.arrives
    out.push({
      label: here ? 'At Central Station' : 'Next at Central Station',
      value: `Amtrak ${next.number}, ${here ? `until ${formatTime(next.leaves)}` : formatTime(next.arrives)}`,
      basis: 'reconstructed',
      note: `The City of New Orleans for ${next.number === '58' ? 'Chicago' : 'New Orleans'}, by the timetable of December 2026. It stands for ${Math.round((next.leaves - next.arrives) / 60000)} minutes.`,
    })
  }
  out.push({
    label: 'Streets closed by trains',
    value: `${shut.length} of ${CROSSINGS.length}`,
    basis: 'simulated',
    note: shut.length ? `${capital(names(shut.slice(0, 3)))}${shut.length > 3 ? ' and others' : ''}.` : 'Every crossing with a gate that the simulated trains pass.',
  })
  out.push(trolleyReading(ms))
  return out
}

const names = (list: readonly Pick<Crossing, 'street'>[]): string => {
  const all = [...new Set(list.map((c) => c.street))]
  return all.length < 2 ? (all[0] ?? '') : `${all.slice(0, -1).join(', ')} and ${all.at(-1)!}`
}
const capital = (s: string): string => s[0]!.toUpperCase() + s.slice(1)

// Happenings ----------------------------------------------------------------------------------------------------------

/** Trains at least this long are told of when they come onto a bridge, metres. */
const LONG = 1900
/** Milliseconds from the moment an engine comes onto a bridge in Arkansas until its lamps are close to the other end. */
const COMING = 100000

/** A street shut for longer than this is blocked, in milliseconds. */
const BLOCKED = 7 * 60000

/** How long a street stays shut, in minutes. */
const minutes = (c: Closing): number => Math.max(1, Math.round((c.until - c.from) / 60000))

function crossingView(c: Crossing, masts: readonly Mast[]): ViewSpec | undefined {
  // Along the street, over the roofs of the cars that wait.
  const m = masts.find((q) => q.crossing === c.id)
  return m && { from: [m.east - Math.sin(m.heading) * 46, m.north - Math.cos(m.heading) * 46, m.up + 9], to: [c.east, c.north, c.up + 1.5], fov: 55 }
}

function happenings(masts: readonly Mast[], from: number, to: number): Happening[] {
  const out: Happening[] = []
  const inside = (ms: number) => ms >= from && ms < to
  for (const c of calls(from - HOUR, to)) {
    if (!inside(c.arrives)) continue
    const north = c.number === '58'
    out.push({
      id: `rail-call-${c.number}-${c.date}`,
      channel: 'rail',
      ms: c.arrives,
      until: c.leaves,
      title: 'The City of New Orleans calls at Central Station',
      detail: `Amtrak ${c.number} for ${north ? 'Chicago' : 'New Orleans'} stands at the platform until ${formatTime(c.leaves)}. The station has two trains a day, one each way.`,
      basis: 'reconstructed',
      view: VIEWS.station,
    })
  }
  const list = over(from - 90 * 60000, to)
  list.forEach((p, i) => {
    // The cameras stand at the Memphis end: of a train from Arkansas one sees nothing until it is nearly across.
    const ms = p.from + (WAYS[p.way]!.endsWith('>') ? COMING : 0)
    if (!inside(ms)) return
    const t = trainAt(p.train, p.from + 1000)
    if (!t) return
    const other = list.slice(0, i).find((q) => q.to > ms + 60000)
    const met = other && trainAt(other.train, p.from + 1000)
    if (met) {
      const same = other.bridge === p.bridge
      out.push({
        id: `rail-meet-${p.train}`,
        channel: 'rail',
        ms,
        until: Math.min(p.to, other.to),
        title: same ? 'Two trains side by side on the Harahan' : 'Trains on both old bridges at once',
        detail: `A ${titleOf(t)} for ${bound(t.way)} comes onto the ${BRIDGE[p.bridge]} while ${met.railroad === t.railroad ? 'another one' : `a ${titleOf(met)}`} is still over the river. Together they weigh ${Math.round(((t.consist.tonnes + met.consist.tonnes) * 1.10231) / 1000)},000 tons.`,
        basis: 'simulated',
        view: VIEWS.both,
      })
      return
    }
    if (t.length < LONG) return
    const streets = closedBy(p.train, p.from, p.from + 100 * 60000)
    const longest = streets.reduce((m, s) => Math.max(m, minutes(s.closing)), 0)
    const effect = streets.length
      ? ` On its way it closes ${streets.length > 3 ? `${streets.length} streets, among them ${names(streets.slice(0, 2).map((s) => s.crossing))}` : names(streets.map((s) => s.crossing))}, for up to ${longest} minutes.`
      : ''
    out.push({
      id: `rail-over-${p.train}`,
      channel: 'rail',
      ms,
      until: p.to,
      title: `${capital(longish(t.length))} of train on the ${BRIDGE[p.bridge]}`,
      detail: `A ${titleOf(t)} for ${bound(t.way)}: ${t.consist.cars.length - t.consist.engines} cars that need ${Math.round((p.to - p.from) / 60000)} minutes to clear the bridge.${effect}`,
      basis: 'simulated',
      view: VIEWS[p.bridge],
    })
  })
  const told = new Set<string>()
  for (const t of long(from, to)) {
    for (const { crossing, closing: c } of closedBy(t, from, to)) {
      // Roads without a name ("an access road") are no news.
      if (c.until - c.from < BLOCKED || told.has(t) || /^(an?|the) /.test(crossing.street)) continue
      told.add(t)
      const train = trainAt(t, c.arrives)
      out.push({
        id: `rail-block-${crossing.id}-${t}`,
        channel: 'rail',
        ms: c.from,
        until: c.until,
        title: `${capital(crossing.street)} is blocked`,
        detail: `${train ? `A ${titleOf(train)} of ${longish(train.length)}` : 'A long train'} shuts the crossing for ${minutes(c)} minutes. Whoever comes now waits or turns round.`,
        basis: 'simulated',
        view: crossingView(crossing, masts),
      })
    }
  }
  return out.sort((a, b) => a.ms - b.ms)
}

/** Trains that are on the map at some time in a stretch: looked for every ten minutes. */
function long(from: number, to: number): Set<string> {
  const out = new Set<string>()
  const step = 600000
  for (let ms = Math.floor(from / step) * step; ms < to + step; ms += step) for (const t of trains(ms)) if (!t.number && t.length > 1200) out.add(t.id)
  return out
}

/** `masts`: what stands beside the streets, for views along them. */
export function railChannel(masts: readonly Mast[]): Channel {
  return {
    id: 'rail',
    name: 'Rail',
    color: '#D9A066',
    unit: 'trains on the old bridges an hour',
    activity: (ms) => clamp(perHour(ms) / FULL, 0, 1.2),
    readings,
    happenings: (from, to) => happenings(masts, from, to),
  }
}
