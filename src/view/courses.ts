/** What moves the camera when the visitor does not: a journey, the film, riding with something, walking. */
import { clamp } from '../core/math'
import type { Followable, World } from '../world/World'
import type { Sight } from './arc'
import { Casting } from './casting'
import { Film, FILM_SECONDS, filmPose, SETTLED } from './film'
import type { Wishes } from './Hands'
import { CLEAR, type Land } from './land'
import { brake, Drive, Spring, swing, Tow } from './motion'
import { aimAt, HIGHEST, lineOf, lineTo, RAD, towards, wrap, type Vec } from './space'
import type { CameraPose, Conducting, RigMode } from './types'
import { STOP, TILT, TURN, type Slopes } from './Grip'

const HOUR = 3600000
/** Share of its head start the clock gives back to the film each second. */
const CATCH_UP = 0.05
/** Per second: how quickly the camera of the film goes after the river when a lever moves it at a stroke. */
const FLOAT = 2.4

/** What a course may ask of the rig. */
export interface Aid {
  world: World
  land: Land
  slopes: Slopes
  /** Width over height of the picture. */
  aspect: () => number
  /** Adapts a lens for a wide screen to this one, vertical degrees. */
  lens: (fov: number) => number
}

export interface Course {
  readonly mode: RigMode
  /** Share of the way to the first view that has been covered, 0..1. Set by the rig. */
  near: number
  /** Whether what the hands do hands over the camera. */
  yields(w: Wishes): boolean
  /** The view after `dt` more seconds, or null when there is nothing left to show. */
  sight(dt: number, ms: number, w: Wishes | null): Sight | null
}

/** To a place, and there it ends. */
export class Trip implements Course {
  readonly mode = 'travel'
  near = 0

  constructor(private to: Sight) {}

  yields(w: Wishes): boolean {
    return w.acted
  }

  sight(): Sight {
    return this.to
  }
}

/** The opening film, which also sets the clock. */
export class Take implements Course {
  readonly mode = 'flight'
  near = 0
  /** Seconds into the film. */
  at: number
  /** Whether the clock still follows the film. */
  leads = true
  private play = new Spring()
  private river = new Tow()
  /** How far the clock was from the film's when the journey to it began, milliseconds. */
  private lag = 0
  /** The city does not stand still while the film gathers way: seconds the clock is ahead of it for that. */
  private ahead = 0
  private asked: Conducting | null = null
  private casting: Casting | null = null

  constructor(
    private aid: Aid,
    from: number,
    private film: Film | null,
  ) {
    this.at = clamp(from) * FILM_SECONDS
    if (this.at >= FILM_SECONDS) this.at = 0
  }

  get night(): Film | null {
    return this.film
  }

  /** Whether the clock stands so far from the film that winding it on the way would be a blur. */
  far(ms: number): boolean {
    return Math.abs(this.ready(ms).timeAt(this.at / FILM_SECONDS) - ms) > 15 * HOUR
  }

  /** From the first frame at full speed, or from a standstill at the end of the journey there. */
  begin(ms: number, running: boolean): void {
    const film = this.ready(ms)
    if (this.at >= SETTLED) while (!film.cast) this.cast(film)
    this.lag = running ? 0 : film.timeAt(this.at / FILM_SECONDS) - ms
    this.play.set(running ? 1 : 0)
    this.ahead = 0
  }

  yields(w: Wishes): boolean {
    return w.acted
  }

  sight(dt: number, ms: number): Sight {
    const film = this.film ?? this.ready(ms)
    if (dt > 0 && !film.cast) this.cast(film)
    // Under way before the journey there has quite ended, so that nothing comes to a stop in between.
    const play = this.play.step(this.near > 0.72 ? 1 : 0, 1.7, dt)
    const speed = play > 0.9999 ? 1 : play
    this.at += dt * speed
    this.ahead += dt * (1 - speed - CATCH_UP * this.ahead)
    if (this.at >= FILM_SECONDS) {
      this.at -= FILM_SECONDS
      this.film = new Film(film.stops.at(-1)!.ms)
      this.casting = null
    }
    const level = this.aid.land.water(0, 0)
    if (dt > 0) this.river.step(level, FLOAT, dt)
    else this.river.set(level)
    return { pose: filmPose(this.at / FILM_SECONDS, this.aid.aspect(), this.river.value), reach: 250 }
  }

