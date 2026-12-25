/**
 * The river and the weather as public services report them at this moment.
 *
 * Nothing in here runs by itself. The city is drawn from its own files; only when a visitor asks for right now does the
 * browser put three questions to the United States weather and geological services, which answer anyone without a key.
 * An answer moves something only after it has been checked, and what cannot be read stays as it was.
 */
import type { WeatherKind, Levers } from '../city/levers'
import type { Source } from '../city/places'
import type { Moment, Scenario, Span } from '../city/scenarios'
import { compass, feet, figure, timeText } from '../ui/format'

export interface LiveRiver {
  /** When the gauge was read. */
  ms: number
  ft: number
  /** Cubic feet a second, where the service gives them. */
  cfs: number | null
  /** What the National Weather Service expects from here on, oldest first; empty without a forecast. */
  ahead: readonly { ms: number; ft: number }[]
  source: Source
}

export interface LiveAir {
  ms: number
  kind: WeatherKind
  /** The station's own words, "Light Rain and Mist". */
  words: string
  /** Where the wind comes from in degrees, or null when it has no direction. */
  windFrom: number | null
  /** Metres a second. */
  windSpeed: number
  celsius: number | null
}

export interface Live {
  /** When the questions were asked. */
  asked: number
  river: LiveRiver | null
  air: LiveAir | null
}

const HOUR = 3600000
/** Older than this, a reading no longer says how things stand. */
const RIVER_AGE = 12 * HOUR
const AIR_AGE = 3 * HOUR
/** How far from the hour of asking the weather is held. */
const AIR_HOLDS = 6 * HOUR

export const NOAA: Source = { name: 'National Weather Service, Memphis gauge', url: 'https://water.noaa.gov/gauges/MEMT1' }
export const USGS: Source = { name: 'U.S. Geological Survey, station 07032000', url: 'https://waterdata.usgs.gov/monitoring-location/USGS-07032000/' }
export const KMEM: Source = { name: 'National Weather Service, Memphis airport', url: 'https://www.weather.gov/wrh/timeseries?site=KMEM' }

const GAUGE = 'https://api.water.noaa.gov/nwps/v1/gauges/MEMT1'
const FORECAST = 'https://api.water.noaa.gov/nwps/v1/gauges/MEMT1/stageflow/forecast'
const STATION = 'https://waterservices.usgs.gov/nwis/iv/?format=json&sites=07032000&parameterCd=00065,00060'
const AIRPORT = 'https://api.weather.gov/stations/KMEM/observations?limit=8'

// Answers are read as what they are: text from elsewhere. ------------------------------------------------------------

type Loose = Record<string, unknown>
const thing = (v: unknown): Loose => (typeof v === 'object' && v !== null && !Array.isArray(v) ? (v as Loose) : {})
const list = (v: unknown): unknown[] => (Array.isArray(v) ? v : [])
const word = (v: unknown): string => (typeof v === 'string' ? v : '')
/** A number within what is possible; the services write -999 and its relatives where they have none. */
function number(v: unknown, low: number, high: number): number | null {
  const n = typeof v === 'string' && v.trim() !== '' ? Number(v) : v
  return typeof n === 'number' && Number.isFinite(n) && n >= low && n <= high ? n : null
}
function moment(v: unknown): number | null {
  const ms = Date.parse(word(v))
  return Number.isFinite(ms) ? ms : null
}
const fresh = (ms: number, now: number, age: number): boolean => ms > now - age && ms < now + HOUR

/** The river has stood between 12 feet below and 49 feet above the gauge zero. */
const stage = (v: unknown): number | null => number(v, -20, 60)

export function readGauge(json: unknown, now: number): LiveRiver | null {
  const seen = thing(thing(thing(json)['status'])['observed'])
  const ft = stage(seen['primary'])
  const ms = moment(seen['validTime'])
  if (ft === null || ms === null || word(seen['primaryUnit']) !== 'ft' || !fresh(ms, now, RIVER_AGE)) return null
  const flow = word(seen['secondaryUnit']) === 'kcfs' ? number(seen['secondary'], 1, 5000) : null
  return { ms, ft, cfs: flow === null ? null : flow * 1000, ahead: [], source: NOAA }
}

export function readForecast(json: unknown, after: number): { ms: number; ft: number }[] {
  if (word(thing(json)['primaryUnits']) !== 'ft') return []
  const out: { ms: number; ft: number }[] = []
  for (const row of list(thing(json)['data'])) {
    const ms = moment(thing(row)['validTime'])
    const ft = stage(thing(row)['primary'])
    if (ms !== null && ft !== null && ms > after && ms < after + 60 * 24 * HOUR) out.push({ ms, ft })
  }
  return out.sort((a, b) => a.ms - b.ms)
}

