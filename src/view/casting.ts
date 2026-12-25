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
/** The show runs for ten minutes from 10:30 pm; the shot is planned for its first minute and has to end before it does. */
const LATEST = 530 * SECOND
const STEP = 10 * SECOND
/** Metres: a freight train, not the tram, that has passed the middle of the river and fills the bridge behind it. No train gets through that stretch between two looks. */
const LONG = 250
const PAST = [120, 350] as const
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

  /** Looks a little further into the show. The first train found gets the part. */
  look(): void {
    const { film, plan } = this
    try {
      for (let i = 0; i < LOOKS && !film.cast; i++) {
        const ms = plan + this.turn++ * STEP
        if (ms > plan + LATEST) {
          // No train tonight: the planned moment, or the next one with open water.
          if (this.free !== undefined) film.bridges = this.free
          film.cast = true
        } else if (this.open(ms)) {
          this.free ??= ms
          if (this.crossing(ms)) {
            film.bridges = ms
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
      const from = (t: number) => {
        const p = f.pose(t)
        return p ? Math.hypot(p.x - RAIL_CROSSING.east, p.z + RAIL_CROSSING.north) : Infinity
      }
      const now = from(ms)
      return now > PAST[0] && now < PAST[1] && now > from(ms - STEP)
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
