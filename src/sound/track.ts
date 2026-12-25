/**
 * A moving thing with a memory. The ear asks where a thing is far more often than the eye does: for the moment the sound
 * left it, a moment later for the pitch, and again for every part of a long train. Some systems work hard for each answer,
 * so answers are kept on a coarse grid of scene time and joined by straight lines.
 */
import type { ChannelId } from '../city/types'
import { lerp } from '../core/math'
import { hash01 } from '../core/random'
import type { Followable } from '../world/World'
import { placeOf, type Place } from './listener'

/** Milliseconds in which a thing keeps to a straight line, nearly. Aircraft and cars are not listed: they are quick to ask and their pitch must not step. */
const STEP: Partial<Record<ChannelId, number>> = { river: 4000, rail: 1000 }
const MEMORY = 400

export class Track implements Followable {
  readonly id: string
  readonly channel: ChannelId
  readonly basis: Followable['basis']
  title = ''
  detail = ''
  length = 0
  private source!: Followable
  private readonly shift: number
  private readonly known = new Map<number, Place | null>()

  private constructor(
    f: Followable,
    private readonly step: number,
  ) {
    this.id = f.id
    this.channel = f.channel
    this.basis = f.basis
    let sum = 0
    for (let i = 0; i < f.id.length; i++) sum = (sum * 31 + f.id.charCodeAt(i)) % 65521
    // Not everything should be asked at the same moment.
    this.shift = hash01(sum, 71) * step
    this.renew(f)
  }

  /** The same thing with a memory, if it needs one. */
  static of(f: Followable): Followable {
    // A trolley stops and starts all the time, and its gong has to come before it moves.
    const step = f.channel === 'rail' && f.length < 30 ? 250 : STEP[f.channel]
    return step && !(f instanceof Track) ? new Track(f, step) : f
  }

  /** What is said about a thing changes as it goes along; where it has been does not. */
  renew(f: Followable): this {
    this.source = f
    this.title = f.title
    this.detail = f.detail
    this.length = f.length
    return this
  }

  pose(ms: number): Place | null {
    const at = (ms + this.shift) / this.step
    const i = Math.floor(at)
    const a = this.sample(i)
    const b = this.sample(i + 1)
    // It comes or goes between the two: only the system itself knows when.
    if (!a || !b) return placeOf(this.source, ms)
    const u = at - i
    const turn = Math.atan2(Math.sin(b.heading - a.heading), Math.cos(b.heading - a.heading))
    return { x: lerp(a.x, b.x, u), y: lerp(a.y, b.y, u), z: lerp(a.z, b.z, u), heading: a.heading + turn * u, speed: lerp(a.speed, b.speed, u) }
  }

  private sample(i: number): Place | null {
    let p = this.known.get(i)
    if (p === undefined) {
      if (this.known.size > MEMORY) this.known.clear()
      p = placeOf(this.source, i * this.step - this.shift)
      this.known.set(i, p)
    }
    return p
  }
}
