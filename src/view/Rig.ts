/**
 * The camera rig. It is always in one of five modes, and every change between them starts from where the camera is and
 * how it moves at that moment: nothing ever jumps, except behind a fade when a cut was asked for.
 */
import type { PerspectiveCamera, Ray } from 'three'
import { clamp } from '../core/math'
import type { ViewSpec } from '../city/types'
import type { Followable, World } from '../world/World'
import { Arc, type Sight } from './arc'
import { Ride, sightOf, Take, Trip, Walk, type Aid, type Course } from './courses'
import { FILM_SECONDS, lensFor, type Film } from './film'
import { Gaze } from './Gaze'
import { Grip, STOP } from './Grip'
import { Hands, type Kind, type Point, type Wishes } from './Hands'
import { CLEAR, Land, rayOf } from './land'
import { brake, Spring, swing } from './motion'
import { AXES, each, HIGHEST, lineOf, LOWEST, NONE, poseOf, RAD, slopes, towards, wrap, type Rates } from './space'
import type { CameraPose, Conducted, Conducting, LiveRig, RigMode, Touchpoint, TravelOptions } from './types'
import { Veil } from './Veil'

/** Greatest height, and greatest distance from downtown, metres. Motion fades out before either. */
const TOP = 14000
const EDGE = 38000
/** Longest step taken at once, real seconds. */
const LONGEST = 0.25
/** Real seconds the clock takes to fall back to real time when the visitor leaves the film. */
const EBB = 1.2
/** Per second: how quickly the last of a way down to the ground is covered at most. */
const SOFT = 6
/** The fastest a view turns when it changes hands, radians a second. */
const WHIRL = 4
const WIDE = 16 / 9

const IDLE: Wishes = { acted: false, drag: null, pinch: null, wheel: null, double: null, hold: 0, keys: { right: 0, ahead: 0, rise: 0, turn: 0, fast: false, any: false } }

const HELP: LiveRig['help'] = [
  ['Drag', 'Pull the ground along'],
  ['Right drag  Ctrl + drag', 'Turn and tilt around a point'],
  ['Scroll  Pinch', 'Move closer or away'],
  ['Double click', 'Go towards a point, or sit beside what you follow'],
  ['Two fingers', 'Pinch, twist and tilt at once'],
  ['Double tap, slide', 'Move closer or away with one finger'],
  ['Two-finger tap', 'Move away'],
  ['W  A  S  D', 'Move, as the arrow keys do'],
  ['Q  E', 'Turn left, turn right'],
  ['R  F', 'Rise, sink'],
  ['Shift', 'Faster'],
  ['Rest a finger', 'Walk ahead, when on foot'],
]

export class Rig implements LiveRig {
  readonly help = HELP
  readonly pose: CameraPose = { east: -420, north: -700, up: 9, yaw: 0.75, pitch: 0.03, fov: 46 }
  readonly flight = { progress: 0, resumable: false }
  mode: RigMode = 'free'
  following: Followable | null = null
  conducting: Conducting | null = null
  calm: boolean

  private land: Land
  private hands: Hands
  private grip: Grip
  private veil: Veil
  private aid: Aid
  private aspect: number

  /** What moves the camera; null while the visitor does. */
  private course: Course | null = null
  /** The course has been chosen but not begun: it starts with the next frame, when the time is known. */
  private pending: { cut: boolean; seconds?: number } | null = null
  /** closing: going dark at the old place. dark: at the new one, until it has loaded. */
  private cut: 'closing' | 'dark' | null = null
  private waited = 0
  private frames = 0
  private arc: Arc | null = null
  private time = 0
  private seconds = 1
  /** What is left of the motion the camera had before, on top of the course. */
  private offset = each(() => new Spring())
  private done: ((arrived: boolean) => void) | null = null
  private film: Film | null = null

  /** Speed of the shown camera, per real second. */
  private speed: Rates = { ...NONE }
  /** Height the camera would have without ground in the way, and what the ground adds to it. */
  private rest = this.pose.up
  private lift = new Spring()
  /** The ground under the last view as it was then, and how much of a sudden rise of it the camera has yet to make up. */
  private stood = 0
  private sunk = new Spring()
  /** No frame has been shown yet: the first view needs no journey. */
  private fresh = true
  /** The clock falling back to real time after the film. */
  private ebb: { ms: number; rate: number; t: number } | null = null
  private clock: Conducted | null = null

  private modes: ((m: RigMode) => void)[] = []
  private taps: ((at: Touchpoint) => void)[] = []
  private hovers: ((at: Touchpoint | null) => void)[] = []

