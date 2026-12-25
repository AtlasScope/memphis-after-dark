/** Road traffic: the numbers behind it, and that the same moment always looks the same. */
import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { describe, expect, it } from 'vitest'
import { fromLocal } from '../src/core/time'
import { lanes } from '../src/city/crossings'
import { DEFAULT_LEVERS, type Levers } from '../src/city/levers'
import { LIGHT, Network, readColumns, readParking } from '../src/city/network'
import { arena, ARENA_CARS, bridgeDemand, bridgeFlow, bprSpeed, crossing, flow, hub, moving, parked, rate, roadChannel, roadClock, roadZone, school, shut, signalDelay, speed, type ParkingUse } from '../src/city/road'
import { hash32 } from '../src/core/random'
import { buildBuses } from '../src/workers/traffic.buses'
import { TRIP, WINDOW, type CoreWindow } from '../src/workers/traffic.core'
import { decodeVehicles } from '../src/workers/traffic.decode'
import { fingerprint } from '../src/workers/traffic.match'
import { densityOf, RibbonMaker } from '../src/workers/traffic.ribbons'
import { buildRides } from '../src/workers/traffic.rides'
import { buildStalls, farOf, useOf, USES } from '../src/workers/traffic.stalls'
import { SEG, TRAIT } from '../src/workers/traffic.rules'
import { buildStreets } from '../src/workers/traffic.streets'
import { buildWide, type WideWindow } from '../src/workers/traffic.wide'
import { createWindows, type Windows } from '../src/workers/traffic.windows'
import { KIND, lengthOf, MODEL, MODELS } from '../src/world/traffic/fleet'
import { glide, nodePlace, nodeRest, nodeTime } from '../src/world/traffic/glide'
import { occupant, stay, Stays } from '../src/world/traffic/stay'

const at = (y: number, m: number, d: number, h: number) => fromLocal(y, m, d, Math.floor(h), Math.round((h % 1) * 60))
const levers = (l: Partial<Levers>): Levers => ({ ...DEFAULT_LEVERS, ...l })
const HOUR = 3600000

