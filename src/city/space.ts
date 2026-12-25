/**
 * What passes above Memphis, in numbers and words: for the desk, the tape and the plate under the pointer. Pure functions of
 * the time. Satellites need the snapshot (src/geo/fleet.ts); everything else is worked out here.
 */
import { formatTime, fromLocal, localParts } from '../core/time'
import { clamp, curve } from '../core/math'
import { equatorialToHorizontal, moonPosition, sunPosition } from '../geo/astronomy'
import { liftAt, STRINGS, stringsAt, type Era, type Fleet, type StringOfLights } from '../geo/fleet'
import { DAY, dimming, EARTH, isLit, lookAt, magnitudeOf, MODELS, passes, placeOf, RAD, stationAt, stationBasis, stationMagnitude, STRING, vantage, type Look, type Pass, type Vantage, type Vec } from '../geo/orbits'
import { planets, type Planet } from '../geo/planets'
import { ORIGIN } from '../geo/projection'
import type { Moment } from './scenarios'
import type { Basis, Happening, Reading, Spot, ViewSpec } from './types'

/** What stands between the eye and the sky: share of the city without power, share of the sky under cloud. */
export interface Air {
  outage: number
  cover: number
}
export const CLEAR_NIGHT: Readonly<Air> = { outage: 0, cover: 0 }
/** Whether the clouds are closed, so that nothing beyond them can be seen. */
export const clouded = (air: Readonly<Air>): boolean => air.cover > 0.85
/** Satellites are counted from here up, degrees: lower down houses and haze hide them. */
export const COUNTED = 10

const STATION = 'International Space Station'
const FROM_NASA = 'From the orbit NASA published on December 18, 2026.'
const NOT_ACTUAL = 'Typical, not actual: its true place at this moment is not in our data.'
const SAVED = 'Calculated from orbital data of December 24, 2026: USSPACECOM via Space-Track.org, obtained from CelesTrak.'
const TYPICAL = 'Typical, not actual: the orbits of December 24, 2026, with as many satellites as were up on this date.'
const AHEAD = 'Typical, not actual: the orbits of December 24, 2026. They are steered, so nobody can say where each will be by then.'
const typical = (ms: number, fleet: Fleet): string => (ms > fleet.epoch ? AHEAD : TYPICAL)

const POINTS = ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest']
const point = (degrees: number): string => POINTS[Math.round(degrees / 45) % 8]!
const round = (x: number): string => Math.round(x).toLocaleString('en-US')
const miles = (km: number): string => round(km * 0.621371)
const degrees = (x: number): string => (Math.round(x) === 1 ? '1 degree' : `${Math.round(x)} degrees`)
const and = (names: string[]): string => names.join(', ').replace(/, ([^,]*)$/, names.length > 2 ? ', and $1' : ' and $1')
const signed = (m: number, digits = 1): string => m.toFixed(digits).replace(/^-(?=.*[1-9])/, '\u2212').replace('-', '')
const aloft = (p: Readonly<Vec>) => Math.hypot(p[0], p[1], p[2]) - EARTH

// --- How dark the sky is ----------------------------------------------------------------------------------------------

/** Brightness of the sky overhead against the height of the sun, magnitudes per square arc second. After Patat 2006, rounded. */
const TWILIGHT: [number, number][] = [
  [-18, 21.8],
  [-15, 20.9],
  [-12, 18.8],
  [-10, 16.8],
  [-8, 14.7],
  [-6, 12.4],
  [-3, 9],
  [0, 6.6],
  [10, 4.3],
  [90, 3.3],
]
/** The same for the glow over downtown on a clear night, and for the light of a full moon overhead. Both are rough. */
const CITY_GLOW = 18
const FULL_MOON = 18.4

