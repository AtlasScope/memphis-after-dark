/**
 * Things in orbit as Memphis sees them: where they are, whether the sun still reaches them and how bright they look.
 *
 * Every orbit is a slightly eccentric circle whose plane is turned by the bulge of the Earth. pipeline/space.py fits its
 * numbers to better models: the Starlink satellites to SGP4, the space station to NASA's own ephemeris. The vertex shader
 * heavens.swarm.vert.glsl is the same formula. Units here are kilometres and radians, days for time; the frame has x
 * towards the spring equinox and z along the axis of the Earth.
 */
import { clamp } from '../core/math'
import { horizontalToVector, siderealTime, sunPosition } from './astronomy'
import data from './orbits.json'
import { ORIGIN } from './projection'

export type Vec = [x: number, y: number, z: number]

export const RAD = Math.PI / 180
export const TAU = Math.PI * 2
export const DAY = 86400000
/** WGS 72, as the published elements assume. */
const MU = 398600.8
export const EARTH = 6378.135
const J2 = 1.082616e-3
/** Half the ratio of the Earth's pear shape to its bulge: it lifts every low orbit a little in the south. */
const PEAR = 0.0011725

export interface Orbit {
  /** Where the plane rises through the equator, and its inclination. */
  node: number
  tilt: number
  /** Angle travelled from the node at the start of the count, turns a day, and turns a day per day. */
  angle: number
  rate: number
  change: number
  /** Eccentricity, towards the node and a quarter turn on. */
  ex: number
  ey: number
}

const mean = (rate: number) => Math.cbrt(MU / ((rate * TAU) / 86400) ** 2)

/** Mean radius of an orbit that goes round `rate` times a day. */
export function radiusOf(rate: number, tilt: number): number {
  const a = mean(rate)
  return a * (1 + 0.25 * J2 * (EARTH / a) ** 2 * (7 * Math.cos(tilt) ** 2 - 1))
}

/** How fast the plane turns, radians a day. The small second part is SGP4's too: without it a week costs five kilometres. */
export function nodeRateOf(rate: number, tilt: number): number {
  const k = 0.5 * J2 * (EARTH / mean(rate)) ** 2
  const c = Math.cos(tilt)
  return -3 * k * rate * TAU * c * (1 - k * (0.298 + 6.138 * c * c))
}

/** Position for an angle `u` travelled from the node `q`: the ellipse, and the wobbles that the bulge adds. */
export function locate(u: number, q: number, tilt: number, a: number, ex: number, ey: number, out: Vec): Vec {
  const c = Math.cos(tilt)
  const s = Math.sin(tilt)
  const cu = Math.cos(u)
  const su = Math.sin(u)
  const k = 0.5 * J2 * (EARTH / a) ** 2
  const s2 = 2 * su * cu
  const c2 = 1 - 2 * su * su
  const r = a * (1 - ex * cu - ey * su + 0.5 * k * s * s * c2)
  const w = u + 2 * (ex * su - ey * cu) - 0.25 * k * (7 * c * c - 1) * s2
  const node = q + 1.5 * k * c * s2
  const across = Math.sin(w) * Math.cos(tilt + 1.5 * k * c * s * c2)
  const cw = Math.cos(w)
  const cn = Math.cos(node)
  const sn = Math.sin(node)
  out[0] = r * (cw * cn - across * sn)
  out[1] = r * (cw * sn + across * cn)
  out[2] = r * Math.sin(w) * Math.sin(tilt + 1.5 * k * c * s * c2)
  return out
}

/** Position of an orbit some days after the start of its count. */
export function placeOf(o: Orbit, days: number, out: Vec = [0, 0, 0]): Vec {
  const u = o.angle + TAU * (((o.rate * days) % 1) + 0.5 * o.change * days * days)
  return locate(u, o.node + nodeRateOf(o.rate, o.tilt) * days, o.tilt, radiusOf(o.rate + o.change * days, o.tilt), o.ex, o.ey, out)
}

// --- Memphis and the sun ---------------------------------------------------------------------------------------------

const LAT = ORIGIN.lat * RAD

/** From the centre of the Earth to downtown, in the directions east, up and south. */
export const HERE: Readonly<Vec> = (() => {
  const s = Math.sin(LAT)
  const c = Math.cos(LAT)
  const squash = (1 - 1 / 298.257) ** 2
  const n = 6378.137 / Math.sqrt(c * c + squash * s * s)
  return [0, n * (c * c + squash * s * s) + 0.075, n * (1 - squash) * s * c]
})()

