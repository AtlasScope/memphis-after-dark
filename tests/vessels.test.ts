import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { beforeAll, describe, expect, it } from 'vitest'
import { City } from '../src/city/City'
import { openingMoment } from '../src/city/evening'
import { M_BRIDGE_ROOM, riverChannel } from '../src/city/river'
import { usualStage } from '../src/city/stage'
import { formatDate, fromLocal, localHour } from '../src/core/time'
import { berthAt, GANGWAY, landingAt } from '../src/sim/landing'
import { fix, recordedAt, Traffic, waterShares, type Boat, type Choice, type DayEntry, type DayFile, type RiverIndex } from '../src/sim/river'
import { buildTow, PITCH } from '../src/sim/tow'
import { decodeFleet } from '../src/workers/fleet.decode'
import { Extras } from '../src/world/vessels/extras'
import type { LightField, LightSpec } from '../src/render/Lights'
import type { Fleet } from '../src/world/vessels/Fleet'
import { running, type Duty } from '../src/world/vessels/lamps'
import type { Names } from '../src/world/vessels/names'
import type { Hull, Spot, Yard } from '../src/world/vessels/Yard'

const data = (path: string) => readFileSync(new URL(`../public/data/${path}`, import.meta.url))
let traffic: Traffic

beforeAll(() => {
  const index = JSON.parse(data('river/index.json').toString()) as RiverIndex
  traffic = new Traffic(index)
  for (const d of index.days) traffic.put(JSON.parse(gunzipSync(data(`river/${d.file}`)).toString()) as DayFile)
})
const choose = (ms: number, closed = false) => traffic.choose(ms, closed, openingMoment, usualStage)
/** A moment of a recorded day itself. */
const on = (entry: DayEntry, t: number): Choice => ({ entry, t, exact: true, loop: false, day: entry.day, water: entry.stage })

/** An outline from above: its middle, heading, half length and half width. */
type Box = readonly [e: number, n: number, h: number, l: number, w: number]

/** How deep two outlines stand in each other, metres; negative while there is room between them. */
function overlap(a: Box, b: Box): number {
  let least = Infinity
  for (const h of [a[2], a[2] + Math.PI / 2, b[2], b[2] + Math.PI / 2]) {
    const reach = (x: Box) => x[3] * Math.abs(Math.cos(x[2] - h)) + x[4] * Math.abs(Math.sin(x[2] - h))
    least = Math.min(least, reach(a) + reach(b) - Math.abs((b[0] - a[0]) * Math.sin(h) + (b[1] - a[1]) * Math.cos(h)))
  }
  return least
}

/** The boat, and her barges as one block. */
function outlines({ raw, day, at, load }: Boat, stage: number): Box[] {
  const model = traffic.index.models[raw.model]!
  const [length, width] = [model.length * raw.scale, model.width * raw.scale]
  const tow = load > 0.3 ? buildTow(raw, day.whole[day.vessels.indexOf(raw)]!, length, stage) : null
  const place = (ahead: number, l: number, w: number): Box => [at.e + Math.sin(at.h) * ahead, at.n + Math.cos(at.h) * ahead, at.h, l, w]
  const middle = model.antenna * raw.scale - length / 2
  const boat = place(middle, length / 2, width / 2)
  return tow ? [boat, place(middle + (length / 2 + tow.reach) / 2, (tow.reach - length / 2) / 2, tow.width / 2)] : [boat]
}