  /** Time and speed of the clock at this point of the film. */
  conduct(dt: number): Conducting | null {
    if (!this.leads || !this.film) return null
    const share = this.at / FILM_SECONDS
    const ms = this.film.timeAt(share) + this.ahead * 1000 - this.lag * (1 - swing(this.near))
    const last = this.asked
    const play = clamp(this.play.value)
    // On the way to the film the clock is wound to where the film is; then the film's own speed counts.
    const winding = this.lag !== 0 && this.near < 1 && last && dt > 0
    const rate = winding ? (ms - last.ms) / 1000 / dt : 1 + (this.film.rateAt(share) - 1) * play - CATCH_UP * this.ahead
    return (this.asked = { ms, rate })
  }

  /** Looks for the best minute of the night, a little in every frame. */
  private cast(film: Film): void {
    ;(this.casting ??= new Casting(this.aid.world, film)).look()
  }

  /** The film on the night the clock shows: from noon to noon. */
  private ready(ms: number): Film {
    const { film } = this
    if (film && ms >= film.stops[0]!.ms - 6 * HOUR && ms <= film.stops.at(-1)!.ms) return film
    this.casting = null
    return (this.film = new Film(ms - 12 * HOUR))
  }
}

/** Per second: how quickly the camera changes its seat beside or behind the thing it rides with. */
const SEAT = 4
/** A step of the clock so many times as long as the last one, and a third of a minute more: it has been set to another time. */
const LEAP = 5

/** Behind and above something that moves, looking at it; or close by its shoulder, looking where it goes. */
export class Ride implements Course {
  readonly mode = 'follow'
  near = 0
  private heading = new Spring()
  private round = 0
  private tilt = -17 * RAD
  /** By the shoulder, and how far the camera has got there: then it looks at a point ahead of the thing. */
  beside = false
  private lead = new Tow()
  /** Where a double click sends the camera; any hand on the picture calls it off. */
  private seat: { round: Tow; tilt: Tow; to: readonly [round: number, tilt: number] } | null = null
  private spin = new Drive()
  private tip = new Drive()
  private far: Tow
  private farTo: number
  private low = new Spring()
  private started = false
  /** Time, how far the clock had come, and heading of the thing at the last frame. */
  private last = { ms: 0, step: 0, heading: 0 }
  private recent = { spin: 0, tip: 0 }

  constructor(
    readonly target: Followable,
    private aid: Aid,
    private from: Readonly<CameraPose>,
  ) {
    this.farTo = this.behind
    this.far = new Tow(this.farTo)
  }

  /** How far back the camera sits at first, as a logarithm like `farTo`. */
  private get behind(): number {
    return Math.log(Math.min(260, 9 * Math.max(3, this.target.length) ** 0.58))
  }

  yields(w: Wishes): boolean {
    return !!(w.keys.ahead || w.keys.right || w.keys.rise)
  }

  sight(dt: number, ms: number, w: Wishes | null): Sight | null {
    const q = this.target.pose(ms)
    if (!q) return null
    const { heading, from, aid } = this
    const at: Vec = [q.x, -q.z, q.y + Math.min(14, 1.2 + 0.03 * this.target.length)]
    const first = !this.started
    // When the clock is set to another time the thing is elsewhere, and the camera with it: the same picture there.
    const step = first ? 0 : Math.abs(ms - this.last.ms)
    const leapt = dt > 0 && step > LEAP * this.last.step + 20000
    if (leapt) heading.set(heading.value + wrap(q.heading - this.last.heading), heading.speed)
    this.last = { ms, step, heading: q.heading }
    if (first) {
      this.started = true
      heading.set(q.heading)
      // Off the tail, on the side the camera comes from.
      const coming = Math.atan2(at[0] - from.east, at[1] - from.north)
      this.round = (wrap(coming - q.heading) < 0 ? -1 : 1) * 27 * RAD
    }
    heading.step(heading.value + wrap(q.heading - heading.value), 2, dt)
    if (w && dt > 0) this.turn(dt, w)
    const lead = this.lead.step(this.beside ? 1 : 0, SEAT, dt)
    at[0] += Math.sin(heading.value) * this.ahead * lead
    at[1] += Math.cos(heading.value) * this.ahead * lead
    const reach = Math.exp(this.far.step(this.farTo, this.seat ? SEAT : 14, dt))
    const yaw = heading.value + this.round
    const d = towards(yaw, this.tilt)
    const east = at[0] - d[0] * reach
    const north = at[1] - d[1] * reach
    // Over a bank or a bluff the camera rises early and keeps the thing in the picture: while it moves away, for where it will be.
    const goal = Math.exp(this.farTo)
    const floor = Math.max(aid.land.at(east, north), aid.land.at(at[0] - d[0] * goal, at[1] - d[1] * goal)) + CLEAR + 1 - at[2]
    if (first || leapt) this.low.set(floor)
    const low = this.low.step(floor, 4, dt)
    const high = -d[2] * reach - low
    const up = low + (high + Math.sqrt(high * high + 4)) / 2
    const flat = Math.hypot(d[0], d[1]) * reach
    return { pose: { east, north, up: at[2] + up, yaw, pitch: Math.atan2(-up, flat), fov: aid.lens(42 + 10 * lead) }, reach: Math.hypot(flat, up), elsewhere: leapt }
  }