/** Rows east, up and south: they turn a vector of the orbits into the scene's x, y and z. */
export type Turn = [Vec, Vec, Vec]

export function turnAt(ms: number): Turn {
  const t = (siderealTime(ms) + ORIGIN.lon) * RAD
  const st = Math.sin(t)
  const ct = Math.cos(t)
  const s = Math.sin(LAT)
  const c = Math.cos(LAT)
  return [
    [-st, ct, 0],
    [c * ct, c * st, s],
    [s * ct, s * st, -c],
  ]
}

export interface Vantage {
  turn: Turn
  /** Towards the sun, in the frame of the orbits and in the scene's. */
  sun: Vec
  sunHere: Vec
}

/** Everything about the view from Memphis that depends on the hour alone. */
export function vantage(ms: number): Vantage {
  const turn = turnAt(ms)
  const h = horizontalToVector(sunPosition(ms, ORIGIN.lat, ORIGIN.lon))
  const back = (i: number) => turn[0][i]! * h[0] + turn[1][i]! * h[1] + turn[2][i]! * h[2]
  return { turn, sun: [back(0), back(1), back(2)], sunHere: h }
}

export interface Look {
  /** Unit vector in the scene: east, up, south. */
  dir: Vec
  /** Degrees above the horizon, and clockwise from north. */
  altitude: number
  azimuth: number
  /** Kilometres. */
  range: number
}

export const dot = (a: Readonly<Vec>, b: Readonly<Vec>): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

/** Where a thing in orbit stands in the sky, seen from downtown or from `off` that, kilometres east, up and south. */
export function lookAt(p: Readonly<Vec>, turn: Turn, off?: Readonly<Vec>): Look {
  const x = dot(turn[0], p) - HERE[0] - (off?.[0] ?? 0)
  const y = dot(turn[1], p) - HERE[1] - (off?.[1] ?? 0)
  const z = dot(turn[2], p) - HERE[2] - (off?.[2] ?? 0)
  const range = Math.hypot(x, y, z)
  return { dir: [x / range, y / range, z / range], altitude: Math.asin(y / range) / RAD, azimuth: (Math.atan2(x, -z) / RAD + 360) % 360, range }
}

// --- The last sunlight -----------------------------------------------------------------------------------------------

/**
 * Magnitudes that sunlight has lost in red, green and blue when the straight line to the sun passes at a height over the
 * ground: from `low` km up in equal steps. The spectrum behind it is worked out in pipeline/space.py.
 */
export const SHADE = data.shade as { low: number; step: number; lost: [number, number, number][] }

/** Height at which the straight line from a place in orbit to the sun passes the ground, km; large when nothing is in the way. */
export function clearance(p: Readonly<Vec>, sun: Readonly<Vec>): number {
  const along = dot(p, sun)
  if (along >= 0) return 1000
  const q: Vec = [p[0] - along * sun[0], p[1] - along * sun[1], p[2] - along * sun[2]]
  const r = Math.hypot(q[0], q[1], q[2])
  return r - (6378.14 - 21.4 * (q[2] / r) ** 2)
}

/** Colour of the sunlight that reaches a place in orbit, 1 in full sun. It cools a little, then reddens and goes out. */
export function sunlightOn(p: Readonly<Vec>, sun: Readonly<Vec>): Vec {
  const { low, step, lost } = SHADE
  const x = (clearance(p, sun) - low) / step
  if (x >= lost.length - 1) return [1, 1, 1]
  if (x <= 0) return [0, 0, 0]
  const i = Math.floor(x)
  const f = x - i
  const at = (c: 0 | 1 | 2) => 10 ** (-0.4 * (lost[i]![c] * (1 - f) + lost[i + 1]![c] * f))
  return [at(0), at(1), at(2)]
}

/** Whether most of the sun's light still arrives. */
export const isLit = (p: Readonly<Vec>, sun: Readonly<Vec>): boolean => clearance(p, sun) > 25

// --- Brightness ------------------------------------------------------------------------------------------------------

/** What is up there, in the order of pipeline/space.py, and a satellite of a fresh launch. */
export const MODELS = ['V1.0', 'VisorSat', 'V1.5', 'V2 Mini', 'V2 Mini for phones', 'V3', 'string'] as const
export const STRING = 6

