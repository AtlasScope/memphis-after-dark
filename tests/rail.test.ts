import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { Texture } from 'three'
import { describe, expect, it } from 'vitest'
import { tracks } from '../src/city/crossings'
import { STOCK } from '../src/city/consist'
import { fromLocal, localParts } from '../src/core/time'
import { lengthOfPath, placeOnPath, readNetwork } from '../src/city/network'
import { approaching, arms, bridgeLoad, calls, closing, closings, CROSSINGS, DIAMONDS, doorsOpen, occupied, passages, trainAt, trains, WAYS, WAY_LENGTH, warningOf, type Train } from '../src/city/rail'
import { railChannel } from '../src/city/railChannel'
import { readRailWays } from '../src/city/railWays'
import { running, trolleyNote, trolleys } from '../src/city/trolley'
import { decodeFleet } from '../src/workers/fleet.decode'
import { platformDoors } from '../src/world/trains/doors'
import { dress } from '../src/world/trains/looks'
import { pose, Rail, seat, spot } from '../src/world/trains/ride'
import { Stock } from '../src/world/trains/Stock'

const open = (path: string): ArrayBuffer => {
  const b = gunzipSync(readFileSync(new URL(`../public/data/${path}`, import.meta.url)))
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer
}
const ways = readRailWays(open('rail/ways.bin'))
const MINUTE = 60000
const HOUR = 60 * MINUTE
const DAY = 24 * HOUR
const start = fromLocal(2026, 12, 1)

describe('ways', () => {
  it('are as long as the timetable believes', () => {
    WAYS.forEach((n, i) => expect(Math.abs(lengthOfPath(ways.path(n)) - WAY_LENGTH[i]!), n).toBeLessThan(0.6))
  })

  it('lie on the rails of the streets and of the bridges', () => {
    const net = readNetwork(open('roads/network.bin'))
    const cell = new Map<string, number[]>()
    const at = (e: number, n: number) => `${Math.floor(e / 20)},${Math.floor(n / 20)}`
    const add = (e: number, n: number, up: number) => {
      const k = at(e, n)
      const l = cell.get(k) ?? []
      l.push(e, n, up)
      cell.set(k, l)
    }
    for (let t = 0; t < net.track.count; t++) {
      const p = net.trackPath(t)
      for (let m = 0; m < lengthOfPath(p); m += 1) {
        const q = placeOnPath(p, m)
        if (Math.hypot(q.east, q.north) < 7000) add(q.east, q.north, q.up)
      }
    }
    const bridge = tracks().map((t) => ({ box: [Math.min(...t.points.map((p) => p[0])), Math.max(...t.points.map((p) => p[0]))] as const, points: t.points }))
    let worst = 0
    let sum = 0
    let count = 0
    for (const name of WAYS) {
      const path = ways.path(name)
      for (let m = 0; m < lengthOfPath(path); m += 37) {
        const q = placeOnPath(path, m)
        if (Math.hypot(q.east, q.north) > 6900) continue
        // Within 130 metres of a bridge the rails of the streets still have to be led onto those of the bridge.
        if (bridge.some((b) => q.east > b.box[0] - 130 && q.east < b.box[1] + 130 && q.north < -700 && q.north > -2400)) continue
        let best = 9
        for (let i = -1; i < 2; i++)
          for (let j = -1; j < 2; j++) {
            const l = cell.get(at(q.east + i * 20, q.north + j * 20)) ?? []
            for (let k = 0; k < l.length; k += 3) best = Math.min(best, Math.hypot(Math.max(0, Math.hypot(l[k]! - q.east, l[k + 1]! - q.north) - 0.5), l[k + 2]! - q.up))
          }
        worst = Math.max(worst, best)
        sum += best
        count++
      }
    }
    expect(count).toBeGreaterThan(5000)
    expect(sum / count).toBeLessThan(0.03)
    expect(worst).toBeLessThan(0.6)
  })

  it('carry trains across the river exactly on the tracks of the bridges', () => {
    for (const line of tracks()) {
      const name = line.id === 'frisco' ? 'bnsf>' : line.id === 'harahan-south' ? 'marion-ns>' : 'marion-ns<'
      const path = ways.path(name)
      const total = lengthOfPath(path)
      for (const p of line.points.slice(1, -1)) {
        let best = 9
        for (let m = 0; m < total; m += 200) {
          const q = placeOnPath(path, m)
          if (Math.hypot(q.east - p[0], q.north - p[1]) > 260) continue
          for (let k = m - 210; k < m + 210; k += 0.5) {
            const r = placeOnPath(path, k)
            best = Math.min(best, Math.hypot(Math.max(0, Math.hypot(r.east - p[0], r.north - p[1]) - 0.25), r.up - p[2]))
          }
        }
        expect(best, `${line.id} at ${p}`).toBeLessThan(0.05)
      }
    }
  })
})

