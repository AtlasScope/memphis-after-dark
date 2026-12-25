/** Everybody on foot: in the streets, on benches and dance floors, on bicycles, with dogs. */
import { Vector3 } from 'three'
import type { PeopleAsk, PeopleSays, Wish } from '../workers/people.worker'
import type { Context, Frame, System } from './World'
import type { Tier } from '../render/quality'
import { Bodies } from './people/Bodies'
import { Stage } from './people/Stage'
import { WINDOW } from '../workers/people.window'

const ROOM: Record<Tier, { people: number; list: number; triangles: number }> = {
  low: { people: 1536, list: 4096, triangles: 58000 },
  medium: { people: 3072, list: 8192, triangles: 240000 },
  high: { people: 6144, list: 16384, triangles: 640000 },
  ultra: { people: 8192, list: 24576, triangles: 900000 },
}

export class People implements System {
  readonly name = 'people'
  private ctx!: Context
  private worker: Worker | null = null
  private bodies: Bodies | null = null
  private stage: Stage | null = null
  private got = 0
  private stamp = 0
  private wanted = ''
  private there = false
  private readonly ahead = new Vector3()
  private readonly planes = new Float64Array(16)

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    if (!/people/.test(location.search)) return // TEMPORARY while this is being written
    this.worker = new Worker(new URL('../workers/people.worker.ts', import.meta.url), { type: 'module' })
    this.worker.onmessage = (e: MessageEvent<PeopleSays>) => this.hear(e.data)
    this.worker.onerror = (e) => console.error('The worker of the people stopped', e.message)
    this.ask({ kind: 'start', base: new URL(ctx.loader.base, location.href).href })
  }

  private ask(m: PeopleAsk): void {
    this.worker?.postMessage(m)
  }

  private hear(m: PeopleSays): void {
    if (m.kind === 'figures') {
      const { quality, engine } = this.ctx
      const room = ROOM[quality.tier]
      this.bodies = new Bodies(m.data, { ...room, detail: quality.detail, highShadows: quality.highShadows })
      this.stage = new Stage(this.bodies, m.data.clips)
      engine.scene.add(this.bodies.group)
    } else if (m.kind === 'window') {
      this.got++
      if (m.stamp === this.stamp) this.stage?.put(m.window)
    } else console.error('No people:', m.why)
  }

  update(frame: Frame): void {
    const { bodies, stage } = this
    if (!bodies || !stage) return
    const t = frame.ms / 1000
    const index = Math.floor(t / WINDOW)
    const list: Wish[] = []
    for (const i of [index, index + 1]) if (!stage.has(i)) list.push({ index: i })
    const wanted = `${this.stamp}:${list.map((w) => w.index).join()}`
    if (wanted !== this.wanted) {
      this.wanted = wanted
      this.ask({ kind: 'want', stamp: this.stamp, windows: list, got: this.got })
    }
    stage.tidy(index, 3)
    const { camera } = frame
    camera.updateMatrixWorld()
    camera.getWorldDirection(this.ahead)
    bodies.sides(camera, this.planes)
    this.there = stage.draw({ t, beats: (t * 100) / 60, x: camera.position.x, y: camera.position.y, z: camera.position.z, scale: 1 / Math.max(frame.pixel, 1e-6), ahead: this.ahead.toArray(), planes: this.planes, level: 1 })
    bodies.ready()
  }

  beforePass(_camera: unknown, pass: 'main' | 'reflection'): void {
    this.bodies?.turn(pass)
  }

  settled(): boolean {
    return this.there || !this.worker
  }
}
