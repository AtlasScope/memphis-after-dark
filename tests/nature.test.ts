import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { describe, expect, it } from 'vitest'
import { backyards, bursts, festivities, shellsOf, showsAt, showsBetween } from '../src/city/celebrations'
import { openingMoment } from '../src/city/evening'
import { DEFAULT_LEVERS, type Levers } from '../src/city/levers'
import { alongWay, carpPerMinute, CREATURES, dragonflies, fireflies, flocksAt, flocksOfDay, gullsBehind, mist, monarchs, moths, passages, season, type Species } from '../src/city/nature'
import { loadDays } from '../src/city/power'
import { fromLocal, localParts } from '../src/core/time'
import { MOVES, readFlyers } from '../src/world/birds/forms'
import { Perches, type Perch } from '../src/world/birds/perches'

const MINUTE = 60000
const DAY = 86400000
const unpacked = (name: string): ArrayBuffer => {
  const b = gunzipSync(readFileSync(new URL(`../public/data/${name}`, import.meta.url)))
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer
}
const weather = (w: Levers['weather'], windSpeed = DEFAULT_LEVERS.windSpeed): Levers => ({ ...DEFAULT_LEVERS, weather: w, windSpeed })

describe('fireworks', () => {
  const of = (year: number) => showsBetween(fromLocal(year, 1, 1, 12), fromLocal(year + 1, 1, 1, 12)).map((s) => {
    const p = localParts(s.ms - 60000)
    return `${s.site} ${p.month}/${p.day}`
  })

  it('go up on the published evenings of 2026, and on none that nobody has announced', () => {
    const park = ['5/16', '6/6', '6/20', '7/3', '7/4', '7/18', '7/25', '8/8', '8/22', '12/19', '12/26', '12/31']
    const published = [...park.map((d) => `ballpark ${d}`), 'graceland 7/3', 'island 7/4', 'landing 12/31', 'liberty 7/2', 'tomLee 5/22']
    expect(of(2026)).toEqual(expect.arrayContaining(published))
    // The ballpark's calendar begins on December 19: the Saturdays before that are taken to have been like those after it
    const earlier = ['ballpark 11/21', 'ballpark 11/28', 'ballpark 12/5', 'ballpark 12/12']
    expect(of(2026).filter((s) => !published.includes(s) && !earlier.includes(s))).toEqual([])
    expect(showsBetween(fromLocal(2026, 12, 24), fromLocal(2026, 12, 26))).toEqual([])
  })

  it('leave out the years in which the river had none', () => {
    for (const year of [2022, 2023, 2024]) expect(of(year).filter((s) => s.startsWith('island'))).toEqual([])
    expect(of(2019)).toContain('island 7/4')
  })

  it('are the same whether asked for at once or in pieces', () => {
    const start = fromLocal(2026, 7, 4, 20, 58)
    const all = bursts(start, start + 25 * MINUTE)
    const pieces = []
    for (let t = 0; t < 25 * MINUTE; t += 3700) pieces.push(...bursts(start + t, Math.min(start + t + 3700, start + 25 * MINUTE)))
    expect(all.length).toBeGreaterThan(1500)
    expect(pieces.length).toBe(all.length)
    expect(new Set(pieces.map((b) => `${b.ms} ${b.x}`))).toEqual(new Set(all.map((b) => `${b.ms} ${b.x}`)))
  })

  it('rise from their mortars, burst high above them and end in a finale', () => {
    const [show] = showsBetween(fromLocal(2026, 7, 4, 20), fromLocal(2026, 7, 4, 21, 15))
    expect(show!.site).toBe('island')
    const shells = shellsOf(show!)
    for (const s of shells) {
      if (s.kind === 'comet' || s.kind === 'mine' || s.kind === 'confetti') continue
      expect(s.to[1] - s.from[1]).toBeGreaterThan(35)
      expect(s.to[1] - s.from[1]).toBeLessThan(360)
      expect(Math.hypot(s.to[0] - s.from[0], s.to[2] - s.from[2])).toBeLessThan(140)
      expect(s.rise).toBeGreaterThan(1)
      expect(s.rise).toBeLessThan(7.5)
    }
    const rate = (from: number, to: number) => shells.filter((s) => s.at + s.rise >= from && s.at + s.rise < to).length / (to - from)
    expect(rate(show!.lasts - 40, show!.lasts)).toBeGreaterThan(1.8 * rate(0, show!.lasts))
  })

  it('never fall into step: no two shells alike, no even beat', () => {
    const shells = shellsOf(showsBetween(fromLocal(2026, 7, 4, 20), fromLocal(2026, 7, 4, 21, 15))[0]!)
    expect(new Set(shells.map((s) => s.to.map((v) => v.toFixed(2)).join())).size).toBeGreaterThan(shells.length * 0.995)
    const gaps = shells.slice(200, 1200).map((s, i) => (shells[i + 201]!.at - s.at).toFixed(2))
    const counts = new Map<string, number>()
    for (const g of gaps) counts.set(g, (counts.get(g) ?? 0) + 1)
    expect(Math.max(...counts.values())).toBeLessThan(gaps.length * 0.2)
  })

  it('still hang in the air when the last shell is gone', () => {
    const [show] = showsBetween(fromLocal(2026, 12, 26, 19), fromLocal(2026, 12, 26, 21))
    expect(showsAt(show!.ms + 60000)).toHaveLength(1)
    expect(showsAt(show!.ms + show!.lasts * 1000 + 30000)).toHaveLength(1)
    expect(showsAt(show!.ms + show!.lasts * 1000 + 200000)).toHaveLength(0)
  })

  it('leave the holidays to the ballpark, which opens on Christmas Eve and on Christmas Day', () => {
    for (const day of [24, 25]) {
      const list = festivities(fromLocal(2026, 12, day), fromLocal(2026, 12, day + 1))
      expect(list.map((h) => [h.title, localParts(h.ms).hour, localParts(h.ms).minute])).toEqual([['AutoZone Park opens for the holidays', 17, 30]])
    }
    const texts = festivities(fromLocal(2026, 1, 1), fromLocal(2027, 2, 1)).map((h) => `${h.title} ${h.detail}`)
    expect(texts.length).toBeGreaterThan(15)
    for (const t of texts) expect(t).not.toMatch(/[!–—]|per cent|colour|centre/)
  })

  it('go off in back yards at New Year and not at Christmas', () => {
    const midnight = fromLocal(2027, 1, 1)
    const many = backyards(midnight, midnight + 5 * MINUTE, midnight)
    expect(many.length).toBeGreaterThan(300)
    expect(backyards(midnight, midnight + MINUTE, midnight).length + backyards(midnight + MINUTE + 1, midnight + 5 * MINUTE, midnight).length).toBe(many.length)
    const eve = fromLocal(2026, 12, 24, 20)
    expect(backyards(eve, eve + 60 * MINUTE, eve)).toEqual([])
  })
})