describe('trains', () => {
  /** Throws when two trains stand or run on the same rails at a moment; returns how many there are. */
  const apart = (ms: number): number => {
    const grid = new Map<number, number[]>()
    const list = trains(ms)
    list.forEach((t, i) => {
      const name = WAYS[t.way]!
      for (let m = Math.max(0, t.head - t.length); m <= Math.min(t.head, WAY_LENGTH[t.way]!); m += 60) {
        const q = ways.place(name, m)
        const e = Math.floor(q.east / 64)
        const n = Math.floor(q.north / 64)
        for (let a = -1; a < 2; a++)
          for (let b = -1; b < 2; b++) {
            const l = grid.get((e + a) * 4096 + n + b)
            // Cars of two trains closer than 2.7 metres share a track. In one place in Arkansas the map has two tracks 2.8 apart.
            if (l) for (let j = 0; j < l.length; j += 3) if (l[j + 2] !== i && Math.hypot(l[j]! - q.east, l[j + 1]! - q.north) < 2.7) throw new Error(`${t.id} meets ${list[l[j + 2]!]!.id} at ${new Date(ms).toISOString()}`)
          }
        const key = e * 4096 + n
        const l = grid.get(key)
        if (l) l.push(q.east, q.north, i)
        else grid.set(key, [q.east, q.north, i])
      }
    })
    return list.length
  }

  it('never share a stretch of rail, over a month', () => {
    let most = 0
    // Every quarter of an hour through the month, a little later each day, and every other minute of one day.
    for (let d = 0; d < 31; d++) for (let k = 0; k < 96; k++) most = Math.max(most, apart(start + d * DAY + k * 15 * MINUTE + d * 29000))
    for (let ms = start + 23 * DAY; ms < start + 24 * DAY; ms += 2 * MINUTE) apart(ms)
    expect(most).toBeGreaterThan(8)
  }, 120000)

  it('run without jumps, and brake and pull gently', () => {
    const last = new Map<string, Train>()
    const wrong: string[] = []
    for (const from of [start + 6 * HOUR, start + 23 * DAY + 18 * HOUR])
      for (let ms = from; ms < from + 5 * HOUR; ms += 1000) {
        for (const t of trains(ms)) {
          const p = last.get(t.id)
          if (p && ms > from) {
            if (Math.abs(t.head - p.head - (t.speed + p.speed) / 2) > 0.3) wrong.push(`${t.id} jumps`)
            if (Math.abs(t.speed - p.speed) > (t.railroad === 'Amtrak' ? 0.45 : 0.18)) wrong.push(`${t.id} jerks`)
            if (t.head < p.head - 1e-6) wrong.push(`${t.id} rolls back`)
          }
        }
        last.clear()
        for (const t of trains(ms)) last.set(t.id, t)
      }
    expect(wrong.slice(0, 5)).toEqual([])
  }, 120000)

  it('come and go only at the edge of the map or as the same cars in a yard', () => {
    let before = new Map(trains(start).map((t) => [t.id, t]))
    const ends = (t: Train): [number, number, number, number] => {
      const name = WAYS[t.way]!
      const a = ways.place(name, t.head)
      const b = ways.place(name, t.head - t.length)
      return [a.east, a.north, b.east, b.north]
    }
    for (let ms = start + 20000; ms < start + 1.2 * DAY; ms += 20000) {
      const now = new Map(trains(ms).map((t) => [t.id, t]))
      const gone = [...before.values()].filter((t) => !now.has(t.id) && t.head - t.length < WAY_LENGTH[t.way]! - 800)
      const come = [...now.values()].filter((t) => !before.has(t.id) && t.head > 800)
      if (come.length !== gone.length) throw new Error(`a train came or went in view at ${new Date(ms).toISOString()}`)
      for (const t of gone) {
        const [a, b, c, d] = ends(t)
        const other = come.find((o) => {
          const [e, f, g, h] = ends(o)
          return Math.hypot(a - g, b - h) < 3 && Math.hypot(c - e, d - f) < 3
        })
        expect(other, `${t.id} ${WAYS[t.way]} ${new Date(ms).toISOString()}`).toBeDefined()
        expect(other!.consist.cars.map((x) => x.seed)).toEqual(t.consist.cars.map((x) => x.seed).toReversed())
      }
      before = now
    }
  }, 60000)

  it('cross the river as often as the inventory says', () => {
    const list = passages(start, start + 30 * DAY)
    const per = (b: string) => list.filter((p) => p.bridge === b).length / 30
    expect(per('harahan')).toBeGreaterThan(26)
    expect(per('harahan')).toBeLessThan(36)
    expect(per('frisco')).toBeGreaterThan(21)
    expect(per('frisco')).toBeLessThan(29)
  })

  it('are of believable make-up', () => {
    const lengths: number[] = []
    for (let ms = start; ms < start + 10 * DAY; ms += HOUR)
      for (const t of trains(ms)) {
        expect(t.consist.cars.at(-1)!.at + STOCK[t.consist.cars.at(-1)!.type].length).toBeCloseTo(t.length, 3)
        if (t.railroad !== 'Amtrak') lengths.push(t.length)
      }
    lengths.sort((a, b) => a - b)
    const mid = lengths[Math.floor(lengths.length / 2)]!
    expect(mid).toBeGreaterThan(900)
    expect(mid).toBeLessThan(2100)
    expect(lengths.at(-1)!).toBeLessThan(3000)
  })

  it('can be asked for one by one', () => {
    for (const t of trains(start + 5 * HOUR)) expect(trainAt(t.id, start + 5 * HOUR)).toEqual(t)
    expect(trainAt('rail-100-1', start)).toBeNull()
  })
})

