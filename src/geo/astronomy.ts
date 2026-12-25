/**
 * Sun, moon and planet positions for the Memphis sky.
 * Low-precision series after Meeus, "Astronomical Algorithms" (sun about 0.01 deg,
 * moon about 0.1 deg, planets a few arcminutes): far finer than the eye can tell here.
 */
const RAD = Math.PI / 180
const sin = (d: number) => Math.sin(d * RAD)
const cos = (d: number) => Math.cos(d * RAD)
const norm360 = (d: number) => ((d % 360) + 360) % 360

export interface Horizontal {
  /** Degrees above the horizon (geometric, before refraction). */
  altitude: number
  /** Degrees clockwise from north. */
  azimuth: number
}

export interface MoonState extends Horizontal {
  /** Illuminated fraction 0..1. */
  illumination: number
  /** Ecliptic elongation from the sun, 0 new, 180 full, 0..360. */
  phaseAngle: number
  distanceKm: number
  /** Angular semi-diameter in degrees. */
  semiDiameter: number
}

export const julianDay = (ms: number) => ms / 86400000 + 2440587.5
const centuries = (ms: number) => (julianDay(ms) - 2451545) / 36525

/** Greenwich mean sidereal time in degrees. */
export function siderealTime(ms: number): number {
  const d = julianDay(ms) - 2451545
  const t = d / 36525
  return norm360(280.46061837 + 360.98564736629 * d + 0.000387933 * t * t)
}

export function equatorialToHorizontal(raDeg: number, decDeg: number, ms: number, lat: number, lon: number): Horizontal {
  const h = norm360(siderealTime(ms) + lon - raDeg)
  const sinAlt = sin(lat) * sin(decDeg) + cos(lat) * cos(decDeg) * cos(h)
  const altitude = Math.asin(Math.max(-1, Math.min(1, sinAlt))) / RAD
  const y = -cos(decDeg) * sin(h)
  const x = sin(decDeg) * cos(lat) - cos(decDeg) * sin(lat) * cos(h)
  return { altitude, azimuth: norm360(Math.atan2(y, x) / RAD) }
}

function eclipticToEquatorial(lambda: number, beta: number, eps: number) {
  const ra = Math.atan2(sin(lambda) * cos(eps) - Math.tan(beta * RAD) * sin(eps), cos(lambda)) / RAD
  const dec = Math.asin(sin(beta) * cos(eps) + cos(beta) * sin(eps) * sin(lambda)) / RAD
  return { ra: norm360(ra), dec }
}

const obliquity = (t: number) => 23.439291 - 0.0130042 * t

function sunLongitude(t: number) {
  const L0 = 280.46646 + 36000.76983 * t + 0.0003032 * t * t
  const M = 357.52911 + 35999.05029 * t - 0.0001537 * t * t
  const C = (1.914602 - 0.004817 * t) * sin(M) + (0.019993 - 0.000101 * t) * sin(2 * M) + 0.000289 * sin(3 * M)
  const omega = 125.04 - 1934.136 * t
  const e = 0.016708634 - 0.000042037 * t
  const v = M + C
  return { lambda: norm360(L0 + C - 0.00569 - 0.00478 * sin(omega)), r: (1.000001018 * (1 - e * e)) / (1 + e * cos(v)) }
}

export function sunPosition(ms: number, lat: number, lon: number): Horizontal {
  const t = centuries(ms)
  const { lambda } = sunLongitude(t)
  const { ra, dec } = eclipticToEquatorial(lambda, 0, obliquity(t))
  return equatorialToHorizontal(ra, dec, ms, lat, lon)
}

export function moonPosition(ms: number, lat: number, lon: number): MoonState {
  const t = centuries(ms)
  const L = 218.3164477 + 481267.88123421 * t
  const D = 297.8501921 + 445267.1114034 * t
  const M = 357.5291092 + 35999.0502909 * t
  const Mp = 134.9633964 + 477198.8675055 * t
  const Fm = 93.272095 + 483202.0175233 * t
  const lambda =
    L +
    6.288774 * sin(Mp) +
    1.274027 * sin(2 * D - Mp) +
    0.658314 * sin(2 * D) +
    0.213618 * sin(2 * Mp) -
    0.185116 * sin(M) -
    0.114332 * sin(2 * Fm) +
    0.058793 * sin(2 * D - 2 * Mp) +
    0.057066 * sin(2 * D - M - Mp) +
    0.053322 * sin(2 * D + Mp) +
    0.045758 * sin(2 * D - M) -
    0.040923 * sin(M - Mp) -
    0.03472 * sin(D) -
    0.030383 * sin(M + Mp)
  const beta =
    5.128122 * sin(Fm) +
    0.280602 * sin(Mp + Fm) +
    0.277693 * sin(Mp - Fm) +
    0.173237 * sin(2 * D - Fm) +
    0.055413 * sin(2 * D - Mp + Fm) +
    0.046271 * sin(2 * D - Mp - Fm) +
    0.032573 * sin(2 * D + Fm)
  const distanceKm = 385000.56 - 20905.355 * cos(Mp) - 3699.111 * cos(2 * D - Mp) - 2955.968 * cos(2 * D) - 569.925 * cos(2 * Mp) + 48.888 * cos(M)
  const eps = obliquity(t)
  const { ra, dec } = eclipticToEquatorial(norm360(lambda), beta, eps)
  const h = equatorialToHorizontal(ra, dec, ms, lat, lon)
  // Topocentric parallax lowers the moon by up to about a degree.
  const parallax = Math.asin(6378.14 / distanceKm) / RAD
  const altitude = h.altitude - parallax * cos(h.altitude)
  const sunL = sunLongitude(t).lambda
  const elong = norm360(lambda - sunL)
  const psi = Math.acos(cos(beta) * cos(lambda - sunL)) / RAD
  return {
    altitude,
    azimuth: h.azimuth,
    illumination: (1 - Math.cos(psi * RAD)) / 2,
    phaseAngle: elong,
    distanceKm,
    semiDiameter: Math.asin(1737.4 / distanceKm) / RAD,
  }
}

