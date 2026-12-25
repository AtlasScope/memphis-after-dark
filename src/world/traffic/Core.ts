/**
 * Downtown traffic on the page. The worker says where every vehicle is once a second; here these places become movement:
 * a smooth curve through them, wheels on the lane, a rear axle that cuts the corner, a trailer behind it, a body that dips
 * under the brakes, brake lamps and indicators. Everything follows from the time alone.
 */
import { TURN } from '../../city/network'
import { hash32 } from '../../core/random'
import { TRIP, WINDOW, type CoreWindow } from '../../workers/traffic.core'
import type { ModelInfo } from '../../workers/traffic.decode'
import type { Course } from '../../workers/traffic.streets'
import { STATE, TEXELS, type Bodies } from './Bodies'
import { MODEL } from './fleet'
import { paintOf } from './paint'
import { Track } from './track'

/** What one picture needs to know. */
export interface Scene {
  /** Seconds since 1970, and how many of them this picture is exposed. */
  t: number
  open: number
  camera: { x: number; y: number; z: number }
  /** Normals of the left and right edge of the picture and their distances, inwards positive. */
  edges: Float64Array
  /** Height of the sun in degrees. */
  sun: number
  /** Rain, snow or fog: everybody has the lamps on. */
  gloom: boolean
}

/** A window of the simulation with what the page adds to it. */
interface Kept {
  w: CoreWindow
  /** Where each trip was found last. */
  seg: Int32Array
  seed: Float32Array
  paint: Uint32Array
  /** Buses by their number, and when those that have left did so: as the last and as this block of the simulation has it. */
  buses: Map<number, number>
  gone: Map<number, readonly [number, number]>
}

/** Where a vehicle of the simulation is. */
export interface TripPose {
  x: number
  y: number
  z: number
  heading: number
  pitch: number
  speed: number
  metres: number
}

/** Metres from the camera to which wheels steer and trailers follow on their own line. */
const FINE = 170
const PLAIN = 700
/** Metres on both sides over which the front axle rounds off the way. */
const EASE = 1.5
/** After so many wheelbases a bend no longer shows in how a vehicle stands. */
const FAR = 6
/**
 * Metres on both sides of a place that say how sharply the road bends there, and how much of the corner that the road cuts
 * off within them a long vehicle gives back, because its rear wheels need the room.
 */
const SWING = 8
const WIDE: Readonly<Record<number, number>> = { [MODEL.tractor]: 1, [MODEL.citybus]: 0.7, [MODEL.schoolbus]: 0.7, [MODEL.boxtruck]: 0.6, [MODEL.dump]: 0.6, [MODEL.parcel]: 0.3 }

export class Core {
  readonly track: Track
  /** 0 to 1: the whole traffic appears and goes with this, for changes that nobody could follow. */
  level = 1
  private readonly kept = new Map<number, Kept>()
  private readonly info: readonly ModelInfo[]
  private readonly behind = { x: 0, z: 0 }
  /** Row of the sign of a bus, by its number. */
  sign: ((id: number, t: number) => number) | null = null

  constructor(
    course: Course,
    private readonly bodies: Bodies,
  ) {
    this.track = new Track(course)
    this.info = bodies.models
  }

  has(index: number): boolean {
    return this.kept.has(index)
  }

  put(index: number, w: CoreWindow): void {
    const seg = new Int32Array(w.count).fill(-1)
    const seed = new Float32Array(w.count)
    const paint = new Uint32Array(w.count)
    for (let k = 0; k < w.count; k++) {
      const h = hash32(Math.imul(w.route[k]!, 73856093) ^ w.id[k]!)
      seed[k] = h / 4294967296
      paint[k] = paintOf(w.model[k]!, hash32(h ^ 0x9e3779b9) / 4294967296)
    }
    const buses = new Map<number, number>()
    for (let k = 0; k < w.count; k++) if (w.flags[k]! & TRIP.bus) buses.set(w.id[k]!, k)
    const gone = new Map<number, readonly [number, number]>()
    for (let i = 0; i < w.gone.length; i += 3) gone.set(w.gone[i]!, [w.gone[i + 1]!, w.gone[i + 2]!])
    this.kept.set(index, { w, seg, seed, paint, buses, gone })
  }