describe('streets', () => {
  const day = start + 9 * DAY
  it('are warned 25 to 35 seconds before every train', () => {
    let count = 0
    for (const c of CROSSINGS) {
      expect(warningOf(c.id)).toBeGreaterThanOrEqual(25)
      expect(warningOf(c.id)).toBeLessThanOrEqual(35)
      for (const x of closings(c.id, day, day + DAY)) {
        count++
        expect((x.arrives - x.from) / 1000).toBeCloseTo(warningOf(c.id), 1)
        const t = trainAt(x.train, x.arrives)!
        const met = c.ways.find((w) => w.way === t.way)!
        expect(Math.abs(t.head - met.at)).toBeLessThan(0.5)
        expect(occupied(c.id, x.arrives - 20000)).toBe(true)
        expect(arms(c.id, x.arrives - 8000)).toBeGreaterThan(0.99)
        const out = trainAt(x.train, x.clears)
        if (out) expect(out.head - out.length - met.at).toBeGreaterThan(3)
      }
    }
    expect(count).toBeGreaterThan(300)
  })

  it('are open when no train is near', () => {
    for (const c of CROSSINGS.slice(0, 40))
      for (let ms = day; ms < day + DAY; ms += 7 * MINUTE) {
        const there = trains(ms).some((t) => c.ways.some((w) => w.way === t.way && t.head >= w.at && t.head - t.length <= w.at))
        if (there) expect(occupied(c.id, ms)).toBe(true)
        if (!closing(c.id, ms)) expect(there).toBe(false)
      }
  })

  it('hear long, long, short, long', () => {
    const c = CROSSINGS.find((x) => /union/i.test(x.street) && x.ways.length)!
    const x = closings(c.id, day, day + DAY)[0]!
    let pattern = ''
    for (let s = 20; s > -2; s -= 0.2) pattern += approaching(c.id, x.arrives - s * 1000)?.horn ? 'x' : '.'
    expect(pattern.split(/\.+/).filter(Boolean).map((b) => (b.length > 10 ? 'long' : 'short'))).toEqual(['long', 'long', 'short', 'long'])
  })
})