describe('the clock of the recorded river', () => {
  it('opens every December evening with the northbound tow below the M bridge', () => {
    for (const day of [1, 14, 24, 31]) {
      const ms = openingMoment(fromLocal(2026, 12, day, 17))
      const c = choose(ms)
      const boats = traffic.boats(c, c.entry.stage)!
      const tow = boats.find((b) => b.raw === traffic.days.get(c.entry.day)!.vessels[c.entry.opening!.vessel])!
      expect(tow.raw.way).toBe(1)
      expect(tow.at.e).toBeGreaterThan(-420)
      expect(tow.at.e).toBeLessThan(-180)
      expect(tow.at.n).toBeGreaterThan(560)
      expect(tow.at.n).toBeLessThan(720)
    }
  })

  it('plays a recorded date at its own clock', () => {
    const c = choose(fromLocal(2024, 12, 24, 17, 14, 20))
    expect(c.exact).toBe(true)
    expect(c.entry.day).toBe('2024-12-24')
    expect(c.t).toBeCloseTo(5 * 3600 + 14 * 60 + 20, 3)
  })

  it('runs on evenly from one evening to the next and changes the recording only around noon', () => {
    let last = choose(fromLocal(2026, 12, 1, 12))
    let changes = 0
    for (let ms = fromLocal(2026, 12, 1, 12) + 1200000; ms < fromLocal(2026, 12, 31, 12); ms += 1200000) {
      const c = choose(ms)
      if (c.entry === last.entry) {
        const step = (c.t - last.t + c.entry.span) % c.entry.span
        expect(step).toBeGreaterThan(1190)
        expect(step).toBeLessThan(1210)
      } else {
        changes++
        expect(Math.abs(localHour(ms) - 12)).toBeLessThan(1)
      }
      last = c
    }
    expect(changes).toBe(1)
  }, 60000)

  it('names the day a boat was really recorded on, also in the hours before the repeated day begins again', () => {
    for (const hour of [12.5, 16.7, 17.3, 23]) expect(formatDate(recordedAt(choose(fromLocal(2026, 12, 24, 0) + hour * 3600000)))).toBe('Tuesday, December 24, 2024')
    expect(formatDate(recordedAt(choose(fromLocal(2026, 12, 25, 3))))).toBe('Wednesday, December 25, 2024')
  })

  it('looks for the blue hour of a date once, because the tape asks for hundreds of moments', () => {
    const fresh = new Traffic(traffic.index)
    let searches = 0
    const opening = (ms: number) => (searches++, openingMoment(ms))
    const noon = fromLocal(2026, 12, 24, 12)
    const list = Array.from({ length: 289 }, (_, i) => fresh.choose(noon + i * 300000, false, opening, usualStage))
    expect(searches).toBeLessThanOrEqual(4)
    list.forEach((c, i) => expect(c).toEqual(choose(noon + i * 300000)))
  })

  it('gives the same river for the same moment, whichever way time runs', () => {
    const ms = fromLocal(2031, 3, 9, 21, 40)
    const at = (t: number) => traffic.boats(choose(t), 14)!.map((b) => [b.id, b.at.e, b.at.n, b.at.h])
    const first = at(ms)
    at(ms + 5000000)
    at(ms - 9000000)
    expect(at(ms)).toEqual(first)
  })

  it('takes the day of the closed river when the river is closed', () => {
    const c = choose(fromLocal(2026, 12, 24, 20), true)
    expect(c.entry.closed).toBe(true)
    expect(traffic.boats(c, c.entry.stage)!.filter((b) => b.raw.kind === 'towboat').length).toBeGreaterThan(30)
  })
})