  /** The visitor may look at it from any side without letting go of it. */
  private turn(dt: number, w: Wishes): void {
    const hand = w.pinch ?? w.drag
    if (w.wheel) this.farTo += w.wheel.amount
    if (w.double) this.sit(!this.beside)
    if (hand || w.keys.turn) this.rise()
    const { seat } = this
    if (hand) {
      // Whoever turns the view wants to see the thing itself.
      this.beside = false
      const spin = (hand.to.x - hand.from.x) * TURN - (w.pinch?.twist ?? 0)
      const tip = w.pinch ? w.pinch.lift * TILT : (hand.from.y - hand.to.y) * TILT
      if (w.pinch) {
        this.farTo -= Math.log(w.pinch.spread)
        this.far.shift(-Math.log(w.pinch.spread))
      }
      this.round += spin
      this.tilt += tip
      const keep = Math.exp(-dt / 0.05)
      this.recent.spin = this.recent.spin * keep + (spin / dt) * (1 - keep)
      this.recent.tip = this.recent.tip * keep + (tip / dt) * (1 - keep)
      this.spin.set(this.recent.spin)
      this.tip.set(this.recent.tip)
    } else if (seat) {
      this.round = seat.round.step(seat.to[0], SEAT, dt)
      this.tilt = seat.tilt.step(seat.to[1], SEAT, dt)
    } else {
      this.recent.spin = this.recent.tip = 0
      this.round += this.spin.step(w.keys.turn * 1.1, 6, dt)
      this.tilt = brake(this.tilt, this.tilt + this.tip.step(0, 6, dt), -1.45, 0.5, STOP, dt)
    }
    this.tilt = clamp(this.tilt, -1.45, 0.5)
    const { length } = this.target
    this.farTo = clamp(this.farTo, Math.log(6 + 0.3 * Math.min(length, 200)), Math.log(400 + 8 * length))
  }

  /** How far ahead of the middle of the thing the camera looks from beside it, metres. */
  private get ahead(): number {
    return 30 + this.target.length
  }

  /** Down to the shoulder of the thing, or back up behind it, on whichever side the camera is. */
  sit(beside: boolean): void {
    const { length } = this.target
    this.rise()
    this.beside = beside
    this.round = wrap(this.round)
    // Looking left of its way means sitting to the right of it.
    const way = this.round > 0 ? 1 : -1
    let to: readonly [number, number] = [way * 27 * RAD, -17 * RAD]
    this.farTo = this.behind
    if (beside) {
      // Off the rear corner, so that the thing fills one side of the picture and its way the other.
      const along = this.ahead + 0.5 * length + 5
      const aside = Math.min(22, 1.8 + 0.09 * length)
      const up = Math.min(14, 1.2 + 0.05 * length)
      to = [way * Math.atan(aside / along), -Math.atan(up / along)]
      this.farTo = Math.log(Math.hypot(along, aside, up))
    }
    this.seat = { round: new Tow(this.round, this.spin.speed), tilt: new Tow(this.tilt, this.tip.speed), to }
  }

