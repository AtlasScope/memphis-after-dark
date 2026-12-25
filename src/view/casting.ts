/**
 * Picks the minute for the night shot of the old bridges: while the last light show plays, the one in which the lit front
 * of a freight engine is longest in the picture, and in any case one when no boat runs where the camera waits.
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
/** Metres: a freight train, not the tram; and how far from the middle of the river an engine is still among the steel. */
const LONG = 250
const SPAN = 540
/** By night the cars are black in front of black: what shows a train is its headlight. The camera at moments of the shot, seconds before and after the one it is planned by. */
const WATCH = [-15, -12, -9, -6, -3, 0, 3, 6].map((after) => ({ after: after * SECOND, eye: filmPose((BRIDGES + after) / FILM_SECONDS, 1, 0) }))
/** Metres of open water to keep between the camera and any boat or barge. */
const BERTH = 40
/** Moments looked at per frame. All of them at once would be felt as a hitch. */
const LOOKS = 2

export class Casting {
  private readonly plan: number
  private turn = 0
  private best: number | undefined
  private most = 0

  constructor(
    private world: World,
    private film: Film,
  ) {
    this.plan = film.bridges
  }

  /** Looks a little further into the show. At its end the best moment gets the part. */
  look(): void {
    const { film, plan } = this
    try {
      for (let i = 0; i < LOOKS && !film.cast; i++) {
        const ms = plan + this.turn++ * STEP
        if (ms > plan + LATEST) {
          // Without a train the first moment with open water; without that the planned one.
          if (this.best !== undefined) film.bridges = this.best
          film.cast = true
        } else if (this.open(ms)) {
          const seen = this.engine(ms)
          if (this.best !== undefined && seen <= this.most) continue
          this.best = ms
          this.most = seen
        }
      }
    } catch {
      // Trouble with trains or boats must not stop the film.
      film.cast = true
    }
  }

  /** At how many moments of the shot, taken at this time, the front of an engine is in the picture and turned towards it. */
  private engine(ms: number): number {
    let most = 0
    for (const f of this.world.followables(ms)) {
      if (f.channel !== 'rail' || f.length < LONG) continue
      const seen = WATCH.filter(({ after, eye }) => {
        const p = f.pose(ms + after)
        if (!p || Math.hypot(p.x - RAIL_CROSSING.east, p.z + RAIL_CROSSING.north) > SPAN) return false
        const east = eye.east - p.x
        const north = eye.north + p.z
        const away = Math.hypot(east, north)
        // Within 14 degrees of the middle, where every screen shows it, and the camera at most 80 degrees off its bow.
        return -(east * Math.sin(eye.yaw) + north * Math.cos(eye.yaw)) > 0.97 * away && east * Math.sin(p.heading) + north * Math.cos(p.heading) > 0.17 * away
      })
      most = Math.max(most, seen.length)
    }
    return most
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