describe('the tracks', () => {
  it('move at speeds that boats make, without jumps', () => {
    for (const day of traffic.days.values())
      day.vessels.forEach((raw, k) => {
        const track = day.tracks[k]!
        const a = fix()
        const b = fix()
        for (let t = track.first; t < track.last - 20; t += 137) {
          track.at(t, a)
          track.at(t + 20, b)
          const v = Math.hypot(b.e - a.e, b.n - a.n) / 20
          expect(v, `${day.entry.day} ${raw.name} at ${t}`).toBeLessThan(raw.kind === 'towboat' ? 9 : 27)
        }
      })
  }, 60000)

  it('never swing a tow around like a stick', () => {
    const a = fix()
    const b = fix()
    for (const day of traffic.days.values())
      day.vessels.forEach((raw, k) => {
        if (!raw.tow) return
        const track = day.tracks[k]!
        const reach = traffic.index.models[raw.model]!.antenna * raw.scale + raw.tow.rows * PITCH[raw.tow.barge][0]
        for (let t = track.first; t < track.last - 30; t += 61) {
          track.at(t, a)
          track.at(t + 30, b)
          const turn = Math.atan2(Math.sin(b.h - a.h), Math.cos(b.h - a.h))
          expect((Math.abs(turn) / 30) * reach, `head of ${raw.name} on ${day.entry.day} at ${t}`).toBeLessThan(3.2)
        }
      })
  }, 60000)

  it('pass from one part of a boat to the next in the same place', () => {
    let met = 0
    for (const day of traffic.days.values())
      day.vessels.forEach((raw, k) => {
        const at = raw.joins?.[1]
        if (typeof at !== 'number') return
        const next = day.vessels[k + 1]!
        expect([next.joins?.[0], next.name, next.model]).toEqual([at, raw.name, raw.model])
        for (const stage of [day.entry.stage, 5, 38]) {
          const seen = (t: number) => traffic.boats(on(day.entry, t), stage, k)!
          const [a, b] = [seen(at - 0.5), seen(at + 0.5)]
          expect([a.length, b.length, a[0]?.raw, b[0]?.raw], `${raw.name} at ${at}`).toEqual([1, 1, raw, next])
          expect(a[0]!.id).toBe(b[0]!.id)
          expect(Math.max(a[0]!.load, b[0]!.load)).toBeLessThan(0.05)
          if (stage !== day.entry.stage) continue
          expect(Math.hypot(a[0]!.at.e - b[0]!.at.e, a[0]!.at.n - b[0]!.at.n), `${raw.name} at ${at}`).toBeLessThan(1)
          expect(Math.cos(a[0]!.at.h - b[0]!.at.h)).toBeGreaterThan(0.999)
          expect(Math.min(a[0]!.fade, b[0]!.fade)).toBe(1)
        }
        met++
      })
    expect(met).toBeGreaterThan(4)
  })

  it('never lead through another boat or a moored fleet', () => {
    const rafts = traffic.index.fleets.map(([, e, n, h, rows, abreast, kind]): Box => [e, n, (h * Math.PI) / 180, (rows * PITCH[kind][0]) / 2, (abreast * PITCH[kind][1]) / 2])
    let met = 0
    for (const day of traffic.days.values()) {
      const { entry } = day
      for (let t = 100; t < entry.span; t += 300) {
        const all = traffic.boats(on(entry, t), entry.stage)!.map((boat) => ({ boat, boxes: outlines(boat, entry.stage) }))
        all.forEach(({ boat, boxes }, i) => {
          for (const other of all.slice(0, i)) {
            if (other.boat.id === boat.id || Math.hypot(other.boat.at.e - boat.at.e, other.boat.at.n - boat.at.n) > 1200) continue
            for (const a of boxes) for (const b of other.boxes) expect(overlap(a, b), `${boat.raw.name} and ${other.boat.raw.name} on ${entry.day} at ${t}`).toBeLessThan(2.5)
            met++
          }
          for (const raft of rafts)
            if (Math.hypot(raft[0] - boat.at.e, raft[1] - boat.at.n) < 900)
              for (const a of boxes) expect(overlap(a, raft), `${boat.raw.name} in a fleet on ${entry.day} at ${t}`).toBeLessThan(2.5)
        })
      }
    }
    expect(met).toBeGreaterThan(5000)
  }, 120000)

  it('close when the recorded day starts again: nobody jumps, and nobody is there twice', () => {
    for (const { entry } of traffic.days.values()) {
      const was = new Map<string, Boat>()
      for (let t = -400; t <= 400; t += 4) {
        const now = traffic.boats({ entry, t: t + entry.span, exact: false, loop: true, day: '2026-01-01', water: entry.stage }, entry.stage)!.filter((b) => b.fade > 0.05)
        expect(new Set(now.map((b) => b.id)).size, `${entry.day}, ${t} s from noon`).toBe(now.length)
        for (const b of now) {
          const before = was.get(b.id)
          if (!before) continue
          const [far, fast] = [Math.hypot(b.at.e - before.at.e, b.at.n - before.at.n), Math.max(Math.hypot(b.at.ve, b.at.vn), Math.hypot(before.at.ve, before.at.vn))]
          expect(far, `${b.raw.name} on ${entry.day}, ${t} s from noon`).toBeLessThan(fast * 6 + 3)
        }
        was.clear()
        for (const b of now) was.set(b.id, b)
      }
    }
  }, 60000)

  it('keep clear of the bridge piers at every stage', () => {
    const { piers } = traffic.index
    let checked = 0
    for (const stage of [-12, -8, 13.5, 25, 41]) {
      const day = traffic.days.get('2024-12-24')!
      day.vessels.forEach((raw, k) => {
        if (!raw.way || raw.kind !== 'towboat') return
        const model = traffic.index.models[raw.model]!
        const length = model.length * raw.scale
        const tow = buildTow(raw, k, length, stage)
        const antenna = length / 2 - model.antenna * raw.scale
        for (const gate of raw.gates) {
          if (gate === null) continue
          for (let dt = -240; dt <= 240; dt += 20) {
            const t = gate + dt
            const boat = traffic.boats(on(day.entry, t), stage, k)?.[0]
            if (!boat) continue
            const { e, n, h } = boat.at
            for (const [pe, pn, r] of piers) {
              const [x, y] = [pe - e, pn - n]
              const ahead = x * Math.sin(h) + y * Math.cos(h) + antenna
              const right = x * Math.cos(h) - y * Math.sin(h)
              const half = ahead > length / 2 ? (tow?.width ?? 0) / 2 : (model.width * raw.scale) / 2
              const inside = ahead > -length / 2 - r && ahead < (tow?.reach ?? length / 2) + r && Math.abs(right) < half + r - 1.5
              expect(inside, `${raw.name} at stage ${stage}, ${dt} s from the bridge, pier ${pe} ${pn}`).toBe(false)
              checked++
            }
          }
        }
      })
    }
    expect(checked).toBeGreaterThan(10000)
  }, 60000)
})

