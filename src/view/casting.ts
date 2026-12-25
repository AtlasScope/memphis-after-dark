/**
 * Picks the minute for the night shot of the old bridges: a freight train over the river if one comes while the last
 * light show plays, and in any case a minute when no boat runs where the camera waits, low over the water.
 */
import { openingMoment } from '../city/evening'
import { usualStage } from '../city/stage'
import type { Vessels } from '../world/Vessels'
import type { World } from '../world/World'
import { BRIDGES, FILM_SECONDS, filmPose, RAIL_CROSSING, type Film } from './film'

const SECOND = 1000
/** The show runs for ten minutes from 10:30 pm; the shot is planned two minutes into it and lasts for twelve seconds. */
const EARLIEST = -100 * SECOND
const LATEST = 450 * SECOND
/** A train is over the middle of the river for a minute, so this finds every one. */
const STEP = 10 * SECOND
/** Metres: a freight train, not the tram, and close enough to the middle that it reaches from bank to bank. */
const LONG = 250
const NEAR = 350
/** Metres of open water to keep between the camera and any boat or barge. */
const BERTH = 40
/** Moments looked at per frame. All of them at once would be felt as a hitch. */
const LOOKS = 2

export class Casting {
  private readonly plan: number
  private turn = 0
  private free: number | undefined

  constructor(
    private world: World,
    private film: Film,
  ) {
    this.plan = film.bridges
  }

  /** Looks a little further, earlier and later by turns. The first train found gets the part. */
  look(): void {
    const { film } = this
    try {
      for (let i = 0; i < LOOKS && !film.cast; i++) {
        const n = this.turn++
        const shift = (n % 2 ? 1 : -1) * Math.ceil(n / 2) * STEP
        if (shift > LATEST) {
          // No train tonight: the planned minute, or the nearest one with open water.
          if (this.free !== undefined) film.bridges = this.free
          film.cast = true
        } else if (shift >= EARLIEST && this.open(this.plan + shift)) {
          this.free ??= this.plan + shift
          if (this.crossing(this.plan + shift)) {
            film.bridges = this.plan + shift
            film.cast = true
          }
        }
      }
    } catch {
      // Trouble with trains or boats must not stop the film.
      film.cast = true
    }
  }

  private crossing(ms: number): boolean {
    return this.world.followables(ms).some((f) => {
      if (f.channel !== 'rail' || f.length < LONG) return false
      const p = f.pose(ms)
      return !!p && Math.hypot(p.x - RAIL_CROSSING.east, p.z + RAIL_CROSSING.north) < NEAR
    })
  }

  /** Whether the water round the camera stays clear of boats and tows if the shot is taken at this moment. */
  private open(ms: number): boolean {
    const vessels = this.world.get<Vessels>('vessels')
    if (!vessels?.traffic) return true
    const { traffic, stage } = vessels
    const choice = traffic.choose(ms, this.world.ctx.city.levers.riverClosed, openingMoment, usualStage)
    for (let t = -8; t <= 8; t += 4) {
      const eye = filmPose((BRIDGES + t) / FILM_SECONDS, 1, 0)
      const boats = traffic.boats({ ...choice, t: choice.t + t }, stage)
      const blocked = boats?.some(({ at, raw }) => {
        // From her antenna: her own length astern, and all the barges ahead.
        const ahead = 25 + (raw.tow ? raw.tow.rows * 60 : 0)
        const half = raw.tow ? raw.tow.abreast * 5.4 : 8
        const de = eye.east - at.e
        const dn = eye.north - at.n
        const along = de * Math.sin(at.h) + dn * Math.cos(at.h)
        const across = Math.abs(de * Math.cos(at.h) - dn * Math.sin(at.h))
        return Math.hypot(Math.max(0, along - ahead, -50 - along), Math.max(0, across - half)) < BERTH
      })
      if (blocked) return false
    }
    return true
  }
}