describe('road traffic in numbers', () => {
  const thursday = (h: number) => at(2026, 11, 12, h)

  it('fills the bridges as counted', () => {
    let i40 = 0
    let i55 = 0
    for (let h = 0.5; h < 24; h++) {
      i40 += bridgeFlow('i40', 'both', thursday(h)).all
      i55 += bridgeFlow('i55', 'both', thursday(h)).all
    }
    // A November weekday is a little fuller than the average day of 44,000 and 47,000 vehicles.
    expect(i40).toBeGreaterThan(43000)
    expect(i40).toBeLessThan(50000)
    expect(i55).toBeGreaterThan(46000)
    expect(i55).toBeLessThan(53000)
    const night = bridgeFlow('i40', 'both', thursday(2.5))
    expect((night.rigs + night.trucks) / night.all).toBeGreaterThan(0.45)
    const noon = bridgeFlow('i40', 'both', thursday(16.5))
    expect((noon.rigs + noon.trucks) / noon.all).toBeLessThan(0.22)
  })

  it('drives in to work in the morning and out in the evening', () => {
    const [m, e] = [thursday(7.5), thursday(16.8)]
    expect(flow('poplar', 'in', m).all).toBeGreaterThan(1.2 * flow('poplar', 'out', m).all)
    expect(flow('poplar', 'out', e).all).toBeGreaterThan(1.1 * flow('poplar', 'in', e).all)
    expect(flow('poplar', 'in', m).all + flow('poplar', 'out', m).all).toBeCloseTo(flow('poplar', 'both', m).all, 3)
  })

  it('knows the calendar', () => {
    const noon = (y: number, m: number, d: number) => roadClock(at(y, m, d, 12)).day
    expect(noon(2026, 11, 26).holiday).toBe('thanksgiving')
    expect(noon(2023, 11, 23).holiday).toBe('thanksgiving')
    expect(noon(2027, 11, 25).holiday).toBe('thanksgiving')
    expect(noon(2023, 12, 22).holiday).toBe('beforeChristmas')
    expect(noon(2026, 12, 23).holiday).toBe('beforeChristmas')
    expect(noon(2026, 9, 7).holiday).toBe('labor')
    expect(noon(2026, 5, 25).holiday).toBe('memorial')
    expect(noon(2026, 10, 14).school).toBe(true)
    expect(noon(2026, 12, 24).school).toBe(false)
    expect(moving(at(2026, 12, 25, 12))).toBeLessThan(0.85 * moving(at(2026, 12, 15, 12)))
    expect(school(at(2026, 10, 14, 7.5))).toBeGreaterThan(0.9)
    expect(school(at(2026, 7, 14, 7.5))).toBe(0)
  })

  it('changes without jumps, also over midnight', () => {
    for (const p of ['motorway', 'street', 'streetIn', 'trucks'] as const) {
      let before = rate(p, at(2026, 12, 18, 0))
      for (let t = at(2026, 12, 18, 0); t < at(2026, 12, 28, 0); t += 300000) {
        const now = rate(p, t)
        expect(Math.abs(now - before)).toBeLessThan(0.005)
        before = now
      }
    }
  })

  it('tells the summer of 2021 as it was measured', () => {
    const closed = levers({ i40: false })
    const t = (h: number) => at(2021, 5, 19, h)
    let day = 0
    for (let h = 0.5; h < 24; h++) day += bridgeDemand('i55', 'both', t(h), closed).all
    expect(day).toBeGreaterThan(64000) // 67,000 on the average day
    expect(day).toBeLessThan(74000)
    let most = 0
    for (let h = 6; h < 22; h += 0.25) most = Math.max(most, crossing('i55', 'east', t(h), closed).minutes)
    expect(most).toBeGreaterThan(40) // an hour more than usual was published
    expect(most).toBeLessThan(110)
    let later = 0
    for (let h = 6; h < 22; h += 0.25) later = Math.max(later, crossing('i55', 'east', at(2021, 6, 16, h), closed).minutes)
    expect(later).toBeLessThan(most * 0.75)
    expect(bridgeFlow('i40', 'both', t(12), closed).all).toBe(0)
    expect(crossing('i55', 'east', t(4), closed).waiting).toBeLessThan(5)
  })

  it('has no queue at the bridges on an ordinary day', () => {
    for (let h = 0; h < 24; h += 0.5) for (const b of ['i40', 'i55'] as const) for (const s of ['east', 'west'] as const) expect(crossing(b, s, thursday(h)).waiting).toBeLessThan(5)
  })

  it('slows down in bad weather', () => {
    expect(flow('union', 'both', thursday(12), levers({ weather: 'snow' })).all).toBeLessThan(0.65 * flow('union', 'both', thursday(12)).all)
    expect(speed('i240', 'in', thursday(3), levers({ weather: 'rain' }))).toBeLessThan(speed('i240', 'in', thursday(3)))
    expect(bprSpeed(60, 2000, 2000)).toBeCloseTo(60 / 1.15)
    expect(signalDelay(110, 50, 400)).toBeGreaterThan(signalDelay(110, 50, 100))
  })

  it('shuts Riverside Drive on weekend nights since September 2026', () => {
    expect(shut('riverside', at(2026, 12, 18, 23.5))).toBe(true) // Friday
    expect(shut('riverside', at(2026, 12, 21, 3))).toBe(true) // the night after Sunday
    expect(shut('riverside', at(2026, 12, 21, 7))).toBe(false)
    expect(shut('riverside', at(2026, 12, 22, 23.5))).toBe(false)
    expect(shut('riverside', at(2026, 7, 17, 23.5))).toBe(false)
    expect(flow('riverside', 'both', at(2026, 12, 18, 23.5)).all).toBe(0)
  })

  it('empties the arena within an hour, and no more cars leave than came', () => {
    let coming = 0
    let leaving = 0
    let late = 0
    for (let t = at(2026, 12, 29, 12); t < at(2026, 12, 30, 6); t += 60000) {
      const p = arena(t)
      coming += p.coming / 60
      leaving += p.leaving / 60
      if (t > at(2026, 12, 29, 22.6)) late += p.leaving / 60
    }
    expect(coming / ARENA_CARS).toBeCloseTo(1, 1)
    expect(leaving / ARENA_CARS).toBeCloseTo(1, 1)
    expect(late).toBe(0)
    expect(arena(at(2026, 12, 25, 20)).coming).toBe(0)
    expect(arena(at(2026, 12, 25, 18), levers({ event: 'grizzlies' })).coming).toBeGreaterThan(500)
  })

  it('has no night sort after Saturday', () => {
    expect(hub(at(2026, 12, 15, 22.4)).coming).toBeGreaterThan(2000)
    expect(hub(at(2026, 12, 19, 22.4)).coming).toBe(0)
  })

  it('keeps parking between empty and full, without jumps', { timeout: 60000 }, () => {
    const uses: ParkingUse[] = ['office', 'home', 'visit', 'medical', 'shop', 'hotel', 'arena', 'hub']
    for (const use of uses) {
      let before = parked(use, at(2026, 12, 14, 0))
      for (let t = at(2026, 12, 23, 0); t < at(2027, 1, 3, 0); t += 600000) {
        const v = parked(use, t)
        expect(v).toBeGreaterThanOrEqual(0)
        expect(v).toBeLessThanOrEqual(1)
        expect(Math.abs(v - before), `${use} ${new Date(t).toISOString()}`).toBeLessThan(0.2)
        before = v
      }
    }
    expect(parked('office', at(2026, 12, 15, 11))).toBeGreaterThan(0.85)
    expect(parked('office', at(2026, 12, 19, 11))).toBeLessThan(0.25)
  })

  it('reports as a channel, the same however often it is asked', () => {
    const city = { levers: levers({}) }
    const c = roadChannel(city)
    const from = at(2026, 12, 28, 0)
    const a = c.happenings!(from, from + 72 * HOUR)
    expect(a).toEqual(c.happenings!(from, from + 72 * HOUR))
    expect(new Set(a.map((h) => h.id)).size).toBe(a.length)
    expect(a.some((h) => h.id.startsWith('road-arena'))).toBe(true)
    for (const h of a) {
      expect(h.ms).toBeGreaterThanOrEqual(from)
      expect(h.ms).toBeLessThan(from + 72 * HOUR)
      expect(h.title + h.detail).not.toMatch(/undefined|NaN|\u2014/)
    }
    expect(c.activity(at(2026, 12, 15, 16.4))).toBeGreaterThan(0.85)
    expect(c.activity(at(2026, 12, 15, 2.5))).toBeLessThan(0.2)
    for (const l of [{}, { i40: false }, { i40: false, i55: false }, { weather: 'snow' as const }]) {
      Object.assign(city.levers, DEFAULT_LEVERS, l)
      const r = c.readings(at(2026, 12, 15, 16.4))
      expect(r.length).toBeGreaterThan(1)
      expect(r.length).toBeLessThan(5)
      for (const x of r) expect(`${x.value} ${x.note}`).not.toMatch(/undefined|NaN/)
    }
  })
})

