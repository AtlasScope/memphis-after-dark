/** Boats: a towboat's two diesels that are never quite in step, and the water it throws back; an excursion boat with a wheel; or something small. */
import { hash01, hash32 } from '../../core/random'
import type { Followable } from '../../world/World'
import type { Here } from '../listener'
import { airCutoff, fall, heard } from '../loudness'
import type { Booth } from './booth'
import { Loop } from './loop'
import { Mover, farWet, trace } from './mover'
import { Slots } from './slots'

/** A number that stays with a thing for as long as it exists. */
export function numberOf(id: string): number {
  let h = 7
  for (let i = 0; i < id.length; i++) h = hash32(h * 31 + id.charCodeAt(i))
  return h % 100000
}

/** Engine, water, levels in dB(A) at thirty metres while tied up and under way, and how fast the engine turns in both. */
const SORTS = {
  tow: { engine: 'tow', water: 'screws', idle: 60, full: 77, splash: 72, slow: 0.62, fast: 1 },
  wheel: { engine: 'excursion', water: 'paddle', idle: 56, full: 70, splash: 72, slow: 0.62, fast: 1 },
  launch: { engine: 'truck', water: 'screws', idle: 50, full: 70, splash: 62, slow: 0.6, fast: 1.45 },
  // She hardly moves and never rests: the pumps run at full speed for days.
  dredge: { engine: 'tow', water: 'screws', idle: 75, full: 78, splash: 70, slow: 0.93, fast: 1 },
} as const

/** From the middle of a boat to her engines and wheels, metres: a tow is pushed from behind, and her barges go by in silence. */
export const astern = (length: number): number => Math.max(0, length / 2 - 14)

/** The same boat as heard: from where her engines are. */
export function engineRoom(boat: Followable): Followable {
  const back = astern(boat.length)
  return {
    ...boat,
    pose: (ms) => {
      const p = boat.pose(ms)
      return p && { ...p, x: p.x - Math.sin(p.heading) * back, z: p.z + Math.cos(p.heading) * back }
    },
  }
}

export class Boat extends Mover {
  private readonly port: Loop
  private readonly starboard: Loop
  private readonly water: Loop
  /** Rule 35: in fog, one prolonged and two short blasts at least every two minutes. */
  private readonly fog = new Slots(110000, 0.3)
  private readonly own: number

  constructor(
    what: Followable,
    booth: Booth,
    private readonly sort: keyof typeof SORTS,
  ) {
    super(engineRoom(what), booth)
    const strip = booth.graph.field.river
    const engine = () => booth.bakery.get('engine', { name: SORTS[sort].engine })
    this.own = numberOf(what.id)
    this.port = new Loop(booth, engine, strip)
    this.starboard = new Loop(booth, engine, strip, { detune: 0.982 + 0.01 * hash01(this.own, 1) })
    this.water = new Loop(booth, () => booth.bakery.get('loop', { name: SORTS[sort].water }), strip)
  }

  update(h: Here, share: number): void {
    const p = trace(this.what, h)
    if (!p) share = 0
    const d = p?.distance ?? 1e4
    const working = Math.min(1, (p?.speed ?? 0) / 2.2)
    const s = SORTS[this.sort]
    const engine = fall(s.idle + (s.full - s.idle) * Math.sqrt(working), d) - d / 900 - 6 * h.canyon
    this.loud = p ? engine : 0
    const pan = p?.pan ?? 0
    // Tied up they idle; pushing against the current they turn at nine tenths of full speed.
    const rate = (s.slow + (s.fast - s.slow) * working) * (0.97 + 0.06 * hash01(this.own, 2)) * (p?.doppler ?? 1)
    const spread = Math.min(0.28, 18 / (d + 1))
    const cutoff = airCutoff(d) * (1 - 0.3 * (p?.behind ?? 0))
    const level = heard(engine) * share * 0.72
    this.port.set({ level, pan: pan - spread, rate, cutoff, wet: farWet(d) }, h.now)
    this.starboard.set({ level: level * 0.92, pan: pan + spread, rate, cutoff, wet: farWet(d) }, h.now)
    this.water.set({ level: heard(fall(s.splash - 4 + 4 * working, d) - d / 500) * working * share, pan, cutoff, wet: farWet(d) * 0.7 }, h.now)
    if (h.fog > 0.5 && this.sort === 'tow' && p && p.speed > 0.3) {
      this.blast()
      this.fog.due({ ...h, ms: h.ms + this.own * 37 }, (_, at) => this.signal(h, at, d, pan))
    }
  }

  private blast(): AudioBuffer | null {
    return this.booth.bakery.get('fog', { seed: 0 }, 2)
  }

  private signal(h: Here, at: number, d: number, pan: number): void {
    const { booth } = this
    const b = this.blast()
    if (!b) return
    const { river } = booth.graph.field
    const side = booth.pan(pan, river.dry)
    side.connect(booth.gain(0.7, river.wet))
    const tone = booth.filter('lowpass', airCutoff(d) * 1.3, 0.6, side)
    booth.shot(b, at, heard(fall(97, d) - d / 1500 - 5 * h.canyon) * 0.8, tone, { rate: 0.94 + 0.12 * hash01(this.own, 3), steady: true, own: true })
  }

  stop(): void {
    for (const l of [this.port, this.starboard, this.water]) l.stop()
  }
}