describe('the riverboat landing', () => {
  const RAD = Math.PI / 180
  const HALF: Record<string, [half: number, astern: number, ahead: number]> = {
    landing_old: [4.25, 22, 22],
    landing_long: [4.25, 22, 22],
    landing_walk: [2.4, 27.5, 0],
    landing_work: [4, 18.4, 18.4],
    landing_shed: [2.15, 8.25, 8.25],
    island: [4.6, 15.5, 15.5],
    queen: [4.5, 15.5, 15.5],
    showboat: [6.35, 18, 15.2],
    little: [4.25, 12.5, 10.6],
    yacht: [3.6, 16, 16.2],
    flybridge: [2.7, 10.6, 10.8],
    houseboat: [2.2, 7.5, 7.5],
  }
  /** Excursion boats of all days with a berth there. */
  const berthed = () =>
    [...traffic.days.values()].flatMap((day) =>
      day.vessels.flatMap((raw, k) => (raw.kind === 'excursion' && raw.name && berthAt(traffic.index.landings, day.entry.day, day.entry.stage, raw.name) ? [{ day, raw, k }] : [])),
    )

  it('floats at every stage, with the gangway on the stones', () => {
    for (const day of ['2011-05-10', '2023-10-17', '2026-12-24'])
      for (let stage = -12; stage <= 48; stage += 0.5)
        for (const l of landingAt(traffic.index.landings, day, stage)) {
          const above = l.foot - stage * 0.3048
          expect(above, `${day} at ${stage} ft`).toBeGreaterThan(0.3)
          expect(above, `${day} at ${stage} ft`).toBeLessThan(2.6)
          expect(Math.abs(above + 0.55 - l.plan.gangway[3]) / GANGWAY).toBeLessThan(0.2)
        }
  })

  it('moves up and down the stones without a jump', () => {
    for (const day of ['2023-10-17', '2026-12-24']) {
      let last = landingAt(traffic.index.landings, day, -12)
      for (let stage = -12; stage <= 48; stage += 0.05) {
        const now = landingAt(traffic.index.landings, day, stage)
        for (const l of now) {
          const old = last.find((o) => o.plan === l.plan)
          if (!old) expect(l.share).toBeLessThan(0.02)
          else expect(Math.hypot(l.e - old.e, l.n - old.n)).toBeLessThan(0.3)
        }
        expect(now.reduce((sum, l) => sum + l.share, 0)).toBeCloseTo(1, 6)
        last = now
      }
    }
  })

  it('has the Island Queen lie with her bow to the stones', () => {
    for (const plan of traffic.index.landings) {
      const boat = plan.boats.find(([name]) => name === 'Island Queen')!
      expect(Math.cos((boat[5] - plan.way - 180) * RAD)).toBeGreaterThan(0.9)
    }
  })

  it('has every recorded riverboat rest at her berth, also when the river stands higher or lower', () => {
    const boats = berthed()
    expect(boats.length).toBeGreaterThan(3)
    for (const { day, raw, k } of boats) {
      const model = traffic.index.models[raw.model]!
      const ahead = (model.length / 2 - model.antenna) * raw.scale
      let rests = 0
      for (const stage of [day.entry.stage, 2, 14, 30])
        for (let t = 0; t < day.entry.span; t += 300) {
          const boat = traffic.boats(on(day.entry, t), day.entry.closed ? day.entry.stage : stage, k)?.[0]
          if (!boat || Math.hypot(boat.at.ve, boat.at.vn) > 0.005) continue
          const spot = berthAt(traffic.index.landings, day.entry.day, day.entry.closed ? day.entry.stage : stage, raw.name!)!
          const [e, n] = [boat.at.e - Math.sin(boat.at.h) * ahead, boat.at.n - Math.cos(boat.at.h) * ahead]
          if (Math.hypot(e - spot.e, n - spot.n) > 200) continue
          rests++
          expect(Math.hypot(e - spot.e, n - spot.n), `${raw.name} on ${day.entry.day} at ${stage} ft, ${t} s`).toBeLessThan(1.5)
          expect(Math.cos(boat.at.h - spot.h)).toBeGreaterThan(0.999)
        }
      expect(rests, `${raw.name} on ${day.entry.day}`).toBeGreaterThan(10)
    }
  }, 60000)

  it('is left and reached without touching a barge or another boat', () => {
    const touched: string[] = []
    let seen = 0
    for (const { day, raw, k } of berthed()) {
      const model = traffic.index.models[raw.model]!
      const antenna = (model.length / 2 - model.antenna) * raw.scale
      const lying = landingAt(traffic.index.landings, day.entry.day, day.entry.stage)[0]!
      const out = new Set(day.vessels.map((v) => v.name))
      const boxes = [
        ...lying.plan.parts.map(([m, e, n, h]) => ({ m, e, n, h, scale: 1 })),
        ...lying.plan.boats.filter(([name]) => !out.has(name)).map(([, m, , e, n, h, scale]) => ({ m, e, n, h, scale })),
      ]
      const track = day.tracks[k]!
      const here = fix()
      let rested = false
      for (let t = Math.max(0, Math.ceil(track.first / 15) * 15); t < Math.min(track.last, day.entry.span); t += 15) {
        track.at(t, here)
        const rests = Math.hypot(here.ve, here.vn) < 0.01
        if (Math.hypot(here.e - 270, here.n) > 320 || (rests && rested)) continue // nothing new to see
        rested = rests
        const boat = traffic.boats(on(day.entry, t), day.entry.stage, k)?.[0]
        if (!boat || Math.hypot(boat.at.e - 270, boat.at.n) > 260) continue
        seen++
        const { h } = boat.at
        const [half, astern, ahead] = HALF[raw.model]!
        for (const along of [-astern, -astern / 2, 0, ahead / 2, ahead - 2.5])
          for (const side of [-1, 1]) {
            const y = along * raw.scale - antenna
            const x = side * (along > ahead / 2 ? half * 0.6 : half) * raw.scale
            const [e, n] = [boat.at.e + Math.sin(h) * y + Math.cos(h) * x, boat.at.n + Math.cos(h) * y - Math.sin(h) * x]
            for (const b of boxes) {
              const [dx, dy] = [e - b.e - lying.e, n - b.n - lying.n]
              const [s, c] = [Math.sin(b.h * RAD), Math.cos(b.h * RAD)]
              const [r, back, front] = HALF[b.m]!.map((v) => v * b.scale) as [number, number, number]
              const [right, forward] = [dx * c - dy * s, dx * s + dy * c]
              if (Math.abs(right) < r - 0.7 && forward > -back + 0.7 && forward < front - 0.7) touched.push(`${raw.name} on ${day.entry.day} at ${t} s: ${b.m} at ${b.e} ${b.n}`)
            }
          }
      }
    }
    expect(touched).toEqual([])
    expect(seen).toBeGreaterThan(200)
  }, 60000)

  it('turns the paddle wheels by the way made through the water, backwards while she backs out', () => {
    let backs = 0
    for (const { day, raw, k } of berthed()) {
      const track = day.tracks[k]!
      const here = fix()
      let last = track.through(track.first)
      let fastest = 0
      let against = 0
      for (let t = track.first + 5; t < track.last; t += 5) {
        const now = track.through(t)
        const pace = (now - last) / 5
        track.at(t - 2.5, here)
        const ahead = (here.ve - here.ce) * Math.sin(here.h) + (here.vn - here.cn) * Math.cos(here.h)
        fastest = Math.max(fastest, Math.abs(pace))
        if (Math.abs(ahead) > 0.6 && Math.sign(pace) !== Math.sign(ahead)) against++
        if (pace < -0.4) backs++
        last = now
      }
      expect([fastest < 6.5, against, last > 1000], `${raw.name} on ${day.entry.day}: ${fastest} m/s, ${last} m`).toEqual([true, 0, true])
    }
    expect(backs).toBeGreaterThan(20)
  }, 60000)
})

