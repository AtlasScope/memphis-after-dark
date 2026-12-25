import { describe, expect, it } from 'vitest'
import { cumulus, haziness } from '../src/world/Weather'

const at = (iso: string) => Date.parse(iso)

describe('fair weather', () => {
  it('heaps up clouds around two on a summer afternoon and lets them go at sunset', () => {
    expect(cumulus(at('2026-07-10T07:30:00-05:00'))).toBe(0)
    expect(cumulus(at('2026-07-10T14:30:00-05:00'))).toBeGreaterThan(0.9)
    expect(cumulus(at('2026-07-10T20:30:00-05:00'))).toBeLessThan(0.05)
    expect(cumulus(at('2026-12-24T14:00:00-06:00'))).toBeLessThan(cumulus(at('2026-07-10T14:30:00-05:00')))
  })

  it('is haziest in July and at dawn', () => {
    const afternoon = (m: string) => haziness(at(`2026-${m}-15T15:00:00-06:00`))
    expect(afternoon('07')).toBeGreaterThan(afternoon('12') * 1.2)
    expect(haziness(at('2026-07-15T06:00:00-05:00'))).toBeGreaterThan(haziness(at('2026-07-15T16:00:00-05:00')) * 1.1)
    // The evening the scene opens with is an ordinary one.
    expect(Math.abs(haziness(at('2026-12-24T17:30:00-06:00')) - 1)).toBeLessThan(0.1)
  })

  it('has no jump at the turn of the year', () => {
    expect(haziness(at('2027-01-01T00:00:01-06:00'))).toBeCloseTo(haziness(at('2026-12-31T23:59:59-06:00')), 3)
  })
})
