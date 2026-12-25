import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { describe, expect, it } from 'vitest'
import { crowd, HOUSES, open, signed } from '../src/city/beale'
import { fromLocal } from '../src/core/time'

const at = (month: number, day: number, hour: number, minute = 0, year = 2026) => fromLocal(year, month, day, hour, minute)
const openAt = (ms: number) => Object.keys(HOUSES).filter((id) => open(id, ms) && HOUSES[id as keyof typeof HOUSES].trade !== 'always')

describe('Beale Street hours', () => {
  it('follows the printed hours across midnight', () => {
    // Friday 11 December 2026: open till five on Saturday morning
    expect(open('alfreds', at(12, 12, 4, 30))).toBe(true)
    expect(open('alfreds', at(12, 12, 5, 0))).toBe(false)
    // The night from Monday to Tuesday ends at three
    expect(open('alfreds', at(12, 8, 2, 59))).toBe(true)
    expect(open('alfreds', at(12, 8, 3, 0))).toBe(false)
    expect(open('dyers', at(12, 13, 1, 30))).toBe(true)
    expect(open('dyers', at(12, 14, 1, 30))).toBe(false)
  })

  it('keeps weekly days off', () => {
    expect(open('the-pig', at(12, 7, 13))).toBe(false)
    expect(open('the-pig', at(12, 9, 13))).toBe(true)
    expect(open('walking-pants', at(12, 8, 13))).toBe(false)
    expect(open('club-152', at(12, 12, 23))).toBe(false)
    expect(signed('club-152', at(12, 12, 23))).toBe(false)
  })

  it('empties through the night', () => {
    const seven = openAt(at(12, 12, 19)).length
    const one = openAt(at(12, 13, 1)).length
    const four = openAt(at(12, 13, 4)).length
    expect(seven).toBeGreaterThan(one)
    expect(one).toBeGreaterThan(four)
    expect(openAt(at(12, 13, 4))).toEqual(['club-handy', 'alfreds'])
    expect(openAt(at(12, 13, 6))).toEqual([])
  })

  it('closes early on Christmas Eve but leaves the signs on', () => {
    expect(open('bb-kings', at(12, 24, 20))).toBe(false)
    expect(open('bb-kings', at(12, 25, 16, 30))).toBe(true)
    expect(open('a-schwab', at(12, 24, 16, 30))).toBe(false)
    expect(signed('bb-kings', at(12, 24, 21))).toBe(true)
    expect(signed('bb-kings', at(12, 24, 23, 30))).toBe(false)
  })

  it('does not know places it was never told about', () => expect(open('nowhere', at(12, 12, 20))).toBe(false))
})

describe('Beale Street crowd', () => {
  const saturday = at(7, 18, 23, 15)
  it('stays between nobody and a festival night, without jumps', () => {
    let last = crowd(at(7, 13, 0))
    for (let ms = at(7, 13, 0); ms < at(7, 20, 0); ms += 300000) {
      const v = crowd(ms)
      expect(v).toBeGreaterThanOrEqual(0)
      expect(v).toBeLessThanOrEqual(1)
      expect(Math.abs(v - last)).toBeLessThan(0.07)
      last = v
    }
  })
  it('is fuller at weekends, in summer, and when the arena empties', () => {
    expect(crowd(saturday)).toBeGreaterThan(2 * crowd(at(7, 13, 23, 15)))
    expect(crowd(saturday)).toBeGreaterThan(crowd(at(1, 16, 23, 15)))
    const game = at(12, 8, 22)
    expect(crowd(game, { event: 'grizzlies', weather: 'fair' })).toBeGreaterThan(crowd(game) + 0.2)
    expect(crowd(at(12, 31, 23, 55), { event: 'newyear', weather: 'fair' })).toBeGreaterThan(0.95)
    expect(crowd(saturday, { event: 'none', weather: 'storm' })).toBeLessThan(0.3)
  })
  it('gives the same answer however time was reached', () => {
    const v = crowd(saturday)
    crowd(at(1, 1, 5))
    expect(crowd(saturday)).toBe(v)
  })
})

describe('The signs of Beale Street', () => {
  const data = gunzipSync(readFileSync('public/data/models/beale.neon.bin'))
  const size = data.readUInt32LE(0)
  const head = JSON.parse(data.subarray(4, 4 + size).toString()) as {
    signs: { id: string; place: string; mode: string; radius: number }[]
    gas: number[][]
    pieces: number
    coarse: number
    vertices: number
    indices: number
    pictures: number
  }

  it('fills the file exactly', () => {
    expect((4 + size) % 4).toBe(0)
    expect(data.length).toBe(4 + size + head.pieces * 20 + head.vertices * 56 + head.indices * 4)
    expect(head.coarse).toBeLessThan(head.pieces)
    expect(head.indices % 3).toBe(0)
    expect(head.pictures % 3).toBe(0)
  })

  it('hangs every switch that follows opening hours on a house that has them', () => {
    const lost = head.signs.filter((s) => (s.mode === 'open' || s.mode === 'room') && !(s.place in HOUSES)).map((s) => `${s.id}: ${s.place}`)
    expect(lost).toEqual([])
    expect(head.signs.length).toBeLessThan(256)
  })

  it('refers only to signs, gases and vertices that exist', () => {
    const kinds = 4 + size + head.pieces * 16
    for (let i = 0; i < head.pieces; i++) {
      if (data[kinds + i * 4]! >= head.signs.length || data[kinds + i * 4 + 1]! >= head.gas.length || data[kinds + i * 4 + 2]! > 9) throw new Error(`piece ${i}`)
    }
    const index = kinds + head.pieces * 4 + head.vertices * 56
    let top = 0
    for (let i = 0; i < head.indices; i++) top = Math.max(top, data.readUInt32LE(index + i * 4))
    expect(top).toBe(head.vertices - 1)
  })
})