const published = (name: string): ArrayBuffer => {
  const raw = readFileSync(new URL(`../public/data/${name}`, import.meta.url))
  const b = raw[0] === 0x1f ? gunzipSync(raw) : raw
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer
}
const once = <T>(make: () => T): (() => T) => {
  let v: { is: T } | null = null
  return () => (v ??= { is: make() }).is
}

const net = once(() => new Network(readColumns(published('roads/network.bin'))))
const routes = once(() => readColumns(published('traffic/routes.bin')))
const streets = once(() => buildStreets(net(), routes(), lanes()))
const fresh = (): Windows => {
  const w = createWindows(net(), streets())
  w.buses = buildBuses(net(), streets(), readColumns(published('traffic/buses.bin'))).scripted
  w.rides = buildRides(streets(), routes()).scripted
  return w
}
const run = <T>(steps: Generator<void, T>): T => {
  for (;;) {
    const r = steps.next()
    if (r.done) return r.value
  }
}
const usual = { levers: DEFAULT_LEVERS, flooded: false }
const indexOf = (ms: number): number => Math.floor(ms / 1000 / WINDOW)
/** Metres of everybody at a sample of a window. */
const places = (w: CoreWindow, sample: number): Map<string, { k: number; metres: number }> => {
  const out = new Map<string, { k: number; metres: number }>()
  for (let k = 0; k < w.count; k++) {
    const j = w.first[k]! + sample - w.begin[k]!
    if (sample >= w.begin[k]! && j < w.first[k + 1]!) out.set(`${w.route[k]} ${w.id[k]}`, { k, metres: w.metres[j]! })
  }
  return out
}
/** The evening peak of a Wednesday in October, across the seam between two blocks of half an hour. */
const peak = indexOf(at(2026, 10, 14, 16.75))
const forward = once(() => {
  const w = fresh()
  return [0, 1, 2, 3, 4].map((i) => run(w.compute(peak + i, usual)))
})
const SLOW = 600000

