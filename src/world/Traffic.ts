/** Everything on rubber tyres: the streets downtown car by car, the wide city as moving light, parked cars, buses. */
import { Vector3, type Ray } from 'three'
import { DEFAULT_LEVERS, type Levers } from '../city/levers'
import { arena, roadChannel, roadZone } from '../city/road'
import { WINDOW } from '../workers/traffic.core'
import type { TrafficAsk, TrafficSays, Wish } from '../workers/traffic.worker'
import type { WideOptions } from '../workers/traffic.wide'
import type { Setting } from '../workers/traffic.windows'
import type { Course } from '../workers/traffic.streets'
import type { VehicleData } from '../workers/traffic.decode'
import type { BusLines } from '../workers/traffic.buses'
import { Bodies } from './traffic/Bodies'
import { Buses } from './traffic/Buses'
import { Core, type Scene } from './traffic/Core'
import { Floor, Lamps } from './traffic/Lamps'
import { Parked, type ParkedDrawing } from './traffic/Parked'
import { Pointer } from './traffic/Pointer'
import { Ribbons } from './traffic/Ribbons'
import { Tones } from './traffic/tones'
import { Wide, type WideDrawing } from './traffic/Wide'
import type { Context, Followable, Frame, Pick, System } from './World'
import type { Tier } from '../render/quality'

/** Cars that stand, by what a machine can draw. */
const PARKED: Record<Tier, ParkedDrawing & { lots: boolean }> = {
  low: { near: 130, boxes: 280, roofs: 1100, lots: false },
  medium: { near: 200, boxes: 700, roofs: 2600, lots: true },
  high: { near: 280, boxes: 1300, roofs: 5200, lots: true },
  ultra: { near: 380, boxes: 1900, roofs: 8000, lots: true },
}

/** River stage in feet at which Riverside Drive goes under at the foot of Beale Street. */
const RIVERSIDE_FLOODS = 46

/** How much of the wide city each machine can draw: streets up to a class of `STREETS`, and the share of all vehicles. */
const WIDE: Record<Tier, WideOptions & Omit<WideDrawing, 'more'>> = {
  low: { classes: 7, keep: 0.4, near: 300, boxes: 2200, lamps: 14000 },
  medium: { classes: 9, keep: 0.75, near: 500, boxes: 4000, lamps: 20000 },
  high: { classes: 9, keep: 1, near: 700, boxes: 6000, lamps: 27000 },
  ultra: { classes: 9, keep: 1, near: 900, boxes: 8000, lamps: 34000 },
}

/** Metres that the lines of light may miss their lanes, downtown and outside. */
const LINES: Record<Tier, readonly [number, number]> = { low: [2, 5], medium: [0.5, 1.2], high: [0.25, 0.6], ultra: [0.25, 0.6] }
/** Seconds of the scene in one of the visitor's from which on nobody can be followed any more. */
const FAST = 240

