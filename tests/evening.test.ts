import { expect, test } from 'vitest'
import { openingMoment, sunCrossing } from '../src/city/evening'
import { packLevers, unpackLevers, DEFAULT_LEVERS } from '../src/city/levers'
import { formatTime, fromLocal } from '../src/core/time'

test('blue hour follows the sun through the year', () => {
  const winter = openingMoment(fromLocal(2026, 12, 24, 3))
  const summer = openingMoment(fromLocal(2026, 6, 21, 23))
  // Sunset in Memphis: 4:53 pm on 24 December, 8:18 pm on 21 June.
  expect(formatTime(winter)).toMatch(/^5:1\d PM$/)
  expect(formatTime(summer)).toMatch(/^8:[34]\d PM$/)
})

test('sunrise and sunset match the almanac to a minute or two', () => {
  const day = fromLocal(2026, 12, 24, 12)
  expect(Math.abs(sunCrossing(day, -0.833) - fromLocal(2026, 12, 24, 16, 53))).toBeLessThan(120000)
  expect(Math.abs(sunCrossing(day, -0.833, true) - fromLocal(2026, 12, 24, 7, 5))).toBeLessThan(150000)
})

test('levers survive a trip through the address bar', () => {
  const l = { ...DEFAULT_LEVERS, stage: 48.1, weather: 'storm' as const, windFrom: 290, windSpeed: 14.5, i40: false, outage: 0.7, event: 'newyear' as const }
  expect(unpackLevers(packLevers(l))).toEqual(l)
  expect(packLevers({ ...DEFAULT_LEVERS })).toBe('')
  expect(unpackLevers('s999_w99_garbage_o7')).toEqual({ ...DEFAULT_LEVERS, stage: 48.7, outage: 1 })
})