describe('tows', () => {
  it('are the same for the same boat and match the recorded size', () => {
    const day = traffic.days.get('2024-12-24')!
    const k = day.entry.opening!.vessel
    const raw = day.vessels[k]!
    const tow = buildTow(raw, k, 61, 13.5)!
    expect(buildTow(raw, k, 61, 13.5)).toEqual(tow)
    expect(raw.tow!.basis).toBe('sent')
    expect(tow.barges.length).toBeGreaterThan(30)
    expect(tow.barges.length).toBeLessThanOrEqual(35)
    expect(tow.reach).toBeGreaterThan(440)
  })

  it('name every corner barge that is missing, so that the water is not white where no hull is', () => {
    let missing = 0
    for (const day of traffic.days.values())
      day.vessels.forEach((raw, k) => {
        const tow = buildTow(raw, k, 49, day.entry.stage)
        if (!tow) return
        const there = (row: number, column: number) => tow.barges.some((b) => b.row === row && b.column === column)
        const corners = [there(tow.rows - 1, 0), there(tow.rows - 1, tow.abreast - 1), there(0, 0), there(0, tow.abreast - 1)]
        expect(tow.gaps, raw.name).toBe(corners.reduce((sum, is, i) => sum + (is ? 0 : 2 ** i), 0))
        expect(tow.barges.length).toBe(tow.rows * tow.abreast - corners.filter((is) => !is).length)
        missing += corners.filter((is) => !is).length
      })
    expect(missing).toBeGreaterThan(3)
  })

  it('never pull a boat far from her recorded path when nobody sent their size', () => {
    // A harbor boat that worked where a photograph shows a moored raft has to go around all of it.
    for (const day of traffic.days.values())
      for (const v of day.vessels) if (v.tow?.basis === 'rule') expect(v.moved, `${v.name} on ${day.entry.day}`).toBeLessThan(v.kind === 'harbour' ? 100 : 85)
  })

  it('shrink to five by five in very low water', () => {
    const day = traffic.days.get('2024-12-24')!
    day.vessels.forEach((raw, k) => {
      const tow = raw.tow && buildTow(raw, k, 49, -9)
      if (tow) expect(tow.rows * tow.abreast).toBeLessThanOrEqual(30)
    })
  })
})