export class Traffic implements System {
  readonly name = 'traffic'
  private worker: Worker | null = null
  private ctx!: Context
  private bodies: Bodies | null = null
  private lamps: Lamps | null = null
  private floor: Floor | null = null
  private core: Core | null = null
  private wide: Wide | null = null
  private parked: Parked | null = null
  private buses: Buses | null = null
  private ribbons: Ribbons | null = null
  /** Share of the light that comes from the lines, downtown and outside, and how long the worker was too late. */
  private readonly lines = { near: 1, far: 1 }
  private late = 0
  private pointer: Pointer | null = null
  private streets: { names: readonly string[]; name: Int32Array } = { names: [], name: new Int32Array(0) }
  private ms = 0
  private tones: Tones | null = null
  private failed = false
  /** The present setting, and how often it has changed. */
  private setting: Setting = { levers: DEFAULT_LEVERS, flooded: false }
  private text = ''
  private stamp = 0
  private wanted = ''
  private got = 0
  private shown = -1
  private last = 0
  private there = false
  private readonly scene: Scene = { t: 0, open: 0, camera: new Vector3(), edges: new Float64Array(8), sun: 0, gloom: false }

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    ctx.city.add(roadChannel(ctx.city))
    this.worker = new Worker(new URL('../workers/traffic.worker.ts', import.meta.url), { type: 'module' })
    this.worker.onmessage = (e: MessageEvent<TrafficSays>) => this.hear(e.data)
    this.worker.onerror = (e) => {
      this.failed = true
      console.error('The traffic worker stopped', e.message)
    }
    const { classes, keep } = WIDE[ctx.quality.tier]
    this.ask({ kind: 'start', base: new URL(ctx.loader.base, location.href).href, wide: { classes, keep }, lots: PARKED[ctx.quality.tier].lots, lines: LINES[ctx.quality.tier] })
  }

  private ask(m: TrafficAsk): void {
    this.worker?.postMessage(m)
  }

  private hear(m: TrafficSays): void {
    if (m.kind === 'vehicles') this.dress(m.data)
    else if (m.kind === 'course') this.lay(m.course, m.names, m.name)
    else if (m.kind === 'buses') this.serve(m.buses)
    else if (m.kind === 'window') {
      this.got++
      if (m.stamp === this.stamp) this.core?.put(m.index, m.window)
    } else if (m.kind === 'wide') {
      this.got++
      if (m.stamp === this.stamp) this.wide?.put(m.window)
    } else if (m.kind === 'strands') {
      const o = WIDE[this.ctx.quality.tier]
      this.wide = new Wide(m.strands, this.bodies!, this.tones!, { ...o, more: 1 / o.keep })
      this.ctx.engine.scene.add(this.wide.group)
    } else if (m.kind === 'ribbons') {
      this.ribbons = new Ribbons(m.ribbons)
      this.ctx.engine.scene.add(this.ribbons.mesh)
    } else if (m.kind === 'stalls') {
      this.parked = new Parked(m.stalls, this.bodies!, this.tones!, PARKED[this.ctx.quality.tier], () => this.ctx.engine.ground)
      this.ctx.engine.scene.add(this.parked.group)
    } else {
      this.failed = true
      console.error('No traffic:', m.why)
    }
  }

  private dress(data: VehicleData): void {
    const { quality, engine } = this.ctx
    const small = quality.tier === 'low'
    const bodies = new Bodies(data, {
      moving: small ? 2048 : 6144,
      still: small ? 2048 : 8192,
      list: small ? 8192 : 32768,
      highShadows: quality.highShadows,
      detail: quality.detail,
      triangles: small ? 120000 : quality.tier === 'medium' ? 320000 : 900000,
    })
    this.lamps = new Lamps(bodies)
    this.floor = new Floor(bodies, small ? 512 : 2048, small ? 34 : 55)
    bodies.floor = this.floor
    this.bodies = bodies
    this.tones = new Tones(data.models.length)
    engine.scene.add(bodies.group, this.lamps.mesh, this.floor.mesh)
  }

  private lay(course: Course, names: readonly string[], name: Int32Array): void {
    this.core = new Core(course, this.bodies!)
    this.streets = { names, name }
  }

  private serve(lines: BusLines): void {
    const buses = new Buses(lines, this.bodies!.models)
    this.buses = buses
    this.bodies!.signs.value = buses.signs
    this.core!.sign = (id, t) => buses.sign(Math.floor((id % 16384) / 4), t)
  }

  /** Everybody the pointer may ask about, with what has arrived so far. */
  private who(): Pointer | null {
    const { bodies, core, wide, parked, buses } = this
    if (!bodies || !core) return null
    if (this.pointer && this.pointer.k.wide === wide && this.pointer.k.parked === parked && this.pointer.k.buses === buses) return this.pointer
    return (this.pointer = new Pointer({ bodies, core, wide, parked, buses, ...this.streets }))
  }

  /** Whether a crowd is on its way to the arena or back. */
  private game(ms: number): boolean {
    const { coming, leaving } = arena(ms, this.setting.levers)
    return coming + leaving > 100
  }

  pick(ray: Ray, pixel: number): Pick | null {
    return this.who()?.pick(ray, pixel, this.ms, this.game(this.ms)) ?? null
  }

  followables(ms: number): Followable[] {
    return this.who()?.some(ms, this.game(ms)) ?? []
  }

  /** Only what the traffic feels: the wind and the colour of the sky do not make a new timetable. */
  private feel(ms: number): void {
    const { city } = this.ctx
    const { weather, i40, i55, outage, event } = city.levers
    const levers: Levers = { ...DEFAULT_LEVERS, weather: weather === 'fair' || weather === 'overcast' ? 'clear' : weather, i40, i55, outage, event }
    const setting = { levers, flooded: city.stageFt(ms) >= RIVERSIDE_FLOODS }
    const text = JSON.stringify(setting)
    if (text === this.text) return
    this.text = text
    this.setting = setting
    this.stamp++
    this.core?.clear()
    this.wide?.clear()
    this.wanted = ''
  }

  update(frame: Frame): void {
    const { bodies, core, lamps, wide } = this
    this.ms = frame.ms
    this.feel(frame.ms)
    const t = frame.ms / 1000
    const index = Math.floor(t / WINDOW)
    if (!bodies || !core || !lamps) return
    // The windows at hand, then those that time is running towards. A clock in a great hurry needs none
    const ahead = t < this.last ? -1 : 1
    this.last = t
    const speed = frame.still ? 0 : Math.abs(frame.rate)
    const list: Wish[] = []
    if (speed < FAST) {
      for (let k = 0; k < (speed > 50 ? 3 : 2); k++) {
        const i = index + k * ahead
        if (!core.has(i)) list.push({ what: 'core', index: i })
        if (!wide?.has(i)) list.push({ what: 'wide', index: i })
      }
    }
    const wanted = `${this.stamp}:${list.map((w) => w.what + w.index).join()}`
    if (wanted !== this.wanted) {
      this.wanted = wanted
      this.ask({ kind: 'want', stamp: this.stamp, setting: this.setting, windows: list, got: this.got })
    }
    this.blend(frame, speed, core.has(index), wide?.has(index) ?? false)
    if (index !== this.shown) {
      this.shown = index
      core.tidy(index, 3)
      wide?.tidy(index, 3)
    }

    const s = this.scene
    const { camera } = frame
    camera.updateMatrixWorld()
    s.t = t
    s.open = frame.still ? 0 : Math.min(Math.abs(frame.rate) * Math.min(frame.dt, 0.1), 30)
    s.camera = camera.position
    s.sun = frame.light.sun.altitude
    const { weather } = this.ctx.city.levers
    s.gloom = weather === 'rain' || weather === 'storm' || weather === 'fog' || weather === 'snow'
    edges(camera.projectionMatrix.elements, camera.matrixWorldInverse.elements, s.edges)

    bodies.n = 0
    const near = core.draw(s)
    this.buses?.draw(s, core, bodies)
    const far = wide?.draw(s) ?? false
    this.ribbons?.draw(s, this.setting.levers)
    this.parked?.draw(s, frame.ms, roadZone(frame.ms), this.setting.levers, frame.still ? 0 : frame.rate)
    this.there = near && far && this.parked !== null
    wide?.warm(this.ctx.engine.renderer)
    bodies.ready()
    lamps.update(s.open > 0.05)
  }

  /** From vehicles to lines of light and back. */
  private blend(frame: Frame, speed: number, near: boolean, far: boolean): void {
    const { lines, core, wide, ribbons, buses } = this
    // A worker that comes too late once will do so again: better a steady line than vehicles that come and go
    this.late = speed > 20 && !(near && far) ? 3 : frame.still ? 0 : Math.max(0, this.late - frame.dt)
    const all = speed >= FAST || (this.late > 0 && speed > 20)
    for (const [k, here] of [
      ['near', near],
      ['far', far],
    ] as const) {
      const to = all || !here ? 1 : 0
      const step = frame.still ? 1 : frame.dt * (here ? 2 : 5)
      lines[k] += Math.min(step, Math.max(-step, to - lines[k]))
    }
    core!.level = 1 - lines.near
    if (wide) wide.level = 1 - lines.far
    if (buses) buses.level = 1 - lines.far
    ribbons?.level.set(lines.near, lines.far)
  }

  beforePass(_camera: unknown, pass: 'main' | 'reflection'): void {
    this.bodies?.turn(pass)
  }

  settled(): boolean {
    return this.failed || this.there
  }
}

/** Left and right edge of a picture as planes, normals inwards. */
function edges(p: readonly number[], v: readonly number[], out: Float64Array): void {
  const m = (r: number, c: number): number => p[r]! * v[c * 4]! + p[4 + r]! * v[c * 4 + 1]! + p[8 + r]! * v[c * 4 + 2]! + p[12 + r]! * v[c * 4 + 3]!
  for (let k = 0; k < 2; k++) {
    const s = k ? -1 : 1
    const q = [m(3, 0) + s * m(0, 0), m(3, 1) + s * m(0, 1), m(3, 2) + s * m(0, 2), m(3, 3) + s * m(0, 3)]
    const l = Math.hypot(q[0]!, q[1]!, q[2]!)
    for (let i = 0; i < 4; i++) out[k * 4 + i] = q[i]! / l
  }
}
