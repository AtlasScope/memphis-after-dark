/**
 * Everybody on foot: in the streets, on benches and dance floors, on bicycles, with dogs. A worker says for every half
 * minute and every part of the city where people are; this draws them. Whoever turns the clock back sees the same people
 * at the same place again.
 */
import { Vector2, Vector3, type Ray } from 'three'
import type { Mood, PeopleAsk, PeopleSays, Vein, Wish } from '../workers/people.worker'
import { AREA_IDS, AREAS, people, rhythmChannel, type AreaId } from '../city/people'
import { DEFAULT_LEVERS } from '../city/levers'
import { clamp, smoothstep } from '../core/math'
import { G } from '../render/globals'
import { PathField } from '../render/Paths'
import type { Tier } from '../render/quality'
import type { Context, Followable, Frame, Pick, System } from './World'
import type { Ground } from './ground'
import { Bodies, TEXELS, VANISH } from './people/Bodies'
import { Stage, type Someone } from './people/Stage'
import { detail, title } from './people/words'
import { WINDOW } from '../workers/people.window'

/** Room for people in one picture and for entries of a list, triangles, and people in one part of the city. */
const ROOM: Record<Tier, { people: number; list: number; triangles: number; most: number }> = {
  low: { people: 1536, list: 4096, triangles: 58000, most: 1100 },
  medium: { people: 3072, list: 8192, triangles: 240000, most: 2200 },
  high: { people: 6144, list: 16384, triangles: 640000, most: 4500 },
  ultra: { people: 8192, list: 24576, triangles: 900000, most: 6000 },
}
/** Speeds of the clock between which people fade: when a minute passes in a second nobody can be seen to walk. */
const BLUR = [18, 50] as const
const FOOT = 0.3048
/** Eyes of somebody who walks along. */
const EYE = 1.5

