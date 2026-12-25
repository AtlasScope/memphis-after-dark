/** What the city does by the clock: a church counts the hours, the sirens are tested on Wednesdays, and five ducks go up to bed at five. */
import { clamp, curve } from '../../core/math'
import { hash01 } from '../../core/random'
import { localHour, localParts, localWeekday } from '../../core/time'
import type { City } from '../../city/City'
import { bearing, type Here } from '../listener'
import { SPEED_OF_SOUND, airCutoff, fall, heard } from '../loudness'
import type { Point } from '../places'
import { TAU } from '../synth/core'
import { ROTOR } from '../synth/signals'
import type { Booth } from './booth'
import { Loop } from './loop'
import { Slots } from './slots'

const HOUR = 3600000
/** Little Flower Church on Jackson Avenue and its belfry. */
const CHURCH: Point = [5182, 1736]
const BELFRY = 43
/** The Duck Palace on the roof of the Peabody. */
const PALACE: Point = [732, -273]
const ROOF = 63
/** dB(A) thirty metres away. */
const BELL = 90
const SIREN = 112
const DUCK = 57
/** Voices among them. A drake only whispers, so of the five that is the hens. */
const DUCKS = 4

/** Seconds between two strokes of the bell. */
const SWING = 2.6
/** The Angelus, in strokes: three times three with time for a prayer after each, then nine. */
const ANGELUS = [0, 1, 2, 5.5, 6.5, 7.5, 11, 12, 13, 17, 18, 19, 20, 21, 22, 23, 24, 25] as const

/**
 * Seconds after a full hour at which the bell is struck: the hours, one stroke for the half hour, the Angelus at noon and at six,
 * and nothing after nine at night or before eight. A hymn comes with it, but which one is not said, so it is left out.
 */
export function strokes(hour: number): number[] {
  if (hour < 8 || hour > 21) return []
  const count = hour % 12 || 12
  const out = Array.from({ length: count }, (_, i) => i * SWING)
  if (hour === 12 || hour === 18) for (const s of ANGELUS) out.push((count + 4 + s) * SWING)
  if (hour < 21) out.push(1800)
  return out
}

/** Seconds a test of the sirens lasts. The hour of it is announced, the length is a guess. */
const TEST = 60

/** Seconds since the button was pressed for the weekly test, or below zero. There is none when the sky could make people take it for real. */
export function sinceTest(ms: number, weather: City['levers']['weather']): number {
  if (weather !== 'clear' && weather !== 'fair') return -1
  const p = localParts(ms)
  if (p.hour !== 15 || p.minute < 30 || p.minute > 32 || localWeekday(ms) !== 3) return -1
  return (p.minute - 30) * 60 + p.second + (ms % 1000) / 1000
}

/** 0..1: how fast a siren turns. It takes ten seconds to come up and half a minute to run down. */
export function spin(seconds: number): number {
  return seconds <= 0 ? 0 : (1 - Math.exp(-Math.min(seconds, TEST) / 2.6)) * Math.exp(-Math.max(0, seconds - TEST) / 8)
}

interface Siren {
  id: number
  at: Point
  /** Against the pitch of the loop: two kinds are common, one at 500 hertz and one at 790. */
  pitch: number
  /** Where its horn points when the test begins, in turns, and how many seconds later than the first it starts. */
  turn: number
  late: number
}

/** Memphis has 105 sirens, one on every seven or eight square kilometres. Where each stands is not published, so these places are made up. */
const SPACING = 2900

export function sirensAround(east: number, north: number): Siren[] {
  const out: Siren[] = []
  const row = Math.round(north / SPACING)
  for (let j = row - 1; j <= row + 1; j++) {
    const shift = j & 1 ? 0.5 : 0
    const column = Math.round(east / SPACING - shift)
    for (let i = column - 1; i <= column + 1; i++) {
      const e = (i + shift + 0.4 * (hash01(i, j, 631) - 0.5)) * SPACING
      const n = (j + 0.4 * (hash01(i, j, 632) - 0.5)) * SPACING
      // Not in the river, and Arkansas has its own.
      if (e < (n < -3500 ? -900 : 300)) continue
      const small = hash01(i, j, 633) < 0.6
      out.push({ id: i * 1000 + j, at: [e, n], pitch: ((small ? 790 : 500) / ROTOR) * (0.985 + 0.03 * hash01(i, j, 634)), turn: hash01(i, j, 635), late: 1.5 * hash01(i, j, 636) })
    }
  }
  const far = (s: Siren): number => Math.hypot(s.at[0] - east, s.at[1] - north)
  // The nearest three, always in the same order, so that each keeps its voice.
  return out
    .sort((a, b) => far(a) - far(b))
    .slice(0, 3)
    .sort((a, b) => a.id - b.id)
}

/** 0..1 by the hour: how much the ducks have to say on their roof. From eleven to five they are in the fountain of the lobby. */
export function quacking(hour: number): number {
  if (hour > 10.95 && hour < 17.1) return 0
  return curve(
    [
      [0, 0.07],
      [5, 0.07],
      [6.5, 0.4],
      [10.95, 0.35],
      [17.1, 0.85],
      [17.6, 0.4],
      [20, 0.18],
      [24, 0.07],
    ],
    hour,
  )
}

