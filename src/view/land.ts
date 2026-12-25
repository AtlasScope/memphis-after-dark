/** What the camera must not sink into, and where a line of sight ends. */
import { Ray, Vector3 } from 'three'
import { clamp } from '../core/math'
import { G } from '../render/globals'
import type { Ground } from '../world/ground'
import type { River } from '../world/River'
import type { Pick, World } from '../world/World'
import type { Vec } from './space'

/** Eyes stay at least this far above ground and water, metres. */
export const CLEAR = 1.6
/** Drop of the horizon with distance, per square metre: the shaders bend the ground by the same figure. */
const BEND = 6.73e-8
/** Nothing is looked for farther out than this, metres. */
const FAR = 60000

interface Eye {
  east: number
  north: number
  up: number
}

export interface Meeting {
  at: Vec
  /** Metres from the eye. */
  reach: number
}

export class Land {
  constructor(private world: World) {}

  /** Height of the river at a place; it falls about half a foot a mile. */
  water(east: number, north: number): number {
    try {
      return this.world.get<River>('river')?.levelAt?.(east, north) ?? G.uWaterLevel.value
    } catch {
      return G.uWaterLevel.value
    }
  }

  /** Height of ground or water, whichever is higher. */
  at(east: number, north: number): number {
    const water = this.water(east, north)
    try {
      return Math.max(water, this.world.get<Ground>('ground')?.terrain?.heightAt(east, north) ?? water)
    } catch {
      // The index of the terrain is still on its way.
      return water
    }
  }

  /** Whether the river stands over the ground here. */
  wet(east: number, north: number): boolean {
    const water = this.water(east, north)
    return this.at(east, north) <= water
  }

  /** The highest thing under a point that can be pointed at, or the ground. */
  roof(east: number, north: number, up = Infinity): number {
    const ground = this.at(east, north)
    // Nothing in Memphis stands taller than this over its street.
    const top = ground + 190
    if (up < Infinity && up > top) return ground
    const hit = this.pick({ east, north, up: top }, [0, 0, -1])
    return hit ? Math.max(ground, hit.at.y) : ground
  }

  /** The nearest thing along a line of sight, ground excepted. */
  pick(p: Readonly<Eye>, d: Readonly<Vec>): Pick | null {
    try {
      return this.world.pick(rayOf(p, d), 1e-4)
    } catch {
      return null
    }
  }

  /** The first thing a line of sight meets, or null for open sky. */
  meet(p: Readonly<Eye>, d: Readonly<Vec>, things = true): Meeting | null {
    let reach = d[2] < -0.12 ? this.dive(p, d) : this.graze(p, d)
    const hit = things ? this.pick(p, d) : null
    if (hit && hit.distance > 0.5 && hit.distance < (reach ?? FAR)) reach = hit.distance
    return reach === null ? null : { at: [p.east + d[0] * reach, p.north + d[1] * reach, p.up + d[2] * reach], reach }
  }

  /** How far a point of the line lies above the ground as it is drawn. */
  private above(p: Readonly<Eye>, d: Readonly<Vec>, t: number): number {
    const flat = (d[0] * d[0] + d[1] * d[1]) * t * t
    return p.up + d[2] * t - this.at(p.east + d[0] * t, p.north + d[1] * t) + flat * BEND
  }

  /** Steep lines: a few corrections find the ground without crossing every tile on the way. */
  private dive(p: Readonly<Eye>, d: Readonly<Vec>): number | null {
    let t = Math.max(0, p.up - this.at(p.east, p.north)) / -d[2]
    for (let i = 0; i < 10; i++) {
      const gap = this.above(p, d, t)
      if (Math.abs(gap) < 0.02) return t
      t = Math.max(0, t + (gap / -d[2]) * (i < 4 ? 1 : 0.6))
    }
    return Math.abs(this.above(p, d, t)) < 1 ? t : this.graze(p, d)
  }

  /** Shallow lines: longer and longer steps until one ends below the ground, then halving. */
  private graze(p: Readonly<Eye>, d: Readonly<Vec>): number | null {
    const height = p.up - this.at(p.east, p.north)
    const far = d[2] < 0.001 ? FAR : d[2] < 0.08 ? 2500 : 0
    let from = 0
    for (let t = clamp(height * 0.5, 2, 2000); t < far; t *= 1.28) {
      if (this.above(p, d, t) < 0) {
        let to = t
        for (let i = 0; i < 14; i++) {
          const mid = (from + to) / 2
          if (this.above(p, d, mid) < 0) to = mid
          else from = mid
        }
        return to
      }
      from = t
    }
    return null
  }
}

/** A line of sight in world space: x east, y up, z south. */
export const rayOf = (p: Readonly<Eye>, d: Readonly<Vec>): Ray => new Ray(new Vector3(p.east, p.up, -p.north), new Vector3(d[0], d[2], -d[1]))
