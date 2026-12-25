import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { PerspectiveCamera, Ray, Scene, Vector2, Vector3 } from 'three'
import { beforeAll, describe, expect, it } from 'vitest'
import { marksFor } from '../src/app/moments'
import { scenarioById } from '../src/city/scenarios'
import { CLEAR_NIGHT, describePlanet, describeSatellite, happenings, limitAt, planetsUp, readings, satellitesUp, skyMoments, skyNow, stationNow } from '../src/city/space'
import { fromLocal } from '../src/core/time'
import { BEND_STEP, CHANGE_STEP, census, Fleet, FLOOR, RADIUS_STEP, RATE_STEP, SHAPE_STEP, Sheet, SLOWEST, STRINGS, stringsAt } from '../src/geo/fleet'
import { DAY, dimming, EARTH, isLit, locate, lookAt, magnitudeOf, MEASURED, nodeRateOf, passes, placeOf, RAD, stationAt, stationBasis, STRING, sunlightOn, TAU, vantage, type Vec } from '../src/geo/orbits'
import { planets, starFrame } from '../src/geo/planets'
import type { Aid } from '../src/view/courses'
import { Gaze } from '../src/view/Gaze'
import { Heavens } from '../src/world/Heavens'
import type { Context, Frame } from '../src/world/World'

const packed = readFileSync('public/data/space/starlink.bin')
const raw = gunzipSync(packed)
const fleet = new Fleet(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength) as ArrayBuffer)
const apart = (a: Readonly<Vec>, b: Readonly<Vec>) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])
const median = (list: number[]) => list.sort((a, b) => a - b)[list.length >> 1]!

/**
 * JPL Horizons (DE441), asked on 24 December 2026: apparent right ascension and declination of date from the centre of the
 * Earth, degrees, and visual magnitude. Days are Julian dates in universal time: 1900, 1960, 2026 and 2100.
 */
const HORIZONS: readonly (readonly [name: string, day: number, ra: number, dec: number, magnitude: number])[] = [
  ['Mercury', 2415020.75, 258.4752, -21.9339, -0.36],
  ['Mercury', 2436934.5, 264.5011, -23.5185, -0.52],
  ['Mercury', 2461399.25, 268.244, -24.5717, -0.98],
  ['Mercury', 2488069.5, 289.8137, -24.3118, -0.96],
  ['Venus', 2415020.75, 309.5289, -20.2418, -3.91],
  ['Venus', 2436934.5, 236.6643, -17.555, -4.13],
  ['Venus', 2461399.25, 224.9514, -13.6277, -4.64],
  ['Venus', 2488069.5, 323.085, -16.5426, -4.06],
  ['Mars', 2415020.75, 285.3755, -23.6308, 1.12],
  ['Mars', 2436934.5, 259.4241, -23.4569, 1.44],
  ['Mars', 2461399.25, 161.5317, 11.0895, 0.01],
  ['Mars', 2488069.5, 27.1158, 12.1902, -0.41],
  ['Jupiter', 2415020.75, 239.2286, -19.6105, -1.78],
  ['Jupiter', 2436934.5, 257.798, -22.4927, -1.79],
  ['Jupiter', 2461399.25, 149.3363, 13.4258, -2.36],
  ['Jupiter', 2488069.5, 200.0782, -7.0853, -1.93],
  ['Saturn', 2415020.75, 267.5617, -22.4251, 0.52],
  ['Saturn', 2436934.5, 280.2477, -22.5624, 0.39],
  ['Saturn', 2461399.25, 8.424, 0.9289, 0.71],
  ['Saturn', 2488069.5, 204.6503, -7.6468, 0.75],
  ['Uranus', 2415020.75, 248.5328, -21.9206, 5.7],
  ['Uranus', 2436934.5, 143.1777, 15.3362, 5.42],
  ['Uranus', 2461399.25, 60.5, 20.527, 5.61],
  ['Uranus', 2488069.5, 16.6017, 6.3771, 5.85],
  ['Neptune', 2415020.75, 84.8338, 22.0662, 7.79],
  ['Neptune', 2436934.5, 216.8806, -12.7493, 7.96],
  ['Neptune', 2461399.25, 2.0668, -0.6109, 7.75],
  ['Neptune', 2488069.5, 168.6855, 5.9062, 7.77],
]

/**
 * JPL Horizons again, asked on 25 December 2026 for downtown Memphis, without refraction: bearing clockwise from north, height
 * above the horizon, magnitude, and whether it stands in the evening sky. All that was well up at ten hours of a century.
 */
const OVERHEAD: readonly (readonly [when: string, name: string, azimuth: number, altitude: number, magnitude: number, evening: boolean])[] = [
  ['1950-03-14T02:30Z', 'Mars', 102.266, 18.623, -1.3, false],
  ['1950-03-14T02:30Z', 'Saturn', 109.472, 37.587, 0.48, true],
  ['1968-07-04T03:00Z', 'Jupiter', 274.839, 13.108, -1.8, true],
  ['1977-08-16T10:15Z', 'Venus', 78.072, 21.254, -3.99, false],
  ['1977-08-16T10:15Z', 'Mars', 91.39, 44.35, 0.96, false],
  ['1986-02-09T11:30Z', 'Mars', 157.198, 31.195, 0.98, false],
  ['1986-02-09T11:30Z', 'Saturn', 152.275, 29.927, 0.49, false],
  ['1991-06-17T02:30Z', 'Venus', 280.069, 20.181, -4.43, true],
  ['1991-06-17T02:30Z', 'Mars', 278.01, 21.065, 1.65, true],
  ['1991-06-17T02:30Z', 'Jupiter', 278.406, 19.931, -1.84, true],
  ['2003-07-23T07:00Z', 'Mars', 146.016, 34.904, -2.09, false],
  ['2012-06-20T10:10Z', 'Venus', 71.247, 6.217, -4.4, false],
  ['2020-12-21T23:45Z', 'Jupiter', 231.712, 14.175, -1.98, true],
  ['2020-12-21T23:45Z', 'Saturn', 231.813, 14.212, 0.68, true],
  ['2026-12-24T23:55Z', 'Saturn', 169.033, 55.3, 0.71, true],
  ['2036-11-02T04:00Z', 'Jupiter', 79.493, 26.062, -2.65, false],
  ['2050-01-10T12:00Z', 'Mercury', 119.656, 4.655, 0.04, false],
  ['2050-01-10T12:00Z', 'Jupiter', 280.435, 21.687, -2.64, false],
]