/** Light of the sky overhead, as stars of magnitude zero in every square arc second. */
export function skyGlow(ms: number, air: Readonly<Air> = CLEAR_NIGHT): number {
  const sun = sunPosition(ms, ORIGIN.lat, ORIGIN.lon).altitude
  const moon = moonPosition(ms, ORIGIN.lat, ORIGIN.lon)
  const moonlight = moon.altitude > 0 ? 10 ** (-0.4 * FULL_MOON) * moon.illumination ** 1.6 * Math.sin((moon.altitude * Math.PI) / 180) : 0
  // The lamps go on at dusk; a dark city still reflects a little light from around it.
  const city = 10 ** (-0.4 * CITY_GLOW) * (1 - 0.94 * air.outage) * (1 - clamp((sun + 4) / 4))
  return 10 ** (-0.4 * curve(TWILIGHT, sun)) + moonlight + city
}

/**
 * Faintest magnitude the eye makes out against such a sky: with its rods in the dark, with its cones in a bright sky. After
 * Schaefer 1990; the second gives away 1.2 magnitudes, because few people know where to look while the sky is still bright.
 */
export const faintest = (glow: number): number => Math.max(7.93 - 5 * Math.log10(1 + 20700 * Math.sqrt(glow)), 3.1 - 5 * Math.log10(1 + 207 * Math.sqrt(glow)))
export const limitAt = (ms: number, air: Readonly<Air> = CLEAR_NIGHT): number => faintest(skyGlow(ms, air))

// --- What is up now ----------------------------------------------------------------------------------------------------

export interface Shining {
  altitude: number
  azimuth: number
  /** Above the air, as almanacs give it. */
  magnitude: number
  /** Bright enough for the eye at this hour through this much air, clouds aside. */
  visible: boolean
}

export interface PlanetUp extends Shining {
  planet: Planet
}

/** The planets over the horizon, brightest first. */
export function planetsUp(ms: number, limit = limitAt(ms)): PlanetUp[] {
  return planets(ms)
    .map((planet) => {
      const { altitude, azimuth } = equatorialToHorizontal(planet.ra, planet.dec, ms, ORIGIN.lat, ORIGIN.lon)
      const { magnitude } = planet
      return { planet, altitude, azimuth, magnitude, visible: magnitude + dimming(altitude) < limit }
    })
    .filter((p) => p.altitude > 0)
    .sort((a, b) => a.magnitude - b.magnitude)
}

export interface Satellites {
  /** Starlink satellites in orbit, higher than ten degrees over Memphis, and of those in sunlight. */
  orbiting: number
  above: number
  sunlit: number
  /** How many of those above belong to the strings of May 2021. */
  strung: number
  /** Of those bright enough for the eye here, and with the city dark. */
  seen: number
  seenInTheDark: number
  /** Magnitude of the brightest, seen through the air, or null when all are dark. */
  brightest: number | null
  /** Whether these are the real places or what was usual at the time. */
  actual: boolean
}

const list = new Uint16Array(3000)

/** Counts the satellites above Memphis. Costs about a millisecond: ask once a second at most. */
export function satellitesUp(ms: number, fleet: Fleet, air: Readonly<Air> = CLEAR_NIGHT): Satellites {
  const era = fleet.era(ms)
  const out: Satellites = { orbiting: era.total, above: 0, sunlit: 0, strung: 0, seen: 0, seenInTheDark: 0, brightest: null, actual: era.actual }
  const limit = limitAt(ms, air)
  const dark = limitAt(ms, { ...air, outage: 1 })
  const v = vantage(ms)
  const count = (p: Vec, model: number, tint: number): boolean => {
    const l = lookAt(p, v.turn)
    if (l.altitude < COUNTED) return false
    out.above++
    if (!isLit(p, v.sun)) return true
    out.sunlit++
    const m = magnitudeOf(model, l, v) + tint + dimming(l.altitude)
    out.brightest = Math.min(out.brightest ?? 99, m)
    if (m < limit) out.seen++
    if (m < dark) out.seenInTheDark++
    return true
  }
  const n = fleet.near(ms, 0.35, list)
  for (let k = 0; k < n; k++) {
    const i = list[k]!
    count(fleet.placeOf(i, era), fleet.modelOf(i, era), fleet.tint[i]!)
  }
  for (const s of stringsAt(ms)) for (let i = 0; i < s.count; i++) if (count(placeOf(s.orbit(i, ms), 0), STRING, 0)) out.strung++
  return out
}