describe('Amtrak', () => {
  const times = (y: number, m: number, d: number) =>
    calls(fromLocal(y, m, d), fromLocal(y, m, d) + DAY).map((c) => {
      const f = (ms: number) => {
        const p = localParts(ms)
        return `${String(p.hour).padStart(2, '0')}:${String(p.minute).padStart(2, '0')}`
      }
      return `${c.number} ${f(c.arrives)} ${f(c.leaves)}`
    })

  it('keeps the printed times, in winter and in summer', () => {
    expect(times(2026, 12, 22)).toEqual(['59 06:42 06:55', '58 22:25 22:45'])
    expect(times(2026, 7, 22)).toEqual(['59 06:42 06:55', '58 22:25 22:45'])
    expect(times(2026, 12, 24)).toEqual(['59 07:31 07:52', '58 22:25 22:45'])
    expect(times(2027, 2, 2)[0]).toBe('59 04:42 04:55')
  })

  it('stands at the platform with its doors open', () => {
    const c = calls(fromLocal(2026, 12, 22, 20), fromLocal(2026, 12, 23, 1))[0]!
    const mid = (c.opens + c.shuts) / 2
    expect(doorsOpen(mid)?.number).toBe('58')
    expect(doorsOpen(c.arrives - 1000)).toBeNull()
    const t = trains(mid).find((x) => x.number === '58')!
    expect(t.speed).toBe(0)
    expect(t.doing).toBe('boarding')
    const p = ways.place(WAYS[t.way]!, t.head - t.length / 2)
    expect(Math.hypot(p.east - 24.4, p.north + 1552)).toBeLessThan(5)
    // Two sleepers and three coaches open one door each, towards the platform in the east.
    const doors = platformDoors(ways, mid)
    expect(doors.map((d) => d.car)).toEqual([1, 2, 5, 6, 7])
    for (const d of doors) {
      expect(d.open).toBe(1)
      expect(Math.sin(d.heading)).toBeGreaterThan(0.95)
      expect(Math.abs(d.x - 26)).toBeLessThan(3.5)
    }
    const south = calls(fromLocal(2026, 12, 22, 4), fromLocal(2026, 12, 22, 9))[0]!
    expect(platformDoors(ways, (south.opens + south.shuts) / 2).every((d) => Math.sin(d.heading) > 0.95)).toBe(true)
    expect(platformDoors(ways, c.arrives - 1000)).toEqual([])
  })
})

describe('the evening of December 24, 2026', () => {
  it('has a long train on the old bridges when the film looks there, about 10:32 pm', () => {
    const crossing = [-1449, -1814] as const
    const from = (id: string, ms: number) => {
      const t = trainAt(id, ms)
      if (!t || t.head < 0) return Infinity
      const p = ways.place(WAYS[t.way]!, t.head)
      return Math.hypot(p.east - crossing[0], p.north - crossing[1])
    }
    const plan = fromLocal(2026, 12, 24, 22, 32)
    const found: string[] = []
    for (let ms = plan - 100000; ms < plan + 450000; ms += 10000)
      for (const t of trains(ms)) if (t.length >= 250 && from(t.id, ms) < 350) found.push(t.id)
    expect(new Set(found).size).toBeGreaterThan(0)
  })
})

describe('cars', () => {
  const raw = gunzipSync(readFileSync(new URL('../public/data/models/trains.bin', import.meta.url)))
  const data = decodeFleet(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength) as ArrayBuffer)
  const stock = new Stock(data, 256, { channel: 'rail', highShadows: false, detail: 1, letters: new Texture(), graffiti: new Texture() })

  it('have a model, paint, marks and trucks where the timetable expects them', () => {
    const seen = new Set<string>()
    for (let ms = start; ms < start + 12 * DAY; ms += 2 * HOUR)
      for (const t of trains(ms)) {
        const looks = dress(stock, t.consist)
        t.consist.cars.forEach((c, i) => {
          const l = looks[i]!
          if (Math.abs(l.trucks * 2 - STOCK[c.type].trucks) > 0.06) throw new Error(`trucks of ${c.type}`)
          if (l.scheme === 0) throw new Error(`no marks for ${c.type} of ${c.owner}`)
          if (l.paint === 0 && c.owner !== 'UP') throw new Error(`no paint for ${c.type}`)
          seen.add(stock.models[l.model]!)
        })
      }
    // Every model of a car or an engine is met sooner or later.
    const all = stock.models.filter((m) => !/^(mast|machine|arm|truck)/.test(m))
    expect(all.filter((m) => !seen.has(m))).toEqual([])
  })

  it('stand on the rails with both trucks, coupled to each other through the bends', () => {
    const name = 'cn-river>'
    const rail = new Rail(ways.path(name))
    const half = STOCK.autorack.length / 2
    let worst = 0
    for (let m = 20000; m < 30000; m += 13) {
      const a = seat(rail, m, 9.9, pose())
      const b = seat(rail, m - half * 2, 9.9, pose())
      const back = spot(a, 0, 1, half)
      const front = spot(b, 0, 1, -half)
      worst = Math.max(worst, Math.hypot(back[0] - front[0], back[1] - front[1], back[2] - front[2]))
    }
    // Where the line begins to bend, the ends of the longest cars swing out by half a metre, as real ones do.
    expect(worst).toBeLessThan(0.6)
  })
})