describe('birds through the year', () => {
  const noon = (month: number) => fromLocal(2026, month, 15, 12)

  it('come and go with their months', () => {
    const most = (s: Species, months: number[], others: number[]) => {
      for (const a of months) for (const b of others) expect(season(s, noon(a)), `${s} ${a} against ${b}`).toBeGreaterThan(season(s, noon(b)))
    }
    most('gull', [12, 1, 2], [6, 7, 8])
    most('snowGoose', [12, 1], [5, 6, 7, 8, 9])
    most('pelican', [10, 3], [1, 6, 7])
    most('swift', [5, 6, 7, 8, 9], [12, 1, 2])
    most('martin', [6, 7], [11, 12, 1])
    most('tern', [6, 7], [11, 12, 1, 2])
    most('nighthawk', [5, 9], [12, 1, 2])
    most('eagle', [12, 1], [8, 9])
    expect(season('swift', noon(1))).toBe(0)
    expect(gullsBehind(fromLocal(2026, 1, 15, 12))).toBeGreaterThan(12)
    expect(gullsBehind(fromLocal(2026, 7, 15, 12))).toBeLessThan(1)
    expect(carpPerMinute(noon(7))).toBeGreaterThan(10 * carpPerMinute(noon(1)))
  })

  it('fly the same way whenever they are asked for', () => {
    const first = JSON.stringify(flocksOfDay(noon(10)))
    for (let m = 1; m < 13; m++) flocksOfDay(noon(m) + DAY)
    expect(JSON.stringify(flocksOfDay(noon(10)))).toBe(first)
  })

  it('never jump on their way', () => {
    const p = { e: 0, n: 0, up: 0, heading: 0 }
    for (const f of [...flocksOfDay(noon(10)), ...flocksOfDay(noon(12))]) {
      if (!f.way.speed) continue
      const span = f.until - f.from
      let [far, high] = [0, 0]
      for (let k = 0; k < 300; k++) {
        const ms = f.from + (k / 300) * (span - 200)
        const a = { ...alongWay(f.way, ms, p) }
        const b = alongWay(f.way, ms + 100, p)
        far = Math.max(far, Math.hypot(b.e - a.e, b.n - a.n))
        high = Math.max(high, Math.abs(b.up - a.up))
      }
      // At most as far as it flies in a tenth of a second, and what the wind and rising air add
      expect(far, f.id).toBeLessThan((f.way.speed + 8) * 0.1)
      expect(high, f.id).toBeLessThan(0.4)
    }
  })

  it('send a skein of geese over the city in the first seconds of the film', () => {
    const opening = openingMoment(fromLocal(2026, 12, 24, 12))
    const near = flocksAt(opening + 12000).filter((f) => {
      const p = alongWay(f.way, opening + 12000)
      return f.species === 'snowGoose' && f.count > 30 && Math.hypot(p.e, p.n - 500) < 1300 && p.up < 200
    })
    expect(near.length).toBeGreaterThan(0)
  })

  it('stay down in a storm', () => {
    const day = fromLocal(2026, 12, 24, 16, 30)
    expect(flocksAt(day).length).toBeGreaterThan(0)
    expect(flocksAt(day, weather('storm'))).toEqual([])
  })

  it('show the flocks that were counted on their day', () => {
    const at = (ms: number, s: Species) => flocksAt(ms).filter((f) => f.species === s && f.basis === 'reconstructed')
    expect(at(fromLocal(2016, 7, 19, 20, 32), 'martin')[0]?.count).toBe(20000)
    expect(at(fromLocal(2025, 12, 30, 8, 26), 'crane')[0]?.count).toBe(45)
    expect(at(fromLocal(2026, 7, 19, 20, 32), 'martin')).toEqual([])
  })

  it('can be waited for', () => {
    const from = fromLocal(2026, 12, 24, 12)
    const list = passages(from, from + DAY / 2)
    expect(list.length).toBeGreaterThan(5)
    for (let i = 1; i < list.length; i++) expect(list[i]!.ms).toBeGreaterThanOrEqual(list[i - 1]!.ms)
  })

  it('have a name and a sentence each, written like the rest of the interface', () => {
    for (const [s, c] of Object.entries(CREATURES)) {
      expect(c.text.length, s).toBeGreaterThan(30)
      expect(`${c.name} ${c.one} ${c.text}`, s).not.toMatch(/[!–—]|per cent|colour|centre/)
    }
  })
})

