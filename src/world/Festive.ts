/**
 * Light that belongs to certain evenings: holiday strings, floodlights when there is a game, fireworks, the turn of the
 * year on Beale Street. All of it follows from the date alone, so the same evening always looks the same.
 */
import { smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { fromLocal, localParts, type LocalParts } from '../core/time'
import type { Extra } from './LampPosts'
import { ALWAYS, LightField, WITH_LAMPS, WITH_POWER, type LightSpec } from '../render/Lights'

type Colour = readonly [number, number, number]
/** Colours of festive.bin in its order: warm, cool, blue, red, green, gold. */
const COLOURS: readonly Colour[] = [
  [1.32, 0.97, 0.45],
  [0.96, 1, 1.12],
  [0.25, 0.75, 6.2],
  [4.2, 0.13, 0.05],
  [0.05, 1.32, 0.38],
  [1.6, 0.9, 0.2],
]

const SOUTH_MAIN = 1
const LOWER_BEALE = 2
const TREE = 4
const GRACELAND = 8
/** Which of the sets above a group of festive.bin belongs to. */
const SET = [SOUTH_MAIN, LOWER_BEALE, TREE, GRACELAND, TREE]

let second = NaN
let parts: LocalParts
/** The wall clock in Memphis. It is asked for in every frame and worked out once a second. */
export function clock(ms: number): LocalParts {
  const s = Math.floor(ms / 1000)
  if (s !== second) {
    second = s
    parts = localParts(ms)
  }
  return parts
}

const within = (md: number, from: number, to: number) => (from <= to ? md >= from && md <= to : md >= from || md <= to)
const hours = (p: LocalParts) => p.hour + p.minute / 60 + p.second / 3600

/** The strings that burn at a moment, as a sum of the sets. Dates and hours as announced for the winter of 2026. */
export function strings(p: LocalParts): number {
  const md = p.month * 100 + p.day
  const h = hours(p)
  const winter = p.month < 7 ? p.year - 1 : p.year
  let on = p.year >= 2025 ? LOWER_BEALE : 0
  if (winter >= 2020 && within(md, 1120, 131) && h >= 16) on |= SOUTH_MAIN
  if (winter >= 2026 && within(md, 1121, 106) && (h >= 16.8 || h < 2)) on |= TREE
  if (within(md, 1119, 108) && h >= 16.8) on |= GRACELAND
  return on
}

const DAY = 86400000
const FIRST_HOME_WEEK = Date.UTC(2026, 2, 31)
const lit = (h: number, from: number, to: number) => smoothstep(from, from + 0.03, h) * (1 - smoothstep(to, to + 0.03, h))

/**
 * Floodlights at the ballpark and at the stadium, 0 to 1. Known evenings: the Redbirds played Sacramento at home while the
 * river crested on 10 May 2011 and were in Nashville when the bridge cracked in 2021; the Liberty Bowl of 2 January 2027
 * starts at half past six. Other dates follow the usual rhythm: every other week at home, Tuesday to Saturday.
 */
export function floodlights(p: LocalParts): { ballpark: number; stadium: number } {
  const md = p.month * 100 + p.day
  const h = hours(p)
  const day = Date.UTC(p.year, p.month - 1, p.day)
  const weekday = new Date(day).getUTCDay()
  const week = Math.floor((day - FIRST_HOME_WEEK) / (7 * DAY))
  const known = p.year * 10000 + md
  let home = within(md, 401, 920) && weekday >= 2 && week % 2 === 0
  if (known === 20110510) home = true
  if ((known >= 20210511 && known <= 20210516) || (known >= 20030722 && known <= 20030805)) home = false
  const bowl = known === 20270102
  const football = within(md, 901, 1128) && weekday === 6 && week % 2 === 0 && p.year !== 2003
  return { ballpark: home ? lit(h, 18.4, 22.3) : 0, stadium: bowl ? lit(h, 15.5, 22.7) : football ? lit(h, 17.2, 22.6) : 0 }
}

interface Show {
  /** Scene time of the first shell and length in seconds. */
  from: number
  lasts: number
  at: readonly [number, number, number]
  seed: number
}

/** Fireworks of an evening: Saturdays at eight above the ballpark while it is decked out, and at the turn of 2027. */
function show(ms: number, p: LocalParts): Show | null {
  const md = p.month * 100 + p.day
  if (p.hour === 20 && p.minute < 9 && (p.month < 7 ? p.year - 1 : p.year) >= 2026 && within(md, 1121, 103) && new Date(Date.UTC(p.year, p.month - 1, p.day)).getUTCDay() === 6)
    return { from: fromLocal(p.year, p.month, p.day, 20), lasts: 460, at: [1052, 20, 262], seed: p.day }
  const year = fromLocal(2027, 1, 1)
  return ms >= year && ms < year + 330000 ? { from: year, lasts: 320, at: [905, 24, 742], seed: 27 } : null
}

const GAP = 2.3
/** Seconds from the ground to the burst. */
const RISE = 2.1
const STARS = 60
const SHELL: readonly Colour[] = [COLOURS[5]!, COLOURS[3]!, [0.9, 1, 1.2], COLOURS[2]!, COLOURS[4]!, [2.6, 0.35, 3.4]]

/** How many shells a show has, and at which second each of them leaves the ground. The last part goes up four times as fast. */
function plan(s: Show): { count: number; launch: (i: number) => number } {
  const finale = s.lasts - 45
  const slow = Math.floor(finale / GAP)
  return { count: slow + Math.floor(45 / (GAP / 4)), launch: (i) => (i < slow ? i * GAP : finale + (i - slow) * (GAP / 4)) + hash01(i, s.seed, 1) * 1.1 }
}

/** The shells that burst between two moments, for whoever wants to hear them. */
export function bursts(from: number, to: number): { ms: number; rise: number; x: number; y: number; z: number; willow: boolean }[] {
  const s = show(to, localParts(to)) ?? show(from, localParts(from))
  if (!s) return []
  const { count, launch } = plan(s)
  const out = []
  for (let i = 0; i < count; i++) {
    const ms = s.from + (launch(i) + RISE) * 1000
    if (ms < from || ms > to) continue
    const r = (k: number) => hash01(i, s.seed, k)
    out.push({ ms, rise: RISE, x: s.at[0] + (r(3) - 0.5) * 34 + (r(5) - 0.5) * 16, y: s.at[1] + 72 + 48 * r(2), z: s.at[2] + (r(4) - 0.5) * 34, willow: r(6) > 0.72 })
  }
  return out
}

/** Adds the shells in the air: a pure function of the seconds since the show began. */
function burst(field: LightField, s: Show, t: number): void {
  const { count, launch } = plan(s)
  for (let i = 0; i < count; i++) {
    const age = t - launch(i)
    if (age < 0 || age > 6) continue
    const r = (k: number) => hash01(i, s.seed, k)
    const top = 72 + 48 * r(2)
    const rise = RISE
    const x = s.at[0] + (r(3) - 0.5) * 34
    const z = s.at[2] + (r(4) - 0.5) * 34
    const lean = (r(5) - 0.5) * 16
    if (age < rise) {
      const u = age / rise
      field.add({ x: x + lean * u, y: s.at[1] + top * (1 - (1 - u) * (1 - u)), z, color: COLOURS[5]!, candela: 22 * (1 - u * 0.6), size: 0.1 })
      continue
    }
    const a = age - rise
    const willow = r(6) > 0.72
    const life = willow ? 3.6 : 2.3
    if (a > life) continue
    const size = (willow ? 30 : 20 + 14 * r(7)) * (1 - Math.exp(-2.4 * a))
    const fall = (willow ? 2.6 : 1.5) * a * a
    const colour = willow ? COLOURS[5]! : SHELL[Math.floor(r(8) * SHELL.length)]!
    const ring = !willow && r(9) > 0.8
    const fade = Math.exp(-(willow ? 0.7 : 1.1) * a) * (1 - smoothstep(life * 0.7, life, a))
    for (let k = 0; k < STARS; k++) {
      const up = ring ? 0.25 * Math.sin(k) : 1 - (2 * (k + 0.5)) / STARS
      const flat = Math.sqrt(1 - up * up)
      const turn = k * 2.399963 + r(10) * 6
      const spark = a > life * 0.55 ? 0.35 + 1.3 * hash01(k, i, Math.floor(t * 18)) : 1
      field.add({ x: x + lean + size * flat * Math.cos(turn), y: s.at[1] + top + size * up - fall, z: z + size * flat * Math.sin(turn), color: colour, candela: 95 * fade * spark, size: 0.16 })
    }
    if (a < 0.12) field.add({ x: x + lean, y: s.at[1] + top, z, color: [1, 1, 1], candela: 2600 * (1 - a / 0.12), size: 1.2 })
  }
}

/** Beale and Second on New Year's Eve: the crossing, and the way the street runs from there to the east. */
const CROSSING = { e: 599, n: -560.5, y: 21, along: [0.952, -0.305] as const }
const TREE_POST: Extra = { name: 'holiday_tree', e: 506.5, n: -441.8, y: 25.3, az: 0 }
const STAGE_POST: Extra = { name: 'stage', e: CROSSING.e, n: CROSSING.n, y: CROSSING.y, az: Math.atan2(CROSSING.along[1], CROSSING.along[0]) }

export class Festive {
  private groups: { set: number; lights: LightSpec[] }[] = []
  private still = new LightField(5200, false)
  private live = new LightField(1500)
  private shown = -1
  private asked = { parts: null as LocalParts | null, newYear: false, burning: false }
  readonly meshes = [this.still.mesh, this.live.mesh]
  /** Sets that burn now. */
  private on = 0
  /** Models that go with them, drawn along with the lamp posts. */
  extras: readonly Extra[] = []

  constructor(raw: ArrayBuffer) {
    const v = new DataView(raw)
    if (v.getUint32(0, true) !== 0x46504d4c) throw new Error('not a file of festive lamps')
    let at = 8
    for (let g = v.getUint32(4, true); g > 0; g--) {
      const set = SET[v.getUint8(at)]!
      const color = COLOURS[v.getUint8(at + 1)]!
      const twinkle = v.getUint8(at + 2) > 0
      const size = v.getUint8(at + 3) / 100
      const candela = v.getFloat32(at + 4, true)
      const o = [v.getFloat32(at + 8, true), v.getFloat32(at + 12, true), v.getFloat32(at + 16, true)] as const
      const count = v.getUint32(at + 20, true)
      at += 24
      const lights: LightSpec[] = []
      for (let i = 0; i < count; i++, at += 6) {
        const l: LightSpec = { x: o[0] + v.getInt16(at, true) / 50, y: o[1] + v.getInt16(at + 2, true) / 50, z: -(o[2] + v.getInt16(at + 4, true) / 50), color, candela, size, power: set === LOWER_BEALE ? WITH_LAMPS : WITH_POWER }
        if (twinkle && hash01(i, count) > 0.72) Object.assign(l, { period: 2.2 + 3 * hash01(i, 3), duty: 0.8, phase: hash01(i, 4) })
        lights.push(l)
      }
      this.groups.push({ set, lights })
    }
    this.still.end()
    this.live.end()
  }

  update(ms: number, newYear: boolean, lamps: number, calm: boolean): void {
    const p = clock(ms)
    const { asked } = this
    if (asked.parts !== p || asked.newYear !== newYear || asked.burning !== lamps > 0) {
      asked.parts = p
      asked.newYear = newYear
      asked.burning = lamps > 0
      this.on = strings(p) & (lamps > 0 ? 15 : SOUTH_MAIN | TREE)
      if (this.on !== this.shown) {
        this.shown = this.on
        this.still.begin()
        for (const g of this.groups) if (g.set & this.on) for (const l of g.lights) this.still.add(l)
        this.still.end()
      }
      const extras = (p.month === 12 || p.month === 1) && strings({ ...p, hour: 20 }) & TREE ? (newYear ? [TREE_POST, STAGE_POST] : [TREE_POST]) : newYear ? [STAGE_POST] : []
      if (extras.length !== this.extras.length) this.extras = extras
    }
    const fire = show(ms, p)
    if (!fire && !newYear && this.live.count === 0) return
    this.live.begin()
    // With reduced motion the lamps stand still and the record is up before midnight and down after it.
    if (newYear) this.party(calm ? Math.floor(ms / 60000) * 60000 : ms)
    if (fire && !calm) burst(this.live, fire, (ms - fire.from) / 1000)
    this.live.end()
  }

  /** Moving lamps over the stage and the record, which comes down during the last minute and turns at 33 1/3 a minute. */
  private party(ms: number): void {
    const { e, n, y, along } = CROSSING
    const t = ms / 1000
    const beat = Math.floor(t * 1.9)
    for (let i = 0; i < 16; i++) {
      const off = (i - 7.5) * 0.85
      const c = SHELL[(beat + (i >> 1) * (1 + (beat >> 4) % 3)) % SHELL.length]!
      const swing = Math.sin(t * 0.9 + i * 0.7) * 0.5
      const d = [along[0] + along[1] * -swing, -0.12 + 0.3 * Math.sin(t * 0.6 + i), -(along[1] + along[0] * swing)] as const
      const l = Math.hypot(...d)
      this.live.add({ x: e - along[1] * off, y: y + 7.2, z: -(n + along[0] * off), color: c, candela: 5200, dir: [d[0] / l, d[1] / l, d[2] / l], cone: 0.93, spill: 0.018, size: 0.14, power: ALWAYS })
    }
    const left = (fromLocal(2027, 1, 1) - ms) / 60000
    const high = y + 8.2 + 7.4 * Math.min(Math.max(left, 0), 1)
    const spin = (t * (100 / 3 / 60) * Math.PI * 2) % (Math.PI * 2)
    const dot = (r: number, a: number, color: Colour, candela: number) => {
      const s = Math.sin(a) * r
      this.live.add({ x: e + 1.2 + -along[1] * s, y: high + Math.cos(a) * r, z: -(n - 0.4 + along[0] * s), color, candela, size: 0.05, power: ALWAYS })
    }
    for (let i = 0; i < 64; i++) dot(1.9, (i / 64) * Math.PI * 2 + spin, COLOURS[5]!, left <= 0 ? 14 + 20 * hash01(i, Math.floor(t * 9)) : 9)
    // The shine that lies across the grooves of a turning record, and its label.
    for (let i = 0; i < 40; i++) dot(0.75 + (i % 10) * 0.11, (i < 20 ? 0.5 : 0.5 + Math.PI) + ((i % 20) / 20 - 0.5) * 0.5 + spin, COLOURS[1]!, 1.5)
    for (let i = 0; i < 18; i++) dot(0.18 + 0.2 * (i % 3) * 0.9, i * 2.4 + spin, COLOURS[3]!, 2.6)
  }
}
