/** Steps of the people who pass within a few metres, on dry stone, in the rain and in the snow. */
import { clamp } from '../../core/math'
import { hash01 } from '../../core/random'
import { WINDOW } from '../../workers/people.window'
import type { Ears } from '../ears'
import { bearing, type Here } from '../listener'
import { SPEED_OF_SOUND, airCutoff, heard } from '../loudness'
import type { Shoe } from '../synth/steps'
import { CHILD, footfalls, type Footfall } from '../walkers'
import type { Booth } from './booth'

/** dB(A) at thirty metres; a hoof on stone has fourteen more than a leather heel. */
const LOUD: Record<Shoe, number> = { hard: 32, soft: 22, run: 28, wet: 26, snow: 27 }
/** Share of those with hard heels, by the way they walk. */
const SMART: Readonly<Record<string, number>> = { 'walk woman': 0.45, walk: 0.35, stride: 0.5, swagger: 0.5, stroll: 0.2, old: 0.2 }
/** Seconds in which a step is handed over before it falls. */
const AHEAD = 0.12
/** Metres, and people at once, on a computer and on a phone. */
const REACH = [22, 13] as const
const MOST = [7, 3] as const

/** What somebody wears, always the same, and what they walk on. */
function shoeOf(s: Footfall, h: Here): Shoe {
  if (h.snow > 0.35) return 'snow'
  if (s.gait === 'jog' || s.gait === 'run') return 'run'
  if (s.body !== CHILD && hash01(s.who, 641) < (SMART[s.gait] ?? 0.3)) return 'hard'
  return h.rain > 0.15 ? 'wet' : 'soft'
}

export class Steps {
  /** Scene seconds up to which every step has been handed over. */
  private until = NaN

  constructor(
    private readonly booth: Booth,
    private readonly ears: Ears,
  ) {}

  update(h: Here): void {
    const from = this.until
    const to = (this.until = h.ms / 1000 + AHEAD * h.rate)
    if (!h.events || h.up > 25 || !(to > from) || to - from > 1.5) return
    const small = this.booth.light ? 1 : 0
    for (const index of new Set([Math.floor(from / WINDOW), Math.floor(to / WINDOW)])) {
      const all = this.ears.walkers(index * WINDOW)
      if (all) for (const s of footfalls(all, from, to, h, REACH[small], MOST[small])) this.fall(h, s)
    }
  }

  private fall(h: Here, s: Footfall): void {
    const shoe = shoeOf(s, h)
    const b = this.booth.bakery.get('step', { shoe, seed: Math.floor(hash01(s.who, s.step, 642) * 4) }, 3)
    if (!b) return
    const p = bearing(h, s.x, s.y, s.z)
    // Lawns and gravel swallow most of it.
    const level = LOUD[shoe] - 20 * Math.log10(Math.max(p.distance, 2) / 30) - (s.body === CHILD ? 6 : 0) - 8 * h.green - 3 * hash01(s.who, s.step, 643)
    this.booth.event(b, h.now + Math.max(0, (s.t - h.ms / 1000) / h.rate) + p.distance / SPEED_OF_SOUND, this.booth.graph.field.rhythm, {
      level: heard(level),
      // So close by, a step to the left is on the left.
      pan: clamp((p.pan * (p.distance + 12)) / (p.distance + 2), -0.85, 0.85),
      cutoff: airCutoff(p.distance),
      rate: (0.93 + 0.14 * hash01(s.who, 644)) * (0.98 + 0.04 * hash01(s.who, s.step, 645)) * (s.body === CHILD ? 1.2 : 1),
      wet: 0.18,
    })
  }
}