describe('cars downtown', () => {
  it('has routes, flows and buses for the published network', async () => {
    const own = await fingerprint(net())
    for (const f of ['routes', 'flows', 'buses']) expect(readColumns(published(`traffic/${f}.bin`)).info.network).toBe(own)
  })

  it('shows the same moment again, whichever way the visitor came', { timeout: SLOW }, () => {
    const back = fresh()
    // From tomorrow back to the end of the hour, then to its beginning, as when somebody drags the clock
    run(back.compute(peak + 288, usual))
    for (const i of [4, 1, 3]) {
      const a = forward()[i]!
      const b = run(back.compute(peak + i, usual))
      for (const c of ['id', 'route', 'model', 'trailer', 'begin', 'first', 'metres', 'flags'] as const) expect([i, c, Array.from(a[c]).every((x, k) => x === b[c][k]) && a[c].length === b[c].length]).toEqual([i, c, true])
    }
  })

  it('hands every car over from one window to the next', { timeout: SLOW }, () => {
    const list = forward()
    for (let i = 0; i + 1 < list.length; i++) {
      const a = places(list[i]!, WINDOW)
      const b = places(list[i + 1]!, 0)
      expect(a.size).toBeGreaterThan(1500)
      let lost = 0
      for (const [who, p] of a) {
        const q = b.get(who)
        if (!q) lost++
        else expect(Math.abs(q.metres - p.metres)).toBeLessThan(0.01)
      }
      // Whoever is missing has arrived in this second, or fades where two blocks meet
      expect(lost).toBeLessThan(a.size * 0.02)
    }
  })

  it('never puts one car into another, and queues at red lights', { timeout: SLOW }, () => {
    const s = streets()
    const w = forward()[1]!
    let pairs = 0
    let inside = 0
    for (let t = 1; t < WINDOW; t += 10) {
      const on = new Map<number, { at: number; length: number }[]>()
      for (const { k, metres } of places(w, t).values()) {
        const r = w.route[k]!
        let g = s.segFirst[r]!
        while (g + 1 < s.segFirst[r + 1]! && s.segAt[g + 1]! <= metres) g++
        const piece = s.segPiece[g]!
        if (piece >= s.lanes) continue
        const list = on.get(piece) ?? []
        list.push({ at: s.segFrom[g]! + metres - s.segAt[g]!, length: lengthOf(MODELS[w.trailer[k] || w.model[k]!]!) })
        on.set(piece, list)
      }
      for (const list of on.values()) {
        list.sort((a, b) => a.at - b.at)
        for (let i = 0; i + 1 < list.length; i++, pairs++) if (list[i + 1]!.at - list[i]!.at < list[i + 1]!.length - 0.3) inside++
      }
    }
    expect(pairs).toBeGreaterThan(20000)
    expect(inside / pairs).toBeLessThan(0.002)

    // Nobody crosses a stop line on red, but for those who turn right after a stop
    const { rules } = s
    let green = 0
    let red = 0
    for (let k = 0; k < w.count; k++) {
      const r = w.route[k]!
      const a = w.first[k]!
      const b = w.first[k + 1]!
      for (let g = rules.first[r]!; g < rules.first[r + 1]!; g++) {
        const link = rules.segs[g * SEG.size + SEG.piece]! - rules.blocks
        if (link < 0 || !(rules.traits[link]! & TRAIT.signal) || rules.traits[link]! & TRAIT.right) continue
        const line = rules.segs[g * SEG.size + SEG.at]!
        let j = a
        while (j < b && w.metres[j]! <= line) j++
        if (j === a || j === b) continue
        const f = (line - w.metres[j - 1]!) / Math.max(w.metres[j]! - w.metres[j - 1]!, 1e-6)
        const ms = (w.from + w.begin[k]! + (j - 1 - a) + f) * 1000
        const left = (rules.traits[link]! & TRAIT.left) !== 0
        // A second of doubt: samples are a second apart
        if ([-1000, 0].every((d) => net().light(rules.signal[link]!, rules.axis[link]!, left, ms + d) === LIGHT.red)) red++
        else green++
      }
    }
    expect(green).toBeGreaterThan(1500)
    expect(red / green).toBeLessThan(0.01)
  })

  it('is full at five and nearly empty at three in the morning, and queues do not grow', { timeout: SLOW }, () => {
    const day = forward().map((w) => places(w, 1).size)
    for (const n of day) {
      expect(n).toBeGreaterThan(1800)
      expect(n).toBeLessThan(4200)
    }
    const night = places(run(fresh().compute(indexOf(at(2026, 10, 14, 3.2)), usual)), 1).size
    expect(night).toBeGreaterThan(40)
    expect(night).toBeLessThan(day[0]! * 0.2)
  })

  it('has buses on the timetable: none leaves a stop early, few are late', { timeout: SLOW }, () => {
    const i = indexOf(at(2026, 10, 14, 12))
    const windows = fresh()
    const w = run(windows.compute(i, usual))
    const trips = new Map(windows.buses(w.from - 3600, w.from + WINDOW).map((s) => [s.id, s]))
    let buses = 0
    let stops = 0
    let late = 0
    for (let k = 0; k < w.count; k++) {
      if (!(w.flags[k]! & TRIP.bus)) continue
      buses++
      expect(w.model[k]).toBe(MODEL.citybus)
      const s = trips.get(w.id[k]!)!
      expect(s.kind).toBe(KIND.bus)
      const a = w.first[k]!
      for (const stop of s.stops) {
        if (!(w.metres[a]! < stop.at - 5) || !(w.metres[w.first[k + 1]! - 1]! > stop.at + 5)) continue
        let j = a
        while (w.metres[j]! < stop.at + 2) j++
        const left = w.from + w.begin[k]! + j - a
        expect(left).toBeGreaterThan(stop.leaves - 1)
        stops++
        late += Math.max(0, left - stop.leaves)
      }
    }
    expect(buses).toBeGreaterThan(5)
    expect(stops).toBeGreaterThan(10)
    expect(late / stops).toBeLessThan(150)
  })

  it('lets carriages and pedicabs rest at their stands on a Friday evening', { timeout: SLOW }, () => {
    const windows = fresh()
    // The windows before and after 19:25, when a round is over and the next one has not begun
    const i = indexOf(at(2026, 10, 16, 19 + 20 / 60))
    const [a, b] = [i, i + 1].map((k) => run(windows.compute(k, usual))) as [CoreWindow, CoreWindow]
    const found: number[] = []
    const next = places(b, 0)
    for (const [who, { k, metres }] of places(a, WINDOW)) {
      if (a.model[k] !== MODEL.carriage && a.model[k] !== MODEL.pedicab) continue
      found.push(a.model[k]!)
      expect(metres - a.metres[a.first[k]! + WINDOW - 30 - a.begin[k]!]!).toBeLessThan(0.2)
      const there = next.get(who)
      expect(Math.abs((there?.metres ?? Infinity) - metres)).toBeLessThan(0.5)
    }
    expect(found.sort((p, q) => p - q)).toEqual([MODEL.carriage, MODEL.carriage, MODEL.pedicab, MODEL.pedicab])
  })

  it('sends nobody over a closed bridge, and lets them queue before the other', { timeout: SLOW }, () => {
    const s = streets()
    const bridges = lanes()
    const w = run(fresh().compute(peak, { levers: levers({ i40: false }), flooded: false }))
    const over: Record<string, number> = { hernando_de_soto: 0, memphis_arkansas: 0 }
    let waiting = 0
    const p = places(w, 150)
    for (const { k, metres } of p.values()) {
      const r = w.route[k]!
      let g = s.segFirst[r]!
      let until = Infinity
      while (g + 1 < s.segFirst[r + 1]! && s.segAt[g + 1]! <= metres) g++
      for (let h = g; h < s.segFirst[r + 1]!; h++) {
        const l = s.street[s.segPiece[h]!]!
        if (l >= 0) continue
        until = Math.min(until, s.segAt[h]! - metres)
        const { bridge } = bridges[-1 - l]!
        // The approaches of a closed bridge still serve those who stay in town
        if (h === g && Math.ceil(s.routes.bridge[r]! / 2) === (bridge === 'hernando_de_soto' ? 1 : 2)) over[bridge] = (over[bridge] ?? 0) + 1
      }
      const j = w.first[k]! + 150 - w.begin[k]!
      if (until > 0 && until < 2500 && w.metres[j + 5]! - w.metres[j]! < 25) waiting++
    }
    expect(over.hernando_de_soto).toBe(0)
    expect(over.memphis_arkansas).toBeGreaterThan(60)
    expect(waiting).toBeGreaterThan(80)
  })
})

