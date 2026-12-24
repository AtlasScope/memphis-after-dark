/** Jets on their way to and from the hub, and the odd helicopter. */
import { clamp, smoothstep } from '../../core/math'
import type { Followable } from '../../world/World'
import type { Here } from '../listener'
import { SPEED_OF_SOUND, airCutoff, fall, heard } from '../loudness'
import type { Booth } from './booth'
import { Loop } from './loop'
import { Mover, farWet, trace } from './mover'

/** Height of a listener's ear above the ground it stands on when sound bounces off that ground. */
const EAR = 1.7

export class Jet extends Mover {
  private readonly roar: Loop
  private readonly whine: Loop

  constructor(what: Followable, booth: Booth) {
    super(what, booth)
    const strip = booth.graph.field.runway
    this.roar = new Loop(booth, () => booth.bakery.get('loop', { name: 'roar' }), strip, { glide: 0.2 })
    this.whine = new Loop(booth, () => booth.bakery.get('loop', { name: 'whine' }), strip, { glide: 0.2 })
  }

  update(h: Here, share: number): void {
    const p = trace(this.what, h)
    if (!p) share = 0
    const d = p?.distance ?? 1e5
    const climb = p?.climb ?? 0
    // Climbing away a jet tears the air; coming down it whistles; rolling to its gate it only hisses.
    const power = clamp(0.5 + climb / 12)
    const taxi = 1 - smoothstep(8, 30, p?.speed ?? 0)
    // Certification figures for wide-bodied freighters, brought back to thirty metres: about 97 coming in, 105 going out.
    this.loud = p ? fall(95 + 10 * power - 17 * taxi, d) - d / 1100 - 5 * h.canyon : 0
    const cutoff = airCutoff(d) * (1 - 0.25 * (p?.behind ?? 0))
    const lift = p ? clamp((p.y - h.y) / d, 0.03, 1) : 0.5
    const mirror = h.up < 40 ? (2 * EAR * lift) / SPEED_OF_SOUND : 0.0004
    const pan = p?.pan ?? 0
    const rate = p?.doppler ?? 1
    const wet = farWet(d) * 0.8
    this.roar.set({ level: heard(this.loud) * share, pan, cutoff, rate, wet, mirror }, h.now)
    // The fan is heard from in front: the whistle comes with the approach and is gone once the jet has passed.
    const facing = p ? clamp(0.55 + 2.2 * (rate - 1)) : 0
    this.whine.set({ level: heard(this.loud - 5 - 5 * power - d / 700) * facing * share * 0.8, pan, cutoff: cutoff * 1.5, rate: rate * (0.92 + 0.2 * power), wet }, h.now)
  }

  stop(): void {
    this.roar.stop()
    this.whine.stop()
  }
}

export class Helicopter extends Mover {
  private readonly blades: Loop

  constructor(what: Followable, booth: Booth) {
    super(what, booth)
    this.blades = new Loop(booth, () => booth.bakery.get('loop', { name: 'chopper' }), booth.graph.field.runway, { glide: 0.2 })
  }

  update(h: Here, share: number): void {
    const p = trace(this.what, h)
    const d = p?.distance ?? 1e5
    this.loud = p ? fall(88, d) - d / 900 - 5 * h.canyon : 0
    this.blades.set({ level: p ? heard(this.loud) * share : 0, pan: p?.pan ?? 0, cutoff: airCutoff(d), rate: p?.doppler ?? 1, wet: farWet(d) }, h.now)
  }

  stop(): void {
    this.blades.stop()
  }
}