  constructor(
    private camera: PerspectiveCamera,
    readonly dom: HTMLElement,
    readonly world: World,
  ) {
    this.aspect = camera.aspect
    this.calm = dom.ownerDocument?.defaultView?.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false
    this.land = new Land(world)
    this.hands = new Hands(dom)
    this.veil = new Veil(() => world.ctx?.engine?.post?.look?.uFade)
    const slope = (at: Point, fov: number) => this.slopes(at, fov)
    const lens = (fov: number) => lensFor(fov, this.camera.aspect)
    this.aid = { world, land: this.land, slopes: slope, aspect: () => this.camera.aspect, lens }
    this.grip = new Grip(this.land, slope, () => Math.min(62, lens(46)))
    this.hands.onTap = (at, kind) => {
      const t = this.touch(at, kind)
      for (const f of this.taps) f(t)
    }
    this.hands.onHover = (at, kind) => {
      if (!this.hovers.length) return
      const t = at && this.touch(at, kind)
      for (const f of this.hovers) f(t)
    }
  }

  set(pose: CameraPose): void {
    this.leave()
    this.course = this.pending = this.cut = this.arc = null
    this.following = null
    Object.assign(this.pose, poseOf(pose), { pitch: clamp(pose.pitch, LOWEST, HIGHEST) })
    this.settle()
    this.grip.take(this.pose)
    this.veil.clear()
    this.show()
    this.become('free')
  }

  travel(view: ViewSpec, o: TravelOptions = {}): Promise<boolean> {
    return this.go(sightOf(view.from, view.to, this.aid.lens(view.fov ?? 46)), o)
  }

  follow(target: Followable | null): void {
    if (!target) {
      if (this.course instanceof Ride || this.course instanceof Gaze) this.release()
      return
    }
    if (this.following?.id === target.id) return
    this.begin(new (target.gaze ? Gaze : Ride)(target, this.aid, { ...this.pose }), { cut: this.calm }, target)
  }

  get beside(): boolean | null {
    return this.course instanceof Ride ? this.course.beside : null
  }

  sit(beside: boolean): void {
    if (this.course instanceof Ride) this.course.sit(beside)
  }

  stand(east: number, north: number, facing?: readonly [east: number, north: number]): void {
    this.begin(new Walk(this.aid, this.pose, east, north, facing), { cut: this.calm })
  }

  startFlight(from = this.flight.resumable ? this.flight.progress : 0): void {
    this.begin(new Take(this.aid, from, this.film), { cut: this.calm })
    this.flight.progress = clamp(from)
  }

  release(): void {
    if (!this.course) return
    this.leave()
    this.course = this.pending = this.cut = this.arc = null
    this.following = null
    this.fold()
    this.grip.take(this.pose, this.speed)
    this.veil.open()
    this.become('free')
  }

  freeClock(): void {
    if (this.course instanceof Take) this.course.leads = false
    this.ebb = null
    this.conducting = null
  }

  conduct(clock: Conducted): () => void {
    this.clock = clock
    const off = clock.onChange(() => this.freeClock())
    return () => {
      off()
      if (this.clock === clock) this.clock = null
    }
  }

  onMode(f: (m: RigMode) => void): () => void {
    this.modes.push(f)
    return () => {
      this.modes = this.modes.filter((g) => g !== f)
    }
  }

  onTap(f: (at: Touchpoint) => void): () => void {
    this.taps.push(f)
    return () => {
      this.taps = this.taps.filter((g) => g !== f)
    }
  }

  onHover(f: (at: Touchpoint | null) => void): () => void {
    this.hovers.push(f)
    return () => {
      this.hovers = this.hovers.filter((g) => g !== f)
    }
  }

  ground(ray: Ray): { east: number; north: number; up: number } | null {
    const { origin: o, direction: d } = ray
    const hit = this.land.meet({ east: o.x, north: -o.z, up: o.y }, [d.x, -d.z, d.y], false)
    return hit && { east: hit.at[0], north: hit.at[1], up: hit.at[2] }
  }

  dispose(): void {
    this.leave()
    this.hands.dispose()
    this.modes = []
    this.taps = []
    this.hovers = []
  }

  update(dt: number, ms: number): void {
    const step = clamp(dt, 0, LONGEST)
    this.watch(step, ms)
    if (this.pending && (step > 0 || this.fresh)) this.launch(ms)
    if (step > 0) {
      this.fresh = false
      this.move(step, ms)
    }
    this.lead(step)
    this.show()
  }

