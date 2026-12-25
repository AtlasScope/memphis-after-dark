/** People, wherever they are out, and evenings unlike the others: fireworks over the city, thousands at a game. */
import { clamp, smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import { localParts } from '../../core/time'
import { backyards, bursts, showsAt, type Burst, type Kind, type SiteName } from '../../city/celebrations'
import type { City } from '../../city/City'
import { showLight, tipOff } from '../../city/gameNights'
import { density } from '../../city/people'
import { floodlights } from '../../world/Festive'
import type { World } from '../../world/World'
import { bearing, type Here } from '../listener'
import { Masking, SPEED_OF_SOUND, airCutoff, fall, heard } from '../loudness'
import { BEALE, toSegment, type Point } from '../places'
import type { Stars } from '../synth/bangs'
import type { Booth } from './booth'
import { Loop } from './loop'
import { Slots } from './slots'

/** dB(A) at thirty metres of a bursting four-inch shell and of the mortar that throws it. */
const BURST = 112
const MORTAR = 96
/** Flash powder is louder than the black powder that opens a shell of stars. */
const SALUTE = 6
/** What is heard of the stars themselves: from which part of their life on, and how loud. The same moments as in the picture. */
const STARS: Partial<Record<Kind, readonly [name: Stars, from: number, loud: number]>> = {
  crackle: ['crackle', 0.69, 102],
  crossette: ['split', 0.42, 100],
  willow: ['sizzle', 0.08, 88],
  brocade: ['sizzle', 0.08, 88],
  strobe: ['sizzle', 0.14, 85],
}
/** Below this a mortar or a star is lost under the bursts, and a burst under the city, dB(A). */
const FAINT = 38
const FAR = 31
/** Farther than this the bangs drown in the city, metres. */
const REACH = 7000
/** Seconds between two looks at the sky, and how far ahead a bang is handed over. */
const LOOK = 0.3
const NOTICE = 0.6

/** People gathered in one place. */
export interface Gathering {
  at: Point
  up: number
  /** dB(A) sixty metres away while nothing happens. */
  level: number
  /** Share of the time in which there is something to cheer about. */
  lively: number
  /** Behind walls and a roof. */
  indoors: boolean
  /** Scene time of the last shell of the show they came for. */
  ends?: number
}

/** Where people stand to watch a show. Beale Street has a crowd of its own at the turn of the year. */
const LOOKOUTS: Partial<Record<SiteName, readonly [at: Point, up: number, level: number]>> = {
  island: [[-180, -760], 16, 66],
  tomLee: [[-240, -860], 16, 60],
  ballpark: [[1003, -232], 20, 66.5],
  liberty: [[7440, -2560], 36, 62],
  graceland: [[2900, -11080], 36, 60],
}

/** The ice on the field of AutoZone Park at the holidays: place, days and hours of public/data/models/peabody.diamond.area.json. */
export const RINK = { at: [1007.6, -195.7] as Point, up: 13.2, season: [1121, 103], hours: [17.5, 22] } as const
/** dB(A) at thirty metres of all blades together, and of one skater who stops. */
const BLADES = 54
const HALT = 55

/** Whether people are skating. */
export function skating(ms: number): boolean {
  const p = localParts(ms)
  const day = p.month * 100 + p.day
  const hour = p.hour + p.minute / 60
  return (day >= RINK.season[0] || day <= RINK.season[1]) && hour >= RINK.hours[0] && hour < RINK.hours[1]
}

/** dB(A) on foot among people of whom ten are within fifty metres, less the ten decibels that they add up to. */
const MURMUR = 34

/** What is heard of people who are simply out: a warm evening at Cooper-Young, noon on Main Street. `up` is how high above them one listens. */
export function murmur(people: number, up: number): number {
  // Everybody within fifty metres has a share in it, the nearest the largest.
  const reach = Math.log((2500 + up * up) / (9 + up * up)) / 5.5
  // Three strangers do not talk, and a crowd has to talk over itself.
  return people > 3 ? (MURMUR + 10 * Math.log10(people * reach) + 8 * smoothstep(60, 500, people)) * smoothstep(3, 9, people) : 0
}

/** Hours from the tip-off to the final buzzer. */
const GAME = 2.4

/** Who has come together at this hour: under the floodlights of the ballpark or the stadium, in and around the arena, or on the lawn before the bandshell. */
export function gatherings(ms: number, event: City['levers']['event']): Gathering[] {
  const p = localParts(ms)
  const { ballpark, stadium } = floodlights(p)
  const out: Gathering[] = []
  // The lights burn before the first pitch and after the last; people come later and leave sooner.
  if (ballpark > 0.5 && (p.hour > 18 || p.minute > 35)) out.push({ at: [1003, -232], up: 20, level: 66, lively: 0.16, indoors: false })
  // The bowl in January is lit three hours before it kicks off at half past six; until then people only find their seats.
  const waiting = p.month === 1 && p.hour * 60 + p.minute < 1110
  if (stadium > 0.5 && p.hour < 22 && !(waiting && p.hour < 17)) out.push({ at: [7530, -2649], up: 40, level: waiting ? 68 : 74, lively: waiting ? 0.05 : 0.3, indoors: false })
  // Past midnight it is still the evening before.
  const late = p.hour < 5
  const start = tipOff(late ? localParts(ms - 6 * 3600000) : p, event)
  if (start !== null) {
    const t = p.hour + p.minute / 60 + (late ? 24 : 0) - start
    if (t >= 0 && t < GAME) out.push({ at: [841, -751], up: 28, level: 58, lively: 0.35, indoors: true })
    // A full arena empties onto the pavement at once.
    const leaving = smoothstep(GAME - 0.05, GAME + 0.3, t) * (1 - smoothstep(GAME + 0.7, GAME + 1.6, t))
    if (leaving > 0.02) out.push({ at: [800, -690], up: 24, level: 50 + 15 * Math.sqrt(leaving), lively: 0.03, indoors: false })
  }
  if (skating(ms)) out.push({ at: RINK.at, up: RINK.up, level: 53, lively: 0.05, indoors: false })
  if (showLight('shell', ms, 1, 0)[3] > 0.5) out.push({ at: [5965, 25], up: 27, level: 58, lively: 0.12, indoors: false })
  for (const s of showsAt(ms)) {
    const from = LOOKOUTS[s.site]
    if (from) out.push({ at: from[0], up: from[1], level: from[2], lively: 0.14, indoors: false, ends: s.ms + s.lasts * 1000 })
  }
  return out
}

/** 0..1: the applause after the last shell, `s` seconds later. */
export const applause = (s: number): number => smoothstep(0.8, 2.4, s) * Math.exp(-Math.max(0, s - 5) / 4)

/** Everything that bursts over the city between two moments, the small ones above the back yards as well. */
export function aloft(from: number, to: number): Burst[] {
  const small = backyards(from - 3000, to, 0).map(({ at, rise, to: [x, y, z], ...s }) => ({ ...s, ms: (at + rise) * 1000, rise, x, y, z, willow: false }))
  return [...bursts(from, to), ...small.filter((s) => s.ms > from && s.ms <= to)]
}

/** 0..1: how loudly people cheer at a moment. They rise together and sit down one by one. */
export function cheering(ms: number, lively: number): number {
  const length = 16
  const t = ms / 1000
  const slot = Math.floor(t / length)
  let best = 0
  for (const k of [slot, slot - 1]) {
    if (hash01(k, 611) > lively * 1.5) continue
    const age = t - (k + hash01(k, 612) * 0.7) * length
    const hold = 1.2 + 4 * hash01(k, 613)
    if (age > 0) best = Math.max(best, (0.45 + 0.55 * hash01(k, 614)) * smoothstep(0, 0.7, age) * Math.exp(-Math.max(0, age - hold) / 2.2))
  }
  return best
}

export class Evenings {
  private readonly crowd: Loop
  private readonly cheer: Loop
  private readonly blades: Loop
  private readonly halts = new Slots(1700)
  /** Bangs that are done with, and when they were due. */
  private readonly heard = new Map<string, number>()
  private readonly masking = new Masking()
  private asked = -1
  private looked = -1
  private place: Gathering | null = null
  /** People out within fifty metres. */
  private around = 0
  /** How thickly the bangs fall, about as many as in the last second, and when the last one was due. */
  private thick = 0
  private due = 0

  constructor(
    private readonly booth: Booth,
    private readonly world: World,
  ) {
    const strip = booth.graph.field.rhythm
    this.crowd = new Loop(booth, () => booth.bakery.get('loop', { name: 'crowd' }), strip, { twin: true, glide: 0.6 })
    this.cheer = new Loop(booth, () => booth.bakery.get('loop', { name: 'cheer' }), strip, { glide: 0.16 })
    this.blades = new Loop(booth, () => booth.bakery.get('loop', { name: 'skates' }), strip, { twin: true, glide: 0.4 })
  }

  update(h: Here, still: number): void {
    this.people(h, still)
    this.ice(h)
    this.fireworks(h)
  }

  private people(h: Here, still: number): void {
    if (this.looked < 0 || h.now - this.looked > 1.5) {
      this.looked = h.now
      const near = (g: Gathering): number => Math.hypot(h.east - g.at[0], h.north - g.at[1])
      const { levers } = this.world.ctx.city
      this.place = gatherings(h.ms, levers.event).sort((a, b) => b.level - 20 * Math.log10(near(b) + 60) - a.level + 20 * Math.log10(near(a) + 60))[0] ?? null
      // Beale Street has voices of its own.
      const aside = smoothstep(120, 260, toSegment(h.east, h.north, BEALE).distance)
      this.around = aside > 0 && h.up < 400 ? aside * density([h.east, h.north], h.ms, levers) : 0
    }
    const amid = { level: heard(murmur(this.around, h.up)) * still, pan: 0, cutoff: airCutoff(25 + h.up), wet: 0.3 }
    const g = this.place
    if (!g) {
      this.crowd.set(amid, h.now)
      this.cheer.set({ level: 0 }, h.now)
      return
    }
    const p = bearing(h, g.at[0], g.up, -g.at[1])
    // Inside the crowd it does not grow any louder.
    const d = Math.hypot(p.distance, 45)
    const level = g.level + 6 - 20 * Math.log10(d / 30) - d / 260
    const cutoff = g.indoors ? 340 : airCutoff(d)
    const where = { pan: p.pan * smoothstep(20, 120, p.distance) * 0.85, cutoff, wet: 0.2 + 0.2 * smoothstep(50, 400, d) }
    const there = heard(level) * still
    this.crowd.set(amid.level > there ? amid : { level: there, ...where }, h.now)
    const loud = h.events ? Math.max(cheering(h.ms, g.lively), g.ends ? applause((h.ms - g.ends) / 1000) : 0) : 0
    this.cheer.set({ level: loud > 0.02 ? heard(level + 13) * loud * still : 0, ...where }, h.now)
  }

  private ice(h: Here): void {
    const p = bearing(h, RINK.at[0], RINK.up, -RINK.at[1])
    const d = Math.hypot(p.distance, 14)
    const level = d < 700 && skating(h.ms) ? fall(BLADES, d) - d / 150 : 0
    const cutoff = airCutoff(d)
    const side = p.pan * smoothstep(10, 60, p.distance) * 0.8
    this.blades.set({ level: heard(level) * h.motion, pan: side, cutoff, wet: 0.25 }, h.now)
    if (level < 30) return
    this.halts.due(h, (slot, at) => {
      if (hash01(slot, 631) > 0.45) return
      const b = this.booth.bakery.get('halt', { seed: Math.floor(hash01(slot, 632) * 4) }, 3)
      if (!b) return
      const aside = clamp(side + (hash01(slot, 633) - 0.5) * 1.2 * smoothstep(160, 20, p.distance), -0.9, 0.9)
      this.booth.event(b, at + 0.8 * hash01(slot, 634), this.booth.graph.field.rhythm, { level: heard(level + HALT - BLADES - 9 * hash01(slot, 635)) * h.motion, pan: aside, cutoff, rate: 0.9 + 0.2 * hash01(slot, 636), wet: 0.25 })
    })
  }

  /** The flash is there at once and the bang three seconds a kilometre later, so what burst a while ago may still be on its way. */
  private fireworks(h: Here): void {
    if (h.now - this.asked < LOOK) return
    this.asked = h.now
    // Whoever does not see them would only wonder.
    const all = h.events && this.world.get('fireworks') ? aloft(h.ms - (REACH / SPEED_OF_SOUND) * 1000, h.ms + 3500) : []
    if (!all.length) return this.heard.clear()
    // Over the back yards it goes on for hours.
    for (const [key, at] of this.heard) if (at < h.now - 5) this.heard.delete(key)
    const { bakery } = this.booth
    for (const s of all) {
      const key = `${s.ms} ${s.x}`
      const seed = Math.floor(hash01(Math.round(s.ms), 621) * 4)
      // Twice the calibre is twice the pressure, and a deeper voice.
      const size = 20 * Math.log10(s.inches / 4)
      const pitch = Math.pow(4 / s.inches, 0.4)
      const mine = s.kind === 'mine'
      this.bang(h, { key: `${key} up`, ms: s.ms - s.rise * 1000, at: s.from, loud: MORTAR + size + (mine ? 8 : 0), least: FAINT, pitch, sound: () => bakery.get('mortar', { seed: seed % 2 }, 2) })
      // A comet has nothing to burst, and a mine has done so in its mortar.
      if (mine || s.kind === 'comet') continue
      const at = [s.x, s.y, s.z] as const
      const salute = s.kind === 'salute'
      this.bang(h, { key, ms: s.ms, at, loud: BURST + size + (salute ? SALUTE : 0), least: FAR, pitch, sound: () => bakery.get('shell', { seed: salute ? seed % 2 : seed, salute }, 1) })
      const stars = STARS[s.kind]
      if (stars) this.bang(h, { key: `${key} stars`, ms: s.ms + stars[1] * s.life * 1000, at, loud: stars[2] + size / 2, least: FAINT, pitch: 1, sound: () => bakery.get('stars', { name: stars[0], seed: seed % 2 }, 2) })
    }
  }

  private bang(h: Here, b: { key: string; ms: number; at: readonly [x: number, y: number, z: number]; loud: number; least: number; pitch: number; sound: () => AudioBuffer | null }): void {
    if (this.heard.has(b.key)) return
    const p = bearing(h, ...b.at)
    const wait = (b.ms - h.ms) / 1000 / h.rate + p.distance / SPEED_OF_SOUND
    if (p.distance > REACH || wait < -0.15) return
    const { light } = this.booth
    const level = fall(b.loud, p.distance) - p.distance / 170
    const buffer = level > b.least + (light ? 8 : 0) ? b.sound() : null
    if (!buffer || wait > NOTICE) return
    const at = h.now + Math.max(0, wait)
    this.heard.set(b.key, at)
    if (!this.masking.passes(level, at, light ? 7 : 12)) return
    // In a finale they share the loudness, as an ear would make them after the first few.
    this.thick = this.thick * Math.exp(-Math.max(0, at - this.due) / 0.9) + 1
    this.due = Math.max(this.due, at)
    this.booth.event(buffer, at, this.booth.graph.field.rhythm, {
      level: heard(level) * 1.15 * Math.pow(this.thick, -0.2),
      pan: p.pan * 0.75,
      cutoff: airCutoff(p.distance),
      wet: 0.3,
      rate: b.pitch * (0.93 + 0.14 * hash01(Math.round(b.ms), 622)),
    })
  }
}
