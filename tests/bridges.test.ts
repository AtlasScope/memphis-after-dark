import { existsSync, readFileSync, statSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { describe, expect, it } from 'vitest'
import { fromLocal, localParts } from '../src/core/time'
import { archAt, describeLights, dimmedBy, dimmers, HARAHAN_LEDS, lightAt, M_LEDS, nextShow, nightOf, programmeAt, themeOf } from '../src/city/bridgeLights'
import { clearanceOf, clearances, deckAt, footAt, lanes, lengthOf, paths, placeOn, spans, tracks, trams } from '../src/city/crossings'
import { decodeBridges, TABLE_WIDTH } from '../src/workers/bridges.decode'
import { tramPose, tramRuns } from '../src/world/Bridges'

const at = (y: number, m: number, d: number, h: number, min = 0, s = 0) => fromLocal(y, m, d, h, min, s)
const color = (bridge: 'm' | 'harahan', ms: number, x: number, y: number) => {
  const o: [number, number, number] = [0, 0, 0]
  lightAt(programmeAt(bridge, ms), x, y, o)
  return o
}

/** The colours of several places at one moment. */
function colors(bridge: 'm' | 'harahan', ms: number, places: number[], height: (x: number) => number): number[][] {
  const p = programmeAt(bridge, ms)
  return places.map((x) => {
    const o: [number, number, number] = [0, 0, 0]
    lightAt(p, x, height(x), o)
    return [...o]
  })
}

describe('the light shows', () => {
  it('start every half hour from sundown and end with the show at 10:30 pm', () => {
    const night = nightOf(at(2026, 6, 20, 21))
    const clock = night.shows.map((ms) => localParts(ms)).map((p) => `${p.hour}:${String(p.minute).padStart(2, '0')}`)
    expect(clock).toEqual(['20:30', '21:00', '21:30', '22:00', '22:30'])
    expect(localParts(night.from).hour).toBe(20)
    expect(programmeAt('m', at(2026, 6, 20, 13)).kind).toBe('dark')
    expect(programmeAt('m', at(2026, 6, 20, 21, 4)).kind).toBe('show')
    expect(programmeAt('m', at(2026, 6, 20, 21, 20)).kind).toBe('still')
    expect(programmeAt('m', at(2026, 6, 20, 22, 36)).kind).toBe('show')
    // In one colour until dawn, as the Light List says and a traffic camera saw
    expect(programmeAt('m', at(2026, 6, 20, 23, 30)).kind).toBe('still')
    expect(programmeAt('m', at(2026, 6, 21, 4, 30)).kind).toBe('still')
    expect(localParts(night.until).hour).toBe(5)
    expect(programmeAt('m', at(2026, 6, 21, 6)).kind).toBe('dark')
    expect(nextShow(at(2026, 6, 20, 21, 5))).toBe(at(2026, 6, 20, 21, 30))
    expect(nextShow(at(2026, 6, 20, 23))).toBe(at(2026, 6, 21, 20, 30))
  })

  it('give way to a pilot who clicks three times', () => {
    const call = at(2026, 6, 20, 23)
    dimmers.m = (ms) => dimmedBy('m', call, ms)
    dimmers.harahan = (ms) => dimmedBy('harahan', call, ms)
    const level = (bridge: 'm' | 'harahan', minutes: number) => programmeAt(bridge, call + minutes * 60000).level
    expect([-1, 5, 14, 16].map((t) => level('m', t))).toEqual([1, 0, 0, 1])
    expect([-1, 5, 29, 31].map((t) => level('harahan', t))).toEqual([1, 0.5, 0.5, 1])
    delete dimmers.m
    delete dimmers.harahan
  })

  it('show the colour that was seen on Christmas Eve of 2026', () => {
    const p = programmeAt('m', at(2026, 12, 25, 6, 34))
    expect(p.kind).toBe('still')
    expect(p.level).toBe(1)
    expect(p.theme.basis).toBe('observed')
    const [r, g, b] = p.theme.wash
    expect(b > r && r > g).toBe(true)
  })

  it('begin early in winter', () => {
    const p = localParts(nightOf(at(2026, 12, 24, 19)).shows[0]!)
    expect(p.hour).toBe(17)
  })

  it('follow the history of the lamps', () => {
    expect(programmeAt('m', at(1980, 7, 1, 21, 45)).kind).toBe('dark')
    expect(programmeAt('m', at(1995, 7, 1, 21, 45)).kind).toBe('bulbs')
    expect(programmeAt('harahan', at(1995, 7, 1, 21, 45)).kind).toBe('dark')
    expect(programmeAt('harahan', HARAHAN_LEDS + 9 * 3600000).kind).not.toBe('dark')
    expect(programmeAt('m', M_LEDS - 15 * 3600000).kind).toBe('bulbs')
    expect(programmeAt('m', at(2018, 10, 27, 20, 3)).kind).toBe('show')
    // In the first months only on the hour
    expect(programmeAt('m', at(2018, 11, 10, 19, 33)).kind).toBe('still')
  })

  it('are the same whenever they are asked for', () => {
    const moments = [at(2026, 7, 4, 21, 2, 7), at(2025, 2, 1, 20, 31, 40), at(2026, 7, 4, 21, 2, 7), at(2024, 12, 25, 18, 6, 1)]
    const first = moments.map((ms) => color('m', ms, 0.31, 0.05))
    const back = moments.toReversed().map((ms) => color('m', ms, 0.31, 0.05))
    expect(back.toReversed()).toEqual(first)
    expect(first[0]).toEqual(first[2])
  })

  it('stay within what the lamps can do and pass from one figure to the next without a break', () => {
    let out = 0
    let gap = 0
    for (const [y, m, d] of [[2026, 7, 4], [2026, 3, 11], [2026, 6, 9]] as const) {
      const start = at(y, m, d, 21)
      for (let t = 0; t <= 600; t += 1.5) for (const c of colors('m', start + t * 1000, [0, 0.4, 0.77, 1], () => 0.06).flat()) if (!(c >= 0 && c <= 1)) out++
      for (let t = 0; t <= 600; t += 48) {
        const [before, after] = [-1, 1].map((e) => colors('m', start + t * 1000 + e, [0.1, 0.4, 0.77], () => 0.06).flat()) as [number[], number[]]
        gap = Math.max(gap, ...after.map((c, k) => Math.abs(c - before[k]!)))
      }
    }
    expect(out).toBe(0)
    expect(gap).toBeLessThan(0.05)
  })

  it('never flash as a whole: at most three times in a second, by the measure of WCAG 2.3.1', () => {
    const places = Array.from({ length: 12 }, (_, i) => (i + 0.5) / 12)
    for (const [y, m, d] of [[2026, 7, 4], [2026, 6, 9]] as const) {
      let extreme = 0
      let rising = true
      const turns: number[] = []
      for (let i = 0; i <= 600 * 12; i++) {
        const ms = at(y, m, d, 21) + i * 1000 / 12
        const all = [...colors('m', ms, places, (x) => archAt(x, true)), ...colors('m', ms, places, (x) => archAt(x, false))]
        const light = all.reduce((s, [r, g, b]) => s + 0.2126 * r! + 0.7152 * g! + 0.0722 * b!, 0) / all.length
        if (rising ? light > extreme : light < extreme) extreme = light
        else if (Math.abs(light - extreme) >= 0.1) {
          rising = !rising
          extreme = light
          turns.push(i / 12)
        }
      }
      expect(turns.filter((t, i) => (turns[i + 6] ?? Infinity) - t < 1)).toEqual([])
    }
  }, 60000)

  it('know the calendar', () => {
    expect(themeOf(at(2026, 7, 4, 22)).name).toBe('Independence Day')
    expect(themeOf(at(2026, 7, 5, 1)).name).toBe('Independence Day')
    expect(themeOf(at(2026, 2, 17, 20)).name).toBe('Mardi Gras')
    expect(themeOf(at(2025, 3, 4, 20)).name).toBe('Mardi Gras')
    expect(themeOf(at(2026, 1, 19, 20)).name).toBe('Martin Luther King Jr. Day')
    expect(themeOf(at(2026, 12, 5, 20)).name).toBe('St. Jude Memphis Marathon')
    expect(themeOf(at(2026, 3, 11, 20), 'grizzlies').basis).toBe('simulated')
    expect(describeLights(at(2026, 7, 4, 21, 2))?.text).toContain('Independence Day')
    expect(describeLights(at(2026, 7, 4, 12))).toBeNull()
  })

  it('can be lowered for a train', () => {
    const ms = at(2026, 6, 20, 21, 20)
    dimmers.harahan = () => 0.2
    expect(programmeAt('harahan', ms).level).toBeCloseTo(0.2)
    expect(programmeAt('m', ms).level).toBe(1)
    delete dimmers.harahan
    expect(programmeAt('harahan', ms).level).toBe(1)
  })
})

describe('the tram to Mud Island', () => {
  const metres = (car: number, ms: number) => {
    const p = tramPose(car, ms)
    const line = trams()[car]!
    let best = 0
    for (let m = 0, near = Infinity; m <= lengthOf(line); m += 0.5) {
      const q = placeOn(line, m)
      const d = Math.hypot(q.east - p.x, -q.north - p.z)
      if (d < near) [near, best] = [d, m]
    }
    return best / lengthOf(line)
  }

  it('ran on summer days until 2018 and rests in its stations since', () => {
    expect(tramRuns(at(2015, 7, 11, 13))).toBe(true)
    expect(tramRuns(at(2015, 7, 13, 13))).toBe(false) // a Monday
    expect(tramRuns(at(2015, 1, 10, 13))).toBe(false)
    expect(tramRuns(at(2026, 7, 11, 13))).toBe(false)
    // As in the photograph of November 2008: the southern car at Front Street
    expect(metres(0, at(2008, 11, 8, 14))).toBeGreaterThan(0.97)
    expect(metres(1, at(2008, 11, 8, 14))).toBeLessThan(0.03)
  })

  it('has two cars that balance each other and never jump', () => {
    const before = [tramPose(0, at(2015, 7, 11, 9, 59)), tramPose(1, at(2015, 7, 11, 9, 59))]
    let passed = 0
    for (let s = -60; s < 7 * 3600 + 60; s += 3) {
      const ms = at(2015, 7, 11, 10) + s * 1000
      for (const car of [0, 1]) {
        const p = tramPose(car, ms)
        const old = before[car]!
        expect(Math.hypot(p.x - old.x, p.z - old.z)).toBeLessThan(3 * 3.4)
        expect(p.speed).toBeLessThan(3.3)
        before[car] = p
      }
      if (Math.hypot(before[0]!.x - before[1]!.x, before[0]!.z - before[1]!.z) < 10) passed++
      if (s % 1500 === 0) expect(metres(0, ms) + metres(1, ms)).toBeCloseTo(1, 1)
    }
    // Some hundred times a day they pass each other in the middle
    expect(passed).toBeGreaterThan(80)
  })
})

describe('lines over the bridges', () => {
  it('make a road network that joins up', () => {
    const all = new Map(lanes().map((l) => [l.id, l]))
    expect(lanes('memphis_arkansas')).toHaveLength(4)
    for (const l of lanes()) {
      expect(l.width).toBeGreaterThan(3)
      expect(lengthOf(l)).toBeGreaterThan(90)
      for (const id of l.next) {
        const n = all.get(id)!
        const a = placeOn(l, lengthOf(l))
        const b = placeOn(n, 0)
        expect(Math.hypot(a.east - b.east, a.north - b.north), `${l.id} to ${id}`).toBeLessThan(9)
        expect(Math.abs(a.up - b.up), `${l.id} to ${id}`).toBeLessThan(0.7)
        expect(Math.cos(a.heading - b.heading), `${l.id} to ${id}`).toBeGreaterThan(0.95)
      }
    }
  })

  it('climb no steeper than roads and rails do', () => {
    for (const l of [...lanes(), ...tracks(), ...paths(), ...trams()]) {
      const steep = l.id.startsWith('i') ? 0.09 : l.id === 'big-river-crossing' ? 0.1 : 0.02
      for (let m = 0; m < lengthOf(l); m += 5) expect(Math.abs(placeOn(l, m).slope), l.id).toBeLessThan(steep)
    }
  })

  it('carry the tracks from Memphis to Arkansas side by side', () => {
    const [a, b] = tracks('harahan')
    const p = placeOn(a!, 500)
    const q = placeOn(b!, 500)
    expect(Math.hypot(p.east - q.east, p.north - q.north)).toBeGreaterThan(3.8)
    expect(Math.hypot(p.east - q.east, p.north - q.north)).toBeLessThan(4.9)
    expect(placeOn(a!, 1500).east).toBeLessThan(placeOn(a!, 0).east)
  })

  it('tell the height of the deck to whoever stands on it', () => {
    for (const l of [...lanes(), ...tracks(), ...paths()]) {
      for (let m = 5; m < lengthOf(l) - 5; m += 40) {
        const p = placeOn(l, m)
        const h = deckAt(p.east, p.north, p.up + 1.7)
        expect(h, `${l.id} at ${m}`).not.toBeNull()
        expect(Math.abs(h! - p.up), `${l.id} at ${m}`).toBeLessThan(0.45)
      }
    }
    // Between the lanes, below the bridge, and beside it
    expect(deckAt(0, 897.9, 45)).toBeGreaterThan(38)
    expect(deckAt(0, 897.9, 12)).toBeNull()
    expect(deckAt(0, 870)).toBeNull()
  })

  it('tell people on foot how far they can walk', () => {
    for (const l of paths()) {
      for (let m = 5; m < lengthOf(l) - 5; m += 25) {
        const p = placeOn(l, m)
        const aside = (d: number) => footAt(p.east + d * Math.cos(p.heading), p.north - d * Math.sin(p.heading), p.up + 1)
        const edge = l.width / 2
        const bend = Math.cos(placeOn(l, m + 3).heading - placeOn(l, m - 3).heading) < 0.98 // the sides of a corner lie elsewhere
        for (const d of bend ? [0] : [0, edge - 0.45, 0.45 - edge]) expect(Math.abs((aside(d) ?? 99) - p.up), `${l.id} at ${m}, ${d} aside`).toBeLessThan(0.1)
        for (const d of bend ? [] : [edge, -edge]) expect(aside(d), `${l.id} at ${m}, on the railing`).toBeNull()
      }
    }
    // Nobody walks on the interstate
    for (const l of lanes()) {
      const p = placeOn(l, lengthOf(l) / 2)
      expect(footAt(p.east, p.north), l.id).toBeNull()
    }
  })

  it('leave less room for boats when the river rises', () => {
    const low = clearances(() => -3)
    const high = clearances(() => 14.84)
    expect(low).toHaveLength(spans().length)
    low.forEach((c, i) => expect(c.metres - high[i]!.metres).toBeCloseTo(17.84))
    // The steel of the three old bridges hangs where the Coast Guard's list says, to a hand's breadth
    for (const id of ['harahan', 'frisco', 'memphis_arkansas'] as const) {
      const c = clearanceOf(id, () => 0)
      expect(c.span.name).toBe('east span')
      expect(Math.abs(c.feet - c.official!), id).toBeLessThan(0.4)
    }
    // Under the M there is more room than the list promises
    const m = clearanceOf('hernando_de_soto', () => 3.048)
    expect(m.official).toBeCloseTo(98.7)
    expect(m.feet - m.official!).toBeGreaterThan(5)
    expect(m.feet - m.official!).toBeLessThan(10)
  })
})

const file = 'public/data/models/bridges.bin'
describe.skipIf(!existsSync(file))('bridges.bin', () => {
  const raw = gunzipSync(readFileSync(file))
  const f = decodeBridges(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength) as ArrayBuffer)
  const { head } = f

  it('stays small', () => {
    expect(statSync(file).size).toBeLessThan(3e6)
    const large = f.solids.reduce((s, m) => s + m.coarse / 3, 0)
    // From afar: decks and piers, and two triangles for every main member, brace and minor part
    const strips = head.blocks.reduce((s, b) => s + 2 * (b[9]! + b[10]! + b[11]!), 0)
    expect(large + strips).toBeLessThan(150000)
  })

  it('holds sound bars', () => {
    expect(f.table.length).toBe(f.rows * TABLE_WIDTH * 4)
    expect(head.blocks.reduce((s, b) => s + b.slice(9, 15).reduce((p, q) => p + q, 0), 0)).toBe(head.bars)
    const g = new Float32Array(f.table.buffer)
    let i = 0
    let shortest = Infinity
    let longest = 0
    let wrong = 0
    for (const b of head.blocks) {
      for (const end = i + b.slice(9, 15).reduce((p, q) => p + q, 0); i < end; i++) {
        const length = Math.hypot(g[i * 12 + 4]! - g[i * 12]!, g[i * 12 + 5]! - g[i * 12 + 1]!, g[i * 12 + 6]! - g[i * 12 + 2]!)
        shortest = Math.min(shortest, length)
        longest = Math.max(longest, length)
        const inside = Math.hypot(f.place[i * 4]! - b[3]!, f.place[i * 4 + 1]! - b[4]!, f.place[i * 4 + 2]! - b[5]!) < b[6]! + 0.1
        const painted = (f.table[i * 12 + 8]! >>> 8 & 255) < head.paints.length
        if (!(Math.abs(f.place[i * 4 + 3]! * 2 - length) < 0.01 && inside && painted)) wrong++
      }
    }
    expect(shortest).toBeGreaterThan(0.01)
    expect(longest).toBeLessThan(180)
    expect(wrong).toBe(0)
  })

  // Strips write no depth, so the order in which they are drawn decides whether rails lie on their ties or under them
  it('knows what lies on what in the decks of the railway bridges', () => {
    const rail = [0, 0, 0, 0, 0, 0, 0, 0]
    let strays = 0
    let i = 0
    for (const b of head.blocks) {
      const channel = head.zones[b[15]!]![1]
      for (const end = i + b.slice(9, 15).reduce((p, q) => p + q, 0); i < end; i++) {
        const layer = f.layer[i]!
        const north = f.place[i * 4 + 2]! < 600
        if (north !== (layer === 7)) strays++
        if (channel === 2) rail[layer]!++
      }
    }
    expect(strays).toBe(0)
    // Floor beams, stringers, ties, what is fixed to them, boards, rails
    for (let l = 1; l <= 6; l++) expect(rail[l]!, `layer ${l}`).toBeGreaterThan(100)
    expect(rail[3]!).toBeGreaterThan(rail[2]!)
  })

  it('holds sound solids', () => {
    for (const s of f.solids) {
      const n = s.position.length / 3
      expect(s.index.reduce((a, b) => Math.max(a, b), 0)).toBeLessThan(n)
      expect(s.position.every(Number.isFinite)).toBe(true)
      expect(s.coarse % 3).toBe(0)
      expect(s.coarse).toBeLessThanOrEqual(s.index.length)
      let wrong = 0
      for (let i = 0; i < n; i++) {
        const deck = (s.look[i * 4]! & 15) === 2 || (s.look[i * 4]! & 15) === 3
        if (s.look[i * 4 + 1]! >= (deck ? head.layouts.length : head.paints.length)) wrong++
      }
      expect(wrong).toBe(0)
    }
  })

  it('hangs a round globe at every lamp of the walkway to Mud Island', () => {
    // As turnGlobe in bridge.globe.glsl finds the middle of a ball again: any dent would show there
    const seen = new Map<string, number>()
    for (const s of f.solids) {
      for (let i = 0; i < s.look.length; i += 4) {
        if ((s.look[i]! & 15) !== 12) continue
        const a = s.normal[i]! / 127
        const b = s.normal[i + 1]! / 127
        const y = 1 - Math.abs(a) - Math.abs(b)
        const fold = Math.max(-y, 0)
        const n = [a + (a >= 0 ? -fold : fold), y, b + (b >= 0 ? -fold : fold)]
        const size = Math.hypot(...n)
        const middle = n.map((v, k) => (Math.floor((s.position[(i / 4) * 3 + k]! - (v / size) * 0.21) * 20 + 0.5) / 20).toFixed(2)).join()
        seen.set(middle, (seen.get(middle) ?? 0) + 1)
      }
    }
    const lamps = head.lights.filter((l) => l[0] === 'globe').map((l) => [l[1], l[2], l[3]].map((v) => v.toFixed(2)).join())
    expect(lamps.length).toBeGreaterThan(90)
    expect([...seen.keys()].sort()).toEqual(lamps.sort())
    expect(new Set(seen.values())).toEqual(new Set([33]))
  })

  it('has a picture for every sign', () => {
    for (const [name] of head.signs) expect(head.atlas!.at[name], name).toBeDefined()
    expect(f.atlas!.length).toBe(head.atlas!.width * head.atlas!.height * 4)
  })
})
