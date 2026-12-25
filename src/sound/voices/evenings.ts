/** Evenings unlike the others: fireworks over downtown, and people by the thousand at a game. */
import { smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import { localParts } from '../../core/time'
import type { City } from '../../city/City'
import { showLight, tipOff } from '../../city/gameNights'
import { bursts, floodlights } from '../../world/Festive'
import type { StreetLights } from '../../world/StreetLights'
import type { World } from '../../world/World'
import { bearing, type Here } from '../listener'
import { SPEED_OF_SOUND, airCutoff, fall, heard } from '../loudness'
import type { Point } from '../places'
import type { Booth } from './booth'
import { Loop } from './loop'

/** dB(A) at thirty metres of a bursting shell and of the mortar that throws it. */
const BURST = 112
const MORTAR = 96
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
  if (showLight('shell', ms, 1, 0)[3] > 0.5) out.push({ at: [5965, 25], up: 27, level: 58, lively: 0.12, indoors: false })
  return out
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
  private readonly heard = new Set<string>()
  private asked = -1
  private looked = -1
  private place: Gathering | null = null

  constructor(
    private readonly booth: Booth,
    private readonly world: World,
  ) {
    const strip = booth.graph.field.rhythm
    this.crowd = new Loop(booth, () => booth.bakery.get('loop', { name: 'crowd' }), strip, { glide: 0.6 })
    this.cheer = new Loop(booth, () => booth.bakery.get('loop', { name: 'cheer' }), strip, { glide: 0.16 })
  }

  update(h: Here, still: number): void {
    this.people(h, still)
    this.fireworks(h)
  }

  private people(h: Here, still: number): void {
    if (this.looked < 0 || h.now - this.looked > 1.5) {
      this.looked = h.now
      const near = (g: Gathering): number => Math.hypot(h.east - g.at[0], h.north - g.at[1])
      this.place = gatherings(h.ms, this.world.ctx.city.levers.event).sort((a, b) => b.level - 20 * Math.log10(near(b) + 60) - a.level + 20 * Math.log10(near(a) + 60))[0] ?? null
    }
    const g = this.place
    if (!g) {
      this.crowd.set({ level: 0 }, h.now)
      this.cheer.set({ level: 0 }, h.now)
      return
    }
    const p = bearing(h, g.at[0], g.up, -g.at[1])
    // Inside the crowd it does not grow any louder.
    const d = Math.hypot(p.distance, 45)
    const level = g.level + 6 - 20 * Math.log10(d / 30) - d / 260
    const cutoff = g.indoors ? 340 : airCutoff(d)
    const where = { pan: p.pan * smoothstep(20, 120, p.distance) * 0.85, cutoff, wet: 0.2 + 0.2 * smoothstep(50, 400, d) }
    this.crowd.set({ level: heard(level) * still, ...where }, h.now)
    const loud = h.events ? cheering(h.ms, g.lively) : 0
    this.cheer.set({ level: loud > 0.02 ? heard(level + 13) * loud * still : 0, ...where }, h.now)
  }

  /** The flash is there at once and the bang three seconds a kilometre later, so what burst a while ago may still be on its way. */
  private fireworks(h: Here): void {
    if (h.now - this.asked < LOOK) return
    this.asked = h.now
    const lights = this.world.get<StreetLights>('streetlights')
    // Whoever does not see them would only wonder.
    if (!h.events || !lights?.festive || lights.calm) return this.heard.clear()
    const all = bursts(h.ms - (REACH / SPEED_OF_SOUND) * 1000, h.ms + 3500)
    if (!all.length) return this.heard.clear()
    for (const s of all) {
      const seed = Math.floor(hash01(Math.round(s.ms), 621) * 4)
      this.bang(h, `${s.ms}`, s.ms, s.x, s.y, s.z, BURST, () => this.booth.bakery.get('shell', { seed: seed % (s.willow ? 2 : 4), crackle: s.willow }, 1))
      this.bang(h, `${s.ms} up`, s.ms - s.rise * 1000, s.x, s.y - 90, s.z, MORTAR, () => this.booth.bakery.get('mortar', { seed: seed % 2 }, 2))
    }
  }

  private bang(h: Here, key: string, ms: number, x: number, y: number, z: number, loud: number, sound: () => AudioBuffer | null): void {
    if (this.heard.has(key)) return
    const p = bearing(h, x, y, z)
    const wait = (ms - h.ms) / 1000 / h.rate + p.distance / SPEED_OF_SOUND
    if (p.distance > REACH || wait < -0.15) return
    const level = fall(loud, p.distance) - p.distance / 170
    const buffer = level > 26 ? sound() : null
    if (!buffer || wait > NOTICE) return
    this.heard.add(key)
    const { booth } = this
    const { rhythm } = booth.graph.field
    const pan = booth.pan(p.pan * 0.75, rhythm.dry)
    const tone = booth.filter('lowpass', airCutoff(p.distance), 0.6, pan)
    pan.connect(booth.gain(0.35, rhythm.wet))
    booth.shot(buffer, h.now + Math.max(0, wait), heard(level) * 1.15, tone, { rate: 0.88 + 0.26 * hash01(Math.round(ms), 622), steady: true, own: true })
  }
}