/**
 * Magnitude at 1,000 km against the angle between the sun and the observer at the satellite, degrees: a + b x + c x2 + d x3.
 * Mallama and others: V1.0 and VisorSat from arXiv 2111.09735 (2021), the latter 0.6 brighter as they are by 2026 (arXiv
 * 2604.13145), V2 Mini and the model that reaches phones from arXiv 2502.03651 (2025). V1.5 has the curve of the V2 Mini at
 * its own mean of 6.34 (arXiv 2507.00107). V3 is unmeasured: the first ones are still low, so they get the mean of
 * satellites on their way up, 4.58 (arXiv 2405.12007).
 */
export const CURVES: readonly (readonly [a: number, b: number, c: number, d: number])[] = [
  [3.646, 0.05293, -2.857e-4, 0],
  [1.458, 0.11519, -5.907e-4, 0],
  [4.942, -0.00879, 8.483e-4, -5.784e-6],
  [5.822, -0.00879, 8.483e-4, -5.784e-6],
  [3.365, 0.06376, -1.716e-4, -1.139e-6],
  [3.182, -0.00879, 8.483e-4, -5.784e-6],
  // Assumed: through the air this makes 2.8 where the string stood. Satellites still climbing have 2.7 on average, but that
  // was measured on a later type (arXiv 2405.12007).
  [2.9, 0, 0, 0],
]
/** The angles at which anyone has measured them. Beyond, the curves would run off to wonders low in the glow of the sunset. */
export const MEASURED: readonly (readonly [from: number, to: number])[] = [
  [40, 130],
  [40, 130],
  [10, 155],
  [10, 155],
  [20, 155],
  [10, 155],
  [0, 180],
]

/** Angle at the satellite between the sun and Memphis, radians. */
export const phaseOf = (look: Look, v: Vantage): number => Math.acos(Math.max(-1, Math.min(1, -dot(look.dir, v.sunHere))))

/** Magnitude of a satellite in full sun, above the air. */
export function magnitudeOf(model: number, look: Look, v: Vantage): number {
  const [a, b, c, d] = CURVES[model]!
  const x = clamp(phaseOf(look, v) / RAD, ...MEASURED[model]!)
  return a + x * (b + x * (c + x * d)) + 5 * Math.log10(look.range / 1000)
}

/** Magnitudes lost in the air at a height above the horizon on a clear night, as the shaders have it. */
export const dimming = (altitude: number): number => 0.24 / (Math.sin(Math.max(0, altitude) * RAD) + 0.08)

// --- The space station -----------------------------------------------------------------------------------------------

const PATH = data.station
/** Its first part went up on 20 November 1998; NASA plans to bring it down around the end of 2030. */
const STATION_FIRST = Date.UTC(1998, 10, 20, 6, 40)
const STATION_LAST = Date.UTC(2031, 0, 1)

/** Whether the place of the station is known (NASA's ephemeris of 18 December 2026), only typical, or null when there is none. */
export function stationBasis(ms: number): 'known' | 'typical' | null {
  if (ms < STATION_FIRST || ms > STATION_LAST) return null
  return ms >= PATH.first && ms <= PATH.last ? 'known' : 'typical'
}

/**
 * Position of the space station. How the air slows it is known for the fifteen days of the ephemeris; before and after, it
 * goes on at the pace it has at their ends. There only its kind of motion is right, not its place.
 */
export function stationAt(ms: number, out: Vec = [0, 0, 0]): Vec {
  const s = PATH
  const t = (ms - s.epoch) / DAY
  const h = (clamp(ms, s.first, s.last) - s.epoch) / DAY
  const gained = h * (s.change + 0.5 * s.bend * h)
  const u = s.angle + TAU * (((s.rate * t) % 1) + h * h * (0.5 * s.change + (s.bend * h) / 6) + gained * (t - h))
  const a = radiusOf(s.rate + gained, s.tilt)
  const p = s.perigee + s.turning * t
  const pear = ((PEAR * EARTH) / a) * Math.sin(s.tilt)
  return locate(u, s.node + (nodeRateOf(s.rate, s.tilt) + s.slip) * t, s.tilt, a, s.e * Math.cos(p), s.e * Math.sin(p) + pear, out)
}

/**
 * Magnitude of the station in full sun, above the air. It is -1.8 at 1,000 km when half of it is lit and changes in step with
 * the angle: the rule behind the published predictions, which it meets to a tenth. It was smaller once.
 */