describe('the wide city', () => {
  const wide = once(() => buildWide(net(), readColumns(published('traffic/flows.bin')), { classes: 9, keep: 1 }))
  const i = Math.floor(at(2026, 10, 14, 16) / 1000 / WINDOW)
  const two = once(() => [run(wide().compute(i, DEFAULT_LEVERS)), run(wide().compute(i + 1, DEFAULT_LEVERS))] as const)
  /** Metre of everybody at second t of a window. */
  const all = (w: WideWindow, t: number): Map<string, number> => {
    const out = new Map<string, number>()
    for (let r = 0; r < w.rows.length; r += 4) {
      const n = (w.rows[r]! >>> 16) & 31
      const f = w.rows[r + 1]!
      for (let k = 0; k < n; k++) {
        const p = w.nodes[f + k]!
        const q = w.nodes[f + k + 1]!
        const from = nodeTime(p)
        const to = nodeTime(q)
        if (t < from || t > to || to <= from) continue
        const { first, step, points } = wide().strands
        const a = w.rows[r]! & 0xffff
        const m = nodePlace(p) + glide(t - from, to - from, nodePlace(q) - nodePlace(p), nodeRest(p), nodeRest(q))
        // Where a street carries less than its busiest part some of them have turned off
        const share = points[(first[a]! + Math.min(Math.floor(m / step[a]!), first[a + 1]! - first[a]! - 1)) * 4 + 3]!
        if ((w.rows[r + 2]! & 0xffff) / 65536 < share) out.set(`${a} ${w.rows[r + 3]! & 0xffffff}`, m)
        break
      }
    }
    return out
  }

  it('is a carpet of moving cars that goes on from one window to the next', { timeout: SLOW }, () => {
    const [a, b] = two()
    const p = all(a, WINDOW - 0.001)
    const q = all(b, 0)
    expect(p.size).toBeGreaterThan(30000)
    let same = 0
    let known = 0
    for (const [who, m] of p) {
      const n = q.get(who)
      if (n === undefined) continue
      known++
      if (Math.abs(n - m) < 3) same++
    }
    expect(known / p.size).toBeGreaterThan(0.97)
    expect(same / known).toBeGreaterThan(0.97)
  })

  it('answers the same for the same window', { timeout: SLOW }, () => {
    const again = run(wide().compute(i, DEFAULT_LEVERS))
    const [a] = two()
    expect(again.rows.length).toBe(a.rows.length)
    expect(again.rows.every((x, k) => x === a.rows[k])).toBe(true)
    expect(again.nodes.every((x, k) => x === a.nodes[k])).toBe(true)
  })

  it('draws as many vehicles into the lines of light as there are on the road', { timeout: SLOW }, () => {
    const maker = new RibbonMaker()
    maker.outside(wide().strands, 0.25)
    const lines = maker.done()
    expect(lines.count).toBeGreaterThan(50000)
    // What makes a line shine is how many vehicles are on each metre of it: all together those that the other picture has
    const place = new Float32Array(lines.points.buffer)
    let sum = 0
    for (let k = 0; k + 1 < lines.count; k++) {
      const w = lines.points[k * 4 + 3]!
      if (w & 1) sum += densityOf(w) * Math.hypot(place[k * 4 + 4]! - place[k * 4]!, place[k * 4 + 5]! - place[k * 4 + 1]!, place[k * 4 + 6]! - place[k * 4 + 2]!)
    }
    const cars = sum * rate('street', i * WINDOW * 1000)
    const [a] = two()
    const there = all(a, 1).size
    expect(cars / there).toBeGreaterThan(0.6)
    expect(cars / there).toBeLessThan(1.5)
  })
})