describe('birds on the ground', () => {
  // A river west of a straight bank, land 20 m high elsewhere
  const perches = new Perches({ ground: (e) => (e < -150 ? -3 + (e + 260) * 0.06 : 20), water: () => 3.35 })
  const at = (ms: number, e = 700, n = 100) => perches.around(ms, DEFAULT_LEVERS, e, n, 1500, true)

  it('are there by day and gone at night', () => {
    const noon = at(fromLocal(2026, 12, 24, 12, 31))
    expect(noon.filter((p) => p.species === 'pigeon').length).toBeGreaterThan(3)
    expect(noon.filter((p) => p.species === 'gull').length).toBeGreaterThan(1)
    expect(at(fromLocal(2026, 12, 24, 22)).filter((p) => p.species !== 'gull')).toEqual([])
    const herons = perches.around(fromLocal(2026, 7, 5, 12), DEFAULT_LEVERS, -260, 300, 1100, true).filter((p) => p.species !== 'pigeon' && p.species !== 'canadaGoose')
    expect(herons.length).toBeGreaterThan(2)
    for (const h of herons) expect(Math.abs(h.y - 3.35)).toBeLessThan(0.5)
  })

  it('come and leave on the wing instead of popping up', () => {
    let seen = 0
    // Around sunrise and around sunset, seen from two places
    for (const [from, to, e, n] of [[6.5, 7.4, -260, 100], [18.4, 19.1, 640, 60]] as const) {
      const start = fromLocal(2026, 10, 9, from)
      let before = new Map<string, Perch>()
      for (let s = 0; s < (to - from) * 3600; s += 2) {
        const all = perches.around(start + s * 1000, DEFAULT_LEVERS, e, n, 520, true)
        const now = new Map(all.map((p) => [p.species === 'pigeon' ? p.id.replace(/-\d+$/, '') : p.id, p] as const))
        for (const [id, p] of now) {
          const was = before.get(id)
          if (!was) {
            if (s) expect(p.shown, `${id} appears`).toBeLessThan(0.15)
            seen++
            continue
          }
          expect(Math.abs(p.up - was.up), `${id} rises`).toBeLessThan(0.8)
          expect(Math.abs(p.off - was.off), `${id} is on its way`).toBeLessThan(30)
        }
        for (const [id, p] of before) if (!now.has(id)) expect(p.shown, `${id} vanishes`).toBeLessThan(0.15)
        before = now
      }
    }
    expect(seen).toBeGreaterThan(6)
  }, 30000)
})