describe('the channel', () => {
  const channel = railChannel(ways.masts)
  const eve = fromLocal(2026, 12, 24, 12)

  it('knows a mast for every crossing', () => {
    for (const c of CROSSINGS) {
      const m = ways.masts.filter((q) => q.crossing === c.id)
      expect(m.length, c.street).toBeGreaterThan(0)
      for (const q of m) expect(Math.hypot(q.east - c.east, q.north - c.north), c.street).toBeLessThan(60)
    }
  })

  it('tells of ten to thirty things a day, the same ones however the day is cut', () => {
    const day = channel.happenings!(eve, eve + DAY)
    expect(day.length).toBeGreaterThan(9)
    expect(day.length).toBeLessThan(31)
    expect(new Set(day.map((h) => h.id)).size).toBe(day.length)
    const cut: string[] = []
    for (let ms = eve; ms < eve + DAY; ms += 4 * HOUR) cut.push(...channel.happenings!(ms, ms + 4 * HOUR).map((h) => h.id))
    expect(cut.sort()).toEqual(day.map((h) => h.id).sort())
  })

  it('is busiest when the most trains cross the river', () => {
    let sum = 0
    for (let ms = eve; ms < eve + DAY; ms += 10 * MINUTE) {
      const a = channel.activity(ms)
      expect(a).toBeGreaterThanOrEqual(0)
      expect(a).toBeLessThanOrEqual(1.2)
      sum += a / 144
    }
    expect(sum).toBeGreaterThan(0.2)
    expect(sum).toBeLessThan(0.6)
    expect(channel.readings(eve)).toHaveLength(4)
  })
})

describe('trolleys', () => {
  it('stand in the barn today and say so', () => {
    const ms = fromLocal(2026, 12, 24, 20)
    const list = trolleys(ms)
    expect(list).toHaveLength(4)
    expect(list.every((t) => t.line === 'barn' && t.speed === 0)).toBe(true)
    expect(trolleyNote(ms)).toMatch(/August 18, 2024/)
  })

  it('run on the dates when their lines ran', () => {
    const lines = (y: number, m: number, d: number) => running(fromLocal(y, m, d, 14)).join()
    expect(lines(1992, 6, 1)).toBe('')
    expect(lines(1995, 6, 1)).toBe('main')
    expect(lines(2000, 6, 1)).toBe('main,riverfront')
    expect(lines(2010, 7, 9)).toBe('main,riverfront,madison')
    expect(lines(2014, 5, 1)).toBe('main,riverfront')
    expect(lines(2016, 6, 1)).toBe('')
    expect(lines(2023, 10, 6)).toBe('main')
    expect(lines(2024, 8, 18)).toBe('')
  })

  it('keep their distance from each other and from the trains they cross', () => {
    const noon = fromLocal(2010, 7, 9, 11)
    const from = new Map<string, readonly [number, number]>()
    for (let ms = noon; ms < noon + 5 * HOUR; ms += 2000) {
      const cars = trolleys(ms).map((t) => ({ t, p: ways.place(t.way, t.metres) }))
      for (let i = 0; i < cars.length; i++) {
        const { t, p } = cars[i]!
        const old = from.get(t.id)
        if (old && Math.hypot(old[0] - p.east, old[1] - p.north) > 26) throw new Error(`${t.id} jumps at ${new Date(ms).toISOString()}`)
        from.set(t.id, [p.east, p.north])
        for (let j = 0; j < i; j++) {
          const q = cars[j]!.p
          if (Math.hypot(q.east - p.east, q.north - p.north) < 2.9) throw new Error(`${t.id} touches ${cars[j]!.t.id} at ${new Date(ms).toISOString()}`)
        }
        for (const d of DIAMONDS) if (Math.hypot(d.east - p.east, d.north - p.north) < 6 && closings(d.id, ms, ms + 1).some((c) => c.arrives <= ms && c.clears > ms)) throw new Error(`${t.id} under a train at ${new Date(ms).toISOString()}`)
      }
    }
  }, 60000)
})

describe('bridges', () => {
  it('know what they carry', () => {
    const p = passages(start, start + DAY).find((x) => x.bridge === 'harahan')!
    const on = bridgeLoad((p.from + p.to) / 2).harahan
    expect(on.trains.some((t) => t.id === p.train)).toBe(true)
    expect(on.metres).toBeGreaterThan(50)
    expect(on.tonnes).toBeGreaterThan(50)
  })
})