describe('planets', () => {
  it('stand where JPL has them to half a minute of arc, and as bright to a tenth of a magnitude', () => {
    for (const [name, day, ra, dec, magnitude] of HORIZONS) {
      const p = planets((day - 2440587.5) * DAY).find((q) => q.name === name)!
      const seconds = Math.hypot((p.ra - ra) * Math.cos(dec * RAD), p.dec - dec) * 3600
      expect(seconds, `${name} on day ${day}`).toBeLessThan(30)
      expect(Math.abs(p.magnitude - magnitude), `${name} on day ${day}`).toBeLessThan(0.1)
    }
  })
  it('stand over Memphis where JPL has them, to a minute of arc', () => {
    for (const [when, name, azimuth, altitude, magnitude, evening] of OVERHEAD) {
      const p = planetsUp(Date.parse(when)).find((q) => q.planet.name === name)!
      const minutes = Math.hypot((p.azimuth - azimuth) * Math.cos(altitude * RAD), p.altitude - altitude) * 60
      expect(minutes, `${name} at ${when}`).toBeLessThan(1)
      expect(Math.abs(p.magnitude - magnitude), `${name} at ${when}`).toBeLessThan(0.1)
      expect(p.planet.evening, `${name} at ${when}`).toBe(evening)
    }
  })
  it('can be set among the stars, which are packed for the end of 2026', () => {
    const at = (ra: number, dec: number): Vec => [Math.cos(dec * RAD) * Math.cos(ra * RAD), Math.cos(dec * RAD) * Math.sin(ra * RAD), Math.sin(dec * RAD)]
    const turn = (m: number[], v: Vec): Vec => [0, 3, 6].map((i) => m[i]! * v[0] + m[i + 1]! * v[1] + m[i + 2]! * v[2]) as Vec
    // Regulus for the equinoxes of 1950 and 2000: the same star, but for its own motion of 12 seconds of arc.
    const old = turn(starFrame(Date.UTC(1950, 0, 1)), at(151.42771, 12.21236))
    const now = turn(starFrame(Date.UTC(2000, 0, 1, 12)), at(152.09296, 11.96721))
    expect((apart(old, now) / RAD) * 3600).toBeLessThan(20)
    expect(starFrame(Date.UTC(2026, 10, 24)).map((x) => Math.round(x * 1e5) / 1e5 + 0)).toEqual([1, 0, 0, 0, 1, 0, 0, 0, 1])
  })
  it('showed Mars over the dark city of July 2003', () => {
    // The storm of 22 July cut the power five weeks before the closest approach of Mars for 60,000 years.
    const mars = planetsUp(fromLocal(2003, 7, 23, 2)).find((p) => p.planet.name === 'Mars')!
    expect(mars.planet.magnitude).toBeLessThan(-2)
    expect(mars.altitude).toBeGreaterThan(30)
    expect(mars.visible).toBe(true)
  })
})

/** Places of seven satellites by SGP4 (python-sgp4, from the same elements), kilometres, at four moments. */
const MOMENTS = [1798154100000, 1798157700000, 1797908400000, 1798372800000]
const SGP4: readonly (readonly [index: number, number: number, ...places: Vec[]])[] = [
  [0, 1008, [-5920.8, -2419.1, -2093], [3192.3, 5115.1, -2985.1], [-36, -5146.2, 4321], [-4153.5, 2137.4, -4844.5]],
  [1850, 5053, [2675.2, 6058.5, -1724.6], [850.1, -6135.1, -2913.5], [-3942.3, -1785.5, 5288.3], [4525.4, 753.4, -5081.6]],
  [3700, 30925, [5577.4, 3988.5, -246.5], [-1340.9, -5615, 3699.7], [-4045.1, -5520.3, 482.9], [417.1, -5071.2, 4594]],
  [5550, 32562, [-5211.8, 2412.8, 3735.8], [1923.8, 1455.2, -6418.8], [5604.4, -1896.6, -3466.1], [-763.8, 3723.4, -5707.3]],
  [7400, 34945, [4455.1, 4105.8, -3197], [-1611.2, -469.6, 6625.9], [-4943.9, -4737.2, -42.2], [2538.7, 3900.7, 5010.7]],
  [9250, 36801, [2408.5, -6220.7, -1550.1], [-1336, 5335.9, -4083.7], [-2020.7, 4751.6, 4485.8], [875.5, 151.6, -6794.1]],
  [11100, 38457, [4298.1, -325.8, -5251.7], [-6333.9, -2435.7, 280.6], [689.5, -2276.9, -6365.5], [4371.3, 2822, 4357]],
]
const CHRISTMAS_EVE = MOMENTS[0]!
/** Five that are far from an even course, at the first two moments: raised, lowered by their engines, or about to burn up. */
const RESTLESS: readonly (readonly [index: number, number: number, ...places: Vec[]])[] = [
  [519, 3052, [520.6, 6410.7, -1771.5], [1848.9, -2111.9, 6052.7]],
  [6506, 34058, [5388.2, 1773.7, 3773.8], [-561, -5119.9, -4471.1]],
  [10595, 38096, [-3720.8, -671.7, -5719.9], [-1535.6, -1495.6, 6498.1]],
  [11132, 40133, [-209.2, -6127.2, 2329.6], [-5431.9, 1942.1, -3129.2]],
  [3750, 31000, [-6011.9, -649.4, -2824.1], [4012.7, 5076.3, -1630.2]],
]

