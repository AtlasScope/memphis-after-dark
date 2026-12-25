import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { describe, expect, it } from 'vitest'
import { tracks } from '../src/city/crossings'
import { STOCK } from '../src/city/consist'
import { fromLocal, localParts } from '../src/core/time'
import { lengthOfPath, placeOnPath, readNetwork } from '../src/city/network'
import { approaching, arms, bridgeLoad, calls, closing, closings, CROSSINGS, doorsOpen, occupied, passages, trainAt, trains, WAYS, WAY_LENGTH, warningOf, type Train } from '../src/city/rail'
import { readRailWays } from '../src/city/railWays'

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
  it('never share a stretch of rail, over a month', () => {
    // Cars of two trains closer than 2.7 metres share a track. In one place in Arkansas the map has two tracks 2.8 apart.
    const spots = (t: Train): number[] => {
      const name = WAYS[t.way]!
      const out: number[] = []
      for (let m = Math.max(0, t.head - t.length); m <= Math.min(t.head, WAY_LENGTH[t.way]!); m += 60) {
        const q = ways.place(name, m)
        out.push(q.east, q.north)
      }
      return out
    }
    let near = 1e9
    let most = 0
    for (let ms = start; ms < start + 31 * DAY; ms += 2 * MINUTE) {
      const grid = new Map<number, number[]>()
      const list = trains(ms)
      most = Math.max(most, list.length)
      list.forEach((t, i) => {
        const s = spots(t)
        for (let k = 0; k < s.length; k += 2) {
          const e = Math.floor(s[k]! / 64)
          const n = Math.floor(s[k + 1]! / 64)
          for (let a = -1; a < 2; a++)
            for (let b = -1; b < 2; b++) {
              const l = grid.get((e + a) * 4096 + n + b)
              if (l) for (let j = 0; j < l.length; j += 3) if (l[j + 2] !== i) near = Math.min(near, Math.hypot(l[j]! - s[k]!, l[j + 1]! - s[k + 1]!) < 2.7 ? 0 : near)
            }
          const key = e * 4096 + n
          const l = grid.get(key) ?? []
          l.push(s[k]!, s[k + 1]!, i)
          grid.set(key, l)
        }
      })
      if (near === 0) throw new Error(`trains meet at ${new Date(ms).toISOString()}`)
    }
    expect(most).toBeGreaterThan(8)
  }, 120000)

  it('run without jumps, and brake and pull gently', () => {
    const last = new Map<string, Train>()
    for (let ms = start; ms < start + 2 * DAY; ms += 1000) {
      for (const t of trains(ms)) {
        const p = last.get(t.id)
        if (p && p.length) {
          expect(Math.abs(t.head - p.head - (t.speed + p.speed) / 2), t.id).toBeLessThan(0.3)
          expect(Math.abs(t.speed - p.speed), t.id).toBeLessThan(t.railroad === 'Amtrak' ? 0.45 : 0.18)
          expect(t.head).toBeGreaterThanOrEqual(p.head - 1e-6)
        }
      }
      last.clear()
      for (const t of trains(ms)) last.set(t.id, t)
    }
  }, 120000)

  it('come and go only at the edge of the map or as the same cars in a yard', () => {
    let before = new Map(trains(start).map((t) => [t.id, t]))
    const ends = (t: Train): [number, number, number, number] => {
      const name = WAYS[t.way]!
      const a = ways.place(name, t.head)
      const b = ways.place(name, t.head - t.length)
      return [a.east, a.north, b.east, b.north]
    }
    for (let ms = start + 10000; ms < start + 2 * DAY; ms += 10000) {
      const now = new Map(trains(ms).map((t) => [t.id, t]))
      const gone = [...before.values()].filter((t) => !now.has(t.id) && t.head - t.length < WAY_LENGTH[t.way]! - 400)
      const come = [...now.values()].filter((t) => !before.has(t.id) && t.head > 400)
      expect(come.length, new Date(ms).toISOString()).toBe(gone.length)
      for (const t of gone) {
        const [a, b, c, d] = ends(t)
        const other = come.find((o) => {
          const [e, f, g, h] = ends(o)
          return Math.hypot(a - g, b - h) < 3 && Math.hypot(c - e, d - f) < 3
        })
        expect(other, `${t.id} ${WAYS[t.way]} ${new Date(ms).toISOString()}`).toBeDefined()
        expect(other!.consist.cars.map((x) => x.seed)).toEqual(t.consist.cars.map((x) => x.seed).reverse())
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
  })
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
