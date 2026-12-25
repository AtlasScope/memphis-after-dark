/**
 * Work around the parked aircraft: loaders that lift containers from the main deck, trains of dollies between the
 * loaders and the halls, tugs, stairs, power carts, belt loaders at the passenger gates. Everything follows from the
 * time an aircraft arrives and leaves; the vehicles and their ways are invented.
 */
import type { Vector3 } from 'three'
import { clamp, lerp, smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import { TINT, type LightField, type LightSpec } from '../../render/Lights'
import type { AirfieldData } from '../../workers/airfield.decode'
import type { CraftInfo } from '../../workers/craft.decode'
import { along, onWay, type Apron, type GroundPose, type Stand, type Visit } from './apron'
import type { Fleet, Posed } from './Fleet'
import type { Shades } from './Veils'

/** Containers on the main deck. */
const CANS: Record<string, number> = { b763: 24, b752: 15, a306: 21, md11: 26, b77l: 27 }
/** The stand's own idea of an aircraft while none is there: cargo door left of and ahead of the middle, sill, length. */
const USUAL: Record<string, readonly [number, number, number]> = { '777': [-3.1, -11, 63.7], MD11: [-3, 18.4, 61.6], '767': [-2.5, 16, 55], A300: [-2.8, 15.6, 54], '757': [-1.9, 13.6, 47.3] }
/** Trains run this far to the left of the middle line; the same numbers as in pipeline/models/air/apron.py. */
const LINE: Record<string, number> = { '777': 14.7, MD11: 14.6, '767': 14.1, A300: 14.4, '757': 13.5 }
/** Dollies in a train, metres from one to the next, and from the first to the tractor. */
const TRAIN = 4
const PITCH = 4.25
const LEAD = 4
/** Seconds for one train at the loader when there is no hurry. */
const CYCLE = 360
/** A train vanishes this far along its way, behind the door of the hall. */
const DOOR = 14
/** Loader: its bridge ends this far ahead of its middle, and the heights of platform and bridge when they are down. */
const BRIDGE = 4.7
const PLATFORM_TOP = 0.56
const BRIDGE_TOP = 0.8
const DECK = 0.53
/** Half width, half length and softness of the shade under each vehicle. */
const UNDER: Record<string, readonly [number, number, number]> = {
  tug: [1.3, 3.6, 0.5], tractor: [0.7, 1.4, 0.35], dolly: [1.25, 1.7, 0.3], full: [1.25, 1.7, 0.3], loader: [1.7, 4.7, 0.7], stairs: [1.1, 3.6, 0.6],
  cart: [0.8, 1.5, 0.35], van: [1.0, 2.8, 0.4], belt: [0.95, 3.4, 0.5], bags: [0.75, 1.6, 0.3], tanker: [1.25, 4.6, 0.5],
}
const TAU = Math.PI * 2

interface Work {
  /** Start of the first train at the loader, seconds for each train, number of trains, containers. */
  from: number
  cycle: number
  trains: number
  cans: number
  load: boolean
}

interface Plan {
  works: Work[]
  /** Loader at the door and door open: from, until. */
  near: [number, number][]
}

const plans = new WeakMap<Visit, Plan>()

/** When an aircraft is unloaded and loaded again, from the time it stands. */
export function planOf(v: Visit): Plan {
  const known = plans.get(v)
  if (known) return known
  const f = (v.arrival ?? v.departure)!
  const cans = CANS[f.type.model] ?? 0
  const works: Work[] = []
  const near: [number, number][] = []
  if (cans && f.op) {
    const jobs = (v.arrival ? 1 : 0) + (v.departure ? 1 : 0)
    const free = v.leaves - v.parked - 1320
    let trains = Math.ceil(cans / TRAIN)
    const cycle = clamp(free / (jobs * trains), 170, CYCLE)
    trains = Math.min(trains, Math.floor(free / (jobs * cycle)))
    if (trains > 0) {
      const on = Math.min(cans, trains * TRAIN)
      const jitter = hash01(v.index, 31) * 120
      if (v.arrival) works.push({ from: v.parked + 260 + (free > 3600 ? jitter : 0), cycle, trains, cans: on, load: false })
      if (v.departure) works.push({ from: v.leaves - 780 - trains * cycle, cycle, trains, cans: on, load: true })
      for (const w of works) near.push([w.from - 110, w.from + w.cycle * w.trains + 40])
      // Not worth driving away between unloading and loading.
      if (near.length === 2 && near[1]![0] - near[0]![1] < 2400) near.splice(0, 2, [near[0]![0], near[1]![1]])
    }
  }
  const plan = { works, near }
  plans.set(v, plan)
  return plan
}

const during = (near: readonly [number, number][], t: number, ease: number) => near.reduce((m, [a, b]) => Math.max(m, smoothstep(a - ease, a, t) * (1 - smoothstep(b, b + ease, t))), 0)

/** How far the main deck cargo door is open, 0 to 1. */
export const doorOf = (v: Visit, t: number): number => during(planOf(v).near, t, 45)

/** Metres covered after a time, speeding up gently. */
export function travelled(seconds: number, speed: number): number {
  const a = 0.4
  const t = speed / a
  return seconds <= 0 ? 0 : seconds < t ? 0.5 * a * seconds * seconds : speed * (seconds - t / 2)
}

/** Metres the first dolly of a train has passed the loader; negative before it gets there. The train started work `s` seconds ago. */
export function advance(s: number, cycle: number, speed: number): number {
  if (s < 0) return -travelled(-s, speed)
  const q = cycle / TRAIN
  const k = Math.min(Math.floor(s / q), TRAIN - 1)
  if (k === TRAIN - 1) return k * PITCH + travelled(s - k * q - 0.8 * q, speed)
  return (k + smoothstep(0.8, 1, s / q - k)) * PITCH
}

interface Place {
  stand: Stand
  /** Of the way in the airfield file, or null where no trains run. */
  loop: Loop | null
  visits: Visit[]
  seed: number
  long: number
}

class Loop {
  readonly s: Float32Array
  readonly total: number
  readonly speed: number

  constructor(
    readonly e: Float32Array,
    readonly n: Float32Array,
    /** Metres along the way where it passes the middle of the stand. */
    readonly middle: number,
    readonly aside: number,
  ) {
    this.s = new Float32Array(e.length)
    for (let i = 1; i < e.length; i++) this.s[i] = this.s[i - 1]! + Math.hypot(e[i]! - e[i - 1]!, n[i]! - n[i - 1]!)
    this.total = this.s[e.length - 1]!
    this.speed = clamp(4.4 + (this.total - 400) / 700, 4.4, 7)
  }

  private point(s: number, k: 0 | 1): void {
    let lo = 0
    let hi = this.s.length - 1
    while (hi - lo > 1) {
      const m = (lo + hi) >> 1
      if (this.s[m]! <= s) lo = m
      else hi = m
    }
    const u = clamp((s - this.s[lo]!) / Math.max(this.s[hi]! - this.s[lo]!, 1e-3))
    P[k * 2] = lerp(this.e[lo]!, this.e[hi]!, u)
    P[k * 2 + 1] = lerp(this.n[lo]!, this.n[hi]!, u)
  }

  /** Place and heading `s` metres along, on the right-hand side of the way. */
  at(s: number, axis: number, out: Pose): void {
    this.point(s - 1.4, 0)
    this.point(s + 1.4, 1)
    const de = P[2]! - P[0]!
    const dn = P[3]! - P[1]!
    const l = Math.hypot(de, dn) || 1
    const away = smoothstep(26, 70, Math.abs(s - axis))
    const side = away * (2.1 + this.aside * smoothstep(60, 160, Math.min(s, this.total - s)))
    out.e = (P[0]! + P[2]!) / 2 + (dn / l) * side
    out.n = (P[1]! + P[3]!) / 2 - (de / l) * side
    out.h = Math.atan2(de, dn)
  }
}

interface Pose {
  e: number
  n: number
  h: number
}

const P = new Float64Array(4)
const pose: Pose = { e: 0, n: 0, h: 0 }
const G: GroundPose = { x: 0, y: 0, heading: 0, speed: 0 }
const spec: LightSpec = { x: 0, y: 0, z: 0, color: TINT.white, candela: 0 }

export interface RampView {
  /** Archive seconds, and running seconds for what flashes. */
  t: number
  cam: Vector3
  /** Nothing is drawn beyond this many metres. */
  reach: number
  lamps: LightField
  shades: Shades
  /** 0..1, headlights and beacons. */
  dark: number
  steady: boolean
}

export class Ramp {
  private places: Place[]
  private id: Record<string, number> = {}
  private names: string[]
  private copy: Posed = { model: 0, x: 0, y: 0, z: 0, heading: 0 }
  private fade = 1
  private view!: RampView

  constructor(
    field: AirfieldData,
    apron: Apron,
    private fleet: Fleet,
    private ground: (east: number, north: number) => number,
  ) {
    this.names = fleet.names
    for (const name of ['tug', 'tractor', 'dolly', 'full', 'can', 'loader', 'stairs', 'cart', 'van', 'belt', 'bags', 'tanker', 'sock']) this.id[name] = fleet.model(name)
    const { from, middle, east, north } = field.loops
    this.places = apron.stands.map((stand, i) => {
      const k = field.stands.findIndex((s) => Math.abs(s[0] - stand.x) < 2 && Math.abs(s[1] - stand.y) < 2)
      const a = k < 0 ? 0 : from[k]!
      const b = k < 0 ? 0 : from[k + 1]!
      const seed = hash01(i, 401)
      const loop = b - a > 2 ? new Loop(east.subarray(a, b), north.subarray(a, b), middle[k]!, 0) : null
      return { stand, seed, long: USUAL[stand.size]?.[2] ?? 38, visits: [], loop: loop && loop.total > 900 ? new Loop(loop.e, loop.n, loop.middle, Math.floor(seed * 3) * 3.4) : loop }
    })
    for (const v of apron.visits) this.places[apron.stands.indexOf(v.stand)]?.visits.push(v)
    for (const p of this.places) p.visits.sort((a, b) => a.parked - b.parked)
  }

  add(view: RampView): void {
    this.view = view
    const { cam, reach, t } = view
    for (const p of this.places) {
      const far = Math.hypot(p.stand.x - cam.x, -p.stand.y - cam.z, cam.y - 34)
      // Trains reach far beyond their stand, so stands with a long way count from further off.
      if (far > reach + (p.loop ? Math.min(p.loop.total * 0.5, 900) : 0)) continue
      this.fade = 1 - smoothstep(reach * 0.88, reach, far)
      const v = p.visits.find((q) => t < q.leaves + 240) ?? p.visits[p.visits.length - 1] ?? null
      if (p.stand.size === 'ATR' || p.stand.size === '408' || p.stand.size === 'C208') this.feeder(p, v)
      else if (p.stand.size) this.freight(p, v, t)
      else if (p.stand.name.startsWith('B')) this.gate(p, v, t)
    }
  }

  /** Puts a vehicle down at a place given in metres right of and ahead of the middle of a parked aircraft. */
  private put(name: string, right: number, ahead: number, turn: number, up = 0): Posed {
    const s = Math.sin(pose.h)
    const c = Math.cos(pose.h)
    return this.drop(name, pose.e + c * right + s * ahead, pose.n - s * right + c * ahead, pose.h + turn, up)
  }

  private drop(name: string, e: number, n: number, heading: number, up = 0): Posed {
    const o = this.copy
    o.model = this.id[name]!
    o.x = e
    o.y = this.ground(e, n) + up
    o.z = -n
    o.ground = o.y - up
    o.heading = heading
    o.flaps = 0
    o.spoilers = 0
    o.scale = 1
    o.gear = 1
    o.fade = this.fade
    o.seed = 0
    return o
  }

  private show(o: Posed): void {
    const v = this.view
    const far = Math.hypot(o.x - v.cam.x, o.z - v.cam.z)
    if (this.fade < 0.02 || far > v.reach) return
    this.fleet.add(o)
    const size = UNDER[this.names[o.model]!]
    if (size && far < 420) v.shades.add(o.x, o.ground!, o.z, o.heading, size[0] * (o.scale ?? 1), size[1] * (o.scale ?? 1), size[2], (0.5 + 0.2 * v.dark) * this.fade * (1 - smoothstep(300, 420, far)))
  }

  /** Front lamps, and the amber lamp that turns on the roof. */
  private lights(o: Posed, front: number, high: number, moving: boolean): void {
    const { cam, lamps, dark, steady } = this.view
    const d = Math.hypot(o.x - cam.x, o.z - cam.z)
    if (d > this.view.reach) return
    const fs = Math.sin(o.heading)
    const fc = -Math.cos(o.heading)
    spec.period = spec.duty = spec.phase = 0
    if (dark > 0.02 && moving) {
      const toward = ((cam.x - o.x) * fs + (cam.z - o.z) * fc) / Math.max(d, 1)
      spec.x = o.x + fs * front
      spec.y = o.y + 0.75
      spec.z = o.z + fc * front
      if (toward > 0) {
        spec.color = TINT.halogen
        spec.candela = 9000 * dark * toward ** 9 + 60 * toward
      } else {
        spec.x = o.x - fs * front
        spec.z = o.z - fc * front
        spec.color = TINT.red
        spec.candela = 12 * -toward
      }
      spec.size = 0.09
      lamps.add(spec)
    }
    spec.x = o.x
    spec.y = o.y + high
    spec.z = o.z
    spec.color = TINT.amber
    spec.size = 0.07
    spec.candela = steady ? 28 : 110
    if (!steady) {
      spec.period = 1
      spec.duty = 0.24
      spec.phase = hash01(Math.round(o.model), Math.round(front * 10)) + (o.seed ?? 0)
    }
    lamps.add(spec)
  }

  private freight(p: Place, v: Visit | null, t: number): void {
    const usual = USUAL[p.stand.size] ?? USUAL['767']!
    const plan = v ? planOf(v) : null
    const info: CraftInfo | null = v ? this.fleet.infos[Math.max(this.fleet.model((v.arrival ?? v.departure)!.type.model), 0)]! : null
    const s = Math.sin(p.stand.heading)
    const c = Math.cos(p.stand.heading)
    pose.e = p.stand.x
    pose.n = p.stand.y
    pose.h = p.stand.heading
    // Main wheels of this visit, measured ahead of the middle of the stand.
    const gear = v ? (v.rest[0] - p.stand.x) * s + (v.rest[1] - p.stand.y) * c : 0
    const sill = info?.sill
    const right = sill ? sill[0]! : usual[0]
    const ahead = sill ? gear - sill[2]! : usual[1]
    const high = sill ? sill[1]! : 4.6
    const close = plan ? during(plan.near, t, 48) : 0
    const nose = p.long / 2
    const present = v !== null && t > v.parked - 1 && t < v.leaves

    // The loader waits outside the wing's shadow and comes to the door.
    let platform = 0
    let bridge = 0
    if (plan && close > 0.999) {
      bridge = Math.max(0, high - BRIDGE_TOP)
      platform = this.shift(p, plan, t, ahead, high, right)
    } else if (close > 0) bridge = Math.max(0, high - BRIDGE_TOP) * smoothstep(0.6, 1, close)
    const o = this.put('loader', right - 0.12 - BRIDGE - 14 * (1 - close), lerp(usual[1], ahead, smoothstep(0, 0.4, close)), Math.PI / 2)
    o.flaps = platform / 5
    o.spoilers = bridge / 5
    this.show(o)
    if (close > 0) this.lights(o, 4.6, 4.1, false)

    // Stairs at the front door while the aircraft is there.
    const door = info?.door
    if (door) {
      const there = v ? smoothstep(v.parked + 70, v.parked + 115, t) * (1 - smoothstep(v.leaves - 420, v.leaves - 375, t)) : 0
      const size = door[1]! / 4.6
      const q = this.put('stairs', door[0]! - 0.1 - (4.75 * size + 11 * (1 - there)), gear - door[2]! + 3 * (1 - there), Math.PI / 2)
      q.scale = size
      this.show(q)
    }
    this.show(this.put('cart', 6.4, nose - 3.5, 0))
    if (p.seed > 0.35) {
      // Containers that wait for their turn.
      const row = 2 + Math.floor(p.seed * 4)
      for (let k = 0; k < row; k++) this.show(this.put(hash01(k, Math.floor(p.seed * 1e6)) < 0.7 ? 'full' : 'dolly', 16.5, nose - 20 + k * PITCH, 0))
    }
    if (p.seed < 0.55 && info) this.tanker(p, v!, t, nose, gear, info)
    if (v?.departure) this.tug(v, t, nose, gear, info, present)
  }

  /** At every second stand a tanker waits beside the nose, fills the right wing and backs out again. */
  private tanker(p: Place, v: Visit, t: number, nose: number, gear: number, info: CraftInfo): void {
    if (!v.departure || !info.sill) return
    const from = Math.max(v.parked + 400, v.leaves - 3300 + p.seed * 900)
    const until = Math.min(from + 1500, v.leaves - 700)
    if (until < from + 300) return
    const k = smoothstep(from - 38, from, t) * (1 - smoothstep(until, until + 38, t))
    curve(25, nose + 7, Math.PI, info.span * 0.62, gear + 13.5, Math.PI, 13, 13, k, G2)
    const o = this.put('tanker', G2.e, G2.n, G2.h)
    this.show(o)
    if (k > 0) this.lights(o, 4.4, 3.1, k < 1)
  }

  /** The tug waits beside the nose, pushes the aircraft out and comes back. */
  private tug(v: Visit, t: number, nose: number, gear: number, info: CraftInfo | null, present: boolean): void {
    // The nose wheel is about a quarter of the length behind the nose.
    const wheel = info?.door ? gear - info.door[2]! - 1.5 : nose - 6
    const rest: [number, number, number] = [9.2, nose - 9, 0]
    const hooked: [number, number, number] = [0, wheel + 4.9, Math.PI]
    if (t < v.leaves) {
      const k = present ? smoothstep(v.leaves - 400, v.leaves - 350, t) : 0
      this.arc(rest, hooked, k, 9, 7)
    } else {
      const push = v.out[0]
      if (!push?.back) return
      const end = push.t[push.t.length - 1]!
      onWay(push, along(push, t), G)
      const s = Math.sin(G.heading)
      const c = Math.cos(G.heading)
      const lead = wheel - gear + 4.9
      const home = { e: pose.e, n: pose.n, h: pose.h }
      const back = smoothstep(end + 18, end + 30, t) * 9
      const o = this.drop('tug', G.x + s * (lead + back), G.y + c * (lead + back), G.heading + Math.PI)
      const k = clamp((t - end - 32) / 38)
      if (k > 0) {
        // Round the nose of the aircraft and home.
        const hs = Math.sin(home.h)
        const hc = Math.cos(home.h)
        const x1 = home.e + hc * rest[0] + hs * rest[1]
        const y1 = home.n - hs * rest[0] + hc * rest[1]
        curve(o.x, -o.z, o.heading, x1, y1, home.h, 16, 22, k * k * (3 - 2 * k), pose)
        const q = this.drop('tug', pose.e, pose.n, pose.h)
        pose.e = home.e
        pose.n = home.n
        pose.h = home.h
        this.show(q)
        this.lights(q, 3.9, 2.5, k < 1)
        return
      }
      this.show(o)
      this.lights(o, 3.9, 2.5, true)
    }
  }

  private arc(a: readonly [number, number, number], b: readonly [number, number, number], k: number, la: number, lb: number): void {
    curve(a[0], a[1], a[2], b[0], b[1], b[2], la, lb, k, G2)
    const o = this.put('tug', G2.e, G2.n, G2.h)
    this.show(o)
    if (k > 0) this.lights(o, 3.9, 2.5, k < 1)
  }

  /** The trains of one stand and the container that is on its way between aircraft and dolly. Returns the height of the platform. */
  private shift(p: Place, plan: Plan, t: number, ahead: number, high: number, right: number): number {
    const up = Math.max(0, high - PLATFORM_TOP)
    const line = LINE[p.stand.size] ?? 14.1
    let platform = 0
    for (const w of plan.works) {
      const into = t - w.from
      if (p.loop) this.trains(p.loop, w, into, ahead)
      if (into < -75 || into > w.trains * w.cycle + 20) continue
      const q = w.cycle / TRAIN
      const j = Math.floor(into / q)
      const u = into / q - j
      const middle = right - 0.12 - BRIDGE - 1.4
      const has = (k: number) => k >= 0 && k < w.cans
      // One container takes a quarter of the time of a train: over the bridge, down, across and round on its dolly.
      if (!w.load) {
        // Seen from the moment its dolly arrives, a container leaves the aircraft a little earlier.
        const next = u > 0.7 && has(j + 1)
        const rise = !has(j + 1) ? 0 : into < 0 ? smoothstep(-75, -48, into) : smoothstep(0.42, 0.66, u)
        platform = up * (rise + (has(j) ? 1 - smoothstep(0, 0.17, u) : 0))
        if (next) this.can(lerp(right + 2.4, middle, smoothstep(0.7, 0.96, u)), ahead, up + PLATFORM_TOP, 0)
        else if (has(j) && u < 0.46) this.can(lerp(middle, -line, smoothstep(0.18, 0.38, u)), ahead, lerp(platform + PLATFORM_TOP, DECK, smoothstep(0.24, 0.34, u)), smoothstep(0.38, 0.46, u))
      } else {
        platform = has(j) ? up * smoothstep(0.36, 0.56, u) * (1 - smoothstep(0.84, 1, u)) : 0
        if (has(j) && u > 0.02 && u < 0.82)
          this.can(lerp(lerp(-line, middle, smoothstep(0.14, 0.34, u)), right + 2.4, smoothstep(0.58, 0.8, u)), ahead, lerp(DECK, platform + PLATFORM_TOP, smoothstep(0.18, 0.28, u)), 1 - smoothstep(0.02, 0.12, u))
      }
    }
    return platform
  }

  private can(right: number, ahead: number, up: number, turned: number): void {
    this.show(this.put('can', right, ahead, (Math.PI / 2) * (1 - turned), up))
  }

  private trains(loop: Loop, w: Work, into: number, ahead: number): void {
    const axis = loop.middle + ahead
    const v = loop.speed
    const inward = axis / v + v / 0.8
    const outward = (loop.total - axis) / v + v / 0.8
    const q = w.cycle / TRAIN
    for (let k = Math.max(0, Math.floor((into - outward) / w.cycle) - 1); k <= Math.min(w.trains - 1, Math.ceil((into + inward) / w.cycle)); k++) {
      const since = into - k * w.cycle
      const u = axis + advance(since, w.cycle, v)
      for (let j = -1; j < TRAIN; j++) {
        const s = u - (j < 0 ? -LEAD : j * PITCH)
        if (s < DOOR || s > loop.total - DOOR) continue
        let name = 'tractor'
        if (j >= 0) {
          const can = k * TRAIN + j < w.cans
          // The container is drawn on its own while it moves.
          name = can && (w.load ? since < (j + 0.02) * q : since > (j + 0.46) * q) ? 'full' : 'dolly'
        }
        loop.at(s, axis, G2)
        const o = this.drop(name, G2.e, G2.n, G2.h)
        this.show(o)
        if (j < 0) {
          o.seed = hash01(k, Math.floor(loop.middle))
          this.lights(o, 1.5, 2.2, true)
        }
      }
    }
  }

  private feeder(p: Place, v: Visit | null): void {
    const at = v ? v.rest : null
    pose.e = at ? at[0] : p.stand.x
    pose.n = at ? at[1] : p.stand.y
    pose.h = p.stand.heading
    this.show(this.put('van', -7.5, -3, Math.PI))
    if (p.seed > 0.4) this.show(this.put('cart', 5.5, 8, 0))
  }

  /** Passenger gates: a belt at the hold, a train of bag carts, a power cart and the tug. */
  private gate(p: Place, v: Visit | null, t: number): void {
    pose.e = p.stand.x
    pose.n = p.stand.y
    pose.h = p.stand.heading
    const s = Math.sin(pose.h)
    const c = Math.cos(pose.h)
    const f = v ? (v.arrival ?? v.departure)! : null
    const info = f ? this.fleet.infos[Math.max(this.fleet.model(f.type.model), 0)]! : null
    const gear = v ? (v.rest[0] - p.stand.x) * s + (v.rest[1] - p.stand.y) * c : 0
    const wide = info?.root ?? 1.8
    const busy: [number, number][] = v ? [[v.parked + 150, v.parked + 1300], ...(v.leaves - v.parked > 3400 ? [[v.leaves - 2100, v.leaves - 460] as [number, number]] : [])] : []
    const k = during(busy, t, 40)
    const at = gear + 7
    const o = this.put('belt', wide - 0.1 + 3.9 + 7 * (1 - k), at + 4 * (1 - k), -Math.PI / 2)
    this.show(o)
    if (k > 0) this.lights(o, 3, 1.1, false)
    for (let j = 0; j < 3; j++) this.show(this.put('bags', wide + 9.4, at - 3 - j * 3.95, 0))
    this.show(this.put('tractor', wide + 9.4, at + 1.1, 0))
    this.show(this.put('cart', 4.6, 15.5, 0))
    if (v?.departure) this.tug(v, t, 18, gear, info, t > v.parked && t < v.leaves)
  }
}

const G2: Pose = { e: 0, n: 0, h: 0 }

/** A smooth way from one place and direction to another; `k` runs from 0 to 1. Works in any flat frame with north ahead. */
function curve(x0: number, y0: number, h0: number, x1: number, y1: number, h1: number, reach0: number, reach1: number, k: number, out: Pose): void {
  const ax = x0 + Math.sin(h0) * reach0
  const ay = y0 + Math.cos(h0) * reach0
  const bx = x1 - Math.sin(h1) * reach1
  const by = y1 - Math.cos(h1) * reach1
  const u = 1 - k
  out.e = u * u * u * x0 + 3 * u * u * k * ax + 3 * u * k * k * bx + k * k * k * x1
  out.n = u * u * u * y0 + 3 * u * u * k * ay + 3 * u * k * k * by + k * k * k * y1
  const dx = u * u * (ax - x0) + 2 * u * k * (bx - ax) + k * k * (x1 - bx)
  const dy = u * u * (ay - y0) + 2 * u * k * (by - ay) + k * k * (y1 - by)
  out.h = (Math.atan2(dx, dy) + TAU) % TAU
}