  /** Up from the seat, keeping its speed. */
  private rise(): void {
    const { seat } = this
    if (!seat) return
    this.spin.set(seat.round.speed)
    this.tip.set(seat.tilt.speed)
    this.seat = null
  }
}

/** Per second: how quickly the eyes follow the ground under the feet. */
const FOOT = 7

/** On foot, eyes 1.65 m above the ground. */
export class Walk implements Course {
  readonly mode = 'stand'
  near = 0
  /** Set when zooming out has gone past the widest view: time to take off. */
  leaving = false
  private pose: CameraPose
  private foot = new Spring()
  private ahead = new Drive()
  private right = new Drive()
  private turn = new Drive()
  private spin = new Drive()
  private tip = new Drive()
  private zoom = new Spring()
  private zoomTo = 0
  private seen: Vec | null = null
  private walking = false
  private started = false
  private open = Infinity
  private sinceLook = 1

  constructor(
    private aid: Aid,
    from: Readonly<CameraPose>,
    east: number,
    north: number,
    private facing?: readonly [east: number, north: number],
  ) {
    this.pose = { ...from, east, north, pitch: 1.5 * RAD, fov: this.wide }
  }

  private get wide(): number {
    return this.aid.lens(58)
  }

  yields(w: Wishes): boolean {
    return w.keys.rise > 0
  }

  sight(dt: number, _ms: number, w: Wishes | null): Sight {
    const { pose, aid } = this
    if (!this.started) {
      this.started = true
      this.find()
      this.foot.set(aid.land.at(pose.east, pose.north))
    }
    if (w && dt > 0) {
      this.look(dt, w)
      this.go(dt, w)
    }
    // The step falls behind a slope by 2 / 7 of a second: so it looks that far ahead.
    const [e, n] = across(pose.yaw, (this.ahead.speed * 2) / FOOT, (this.right.speed * 2) / FOOT)
    pose.up = this.foot.step(aid.land.at(pose.east + e, pose.north + n), FOOT, dt) + 1.65
    return { pose: { ...pose }, reach: 28 }
  }

  /** Where one stands, seen from above and behind. */
  above(): Sight {
    const { pose } = this
    const back = 42
    const view = { ...pose, pitch: -32 * RAD, fov: this.aid.lens(46) }
    const d = towards(view.yaw, view.pitch)
    return { pose: { ...view, east: pose.east - d[0] * back, north: pose.north - d[1] * back, up: pose.up - d[2] * back }, reach: back }
  }

  private look(dt: number, w: Wishes): void {
    const { pose } = this
    const hand = w.drag ?? w.pinch
    const yaw = pose.yaw
    const pitch = pose.pitch
    if (hand) {
      if (hand.fresh || !this.seen) this.seen = lineOf(pose, ...this.aid.slopes(hand.from, pose.fov))
      aimAt(pose, this.seen, ...this.aid.slopes(hand.to, pose.fov), -1.2, HIGHEST)
      const keep = Math.exp(-dt / 0.05)
      this.spin.set(this.spin.speed * keep + (wrap(pose.yaw - yaw) / dt) * (1 - keep))
      this.tip.set(this.tip.speed * keep + ((pose.pitch - pitch) / dt) * (1 - keep))
    } else {
      this.seen = null
      pose.yaw += this.spin.step(0, 7, dt)
      pose.pitch = brake(pose.pitch, pose.pitch + this.tip.step(0, 7, dt), -1.2, HIGHEST, STOP, dt)
    }
    pose.yaw += this.turn.step(w.keys.turn * 1.1 * clamp(pose.fov / 46, 0.3, 1), 6, dt)
    const closer = (w.wheel?.amount ?? 0) + (w.double ? -0.8 : 0) - (w.pinch ? Math.log(w.pinch.spread) : 0)
    this.zoomTo = clamp(this.zoomTo + closer, -1.6, 0.3)
    if (this.zoomTo > 0.22) this.leaving = true
    else if (!closer && this.zoomTo > 0) this.zoomTo = Math.max(0, this.zoomTo - dt * 0.4)
    pose.fov = this.wide * Math.exp(Math.min(0, this.zoom.step(this.zoomTo, 9, dt)))
  }