export interface StationNow extends Shining {
  look: Look
  /** Kilometres above the ground. */
  up: number
  sunlit: boolean
  basis: 'known' | 'typical'
}

/** The space station, wherever it is, or null in the years without one. */
export function stationNow(ms: number, limit = limitAt(ms)): StationNow | null {
  const basis = stationBasis(ms)
  if (!basis) return null
  const v = vantage(ms)
  const p = stationAt(ms)
  const look = lookAt(p, v.turn)
  const sunlit = isLit(p, v.sun)
  const magnitude = stationMagnitude(look, v, ms)
  return { look, altitude: look.altitude, azimuth: look.azimuth, up: aloft(p), sunlit, magnitude, visible: sunlit && look.altitude > 0 && magnitude + dimming(look.altitude) < limit, basis }
}

/** The next pass of the station that the eye can see and whose time is known, within ten days. */
export const nextPass = (ms: number): Pass | null => passes(ms, ms + 10 * DAY).find((p) => p.visible && p.basis === 'known') ?? null

export interface SkyNow {
  limit: number
  planets: PlanetUp[]
  station: StationNow | null
  next: Pass | null
  /** Null until the snapshot has arrived. */
  satellites: Satellites | null
}

export function skyNow(ms: number, fleet: Fleet | null, air: Readonly<Air> = CLEAR_NIGHT): SkyNow {
  const limit = limitAt(ms, air)
  return { limit, planets: planetsUp(ms, limit), station: stationNow(ms, limit), next: nextPass(ms), satellites: fleet && satellitesUp(ms, fleet, air) }
}

const day = new Intl.DateTimeFormat('en-US', { timeZone: 'America/Chicago', weekday: 'short', month: 'short', day: 'numeric' })

/** The sky on the desk: the number that matters, then up to four more. */
export function readings(ms: number, fleet: Fleet | null, air: Readonly<Air> = CLEAR_NIGHT): Reading[] {
  const now = skyNow(ms, fleet, air)
  const out: Reading[] = []
  const closed = clouded(air)
  const s = now.satellites
  if (s?.orbiting === 0) out.push({ label: 'Starlink satellites above Memphis', value: '0', basis: 'observed', note: 'The first sixty were launched on May 23, 2019, in the evening.' })
  else if (s) {
    const basis: Basis = s.actual ? 'observed' : 'simulated'
    const source = s.strung ? `${s.strung} of them are the string of lights, rebuilt from sightings elsewhere. The others: typical, not actual.` : s.actual ? SAVED : typical(ms, fleet!)
    out.push({ label: 'Starlink satellites above Memphis', value: String(s.above), basis, note: `Higher than ${COUNTED} degrees, of ${round(s.orbiting)} ${s.actual ? 'whose orbits are published' : 'in orbit'}. ${source}` })
    if (s.above) {
      const night = sunPosition(ms, ORIGIN.lat, ORIGIN.lon).altitude < -0.8
      const all = night ? 'So high up the sun has not set.' : 'By day the sky outshines them.'
      const shade = s.sunlit ? 'The others are in the shadow of the Earth and dark. Made visible, they are the blue ones.' : 'They are all in the shadow of the Earth and dark. Made visible, they are blue.'
      out.push({ label: night ? 'Still in sunlight' : 'In sunlight', value: String(s.sunlit), basis, note: s.sunlit < s.above ? shade : all })
      // How bright they are is only known on average.
      const lights = s.seenInTheDark > s.seen ? ` With the lights of the city out there would be ${s.seenInTheDark}.` : ''
      out.push({
        label: 'Bright enough for the eye',
        value: closed ? '0' : String(s.seen),
        basis: 'simulated',
        note: closed ? `Clouds cover the sky. Without them it would be ${s.seen}.` : `In this sky the eye makes out nothing fainter than about magnitude ${signed(now.limit, 0)}.${lights}`,
      })
    }
  }
  const { next, station } = now
  if (station && station.altitude > 0) {
    const light = !station.sunlit ? 'In the shadow of the Earth, and so not to be seen.' : closed ? 'In sunlight, but behind clouds.' : `In sunlight, magnitude ${signed(station.magnitude)}${faint(station)}.`
    out.push({ label: 'Space station', value: `${Math.round(station.altitude)}\u00b0 up in the ${point(station.azimuth)}`, basis: station.basis === 'known' ? 'observed' : 'simulated', note: `${light} ${station.basis === 'known' ? FROM_NASA : NOT_ACTUAL}` })
  } else if (next) out.push({ label: 'Space station', value: `${day.format(next.rise)}, ${formatTime(next.lit!.from)}`, basis: 'observed', note: `The next pass that can be seen: ${degrees(next.height)} high, magnitude ${signed(next.magnitude)}. ${FROM_NASA}` })
  const seen = now.planets.filter((p) => p.visible).map((p) => p.planet.name)
  const hidden = closed && seen.length > 0
  out.push({ label: 'Visible planets', value: hidden || !seen.length ? 'none' : seen.join(', '), basis: 'observed', note: `${hidden ? `Clouds cover the sky. Without them: ${and(seen)}. ` : ''}Calculated from the theory VSOP87, good to about a minute of arc.` })
  return out
}

