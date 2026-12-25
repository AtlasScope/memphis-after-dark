import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { type Deck, Decks } from '../src/world/decks'
import { hitPrism } from '../src/world/Landmarks'
import { Ray, Vector3 } from 'three'

const read = <T>(file: string): T => JSON.parse(readFileSync(new URL(`../public/data/models/${file}`, import.meta.url), 'utf8')) as T
const decks = new Decks(read<{ decks: Deck[] }>('parks.moving.json').decks)
const low = () => 0.5
const at = (e: number, n: number, most = 99, water = low) => decks.at(e, n, most, water)

describe('floors above the ground', () => {
  it('lets people up the lawn of Beale Street Landing in steps no higher than a stair', () => {
    let last = at(24.5, -558)
    for (let u = -39; u < 38; u += 0.5) {
      const y = at(46 + 0.538 * u, -524 + 0.843 * u)
      expect(Math.abs(y - last)).toBeLessThan(0.35)
      last = y
    }
    expect(at(46, -524)).toBeCloseTo(23.55, 0)
  })

  it('finds the hall under that lawn for somebody who stands in it', () => {
    const roof = at(48, -512)
    expect(at(48, -512, roof - 3)).toBeLessThan(roof - 3)
  })

  it('winds down the drum turn by turn', () => {
    const levels = [20, 14.5, 12, 9.5, 7].map((most) => at(11, -468.6, most))
    for (let i = 1; i < levels.length; i++) expect(levels[i]!).toBeLessThanOrEqual(levels[i - 1]!)
    expect(levels[0]! - levels[4]!).toBeGreaterThan(5)
  })

  it('carries the dock with the river', () => {
    const [e, n] = [46.7, -415.7]
    expect(at(e, n, 99, () => 9) - at(e, n, 99, () => -2)).toBeCloseTo(11, 6)
  })

  it('knows the Flyway and says so when there is nothing', () => {
    expect(at(-684.5, -1475.5)).toBeCloseTo(22, 1)
    expect(at(-640, -1471)).toBeCloseTo(22.3, 1)
    expect(at(-680, -1470)).toBe(-Infinity) // the opening in its loop
    expect(at(-100, -760)).toBe(-Infinity)
  })
})

interface Spot {
  id: string
  ring: [number, number][]
  base: number
  top: number
}

describe('places people walk into', () => {
  const places = read<{ places: Spot[] }>('parks.area.json').places
  // From feet at a height, along a line in metres east and north: how far one gets before an outline stops the walk.
  const free = (e: number, n: number, feet: number, to: [number, number]) => {
    const d = new Vector3(to[0] - e, 0, -(to[1] - n))
    const far = d.length()
    const ray = new Ray(new Vector3(e, feet + 1.15, -n), d.normalize())
    return Math.min(far, ...places.map((p) => hitPrism(ray, p))) / far
  }

  it('leaves the open ones open', () => {
    expect(free(-270, -880, 14.8, [-300, -930])).toBe(1)
    expect(free(-402, -1130, 15.5, [-380, -1130])).toBe(1)
    expect(free(-640, -1471, 22.3, [-684, -1475.5])).toBe(1)
    expect(free(-645, -1536, 29.8, [-596, -1541])).toBe(1)
    expect(free(345, -100, 16.96, [330, -112])).toBe(1)
  })

  it('keeps feet off the mounds', () => {
    expect(free(-1350, -2495, 30.5, [-1405, -2495])).toBeLessThan(0.6)
  })
})

describe('shaders of the park ground', () => {
  const plain = (file: string) => readFileSync(new URL(`../src/${file}`, import.meta.url), 'utf8').replace(/\/\*[\s\S]*?\*\/|\/\/.*/g, '')
  const whole = (file: string): string => plain(file).replace(/^#include <(\w+)>/gm, (_, name: string) => whole(`render/chunks/${name}.glsl`))
  const declared = (code: string) => new Set([...code.matchAll(/\buniform\s+(?:(?:highp|mediump|lowp)\s+)?\w+\s+([^;]+);/g)].flatMap((m) => m[1]!.split(',').map((n) => n.replace(/\[.*/, '').trim())))

  it.each(['vert', 'frag'])('%s: declares every uniform it uses, and is given it', (stage) => {
    const file = `render/shaders/park.${stage}.glsl`
    const code = whole(file)
    const known = declared(code)
    expect([...new Set([...code.matchAll(/\bu[A-Z]\w*/g)].map((m) => m[0]))].filter((n) => !known.has(n))).toEqual([])
    const system = plain('world/Riverside.ts')
    expect([...declared(plain(file))].filter((n) => !new RegExp(`\\b${n}\\b`).test(system))).toEqual([])
  })
})
