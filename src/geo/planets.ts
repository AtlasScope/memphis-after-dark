/**
 * The planets one can see from a city street, for any night the clock can reach.
 *
 * Places come from VSOP87D (Bretagnon and Francou 1988) cut down to its 470 largest terms by pipeline/planets.py; they
 * stay within half an arc minute of JPL Horizons from 1900 to 2100 (tests/space.test.ts). Brightness follows
 * Mallama and Hilton 2018, the formulas behind the Astronomical Almanac.
 */
import { julianDay } from './astronomy'
import table from './planets.json'

const RAD = Math.PI / 180
/** Days light needs to cross one astronomical unit. */
const LIGHT = 0.0057755183

export const PLANET_NAMES = ['Mercury', 'Venus', 'Mars', 'Jupiter', 'Saturn', 'Uranus', 'Neptune'] as const
export type PlanetName = (typeof PLANET_NAMES)[number]

export interface Planet {
  name: PlanetName
  /** Right ascension and declination, mean equinox of date, degrees. */
  ra: number
  dec: number
  /** Visual magnitude above the air. */
  magnitude: number
  /** Distance from the Earth, astronomical units. */
  distance: number
  /** Share of the disc that is lit, 0..1. */
  lit: number
  /** Degrees away from the sun. */
  elongation: number
  /** Whether it stands east of the sun, and so in the evening sky. */
  evening: boolean
}

/** Colour index B-V, for a tint on the same scale as the stars. */
export const PLANET_BV: Record<PlanetName, number> = { Mercury: 0.97, Venus: 0.81, Mars: 1.43, Jupiter: 0.87, Saturn: 1.09, Uranus: 0.5, Neptune: 0.41 }

type Vec = [x: number, y: number, z: number]
type Series = readonly (readonly (readonly number[])[])[]
const SERIES = table as Record<string, Series>

/** One coordinate: the sum over powers of t of A cos(B + C t). */
function add(powers: readonly (readonly number[])[], t: number): number {
  let total = 0
  for (let p = powers.length - 1; p >= 0; p--) {
    const terms = powers[p]!
    let s = 0
    for (let i = 0; i < terms.length; i += 3) s += terms[i]! * Math.cos(terms[i + 1]! * 1e-4 + terms[i + 2]! * 1e-3 * t)
    total = total * t + s
  }
  return total * 1e-7
}

/** Heliocentric place at a Julian day of uniform time: ecliptic longitude and latitude of date and distance. */
function around(body: string, jd: number): { l: number; b: number; r: number; at: Vec } {
  const s = SERIES[body]!
  const t = (jd - 2451545) / 365250
  const l = add(s[0]!, t)
  const b = add(s[1]!, t)
  const r = add(s[2]!, t)
  return { l, b, r, at: [r * Math.cos(b) * Math.cos(l), r * Math.cos(b) * Math.sin(l), r * Math.sin(b)] }
}

/** Seconds that uniform time runs ahead of the Earth's rotation; a parabola through 1900, 2000 and 2100 is plenty here. */
const lead = (year: number) => 64 + 0.93 * (year - 2000) + 0.0026 * (year - 2000) ** 2

function brightness(name: PlanetName, r: number, d: number, phase: number, rings: number, year: number): number {
  const a = phase
  const far = 5 * Math.log10(r * d)
  switch (name) {
    case 'Mercury':
      return far - 0.613 + a * (6.328e-2 + a * (-1.6336e-3 + a * (3.3644e-5 + a * (-3.4265e-7 + a * (1.6893e-9 - a * 3.0334e-12)))))
    case 'Venus':
      return far + (a < 163.7 ? -4.384 + a * (-1.044e-3 + a * (3.687e-4 + a * (-2.814e-6 + a * 8.938e-9))) : 236.05828 + a * (-2.81914 + a * 8.39034e-3))
    case 'Mars':
      return far - 1.601 + a * (2.267e-2 - a * 1.302e-4)
    case 'Jupiter':
      return far - 9.395 + a * (-3.7e-4 + a * 6.16e-4)
    case 'Saturn':
      return far - 8.914 - 1.825 * rings + 0.026 * a - 0.378 * rings * Math.exp(-2.25 * a)
    case 'Uranus':
      return far - 7.11 + a * (6.587e-3 + a * 1.045e-4)
    case 'Neptune':
      // It has grown brighter since 1980, for reasons in its own clouds.
      return far - (year > 2000 ? 7 : year < 1980 ? 6.89 : 6.89 + 0.0054 * (year - 1980))
  }
}

