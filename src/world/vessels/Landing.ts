/** The riverboats' landing at the cobblestones and the boats that lie at it (src/sim/landing.ts tells where). */
import type { Vector3 } from 'three'
import type { Basis } from '../../city/types'
import { clamp } from '../../core/math'
import { hash01 } from '../../core/random'
import type { LightField } from '../../render/Lights'
import { GANGWAY, landingAt, type LandingPlan, type Lying } from '../../sim/landing'
import type { Fleet } from './Fleet'
import { floods } from './lamps'
import type { Names } from './names'
import type { Spot, Yard } from './Yard'

const RAD = Math.PI / 180
const FOOT = 0.3048
/** Half width, height, and how far astern and ahead of the middle the things at the landing reach, metres. */
type Box = [right: number, up: number, from: number, to: number]
const BOXES: Record<string, Box> = {
  island: [4.7, 11, -15.5, 15.5],
  queen: [4.6, 10, -15.5, 15.5],
  showboat: [6.4, 9, -18, 15.2],
  little: [4.3, 8, -12.5, 10.6],
  landing_old: [4.3, 5, -22, 22],
  landing_long: [4.3, 5, -22, 22],
  landing_walk: [3.8, 4, -62, 0],
}

/** Something still that can be asked about. */
export interface Standing {
  spot: Spot
  box: Box
  title: string
  detail: string
  basis: Basis
}

export class Landing {
  constructor(
    private yard: Yard,
    private fleet: Fleet,
    private names: Names,
    private plans: LandingPlan[],
    private level: (e: number, n: number) => number,
  ) {}

  /** The landing follows the water that is seen, whichever recording the boats sail by. */
  private lying(day: string): Lying[] {
    const [, e, n] = this.plans[0]!.parts[0]!
    return landingAt(this.plans, day, this.level(e, n) / FOOT)
  }

  private spot(l: Lying, e: number, n: number, heading: number, up = 0): Spot {
    const h = heading * RAD
    return { x: e + l.e, y: this.level(e + l.e, n + l.n) + up, z: -(n + l.n), h, sin: Math.sin(h), cos: Math.cos(h) }
  }

  /** `out` tells how much of each boat is in the recording now, by her name in small letters: the rest of her lies here. */
  draw(day: string, out: Map<string, number>, lamps: LightField, lit: number, eye: Vector3, seconds: number, flags: number): void {
    for (const l of this.lying(day)) {
      const { parts, gangway, boats } = l.plan
      parts.forEach(([model, e, n, heading], k) => {
        const s = this.spot(l, e, n, heading)
        this.yard.fixed(model, s.x, s.y, s.z, s.h, { seed: hash01(k, 301), lit, fade: l.share })
        if (lit > 0) floods(lamps, s, 1, this.fleet.about(this.fleet.model(model)), lit * l.share, 0, true)
      })
      const [e, n, heading, deck] = gangway
      const hinge = this.spot(l, e, n, heading, deck)
      const pitch = Math.asin(clamp((l.foot + 0.55 - hinge.y) / GANGWAY, -0.4, 0.4))
      this.yard.fixed('gangway', hinge.x, hinge.y, hinge.z, hinge.h, { pitch, seed: 0.4, lit, fade: l.share })
      // Nobody is on board of a boat at her berth: a few cabins and a third of the lamps stay on.
      const quiet = lit * 0.3
      boats.forEach(([name, model, paint, e, n, heading, scale], k) => {
        const fade = l.share * (1 - (out.get(name.toLowerCase()) ?? 0))
        if (fade <= 0) return
        const s = this.spot(l, e, n, heading)
        const m = this.fleet.model(model)
        const { wheel } = this.fleet.about(m).marks
        const roll = 0.003 * Math.sin(seconds / 6 + k * 2)
        this.yard.fixed(model, s.x, s.y, s.z, s.h, {
          roll,
          scale,
          paint: this.fleet.paint(paint),
          name: name ? this.names.cell(name.toUpperCase()) : -1,
          seed: hash01(k, 501),
          lit: quiet,
          fade,
        })
        if (wheel) this.yard.wheel(s, scale, wheel, 0.3 + k, fade)
        if (Math.hypot(s.x - eye.x, s.z - eye.z) < flags) this.yard.flag(m, s, scale, 11 + k, 0, 0, seconds, fade, quiet)
        if (lit > 0) floods(lamps, s, scale, this.fleet.about(m), quiet * fade)
      })
    }
  }

  standing(day: string, out: Set<string | undefined>): Standing[] {
    const list: Standing[] = []
    for (const l of this.lying(day)) {
      if (l.share < 0.5) continue
      for (const [name, model, , e, n, heading] of l.plan.boats)
        if (name && !out.has(name.toLowerCase()))
          list.push({
            spot: this.spot(l, e, n, heading),
            box: BOXES[model]!,
            title: `${name} riverboat`,
            detail: 'Tied up at the cobblestones, bow to the stones. Her trips appear on days when they were recorded.',
            basis: 'reconstructed',
          })
      for (const [model, e, n, heading] of l.plan.parts) {
        const box = BOXES[model]
        if (box)
          list.push({
            spot: this.spot(l, e, n, heading),
            box,
            title: 'Riverboat landing',
            detail: `It floats: when the river rises the crew hauls it up the cobblestones, when it falls they let it out again. The barges lie as in the aerial photograph of ${l.plan.until ? 'May 2023' : 'June 2025'}.`,
            basis: 'reconstructed',
          })
      }
    }
    return list
  }
}
