import { describe, expect, it } from 'vitest'
import { moonPosition, nextSunEvent, planetPositions, sunPosition, equatorialToHorizontal } from '../src/geo/astronomy'
import { toGeographic, toLocal } from '../src/geo/projection'
import { formatTime, fromLocal, localHour, localWeekday, zoneOffset } from '../src/core/time'

const LAT = 35.1495
const LON = -90.049

describe('projection', () => {
  it('round-trips across the whole map to a millimetre or so', () => {
    for (const [lon, lat] of [
      [-90.0525, 35.1556],
      [-89.78, 34.98],
      [-90.24, 35.24],
      [-90.06, 35.145],
    ] as const) {
      const p = toLocal(lon, lat)
      const g = toGeographic(p.e, p.n)
      expect(Math.abs(g.lon - lon) * 91000).toBeLessThan(0.005)
      expect(Math.abs(g.lat - lat) * 111000).toBeLessThan(0.005)
    }
  })
  it('puts the Pyramid north-east of the origin at a sane distance', () => {
    const p = toLocal(-90.0519, 35.1557)
    expect(p.e).toBeGreaterThan(700)
    expect(p.e).toBeLessThan(780)
    expect(p.n).toBeGreaterThan(1150)
    expect(p.n).toBeLessThan(1220)
  })
})

describe('time', () => {
  it('handles daylight saving in both directions', () => {
    expect(zoneOffset(Date.UTC(2026, 6, 1))).toBe(-5 * 3600000)
    expect(zoneOffset(Date.UTC(2026, 11, 24))).toBe(-6 * 3600000)
    expect(formatTime(fromLocal(2026, 12, 24, 17, 5))).toBe('5:05 PM')
    expect(localHour(fromLocal(2026, 7, 4, 21, 30))).toBeCloseTo(21.5, 6)
    expect(localWeekday(fromLocal(2026, 12, 24, 1))).toBe(4)
  })
})

describe('astronomy', () => {
  it('matches published Memphis sunset and sunrise times to within two minutes', () => {
    // US Naval Observatory style values for Memphis, TN: 21 Jun 2025 sunset 8:18 pm, sunrise 5:46 am; 21 Dec 2025 sunset 4:52 pm.
    const june = nextSunEvent('sunset', fromLocal(2025, 6, 21, 12), LAT, LON)
    expect(Math.abs(june - fromLocal(2025, 6, 21, 20, 18))).toBeLessThan(120000)
    const rise = nextSunEvent('sunrise', fromLocal(2025, 6, 21, 0), LAT, LON)
    expect(Math.abs(rise - fromLocal(2025, 6, 21, 5, 46))).toBeLessThan(120000)
    const dec = nextSunEvent('sunset', fromLocal(2025, 12, 21, 12), LAT, LON)
    expect(Math.abs(dec - fromLocal(2025, 12, 21, 16, 52))).toBeLessThan(120000)
  })
  it('knows the total lunar eclipse full moon of 3 March 2026 and the new moon of 12 August 2026', () => {
    expect(moonPosition(Date.UTC(2026, 2, 3, 11, 38), LAT, LON).illumination).toBeGreaterThan(0.998)
    expect(moonPosition(Date.UTC(2026, 7, 12, 17, 37), LAT, LON).illumination).toBeLessThan(0.003)
  })
  it('has the sun due south near local solar noon', () => {
    const p = sunPosition(fromLocal(2026, 3, 20, 13, 7), LAT, LON)
    expect(Math.abs(p.azimuth - 180)).toBeLessThan(2.5)
    expect(p.altitude).toBeGreaterThan(53)
  })
  it('places planets near the ecliptic', () => {
    for (const p of planetPositions(Date.UTC(2026, 11, 24))) {
      expect(Math.abs(p.dec)).toBeLessThan(29)
      const h = equatorialToHorizontal(p.ra, p.dec, Date.UTC(2026, 11, 24), LAT, LON)
      expect(h.altitude).toBeGreaterThanOrEqual(-90)
    }
  })
})