describe('Starlink satellites', () => {
  it('follow SGP4 to a few kilometres within three days of the snapshot', () => {
    expect(fleet.count).toBe(11134)
    MOMENTS.forEach((ms, k) => {
      const era = fleet.era(ms)
      expect(era.actual).toBe(true)
      for (const [i, number, ...places] of SGP4) {
        expect(fleet.number[i]).toBe(number)
        expect(apart(fleet.placeOf(i, era), places[k]!), `${number} at ${ms}`).toBeLessThan(k < 2 ? 1 : 8)
      }
    })
  })

  it('follow it even while they are raised, lowered or falling, and one that has come down is gone', () => {
    for (const [i, number, ...places] of RESTLESS) {
      expect(fleet.number[i]).toBe(number)
      places.forEach((p, k) => expect(apart(fleet.placeOf(i, fleet.era(MOMENTS[k]!)), p), `${number}`).toBeLessThan(25))
    }
    const all = new Uint16Array(12000)
    const up = (ms: number) => all.subarray(0, fleet.near(ms, Math.PI, all)).includes(11132)
    // SGP4 lets number 40133 fall into the thick air on the evening of 26 December.
    expect(up(CHRISTMAS_EVE)).toBe(true)
    expect(up(MOMENTS[3]!)).toBe(false)
  })

  it('stand as high over Memphis as the full theory has them', () => {
    // Counted with SGP4 for all 11,134: above ten degrees at the four moments.
    expect(MOMENTS.map((ms) => satellitesUp(ms, fleet).above)).toEqual([176, 214, 209, 195])
  })

  it('were as many as the launch history says', () => {
    const at = (y: number, m: number, d = 1) => census(Date.UTC(y, m - 1, d)).total
    expect(at(2019, 5, 20)).toBe(0)
    expect(at(2019, 5, 25)).toBe(60)
    expect(at(2021, 2)).toBeGreaterThan(900)
    expect(at(2021, 2)).toBeLessThan(1050)
    expect(at(2023, 11)).toBeGreaterThan(4700)
    expect(at(2023, 11)).toBeLessThan(5300)
    expect(at(2025, 1)).toBeGreaterThan(6700)
    expect(at(2025, 1)).toBeLessThan(7100)
    // Nobody knows the future: the last count stands.
    expect(at(2045, 1)).toBe(at(2040, 1))
  })

  it('are drawn in that number, and none before the first launch', () => {
    const all = new Uint16Array(12000)
    const drawn = (iso: string) => fleet.near(Date.parse(iso), Math.PI, all)
    expect(drawn('2019-05-20T03:00Z')).toBe(0)
    expect(drawn('2019-06-10T03:00Z')).toBeGreaterThan(50)
    for (const iso of ['2021-02-01T03:00Z', '2023-07-01T03:00Z', '2025-01-01T03:00Z']) expect(Math.abs(drawn(iso) / census(Date.parse(iso)).total - 1), iso).toBeLessThan(0.02)
    expect(satellitesUp(Date.parse('2015-05-20T03:00Z'), fleet)).toMatchObject({ orbiting: 0, above: 0, seen: 0, brightest: null })
  })

  it('go dark one after another on the evening of December 24', () => {
    const at = (h: number, m: number) => satellitesUp(fromLocal(2026, 12, 24, h, m), fleet)
    const dusk = at(17, 15)
    expect(dusk.sunlit).toBe(dusk.above)
    const later = at(18, 45)
    expect(later.sunlit).toBeGreaterThan(20)
    expect(later.sunlit).toBeLessThan(later.above - 20)
    expect(at(19, 55).sunlit).toBe(0)
  })

  it('are too faint for the glow of the city, but not all for a dark one', () => {
    let seen = 0
    let dark = 0
    for (let m = 0; m < 90; m += 5) {
      const s = satellitesUp(fromLocal(2026, 12, 24, 18, m), fleet)
      seen += s.seen
      dark += s.seenInTheDark
    }
    expect(seen).toBeLessThan(6)
    expect(dark).toBeGreaterThan(20)
  })

  it('never get a brightness from beyond the angles at which anyone has measured them', () => {
    const v = vantage(CHRISTMAS_EVE)
    const toward = (degrees: number) => {
      // A look that sees the sun behind the satellite at this angle.
      const s = v.sunHere
      const flat = Math.hypot(s[0], s[2])
      const side: Vec = [-s[2] / flat, 0, s[0] / flat]
      const [c, d] = [-Math.cos(degrees * RAD), Math.sin(degrees * RAD)]
      return { dir: [c * s[0] + d * side[0], c * s[1], c * s[2] + d * side[2]] as Vec, altitude: 0, azimuth: 0, range: 1000 }
    }
    MEASURED.forEach(([from, to], model) => {
      expect(magnitudeOf(model, toward(from - 5 > 0 ? from - 5 : 0), v)).toBeCloseTo(magnitudeOf(model, toward(from), v), 6)
      expect(magnitudeOf(model, toward(Math.min(180, to + 5)), v)).toBeCloseTo(magnitudeOf(model, toward(to), v), 6)
    })
  })

  it('reach the graphics card with the same orbits', () => {
    const sheet = new Sheet(fleet)
    const ms = Date.UTC(2021, 4, 7, 2, 40)
    const days = fleet.era(ms).days
    sheet.strings(ms, days)
    // The formula of heavens.swarm.vert.glsl, from the numbers that it gets.
    const read = (i: number, t: number, turned: readonly number[] = [], lift = 0): Vec => {
      const [node, angle, rate, tilt] = sheet.orbit.subarray(i * 4, i * 4 + 4) as unknown as [number, number, number, number]
      const [x, y, shape] = sheet.fine.subarray(i * 4, i * 4 + 4) as unknown as [number, number, number]
      const change = x * Math.abs(x) * CHANGE_STEP
      const bend = y * Math.abs(y) * BEND_STEP
      const ex = Math.floor(shape / 256)
      const n = SLOWEST + RATE_STEP * rate
      const a = FLOOR + RADIUS_STEP * sheet.seat[i * 4 + 2]!
      const u = (angle / 65536 + ((n * t) % 1) + t * t * (0.5 * change + (bend * t) / 6)) * TAU
      const slope = (tilt / 500) * RAD
      const q = (node / 65536) * TAU + nodeRateOf(n, slope) * t + (turned[sheet.seat[i * 4 + 3]! >> 4] ?? 0)
      return locate(u, q, slope, a * (1 - ((2 / 3) * t * (change + 0.5 * bend * t)) / n) + (a > EARTH + 430 ? lift : 0), SHAPE_STEP * ex, SHAPE_STEP * (shape - ex * 256 - 128), [0, 0, 0])
    }
    for (const at of [MOMENTS[3]!, Date.UTC(2023, 6, 1, 3), Date.UTC(2041, 1, 1, 3)]) {
      const now = fleet.era(at)
      const off: number[] = []
      for (let i = 0; i < fleet.count; i += 53) off.push(apart(read(i, now.days, now.turned, now.lift), fleet.placeOf(i, now)))
      expect(Math.max(...off)).toBeLessThan(0.02)
    }
    // The strings are written for one evening, and must hold for as long as nobody writes them again.
    let at = sheet.first
    for (const s of STRINGS)
      for (let i = 0; i < s.count; i++, at++)
        for (const later of [0, 3]) expect(apart(read(at, days + later / 24), placeOf(s.orbit(i, ms + later * 3600000), 0))).toBeLessThan(0.6)
    expect(at).toBe(sheet.count)
  })
})