describe('the lights of a boat under way', () => {
  const info = { marks: { side: [4, 6, 9], stern: [0, -20, 5], mast: [0, 5, 12] } } as unknown as Parameters<typeof running>[3]
  const spot: Spot = { x: 0, y: 0, z: 0, h: 0, sin: 0, cos: 1 } // bound north, so ahead is -z and starboard +x
  const shown = (duty: Duty, tow: Hull['tow'] = null, length = 49): LightSpec[] => {
    const out: LightSpec[] = []
    running({ add: (l: LightSpec) => out.push(l) } as unknown as LightField, { raw: { scale: 1 }, tow, length, seed: 5 } as Hull, spot, info, duty, 1, 1)
    return out
  }
  const colour = ({ color: [r, g, b] }: LightSpec) => (r > 0.8 && g > 0.8 && b > 0.6 ? 'white' : r > 0.8 && g > 0.4 ? 'yellow' : r > g ? 'red' : 'green')
  /** Whether it can be seen from a bearing off the bow, degrees to starboard. */
  const seen = (l: LightSpec, bearing: number) => !l.dir || l.dir[0] * Math.sin((bearing * Math.PI) / 180) - l.dir[2] * Math.cos((bearing * Math.PI) / 180) > l.cone!
  const from = (all: LightSpec[], bearing: number) =>
    all
      .filter((l) => seen(l, bearing))
      .map(colour)
      .sort()
      .join(' ')

  it('are those of a pushing boat on the Western Rivers', () => {
    const all = shown('pushing', { barges: [], rows: 5, abreast: 5, reach: 320, width: 54, tons: 0, gaps: 0 })
    expect(all.some((l) => colour(l) === 'white')).toBe(false)
    expect(from(all, 30)).toBe('green green yellow')
    expect(from(all, -30)).toBe('red red yellow')
    expect(from(all, 180)).toBe('yellow yellow')
    const flash = all.filter((l) => l.period)
    expect(flash.map((l) => [colour(l), l.z < -300])).toEqual([['yellow', true]])
    expect(60 / flash[0]!.period!).toBeGreaterThanOrEqual(50)
    expect(60 / flash[0]!.period!).toBeLessThanOrEqual(70)
  })

  it('are those of a single boat when she pushes nothing, and none at a dock', () => {
    const all = shown('alone')
    expect(from(all, 40)).toBe('green white')
    expect(from(all, -40)).toBe('red white')
    expect(from(all, 180)).toBe('white')
    expect(from(shown('alone', null, 9), 180)).toBe('white')
    expect(shown('moored')).toEqual([])
    expect(shown('dredging').map(colour)).toEqual(['red', 'white', 'red'])
  })
})

