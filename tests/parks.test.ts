import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { describe, expect, it } from 'vitest'
import { type Deck, Decks } from '../src/world/decks'
import { hitPrism } from '../src/world/Landmarks'
import { decodeMeshes } from '../src/workers/meshes.decode'
import { Ray, Vector3 } from 'three'

const read = <T>(file: string): T => JSON.parse(readFileSync(new URL(`../public/data/models/${file}`, import.meta.url), 'utf8')) as T
const bundle = (file: string) => {
  const raw = readFileSync(new URL(`../public/data/models/${file}`, import.meta.url))
  const data = raw[0] === 0x1f ? gunzipSync(raw) : raw
  return decodeMeshes(data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength) as ArrayBuffer)
}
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

  /** The heights under the feet of somebody who walks from point to point, a foot at a time. */
  const walk = (way: [number, number][], feet: number, water = low) => {
    const heights: number[] = []
    for (let i = 1; i < way.length; i++) {
      const [a, b] = [way[i - 1]!, way[i]!]
      const steps = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.3)
      for (let k = 0; k < steps; k++) {
        const y = at(a[0] + ((b[0] - a[0]) * k) / steps, a[1] + ((b[1] - a[1]) * k) / steps, feet + 0.6, water)
        heights.push(y)
        if (y === -Infinity) return heights
        feet = y
      }
    }
    return heights
  }
  const steepest = (h: number[]) => Math.max(...h.slice(1).map((y, i) => Math.abs(y - h[i]!)))

  it('leads out on the Flyway, round its loop and back without a gap', () => {
    const out: [number, number][] = [[-621, -1472.7], [-628.7, -1471.1], [-634.2, -1470.5], [-639.7, -1470.9], [-645, -1472.3], [-650.2, -1474.2], [-655.5, -1475.6], [-661, -1475.8], [-666, -1475]]
    const loop: [number, number][] = [[-676, -1473.7], [-684, -1475.5], [-685.3, -1470], [-684.7, -1468], [-682.5, -1465], [-679.6, -1463], [-677, -1466], [-674.9, -1469.1], [-673.5, -1471.3]]
    const h = walk([...out, ...loop, ...out.toReversed()], 22.6)
    expect(Math.min(...h)).toBeGreaterThan(21.9)
    expect(steepest(h)).toBeLessThan(0.1)
  })

  it('leads down the drum and out on the dock whatever the river does', () => {
    const turns = read<{ decks: Deck[] }>('parks.moving.json').decks.filter((d) => d.half === 2.25).flatMap((d) => d.line!.map((p): [number, number] => [p[0], p[1]]))
    const h = walk(turns, 14.4)
    expect(Math.min(...h)).toBeGreaterThan(1)
    expect(steepest(h)).toBeLessThan(0.35)
    for (const water of [-2, 0.5, 9]) expect(steepest(walk([[8, -450], [84, -383]], water + 1.3, () => water))).toBe(0)
  })

  it('carries the Bluff Walk over Riverside Drive', () => {
    const h = walk([[-642.3, -1535.9], [-637, -1536.5], [-602.3, -1540.8], [-599.1, -1541.1]], 29.3)
    expect(Math.min(...h)).toBeGreaterThan(29)
    expect(Math.max(...h)).toBeCloseTo(30.5, 1)
    expect(steepest(h)).toBeLessThan(0.06)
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

describe('models of the parks', () => {
  // A part that does not know the ground under it counts its height from the river, and no street lamp reaches it.
  it.each(['parks.bin', 'parks.fine.bin'])('know how high the ground lies under every part: %s', (file) => {
    for (const m of bundle(file)) {
      let lost = 0
      for (let i = 3; i < m.glow.length; i += 4) if (m.glow[i] === 0) lost++
      expect(lost, m.name).toBe(0)
    }
  })
})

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

describe('ground sheet of the parks', () => {
  const meshes = bundle('parks.ground.bin')
  const SHOULDER = 11
  const CELL = 0.4

  it('has its strip of turf beside the paving and not on top of it', () => {
    let on = 0
    let all = 0
    for (const m of meshes) {
      const x = (i: number) => (m.position[i * 4]! * m.scale) / CELL
      const y = (i: number) => (m.position[i * 4 + 2]! * m.scale) / CELL
      const wide = Math.ceil((65536 * m.scale) / CELL)
      const paved = new Uint8Array(wide * wide)
      for (let t = 0; t < m.index.length; t += 3) {
        const a = m.index[t]!
        if (m.color[a * 4 + 3] === SHOULDER) continue
        const [ax, ay, bx, by, cx, cy] = [x(a), y(a), x(m.index[t + 1]!), y(m.index[t + 1]!), x(m.index[t + 2]!), y(m.index[t + 2]!)]
        const area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        for (let j = Math.floor(Math.min(ay, by, cy)); j <= Math.max(ay, by, cy); j++) {
          for (let i = Math.floor(Math.min(ax, bx, cx)); i <= Math.max(ax, bx, cx); i++) {
            const v = ((i + 0.5 - ax) * (cy - ay) - (cx - ax) * (j + 0.5 - ay)) / area
            const w = ((bx - ax) * (j + 0.5 - ay) - (i + 0.5 - ax) * (by - ay)) / area
            if (v >= 0 && w >= 0 && v + w <= 1) paved[j * wide + i] = 1
          }
        }
      }
      // Its outer row is the one marked as wholly open
      for (let i = 0; i < m.color.length / 4; i++) {
        if (m.color[i * 4 + 3] !== SHOULDER || m.glow[i * 4 + 2] !== 0) continue
        all++
        on += paved[Math.floor(y(i)) * wide + Math.floor(x(i))]!
      }
    }
    expect(all).toBeGreaterThan(1000)
    expect(on / all).toBeLessThan(0.08) // some reach across a narrow bed to the other side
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