describe('the space station', () => {
  /** Worked out twice for the research, from NASA's own positions and from fitted elements: day, clock, height, bearing. */
  const TABLE: readonly (readonly [day: number, lit: readonly [number, number], top: readonly [number, number], height: number])[] = [
    [27, [6, 40], [6, 43], 27],
    [28, [5, 53], [5, 55], 18],
    [29, [6, 40], [6, 43], 83],
    [30, [5, 53], [5, 55], 43],
    [31, [6, 40], [6, 43], 27],
    [32, [5, 54], [5, 55], 53],
  ]
  const found = passes(fromLocal(2026, 12, 26, 12), fromLocal(2027, 1, 2, 12)).filter((p) => p.visible)

  it('passes when the table of the research says', () => {
    for (const [day, lit, top, height] of TABLE) {
      const when = fromLocal(2026, 12, day, ...top)
      const p = found.find((q) => Math.abs(q.top - when) < 60000)!
      expect(p, `December ${day}`).toBeDefined()
      expect(Math.abs(p.height - height)).toBeLessThan(0.6)
      expect(Math.abs(p.lit!.from - fromLocal(2026, 12, day, ...lit))).toBeLessThan(35000)
      expect(p.basis).toBe('known')
    }
  })

  it('comes out of the shadow in the middle of a pass on December 31 and January 2', () => {
    const [first, second] = [31, 33].map((d) => found.find((q) => Math.abs(q.lit!.from - fromLocal(2026, 12, d, 5, 7, 15)) < 35000)!) as [(typeof found)[0], (typeof found)[0]]
    expect(first.lit!.from - first.rise).toBeGreaterThan(180000)
    expect(Math.abs(first.lit!.height - 24)).toBeLessThan(1)
    expect(Math.abs(second.lit!.height - 37)).toBeLessThan(5)
    // It reddens before it is gone.
    const dim = sunlightOn(stationAt(first.lit!.from - 18000), vantage(first.lit!.from - 18000).sun)
    expect(dim[1]).toBeLessThan(0.01)
    expect(dim[0]).toBeGreaterThan(1.5 * dim[1])
  })

  it('has the brightness and the times that Heavens-Above publishes', () => {
    // Looked up on 25 December 2026. Its own elements put the station some seconds later on the same course.
    const published: readonly (readonly [day: number, clock: readonly [number, number, number], magnitude: number])[] = [
      [28, [5, 54, 55], -1.5],
      [30, [5, 55, 4], -2.9],
      [31, [5, 6, 59], -1.8],
      [31, [6, 43, 15], -2.5],
      [32, [5, 54, 55], -3.6],
    ]
    for (const [day, clock, magnitude] of published) {
      const when = fromLocal(2026, 12, day, ...clock)
      const p = found.find((q) => Math.abs(Math.max(q.top, q.lit!.from) - when) < 30000)!
      expect(p, `December ${day}`).toBeDefined()
      expect(Math.abs(p.magnitude - magnitude), `December ${day}`).toBeLessThan(0.2)
    }
  })

  it('goes on at an even pace where the ephemeris begins and ends', () => {
    const edges: number[] = []
    for (let ms = Date.UTC(2026, 11, 10); ms < Date.UTC(2027, 0, 20); ms += 600000) if (stationBasis(ms) !== stationBasis(ms + 600000)) edges.push(ms)
    expect(edges).toHaveLength(2)
    for (const from of edges)
      for (let ms = from; ms < from + 600000; ms += 2000) {
        // Seven and a half kilometres a second, forwards or backwards, in steps of a clock that runs 120 times as fast.
        const step = apart(stationAt(ms), stationAt(ms + 2000))
        expect(step).toBeGreaterThan(15.2)
        expect(step).toBeLessThan(15.45)
      }
  })

  it('is brighter than Jupiter almost overhead, and only typical outside the fifteen days of the ephemeris', () => {
    const best = found.find((p) => p.height > 80)!
    expect(best.magnitude).toBeLessThan(-3.5)
    expect(Math.round(best.riseAt / 45)).toBe(7)
    expect(stationNow(best.top)!.basis).toBe('known')
    expect(stationNow(fromLocal(2015, 6, 1))!.basis).toBe('typical')
    expect(stationNow(fromLocal(1990, 6, 1))).toBeNull()
    expect(passes(fromLocal(1990, 6, 1), fromLocal(1990, 6, 3))).toEqual([])
  })
})

