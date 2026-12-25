/**
 * The landing of the Memphis Riverboats at the cobblestones. It floats, so its crew hauls it up the stones when the river rises and
 * lets it out into the harbor when the river falls. Two arrangements are known from aerial photographs: all barges in one line
 * along the bank until 2024, the long one as an arm out from the bank since then. Built by pipeline/river_landing.py.
 */
import { clamp, lerp, smoothstep } from '../core/math'

export interface LandingPlan {
  /** The first day on which the barges no longer lay like this. */
  until?: string
  /** Below this stage in feet the long barge would lie on the mud, and the older arrangement is used. */
  above?: number
  /** Bearing, in degrees, along which the landing is let out. */
  way: number
  stages: number[]
  /** For each stage: metres out from the place in the photograph, and the height of the ground under the end of the gangway. */
  out: number[]
  foot: number[]
  /** Hinge east and north, bearing toward the stones, height of the hinge above the water. */
  gangway: [e: number, n: number, heading: number, deck: number]
  parts: [model: string, e: number, n: number, heading: number][]
  /** A boat without a name belongs to somebody else. */
  boats: [name: string, model: string, paint: string, e: number, n: number, heading: number, scale: number][]
}

/** An arrangement where it lies at one stage: how far to move it east and north, and how much of it is there. */
export interface Lying {
  plan: LandingPlan
  share: number
  e: number
  n: number
  foot: number
}

/** Length of the gangway in metres; the model has the same. */
export const GANGWAY = 15.5
const RAD = Math.PI / 180

function lie(plan: LandingPlan, stage: number, share: number): Lying {
  const { stages, out, foot, way } = plan
  const last = stages.length - 1
  const k = clamp((stage - stages[0]!) / (stages[1]! - stages[0]!), 0, last - 1e-6)
  const i = Math.floor(k)
  const m = lerp(out[i]!, out[i + 1]!, k - i)
  return { plan, share, e: Math.sin(way * RAD) * m, n: Math.cos(way * RAD) * m, foot: lerp(foot[i]!, foot[i + 1]!, k - i) }
}

/** How the landing lies on a day (2026-12-24) at a stage in feet. While one arrangement gives way to the other there are two. */
export function landingAt(plans: LandingPlan[], day: string, stage: number): Lying[] {
  const k = Math.max(
    0,
    plans.findIndex((p) => !p.until || day < p.until),
  )
  const plan = plans[k]!
  const share = plan.above === undefined || k === 0 ? 1 : smoothstep(plan.above - 1, plan.above + 1, stage)
  const out: Lying[] = []
  if (share > 0) out.push(lie(plan, stage, share))
  if (share < 1) out.push(lie(plans[k - 1]!, stage, 1 - share))
  return out
}

/** Middle and bearing (radians) of a riverboat at her berth, or null where she has none. */
export function berthAt(plans: LandingPlan[], day: string, stage: number, name: string): { e: number; n: number; h: number } | null {
  let [e, n, h, sum] = [0, 0, 0, 0]
  for (const l of landingAt(plans, day, stage)) {
    const b = l.plan.boats.find((b) => b[0] === name)
    if (!b) continue
    e += (b[3] + l.e) * l.share
    n += (b[4] + l.n) * l.share
    h += b[5] * RAD * l.share
    sum += l.share
  }
  return sum > 0 ? { e: e / sum, n: n / sum, h: h / sum } : null
}
