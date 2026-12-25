import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { Ray, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { DEFAULT_LEVERS, type Levers } from '../src/city/levers'
import { craneAt, dockAt, flameAt, furnaceAt, HIGH, holiday, openHours, yardActivity, type Trade } from '../src/city/port'
import { fromLocal } from '../src/core/time'
import type { SitesFile } from '../src/world/industry/sites'
import { hitBox } from '../src/world/industry/Yard'
import { decodeMeshes } from '../src/workers/meshes.decode'

const read = (name: string) => readFileSync(new URL(`../public/data/models/${name}`, import.meta.url))
const sites = JSON.parse(read('industry.sites.json').toString()) as SitesFile
const calm: Levers = { ...DEFAULT_LEVERS }
const tuesday = fromLocal(2026, 12, 15, 10)

describe('cranes of the container yard', () => {
  const { all } = sites.crane

  it('are the eight of BNSF, five of them over the tracks', () => {
    expect(all.length).toBe(8)
    expect(all.filter((c) => c.kind === 'big').length).toBe(5)
    for (const c of all) expect(c.jobs.length).toBeGreaterThanOrEqual(3)
  })

  it('move without a jump, never faster than such a crane can', () => {
    all.forEach((c, i) => {
      let was = craneAt(c, i, tuesday, calm)
      const most = { t: 0, s: 0, h: 0 }
      for (let s = 0.5; s < 5400; s += 0.5) {
        const l = craneAt(c, i, tuesday + s * 1000, calm)
        for (const k of ['t', 's', 'h'] as const) most[k] = Math.max(most[k], Math.abs(l[k] - was[k]) * 2)
        was = l
      }
      // Metres in a second: along the tracks, across them, up and down.
      expect(most.t, `crane ${i}`).toBeLessThan(4)
      expect(most.s, `trolley ${i}`).toBeLessThan(3.2)
      expect(most.h, `hoist ${i}`).toBeLessThan(1.4)
    })
  })

  it('take a box up and set it down exactly where it belongs', () => {
    let moves = 0
    all.forEach((c, i) => {
      let was = craneAt(c, i, tuesday, calm)
      let off = 0
      let low = Infinity
      for (let s = 0.25; s < 5400; s += 0.25) {
        const l = craneAt(c, i, tuesday + s * 1000, calm)
        const k = l.held >= 0 ? l.held : was.held
        if (l.held !== was.held && k >= 0) {
          const j = c.jobs[k]!
          const lane = ((l.held >= 0 ? was.out : l.out) >> k) & 1
          const [t, across, h] = lane ? [j[4], j[5], j[6]] : [j[1], j[2], j[3]]
          off = Math.max(off, Math.abs(l.t - t), Math.abs(l.s - across), Math.abs(l.h - h))
          moves++
        }
        if (l.held >= 0 && Math.abs(l.t - was.t) > 0.05) low = Math.min(low, l.h)
        was = l
      }
      expect(off).toBeLessThan(0.1)
      expect(low).toBeGreaterThan(HIGH - 0.2)
    })
    expect(moves).toBeGreaterThan(100)
  })

  it('show the same moment again, and rest in a storm, a power cut and at Christmas', () => {
    all.forEach((c, i) => {
      expect(craneAt(c, i, tuesday + 1234567, calm)).toEqual(craneAt(c, i, tuesday + 1234567, calm))
      for (const l of [craneAt(c, i, tuesday, { ...calm, weather: 'storm' }), craneAt(c, i, tuesday, calm, false), craneAt(c, i, fromLocal(2026, 12, 25, 12), calm)]) expect(l).toMatchObject({ t: c.t, s: c.s, h: HIGH, out: 0, busy: false })
    })
  })

  it('leave the picture of the yard whole at the end of a round', () => {
    for (const [i, c] of all.entries()) {
      let out = 0
      for (let s = 0; s < 14400; s += 5) {
        const l = craneAt(c, i, tuesday + s * 1000, calm)
        if (!l.busy) out |= l.out
      }
      expect(out).toBe(0)
    }
  })

  it('keep clear of each other', () => {
    const by = (kind: string) => all.map((c, i) => ({ c, i })).filter(({ c }) => c.kind === kind)
    for (const kind of ['big', 'small'])
      for (let s = 0; s < 7200; s += 20) {
        const at = by(kind).map(({ c, i }) => craneAt(c, i, tuesday + s * 1000, calm).t).sort((a, b) => a - b)
        for (let k = 1; k < at.length; k++) expect(at[k]! - at[k - 1]!).toBeGreaterThan(29)
      }
  })
})

describe('the rhythm of the port', () => {
  const kinds: Trade[] = ['grain', 'bulk', 'stone', 'cement', 'liquid']

  it('rests on the three great holidays only', () => {
    expect(holiday(fromLocal(2026, 12, 24, 17))).toBe(false)
    expect(holiday(fromLocal(2026, 12, 24, 21))).toBe(true)
    expect(holiday(fromLocal(2026, 12, 25, 12))).toBe(true)
    expect(holiday(fromLocal(2026, 12, 26, 5))).toBe(true)
    expect(holiday(fromLocal(2026, 12, 26, 7))).toBe(false)
    expect(holiday(fromLocal(2026, 11, 26, 12))).toBe(true)
    expect(holiday(fromLocal(2026, 11, 19, 12))).toBe(false)
    expect(holiday(fromLocal(2027, 1, 1, 12))).toBe(true)
  })

  it('loads grain day and night at harvest and by day in winter', () => {
    expect(openHours('grain', fromLocal(2026, 10, 14, 2))).toBe(true)
    expect(openHours('grain', fromLocal(2026, 12, 16, 2))).toBe(false)
    expect(openHours('grain', fromLocal(2026, 12, 16, 11))).toBe(true)
    expect(openHours('liquid', fromLocal(2026, 12, 25, 2))).toBe(true)
  })

  it('never runs grain or fertilizer in the rain, and nothing in an outage', () => {
    for (let h = 0; h < 24 * 14; h++) {
      const ms = fromLocal(2026, 10, 5) + h * 3600000
      for (const [i, kind] of kinds.entries()) {
        const w = dockAt(kind, i, ms, calm)
        for (const v of [w.lamps, w.flow, w.dust]) expect(v >= 0 && v <= 1).toBe(true)
        if (!w.busy) expect(w.flow + w.dust + w.lamps).toBe(0)
        expect(dockAt(kind, i, ms, calm, false).busy).toBe(false)
        if (kind !== 'liquid' && kind !== 'stone') expect(dockAt(kind, i, ms, { ...calm, weather: 'rain' }).busy).toBe(false)
      }
    }
  })

  it('gives every kind of dock some work in a fortnight', () => {
    for (const [i, kind] of kinds.entries()) {
      let n = 0
      for (let h = 0; h < 24 * 14; h += 0.5) if (dockAt(kind, i, fromLocal(2026, 10, 5) + h * 3600000, calm).busy) n++
      expect(n / (48 * 14), kind).toBeGreaterThan(0.05)
      expect(n / (48 * 14), kind).toBeLessThan(0.75)
    }
  })

  it('makes about as much steel as the mill does in a year', () => {
    let heats = 0
    let on = false
    let most = 0
    const monday = fromLocal(2026, 3, 9)
    for (let m = 0; m < 28 * 1440; m += 1) {
      const { glow, arc } = furnaceAt(monday + m * 60000)
      most = Math.max(most, glow, arc)
      const pours = glow > 0.9 && arc < 0.01
      if (pours && !on) heats++
      on = pours
    }
    expect(most).toBeLessThanOrEqual(1)
    const tons = (heats / 28) * 362 * 110
    expect(tons).toBeGreaterThan(800000)
    expect(tons).toBeLessThan(1010000)
  })

  it('keeps the flares small on most nights, breathing without a jump', () => {
    const lengths: number[] = []
    let was = flameAt(0, tuesday)
    for (let m = 0; m < 120 * 1440; m += 7) lengths.push(flameAt(0, tuesday + m * 60000))
    for (let s = 0; s < 7200; s++) {
      const l = flameAt(1, tuesday + s * 1000)
      if (s) expect(Math.abs(l - was)).toBeLessThan(0.3)
      was = l
    }
    const big = lengths.filter((l) => l > 8).length / lengths.length
    expect(big).toBeGreaterThan(0.002)
    expect(big).toBeLessThan(0.06)
    expect(Math.min(...lengths)).toBeGreaterThan(2.5)
    expect(flameAt(0, tuesday, false)).toBeGreaterThan(25)
  })

  it('works the yard at every hour', () => {
    for (let h = 0; h < 168; h++) {
      const a = yardActivity(tuesday + h * 3600000)
      expect(a > 0.2 && a < 1).toBe(true)
    }
  })
})

describe('the published places', () => {
  it('hold thousands of containers with paints that exist', () => {
    let boxes = 0
    for (const y of sites.yards) {
      expect(y.boxes.length % 7).toBe(0)
      expect(y.chassis.length % 6).toBe(0)
      for (let i = 0; i < y.boxes.length; i += 7) {
        boxes += Math.max(1, y.boxes[i + 6]!)
        expect(sites.paints[y.boxes[i + 5]!]).toBeDefined()
        expect(Math.hypot(y.boxes[i]!, y.boxes[i + 1]!) / 10).toBeLessThanOrEqual(y.radius + 1)
      }
    }
    expect(boxes).toBeGreaterThan(1500)
  })

  it('name a box of the yard for every job, at the place the crane lifts it from', () => {
    const { at, heading, all } = sites.crane
    const [yard] = sites.yards
    for (const c of all)
      for (const [box, t, s, h] of c.jobs) {
        const e = at[0] + Math.sin(heading) * t + Math.cos(heading) * s
        const n = at[1] + Math.cos(heading) * t - Math.sin(heading) * s
        const [x, y, z, , , , tiers] = yard!.boxes.slice(box * 7, box * 7 + 7) as [number, number, number, number, number, number, number]
        expect(Math.hypot(yard!.mid[0] + x / 10 - e, yard!.mid[1] + y / 10 - n)).toBeLessThan(0.3)
        expect(Math.abs(z / 100 + tiers * 2.9 - (c.y + h))).toBeLessThan(0.1)
      }
  })

  it('have a model for everything that is drawn in copies', () => {
    const names = decodeMeshes(new Uint8Array(gunzipSync(read('industry.kit.bin'))).buffer).map((m) => m.name)
    for (const n of ['box.40', 'box.53.far', 'chassis.far', 'crane.big', 'crane.small', 'crane.trolley', 'crane.spreader', 'crane.ropes', 'tower.legs', 'tower.old', 'tower.stem', 'tower.wide']) expect(names).toContain(n)
    for (const t of sites.towers) expect(t[3]).toBeLessThan(4)
  })
})

describe('pointing at a turned box', () => {
  it('finds the near face from any side', () => {
    const at = (h: number) => hitBox(new Ray(new Vector3(0, 1, -50), new Vector3(0, 0, 1)), 0, 1, 0, h, 1, 1, 6)
    expect(at(0)).toBeCloseTo(44)
    expect(at(Math.PI / 2)).toBeCloseTo(49)
    expect(hitBox(new Ray(new Vector3(9, 1, -50), new Vector3(0, 0, 1)), 0, 1, 0, 0, 1, 1, 6)).toBe(Infinity)
  })
})