/** The same gauge as the Geological Survey reads it, for when the other service is silent. */
export function readStation(json: unknown, now: number): LiveRiver | null {
  let river: LiveRiver | null = null
  let cfs: number | null = null
  for (const s of list(thing(thing(json)['value'])['timeSeries'])) {
    const code = word(thing(list(thing(thing(s)['variable'])['variableCode'])[0])['value'])
    const last = thing(list(thing(list(thing(s)['values'])[0])['value']).at(-1))
    const ms = moment(last['dateTime'])
    if (ms === null || !fresh(ms, now, RIVER_AGE)) continue
    if (code === '00065') {
      const ft = stage(last['value'])
      if (ft !== null) river = { ms, ft, cfs: null, ahead: [], source: USGS }
    } else if (code === '00060') cfs = number(last['value'], 1000, 5e6)
  }
  return river && { ...river, cfs }
}

/** Which of the city's skies fits a report best. */
export function skyFor(words: string, present: readonly string[], clouds: readonly string[], visibility: number | null): WeatherKind {
  const said = [words, ...present].join(' ').toLowerCase()
  if (/thunder|squall|tornado|funnel/u.test(said)) return 'storm'
  if (/snow|sleet|ice pellets|blizzard/u.test(said)) return 'snow'
  if (/rain|drizzle|shower/u.test(said)) return 'rain'
  if (visibility !== null && visibility < 1600) return 'fog'
  if (clouds.some((c) => c === 'OVC' || c === 'BKN' || c === 'VV')) return 'overcast'
  if (clouds.some((c) => c === 'SCT' || c === 'FEW')) return 'fair'
  if (clouds.length) return 'clear'
  if (/overcast|mostly cloudy|^cloudy/u.test(said)) return 'overcast'
  return /cloud/u.test(said) ? 'fair' : 'clear'
}

/** The newest report that says something about the sky; every other one is only a thermometer. */
export function readAirport(json: unknown, now: number): LiveAir | null {
  for (const f of list(thing(json)['features'])) {
    const p = thing(thing(f)['properties'])
    const ms = moment(p['timestamp'])
    if (ms === null || !fresh(ms, now, AIR_AGE)) continue
    const words = word(p['textDescription']).slice(0, 80)
    const clouds = list(p['cloudLayers']).map((c) => word(thing(c)['amount']))
    if (!words && !clouds.length) continue
    // A storm that is only within sight is not over the city.
    const present = list(p['presentWeather'])
      .filter((w) => thing(w)['inVicinity'] !== true)
      .map((w) => word(thing(w)['weather']).replaceAll('_', ' '))
    const here = list(p['presentWeather']).length > 0 && !present.length ? '' : words
    const speed = number(thing(p['windSpeed'])['value'], 0, 300)
    return {
      ms,
      kind: skyFor(here, present, clouds, number(thing(p['visibility'])['value'], 0, 1e5)),
      words,
      windFrom: number(thing(p['windDirection'])['value'], 0, 360),
      windSpeed: (speed ?? 0) / 3.6,
      celsius: number(thing(p['temperature'])['value'], -40, 55),
    }
  }
  return null
}

// Asking -------------------------------------------------------------------------------------------------------------

export type Ask = (url: string) => Promise<unknown>

/** Twelve seconds are enough for a sentence; after that the city goes on without an answer. */
const ask: Ask = async (url) => {
  const r = await fetch(url, { signal: AbortSignal.timeout(12000), credentials: 'omit', referrerPolicy: 'no-referrer' })
  if (!r.ok) throw new Error(`${r.status} for ${url}`)
  return r.json()
}

/** What the services say right now. Whatever does not answer is null; the rest still counts. */
export async function askNow(now: number, get: Ask = ask): Promise<Live> {
  const quiet = (url: string) => get(url).catch(() => null)
  const [gauge, forecast, airport] = await Promise.all([quiet(GAUGE), quiet(FORECAST), quiet(AIRPORT)])
  const river = readGauge(gauge, now) ?? readStation(await quiet(STATION), now)
  return { asked: now, river: river && { ...river, ahead: readForecast(forecast, river.ms) }, air: readAirport(airport, now) }
}

// What it means for the city ------------------------------------------------------------------------------------------

