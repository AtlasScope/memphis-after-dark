/**
 * Pools of light that an engine throws ahead of itself: on rails and ballast, on the steel of the bridges, on walls beside
 * the track. Every surface knows two moving beams (mad_surface.glsl), and the searchlights of tows want them too. An engine
 * takes one that is free, or the one of a tow farther away; then the light changes hands within half a second.
 */
import type { Vector3 } from 'three'
import { damp } from '../../core/math'
import { G } from '../../render/globals'
import { aim, LAMPS } from './lamps'
import { spot, type Pose } from './ride'
import type { StockLamp } from './Stock'

/** Thousands of candela: two lamps of 200 each, and what the ditch lights spill onto the ballast ahead of the engine. */
const POWER = 400
const SPILL = 13
/** Beyond this nobody sees the pool. */
const REACH = 1500

export interface Shining {
  pose: Pose
  lamps: readonly StockLamp[]
  bits: number
  away: number
}

export class Beams {
  private share = [0, 0]
  private at: [number, number, number] = [0, 0, 0]

  /** Runs after the tows have pointed their lights. */
  update(s: Shining | null, eye: Vector3, dt: number, still: boolean): void {
    for (const i of [0, 1]) {
      const from = G.uBeamAt.value[i]!
      const to = G.uBeamTo.value[i]!
      const taken = from.w > 0
      const theirs = taken ? Math.hypot(from.x - eye.x, from.y - eye.y, from.z - eye.z) : Infinity
      const want = s && s.away < REACH && s.away < theirs ? 1 : 0
      const share = (this.share[i] = still || !taken ? want : damp(this.share[i]!, want, 6, dt))
      if (!s || share < 0.5) {
        if (taken) from.w *= 1 - 2 * Math.min(share, 0.5)
        continue
      }
      // One for the headlight, far and narrow; one for the pair of ditch lights, low, wide and much weaker.
      const wide = i === 1
      const lamps = s.lamps.filter(([kind, , , , facing]) => facing < 0 && (wide ? kind === 'ditch' : (kind === 'head') === (s.bits & LAMPS.roof) > 0 && kind !== 'ditch' && kind !== 'marker'))
      const lamp = lamps[0] ?? s.lamps.find((l) => l[4] < 0)
      if (!lamp) continue
      spot(s.pose, 0, lamp[2], lamp[3] - 0.4, this.at)
      const near = 1 - Math.min(1, Math.max(0, (s.away - REACH * 0.6) / (REACH * 0.4)))
      from.set(this.at[0], this.at[1], this.at[2], (wide ? SPILL : POWER) * near * near * (taken ? 2 * share - 1 : 1))
      const [x, y, z] = aim(s.pose, -1, 0, wide ? -0.035 : -0.013)
      to.set(x, y, z, wide ? 0.95 : 0.9935)
    }
  }
}