describe('the dredge', () => {
  /** Stands in for the yard and notes what is put where. */
  const works = () => {
    const placed: { model: string; x: number; z: number; h: number }[] = []
    const yard = { fixed: (model: string, x: number, _y: number, z: number, h: number) => void placed.push({ model, x, z, h }) }
    const extras = new Extras(yard as unknown as Yard, { paint: () => 0 } as unknown as Fleet, traffic, () => 0, { cell: () => 0 } as unknown as Names)
    return { placed, extras }
  }
  const spot = (x: number, z: number, h: number): Spot => ({ x, y: 0, z, h, sin: Math.sin(h), cos: Math.cos(h) })

  it('is in the recording of the lowest water together with the far end of her pipe', () => {
    const day = traffic.days.get('2023-10-17')!
    // A boat whose signal was lost for a while has more than one record; take the one that is on at the time.
    const at = (name: string, t: number) => {
      const k = day.tracks.findIndex((track, i) => day.vessels[i]!.name === name && track.first <= t && track.last >= t)
      return k < 0 ? null : day.tracks[k]!.at(t, fix())
    }
    expect(day.vessels.find((v) => v.name === 'Hurley')!.model).toBe('dredge')
    let hours = 0
    for (let t = 7200; t < 80000; t += 3600) {
      const [ship, end] = [at('Hurley', t), at('Hurley Pipeline', t)]
      if (!ship || !end) continue
      hours++
      expect(Math.hypot(ship.e - end.e, ship.n - end.n)).toBeLessThan(480)
    }
    expect(hours).toBeGreaterThan(12)
  })

  it('has floats end to end from her stern to the end of the pipe', () => {
    for (const [x, z] of [
      [90, 320],
      [-120, 260],
      [10, 345],
      [60, 420],
    ] as const) {
      const { placed, extras } = works()
      extras.pipe(spot(0, 0, 0.1), spot(x, z, 0), 100, 0, 1)
      let [px, pz] = [-Math.sin(0.1) * 55, Math.cos(0.1) * 55]
      for (const p of placed) {
        const [sx, sz] = [(Math.sin(p.h) * 15.1) / 2, (-Math.cos(p.h) * 15.1) / 2]
        expect(Math.hypot(p.x - sx - px, p.z - sz - pz)).toBeLessThan(0.01)
        ;[px, pz] = [p.x + sx, p.z + sz]
      }
      expect(Math.hypot(px - x, pz - z)).toBeLessThan(16)
    }
  })

  it('comes out only when the river is very low and works without a jump at midnight', () => {
    const { extras } = works()
    expect(extras.dredge(1000, 5, 0)).toBeNull()
    const [a, b] = [extras.dredge(86399.5, -9, 0)!, extras.dredge(0, -9, 0)!]
    expect(Math.hypot(a.spot.x - b.spot.x, a.spot.z - b.spot.z)).toBeLessThan(1)
  })
})