// --- What to say about one of them -------------------------------------------------------------------------------------

export interface Told {
  title: string
  detail: string
  basis: Basis
}

const where = (altitude: number, azimuth: number) => `${altitude < 0.5 ? 'just above the horizon' : `${degrees(altitude)} up`} in the ${point(azimuth)}`
const faint = ({ visible }: Pick<Shining, 'visible'>) => (visible ? '' : ', too faint for the eye in this sky')

export function describePlanet(p: PlanetUp): Told {
  const { altitude, azimuth, magnitude } = p
  const { name, distance, elongation, evening } = p.planet
  const star = name === 'Venus' && elongation > 12 ? (evening ? 'The evening star. ' : 'The morning star. ') : ''
  const minutes = distance * 8.317
  const ago = minutes < 100 ? `${Math.round(minutes)} minutes` : `${(minutes / 60).toFixed(1)} hours`
  return {
    title: name,
    detail: `${star}${where(altitude, azimuth).replace(/^./, (c) => c.toUpperCase())}, magnitude ${signed(magnitude)}${faint(p)}. The light left it ${ago} ago, ${round(distance * 92.956)} million miles away.`,
    basis: 'observed',
  }
}

export function describeStation(s: StationNow): Told {
  const light = s.sunlit ? `In sunlight, magnitude ${signed(s.magnitude)}${faint(s)}.` : 'In the shadow of the Earth, and so not to be seen.'
  return { title: STATION, detail: `${miles(s.up)} miles up and ${miles(s.look.range)} miles away. ${light} ${s.basis === 'known' ? FROM_NASA : NOT_ACTUAL}`, basis: s.basis === 'known' ? 'observed' : 'simulated' }
}

export function describeSatellite(ms: number, fleet: Fleet, i: number, limit: number): Told {
  const era = fleet.era(ms)
  const v = vantage(ms)
  const p = fleet.placeOf(i, era)
  const l = lookAt(p, v.turn)
  const m = magnitudeOf(fleet.modelOf(i, era), l, v) + fleet.tint[i]!
  const light = isLit(p, v.sun) ? `In sunlight, magnitude ${signed(m)}${faint({ visible: m + dimming(l.altitude) < limit })}.` : 'In the shadow of the Earth.'
  const place = `${miles(aloft(p))} miles up and ${miles(l.range)} miles away.`
  return { ...nameOf(fleet, i, era), detail: era.actual ? `${born(fleet, i, era)}. ${place} ${light}` : `${place} ${light} ${typical(ms, fleet)}` }
}

/** Only the real ones have a name. */
const nameOf = (fleet: Fleet, i: number, era: Era): Pick<Told, 'title' | 'basis'> => (era.actual ? { title: `Starlink ${fleet.number[i]}`, basis: 'observed' } : { title: 'Starlink satellite', basis: 'simulated' })

