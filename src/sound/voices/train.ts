/** A train: engines at the head, up to a mile of cars, joints in the rail, and the horn before every street. */
import { clamp, smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import type { Followable } from '../../world/World'
import { nextCrossing } from '../crossings'
import { bearing, placeOf, type Bearing, type Here } from '../listener'
import { SPEED_OF_SOUND, airCutoff, fall, heard } from '../loudness'
import { OLD_BRIDGES, toSegment } from '../places'
import { callFor } from '../synth/iron'
import type { Booth } from './booth'
import { Cue } from './cue'
import { Loop, type Sounding } from './loop'
import { Mover, farWet, trace, type Heard } from './mover'
import { numberOf } from './tow'

/** Length of a car, where its four axles sit along it, and by how many dB it runs quieter than an old hopper. */
const STOCK = {
  freight: { car: 18, axles: [1.3, 3.1, 14.7, 16.5], quiet: 0 },
  passenger: { car: 25.9, axles: [2.6, 5.2, 20.7, 23.3], quiet: 6 },
} as const
/** A rail is thirty-nine feet long. */
const RAIL = 11.9
/** dB(A) thirty metres away, straight ahead. */
const HORN = 98
/** Seconds between looks at the streets ahead, and how many seconds ahead they are looked for. */
const LOOK = 0.5
const AHEAD = 24
/** Seconds the horn is silent at least between the call for one street and that for the next. */
const BREATH = 0.8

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
  private readonly own: number
  private readonly stock: (typeof STOCK)[keyof typeof STOCK]
  private horn: Cue | null = null
  /** Audio time from which the engineer may blow again. */
  private blown = 0
  private looked = 0
  private travelled = 0
  private clacked = 0
  private last = 0

  constructor(what: Followable, booth: Booth) {
    super(what, booth)
    const strip = booth.graph.field.rail
    this.own = numberOf(what.id)
    // Named as such, or by its number: src/city/rail.ts puts the 58 to Chicago and the 59 to New Orleans into the id.
    this.stock = /amtrak|passenger|city of new orleans/i.test(what.title) || /^rail-5[89]-/.test(what.id) ? STOCK.passenger : STOCK.freight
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
    const alone = this.booth.light || this.stock === STOCK.passenger
    this.second.set({ level: alone ? 0 : heard(engine - 3) * share * 0.5, pan: pan * 0.8, rate, cutoff, wet: farWet(d) }, h.now)

    const side = p && speed > 0.3 ? this.beside(h, speed) : null
    const near = side?.distance ?? 1e4
    // The cars are a line, not a point: twice as far away is only half as much quieter, until the whole train is far off.
    const rolling = 77 + 26 * Math.log10(Math.max(speed, 0.5) / 11) - 10 * Math.log10(Math.max(near, 8) / 30) - 10 * Math.log10(1 + near / Math.max(60, this.what.length)) - near / 420 - 6 * h.canyon - this.stock.quiet
    // No two cars roll alike: some hiss past, some hammer on a flat wheel.
    const car = this.stock.quiet ? 0.6 : 0.4 + 0.42 * hash01(Math.floor(this.travelled / this.stock.car), this.own, 17)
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
    this.streets(h, p, share)
  }

  /** Every street ahead gets its warning. */
  private streets(h: Here, p: Heard | null, share: number): void {
    if (h.now - this.looked >= LOOK) {
      this.looked = h.now
      if (h.events && p && share > 0.4 && h.now >= this.blown && p.distance < 7000) this.blow(h, p, share)
    }
    if (!this.horn) return
    if (p && h.events && !this.horn.over) this.horn.set(this.blare(h, p, share), h.now)
    else {
      // The recording runs on while the train does not: once time has been touched the call is over.
      this.horn.set({ level: 0 }, h.now)
      this.horn = null
    }
  }

  /** Long, long, short, long, so timed that the last blast ends when the engine is on the street. */
  private blow(h: Here, p: Heard, share: number): void {
    const seed = this.own % 3
    const next = nextCrossing(this.what, h.ms, Math.ceil(AHEAD * h.rate))
    const part = next && callFor(seed, next.seconds / h.rate)
    if (!part) return
    const b = this.booth.bakery.get('horn', { seed, brisk: part.brisk }, 2)
    if (!b || part.wait > LOOK + 0.1) return
    const at = h.now + part.wait
    this.blown = at + part.end - part.from + BREATH
    this.horn = new Cue(this.booth, b, this.booth.graph.field.rail, at + p.distance / SPEED_OF_SOUND, this.blare(h, p, share), Math.max(0, part.from - 0.03))
  }

  private blare(h: Here, p: Heard, share: number): Sounding {
    const d = p.distance
    // Horns point ahead: whoever stands behind the train hears a good deal less.
    const ahead = ((h.x - p.x) * Math.sin(p.heading) - (h.z - p.z) * Math.cos(p.heading)) / Math.max(d, 1)
    const level = fall(HORN, d) - d / 800 - 6 * h.canyon - 3.5 * (1 - ahead)
    this.loud = Math.max(this.loud, level)
    return {
      level: heard(level) * 0.85 * share,
      pan: p.pan * 0.85,
      cutoff: airCutoff(d) * 1.5,
      wet: farWet(d) * 1.4,
      rate: (0.985 + 0.03 * hash01(this.own, 16)) * p.doppler,
    }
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
    const { car: size, axles, quiet } = this.stock
    if (this.clacked < this.travelled - size || this.clacked > until) this.clacked = this.travelled
    const level = 79 - quiet + 16 * Math.log10(Math.max(speed, 1) / 11) - 20 * Math.log10(Math.max(side.distance, 8) / 30) - side.distance / 200 + 4 * side.bridge
    if (level > 27 && share > 0.05) {
      const { rail } = this.booth.graph.field
      const count = this.booth.light || side.distance > 200 ? 1 : 2
      for (let j = 0; j < count; j++) {
        // The next joint along lies a rail's length away, a little to one side and a little quieter.
        for (let car = Math.floor((this.clacked - j * RAIL) / size); car * size + j * RAIL < until; car++) {
          for (let k = 0; k < axles.length; k++) {
            const at = car * size + axles[k]! + j * RAIL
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

  stop(): void {
    this.horn?.stop()
    for (const l of [this.lead, this.second, this.cars, this.iron, this.flange]) l.stop()
  }
}