describe('the river channel', () => {
  const channel = () => riverChannel(new City(), { traffic, discharge: () => 600000 })
  const ms = openingMoment(fromLocal(2026, 12, 24, 17))

  it('reports the stage first and never more than four readings', () => {
    const readings = channel().readings(ms)
    expect(readings.length).toBeLessThanOrEqual(4)
    expect(readings[0]!.label).toBe('Stage at Memphis')
    expect(readings.at(-1)!.value).toBe(`${Math.round(M_BRIDGE_ROOM - usualStage(ms))} ft`)
  })

  it('announces passages inside the window, each with a view', () => {
    const list = channel().happenings!(ms - 18000000, ms + 60000000)
    expect(list.length).toBeGreaterThan(12)
    for (const h of list) {
      expect(h.ms).toBeGreaterThanOrEqual(ms - 18000000)
      expect(h.ms).toBeLessThan(ms + 60000000)
      expect(h.view).toBeDefined()
      expect(`${h.title} ${h.detail}`).not.toMatch(/[\u2014!]/)
    }
    expect(new Set(list.map((h) => h.id)).size).toBe(list.length)
  })

  it('shows each boat in the middle of the picture, from the water, and lets none run over the camera', () => {
    for (const [from, lever] of [
      [fromLocal(2026, 12, 24, 12), null],
      [fromLocal(2026, 12, 24, 12), 0],
      [fromLocal(2026, 9, 26, 13), 44],
      [fromLocal(2023, 10, 17, 13), null],
      [fromLocal(2019, 3, 4, 13), -10],
    ] as const) {
      const city = new City()
      city.set({ stage: lever })
      const list = riverChannel(city, { traffic, discharge: () => 600000 }).happenings!(from, from + 79200000).filter((h) => h.title.includes(' passes '))
      expect(list.length).toBeGreaterThan(10)
      for (const h of list) {
        const { from: eye, to } = h.view!
        const stage = city.stageFt(h.ms)
        const at = traffic.channel.project(eye[0], eye[1])
        const [left, right] = traffic.room(stage, at.s)
        expect(at.d, h.title).toBeGreaterThan(left - 1)
        expect(at.d, h.title).toBeLessThan(right + 1)
        const c = choose(h.ms)
        for (let later = 0; later <= 120; later += 10) {
          let seen = Infinity
          for (const boat of traffic.boats({ ...c, t: c.t + later }, stage)!) {
            const tow = buildTow(boat.raw, 0, 50, stage)
            const model = traffic.index.models[boat.raw.model]!
            const [sin, cos] = [Math.sin(boat.at.h), Math.cos(boat.at.h)]
            const [e, n] = [boat.at.e - eye[0], boat.at.n - eye[1]]
            const ahead = -e * sin - n * cos
            const aside = Math.abs(e * cos - n * sin)
            const inside = ahead > -model.length && ahead < (tow?.reach ?? model.length / 2) + 10 && aside < Math.max(tow?.width ?? 0, model.width) / 2 + 10
            expect(inside, `${boat.raw.name} runs over the camera for ${h.title}, ${later} s later`).toBe(false)
            const off = Math.atan2(e, n) - Math.atan2(to[0] - eye[0], to[1] - eye[1])
            if (h.title.startsWith(boat.raw.name ?? 'A towboat')) seen = Math.min(seen, Math.abs(Math.atan2(Math.sin(off), Math.cos(off))))
          }
          if (later === 0) expect(seen, `${h.title} outside the picture`).toBeLessThan(0.15)
        }
      }
    }
  }, 60000)

  it('gives a passage the same moment and name whatever span of time is asked for', () => {
    const c = channel()
    const noon = fromLocal(2026, 12, 24, 12)
    const all = new Map(c.happenings!(noon, noon + 86400000).map((h) => [h.id, h.ms]))
    for (let t = noon; t < noon + 86400000; t += 3600000)
      for (const h of c.happenings!(t - 1700000, t + 9100000)) {
        const same = all.get(h.id)
        if (same !== undefined) expect(Math.abs(same - h.ms)).toBeLessThan(50)
        else expect(h.ms < noon || h.ms >= noon + 86400000, h.title).toBe(true)
      }
  })

  it('stays between nothing and a little over one', () => {
    const c = channel()
    for (let t = ms; t < ms + 86400000; t += 1800000) {
      expect(c.activity(t)).toBeGreaterThanOrEqual(0)
      expect(c.activity(t)).toBeLessThanOrEqual(1.2)
    }
  })
})

describe('water classes', () => {
  it('always add up to one', () => {
    for (let s = -12; s < 49; s += 0.5) {
      const w = waterShares(s)
      expect(w.low + w.normal + w.high).toBeCloseTo(1, 9)
    }
  })
})

describe('the vessel file', () => {
  it('holds every model with three levels and whole triangles', () => {
    const raw = gunzipSync(data('models/vessels.bin'))
    const f = decodeFleet(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength) as ArrayBuffer)
    const names = new Set(f.head.meshes.map(([n]) => n))
    for (const [name, m] of Object.entries(f.head.models)) for (const l of m.levels) expect(names.has(`${name}@${l}`)).toBe(true)
    let top = 0
    for (const i of f.index) top = Math.max(top, i)
    expect(top).toBe(f.position.length / 4 - 1)
    expect(f.index.length % 3).toBe(0)
    for (const model of Object.keys(traffic.index.models)) expect(f.head.models[model], model).toBeDefined()
  })
})