/** The expected stage between two entries of the forecast, or null past its end. */
export function expected(river: LiveRiver, ms: number): number | null {
  let a = { ms: river.ms, ft: river.ft }
  if (ms <= a.ms) return a.ft
  for (const b of river.ahead) {
    if (ms <= b.ms) return a.ft + ((b.ft - a.ft) * (ms - a.ms)) / (b.ms - a.ms)
    a = b
  }
  return null
}

/**
 * The levers by the calendar: the river from its last reading on and hour by hour along the forecast, the weather for as
 * long as a report can stand for it. Winding the tape beyond that leads back to the recorded and the usual.
 */
export function spansOf(live: Live): Span[] {
  const out: Span[] = []
  const { river, air, asked } = live
  if (river) {
    const end = river.ahead.at(-1)?.ms ?? asked + AIR_HOLDS
    out.push({ from: river.ms - HOUR, until: river.ms + HOUR, levers: { stage: river.ft } })
    for (let t = river.ms + HOUR; t < end; t += HOUR) out.push({ from: t, until: t + HOUR, levers: { stage: Math.round((expected(river, t) ?? river.ft) * 100) / 100 } })
  }
  if (air) {
    const levers: Partial<Levers> = { weather: air.kind, windSpeed: Math.round(air.windSpeed * 10) / 10 }
    if (air.windFrom !== null) levers.windFrom = Math.round(air.windFrom)
    out.push({ from: air.ms - HOUR, until: asked + AIR_HOLDS, levers })
  }
  return out
}

/** The river level at a moment and what it rests on, for as far as the services speak of it. */
export function liveStage(live: Live, ms: number): { ft: number; text: string } | null {
  const { river } = live
  if (!river || ms < river.ms - HOUR) return null
  // The clock of the visit runs on while the last reading ages; until the next one it is still the reading that counts.
  if (ms < Math.max(river.ms, live.asked) + HOUR) return { ft: river.ft, text: `read at ${timeText(river.ms)}` }
  const ft = expected(river, ms)
  return ft === null ? null : { ft, text: 'forecast by the National Weather Service' }
}

const fahrenheit = (c: number): string => `${figure(Math.round((c * 9) / 5 + 32))} degrees`

/** Two or three sentences that name every figure and its hour. */
export function report(live: Live): string {
  const { river, air } = live
  const out: string[] = []
  if (river) {
    const week = expected(river, river.ms + 7 * 24 * HOUR)
    const change =
      week === null
        ? ''
        : week < river.ft - 0.3
          ? `, falling to about ${feet(week, 0)} within a week`
          : week > river.ft + 0.3
            ? `, rising to about ${feet(week, 0)} within a week`
            : ', and holds for the week'
    out.push(`The river stood at ${feet(river.ft)} at ${timeText(river.ms)}${change}.`)
  }
  if (air) {
    const mph = Math.round(air.windSpeed * 2.237)
    const wind = mph < 1 ? 'no wind' : air.windFrom === null ? `${mph} miles an hour of wind` : `wind from the ${compass(air.windFrom)} at ${mph} miles an hour`
    const sky = air.words ? air.words.charAt(0).toUpperCase() + air.words.slice(1).toLowerCase() : 'The sky is not described'
    out.push(`${sky} at the airport at ${timeText(air.ms)}${air.celsius === null ? '' : `, ${fahrenheit(air.celsius)}`}, ${wind}.`)
  }
  out.push('Boats, trains, planes and traffic remain the recorded and the computed ones.')
  return out.join(' ')
}

/** The scenario "Right now", or null when nobody answered. */
export function rightNow(live: Live, view: Scenario['view']): Scenario | null {
  if (!live.river && !live.air) return null
  const moments: Moment[] = []
  if (live.river) moments.push({ ms: live.river.ms, label: `The gauge reads ${feet(live.river.ft)}`, basis: 'live' })
  if (live.air) moments.push({ ms: live.air.ms, label: `The airport reports: ${live.air.words.toLowerCase() || 'no words for the sky'}`, basis: 'live' })
  return {
    id: 'now',
    title: 'Right now',
    tag: 'Right now',
    kind: 'live',
    when: `Asked at ${timeText(live.asked)}`,
    text: report(live),
    at: () => live.asked,
    rate: 1,
    levers: {},
    spans: spansOf(live),
    view,
    moments: () => moments.sort((a, b) => a.ms - b.ms),
    sources: [...(live.river ? [live.river.source] : []), ...(live.air ? [KMEM] : [])],
  }
}
