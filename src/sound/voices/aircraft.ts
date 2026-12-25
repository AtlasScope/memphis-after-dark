/** Jets on their way to and from the hub, the propellers that feed it, and the odd helicopter. */
import { clamp, smoothstep } from '../../core/math'
import type { Followable } from '../../world/World'
import type { Here } from '../listener'
import { SPEED_OF_SOUND, airCutoff, fall, heard } from '../loudness'
import { db } from '../synth/core'
import type { Booth } from './booth'
import { Loop } from './loop'
import { Mover, farWet, trace, type Heard } from './mover'

/** Height of a listener's ear above the ground it stands on when sound bounces off that ground. */
const EAR = 1.7

/** Seconds an engine takes to answer the lever. */
const SPOOL = 1.1

/** How hard the engines work, 0..1, as far as it shows from outside. */
class Lever {
  private at = 0.4
  private last = -1

  read(p: Heard | null, now: number): number {
    if (p) {
      const braking = smoothstep(1, 2, -p.push) * smoothstep(22, 36, p.speed)
      // Climbing, sinking, gathering speed for the take-off, or thrown into reverse after a landing.
      const want = Math.max(clamp(0.5 + p.climb / 12 + clamp(p.push / 2.4, -0.3, 0.6)), 0.8 * braking)
      const dt = this.last < 0 ? 9 : Math.max(0, now - this.last)
      this.at += (want - this.at) * (1 - Math.exp(-dt / SPOOL))
      this.last = now
    }
    return this.at
  }
}

/** A jet overhead is over in seconds, so it may tower above everything else as a passing train may not. */
const swell = (loud: number): number => db(5 * smoothstep(68, 88, loud) - 1.5)

/** Delay of the echo from the ground against the straight way, for a listener standing on it. */
function mirrorOf(h: Here, p: Heard | null): number {
  const lift = p ? clamp((p.y - h.y) / p.distance, 0.03, 1) : 0.5
  return h.up < 40 ? (2 * EAR * lift) / SPEED_OF_SOUND : 0.0004
}

export class Jet extends Mover {
  private readonly roar: Loop
  private readonly whine: Loop
  private readonly lever = new Lever()
  /** dB against a wide-bodied freighter. */
  private readonly size: number

  constructor(what: Followable, booth: Booth) {
    super(what, booth)
    const strip = booth.graph.field.runway
    this.roar = new Loop(booth, () => booth.bakery.get('loop', { name: 'roar' }), strip, { glide: 0.2 })
    this.whine = new Loop(booth, () => booth.bakery.get('loop', { name: 'whine' }), strip, { glide: 0.2 })
    this.size = clamp(24 * Math.log10(what.length / 55), -8, 2.5)
  }

  update(h: Here, share: number): void {
    const p = trace(this.what, h)
    if (!p) share = 0
    const d = p?.distance ?? 1e5
    // Climbing away a jet tears the air; coming down it whistles; rolling to its gate it only hisses.
    const power = this.lever.read(p, h.now)
    const taxi = 1 - smoothstep(8, 30, p?.speed ?? 0)
    // Certification figures for wide-bodied freighters, brought back to thirty metres: about 97 coming in, 105 going out.
    this.loud = p ? fall(95 + this.size + 10 * power - 17 * taxi, d) - d / 1100 - 5 * h.canyon : 0
    const cutoff = airCutoff(d) * (1 - 0.25 * (p?.behind ?? 0))
    const pan = p?.pan ?? 0
    const rate = p?.doppler ?? 1
    const wet = farWet(d) * 0.8
    this.roar.set({ level: heard(this.loud) * swell(this.loud) * share, pan, cutoff, rate, wet, mirror: mirrorOf(h, p) }, h.now)
    // The fan is heard from in front: the whistle comes with the approach and is gone once the jet has passed.
    const facing = p ? clamp(0.55 + 2.2 * (rate - 1)) : 0
    this.whine.set({ level: heard(this.loud - 5 - 5 * power - d / 700) * swell(this.loud) * facing * share * 0.8, pan, cutoff: cutoff * 1.5, rate: rate * (0.92 + 0.2 * power), wet }, h.now)
  }

  stop(): void {
    this.roar.stop()
    this.whine.stop()
  }
}

export class Propeller extends Mover {
  private readonly blades: Loop
  private readonly lever = new Lever()

  constructor(
    what: Followable,
    booth: Booth,
    private readonly turbines = !/light aircraft|piper/i.test(what.title),
  ) {
    super(what, booth)
    this.blades = new Loop(booth, () => booth.bakery.get('loop', { name: turbines ? 'turboprop' : 'piston' }), booth.graph.field.runway, { glide: 0.2 })
  }

  update(h: Here, share: number): void {
    const p = trace(this.what, h)
    const d = p?.distance ?? 1e5
    const power = this.lever.read(p, h.now)
    const taxi = 1 - smoothstep(6, 25, p?.speed ?? 0)
    this.loud = p ? fall((this.turbines ? 86 : 79) + 6 * power - 10 * taxi, d) - d / 1000 - 5 * h.canyon : 0
    // Turbines hold their propellers at one speed and change the pitch of the blades; a piston engine is heard to labour.
    const turns = this.turbines ? 0.95 + 0.08 * power : 0.8 + 0.24 * power
    this.blades.set({ level: p ? heard(this.loud) * share : 0, pan: p?.pan ?? 0, cutoff: airCutoff(d) * (1 - 0.25 * (p?.behind ?? 0)), rate: turns * (p?.doppler ?? 1), wet: farWet(d) * 0.8, mirror: mirrorOf(h, p) }, h.now)
  }

  stop(): void {
    this.blades.stop()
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
