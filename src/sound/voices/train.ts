/** A freight train: engines at the head, half a mile of cars, joints in the rail, and the horn for the crossings. */
import { clamp, smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import type { Followable } from '../../world/World'
import { bearing, placeOf, type Bearing, type Here } from '../listener'
import { SPEED_OF_SOUND, airCutoff, fall, heard } from '../loudness'
import { OLD_BRIDGES, toSegment } from '../places'
import type { Booth } from './booth'
import { Loop } from './loop'
import { Mover, farWet, trace } from './mover'
import { Slots } from './slots'
import { numberOf } from './tow'

/** Where the four axles of a freight car sit along its eighteen metres. */
const AXLES = [1.3, 3.1, 14.7, 16.5] as const
const CAR = 18
/** A rail is thirty-nine feet long. */
const RAIL = 11.9

interface Side extends Bearing {
  /** 0..1 how sharply the track bends there. */
  bend: number
  bridge: number
}

export class Train extends Mover {
  private readonly lead: Loop
  private readonly second: Loop
  private readonly cars: Loop
  private readonly iron: Loop
  private readonly flange: Loop
  private readonly horn = new Slots(140000, 0.3)
  private readonly own: number
  private travelled = 0
  private clacked = 0
  private last = 0

  constructor(what: Followable, booth: Booth) {
    super(what, booth)
    const strip = booth.graph.field.rail
    this.own = numberOf(what.id)
    const engine = () => booth.bakery.get('engine', { name: hash01(this.own, 11) < 0.5 ? 'emd' : 'ge' })
    this.lead = new Loop(booth, engine, strip)
    this.second = new Loop(booth, engine, strip, { detune: 0.971 })
    this.cars = new Loop(booth, () => booth.bakery.get('loop', { name: 'rolling' }), strip)
    this.iron = new Loop(booth, () => booth.bakery.get('loop', { name: 'steel' }), strip, { glide: 0.3 })
    this.flange = new Loop(booth, () => booth.bakery.get('loop', { name: 'squeal' }), strip, { glide: 0.5 })
  }

  update(h: Here, share: number): void {
    const p = trace(this.what, h)
    if (!p) share = 0
    const speed = p?.speed ?? 0
    const pull = clamp(speed / 9)
    const d = p?.distance ?? 1e4
    const engine = fall(74 + 9 * pull, d) - d / 700 - 6 * h.canyon
    const rate = (0.55 + 0.45 * smoothstep(0, 5, speed)) * (0.96 + 0.08 * hash01(this.own, 12)) * (p?.doppler ?? 1)
    const cutoff = airCutoff(d) * (1 - 0.3 * (p?.behind ?? 0))
    const pan = p?.pan ?? 0
    this.lead.set({ level: heard(engine) * share * 0.66, pan, rate, cutoff, wet: farWet(d) }, h.now)
    this.second.set({ level: this.booth.light ? 0 : heard(engine - 3) * share * 0.5, pan: pan * 0.8, rate, cutoff, wet: farWet(d) }, h.now)

    const side = p && speed > 0.3 ? this.beside(h, speed) : null
    const near = side?.distance ?? 1e4
    // The cars are a line, not a point: twice as far away is only half as much quieter, until the whole train is far off.
    const rolling = 77 + 26 * Math.log10(Math.max(speed, 0.5) / 11) - 10 * Math.log10(Math.max(near, 8) / 30) - 10 * Math.log10(1 + near / Math.max(60, this.what.length)) - near / 420 - 6 * h.canyon
    // No two cars roll alike: some hiss past, some hammer on a flat wheel.
    const car = 0.4 + 0.42 * hash01(Math.floor(this.travelled / CAR), this.own, 17)
    const level = side ? heard(rolling) * share * car : 0
    const tone = airCutoff(near)
    this.cars.set({ level, pan: (side?.pan ?? 0) * 0.8, rate: 0.72 + 0.28 * clamp(speed / 11, 0, 1.6), cutoff: tone, wet: farWet(near) }, h.now)
    const bridge = side?.bridge ?? 0
    this.iron.set({ level: side ? heard(rolling + 7) * bridge * share * 0.55 : 0, pan: (side?.pan ?? 0) * 0.6, cutoff: tone * 1.2, wet: farWet(near) }, h.now)
    // Slow wheels in a curve scrape along the rail instead of rolling round it.
    const scrape = side ? side.bend * smoothstep(0.4, 1.6, speed) * (1 - smoothstep(4, 7.5, speed)) : 0
    this.flange.set({ level: heard(fall(72, near) - near / 160) * scrape * share * 0.8, pan: side?.pan ?? 0, cutoff: tone, rate: 0.9 + 0.03 * speed, wet: farWet(near) }, h.now)
    this.loud = Math.max(p ? engine : 0, side ? rolling + 7 * bridge : 0)

    if (side && h.events) this.joints(h, side, speed, share)
    else this.last = 0
    if (p && speed > 2.5 && share > 0.5) this.horn.due({ ...h, ms: h.ms + this.own * 91 }, (slot, at) => this.call(h, slot, at, d, pan))
  }

  /** The point of the train nearest to the listener. Its cars follow where its engines have been. */
  private beside(h: Here, speed: number): Side | null {
    const { length } = this.what
    const parts = Math.min(10, Math.max(2, Math.ceil(length / 160)))
    let best: Side | null = null
    let a = placeOf(this.what, h.ms)
    const spot: Bearing = { distance: 0, pan: 0, behind: 0 }
    for (let i = 1; i <= parts && a; i++) {
      const b = placeOf(this.what, h.ms - ((length * i) / parts / speed) * 1000)
      if (!b) break
      const dx = b.x - a.x
      const dz = b.z - a.z
      const t = clamp(((h.x - a.x) * dx + (h.z - a.z) * dz) / (dx * dx + dz * dz + 1e-6))
      const x = a.x + dx * t
      const z = a.z + dz * t
      bearing(h, x, a.y + (b.y - a.y) * t, z, spot)
      const turn = Math.abs(Math.asin(Math.sin(b.heading - a.heading)))
      if (!best || spot.distance < best.distance)
        best = { ...spot, bend: smoothstep(0.04, 0.22, (turn * 160 * parts) / length), bridge: 1 - smoothstep(45, 120, toSegment(x, -z, OLD_BRIDGES).distance) }
      a = b
    }
    return best
  }

  private joints(h: Here, side: Side, speed: number, share: number): void {
    const step = this.last ? Math.max(0, h.now - this.last) : 0
    this.last = h.now
    this.travelled += speed * step * h.rate
    const until = this.travelled + speed * h.rate * 0.13
    if (this.clacked < this.travelled - CAR || this.clacked > until) this.clacked = this.travelled
    const level = 79 + 16 * Math.log10(Math.max(speed, 1) / 11) - 20 * Math.log10(Math.max(side.distance, 8) / 30) - side.distance / 200 + 4 * side.bridge
    if (level > 27 && share > 0.05) {
      const { rail } = this.booth.graph.field
      const count = this.booth.light || side.distance > 200 ? 1 : 2
      for (let j = 0; j < count; j++) {
        // The next joint along lies a rail's length away, a little to one side and a little quieter.
        for (let car = Math.floor((this.clacked - j * RAIL) / CAR); car * CAR + j * RAIL < until; car++) {
          for (let k = 0; k < AXLES.length; k++) {
            const at = car * CAR + AXLES[k]! + j * RAIL
            if (at <= this.clacked || at > until) continue
            const weight = 0.65 + 0.7 * hash01(car, this.own, 13)
            const b = this.booth.bakery.get('clack', { seed: (k + car) % 4 }, 2)
            if (!b) continue
            const pan = clamp(side.pan + ((j * RAIL) / (side.distance + 8)) * 0.8, -0.9, 0.9)
            const tone = this.booth.filter('lowpass', airCutoff(side.distance), 0.6, this.booth.pan(pan, rail.dry))
            tone.connect(this.booth.gain(farWet(side.distance), rail.wet))
            const when = h.now + (at - this.travelled) / (speed * h.rate) + side.distance / SPEED_OF_SOUND
            this.booth.shot(b, when, heard(level - 5 * j) * weight * share, tone, { rate: (0.9 + 0.16 * hash01(car, k, 14)) * (1 - 0.14 * side.bridge), steady: true, own: true })
          }
        }
      }
    }
    this.clacked = until
  }

  /** Long, long, short, long. */
  private call(h: Here, slot: number, at: number, d: number, pan: number): void {
    if (hash01(slot, this.own, 15) > 0.55 || d > 7000) return
    const b = this.booth.bakery.get('horn', { seed: this.own % 3 }, 2)
    if (!b) return
    const { rail } = this.booth.graph.field
    const side = this.booth.pan(pan * 0.85, rail.dry)
    side.connect(this.booth.gain(farWet(d) * 1.4, rail.wet))
    const tone = this.booth.filter('lowpass', airCutoff(d) * 1.5, 0.6, side)
    this.booth.shot(b, at + d / SPEED_OF_SOUND, heard(fall(98, d) - d / 800 - 6 * h.canyon) * 0.85, tone, { rate: 0.985 + 0.03 * hash01(this.own, 16), steady: true, own: true })
  }

  stop(): void {
    for (const l of [this.lead, this.second, this.cars, this.iron, this.flange]) l.stop()
  }
}