describe('insects and mist', () => {
  it('fireflies light up in the hour after sunset, in May and June', () => {
    expect(fireflies(fromLocal(2026, 6, 12, 20, 50))).toBeGreaterThan(0.8)
    expect(fireflies(fromLocal(2026, 6, 12, 12))).toBe(0)
    expect(fireflies(fromLocal(2026, 6, 12, 23))).toBe(0)
    expect(fireflies(fromLocal(2026, 6, 12, 20, 50), weather('rain'))).toBe(0)
    expect(fireflies(fromLocal(2026, 12, 24, 17, 40))).toBe(0)
  })

  it('moths need a warm night, dragonflies a warm day, monarchs the autumn', () => {
    expect(moths(fromLocal(2026, 7, 10, 22))).toBeGreaterThan(0.7)
    expect(moths(fromLocal(2026, 12, 24, 22))).toBe(0)
    expect(dragonflies(fromLocal(2026, 7, 10, 13))).toBeGreaterThan(0.8)
    expect(dragonflies(fromLocal(2026, 1, 10, 13))).toBe(0)
    expect(monarchs(fromLocal(2026, 10, 8, 13, 30))).toBeGreaterThan(0.6)
    expect(monarchs(fromLocal(2026, 7, 8, 13, 30))).toBeLessThan(0.2)
  })

  it('the river steams on some cold clear mornings, and the sun eats it', () => {
    // With the temperatures that were measured at the airport
    loadDays(unpacked('grid/days.bin'))
    const months: number[] = []
    let afternoon = 0
    for (let d = 0; d < 5 * 365; d++) {
      const day = fromLocal(2021, 1, 1 + d, 6)
      if (mist(day).much > 0.3) months.push(localParts(day).month)
      afternoon = Math.max(afternoon, mist(fromLocal(2021, 1, 1 + d, 14)).much)
    }
    expect(afternoon).toBe(0)
    expect(months.length / 5).toBeGreaterThan(9)
    expect(months.length / 5).toBeLessThan(22)
    expect(months.filter((m) => m > 7 && m < 12).length).toBeGreaterThan(months.length * 0.5)
    // Wind tears it to pieces; with fog in the air it lies there at any hour
    const best = fromLocal(2025, 11, 11, 6)
    expect(mist(best).much).toBeGreaterThan(0.8)
    expect(mist(best, weather('clear', 9)).much).toBeLessThan(0.1)
    expect(mist(fromLocal(2026, 6, 15, 14), weather('fog')).much).toBeGreaterThan(0.5)
  })
})

describe('birds.bin', () => {
  const raw = unpacked('models/birds.bin')
  const { forms, index, corners } = readFlyers(raw)

  it('has a form for every kind there is', () => {
    expect(forms.map((f) => f.name).sort()).toEqual(Object.keys(CREATURES).sort())
    expect(forms.map((f) => f.name).sort()).toEqual(Object.keys(MOVES).sort())
  })

  it('has triangles whose corners exist, small enough for a phone', () => {
    const n = corners.image.width as number
    expect(Math.max(...index)).toBeLessThan(n)
    expect(index.length / 3).toBeLessThan(800)
    expect(raw.byteLength).toBeLessThan(400000)
  })

  it('has birds of the right size', () => {
    const span = (s: Species) => forms.find((f) => f.name === s)!.span
    expect(span('pelican')).toBeGreaterThan(2.4)
    expect(span('eagle')).toBeGreaterThan(1.8)
    expect(span('gull')).toBeGreaterThan(1)
    expect(span('gull')).toBeLessThan(1.4)
    expect(span('swift')).toBeLessThan(0.35)
    expect(forms.find((f) => f.name === 'heron')!.head).toBeGreaterThan(0.9)
    expect(forms.find((f) => f.name === 'pigeon')!.head).toBeLessThan(0.4)
  })
})
