/** The river itself: a low wash over its whole width and small waves at its edge. */
import { clamp, smoothstep } from '../../core/math'
import type { Here } from '../listener'
import { heard } from '../loudness'
import type { Booth } from './booth'
import { Loop } from './loop'

export class River {
  private readonly wash: Loop
  private readonly laps: Loop

  constructor(booth: Booth) {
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
    const waves = 51 + 1.1 * clamp(h.wind - 1, 0, 10) + 2 * flood - 20 * Math.log10(1 + near / 7)
    const open = shore.distance < -20 ? 33 + 1.3 * h.wind - 20 * Math.log10(1 + up / 5) : 0
    const side = d > 3 ? clamp(((shore.east - h.east) * h.rightX - (shore.north - h.north) * h.rightZ) / (d + 14)) : 0
    this.laps.set({ level: heard(Math.max(waves, open)) * still, cutoff: 9000 / (1 + near / 60), pan: side * 0.6, wet: 0.12 }, h.now)
  }
}
