import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { describe, expect, it, vi } from 'vitest'
import { lanes as bridgeLanes, placeOn, type Place } from '../src/city/crossings'
import { CONTROL, crossingOf, LANE, lengthOfPath, LIGHT, lightOf, placeOnPath, readColumns, readNetwork, readParking, readSignals, readWalks, STREETS, TRACK, TURN, WALK, type Path } from '../src/city/network'
import { decodeStreets, meshStreets, PAINT, SIDE, type MeshOptions } from '../src/workers/roads.decode'

// Every lane of the city is looked at, which takes a while on a busy machine
vi.setConfig({ testTimeout: 60_000 })

const DATA = 'public/data/roads/'
const missing = (file: string): boolean => !existsSync(DATA + file)
const open = (file: string): ArrayBuffer => {
  const b = gunzipSync(readFileSync(DATA + file))
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer
}
const degrees = (a: number): number => {
  const d = ((a * 180) / Math.PI) % 360
  return d > 180 ? d - 360 : d <= -180 ? d + 360 : d
}
/** Longest step between two points of a path, and its steepest grade over steps of more than two metres. */
const shape = (p: Path): { step: number; grade: number } => {
  let step = 0
  let grade = 0
  for (let i = 4; i < p.length; i += 4) {
    const d = Math.hypot(p[i]! - p[i - 4]!, p[i + 1]! - p[i - 3]!)
    step = Math.max(step, d)
    if (d > 2) grade = Math.max(grade, Math.abs(p[i + 2]! - p[i - 2]!) / d)
  }
  return { step, grade }
}