export class People implements System {
  readonly name = 'people'
  private ctx!: Context
  private worker: Worker | null = null
  private bodies: Bodies | null = null
  private stage: Stage | null = null
  private glow: PathField | null = null
  private veins: Vein[] = []
  /** What the glow was made for: number of people in every part. */
  private lit = ''
  private mood: Mood = { levers: DEFAULT_LEVERS, river: 3 }
  private text = ''
  private stamp = 0
  private wanted = ''
  private there = false
  private got = 0
  private failed = false
  private last = 0
  private ms = 0
  private order: AreaId[] = []
  private readonly ahead = new Vector3()
  private readonly planes = new Float64Array(16)
  private readonly size = new Vector2()

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    ctx.city.add(rhythmChannel(ctx.city))
  }

  /** The figures are asked for after what the city cannot be seen without. */
  private start(): void {
    const { loader, quality } = this.ctx
    this.worker = new Worker(new URL('../workers/people.worker.ts', import.meta.url), { type: 'module' })
    this.worker.onmessage = (e: MessageEvent<PeopleSays>) => this.hear(e.data)
    this.worker.onerror = (e) => {
      this.failed = true
      console.error('The worker of the people stopped', e.message)
    }
    this.ask({ kind: 'start', base: new URL(loader.base, location.href).href, most: ROOM[quality.tier].most })
  }

  private ask(m: PeopleAsk): void {
    this.worker?.postMessage(m)
  }

  private hear(m: PeopleSays): void {
    if (m.kind === 'figures') {
      const { quality, engine } = this.ctx
      this.bodies = new Bodies(m.data, { ...ROOM[quality.tier], detail: quality.detail, highShadows: quality.highShadows })
      this.stage = new Stage(this.bodies, m.data.clips)
      engine.scene.add(this.bodies.group)
    } else if (m.kind === 'veins') {
      this.veins = m.veins
      this.glow = new PathField({ channel: 'rhythm', color: '#E05C8A', width: 2, span: 46, speed: 1.3, steady: 0.35, even: true }).addTo(this.ctx.engine.scene)
    } else if (m.kind === 'window') {
      this.got++
      if (m.stamp === this.stamp) this.stage?.put(m.window)
    } else {
      this.failed = true
      console.error('No people:', m.why)
    }
  }

  /** Only what people feel: a bridge that is closed to cars does not send anybody home. */
  private feel(ms: number): boolean {
    const { city } = this.ctx
    const { weather, windSpeed, outage, event } = city.levers
    const levers = { ...DEFAULT_LEVERS, weather, windSpeed: Math.round(windSpeed / 2) * 2, outage: Math.round(outage * 10) / 10, event }
    const mood = { levers, river: Math.round(city.stageFt(ms) * FOOT * 4) / 4 }
    const text = JSON.stringify(mood)
    if (text === this.text) return false
    this.text = text
    this.mood = mood
    this.stamp++
    this.stage?.clear()
    return true
  }

  /** The parts of the city in which somebody could be seen from here, the nearest first. */
  private reach(camera: Vector3, scale: number): AreaId[] {
    const most = (scale / VANISH[0]) * 1.1
    const found: [AreaId, number][] = []
    for (const id of AREA_IDS) {
      const a = AREAS[id]
      const d = Math.hypot(Math.max(0, Math.hypot(a.east - camera.x, a.north + camera.z) - a.radius), Math.max(0, camera.y - 25))
      // A part once drawn stays a little longer than it takes to come, so that nothing goes back and forth at the rim
      if (d < most * (this.order.includes(id) ? 1.1 : 1)) found.push([id, d])
    }
    return found.sort((p, q) => p[1] - q[1]).map((p) => p[0])
  }

  update(frame: Frame): void {
    if (!this.worker) this.start()
    this.ms = frame.ms
    const { bodies, stage } = this
    if (!bodies || !stage) return
    const t = frame.ms / 1000
    const index = Math.floor(t / WINDOW)
    const speed = frame.still ? 0 : Math.abs(frame.rate)
    const { camera } = frame
    const scale = 1 / Math.max(frame.pixel, 1e-6)
    camera.updateMatrixWorld()
    this.feel(frame.ms)
    this.order = this.reach(camera.position, scale)

    // The windows at hand, then those that time is running towards. A clock in a hurry needs none
    const back = t < this.last
    const jumped = Math.abs(t - this.last) > 2 + 3 * speed * Math.min(frame.dt, 0.25)
    const list: Wish[] = []
    if (speed < BLUR[1]) for (const i of [index, index + (back && !jumped ? -1 : 1)]) for (const area of this.order) if (!stage.has(area, i)) list.push({ area, index: i })
    const wanted = `${this.stamp}:${list.map((w) => w.area + w.index).join()}`
    if (wanted !== this.wanted) {
      this.wanted = wanted
      this.ask({ kind: 'want', stamp: this.stamp, mood: this.mood, windows: list, got: this.got })
    }
    stage.tidy(index, 2, this.order)
    stage.ground ??= this.ground()

    camera.getWorldDirection(this.ahead)
    bodies.sides(camera, this.planes)
    const { x, y, z } = camera.position
    this.there = stage.draw({ t, beats: (t * 100) / 60, x, y, z, scale, ahead: [this.ahead.x, this.ahead.y, this.ahead.z], planes: this.planes, level: 1 - smoothstep(BLUR[0], BLUR[1], speed), dt: frame.still ? Infinity : frame.dt, jumped: jumped && !frame.still })
    this.last = t
    bodies.ready()
    this.shine(frame)
  }

  private ground(): ((e: number, n: number) => number) | null {
    const terrain = this.ctx.world?.get<Ground>('ground')?.terrain
    return terrain ? (e, n) => terrain.heightAt(e, n) : null
  }

  /** The sidewalks light up through the lens, the more people there are on them. */
  private shine(frame: Frame): void {
    const { glow, veins, ctx } = this
    if (!glow) return
    if (G.uLens.value.w > 0.001) {
      const { levers } = this.mood
      const counts = new Map(AREA_IDS.map((id) => [id, people(id, frame.ms, levers)]))
      const lit = [...counts.values()].map((n) => Math.round(Math.log2(n + 1) * 4)).join()
      if (lit !== this.lit) {
        this.lit = lit
        glow.set(veins.map((v) => ({ points: v.points, weight: clamp(Math.sqrt((counts.get(v.area)! * v.share) / 420), 0, 1.25) })).filter((p) => p.weight > 0.04))
      }
    }
    ctx.engine.renderer.getDrawingBufferSize(this.size)
    glow.update((((frame.ms / 1000) % 86400) + 86400) % 86400, this.size)
  }

  pick(ray: Ray, pixel: number): Pick | null {
    const { bodies, stage } = this
    if (!bodies || !stage) return null
    const { origin, direction } = ray
    const { data } = bodies
    let best = Infinity
    let slot = -1
    for (let i = 0; i < bodies.n; i++) {
      const o = i * TEXELS * 4
      if (data[o + 11]! < 0.3) continue
      const x = data[o]! - origin.x
      const y = data[o + 1]! + 0.9 - origin.y
      const z = data[o + 2]! - origin.z
      const along = x * direction.x + y * direction.y + z * direction.z
      if (along < 0.3 || along > best) continue
      // A figure is an upright egg; at a distance a finger may miss it by a few pixels
      const wide = 4 * pixel * along
      const off = Math.hypot(x - direction.x * along, z - direction.z * along) / (0.42 + wide)
      const up = (y - direction.y * along) / (1 + wide)
      if (off * off + up * up > 1) continue
      best = along
      slot = i
    }
    const s = slot < 0 ? null : stage.slot(slot, this.ms / 1000)
    if (!s) return null
    const follow = this.follow(s)
    return { title: follow.title, detail: follow.detail, basis: 'simulated', channel: 'rhythm', at: ray.at(best, new Vector3()), distance: best, follow }
  }

  private follow(s: Someone): Followable {
    return {
      id: `people-${s.area}-${s.who}`,
      channel: 'rhythm',
      title: title(s),
      detail: detail(s, this.ms, this.mood.levers),
      basis: 'simulated',
      length: 1.8,
      pose: (ms) => {
        const p = this.stage?.find(s.area, s.who, ms / 1000)
        return p ? { x: p.x, y: p.y + EYE, z: p.z, heading: p.heading, speed: p.speed } : null
      },
    }
  }

  followables(ms: number): Followable[] {
    const { stage, ctx } = this
    if (!stage) return []
    const { position } = ctx.engine.camera
    return stage.some(ms / 1000, position.x, position.z, 2, (s) => s.speed > 0.6).map((s) => this.follow(s))
  }

  beforePass(_camera: unknown, pass: 'main' | 'reflection'): void {
    this.bodies?.turn(pass)
  }

  settled(): boolean {
    return this.failed || this.there
  }
}