  private go(to: Sight, o: TravelOptions): Promise<boolean> {
    return new Promise((ok) => {
      this.begin(new Trip(to), { cut: (o.cut ?? this.calm) || o.seconds === 0, seconds: o.seconds })
      this.done = ok
    })
  }

  private begin(course: Course, how: { cut: boolean; seconds?: number }, target: Followable | null = null): void {
    this.leave()
    this.course = course
    this.pending = how
    this.following = target
    this.become(course.mode)
  }

  /** Whatever runs ends here: the film can be picked up later, a journey reports that it did not arrive. */
  private leave(): void {
    const { course, done } = this
    if (course instanceof Take) {
      this.film = course.night
      this.flight.progress = course.at / FILM_SECONDS
      this.flight.resumable = this.flight.progress > 0.004
      if (this.conducting && Math.abs(this.conducting.rate - 1) > 0.01) this.ebb = { ...this.conducting, t: 0 }
    }
    this.done = null
    done?.(false)
  }

  private become(mode: RigMode): void {
    // Telling about 'follow' again matters: it may be another thing now.
    if (mode === this.mode && mode !== 'follow') return
    this.mode = mode
    for (const f of this.modes) f(mode)
  }

  /** The first frame of a course: time and place are known now. */
  private launch(ms: number): void {
    const { course, pending } = this
    this.pending = null
    this.arc = null
    if (!course || !pending) return
    if (course instanceof Take) this.ebb = null
    if (this.fresh) {
      this.place(ms, true)
      this.arrive()
      return
    }
    if (pending.cut || this.veil.dark || (course instanceof Take && course.far(ms))) {
      this.cut = 'closing'
      this.veil.close()
      this.fold()
      this.grip.take(this.pose, this.speed)
      return
    }
    this.cut = null
    this.veil.open()
    const end = course.sight(0, ms, null)
    if (!end) {
      this.release()
      return
    }
    if (course instanceof Take) course.begin(ms, false)
    if (course instanceof Gaze) {
      // Turning the eyes to the sky is no journey: that course eases in by itself, while the camera comes to rest.
      this.seconds = 3.6
      this.fold()
      for (const k of AXES) this.offset[k].set(0, this.speed[k])
      return
    }
    const d = towards(this.pose.yaw, this.pose.pitch)
    const height = Math.max(0, this.pose.up - this.land.at(this.pose.east, this.pose.north))
    const reach = clamp(this.land.meet(this.pose, d)?.reach ?? Infinity, 20, 60 + 5 * height)
    this.arc = new Arc({ pose: this.pose, reach }, end, (p) => this.land.roof(p.east, p.north, p.up))
    this.seconds = pending.seconds ?? this.arc.seconds
    this.time = 0
    this.fold()
    for (const k of AXES) this.offset[k].set(0, this.speed[k])
  }

  /** Puts the camera where the course begins. */
  private place(ms: number, running: boolean): void {
    const { course } = this
    if (!course) return
    if (course instanceof Take) course.begin(ms, running)
    course.near = 1
    const s = course.sight(0, ms, null)
    if (!s) {
      this.speed = { ...NONE }
      this.release()
      return
    }
    Object.assign(this.pose, s.pose)
    for (const k of AXES) this.offset[k].set(0)
    this.settle()
  }

  private arrive(): void {
    if (!(this.course instanceof Trip)) return
    const { done } = this
    this.course = null
    this.done = null
    this.grip.take(this.pose, this.speed)
    this.become('free')
    done?.(true)
  }

  private move(dt: number, ms: number): void {
    const w = this.hands.read(dt)
    this.fit()
    if (this.course?.yields(w)) this.release()
    const before = { ...this.pose }
    if (this.cut === 'closing') this.roam(dt, IDLE)
    else if (this.course) this.drive(dt, ms, w, before)
    else this.roam(dt, w)
    this.clear(dt, before)
    this.measure(dt, before)
    this.fade(dt, ms)
  }

  /** The speed of the picture, as much of it as another hand could take over. */
  private measure(dt: number, before: Readonly<CameraPose>): void {
    const { pose } = this
    const v = each((k) => (k === 'yaw' ? wrap(pose.yaw - before.yaw) : pose[k] - before[k]) / dt)
    const pace = Math.hypot(v.east, v.north, v.up)
    // Riding with a clock at sixty times ends in a glide and not in the next county; a leap of the clock is no speed at all.
    const most = 150 + 20 * Math.max(0, pose.up - this.stood)
    const share = pace > 5 * most ? 0 : Math.min(1, most / Math.max(1, pace))
    this.speed = each((k) => (k === 'yaw' || k === 'pitch' ? clamp(v[k], -WHIRL, WHIRL) * Math.sign(share) : v[k] * (k === 'fov' ? Math.sign(share) : share)))
  }