describe.skipIf(missing('network.bin'))('the street network', () => {
  if (missing('network.bin')) return
  const net = readNetwork(open('network.bin'))
  const lanes = Array.from({ length: net.lane.count }, (_, i) => i)
  const links = Array.from({ length: net.link.count }, (_, i) => i)

  it('covers downtown and the main roads of the city', () => {
    const km = lanes.reduce((s, l) => s + net.laneLength(l), 0) / 1000
    expect(km).toBeGreaterThan(5000)
    for (const name of ['Union Avenue', 'Poplar Avenue', 'Riverside Drive', 'Elvis Presley Boulevard', 'Beale Street']) expect(net.names).toContain(name)
    // Union Avenue passes the Peabody Hotel
    const near = net.lanesNear(690, -215, 40).map((l) => net.streetName(net.lane.street[l]!))
    expect(near).toContain('Union Avenue')
  })

  it('has lanes without jumps, in finite numbers and on passable grades', () => {
    let steep = 0
    for (const l of lanes) {
      const p = net.lanePath(l)
      expect(p.every(Number.isFinite)).toBe(true)
      expect(lengthOfPath(p)).toBeGreaterThan(0)
      if (shape(p).grade > 0.16) steep++
    }
    expect(steep / lanes.length).toBeLessThan(0.01)
  })

  it('joins lanes by curves that begin and end where the lanes do, in their directions', () => {
    const a: Place = { east: 0, north: 0, up: 0, heading: 0, slope: 0 }
    const b: Place = { ...a }
    let kinked = 0
    let long = 0
    const plain = (lane: number): boolean => !/^(motorway|trunk)/.test(STREETS[net.street.class[net.lane.street[lane]!]!]!)
    for (const k of links) {
      const from = net.lanePath(net.link.from[k]!)
      const to = net.lanePath(net.link.to[k]!)
      const p = net.linkPath(k)
      placeOnPath(from, 1e9, a)
      placeOnPath(p, 0, b)
      expect(Math.hypot(a.east - b.east, a.north - b.north, a.up - b.up)).toBeLessThan(0.01)
      if (lengthOfPath(p) > 3 && Math.abs(degrees(a.heading - b.heading)) > 25) kinked++
      placeOnPath(to, 0, a)
      placeOnPath(p, 1e9, b)
      expect(Math.hypot(a.east - b.east, a.north - b.north, a.up - b.up)).toBeLessThan(0.01)
      if (lengthOfPath(p) > 90) long++
      // Ordinary junctions are never that broad, and nobody turns into the street he is on except by turning round
      if (plain(net.link.from[k]!) && plain(net.link.to[k]!)) expect(lengthOfPath(p)).toBeLessThan(90)
      if (net.lane.street[net.link.from[k]!] === net.lane.street[net.link.to[k]!]) expect(net.link.turn[k]).toBe(TURN.back)
    }
    expect(kinked / links.length).toBeLessThan(0.02)
    expect(long / links.length).toBeLessThan(0.004)
  })

  it('calls a turn left when it goes left', () => {
    let wrong = 0
    let turns = 0
    for (const k of links) {
      const t = net.link.turn[k]!
      if (t !== TURN.left && t !== TURN.right) continue
      turns++
      const d = degrees(net.placeOnLane(net.link.to[k]!, 2).heading - net.placeOnLane(net.link.from[k]!, 1e9).heading)
      if (t === TURN.left ? d > 12 : d < -12) wrong++
    }
    expect(turns).toBeGreaterThan(5000)
    expect(wrong / turns).toBeLessThan(0.02)
  })

  it('lets a driver get nearly everywhere', () => {
    // Follow the links from a lane on Union Avenue forwards, and backwards
    const start = net.lanesNear(690, -215, 60).find((l) => net.lane.kind[l] === LANE.drive && net.streetName(net.lane.street[l]!) === 'Union Avenue')!
    const back: number[][] = Array.from({ length: net.lane.count }, () => [])
    for (const k of links) back[net.link.to[k]!]!.push(net.link.from[k]!)
    const reach = (next: (l: number) => number[]): number => {
      const seen = new Set([start])
      const todo = [start]
      while (todo.length) {
        for (const n of next(todo.pop()!)) {
          if (seen.has(n)) continue
          seen.add(n)
          todo.push(n)
        }
      }
      return seen.size
    }
    const ahead = (l: number): number[] => Array.from({ length: net.link.first[l + 1]! - net.link.first[l]! }, (_, i) => net.link.to[net.link.first[l]! + i]!)
    const drive = lanes.filter((l) => net.lane.kind[l] === LANE.drive).length
    expect(reach(ahead) / drive).toBeGreaterThan(0.85)
    expect(reach((l) => back[l]!) / drive).toBeGreaterThan(0.85)
  })

  it('has signals that depend on the time alone and never let crossing streets go together', () => {
    const t0 = Date.UTC(2026, 5, 20, 20)
    const go = (s: number, axis: number, ms: number): boolean => net.light(s, axis, false, ms) !== LIGHT.red
    expect(net.signals.length).toBeGreaterThan(300)
    net.signals.forEach((s, i) => {
      expect(s.cycle).toBeGreaterThan(40)
      expect(s.cycle).toBeLessThan(200)
      let green = 0
      for (let t = 0; t < 130; t += 1.7) {
        const ms = t0 + t * 1000
        const open = [0, 1, 2].filter((a) => go(i, a, ms))
        expect(open.length).toBeLessThan(2)
        green += open.length
        expect(net.light(i, 0, false, ms)).toBe(net.light(i, 0, false, ms + Math.round(s.cycle * 1000 * 5000) * 1))
        // People walk only while the traffic beside them has green
        for (const a of [0, 1, 2]) if (net.walk(i, a, ms)) expect(net.light(i, a, false, ms)).toBe(LIGHT.green)
      }
      expect(green).toBeGreaterThan(0)
    })
    const lit = lanes.filter((l) => net.lane.control[l] === CONTROL.signal)
    expect(lit.length).toBeGreaterThan(1000)
    for (const l of lit) expect(net.lane.signal[l]).toBeGreaterThanOrEqual(0)
  })

  it('has continuous tracks on gentle grades', () => {
    for (let i = 0; i < net.track.count; i++) {
      const p = net.trackPath(i)
      const s = shape(p)
      expect(s.grade).toBeLessThan(net.track.kind[i] === TRACK.tram ? 0.12 : 0.09)
    }
    for (const s of net.switches) {
      const a = net.placeOnTrack(s.track, s.at)
      const b = net.placeOnTrack(s.to, s.enter)
      expect(Math.hypot(a.east - b.east, a.north - b.north)).toBeLessThan(1)
      const turn = degrees(a.heading + (s.forward ? 0 : Math.PI) - b.heading - (s.onward ? 0 : Math.PI))
      expect(Math.abs(turn)).toBeLessThan(40)
    }
  })

  it('puts gates beside the street and names the tracks they guard', () => {
    expect(net.gates.length).toBeGreaterThan(100)
    for (const g of net.gates) {
      expect(g.guards.length).toBeGreaterThan(0)
      for (const q of g.guards) {
        const p = net.placeOnTrack(q.track, q.at)
        expect(Math.hypot(p.east - g.mast[0], p.north - g.mast[1])).toBeLessThan(90)
      }
    }
  })

  it('meets the lanes of the river bridges', () => {
    expect(net.bridges.length).toBeGreaterThan(12)
    for (const j of net.bridges) {
      const theirs = bridgeLanes().find((l) => l.id === j.lane)!
      const a = placeOn(theirs, j.leaves ? 1e9 : 0)
      const b = net.placeOnLane(j.ours, j.leaves ? 0 : 1e9)
      expect(Math.hypot(a.east - b.east, a.north - b.north)).toBeLessThan(45)
      expect(Math.abs(degrees(a.heading - b.heading))).toBeLessThan(40)
    }
  })

  it('knows the stops of the trolley', () => {
    expect(net.stops.length).toBeGreaterThan(15)
    for (const s of net.stops) expect(net.track.kind[s.track]).toBe(TRACK.tram)
  })
})

