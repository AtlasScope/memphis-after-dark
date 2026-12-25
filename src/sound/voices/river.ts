/** The river itself: a low wash over its whole width and small waves at its edge. */
import { clamp, smoothstep } from '../../core/math'
import { kindOf, type Ears } from '../ears'
import type { Here, Place } from '../listener'
import { heard } from '../loudness'
import type { Booth } from './booth'
import { Loop } from './loop'

/** Slope of the edge of a wake: nineteen and a half degrees to either side of the way, whatever makes it. */
const WEDGE = 0.3536
/** Decibels that the wake of a big tow close by adds to the small waves at the bank. */
const SWELL = 9
/** Seconds between looks at the boats. */
const LOOK = 1.2

/**
 * 0..1: how much of a boat's wake is arriving at a point of the bank. The waves trail behind her in a wedge, so on a wide
 * river they come in minutes after she has passed, roll for a minute and are gone.
 */
export function wakeAt(east: number, north: number, boat: Pick<Place, 'x' | 'z' | 'heading' | 'speed'>): number {
  if (boat.speed < 0.8) return 0
  const [e, n] = [Math.sin(boat.heading), Math.cos(boat.heading)]
  const [dx, dy] = [boat.x - east, -boat.z - north]
  const past = dx * e + dy * n
  const aside = Math.max(20, Math.abs(dx * n - dy * e))
  const since = (past - aside / WEDGE) / boat.speed
  return smoothstep(-9, 4, since) * Math.exp(-Math.max(0, since) / 40) * clamp(boat.speed / 3) * Math.min(1, Math.cbrt(150 / aside))
}

export class River {
  private readonly wash: Loop
  private readonly laps: Loop
  private looked = -LOOK
  private swell = 0

  constructor(
    booth: Booth,
    private readonly ears: Ears,
  ) {
    const strip = booth.graph.field.river
    this.wash = new Loop(booth, () => booth.bakery.get('loop', { name: 'wash' }), strip, { twin: true, glide: 0.4 })
    this.laps = new Loop(booth, () => booth.bakery.get('loop', { name: 'laps' }), strip, { glide: 0.3 })
  }

  update(h: Here, still: number): void {
    const { shore, up } = h
    const d = Math.max(0, shore.distance)
    // High water runs faster and drowns the quiet pools between the dikes: the whole river grows louder with it.
    const flood = smoothstep(0, 13, h.water)
    const reach = Math.hypot(d, up)
    const wash = 43 + 6 * flood + 1.2 * clamp(h.wind - 2, 0, 9) - 17 * Math.log10(1 + reach / 70) - 7 * h.canyon
    this.wash.set({ level: heard(wash) * still, cutoff: 5200 / (1 + reach / 260), wet: 0.1 }, h.now)

    // Waves are heard where they break. Out on the water they slap only against each other.
    const near = Math.hypot(shore.distance < 0 ? shore.distance * 0.7 : d, up * 1.15)
    if (h.now - this.looked >= LOOK) {
      this.looked = h.now
      this.swell = 0
      if (near < 160) for (const f of this.ears.travellers(h.ms)) if (f.channel === 'river' && f.length > 18 && kindOf(f)) this.swell = Math.max(this.swell, this.wake(h, f.pose(h.ms)))
    }
    const waves = 51 + SWELL * this.swell + 1.1 * clamp(h.wind - 1, 0, 10) + 2 * flood - 20 * Math.log10(1 + near / 7)
    const open = shore.distance < -20 ? 33 + 1.3 * h.wind - 20 * Math.log10(1 + up / 5) : 0
    const side = d > 3 ? clamp(((shore.east - h.east) * h.rightX - (shore.north - h.north) * h.rightZ) / (d + 14)) : 0
    this.laps.set({ level: heard(Math.max(waves, open)) * still, cutoff: 9000 / (1 + near / 60), pan: side * 0.6, rate: 1 - 0.13 * this.swell, wet: 0.12 }, h.now)
  }

  private wake(h: Here, boat: Place | null): number {
    return boat ? wakeAt(h.shore.east, h.shore.north, boat) : 0
  }
}
