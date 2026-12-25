import { describe, expect, it } from 'vitest'
import { arenaLight, nextGame, showLight, tipOff } from '../src/city/gameNights'
import { fromLocal } from '../src/core/time'

describe('evenings at the arena', () => {
  it('knows the published home games', () => {
    expect(tipOff({ year: 2026, month: 12, day: 29 })).toBe(19)
    expect(tipOff({ year: 2026, month: 12, day: 24 })).toBeNull()
    expect(nextGame(fromLocal(2026, 12, 24, 16, 30))).toBe(fromLocal(2026, 12, 29, 19))
  })

  it('brightens before a game and calms down after it', () => {
    const quiet = arenaLight(fromLocal(2026, 12, 24, 20))
    const game = arenaLight(fromLocal(2026, 12, 29, 20))
    expect(quiet).toBeCloseTo(0.3)
    expect(game).toBeCloseTo(1)
    expect(arenaLight(fromLocal(2026, 12, 30, 0, 30))).toBeCloseTo(0.3)
    expect(arenaLight(fromLocal(2026, 12, 30, 3))).toBeCloseTo(0)
    expect(arenaLight(fromLocal(2026, 12, 24, 20), 'grizzlies')).toBeCloseTo(1)
  })

  it('gives other seasons about as many games', () => {
    let n = 0
    for (let i = 0; i < 200; i++) {
      const d = new Date(Date.UTC(2018, 9, 15 + i))
      if (tipOff({ year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, day: d.getUTCDate() }) !== null) n++
    }
    expect(n).toBeGreaterThan(28)
    expect(n).toBeLessThan(56)
    expect(tipOff({ year: 2003, month: 12, day: 1 })).toBeNull()
  })

  it('follows the lamps and the ballpark', () => {
    expect(showLight('arena', fromLocal(2026, 12, 29, 20), 0, 0)[3]).toBe(0)
    expect(showLight('ballpark', fromLocal(2026, 7, 1, 20), 1, 0.5)).toEqual([1, 1, 1, 0.5])
  })
})