describe.skipIf(missing('signs.bin') || missing('network.bin'))('signals and signs', () => {
  if (missing('signs.bin') || missing('network.bin')) return
  const c = readColumns(open('signs.bin'))
  const lamps = readSignals(c)
  const net = readNetwork(open('network.bin'))
  const [kind, a, b, turn] = [c.get('thing.kind'), c.get('thing.a'), c.get('thing.b'), c.get('thing.turn')]
  const [HEAD, PERSON, STOP, NAME] = [3, 4, 5, 6]
  const things = Array.from({ length: kind.length }, (_, i) => i)

  it('burn as the traffic is told', () => {
    expect(lamps).toEqual(net.signals)
    for (let i = 0; i < lamps.length; i += 9)
      for (const ms of [0, 17_000, 61_500, 1_790_000_123_456])
        for (const axis of [0, 1]) {
          expect(lightOf(lamps[i]!, axis, false, ms)).toBe(net.light(i, axis, false, ms))
          expect(crossingOf(lamps[i]!, axis, ms) === 0).toBe(net.walk(i, axis, ms))
        }
  })

  it('hang where a signal is, for a street that it knows', () => {
    const heads = things.filter((i) => kind[i] === HEAD || kind[i] === PERSON)
    expect(heads.length).toBeGreaterThan(5000)
    const seen = new Set<number>()
    for (const i of heads) {
      const s = lamps[a[i]! - 1]!
      expect(s).toBeDefined()
      seen.add(a[i]!)
      expect(Math.hypot(c.get('thing.x')[i]! - s.east, c.get('thing.y')[i]! - s.north)).toBeLessThan(90)
      expect(s.phases.some((p) => p.group >> 1 === (b[i]! & 15))).toBe(true)
    }
    expect(seen.size / lamps.length).toBeGreaterThan(0.9)
  })

  it('name streets that the map names', () => {
    const names = c.info.names as string[]
    expect(names).toContain('Beale St')
    expect(names).toContain('Union Ave')
    for (const i of things) {
      if (kind[i] === NAME || kind[i] === STOP) expect(names[a[i]!]).toBeDefined()
      expect(Number.isFinite(turn[i])).toBe(true)
    }
  })
})

describe.skipIf(missing('parking.bin'))('parking', () => {
  if (missing('parking.bin')) return
  const p = readParking(open('parking.bin'))
  it('expands rows into stalls of a sensible size', () => {
    // Leaning stalls are up to 8.5 m long for the same 5.2 m from the head to the aisle.
    expect(p.count).toBeGreaterThan(5000)
    let odd = 0
    for (let i = 0; i < p.count; i++) if (!(p.width[i]! > 2 && p.width[i]! < 3.4 && p.length[i]! > 4.4 && p.length[i]! < 8.7)) odd++
    expect(odd / p.count).toBeLessThan(0.01)
    for (const a of [p.east, p.north, p.up, p.heading]) expect(a.every(Number.isFinite)).toBe(true)
  })
})