// Keplerian elements and rates, J2000 ecliptic (Standish, JPL, valid 1800-2050).
type Elements = [a: number, e: number, i: number, L: number, w: number, node: number]
const PLANETS: Record<string, { el: Elements; rate: Elements; mag: number; color: [number, number, number] }> = {
  mercury: {
    el: [0.38709927, 0.20563593, 7.00497902, 252.2503235, 77.45779628, 48.33076593],
    rate: [0.00000037, 0.00001906, -0.00594749, 149472.67411175, 0.16047689, -0.12534081],
    mag: 0.2,
    color: [1, 0.93, 0.85],
  },
  venus: {
    el: [0.72333566, 0.00677672, 3.39467605, 181.9790995, 131.60246718, 76.67984255],
    rate: [0.0000039, -0.00004107, -0.0007889, 58517.81538729, 0.00268329, -0.27769418],
    mag: -4.2,
    color: [1, 0.98, 0.92],
  },
  mars: {
    el: [1.52371034, 0.0933941, 1.84969142, -4.55343205, -23.94362959, 49.55953891],
    rate: [0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343],
    mag: 0.4,
    color: [1, 0.62, 0.42],
  },
  jupiter: {
    el: [5.202887, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909],
    rate: [-0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106],
    mag: -2.4,
    color: [1, 0.95, 0.86],
  },
  saturn: {
    el: [9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448],
    rate: [-0.0012506, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794],
    mag: 0.5,
    color: [1, 0.93, 0.76],
  },
}
const EARTH: { el: Elements; rate: Elements } = {
  el: [1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0],
  rate: [0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0],
}

function heliocentric(p: { el: Elements; rate: Elements }, t: number): [number, number, number] {
  const [a, e, i, L, w, node] = p.el.map((v, k) => v + p.rate[k]! * t) as Elements
  const M = norm360(L - w) * RAD
  let E = M + e * Math.sin(M)
  for (let k = 0; k < 6; k++) E -= (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E))
  const xp = a * (Math.cos(E) - e)
  const yp = a * Math.sqrt(1 - e * e) * Math.sin(E)
  const o = w - node
  return [
    (cos(o) * cos(node) - sin(o) * sin(node) * cos(i)) * xp + (-sin(o) * cos(node) - cos(o) * sin(node) * cos(i)) * yp,
    (cos(o) * sin(node) + sin(o) * cos(node) * cos(i)) * xp + (-sin(o) * sin(node) + cos(o) * cos(node) * cos(i)) * yp,
    sin(o) * sin(i) * xp + cos(o) * sin(i) * yp,
  ]
}

export interface PlanetState {
  name: string
  ra: number
  dec: number
  magnitude: number
  color: [number, number, number]
}

/** Geocentric equatorial positions of the naked-eye planets. */
export function planetPositions(ms: number): PlanetState[] {
  const t = centuries(ms)
  const earth = heliocentric(EARTH, t)
  const eps = obliquity(t)
  return Object.entries(PLANETS).map(([name, p]) => {
    const h = heliocentric(p, t)
    const x = h[0] - earth[0]
    const y = h[1] - earth[1]
    const z = h[2] - earth[2]
    const ye = y * cos(eps) - z * sin(eps)
    const ze = y * sin(eps) + z * cos(eps)
    // Precess roughly from J2000 to date so planets sit right among the date-of-epoch sun and moon.
    const ra = norm360(Math.atan2(ye, x) / RAD + 1.281 * (t / 1) * cos(eps))
    const dec = Math.atan2(ze, Math.hypot(x, ye)) / RAD
    return { name, ra, dec, magnitude: p.mag, color: p.color }
  })
}

export type SunEvent = 'sunrise' | 'sunset' | 'civilDawn' | 'civilDusk' | 'nauticalDusk' | 'astroDusk' | 'nauticalDawn' | 'astroDawn'
const EVENT_ALT: Record<SunEvent, [alt: number, rising: boolean]> = {
  sunrise: [-0.833, true],
  sunset: [-0.833, false],
  civilDawn: [-6, true],
  civilDusk: [-6, false],
  nauticalDawn: [-12, true],
  nauticalDusk: [-12, false],
  astroDawn: [-18, true],
  astroDusk: [-18, false],
}

/** First occurrence of a solar event at or after `fromMs`, within 25 hours; NaN if none. */
export function nextSunEvent(event: SunEvent, fromMs: number, lat: number, lon: number): number {
  const [target, rising] = EVENT_ALT[event]
  const step = 600000
  let prev = sunPosition(fromMs, lat, lon).altitude - target
  for (let t = fromMs + step; t <= fromMs + 25 * 3600000; t += step) {
    const cur = sunPosition(t, lat, lon).altitude - target
    if (rising ? prev < 0 && cur >= 0 : prev > 0 && cur <= 0) {
      let a = t - step
      let b = t
      for (let k = 0; k < 24; k++) {
        const m = (a + b) / 2
        const v = sunPosition(m, lat, lon).altitude - target
        if (rising ? v < 0 : v > 0) a = m
        else b = m
      }
      return (a + b) / 2
    }
    prev = cur
  }
  return NaN
}

/** Horizontal coordinates to a world-space unit vector (+X east, +Y up, -Z north). */
export function horizontalToVector(h: Horizontal): [number, number, number] {
  const c = cos(h.altitude)
  return [c * sin(h.azimuth), sin(h.altitude), -c * cos(h.azimuth)]
}