  private readonly answer = { alive: false, gone: NaN }
  /** Whether a bus is on the road downtown at a moment, or since when it is no longer. */
  bus(id: number, t: number): { alive: boolean; gone: number } {
    const { answer } = this
    const index = Math.floor(t / WINDOW)
    const kept = this.kept.get(index)
    const k = kept?.buses.get(id)
    answer.alive = false
    answer.gone = NaN
    if (!kept) return answer
    if (k !== undefined) {
      const u = t - kept.w.from - kept.w.begin[k]!
      if (u >= 0 && u < kept.w.first[k + 1]! - kept.w.first[k]! - 1) answer.alive = true
    }
    const g = kept.gone.get(id)
    if (g) {
      const x = t / WINDOW - index
      answer.gone = g[0] + (g[1] - g[0]) * x * x * (3 - 2 * x)
    }
    return answer
  }

  /** Random number and paint of trip k of a window. */
  look(index: number, k: number): { seed: number; paint: number } | null {
    const kept = this.kept.get(index)
    return kept ? { seed: kept.seed[k]!, paint: kept.paint[k]! } : null
  }

  whereBus(id: number, t: number): TripPose | null {
    const kept = this.kept.get(Math.floor(t / WINDOW))
    const k = kept?.buses.get(id)
    return kept && k !== undefined ? this.stand(kept, k, t) : null
  }

  /** The place of a trip at any moment within the windows at hand. */
  where(route: number, id: number, t: number): TripPose | null {
    const kept = this.kept.get(Math.floor(t / WINDOW))
    if (!kept) return null
    const { w } = kept
    for (let k = 0; k < w.count; k++) if (w.id[k] === id && w.route[k] === route) return this.stand(kept, k, t)
    return null
  }

  private readonly pose: TripPose = { x: 0, y: 0, z: 0, heading: 0, pitch: 0, speed: 0, metres: 0 }
  private stand(kept: Kept, k: number, t: number): TripPose | null {
    const { w } = kept
    const { track, run, pose } = this
    const u = t - w.from - w.begin[k]!
    const a = w.first[k]!
    const last = w.first[k + 1]! - a - 1
    if (u < 0 || u >= last) return null
    this.drive(w.metres, a, last, u)
    const metres = run.metres - this.shift(kept, k, u)
    const info = this.info[w.model[k]!]!
    const front = metres - info.size[0] / 2 - info.axles[0]!
    const base = (info.axles.length > 2 ? 0.5 * (info.axles[1]! + info.axles[2]!) : info.axles[1]!) - info.axles[0]!
    track.at(w.route[k]!, front, kept.seg[k]!)
    const { x, y, z } = track
    track.at(w.route[k]!, front - base, track.seg)
    const dx = x - track.x
    const dz = z - track.z
    const l = Math.max(Math.hypot(dx, dz), 1e-6)
    const back = -info.axles[0]!
    pose.heading = Math.atan2(dx, -dz)
    pose.pitch = Math.atan2(y - track.y, base)
    pose.x = x - (dx / l) * back
    pose.z = z - (dz / l) * back
    pose.y = y - Math.tan(pose.pitch) * back
    pose.speed = run.speed
    pose.metres = metres
    return pose
  }

  /** A bus that comes from outside has not driven a whole second yet when the simulation knows it first. */
  private shift({ w }: Kept, k: number, u: number): number {
    if (u >= 5 || !(w.flags[k]! & TRIP.bus) || !(w.flags[k]! & TRIP.begins) || !(this.track.course.ends[w.route[k]!]! & 1)) return 0
    const m = w.metres[w.first[k]!]!
    return m > 25 ? 0 : 0.5 * m * (1 - u / 5) ** 2
  }

  /** Forgets everything but the windows near the present one. */
  tidy(index: number, reach: number): void {
    for (const k of this.kept.keys()) if (Math.abs(k - index) > reach) this.kept.delete(k)
  }

  clear(): void {
    this.kept.clear()
  }

  window(index: number): CoreWindow | undefined {
    return this.kept.get(index)?.w
  }

  /** Adds everybody who is on the road at the moment and can be seen to the list of bodies. */
  draw(s: Scene): boolean {
    const index = Math.floor(s.t / WINDOW)
    const kept = this.kept.get(index)
    if (!kept) return false
    const { w } = kept
    const now = s.t - w.from
    for (let k = 0; k < w.count; k++) {
      const u = now - w.begin[k]!
      if (u < 0) continue
      const a = w.first[k]!
      const last = w.first[k + 1]! - a - 1
      if (u >= last) continue
      this.one(s, kept, k, u, a, last)
    }
    return true
  }