  /** By the keys, or by resting a finger on the picture: then it walks until the finger is lifted, and sliding steers. */
  private go(dt: number, w: Wishes): void {
    const { pose, aid } = this
    this.walking = w.hold > 0.4 || (this.walking && (w.hold > 0 || !!w.drag))
    const pace = w.keys.fast ? 5 : 1.4
    let forward = w.keys.ahead || (this.walking ? 1 : 0)
    let aside = w.keys.right
    const size = Math.hypot(forward, aside)
    if (size > 0) {
      forward /= size
      aside /= size
      this.sinceLook += dt
      if (this.sinceLook > 0.12) {
        this.sinceLook = 0
        this.open = this.room(...across(pose.yaw, forward, aside))
      }
      const free = clamp((this.open - 0.7) / 1.2)
      forward *= free
      aside *= free
    } else this.sinceLook = 1
    const [e, n] = across(pose.yaw, this.ahead.step(forward * pace, 6, dt), this.right.step(aside * pace, 6, dt))
    // The water's edge is the end of the walk, unless one already stands in it.
    if (aid.land.wet(pose.east + e, pose.north + n) && !aid.land.wet(pose.east, pose.north)) return
    pose.east += e
    pose.north += n
  }

  /** Metres to the next wall in a direction. */
  private room(e: number, n: number): number {
    const { pose, land } = { pose: this.pose, land: this.aid.land }
    return land.pick({ ...pose, up: pose.up - 0.5 }, [e, n, 0])?.distance ?? Infinity
  }

  /** Out from under a roof, a tree of steel or a bridge deck to the nearest open ground. */
  private stepOut(land: Land): void {
    const { pose } = this
    const { east, north } = pose
    const covered = (r: number, a: number) => {
      const [e, n] = [east + Math.sin(a) * r, north + Math.cos(a) * r]
      return land.roof(e, n) > land.at(e, n) + 2.5
    }
    if (!covered(0, 0)) return
    for (const r of [4, 8, 13, 20, 30, 45])
      for (let i = 0; i < 12; i++) {
        // Backwards first: where the camera came from there is most likely a street.
        const a = pose.yaw + Math.PI + (i % 2 ? -1 : 1) * Math.ceil(i / 2) * 30 * RAD
        if (covered(r, a) || covered(r + 2, a)) continue
        pose.east = east + Math.sin(a) * (r + 1)
        pose.north = north + Math.cos(a) * (r + 1)
        return
      }
  }

  /** A clear spot close to the one asked for, and the longest view from there: along the street. */
  private find(): void {
    const { pose, facing } = this
    const { land } = this.aid
    this.stepOut(land)
    if (facing) {
      pose.yaw += wrap(Math.atan2(facing[0] - pose.east, facing[1] - pose.north) - pose.yaw)
      return
    }
    pose.up = land.at(pose.east, pose.north) + 1.65
    let best = 0
    let way = pose.yaw
    let walls = 0
    const look = (yaw: number) => {
      const open = this.room(Math.sin(yaw), Math.cos(yaw))
      if (open < 900) walls++
      const score = Math.sqrt(Math.min(open, 700)) * (0.75 + 0.25 * Math.cos(yaw - pose.yaw))
      if (score <= best) return
      best = score
      way = yaw
    }
    for (let i = 0; i < 24; i++) look(pose.yaw + i * 15 * RAD)
    if (!walls) return
    const rough = way
    for (const off of [-9, -6, -3, 3, 6, 9]) look(rough + off * RAD)
    pose.yaw += wrap(way - pose.yaw)
  }
}

/** Forward and sideways as east and north. */
const across = (yaw: number, forward: number, aside: number): [number, number] => [Math.sin(yaw) * forward + Math.cos(yaw) * aside, Math.cos(yaw) * forward - Math.sin(yaw) * aside]

/** The view a place asks for. */
export function sightOf(from: Readonly<Vec>, to: Readonly<Vec>, fov: number): Sight {
  const pose = { east: from[0], north: from[1], up: from[2], yaw: 0, pitch: 0, fov }
  const [d, reach] = lineTo(pose, to)
  pose.yaw = Math.atan2(d[0], d[1])
  pose.pitch = Math.asin(d[2])
  return { pose, reach }
}
