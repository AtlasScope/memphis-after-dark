import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { Vector3 } from 'three'
import { beforeAll, describe, expect, it } from 'vitest'
import { moments, runwaysAt } from '../src/city/runway'
import type { LightField, LightSpec } from '../src/render/Lights'
import { decodeAirfield, heightOn, type AirfieldData } from '../src/workers/airfield.decode'
import { decodeCraft, type CraftData } from '../src/workers/craft.decode'
import { decodeApron, type Apron } from '../src/world/air/apron'
import { fillAround, type Around } from '../src/world/air/around'
import { addSlopeLights, endsOf, inUse } from '../src/world/air/field'
import { lanes } from '../src/world/air/lanes'
import { LANDS, decodeNight, type Night } from '../src/world/air/night'
import { archiveSeconds, flowFor, infoFor, movementsPerHour, sceneTime, type NightIndex } from '../src/world/air/nights'
import { advance, doorOf, planOf } from '../src/world/air/ramp'
import { describe as tell, followable } from '../src/world/air/tell'
import { runwayLines, Traffic, type Craft } from '../src/world/air/traffic'
import { fromLocal } from '../src/core/time'

const data = (path: string) => {
  const b = readFileSync(new URL(`../public/data/${path}`, import.meta.url))
  return b[0] === 0x1f ? gunzipSync(b) : b
}
const buffer = (path: string): ArrayBuffer => {
  const b = data(path)
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer
}
const at = (h: number, m = 0) => ((h - 18 + 24) % 24) * 3600 + m * 60

let index: NightIndex
let night: Night
let apron: Apron
let traffic: Traffic
let craft: CraftData
let field: AirfieldData

beforeAll(() => {
  index = JSON.parse(data('air/nights.json').toString()) as NightIndex
  night = decodeNight(buffer('air/2026-12-22.bin'), index.runways)
  apron = decodeApron(buffer('air/2026-12-22-ground.bin'), night)
  craft = decodeCraft(buffer('models/air.fleet.bin'))
  field = decodeAirfield(buffer('air/airfield.bin'))
  traffic = new Traffic(runwayLines(index.strips))
  traffic.night = night
  traffic.apron = apron
  traffic.surface = (e, n) => heightOn(field.ground, e, n) ?? 30
}, 60000)

const lights = () => {
  const list: LightSpec[] = []
  return { list, field: { begin: () => (list.length = 0), add: (s: LightSpec) => list.push({ ...s }), end: () => undefined } as unknown as LightField }
}
const copy = (list: readonly Craft[]) => list.map((c) => [c.flight.index, c.x, c.y, c.z, c.heading, c.pitch, c.bank, c.gear, c.phase])

describe('the choice of the recorded night', () => {
  it('follows wind and weather', () => {
    expect(flowFor({ weather: 'clear', windFrom: 190, windSpeed: 4 })).toBe('south')
    expect(flowFor({ weather: 'clear', windFrom: 350, windSpeed: 4 })).toBe('north')
    expect(flowFor({ weather: 'clear', windFrom: 350, windSpeed: 0.5 })).toBe('calm')
    expect(flowFor({ weather: 'storm', windFrom: 200, windSpeed: 9 })).toBe('storm')
    for (const flow of ['south', 'north', 'calm', 'storm']) expect(index.nights.some((n) => n.flow === flow)).toBe(true)
  })

  it('replays the same clock time on every date, also in summer', () => {
    for (const [y, m, d] of [[2026, 12, 21], [2026, 7, 4], [2019, 3, 10]] as const) {
      const ms = fromLocal(y, m, d, 23)
      expect(archiveSeconds(ms)).toBeCloseTo(at(23), 3)
      expect(sceneTime(ms, at(23) + 90)).toBeCloseTo(ms + 90000, 3)
    }
  })

  it('has the busiest hours before one and before six in the morning', () => {
    const n = infoFor(index, { weather: 'clear', windFrom: 190, windSpeed: 4 })
    expect(movementsPerHour(n, at(23, 30))).toBeGreaterThan(55)
    expect(movementsPerHour(n, at(4, 15))).toBeGreaterThan(55)
    expect(movementsPerHour(n, at(1, 45))).toBeLessThan(30)
    expect(runwaysAt(n.landing, at(23))).toMatch(/18/)
    const list = moments(n)
    expect(list.map((x) => x.key)).toEqual(expect.arrayContaining(['inbound', 'full', 'outbound']))
    for (const x of list) expect(x.detail).not.toMatch(/NaN|undefined/)
  })
})

