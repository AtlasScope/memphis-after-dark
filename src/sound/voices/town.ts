/** The city as one sound: its distant roar, the hum of its current, the highways, and the joints of the bridge overhead. */
import { clamp, smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import type { City } from '../../city/City'
import { bearing, type Here } from '../listener'
import { SPEED_OF_SOUND, airCutoff, fall, heard } from '../loudness'
import { HIGHWAYS, M_DECK, OLD_DECK, toSegment } from '../places'
import type { Booth } from './booth'
import { Loop } from './loop'
import { Slots } from './slots'

export class Town {
  private readonly hum: Loop
  private readonly mains: Loop
  private readonly sets: Loop
  private readonly highway: Loop
  private readonly joints = new Slots(270)
  private started = 0

  constructor(
    private readonly booth: Booth,
    private readonly city: City,
  ) {
    const { field } = booth.graph
    this.hum = new Loop(booth, () => booth.bakery.get('loop', { name: 'hum' }), field.road, { twin: true, glide: 0.6 })
    this.mains = new Loop(booth, () => booth.bakery.get('loop', { name: 'mains' }), field.power, { glide: 0.25 })
    this.sets = new Loop(booth, () => booth.bakery.get('engine', { name: 'generator' }), field.power, { glide: 2.5 })
    this.highway = new Loop(booth, () => booth.bakery.get('loop', { name: 'highway' }), field.road, { twin: true, glide: 0.4 })
  }

  update(h: Here, still: number): void {
    const traffic = h.busy.road
    // How built-up it is around here: downtown and midtown roar, the fields across the river do not.
    const built = clamp(1 - Math.hypot(h.east - 1500, h.north) / 9000) * smoothstep(-2200, 500, h.east)
    const snow = 1 - 0.5 * h.snow
    // Down in the street half of what one hears are the cars that go past, and those are heard for themselves.
    const roar = 37 + (9 - 7 * h.singly) * built + 15 * traffic * (0.35 + 0.65 * built) - 5 * h.outage - 6 * Math.log10(1 + h.up / 160) + 3 * h.canyon
    this.hum.set({ level: heard(roar) * (0.3 + 0.7 * still) * snow, cutoff: (2600 / (1 + h.up / 700)) * snow, wet: 0.08 }, h.now)

    // The sound of power itself: every transformer hums at 120 hertz, between B flat and B. It is only missed when it stops.
    const live = 1 - smoothstep(0.05, 0.45, h.outage)
    const night = 1 - 0.55 * traffic
    this.mains.set({ level: heard(37 + 7 * h.canyon - 13 * Math.log10(1 + h.up / 14)) * live * smoothstep(-60, 120, h.shore.distance) * built * night, wet: 0.05 }, h.now)
    // Ten seconds after the lights go out the emergency sets of the hospitals and towers come up to speed.
    if (h.outage < 0.3) this.started = 0
    else if (!this.started) this.started = h.now
    const sets = this.started ? smoothstep(8, 15, h.now - this.started) : 0
    this.sets.set({ level: heard(50 - 9 * Math.log10(1 + h.up / 40)) * sets * built * still, cutoff: 420 + 500 * h.canyon, pan: 0.35, rate: 0.6 + 0.4 * sets, wet: 0.35 }, h.now)

    this.roads(h, traffic, still * snow)
    this.joints.due(h, (slot, at) => this.joint(h, slot, at, traffic))
  }

  private open(bridge: 'i40' | 'i55' | undefined): number {
    return bridge ? Number(this.city.levers[bridge]) : 1
  }

  private roads(h: Here, traffic: number, still: number): void {
    let energy = 0
    let pan = 0
    let nearest = 9000
    for (const r of HIGHWAYS) {
      const { distance, along } = toSegment(h.east, h.north, r.line)
      const d = Math.hypot(distance, h.y - r.height)
      // A line of cars fades half as fast as a single one.
      const level = 66 + 9 * Math.log10(0.03 + traffic * r.share * this.open(r.bridge)) - 10 * Math.log10(Math.max(d, 12) / 30) - d / 420
      const e = Math.pow(10, level / 10)
      const [a, b] = r.line
      const side = bearing(h, a[0] + (b[0] - a[0]) * along, r.height, -(a[1] + (b[1] - a[1]) * along)).pan
      energy += e
      pan += side * e
      if (e > 0.3 * energy) nearest = Math.min(nearest, d)
    }
    const level = 10 * Math.log10(energy + 1) - 7 * h.canyon - 6 * h.under
    this.highway.set({ level: heard(level) * still * Math.sqrt(h.motion), cutoff: Math.min(9000, airCutoff(nearest) * (h.under > 0.3 ? 0.4 : 1)), pan: (pan / (energy + 1e-9)) * 0.55, wet: 0.1 + 0.25 * h.under }, h.now)
  }

  /** From under a long bridge the traffic is a slow drum: two axles, a gap, two axles. When the bridge is closed the drum stops. */
  private joint(h: Here, slot: number, at: number, traffic: number): void {
    HIGHWAYS.forEach((r, k) => {
      if (!r.bridge || !this.open(r.bridge) || hash01(slot, 470 + k) > 0.06 + 0.62 * traffic) return
      const { distance, along } = toSegment(h.east, h.north, r.line)
      if (distance > 420) return
      const [a, b] = r.line
      const length = Math.hypot(b[0] - a[0], b[1] - a[1])
      // Joints lie every hundred and fifty metres or so; the car may be at any that is not too far.
      const near = Math.round((along * length) / 150) + Math.floor(hash01(slot, 480 + k) * 5) - 2
      const t = clamp((near * 150) / length)
      const under = k ? OLD_DECK : M_DECK
      const p = bearing(h, a[0] + (b[0] - a[0]) * t, under, -(a[1] + (b[1] - a[1]) * t))
      const heavy = hash01(slot, 490 + k)
      const level = fall(56 + 13 * heavy * heavy, p.distance) - (h.y > under ? 8 : 0)
      if (level < 24) return
      const buffer = this.booth.bakery.get('joint', { seed: Math.floor(heavy * 3) }, 3)
      if (!buffer) return
      this.booth.event(buffer, at + hash01(slot, 500 + k) * 0.27 + p.distance / SPEED_OF_SOUND, this.booth.graph.field.road, {
        level: heard(level),
        pan: p.pan,
        cutoff: airCutoff(p.distance),
        wet: 0.35,
        rate: 0.9 + 0.2 * hash01(slot, 510 + k),
      })
    })
  }
}