  /** Follows the course, first along the way there. `before` is the view of the last frame. */
  private drive(dt: number, ms: number, w: Wishes, before: CameraPose): void {
    const course = this.course!
    this.time += dt
    const x = this.arc ? Math.min(1, this.time / this.seconds) : 1
    course.near = x
    const end = course.sight(dt, ms, w)
    if (!end) {
      this.release()
      this.roam(dt, IDLE)
      return
    }
    if (course instanceof Walk && course.leaving) {
      void this.go(course.above(), { seconds: 2.6, cut: this.calm })
      this.launch(ms)
      if (this.cut) return
      this.drive(dt, ms, w, before)
      return
    }
    const next = this.arc ? this.arc.at(x, end) : end.pose
    const rate = Math.max(2.2, 9 / this.seconds)
    for (const k of AXES) next[k] += this.offset[k].step(0, rate, dt)
    next.pitch = end.elsewhere ? clamp(next.pitch, LOWEST, HIGHEST) : brake(this.pose.pitch, next.pitch, LOWEST, HIGHEST, STOP, dt)
    next.fov = clamp(next.fov, 5, 90)
    Object.assign(this.pose, next)
    this.rest = next.up
    if (end.elsewhere) {
      // Neither the tilt nor the heights of the old place mean anything here.
      this.settle()
      Object.assign(before, this.pose)
    }
    if (this.arc && x >= 1) {
      this.arc = null
      this.arrive()
    }
  }

  /** The visitor has the camera. */
  private roam(dt: number, w: Wishes): void {
    const { pose, lift } = this
    const p = { ...pose }
    this.grip.step(p, dt, w)
    this.bound(p)
    const rise = p.up - pose.up
    if (rise > 1e-6 && lift.value > 1e-3) {
      // Going up by choice: what the ground had added is now simply part of the height.
      this.grip.push(lift.speed)
      this.rest = p.up
      lift.set(0)
    } else if (rise > 0) this.rest += rise
    else this.rest = Math.max(this.rest + rise, Math.min(this.rest, this.land.at(p.east, p.north) + CLEAR))
    Object.assign(pose, p)
  }

  /** Motion outwards and upwards fades before the edge of the map and the top of the sky. */
  private bound(p: CameraPose): void {
    const from = this.pose
    if (p.up > from.up) {
      const room = clamp((TOP - from.up) / 2000)
      for (const k of ['east', 'north', 'up'] as const) p[k] = from[k] + (p[k] - from[k]) * room
      p.up = Math.min(p.up, Math.max(TOP, from.up))
    }
    const far = Math.hypot(p.east, p.north)
    const was = Math.hypot(from.east, from.north)
    if (far <= was || far < EDGE - 3000) return
    const least = Math.max(was, EDGE - 3000)
    const allowed = Math.min(Math.max(EDGE, was), least + (far - least) * clamp((EDGE - least) / 3000))
    p.east *= allowed / far
    p.north *= allowed / far
  }

  /** Keeps the eye above ground and water, rising early and settling late, as if the ground pushed on a soft spring. */
  private clear(dt: number, before: Readonly<CameraPose>): void {
    const { pose, speed, lift, land, sunk } = this
    // The film's path has been checked, and tiles that are still coarse may stand higher than the ground they stand for.
    const filmed = this.course instanceof Take && !this.arc && !this.cut
    const level = (e: number, n: number) => (filmed ? land.water(e, n) : land.at(e, n)) + CLEAR
    const here = level(pose.east, pose.north)
    // Finer ground has just arrived and stands higher: the camera is lifted up to it, not thrown.
    const grown = land.at(before.east, before.north) - this.stood
    if (grown > 0.01) sunk.value = Math.min(sunk.value + grown, CLEAR - 0.4)
    this.stood = land.at(pose.east, pose.north)
    const least = here - Math.max(0, sunk.step(0, 5, dt))
    let floor = least
    const pace = Math.hypot(speed.east, speed.north)
    // Only what is near matters, however fast it comes: with the clock at sixty times a tow covers miles a minute.
    const share = Math.min(1, (60 + 3 * Math.max(0, pose.up - here)) / (0.9 * Math.max(1, pace)))
    // On foot one looks after one's own steps.
    if (pace > 0.5 && !(this.course instanceof Walk && !this.arc))
      for (const t of [0.25, 0.5, 0.9]) floor = Math.max(floor, level(pose.east + speed.east * t * share, pose.north + speed.north * t * share) + clamp(0.04 * (pace - 8), 0, 4))
    const want = Math.max(0, floor - this.rest)
    lift.step(want, want > lift.value ? 6 : 2.2, dt)
    if (!want && lift.value < 1e-3) lift.set(0)
    pose.up = this.rest + Math.max(0, lift.value)
    // On its way down the camera is set on the ground, not dropped there.
    const lowest = before.up > least ? brake(before.up, -Infinity, least, before.up, SOFT, dt) : least
    if (pose.up >= lowest) return
    pose.up = lowest
    lift.set(lowest - this.rest, Math.max(0, lift.speed))
  }