/** All seven planets as seen from the centre of the Earth at a moment. */
export function planets(ms: number): Planet[] {
  const day = julianDay(ms)
  const year = 2000 + (day - 2451545) / 365.25
  const jd = day + lead(year) / 86400
  const T = (jd - 2451545) / 36525
  const eps = (23.439291 - 0.0130042 * T) * RAD
  const earth = around('earth', jd)
  const before = around('earth', jd - 0.05)
  // Seen where it was when the light left, against an Earth of that same instant: that takes in the aberration too.
  const earthAt = (ago: number): Vec => earth.at.map((v, i) => v - ((v - before.at[i]!) * ago) / 0.05) as Vec
  const sunL = earth.l + Math.PI
  return PLANET_NAMES.map((name) => {
    const body = name.toLowerCase()
    let ago = 0
    let p = around(body, jd)
    let v: Vec = [0, 0, 0]
    let d = 0
    for (let k = 0; k < 2; k++) {
      const e = earthAt(ago)
      v = [p.at[0] - e[0], p.at[1] - e[1], p.at[2] - e[2]]
      d = Math.hypot(...v)
      if (k) break
      ago = d * LIGHT
      p = around(body, jd - ago)
    }
    const y = v[1] * Math.cos(eps) - v[2] * Math.sin(eps)
    const z = v[1] * Math.sin(eps) + v[2] * Math.cos(eps)
    const between = (a: number, b: number, c: number) => Math.acos(Math.max(-1, Math.min(1, (a * a + b * b - c * c) / (2 * a * b))))
    const phase = between(p.r, d, earth.r) / RAD
    const lon = Math.atan2(v[1], v[0])
    let rings = 0
    if (name === 'Saturn') {
      // How far the rings are open, as the sun and we both see them (Meeus, chapter 45).
      const i = (28.075216 - 0.012998 * T) * RAD
      const node = (169.50847 + 1.394681 * T) * RAD
      const open = (l: number, b: number) => Math.sin(i) * Math.cos(b) * Math.sin(l - node) - Math.cos(i) * Math.sin(b)
      const product = open(lon, Math.asin(v[2] / d)) * open(p.l, p.b)
      rings = product > 0 ? Math.sqrt(product) : 0
    }
    return {
      name,
      ra: ((Math.atan2(y, v[0]) / RAD) % 360 + 360) % 360,
      dec: Math.asin(z / d) / RAD,
      magnitude: brightness(name, p.r, d, phase, rings, year),
      distance: d,
      lit: (1 + Math.cos(phase * RAD)) / 2,
      elongation: between(earth.r, d, p.r) / RAD,
      evening: Math.sin(lon - sunL) > 0,
    }
  })
}

// --- The stars behind them ---------------------------------------------------------------------------------------------

/** Precession from the equinox of 2000 to `t` centuries later, row by row (IAU 1976). */
function precession(t: number): number[] {
  const angle = (a: number, b: number) => (t * (a + t * b) * RAD) / 3600
  const [z, w, q] = [angle(2306.2181, 0.30188), angle(2306.2181, 1.09468), angle(2004.3109, -0.42665)]
  const [cz, sz, cw, sw, cq, sq] = [Math.cos(z), Math.sin(z), Math.cos(w), Math.sin(w), Math.cos(q), Math.sin(q)]
  return [cw * cq * cz - sw * sz, -cw * cq * sz - sw * cz, -cw * sq, sw * cq * cz + cw * sz, -sw * cq * sz + cw * cz, -sw * sq, sq * cz, -sq * sz, cq]
}

/** Centuries after 2000 for whose equinox pipeline/sky.py has packed the stars. */
const STARS = precession(0.269)

/**
 * Turns a direction of date into the frame that the stars are packed in, row by row. Without it the planets of 1900 stand
 * 1.8 degrees away from where they belong among the stars.
 */
export function starFrame(ms: number): number[] {
  const p = precession((julianDay(ms) - 2451545) / 36525)
  return Array.from({ length: 9 }, (_, i) => [0, 1, 2].reduce((a, k) => a + STARS[Math.floor(i / 3) * 3 + k]! * p[(i % 3) * 3 + k]!, 0))
}