describe('cars that stand', () => {
  it('fills car parks as the hour says, without a rush', () => {
    const s = new Stays()
    for (const [name, h] of [['office', 11], ['shop', 15], ['home', 23], ['visit', 21]] as const) {
      const u = USES.indexOf(name)
      const count = (ms: number): number => {
        s.update(ms, DEFAULT_LEVERS, roadZone(ms), 3)
        let n = 0
        for (let k = 0; k < 20000; k++) {
          occupant(s, u, ((k % 32) + 0.5) / 32, hash32(k + 1))
          n += stay.shown
        }
        return n / 20000
      }
      const ms = at(2026, 10, 14, h)
      expect(Math.abs(count(ms) - parked(name, ms, DEFAULT_LEVERS))).toBeLessThan(0.06)
    }
  })

  it('has a stall for each of them, sorted so that a picture finds its own quickly', () => {
    const s = buildStalls(readColumns(published('traffic/lots.bin')), readParking(published('roads/parking.bin')))
    expect(s.count).toBeGreaterThan(100000)
    expect(s.count).toBeLessThan(600000)
    let sum = 0
    for (let b = 0; b < s.blocks.length; b += 2) {
      for (let c = s.blocks[b]!; c < s.blocks[b]! + s.blocks[b + 1]!; c++) {
        sum += s.cells[c * 2 + 1]!
        const away = Math.hypot(s.spheres[c * 4]! - s.around[b * 2]!, s.spheres[c * 4 + 1]! - s.around[b * 2 + 1]!, s.spheres[c * 4 + 2]! - s.around[b * 2 + 2]!)
        expect(away).toBeLessThan(s.around[b * 2 + 3]! + 1)
      }
    }
    expect(sum).toBe(s.count)
    for (let k = 0; k < s.count; k += 997) {
      expect(useOf(s.data[k * 4 + 3]!)).toBeLessThan(USES.length)
      expect(farOf(s.data[k * 4 + 3]!)).toBeLessThan(1)
    }
  })
})

describe('vehicles', () => {
  it('come in the sizes that the simulation counts on', () => {
    const v = decodeVehicles(published('models/vehicles.bin'))
    expect(v.models.length).toBe(MODELS.length)
    MODELS.forEach((m, i) => {
      if (['tractor', 'dryvan', 'reefer', 'flatbed', 'tank', 'container'].includes(m)) return
      expect([m, Math.abs(v.models[i]!.size[0] - lengthOf(m)) < 0.12]).toEqual([m, true])
    })
  })
})