describe('the recorded traffic', () => {
  it('lands well over a hundred freighters between ten and one', () => {
    const n = night.flights.filter((f) => f.kind === LANDS && f.op === 'FDX' && f.event > at(22) && f.event < at(1))
    expect(n.length).toBeGreaterThan(100)
  })

  it('is the same at a moment, whichever way time runs', () => {
    const times = [at(22, 30), at(23, 59), at(0, 1), at(2), at(4, 40), at(17, 59)]
    const forward = times.map((t) => copy(traffic.at(t)))
    const back = times.toReversed().map((t) => copy(traffic.at(t))).toReversed()
    expect(back).toEqual(forward)
  })

  it('never jumps between the air, the runway and the stand', () => {
    let checked = 0
    for (const v of apron.visits.slice(0, 60)) {
      if (!v.arrival || !v.in.length) continue
      const own = { flight: v.arrival } as Craft
      let last: { x: number; y: number; z: number; heading: number } | null = null
      for (let t = v.arrival.event - 40; t < v.parked + 20; t += 0.5) {
        const c = traffic.one(v.arrival, t, own)
        expect(c).not.toBeNull()
        if (last) {
          expect(Math.hypot(c!.x - last.x, c!.y - last.y)).toBeLessThan(48)
          expect(Math.abs(c!.z - last.z)).toBeLessThan(4)
          expect(Math.abs(Math.atan2(Math.sin(c!.heading - last.heading), Math.cos(c!.heading - last.heading)))).toBeLessThan(0.1)
        }
        last = { x: c!.x, y: c!.y, z: c!.z, heading: c!.heading }
      }
      checked++
    }
    expect(checked).toBeGreaterThan(20)
  }, 60000)

  it('puts one aircraft on a stand at a time', () => {
    const by = new Map<string, [number, number][]>()
    for (const v of apron.visits) by.set(v.stand.name, [...(by.get(v.stand.name) ?? []), [v.parked, v.leaves]])
    for (const list of by.values()) {
      list.sort((a, b) => a[0] - b[0])
      for (let i = 1; i < list.length; i++) expect(list[i]![0]).toBeGreaterThanOrEqual(list[i - 1]![1])
    }
  })

  it('has the wheels down for landing and the nose up at touchdown', () => {
    const f = night.flights.find((q) => q.kind === LANDS && q.op === 'FDX' && q.type.cls === 'heavy' && q.event > at(23))!
    const c = traffic.one(f, f.event - 60, { flight: f } as Craft)!
    expect(c.gear).toBe(1)
    expect(c.landing).toBe(1)
    const low = traffic.one(f, f.event + 0.1, { flight: f } as Craft)!
    expect(low.pitch).toBeGreaterThan(0.05)
    const roll = traffic.one(f, f.event + 6, { flight: f } as Craft)!
    expect(roll.spoilers).toBeGreaterThan(0.9)
    expect(roll.reverse).toBeGreaterThan(0.9)
  })
})

describe('privacy', () => {
  it('gives private and medical flights no names and no minutes', () => {
    const info = index.nights.find((n) => n.date === '2026-12-22')!
    const quiet = night.flights.filter((f) => !f.op)
    expect(quiet.length).toBeGreaterThan(3)
    for (const f of quiet) {
      expect(f.call).toBe('')
      const told = followable(f, traffic, info)
      expect(told.id).toMatch(/^air-(private|medical)-/)
      expect(`${told.title} ${told.detail}`).not.toMatch(/\bN\d/)
      expect(told.detail).not.toMatch(/\d:\d\d/)
      if (f.medical !== null) expect(told.detail + told.id).not.toMatch(/202\d|December/)
      const c = traffic.one(f, (f.t0 + f.t1) / 2, { flight: f } as Craft)
      if (c && f.medical !== null) expect(tell(c, info).detail).not.toMatch(/202\d|December|\d:\d\d/)
    }
  })

  it('leaves them out of the lanes of the lens', () => {
    const drawn = lanes(night, at(23), at(23, 40))
    const named = night.flights.filter((f) => f.op && f.t0 < at(23, 40) && f.t1 > at(23))
    expect(drawn.length).toBe(named.length)
    for (const p of drawn) expect(p.points.length % 4).toBe(0)
  })
})