  /** Metres driven and speed at second u of a trip. */
  private readonly run = { metres: 0, speed: 0, push: 0 }
  private drive(m: Float32Array, a: number, last: number, u: number): void {
    const i = Math.floor(u)
    const f = u - i
    const p1 = m[a + i]!
    const p2 = m[a + i + 1]!
    const p0 = i > 0 ? m[a + i - 1]! : 2 * p1 - p2
    const p3 = i + 2 <= last ? m[a + i + 2]! : 2 * p2 - p1
    const q0 = p1 - p0
    const q1 = p2 - p1
    const q2 = p3 - p2
    // Never backwards, and at rest where the simulation stands
    const t1 = Math.min(0.5 * (q0 + q1), 3 * Math.min(q0, q1))
    const t2 = Math.min(0.5 * (q1 + q2), 3 * Math.min(q1, q2))
    const c = 3 * q1 - 2 * t1 - t2
    const d = t1 + t2 - 2 * q1
    this.run.metres = p1 + f * (t1 + f * (c + f * d))
    this.run.speed = t1 + f * (2 * c + f * 3 * d)
    this.run.push = 0.5 * (q2 - q0)
  }

  private one(s: Scene, kept: Kept, k: number, u: number, a: number, last: number): void {
    const { track, run, bodies } = this
    const { w } = kept
    const model = w.model[k]!
    const trailer = w.trailer[k]!
    const info = this.info[model]!
    this.drive(w.metres, a, last, u)
    const bus = (w.flags[k]! & TRIP.bus) > 0
    const metres = run.metres - (bus ? this.shift(kept, k, u) : 0)
    const { speed, push } = run
    const route = w.route[k]!
    const nose = info.size[0] / 2 + info.axles[0]!
    const front = metres - nose
    track.at(route, front, kept.seg[k]!)
    const seg = (kept.seg[k] = track.seg)
    const { x, y, z } = track
    const cx = x - s.camera.x
    const cy = y - s.camera.y
    const cz = z - s.camera.z
    const d2 = cx * cx + cy * cy + cz * cz
    const e = s.edges
    // Out of the picture and too far away to throw a shadow into it
    if (d2 > 90 * 90) for (let i = 0; i < 8; i += 4) if (e[i]! * x + e[i + 1]! * y + e[i + 2]! * z + e[i + 3]! < -30) return
    if (bodies.n + 2 > bodies.o.moving) return

    let dx = track.dx
    let dz = track.dz
    const flags = w.flags[k]!
    let fade = this.level
    // Buses go on outside of downtown, there is nothing to fade
    const open = bus ? track.course.ends[route]! : 0
    if (flags & (open & 1 ? TRIP.fadesIn : TRIP.begins | TRIP.fadesIn) && u < 2.5) fade *= u / 2.5
    if (flags & (open & 2 ? TRIP.fadesOut : TRIP.ends | TRIP.fadesOut) && last - u < 2.5) fade *= (last - u) / 2.5

    const seed = kept.seed[k]!
    let state = STATE.driver as number
    if (s.gloom || s.sun < 3 - 7 * ((seed * 37.7) % 1)) state |= STATE.lit
    else if ((seed * 53.1) % 1 < 0.66) state |= STATE.day
    if (push < -0.75 || speed < 0.35) state |= STATE.brake
    if (bus && state & STATE.lit) state |= STATE.cabin

    let steer = 0
    let pitch = 0
    let dive = 0
    let sway = 0
    const fine = d2 < FINE * FINE
    const axle = info.axles.length > 2 ? 0.5 * (info.axles[1]! + info.axles[2]!) : info.axles[1]!
    const base = axle - info.axles[0]!
    let px = x
    let py = y
    let pz = z
    let heading = Math.atan2(dx, -dz)
    const swing = fine ? (WIDE[model] ?? 0) * Math.min(1, (FINE - Math.sqrt(d2)) / 40) : 0
    if (d2 < PLAIN * PLAIN) {
      let from = heading
      // The rear axle: on a straight road behind the front one, in a bend on its own shorter way
      track.at(route, front - base, seg)
      let bx = track.x
      let bz = track.z
      const by = track.y
      if (fine) {
        state |= this.signal(seg, front, seed)
        // Lanes are wide: nobody drives exactly in the middle, and whoever is slow keeps to the right
        const aside = model >= MODEL.carriage ? 0.55 : 0.5 * (seed - 0.5) * (model >= MODEL.tractor ? 0.3 : 1)
        const ox = Math.cos(heading) * aside
        const oz = Math.sin(heading) * aside
        if (this.bends(route, front, seg, base, FAR * base, swing > 0 ? SWING : EASE)) {
          // Steered along the bend itself, not along the short straight pieces of which it is made
          this.lead(route, front - 1, seg, swing)
          const ax = track.x
          const az = track.z
          this.lead(route, front + 1, track.seg, swing)
          from = Math.atan2(track.x - ax, az - track.z)
          this.follow(route, front, base, seg, swing)
          px = track.x
          pz = track.z
          bx = this.behind.x
          bz = this.behind.z
        }
        px += ox
        pz += oz
        bx += ox
        bz += oz
      }
      dx = px - bx
      dz = pz - bz
      heading = Math.atan2(dx, -dz)
      pitch = Math.atan2(y - by, base)
      steer = angle(from - heading)
      const soft = model === MODEL.tractor ? 0.35 : 1
      dive = Math.max(-0.035, Math.min(0.03, push * 0.0065)) * soft
      const curve = Math.tan(Math.max(-0.6, Math.min(0.6, steer))) / base
      sway = Math.max(-0.06, Math.min(0.06, speed * speed * curve * 0.0085)) * soft
    }
    // The model's middle lies behind its front axle
    const l = Math.max(Math.hypot(dx, dz), 1e-6)
    const back = -info.axles[0]!
    px -= (dx / l) * back
    pz -= (dz / l) * back
    py -= Math.tan(pitch) * back

    // What the vehicle does while the picture is exposed
    let mx = 0
    let my = 0
    let mz = 0
    if (s.open > 0.05 && speed > 0.2) {
      const before = Math.max(u - s.open, 0)
      this.drive(w.metres, a, last, before)
      track.at(route, run.metres - nose, seg)
      mx = track.x - x
      my = track.y - y
      mz = track.z - z
    }
    const slot = bodies.add(k, px, py, pz, heading, pitch, 0, steer, metres, kept.paint[k]!, model, state, fade, seed, dive, sway, mx, my, mz, speed)
    if (bus && this.sign) bodies.sign(slot, this.sign(w.id[k]!, s.t))
    if (trailer) this.trail(slot, k, route, front, base, seg, trailer, d2, swing, seed, state, fade, metres, mx, my, mz, speed)
  }

