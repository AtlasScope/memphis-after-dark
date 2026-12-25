/**
 * Vehicles on their rounds and people on foot inside the fences. Every place is a function of scene time alone: a vehicle keeps
 * its distance on a closed way, somebody on foot walks to the end, waits, and walks back.
 */
import type { Mesh, Vector3 } from 'three'
import { hash01 } from '../../core/random'
import { LightField, TINT } from '../../render/Lights'
import { castShadow } from '../../render/Shadows'
import type { MeshData } from '../../workers/meshes.decode'
import type { Context } from '../World'
import { Copies, type Machine } from './Copies'
import type { RouteEntry, SiteName } from './manifest'
import { along, Way, type Pose } from './ways'

/** Metres from the camera within which vehicles and people are drawn, and headlights beyond that. */
const REACH: Record<string, number> = { worker: 260 }
const FAR = 950
const LIGHTS = 3500
/** Nearer than this they throw shadows, in metres. */
const SHADE: Record<string, number> = { worker: 90 }
const SHADE_CAR = 380

interface Round {
  entry: RouteEntry
  way: Way
  middle: [number, number]
  radius: number
}

export class Rounds {
  private rounds: Round[]
  private copies = new Map<string, Copies>()
  private shades = new Map<string, Mesh>()
  private lights: LightField
  private pose: Pose & Machine = { x: 0, y: 0, z: 0, heading: 0, gone: 0, swing: 0, scale: 1, paint: [1, 1, 1], seed: 0 }
  /** By route: how many are out at the present hour. */
  private out: number[] = []

  constructor(
    readonly routes: readonly RouteEntry[],
    models: ReadonlyMap<string, MeshData>,
    ctx: Context,
  ) {
    this.rounds = routes.map((entry) => {
      const flat = entry.at.map((v, i) => (i % 3 === 1 ? v / 100 : v / 20))
      let e = 0
      let n = 0
      for (let i = 0; i < flat.length; i += 3) {
        e += (flat[i]! * 3) / flat.length
        n += (flat[i + 2]! * 3) / flat.length
      }
      let radius = 0
      for (let i = 0; i < flat.length; i += 3) radius = Math.max(radius, Math.hypot(flat[i]! - e, flat[i + 2]! - n))
      return { entry, way: new Way(flat, entry.closed), middle: [e, n], radius }
    })
    const need = new Map<string, number>()
    for (const r of routes) need.set(r.unit, (need.get(r.unit) ?? 0) + r.count)
    const { scene } = ctx.engine
    for (const [unit, count] of need) {
      const model = models.get(unit)
      if (!model) continue
      const c = new Copies(model, count, ctx)
      c.mesh.name = `colossus.round.${unit}`
      this.shades.set(unit, castShadow(c.mesh, c.cast, false))
      this.copies.set(unit, c)
      scene.add(c.mesh)
    }
    const cars = routes.reduce((a, r) => a + (r.unit === 'worker' ? 0 : r.count), 0)
    this.lights = new LightField(cars * 4 + 4, true, false, 'power')
    scene.add(this.lights.mesh)
  }

  /** How many are out: `standing` of the phase of each route times how busy the place is. */
  date(standing: (phase: string) => number, busy: (site: SiteName) => number): void {
    this.out = this.rounds.map(({ entry }) => (standing(entry.phase) > 0.6 ? Math.ceil(entry.count * Math.min(1, busy(entry.site)) - 0.2) : 0))
  }

  update(ms: number, eye: Vector3, detail: number, dark: number): void {
    const seconds = ms / 1000
    for (const c of this.copies.values()) c.begin()
    for (const s of this.shades.values()) s.visible = false
    this.lights.begin()
    this.rounds.forEach(({ entry, way, middle, radius }, i) => {
      const count = this.out[i] ?? 0
      const d = Math.hypot(eye.x - middle[0], eye.z + middle[1]) - radius
      const reach = (REACH[entry.unit] ?? FAR) * detail
      const walks = entry.unit === 'worker'
      const lit = dark > 0.05 && !walks
      if (!count || d > (lit ? Math.max(reach, LIGHTS) : reach)) return
      const copies = this.copies.get(entry.unit)
      for (let k = 0; k < count; k++) {
        const p = this.pose
        along(way, entry, k, seconds, p)
        const far = Math.hypot(p.x - eye.x, p.y - eye.y, p.z - eye.z)
        p.seed = hash01(i + 1, k + 1, 3)
        p.scale = walks ? 0.95 + 0.1 * p.seed : 1
        p.paint = entry.paints[Math.floor(p.seed * entry.paints.length)]!
        if (copies && far < reach) copies.add(p, walks ? p.gone * 4.1 : 0, walks ? 0.52 * p.swing : 0)
        if (copies && far < (SHADE[entry.unit] ?? SHADE_CAR)) this.shades.get(entry.unit)!.visible = true
        if (lit) this.headlights(p, entry.long ?? 5.6)
      }
    })
    for (const c of this.copies.values()) c.show()
    this.lights.end()
  }

  private headlights(p: Pose, long: number): void {
    const s = Math.sin(p.heading)
    const c = Math.cos(p.heading)
    for (const side of [-0.7, 0.7]) {
      const h = long / 2 + 0.05
      this.lights.add({ x: p.x + s * h + c * side, y: p.y + 0.85, z: p.z - c * h + s * side, size: 0.09, color: TINT.led, candela: 9000, dir: [s, -0.06, -c], cone: 0.86, spill: 0.03 })
      this.lights.add({ x: p.x - s * h + c * side, y: p.y + 0.95, z: p.z + c * h + s * side, size: 0.08, color: TINT.red, candela: 14, dir: [-s, 0, c], cone: 0.1, spill: 0.02 })
    }
  }
}