/** Model and day of launch of a satellite of the snapshot. */
function born(fleet: Fleet, i: number, era: Era): string {
  const [y, month, d] = fleet.launchOf(i).date.split('-').map(Number)
  const launched = new Date(Date.UTC(y!, month! - 1, d)).toLocaleDateString('en-US', { timeZone: 'UTC', month: 'long', day: 'numeric', year: 'numeric' })
  return `Model ${MODELS[fleet.modelOf(i, era)]}, launched on ${launched}`
}

const DAYS_BEFORE = { '2021-036': 'Sixty of them, launched eight days before', '2021-038': 'Sixty more, launched two days before' } as Record<string, string>

export function describeString(s: StringOfLights): Told {
  return {
    title: 'String of Starlink satellites',
    detail: `${DAYS_BEFORE[s.launch]}: probably the lights that people downtown and in Midtown posted pictures of that night. Path and time are rebuilt from sightings elsewhere, the brightness is assumed.`,
    basis: 'reconstructed',
  }
}

/**
 * What becomes of the light of something in orbit until it sets, in words that stay true on the way. Whoever looks along with
 * it always sees it, so the words also say when the eye would not.
 */
function lightAhead(place: (ms: number) => Vec, magnitude: (l: Look, v: Vantage, ms: number) => number, limit: number, ms: number): string {
  const lit = isLit(place(ms), vantage(ms).sun)
  let turns = 0
  let seen = 0
  let steps = 0
  for (let t = ms; t < ms + 1200000; t += 5000) {
    const v = vantage(t)
    const p = place(t)
    const l = lookAt(p, v.turn)
    if (l.altitude < 0) break
    const now = isLit(p, v.sun)
    if (now !== lit && !turns) turns = t
    if (l.altitude < COUNTED) continue
    steps++
    if (now && magnitude(l, v, t) + dimming(l.altitude) < limit) seen++
  }
  const light = lit ? (turns ? `In sunlight until ${formatTime(turns)}, then in the shadow of the Earth.` : 'In sunlight all the way.') : `In the shadow of the Earth${turns ? ` until ${formatTime(turns)}` : ''}.`
  if (!seen) return `${light} The eye could not see it from here, so it is made visible.`
  return seen < steps ? `${light} Where the eye would lose it, it is made visible.` : light
}

/** For looking along with the station or a satellite: nothing that is out of date a minute later. */
export function rideStation(ms: number, limit: number): Told {
  const { basis, up } = stationNow(ms, limit)!
  const size = ms > Date.UTC(2009, 2, 20) ? 'As long as a football field, ' : ''
  return { title: STATION, detail: `${size}${miles(up)} miles up. ${lightAhead((t) => stationAt(t), stationMagnitude, limit, ms)} ${basis === 'known' ? FROM_NASA : NOT_ACTUAL}`, basis: basis === 'known' ? 'observed' : 'simulated' }
}

export function rideSatellite(ms: number, fleet: Fleet, i: number, limit: number): Told {
  const model = fleet.modelOf(i, fleet.era(ms))
  const light = lightAhead((t) => fleet.placeOf(i, fleet.era(t)), (l, v) => magnitudeOf(model, l, v) + fleet.tint[i]!, limit, ms)
  const era = fleet.era(ms)
  const up = miles(aloft(fleet.placeOf(i, era)))
  return { ...nameOf(fleet, i, era), detail: era.actual ? `${born(fleet, i, era)}. ${up} miles up. ${light}` : `${up} miles up. ${light} ${typical(ms, fleet)}` }
}

// --- Happenings ----------------------------------------------------------------------------------------------------------

/** Open spots to look up from: over the river towards the west and north, and from the river towards the city. */
const BLUFF: Spot = [-60, -640, 24]
const RIVER: Spot = [-620, -420, 12]

/** A view with something at a bearing and height in its upper half and the city or the river below. */
function viewTo(azimuth: number, altitude: number): ViewSpec {
  const from = azimuth > 15 && azimuth < 195 ? RIVER : BLUFF
  const a = (azimuth * Math.PI) / 180
  const up = (clamp(altitude * 0.55, 6, 38) * Math.PI) / 180
  return { from, to: [from[0] + 1000 * Math.sin(a) * Math.cos(up), from[1] + 1000 * Math.cos(a) * Math.cos(up), from[2] + 1000 * Math.sin(up)], fov: 60 }
}