export class Hours {
  private readonly tower = new Slots(200, 0.3)
  private readonly talk = new Slots(4300, 0.3)
  private readonly horns: Loop[]
  private near: Siren[] = []
  private chosen = -1
  private hour = { index: NaN, strokes: [] as readonly number[] }

  constructor(
    private readonly booth: Booth,
    private readonly city: City,
  ) {
    this.horns = [0, 1, 2].map(() => new Loop(booth, () => booth.bakery.get('loop', { name: 'siren' }), booth.graph.field.nature, { glide: 0.2 }))
  }

  update(h: Here, still: number): void {
    this.bells(h)
    this.sirens(h, still)
    this.ducks(h)
  }

  private bells(h: Here): void {
    const p = bearing(h, CHURCH[0], BELFRY, -CHURCH[1])
    // The strokes come from loudspeakers in the tower, so a blackout silences them.
    if (p.distance > 3500 || h.outage > 0.5) return
    const s = (h.ms % HOUR) / 1000
    if (s > 3560 || s < 110 || (s > 1760 && s < 1802)) this.booth.bakery.get('bell', { seed: 0 }, 2)
    this.tower.due(h, (slot, at) => {
      const ms = slot * 200
      const index = Math.floor(ms / HOUR)
      if (this.hour.index !== index) this.hour = { index, strokes: strokes(Math.floor(localHour(index * HOUR) + 0.01)) }
      const t = (ms - index * HOUR) / 1000
      for (const k of this.hour.strokes) if (k >= t && k < t + 0.2) this.once(h, 'bell', at + (k - t) / h.rate, p, fall(BELL, p.distance) - p.distance / 240, 1)
    })
  }

  private once(h: Here, what: 'bell' | 'duck', at: number, p: { distance: number; pan: number }, level: number, rate: number, seed = 0): void {
    const { booth } = this
    const b = what === 'bell' ? booth.bakery.get('bell', { seed }, 2) : this.quack(seed)
    if (!b || level < 14) return
    const { nature } = booth.graph.field
    const pan = booth.pan(p.pan * 0.85, nature.dry)
    pan.connect(booth.gain(0.25 + 0.2 * h.canyon, nature.wet))
    const tone = booth.filter('lowpass', airCutoff(p.distance), 0.6, pan)
    booth.shot(b, at + p.distance / SPEED_OF_SOUND, heard(level), tone, { rate, steady: true, own: true })
  }

  private quack(who: number): AudioBuffer | null {
    return this.booth.bakery.get('bird', { name: 'duck', seed: who }, 2)
  }

  private sirens(h: Here, still: number): void {
    const due = h.events && h.hour > 15.48 && h.hour < 15.56
    const s = due ? sinceTest(h.ms, this.city.levers.weather) : -1
    if (due && s < 0 && localWeekday(h.ms) === 3) this.booth.bakery.get('loop', { name: 'siren' }, 3)
    if (s < 0) {
      this.chosen = -1
      for (const l of this.horns) l.set({ level: 0 }, h.now)
      return
    }
    if (this.chosen < 0 || h.now - this.chosen > 1) {
      this.chosen = h.now
      this.near = sirensAround(h.east, h.north)
    }
    this.horns.forEach((loop, i) => {
      const a = this.near[i]
      if (!a) return loop.set({ level: 0 }, h.now)
      const p = bearing(h, a.at[0], 34, -a.at[1])
      const d = p.distance
      const speed = spin(s - a.late - d / SPEED_OF_SOUND)
      // The horn goes round three times a minute, and most of the sound goes where it points.
      const facing = Math.pow(0.5 + 0.5 * Math.cos(TAU * (s / 20 + a.turn)), 1.5)
      const level = speed > 0.02 ? fall(SIREN, d) - d / 170 - 14 * (1 - facing) + 40 * Math.log10(speed) : 0
      loop.set({ level: heard(level) * still, pan: p.pan * 0.8, cutoff: airCutoff(d), rate: Math.max(0.05, speed) * a.pitch, wet: 0.35 }, h.now)
    })
  }

  private ducks(h: Here): void {
    const p = bearing(h, PALACE[0], ROOF, -PALACE[1])
    if (p.distance > 320) return
    const eager = quacking(h.hour)
    // All four voices are made at once: a call that has to be ordered first would come too late.
    if (eager > 0) for (let who = 0; who < DUCKS; who++) this.quack(who)
    this.talk.due(h, (slot, at) => {
      if (hash01(slot, 641) >= eager) return
      const who = Math.floor(hash01(slot, 642) * DUCKS)
      this.once(h, 'duck', at + hash01(slot, 643) * 2.5, p, fall(DUCK, p.distance) - 5 * clamp(hash01(slot, 644)), 0.93 + 0.14 * hash01(who, 645), who)
    })
  }
}