describe('the strings of May 6, 2021', () => {
  it('cross the northwest after nine, and the second one fades on its way up', () => {
    const seen = STRINGS.map((s) => {
      const out: { ms: number; altitude: number; azimuth: number; lit: boolean }[] = []
      for (let ms = fromLocal(2021, 5, 6, 21, 30); ms < fromLocal(2021, 5, 6, 22, 5); ms += 10000) {
        const v = vantage(ms)
        const p = placeOf(s.orbit(0, ms), 0)
        const l = lookAt(p, v.turn)
        if (l.altitude > 10) out.push({ ms, altitude: l.altitude, azimuth: l.azimuth, lit: isLit(p, v.sun) })
      }
      return out
    })
    const top = seen[0]!.reduce((a, b) => (b.altitude > a.altitude ? b : a))
    expect(Math.abs(top.ms - fromLocal(2021, 5, 6, 21, 34))).toBeLessThan(60000)
    expect(Math.abs(top.altitude - 20)).toBeLessThan(2)
    expect(Math.abs(top.azimuth - 326)).toBeLessThan(8)
    const last = seen[1]!.findLast((s) => s.lit)!
    expect(Math.abs(last.ms - fromLocal(2021, 5, 6, 21, 56, 20))).toBeLessThan(30000)
    expect(last.altitude).toBeLessThan(25)
  })
  it('are there on those nights only', () => {
    expect(stringsAt(fromLocal(2021, 5, 6, 21, 34))).toHaveLength(2)
    expect(stringsAt(fromLocal(2021, 5, 12, 21, 34))).toHaveLength(0)
    expect(stringsAt(CHRISTMAS_EVE)).toHaveLength(0)
  })
})