/** When a string can be seen higher than ten degrees, judged by its first and last satellite. */
function crossing(s: StringOfLights, from: number, to: number): { from: number; until: number; height: number; at: number } | null {
  let out: { from: number; until: number; height: number; at: number } | null = null
  for (let ms = from; ms < to; ms += 5000) {
    const v = vantage(ms)
    if (v.sunHere[1] > -0.2) continue
    const limit = limitAt(ms)
    for (const i of [0, s.count - 1]) {
      const p = placeOf(s.orbit(i, ms), 0)
      const l = lookAt(p, v.turn)
      if (l.altitude < COUNTED || !isLit(p, v.sun) || magnitudeOf(STRING, l, v) + dimming(l.altitude) > limit) continue
      out ??= { from: ms, until: ms, height: 0, at: 0 }
      out.until = ms
      if (l.altitude > out.height) Object.assign(out, { height: l.altitude, at: l.azimuth })
    }
  }
  return out
}

let strung: Happening[] | null = null
function strings(): Happening[] {
  return (strung ??= STRINGS.flatMap((s, k) => {
    const c = crossing(s, fromLocal(2021, 5, 6, 21, 25), fromLocal(2021, 5, 6, 22, 5))
    if (!c) return []
    const how = `about ${Math.round(c.height)} degrees high in the ${point(c.at)}`
    return [
      {
        id: `space-string-${s.launch}`,
        channel: 'runway' as const,
        label: 'Sky',
        ms: c.from,
        until: c.until,
        title: k ? 'A second string climbs in the northwest' : 'A string of lights crosses the sky',
        detail: k
          ? `Sixty more satellites, launched two days before and still close together. They fade ${how}, where they enter the shadow of the Earth.`
          : `Sixty Starlink satellites, launched eight days before, pass ${how}. They are probably the lights that people downtown and in Midtown posted pictures of that night.`,
        basis: 'reconstructed' as const,
        view: viewTo(c.at, c.height),
      },
    ]
  }))
}

/** Height of the sun, degrees, below which no satellite at its usual height is still lit where it counts as up. */
function lastLight(ms: number): number {
  const a = EARTH + 480 + liftAt(ms)
  const away = Math.acos((EARTH * Math.cos(COUNTED * RAD)) / a) / RAD - COUNTED
  return -away - Math.acos((EARTH + 25) / a) / RAD
}

/** The night around a moment: from when until when the sun is below an altitude, or null in the short nights of summer. */
function below(altitude: number, middle: number): [from: number, until: number] | null {
  const high = (ms: number) => sunPosition(ms, ORIGIN.lat, ORIGIN.lon).altitude
  if (high(middle) > altitude) return null
  const cross = (day: number) => {
    let night = middle
    for (let i = 0; i < 24; i++) {
      const m = (day + night) / 2
      if (high(m) > altitude) day = m
      else night = m
    }
    return night
  }
  return [cross(middle - DAY / 2), cross(middle + DAY / 2)]
}

/** When a bright planet comes up or goes down in a dark sky, in the night around a midnight. */
function planetMoves(middle: number): Happening[] {
  const out: Happening[] = []
  const noon = middle - DAY / 2
  for (const p of planets(middle)) {
    if (p.magnitude > -1.2) continue
    const high = (ms: number) => equatorialToHorizontal(p.ra, p.dec, ms, ORIGIN.lat, ORIGIN.lon)
    // A few degrees up: by then it has cleared the haze and the trees.
    for (let ms = noon; ms < noon + DAY; ms += 1200000) {
      const up = high(ms).altitude > 4
      if (high(ms + 1200000).altitude > 4 === up) continue
      let [a, b] = [ms, ms + 1200000]
      for (let i = 0; i < 12; i++) {
        const m = (a + b) / 2
        if (high(m).altitude > 4 === up) a = m
        else b = m
      }
      if (sunPosition(b, ORIGIN.lat, ORIGIN.lon).altitude > -7) continue
      const at = high(b).azimuth
      const d = localParts(b)
      out.push({
        id: `space-${p.name}-${up ? 'set' : 'rise'}-${d.year}-${d.month}-${d.day}`,
        channel: 'runway',
        label: 'Sky',
        ms: b,
        title: up ? `${p.name} goes down over Arkansas` : `${p.name} comes up in the ${point(at)}`,
        detail: `Magnitude ${signed(p.magnitude)}: brighter than any star of the night sky${p.magnitude > -1.46 ? ' but Sirius' : ''}.`,
        basis: 'observed',
        view: viewTo(at, 8),
      })
    }
  }
  return out
}