  /** Turn of the next bends within sight of the driver. One in six does not bother to signal. */
  private signal(seg: number, s: number, seed: number): number {
    if ((seed * 71.3) % 1 < 0.17) return 0
    const { segAt, segPiece, turn } = this.track.course
    for (let i = seg; i < seg + 6 && i < segPiece.length; i++) {
      if (segAt[i]! - s > 42 || (i > seg && segAt[i]! <= 0)) break
      const t = turn[segPiece[i]!]!
      if (t === TURN.left || t === TURN.back) return STATE.left
      if (t === TURN.right) return STATE.right
    }
    return 0
  }

  /**
   * Where the front axle runs: on the mean of a few metres of the way, so that the small corners between the points of a bend
   * do not show. A long vehicle keeps to the outside before a bend and in it, so that the wheels behind it miss the corner:
   * away from the mean of its way over the next and the last `SWING` metres.
   */
  private lead(route: number, s: number, seg: number, swing: number): void {
    const { track } = this
    let x = 0
    let z = 0
    if (swing > 0) {
      for (let i = -2; i <= 2; i++) {
        if (!i) continue
        track.at(route, s + (i * SWING) / 2, seg)
        const weight = i === 1 || i === -1 ? 2 : 1
        x += weight * track.x
        z += weight * track.z
        seg = track.seg
      }
    }
    track.at(route, s - EASE, seg)
    let mx = track.x
    let mz = track.z
    track.at(route, s + EASE, track.seg)
    mx += track.x
    mz += track.z
    track.at(route, s, track.seg)
    mx = (mx + 2 * track.x) / 4
    mz = (mz + 2 * track.z) / 4
    track.x = swing > 0 ? mx + swing * (mx - (x + 2 * mx) / 8) : mx
    track.z = swing > 0 ? mz + swing * (mz - (z + 2 * mz) / 8) : mz
  }