describe('what the interface is told', () => {
  it('knows what the eye makes out', () => {
    const night = fromLocal(2026, 12, 9, 23)
    expect(limitAt(night)).toBeCloseTo(4, 0)
    expect(limitAt(night, { ...CLEAR_NIGHT, outage: 1 })).toBeGreaterThan(5.5)
    // At civil dusk stars of the first magnitude are out, at noon not even Venus.
    const dusk = limitAt(fromLocal(2026, 12, 24, 17, 20))
    expect(dusk).toBeGreaterThan(0.5)
    expect(dusk).toBeLessThan(2.5)
    expect(limitAt(fromLocal(2026, 6, 24, 13))).toBeLessThan(-4.5)
  })

  it('says whether satellites are actual or typical', () => {
    const now = readings(CHRISTMAS_EVE, fleet)
    expect(now[0]).toMatchObject({ value: '176', basis: 'observed' })
    expect(now[0]!.note).toContain('Space-Track.org')
    const then = readings(fromLocal(2023, 3, 10, 20), fleet)
    expect(then[0]).toMatchObject({ basis: 'simulated' })
    expect(then[0]!.note).toContain('Typical, not actual')
    expect(readings(fromLocal(2010, 3, 10, 20), fleet)[0]).toMatchObject({ value: '0' })
    expect(describeSatellite(fromLocal(2023, 3, 10, 20), fleet, 0, 4)).toMatchObject({ title: 'Starlink satellite', basis: 'simulated' })
    expect(describeSatellite(CHRISTMAS_EVE, fleet, 0, 4)).toMatchObject({ title: 'Starlink 1008', basis: 'observed' })
  })

  it('says nothing is to be seen when clouds hide it, and what it would be', () => {
    const ms = fromLocal(2026, 12, 25, 5)
    const said = (cover: number) => Object.fromEntries(readings(ms, fleet, { outage: 0, cover }).map((r) => [r.label, r]))
    expect(said(0.3)['Visible planets']!.value).toBe('Venus, Jupiter, Mars')
    const grey = said(0.94)
    expect(grey['Visible planets']).toMatchObject({ value: 'none', note: expect.stringContaining('Without them: Venus, Jupiter, and Mars.') })
    expect(grey['Bright enough for the eye']).toMatchObject({ value: '0', note: expect.stringContaining('Clouds cover the sky.') })
    // How many there are does not depend on the weather.
    expect(grey['Starlink satellites above Memphis']).toEqual(said(0.3)['Starlink satellites above Memphis'])
  })

  it('gives magnitudes as almanacs do, and judges by what is left of them behind the air', () => {
    // Saturn just after dusk, half way up, and Jupiter low in the glow of the city.
    const saturn = describePlanet(planetsUp(fromLocal(2026, 12, 24, 17, 55)).find((p) => p.planet.name === 'Saturn')!)
    expect(saturn.detail).toContain('magnitude 0.7.')
    const uranus = describePlanet(planetsUp(fromLocal(2026, 12, 24, 20)).find((p) => p.planet.name === 'Uranus')!)
    expect(uranus.detail).toContain('too faint for the eye in this sky')
    for (let hour = 0; hour < 72; hour++) {
      const ms = fromLocal(2026, 12, 24) + hour * 3600000
      for (const r of [...readings(ms, fleet), ...happenings(ms, ms + 3600000).map((h) => ({ value: h.title, note: h.detail }))]) expect(`${r.value} ${r.note}`).not.toMatch(/NaN|undefined|null|1 degrees|-\d|\u2014/)
    }
  })

  it('has something to say before the satellites have loaded', () => {
    expect(skyNow(CHRISTMAS_EVE, null).satellites).toBeNull()
    expect(readings(CHRISTMAS_EVE, null).length).toBeGreaterThan(0)
  })

  it('tells what happens in the sky, each thing once', () => {
    const from = fromLocal(2026, 12, 24, 12)
    const all = happenings(from, from + 8 * DAY)
    expect(new Set(all.map((h) => h.id)).size).toBe(all.length)
    expect(all.filter((h) => h.id.startsWith('space-station-')).length).toBeGreaterThan(6)
    // Asked for in pieces it is the same list.
    const pieces = Array.from({ length: 32 }, (_, i) => happenings(from + i * 0.25 * DAY, from + (i + 1) * 0.25 * DAY)).flat()
    expect(pieces.map((h) => h.id)).toEqual(all.map((h) => h.id))
    for (const h of all) expect(Math.abs(h.ms - pieces.find((p) => p.id === h.id)!.ms)).toBeLessThan(1000)
  })

  it('puts the strings on their evening as a reconstruction, and makes up no station passes', () => {
    const may = happenings(fromLocal(2021, 5, 6, 12), fromLocal(2021, 5, 7, 12))
    expect(may.filter((h) => h.id.startsWith('space-string-')).map((h) => h.basis)).toEqual(['reconstructed', 'reconstructed'])
    expect(may.some((h) => h.id.startsWith('space-station-'))).toBe(false)
    expect(happenings(fromLocal(2021, 5, 8, 12), fromLocal(2021, 5, 9, 12)).some((h) => h.id.startsWith('space-string-'))).toBe(false)
  })

  it('marks on the tape what is worth staying up for', () => {
    const marks = (y: number, m: number, d: number) => {
      const [from, to] = [fromLocal(y, m, d, 12), fromLocal(y, m, d + 1, 12)]
      return marksFor(from, to, [], [], skyMoments(from, to)).filter((x) => /station pass|string/.test(x.label))
    }
    expect(marks(2026, 12, 28)).toMatchObject([{ kind: 'sky', label: 'The space station passes almost overhead', basis: 'observed' }])
    expect(marks(2021, 5, 6).map((m) => m.basis)).toEqual(['reconstructed', 'reconstructed'])
    // Thirteen degrees is not worth it.
    expect(marks(2026, 12, 24)).toEqual([])
  })

  it('tells the evening of the strings as its scenario does, and marks nothing twice', () => {
    const own = scenarioById('string-of-lights')!.moments!(0)
    const [from, to] = [fromLocal(2021, 5, 6, 12), fromLocal(2021, 5, 7, 12)]
    const marks = marksFor(from, to, own, [], skyMoments(from, to)).filter((x) => /string|of the lights/.test(x.label))
    expect(marks.map((m) => m.label)).toEqual(['A string of lights crosses the sky', 'About forty of the lights in view at once', 'A second string climbs in the northwest'])
    const { ms } = own[0]!
    const v = vantage(ms)
    const seen = Array.from({ length: 60 }, (_, i) => placeOf(STRINGS[0]!.orbit(i, ms), 0)).filter((p) => {
      const l = lookAt(p, v.turn)
      return l.altitude > 0 && isLit(p, v.sun) && magnitudeOf(STRING, l, v) + dimming(l.altitude) < limitAt(ms)
    })
    expect(Math.abs(seen.length - 40)).toBeLessThan(5)
    // The desk counts them too, on this evening and on no other.
    const up = satellitesUp(ms, fleet)
    expect(up.strung).toBeGreaterThan(35)
    expect(up.seen).toBeGreaterThan(35)
    expect(readings(ms, fleet)[0]!.note).toMatch(/of them are the string of lights/)
    expect(satellitesUp(ms + 7 * DAY, fleet)).toMatchObject({ strung: 0 })
  })

  it('lets the last satellite go dark when the snapshot does, and never at midsummer', () => {
    const [dark] = happenings(fromLocal(2026, 12, 24, 18), fromLocal(2026, 12, 24, 23)).filter((h) => h.id.startsWith('space-dark-'))
    expect(satellitesUp(dark!.ms - 15 * 60000, fleet).sunlit).toBeGreaterThan(0)
    expect(satellitesUp(dark!.ms + 60000, fleet).sunlit).toBe(0)
    expect(satellitesUp(dark!.until! - 60000, fleet).sunlit).toBe(0)
    expect(happenings(fromLocal(2026, 6, 21, 12), fromLocal(2026, 6, 22, 12)).some((h) => h.id.startsWith('space-dark-'))).toBe(false)
  })
})

