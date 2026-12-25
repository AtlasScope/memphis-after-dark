/** The Mississippi as a body of water: its level, its slope, its current and colour, and the still waters around it. */
import { BufferAttribute, BufferGeometry } from 'three'
import { G } from '../render/globals'
import { loadStages } from '../city/stage'
import { lerp } from '../core/math'
import { gunzip, loadLookup } from './loader'
import { stack } from '../render/layers'
import type { Ground } from './ground'
import type { Context, Frame, System } from './World'

const FOOT = 0.3048
/** How briskly the surface follows a new level, per second: it is there after about two seconds. */
const FOLLOW = 3

interface RiverData {
  /** East, north and height above the surface at the gauge, from upstream to downstream or back. */
  course: [number, number, number][]
  flow: { rect: [number, number, number, number]; stages: [number, number] }
  /** Area of the finest shore map: minimum east and north, maximum east and north. */
  core: [number, number, number, number]
  /** Polynomials in stage feet, highest power first. */
  discharge: number[]
  velocity: number[]
  /** Stage in feet, then the colour of the water as linear reflectance. */
  colour: [number, number, number, number][]
  harbour: [number, number, number]
}

const poly = (c: number[], x: number) => c.reduce((s, v) => s * x + v, 0)

export class River implements System {
  readonly name = 'river'
  private ctx!: Context
  private data!: RiverData
  private drawn = false
  /** Metres a second at which the drawn surface rises. */
  private rise = 0

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const at = ctx.loader.base + 'water/'
    const water = ctx.engine.water
    const u = water.uniforms
    const [data, currents, stages, flow, ...shores] = await Promise.all([
      fetch(at + 'river.json').then((r) => r.json() as Promise<RiverData>),
      loadLookup(at + 'currents.webp', { repeat: true, anisotropy: 8 }),
      fetch(at + 'stage.bin').then(gunzip),
      loadLookup(at + 'flow.webp', { mipmaps: false }),
      ...['core', 'near', 'far'].map((n) => loadLookup(at + `shore_${n}.webp`, { mipmaps: false })),
    ])
    this.data = data
    loadStages(stages)
    u.tCurrents.value = currents
    u.tFlow.value = flow
    G.tShore.value = stack(ctx.engine.renderer, shores, ctx.quality.tier === 'low' ? 1024 : 2048)
    const [w, s, e] = data.core
    G.uShore.value.set((w + e) / 2, s + (e - w) / 2, 1 / (e - w), 1)
    const [e0, n0, e1, n1] = data.flow.rect
    u.uFlowRect.value.set(e0, n0, 1 / (e1 - e0), 1 / (n1 - n0))
    u.uHarbour.value.set(...data.harbour)
    u.uFlowInfo.value.z = 1
    water.tilt((e, n) => this.fallAt(e, n))
    ctx.engine.wet = (e, n) => (ctx.world?.get<Ground>('ground')?.terrain.heightAt(e, n) ?? 0) < G.uWaterLevel.value + G.uFall.value + 0.3
    ctx.loader.add('water/lakes.bin', 5, async (r) => {
      const b = await gunzip(r)
      const [, nv, ni] = new Uint32Array(b, 0, 3) as unknown as [number, number, number]
      const p = new Float32Array(b, 12, nv * 3)
      const position = new Float32Array(nv * 3)
      const level = new Float32Array(nv)
      for (let i = 0; i < nv; i++) {
        position[i * 3] = p[i * 3]!
        level[i] = p[i * 3 + 1]!
        position[i * 3 + 2] = -p[i * 3 + 2]!
      }
      const g = new BufferGeometry()
      g.setAttribute('position', new BufferAttribute(position, 3))
      g.setAttribute('aLevel', new BufferAttribute(level, 1))
      g.setIndex(new BufferAttribute(new Uint32Array(b, 12 + nv * 12, ni), 1))
      ctx.engine.scene.add(water.still(g))
    })
  }

  /** How far the river surface stands above its height at the Memphis gauge: it falls about half a foot a mile. */
  fallAt(east: number, north: number): number {
    let sum = 0
    let total = 0
    for (const [e, n, h] of this.data.course) {
      const d = (e - east) ** 2 + (n - north) ** 2 + 90000
      const w = 1 / (d * d)
      sum += h * w
      total += w
    }
    return sum / total
  }

  /** Height of the river surface at a place, in scene units. */
  levelAt(east: number, north: number): number {
    return G.uWaterLevel.value + this.fallAt(east, north)
  }

  /** Cubic feet a second passing Memphis at a stage, from the measured rating. */
  dischargeAt(stage: number): number {
    return Math.max(0, poly(this.data.discharge, stage))
  }

  /** Mean speed of the river past Memphis at a stage, feet a second. */
  speedAt(stage: number): number {
    return poly(this.data.velocity, stage)
  }

  update(f: Frame): void {
    const goal = this.ctx.city.stageFt(f.ms) * FOOT
    const u = this.ctx.engine.water.uniforms
    if (f.still || !this.drawn) {
      G.uWaterLevel.value = goal
      this.rise = 0
      this.drawn = true
    } else {
      // A click on the gauge can move the river by ten metres: it swells and sinks instead of jumping, like a damped spring.
      const off = G.uWaterLevel.value - goal
      const pull = this.rise + FOLLOW * off
      const k = Math.exp(-FOLLOW * f.dt)
      G.uWaterLevel.value = goal + (off + pull * f.dt) * k
      this.rise = (pull - FOLLOW * (off + pull * f.dt)) * k
    }
    const stage = G.uWaterLevel.value / FOOT
    G.uFall.value = this.fallAt(f.camera.position.x, -f.camera.position.z)
    const [lo, hi] = this.data.flow.stages
    u.uFlowInfo.value.w = Math.min(1.15, Math.max(-0.15, (stage - lo) / (hi - lo)))
    const c = this.data.colour
    let i = 1
    while (i < c.length - 1 && stage > c[i]![0]) i++
    const a = c[i - 1]!
    const b = c[i]!
    const k = Math.min(1, Math.max(0, (stage - a[0]) / (b[0] - a[0])))
    u.uMud.value.set(lerp(a[1], b[1], k), lerp(a[2], b[2], k), lerp(a[3], b[3], k))
  }
}