  /**
   * Whether the way of a vehicle leaves the straight line through its front axle: at its rear axle, or so far behind it that
   * the bend still shows in how it stands, or ahead where a long one begins to swing out.
   */
  private bends(route: number, front: number, seg: number, base: number, far: number, ahead: number): boolean {
    const { track } = this
    track.at(route, front, seg)
    const { x, z } = track
    const l = Math.max(Math.hypot(track.dx, track.dz), 1e-6)
    const ux = track.dx / l
    const uz = track.dz / l
    track.at(route, front - base, seg)
    if (Math.abs((track.x - x) * uz - (track.z - z) * ux) > 0.01) return true
    track.at(route, front - far, track.seg)
    if (Math.abs((track.x - x) * uz - (track.z - z) * ux) > 0.05) return true
    track.at(route, front + ahead, seg)
    return Math.abs((track.x - x) * uz - (track.z - z) * ux) > 0.02
  }

  /** Drags the rear axle behind the front one, from a place where the road was still straight for it. Leaves `track` at the front one. */
  private follow(route: number, front: number, base: number, seg: number, swing: number): void {
    const { track, behind } = this
    const steps = 20
    const far = FAR * base
    track.at(route, front - far - base, seg)
    let bx = track.x
    let bz = track.z
    for (let i = 0; i <= steps; i++) {
      this.lead(route, front - far + (far * i) / steps, track.seg, swing)
      const ex = track.x - bx
      const ez = track.z - bz
      const f = 1 - base / Math.max(Math.hypot(ex, ez), 0.1)
      bx += ex * f
      bz += ez * f
    }
    behind.x = bx
    behind.z = bz
  }

  private trail(slot: number, k: number, route: number, front: number, base: number, seg: number, trailer: number, d2: number, swing: number, seed: number, state: number, fade: number, metres: number, mx: number, my: number, mz: number, speed: number): void {
    const { track, behind } = this
    const { data } = this.bodies
    const info = this.info[trailer]!
    const truck = this.info[MODEL.tractor]!
    const o = slot * TEXELS * 4
    const h = data[o + 3]!
    // The coupling sits a little in front of the rear axles of the truck
    const hx = data[o]! - Math.sin(h) * truck.hitch!
    const hz = data[o + 2]! + Math.cos(h) * truck.hitch!
    const wheels = 0.5 * (info.axles[0]! + info.axles[1]!)
    const arm = wheels - info.hitch!
    const reach = truck.hitch! - truck.axles[0]!
    let bx: number
    let bz: number
    track.at(route, front - reach - arm, seg)
    const by = track.y
    bx = track.x
    bz = track.z
    if (d2 < FINE * FINE * 2.2) {
      // Coupling and trailer axles, step by step along the way they came
      const far = 90
      if (this.bends(route, front, seg, reach + arm, far, swing > 0 ? SWING : EASE)) {
        const steps = 40
        track.at(route, front - far - reach - arm, seg)
        bx = track.x
        bz = track.z
        track.at(route, front - far - base, track.seg)
        let ax = track.x
        let az = track.z
        for (let i = 0; i <= steps; i++) {
          this.lead(route, front - far + (far * i) / steps, track.seg, swing)
          let ex = track.x - ax
          let ez = track.z - az
          let f = 1 - base / Math.max(Math.hypot(ex, ez), 0.1)
          ax += ex * f
          az += ez * f
          const g = 1 - reach / base
          ex = ax + (track.x - ax) * g - bx
          ez = az + (track.z - az) * g - bz
          f = 1 - arm / Math.max(Math.hypot(ex, ez), 0.1)
          bx += ex * f
          bz += ez * f
        }
      }
    }
    behind.x = bx
    behind.z = bz
    const dx = hx - bx
    const dz = hz - bz
    const l = Math.max(Math.hypot(dx, dz), 1e-6)
    const heading = Math.atan2(dx, -dz)
    const hy = data[o + 1]! - Math.tan(data[o + 4]!) * truck.hitch!
    const pitch = Math.atan2(hy - by, arm)
    // Middle of the trailer, measured from its coupling
    const m = -info.hitch!
    const x = hx - (dx / l) * m
    const z = hz - (dz / l) * m
    const y = hy - Math.tan(pitch) * m
    const paint = paintOf(trailer, (seed * 97.3) % 1)
    this.bodies.add(k, x, y, z, heading, pitch, 0, 0, metres, paint, trailer, state & ~STATE.driver, fade, (seed * 7.7) % 1, 0, 0, mx, my, mz, speed)
  }
}

const angle = (a: number): number => {
  while (a > Math.PI) a -= 2 * Math.PI
  while (a < -Math.PI) a += 2 * Math.PI
  return a
}