const titleOf = (p: Pass) => (p.height > 65 ? 'The space station passes almost overhead' : 'The space station passes')

function passing(p: Pass): Happening {
  const lit = p.lit!
  const late = lit.from - p.rise > 20000
  const start = late ? `It comes out of the shadow of the Earth in the ${point(lit.at)} at ${formatTime(lit.from)}` : `Look ${point(p.riseAt)} at ${formatTime(p.rise)}`
  const top = p.top > lit.from ? `, highest at ${formatTime(p.top)}, ${where(p.height, p.topAt)}` : ''
  return {
    id: `space-station-${Math.round(p.top / 60000)}`,
    channel: 'runway',
    label: 'Sky',
    ms: lit.from,
    until: lit.until,
    title: titleOf(p),
    detail: `${start}${top}. Magnitude ${signed(p.magnitude)}. ${FROM_NASA}`,
    basis: 'observed',
    view: viewTo(late ? lit.at : p.riseAt, Math.min(p.height, 40)),
  }
}

/** From when on enough satellites are up for their going dark to be an event. */
const THOUSANDS = Date.UTC(2022, 0, 1)
/** Kept, because the desk asks for the same nights again and again. */
const nights = new Map<number, Happening[]>()

/** What every night has, by its middle: bright planets that come and go, and the hour when no satellite is lit any more. */
function nightly(middle: number): Happening[] {
  const known = nights.get(middle)
  if (known) return known
  const out = planetMoves(middle)
  const dark = middle > THOUSANDS ? below(lastLight(middle), middle) : null
  if (dark) {
    const d = localParts(dark[0])
    out.push({
      id: `space-dark-${d.year}-${d.month}-${d.day}`,
      channel: 'runway',
      label: 'Sky',
      ms: dark[0],
      until: dark[1],
      title: 'The last satellites go dark',
      detail: `From now until about ${formatTime(dark[1])} the shadow of the Earth covers every Starlink satellite higher than ${COUNTED} degrees over Memphis.`,
      basis: 'simulated',
    })
  }
  if (nights.size > 60) nights.clear()
  nights.set(middle, out)
  return out
}

/** What of all this is worth a mark on the tape: the strings of 2021, and passes of the station that are high enough. */
export function skyMoments(from: number, to: number): Moment[] {
  const out: Moment[] = strings().map(({ ms, title, basis }) => ({ ms, label: title, basis }))
  for (const p of passes(from - 600000, to)) if (p.visible && p.basis === 'known' && p.height > 25) out.push({ ms: p.lit!.from, label: titleOf(p), basis: 'observed' })
  return out.filter((m) => m.ms >= from && m.ms < to)
}

/** What the sky has for the tape, starting inside [from, to). Only passes whose time is known, no made-up ones. */
export function happenings(from: number, to: number): Happening[] {
  const out: Happening[] = []
  for (const s of strings()) out.push(s)
  for (const p of passes(from - 600000, to)) if (p.visible && p.basis === 'known') out.push(passing(p))
  // Memphis lies on the meridian of its time zone: the sun is lowest at six in universal time, give or take a quarter of an hour.
  for (let middle = Math.floor(from / DAY) * DAY + DAY / 4; middle < to + DAY / 2; middle += DAY) out.push(...nightly(middle))
  return out.filter((h) => h.ms >= from && h.ms < to).sort((a, b) => a.ms - b.ms)
}
