/**
 * The city: a list of systems that share one clock. Each system draws a moment in time as a pure
 * function of `Frame.ms`, so turning the clock back shows exactly the same scene again.
 */
import type { PerspectiveCamera, Ray, Vector3 } from 'three'
import type { City } from '../city/City'
import type { Basis, ChannelId } from '../city/types'
import type { Engine } from '../render/Engine'
import type { Quality } from '../render/quality'
import type { LightState } from '../render/Lighting'
import type { WorkerPool } from '../workers/pool'
import type { Loader } from './loader'

export interface Frame {
  /** Scene time, epoch milliseconds. */
  ms: number
  /** Real seconds since the previous frame; for camera easing and fades only, never for simulation. */
  dt: number
  /** Scene seconds that pass per real second. */
  rate: number
  light: LightState
  camera: PerspectiveCamera
  /** Radians covered by one pixel. */
  pixel: number
  /** True while rendering a still: load everything, skip fades. */
  still: boolean
}

export interface Context {
  engine: Engine
  loader: Loader
  pool: WorkerPool
  quality: Quality
  city: City
  /** The world itself, for a system that reads another one. Set by the world. */
  world?: World
}

/** Something that moves and can be ridden along with. */
export interface Followable {
  /** Stable for as long as the thing exists, so a link can name it. */
  id: string
  channel: ChannelId
  title: string
  detail: string
  basis: Basis
  /** Overall length in metres, which sets how far back the camera sits. */
  length: number
  /** World position, heading in radians clockwise from north and speed in m/s, or null when it is not there. */
  pose(ms: number): { x: number; y: number; z: number; heading: number; speed: number } | null
  /**
   * Only for things in the sky, too far away to ride with: where they stand seen from a point in the city, radians clockwise
   * from north and above the horizon. The camera then keeps its place and turns with them.
   */
  gaze?(ms: number, from: Readonly<{ east: number; north: number; up: number }>): { yaw: number; pitch: number } | null
  /** Only for things one can sit in: where the eyes of a passenger are in the scene, and which way is ahead. */
  inside?(ms: number): { x: number; y: number; z: number; heading: number } | null
}

/** What lies under the pointer. */
export interface Pick {
  title: string
  detail: string
  basis?: Basis
  channel?: ChannelId
  at: Vector3
  distance: number
  follow?: Followable
}

export interface System {
  readonly name: string
  load?(ctx: Context): Promise<void>
  update?(frame: Frame): void
  /** Called before the reflection pass and again before the main pass. */
  beforePass?(camera: PerspectiveCamera, pass: 'main' | 'reflection', pixel: number): void
  /** The nearest thing along a ray (world space), or null. `pixel` is radians per pixel, for a forgiving touch. */
  pick?(ray: Ray, pixel: number): Pick | null
  /** Things worth following at the current moment. */
  followables?(ms: number): Followable[]
  /** False while data needed by the current view is still on its way. */
  settled?(): boolean
}

export class World {
  readonly systems: System[] = []
  /** Milliseconds each system spent in its last update. */
  readonly cost: Record<string, number> = {}

  constructor(readonly ctx: Context) {
    ctx.world = this
  }

  add<T extends System>(system: T): T {
    this.systems.push(system)
    return system
  }

  get<T extends System>(name: string): T | undefined {
    return this.systems.find((s) => s.name === name) as T | undefined
  }

  /** Loads every system; one that fails is reported and left out rather than stopping the city. */
  async load(progress?: (done: number, total: number) => void): Promise<void> {
    let done = 0
    const failed: System[] = []
    await Promise.all(
      this.systems.map(async (s) => {
        try {
          await s.load?.(this.ctx)
        } catch (e) {
          console.error(`${s.name} did not load`, e)
          failed.push(s)
        }
        progress?.(++done, this.systems.length)
      }),
    )
    for (const s of failed) this.systems.splice(this.systems.indexOf(s), 1)
  }

  private failures = new Map<System, number>()

  /** A system that throws is reported and skipped for this frame, and for good after a while. The others carry on. */
  private guarded(s: System, work: () => void): void {
    const failed = this.failures.get(s) ?? 0
    if (failed > 30) return
    try {
      work()
    } catch (e) {
      if (!failed) console.error(`${s.name} failed`, e)
      this.failures.set(s, failed + 1)
    }
  }

  update(frame: Frame): void {
    for (const s of this.systems) {
      if (!s.update) continue
      const t = performance.now()
      this.guarded(s, () => s.update!(frame))
      this.cost[s.name] = performance.now() - t
    }
  }

  beforePass(camera: PerspectiveCamera, pass: 'main' | 'reflection', pixel: number): void {
    for (const s of this.systems) if (s.beforePass) this.guarded(s, () => s.beforePass!(camera, pass, pixel))
  }

  private silent = new Set<System>()

  /** Asks every system. One that fails is reported once and has no say; the others still answer. */
  private ask<T>(question: (s: System) => T | null | undefined): T[] {
    const answers: T[] = []
    for (const s of this.systems) {
      try {
        const a = question(s)
        if (a) answers.push(a)
      } catch (e) {
        if (!this.silent.has(s)) console.error(`${s.name} has no answer`, e)
        this.silent.add(s)
      }
    }
    return answers
  }

  pick(ray: Ray, pixel: number): Pick | null {
    let best: Pick | null = null
    for (const p of this.ask((s) => s.pick?.(ray, pixel))) if (!best || p.distance < best.distance) best = p
    return best
  }

  followables(ms: number): Followable[] {
    return this.ask((s) => s.followables?.(ms)).flat()
  }

  settled(): boolean {
    return this.ctx.loader.pending === 0 && this.ctx.pool.pending === 0 && this.systems.every((s) => s.settled?.() ?? true)
  }
}
