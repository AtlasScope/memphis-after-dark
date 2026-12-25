/** The bells at level crossings. They ring while a street is shut, whichever train is coming. */
import { ringing } from '../crossings'
import { kindOf, type Ears } from '../ears'
import { bearing, type Here } from '../listener'
import { airCutoff, fall, heard } from '../loudness'
import type { Booth } from './booth'
import { Loop } from './loop'
import { farWet } from './mover'

/** dB(A) thirty metres away. */
const BELL = 71
/** Metres from which a bell can still be made out in the city. */
const EARSHOT = 600
/** Seconds between looks at the streets around. */
const LOOK = 0.5
/** A bell hangs over the lamps, metres above the rails. */
const MAST = 3

export class Streets {
  private readonly bell: Loop
  private street: ReturnType<typeof ringing> = null
  private looked = -1e9

  constructor(
    booth: Booth,
    private readonly ears: Ears,
  ) {
    this.bell = new Loop(booth, () => booth.bakery.get('loop', { name: 'crossing' }), booth.graph.field.rail, { glide: 0.05 })
  }

  update(h: Here): void {
    if (h.now - this.looked >= LOOK) {
      this.looked = h.now
      const street = h.events ? ringing(h.east, h.north, h.ms, EARSHOT) : null
      // No bell for trains that nobody can see.
      this.street = street && this.ears.travellers(h.ms).some((f) => kindOf(f) === 'train') ? street : null
    }
    const { street } = this
    if (!street) return this.bell.set({ level: 0 }, h.now)
    const p = bearing(h, street.east, street.up + MAST, -street.north)
    this.bell.set({ level: heard(fall(BELL, p.distance) - p.distance / 260) * h.motion, pan: p.pan, cutoff: airCutoff(p.distance), wet: farWet(p.distance) + 0.15 * h.canyon }, h.now)
  }
}