it('puts the usual satellite within half a kilometre of its place while nobody has steered it', () => {
  // Against the recorded places above, on the evening of the snapshot.
  const era = fleet.era(CHRISTMAS_EVE)
  expect(median(SGP4.map(([i, , ...places]) => apart(fleet.placeOf(i, era), places[0]!)))).toBeLessThan(0.5)
})

describe('looking up', () => {
  const heavens = new Heavens()
  const camera = new PerspectiveCamera(58, 16 / 9)
  camera.position.set(-60, 24, 640)
  const frame = (ms: number): Frame => ({ ms, dt: 0, rate: 1, camera, pixel: 0.0011, still: true }) as unknown as Frame
  const sky = { stars: { material: { uniforms: {} } }, uniforms: { uStarGain: { value: 1 } } }
  const others: unknown[] = []
  const weather = { air: { cover: 0.05 } }
  beforeAll(async () => {
    const load: Promise<void>[] = []
    const loader = { add: (_: string, __: number, f: (r: Response) => Promise<void>) => load.push(f(new Response(packed))) }
    await heavens.load({ engine: { scene: new Scene(), sky, drawingSize: new Vector2(1600, 900) }, loader, city: { others }, world: { get: () => weather } } as unknown as Context)
    await Promise.all(load)
  })
  const from = { east: -60, north: -640, up: 24, yaw: 2.6, pitch: -0.4, fov: 46 }
  const aid = { lens: (fov: number) => fov, aspect: () => 16 / 9 } as unknown as Aid
  /** Angle between where the camera looks and where the thing is, degrees, as seen across and up the picture. */
  const off = (pose: { yaw: number; pitch: number }, at: { yaw: number; pitch: number }) => {
    const d: Vec = [Math.sin(at.yaw) * Math.cos(at.pitch), Math.cos(at.yaw) * Math.cos(at.pitch), Math.sin(at.pitch)]
    const ahead: Vec = [Math.sin(pose.yaw) * Math.cos(pose.pitch), Math.cos(pose.yaw) * Math.cos(pose.pitch), Math.sin(pose.pitch)]
    const right: Vec = [Math.cos(pose.yaw), -Math.sin(pose.yaw), 0]
    const up: Vec = [-Math.sin(pose.yaw) * Math.sin(pose.pitch), -Math.cos(pose.yaw) * Math.sin(pose.pitch), Math.cos(pose.pitch)]
    const along = (a: Vec) => a[0] * d[0] + a[1] * d[1] + a[2] * d[2]
    return [Math.atan2(along(right), along(ahead)) / RAD, Math.atan2(along(up), along(ahead)) / RAD] as const
  }

  it('hands its happenings to the city', () => expect(others).toEqual([happenings]))

  it('offers one satellite, and the station while it is up', () => {
    const list = heavens.followables(fromLocal(2026, 12, 24, 18, 15))
    expect(list).toHaveLength(1)
    expect(list[0]!.id).toMatch(/^starlink-\d+$/)
    expect(list[0]!.detail).toMatch(/shadow of the Earth|sunlight/)
    expect(heavens.followables(fromLocal(2026, 12, 29, 6, 43)).map((f) => f.id)).toContain('station')
    expect(heavens.followables(fromLocal(2021, 5, 6, 21, 34)).map((f) => f.id)).toContain('string-2021-036')
    expect(heavens.followables(fromLocal(1985, 5, 6, 21, 34))).toEqual([])
  })

  it('has it at one place for the camera and for the page', () => {
    const ms = fromLocal(2026, 12, 29, 6, 42)
    const f = heavens.followables(ms).find((x) => x.id === 'station')!
    const at = f.gaze!(ms, { east: 0, north: 0, up: 0 })!
    const p = f.pose(ms)!
    // The page lowers distant points by the curve of the earth.
    const flat = Math.hypot(p.x, p.z)
    expect(Math.atan2(p.y - 6.73e-8 * flat * flat, flat)).toBeCloseTo(at.pitch, 4)
    expect(Math.atan2(p.x, -p.z)).toBeCloseTo(at.yaw > Math.PI ? at.yaw - TAU : at.yaw, 4)
    // Seventeen thousand miles an hour, less the turning of the ground.
    expect(p.speed * 2.23694).toBeGreaterThan(15500)
    expect(p.speed * 2.23694).toBeLessThan(17600)
  })

  it('keeps the station in the picture from horizon to horizon, almost overhead too, and lets go when it has set', () => {
    const start = fromLocal(2026, 12, 29, 6, 40, 5)
    const f = heavens.followables(start).find((x) => x.id === 'station')!
    const course = new Gaze(f, aid, from)
    let worst = 0
    let ms = start
    let steps = 0
    for (; ; ms += 100, steps++) {
      const s = course.sight(steps ? 0.1 : 0, ms, null)
      if (!s) break
      expect([s.pose.east, s.pose.north, s.pose.up]).toEqual([-60, -640, 24])
      if (steps < 40) continue
      const [across, above] = off(s.pose, f.gaze!(ms, from)!)
      expect(Math.abs(above)).toBeLessThan(0.45 * s.pose.fov)
      worst = Math.max(worst, Math.abs(across))
    }
    expect(worst).toBeLessThan(20)
    expect((ms - start) / 60000).toBeGreaterThan(7)
    expect((ms - start) / 60000).toBeLessThan(11)
  })

  it('turns the head at a bearable pace when the clock runs at 120 times, forwards or backwards', () => {
    for (const rate of [10, 120, -10, -120]) {
      const start = rate > 0 ? fromLocal(2026, 12, 29, 6, 40, 5) : fromLocal(2026, 12, 29, 6, 47)
      const course = new Gaze(heavens.followables(start).find((x) => x.id === 'station')!, aid, from)
      let last = from.yaw
      for (let k = 0; ; k++) {
        const s = course.sight(k ? 1 / 60 : 0, start + (k * rate * 1000) / 60, null)
        if (!s) break
        // The first look round adds to the turning of the head.
        expect(Math.abs(s.pose.yaw - last) / RAD).toBeLessThan(2.7)
        last = s.pose.yaw
      }
    }
  })

  it('names what is under the pointer once it is visible or made visible', () => {
    const ms = fromLocal(2026, 12, 24, 18, 15)
    const f = heavens.followables(ms)[0]!
    const at = f.gaze!(ms, from)!
    const d = new Vector3(Math.sin(at.yaw) * Math.cos(at.pitch), Math.sin(at.pitch), -Math.cos(at.yaw) * Math.cos(at.pitch))
    const ray = new Ray(new Vector3(-60, 24, 640), d)
    heavens.showSatellites(true)
    heavens.update(frame(ms))
    expect(heavens.pick(ray, 0.0011)).toMatchObject({ title: f.title, follow: { id: f.id } })
    heavens.showSatellites(false)
    heavens.update(frame(ms))
    // Jupiter needs no help.
    const later = fromLocal(2026, 12, 25, 2)
    heavens.update(frame(later))
    const jupiter = planetsUp(later).find((p) => p.planet.name === 'Jupiter')!
    const [az, alt] = [jupiter.azimuth * RAD, jupiter.altitude * RAD]
    ray.direction.set(Math.sin(az) * Math.cos(alt), Math.sin(alt), -Math.cos(az) * Math.cos(alt))
    const hit = heavens.pick(ray, 0.0011)!
    expect(hit).toMatchObject({ title: 'Jupiter', basis: 'observed' })
    // Twenty-nine thousand miles an hour round the sun.
    expect(hit.follow!.pose(later)!.speed * 2.23694).toBeCloseTo(29210, -2)
    ray.direction.set(0, -1, 0)
    expect(heavens.pick(ray, 0.0011)).toBeNull()
  })

  it('keeps everything behind closed clouds', () => {
    const ms = fromLocal(2026, 12, 25, 5)
    const venus = planetsUp(ms).find((p) => p.planet.name === 'Venus')!
    const [az, alt] = [venus.azimuth * RAD, venus.altitude * RAD]
    const ray = new Ray(new Vector3(-60, 24, 640), new Vector3(Math.sin(az) * Math.cos(alt), Math.sin(alt), -Math.cos(az) * Math.cos(alt)))
    heavens.showSatellites(true)
    heavens.update(frame(ms))
    expect(heavens.pick(ray, 0.0011)).toMatchObject({ title: 'Venus' })
    expect(heavens.followables(ms)).not.toEqual([])
    weather.air.cover = 0.94
    expect(heavens.pick(ray, 0.0011)).toBeNull()
    expect(heavens.followables(ms)).toEqual([])
    weather.air.cover = 0.05
    heavens.showSatellites(false)
  })

  it('draws trails behind the satellites, ahead of them while time runs backwards, and leaves them there when it stops', () => {
    const show = () => (heavens as unknown as { swarm: { material: { uniforms: { uShow: { value: Vector3 } } } } }).swarm.material.uniforms.uShow.value
    let ms = fromLocal(2026, 12, 24, 18, 15)
    const run = (rate: number, seconds: number) => {
      for (let k = 0; k < seconds * 60; k++) heavens.update({ ...frame((ms += (rate * 1000) / 60)), dt: 1 / 60, rate, still: false })
      return show()
    }
    heavens.showSatellites(true)
    expect(run(1, 3).x).toBe(1)
    expect(show().y).toBeCloseTo(5, 1)
    // Through the turn no trail is longer than before.
    for (let k = 0; k < 60; k++) expect(Math.abs(run(-120, 1 / 60).y)).toBeLessThanOrEqual(5)
    expect(run(-120, 2).y).toBeCloseTo(-5, 1)
    expect(run(0, 2).y).toBeCloseTo(-5, 1)
    // A jump back over some hours is no running backwards.
    run(1, 2)
    expect(run(-500000, 1 / 60).y).toBeGreaterThan(4.5)
    // Every six days the snapshot begins anew, at noon in Memphis: just then nothing is made visible.
    const seam = fleet.epoch + 3 * DAY
    for (const [off, least, most] of [[-300000, 1, 1], [-1000, 0, 0.01], [1000, 0, 0.01], [300000, 1, 1]] as const) {
      heavens.update(frame(seam + off))
      expect(show().x).toBeGreaterThanOrEqual(least)
      expect(show().x).toBeLessThanOrEqual(most)
    }
    heavens.showSatellites(false)
    heavens.update(frame(ms))
  })

  it('lets go of a satellite where the snapshot begins anew', () => {
    const seam = fleet.epoch + 3 * DAY
    const [f] = heavens.followables(seam - 60000)
    expect(f!.gaze!(seam - 1000, from)).not.toBeNull()
    expect(f!.gaze!(seam + 1000, from)).toBeNull()
  })

  it('lets only as many stars through as the eye would see, and never dims them', () => {
    for (const ms of [fromLocal(2026, 12, 24, 13), fromLocal(2026, 12, 24, 17, 15), fromLocal(2026, 12, 24, 23)]) {
      heavens.update(frame(ms))
      expect(sky.uniforms.uStarGain.value).toBeGreaterThanOrEqual(1)
    }
  })
})