describe('the work on the ramp', () => {
  it('moves a train past the loader without going back', () => {
    let last = -Infinity
    for (let s = -300; s < 700; s += 0.5) {
      const x = advance(s, 360, 5)
      expect(x).toBeGreaterThanOrEqual(last - 1e-6)
      expect(x - last === Infinity || x - last < 3).toBe(true)
      last = x
    }
  })

  it('opens the cargo door only while the aircraft stands', () => {
    let worked = 0
    for (const v of apron.visits) {
      const p = planOf(v)
      expect(doorOf(v, v.parked)).toBe(0)
      expect(doorOf(v, v.leaves)).toBe(0)
      for (const w of p.works) {
        expect(w.from).toBeGreaterThan(v.parked)
        expect(w.from + w.cycle * w.trains).toBeLessThan(v.leaves)
        worked++
      }
    }
    expect(worked).toBeGreaterThan(150)
  })
})

describe('the files of the airport', () => {
  it('has a model for every aircraft, with a mirrored half', () => {
    const names = new Set(craft.names)
    for (const f of night.flights) expect(names.has(f.type.model)).toBe(true)
    const m = craft.names.indexOf('b763') * 3
    const [from, count] = [craft.ranges[m * 2]!, craft.ranges[m * 2 + 1]!]
    let sum = 0
    for (let i = from; i < from + count; i++) sum += craft.position[craft.index[i]! * 4]! - 32768
    expect(Math.abs(sum / count)).toBeLessThan(60)
    // Fewer triangles from level to level.
    for (let k = 0; k < craft.names.length; k++) expect(craft.ranges[(k * 3 + 2) * 2 + 1]!).toBeLessThanOrEqual(craft.ranges[k * 3 * 2 + 1]!)
  })

  it('knows the height of the pavement', () => {
    const h = heightOn(field.ground, 7647, -10500)
    expect(h).not.toBeNull()
    expect(h!).toBeGreaterThan(20)
    expect(h!).toBeLessThan(50)
    expect(field.loops.from.length).toBe(field.stands.length + 1)
  })

  it('shows two white and two red lamps on the right way down', () => {
    const info = index.nights.find((n) => n.flow === 'south')!
    expect(inUse(info, at(23)).length).toBeGreaterThan(0)
    const e = endsOf(field).get('18L')!
    const slope = (deg: number) => {
      const l = lights()
      const back = 3000
      const lamp = field.groups.findIndex(([n]) => n === 'papi_18L')
      expect(lamp).toBeGreaterThanOrEqual(0)
      const y = field.lights[field.groups.slice(0, lamp).reduce((a, g) => a + g[1], 0) * 3 + 1]!
      // The lamps stand some way past the threshold.
      addSlopeLights(l.field, field, { use: ['18L'], level: 1, full: false }, new Vector3(e.x - e.dx * back, y + Math.tan((deg * Math.PI) / 180) * (back + 330), e.z - e.dz * back))
      return l.list.map((s) => (s.color[1] > 0.5 ? 'w' : 'r')).join('')
    }
    expect(slope(3)).toBe('rrww')
    expect(slope(4.2)).toBe('wwww')
    expect(slope(2)).toBe('rrrr')
  })

  it('flashes the masts at night and shows the pads', () => {
    const a = JSON.parse(data('air/lights.json').toString()) as Around
    const l = lights()
    fillAround(l.field, a, { dusk: true, dark: true }, [])
    expect(l.list.length).toBeLessThan(1700)
    expect(l.list.filter((s) => s.period === 2).length).toBeGreaterThan(150)
    for (const s of l.list) {
      expect(Number.isFinite(s.x + s.y + s.z)).toBe(true)
      // The shared clock wraps every eight hours.
      if (s.period) expect((28800 / s.period) % 1).toBe(0)
    }
    fillAround(l.field, a, { dusk: false, dark: false }, [])
    expect(l.list.length).toBeGreaterThan(20)
    expect(l.list.every((s) => s.period === 1.5)).toBe(true)
  })
})