  /** The height the ground added becomes the camera's own. */
  private fold(): void {
    this.rest = this.pose.up
    this.lift.set(0)
  }

  /** At rest in a new place, with no motion or ground to remember from the last one. */
  private settle(): void {
    this.speed = { ...NONE }
    this.stood = Infinity
    this.sunk.set(0)
    this.fold()
  }

  private fade(dt: number, ms: number): void {
    const { veil } = this
    veil.step(dt)
    if (this.cut === 'closing' && veil.dark) {
      this.cut = 'dark'
      this.waited = this.frames = 0
      this.place(ms, false)
      return
    }
    if (this.cut !== 'dark') return
    this.waited += dt
    this.frames++
    // A few frames for the new view to say what it needs, then as long as that takes, within reason.
    if (this.frames < 4 || (this.waited < 1.2 && !this.settled())) return
    this.cut = null
    veil.open()
    this.arrive()
  }

  private settled(): boolean {
    try {
      return this.world.settled()
    } catch {
      return false
    }
  }

  /** A clock that shows something else than the film asked for has been set by somebody. */
  private watch(dt: number, ms: number): void {
    const { conducting } = this
    if (!conducting) return
    const passed = conducting.rate * dt * 1000
    const slack = 1500 + Math.abs(passed) * 0.25
    if (ms < conducting.ms + Math.min(0, passed) - slack || ms > conducting.ms + Math.max(0, passed) + slack) this.freeClock()
  }

  private lead(dt: number): void {
    const { course, clock } = this
    if (course instanceof Take) {
      if (this.pending || this.cut === 'closing') this.conducting = null
      else {
        this.flight.progress = course.at / FILM_SECONDS
        this.conducting = course.conduct(dt)
      }
    } else if (this.ebb) {
      const { ebb } = this
      ebb.t += dt
      const rate = 1 + (ebb.rate - 1) * (1 - swing(ebb.t / EBB)) ** 4
      ebb.ms += ((rate + (this.conducting?.rate ?? rate)) / 2) * dt * 1000
      this.conducting = { ms: ebb.ms, rate }
      if (ebb.t >= EBB) this.ebb = null
    } else this.conducting = null
    if (!clock || !this.conducting) return
    clock.ms = this.conducting.ms
    clock.rate = this.conducting.rate
    clock.playing = true
  }

  /** A turned phone or a resized window keeps showing about as much of the city. */
  private fit(): void {
    const { aspect } = this.camera
    if (Math.abs(aspect / this.aspect - 1) < 0.001) return
    const half = Math.tan((this.pose.fov * RAD) / 2) * Math.sqrt(Math.min(WIDE, this.aspect) / Math.min(WIDE, aspect))
    this.aspect = aspect
    if (!this.course) this.pose.fov = clamp((2 * Math.atan(half)) / RAD, 5, 78)
  }

  private slopes(at: Point, fov: number): [number, number] {
    const { width, height } = this.hands.frame
    // The picture moves aside for an open panel: the middle of the view is not always the middle of the page.
    const v = this.camera.view
    return slopes(at.x + (v?.enabled ? v.offsetX : 0), at.y + (v?.enabled ? v.offsetY : 0), width, height, fov)
  }

  private touch(at: Point, pointerType: Kind): Touchpoint {
    const { left, top } = this.hands.frame
    const d = lineOf(this.pose, ...this.slopes(at, this.pose.fov))
    return { ray: rayOf(this.pose, d), x: at.x + left, y: at.y + top, pointerType }
  }

  private show(): void {
    const { camera, pose } = this
    camera.position.set(pose.east, pose.up, -pose.north)
    camera.rotation.set(pose.pitch, -pose.yaw, 0, 'YXZ')
    if (camera.fov === pose.fov) return
    camera.fov = pose.fov
    camera.updateProjectionMatrix()
  }
}