export function stationMagnitude(look: Look, v: Vantage, ms: number): number {
  const lit = 2 * (1 - phaseOf(look, v) / Math.PI)
  const year = 1970 + ms / (365.2425 * DAY)
  const smaller = year < 2001 ? 2 : year < 2006.7 ? 1.3 : year < 2009.2 ? 0.7 : 0
  return -1.8 + smaller + 5 * Math.log10(look.range / 1000) - 2.5 * Math.log10(Math.max(0.02, lit))
}

export interface Pass {
  /** When it stands ten degrees high on its way up, highest, and ten degrees high on its way down. */
  rise: number
  top: number
  set: number
  /** Degrees above the horizon at the highest point, and the bearings of the three. */
  height: number
  riseAt: number
  topAt: number
  setAt: number
  /** The part of it in sunlight with the height and bearing where that begins, or null when all lies in the Earth's shadow. */
  lit: { from: number; until: number; height: number; at: number } | null
  /** Its best magnitude in that part, above the air as almanacs give it. */
  magnitude: number
  /** Height of the sun over Memphis at the highest point, degrees. */
  sun: number
  /** The eye can see it: in sunlight, against a dark enough sky. */
  visible: boolean
  /** Whether the time comes from NASA's ephemeris or only shows what is usual. */
  basis: 'known' | 'typical'
}

const LOWEST = 10
const heightAt = (ms: number) => lookAt(stationAt(ms), turnAt(ms)).altitude
/** One day costs about a millisecond, and the desk asks for the same days again and again. */
const known = new Map<number, Pass[]>()

/** Passes of the space station over Memphis, higher than ten degrees, that begin between two moments. */
export function passes(from: number, to: number): Pass[] {
  const out: Pass[] = []
  for (let day = Math.floor(from / DAY); day * DAY < to; day++) {
    let list = known.get(day)
    if (!list) {
      if (known.size > 60) known.clear()
      known.set(day, (list = passesOf(day)))
    }
    for (const p of list) if (p.rise >= from && p.rise < to) out.push(p)
  }
  return out
}

function passesOf(day: number): Pass[] {
  const out: Pass[] = []
  let ms = Math.max(day * DAY, STATION_FIRST)
  const end = Math.min((day + 1) * DAY, STATION_LAST)
  if (ms >= end) return out
  const cross = (a: number, b: number) => {
    const up = heightAt(b) > LOWEST
    while (b - a > 200) {
      const m = (a + b) / 2
      if (heightAt(m) > LOWEST === up) b = m
      else a = m
    }
    return b
  }
  let h = heightAt(ms)
  // One that is under way at the start belongs to the day before.
  let rise = h > LOWEST ? NaN : null
  while (ms < end || rise) {
    const next = ms + (h < -50 ? 480000 : h < -25 ? 180000 : h < 0 ? 60000 : 20000)
    const g = heightAt(next)
    if (rise === null && g > LOWEST) {
      rise = cross(ms, next)
      if (rise >= end) break
    } else if (rise !== null && g <= LOWEST) {
      if (rise) out.push(describe(rise, cross(ms, next)))
      rise = null
    }
    ms = next
    h = g
  }
  return out
}

function describe(rise: number, set: number): Pass {
  let a = rise
  let b = set
  while (b - a > 300) {
    const third = (b - a) / 3
    if (heightAt(a + third) < heightAt(b - third)) a += third
    else b -= third
  }
  const top = (a + b) / 2
  let lit: Pass['lit'] = null
  let magnitude = 99
  for (let ms = rise; ms <= set; ms += 2000) {
    const v = vantage(ms)
    const p = stationAt(ms)
    if (!isLit(p, v.sun)) continue
    const l = lookAt(p, v.turn)
    if (lit) lit.until = ms
    else lit = { from: ms, until: ms, height: l.altitude, at: l.azimuth }
    magnitude = Math.min(magnitude, stationMagnitude(l, v, ms))
  }
  const at = (ms: number) => lookAt(stationAt(ms), turnAt(ms))
  const peak = at(top)
  const sun = sunPosition(top, ORIGIN.lat, ORIGIN.lon).altitude
  return {
    rise,
    top,
    set,
    height: peak.altitude,
    riseAt: at(rise).azimuth,
    topAt: peak.azimuth,
    setAt: at(set).azimuth,
    lit,
    magnitude,
    sun,
    visible: !!lit && sun < -4 && lit.until - lit.from > 15000,
    basis: stationBasis(top) ?? 'typical',
  }
}