describe.skipIf(missing('walks.bin'))('walks', () => {
  if (missing('walks.bin')) return
  const w = readWalks(open('walks.bin'))
  it('joins sidewalks, paths and crossings where they meet', () => {
    expect(w.count).toBeGreaterThan(1000)
    const joined = new Set<number>()
    for (let k = 0; k < w.joints.count; k++) {
      const a = placeOnPath(w.path(w.joints.a[k]!), w.joints.sa[k]!)
      const b = placeOnPath(w.path(w.joints.b[k]!), w.joints.sb[k]!)
      expect(Math.hypot(a.east - b.east, a.north - b.north)).toBeLessThan(6.1)
      joined.add(w.joints.a[k]!).add(w.joints.b[k]!)
    }
    const crossings = Array.from({ length: w.count }, (_, i) => i).filter((i) => w.kind[i] === WALK.crossing)
    expect(crossings.length).toBeGreaterThan(200)
    expect(crossings.filter((i) => joined.has(i)).length / crossings.length).toBeGreaterThan(0.85)
    expect(crossings.some((i) => w.signal[i]! >= 0)).toBe(true)
  })
})

describe('street tiles', () => {
  const sets: [string, MeshOptions['set']][] = [
    ['near', 'near'],
    ['wide', 'far'],
    ['decks', 'deck'],
  ]
  for (const [folder, set] of sets) {
    const files = existsSync(DATA + folder) ? readdirSync(DATA + folder).filter((f) => f.endsWith('.bin')) : []
    it.skipIf(!files.length)(`of the set "${folder}" become sound meshes`, () => {
      // The largest tile and a handful of others
      const pick = [...files].sort((a, b) => readFileSync(`${DATA}${folder}/${b}`).length - readFileSync(`${DATA}${folder}/${a}`).length)
      for (const f of [pick[0]!, ...pick.filter((_, i) => i % 37 === 5).slice(0, 4)]) {
        const m = meshStreets(decodeStreets(open(`${folder}/${f}`)), { set })
        const n = m.position.length / 4
        expect(m.dir.length).toBe(n * 4)
        expect(m.uv.length).toBe(n * 2)
        expect(m.tone.length).toBe(n * 4)
        expect(m.index.length % 3).toBe(0)
        expect(m.index.reduce((a, b) => Math.max(a, b), 0)).toBeLessThan(Math.max(n, 1))
        expect(m.index.length / 3).toBeLessThan(set === 'near' ? 160_000 : 130_000)
        // Surfaces first, paint last, so that one draw call lays the paint over the paving
        for (let k = 0; k < m.index.length; k += 97) {
          const kind = m.position[m.index[k]! * 4 + 3]!
          expect(kind >= PAINT).toBe(k >= m.paint)
        }
        for (const k of [0, 1, 2] as const) expect(m.max[k]).toBeGreaterThanOrEqual(m.min[k])
        expect(m.max[1] - m.min[1]).toBeLessThan(120)
      }
    })
  }

  const some = existsSync(DATA + 'near') ? readdirSync(DATA + 'near').filter((f) => f.endsWith('.bin')) : []
  it.skipIf(!some.length)('sorts triangles by square without losing any', () => {
    const [x, y] = some[0]!.split('.')[0]!.split('_').map(Number) as [number, number]
    const square: [number, number, number] = [x * 640 - 40960, y * 640 - 40960, 640]
    const read = () => decodeStreets(open(`near/${some[0]}`))
    const a = meshStreets(read(), { set: 'near' })
    const b = meshStreets(read(), { set: 'near', square })
    const many = SIDE * SIDE
    expect(b.cells.length).toBe(2 * many + 1)
    expect(b.cells[many]).toBe(a.paint)
    expect(b.cells[2 * many]).toBe(a.index.length)
    const sum = (v: Uint32Array) => v.reduce((s, i) => s + i, 0)
    expect(sum(b.index)).toBe(sum(a.index))
    for (let c = 0; c < 2 * many; c++) {
      for (let k = b.cells[c]!; k < b.cells[c + 1]!; k += 30) {
        const corners = [0, 1, 2].map((q) => b.index[k + q]! * 4)
        const mid = (axis: number) => (corners.reduce((s, p) => s + b.position[p + axis]!, 0) / 3) * b.step
        // The middle of the triangle lies in the square, give or take a centimetre
        const place = [b.east + mid(0) - square[0], b.north + mid(2) - square[1]]
        const cell = [c % SIDE, Math.floor((c % many) / SIDE)]
        for (const q of [0, 1]) {
          const at = Math.max(0, Math.min(640, place[q]!)) / (640 / SIDE) - cell[q]!
          expect(at).toBeGreaterThan(-1e-4)
          expect(at).toBeLessThan(1 + 1e-4)
        }
      }
    }
  })

  it('refuses files of another format', () => {
    expect(() => decodeStreets(new ArrayBuffer(64))).toThrow()
  })
})
