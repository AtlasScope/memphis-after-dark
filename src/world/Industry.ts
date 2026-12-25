/**
 * What moves, burns and is stacked behind the river: the flares of the refinery, the light of the steel mill's arc, dust and
 * working lamps at the docks, the cranes and containers of two rail yards, and the water towers of the towns around.
 *
 * The buildings themselves are ordinary landmarks (pipeline/models/industry); when things work is in src/city/port.ts.
 */
import { Vector3 } from 'three'
import type { Ray } from 'three'
import { BEHIND, dockAt, flameAt, furnaceAt, type Trade } from '../city/port'
import { clamp, saturate } from '../core/math'
import { G, type U } from '../render/globals'
import { LightField, TINT, WITH_LAMPS } from '../render/Lights'
import type { MeshData } from '../workers/meshes.decode'
import { CLOUD, Fires, FLAME, FUME, OPENING } from './industry/Fires'
import type { SitesFile } from './industry/sites'
import { hitBox, Yards } from './industry/Yard'
import { loadBundle, SolidInstances } from './Solid'
import type { Context, Frame, Pick, System } from './World'

const TOWERS = ['tower.legs', 'tower.old', 'tower.stem', 'tower.wide'] as const
/** Height of each model and of the underside of its tank, and the radius of the tank. */
const TANK: readonly (readonly [top: number, under: number, radius: number])[] = [
  [45.2, 35.5, 8.6],
  [39.4, 27.2, 5],
  [43.7, 31.5, 8.4],
  [43.8, 28.5, 12],
]
/** Metres within which a water tower is more than the plain shape that stands in the light mesh of the region. */
const TOWER_NEAR = 2600
const YARD_ASK = 6500
const FLAME_FAR = 26000
const MILL_FAR = 14000
const DUST_FAR = 3500
const DOCK_FAR = 9000

const WHAT: Readonly<Record<Trade, string>> = {
  grain: 'Corn or soybeans run down the spout: at 17,000 bushels an hour a barge is full after about three hours.',
  bulk: 'An excavator empties a barge bucket by bucket onto a belt.',
  stone: 'A crane empties a barge of crushed stone.',
  cement: 'Cement is blown from a barge through a pipe into the silos, 85 tons an hour.',
  liquid: 'A tank barge lies at the hoses.',
}

export class Industry implements System {
  readonly name = 'industry'
  private ctx!: Context
  private f?: SitesFile
  private yards?: Yards
  private fires = new Fires(28)
  private lamps?: LightField
  private towers: SolidInstances[] = []
  private near: U<number> = { value: 1 }
  private asked = false
  private at = new Vector3(1e9, 0, 0)
  private lit = ''
  private ms = 0
  private flames: number[] = []

  load(ctx: Context): Promise<void> {
    this.ctx = ctx
    ctx.engine.scene.add(this.fires.mesh)
    // Late: nothing of it is in the first view but the flame over the refinery.
    ctx.loader.add('models/industry.sites.json', 5, async (r) => {
      this.f = (await r.json()) as SitesFile
      this.yards = new Yards(this.f)
      const many = this.f.docks.reduce((n, d) => n + d.lamps.length, 0) + this.f.crane.all.reduce((n, c) => n + this.f!.crane.lamps[c.kind].length, 0)
      this.lamps = new LightField(many, true)
      this.lamps.mesh.name = 'industry.lamps'
      ctx.engine.scene.add(this.lamps.mesh)
    })
    return Promise.resolve()
  }

  settled(): boolean {
    return !!this.f && (!this.asked || this.towers.length > 0)
  }

  update(frame: Frame): void {
    const { f, yards, ctx } = this
    if (!f || !yards) return
    const eye = frame.camera.position
    const { levers, version } = ctx.city
    const { detail } = ctx.quality
    this.ms = frame.ms
    this.burn(f, frame, eye)
    this.ask(f, yards, eye, detail)
    yards.update(eye, detail, frame.ms, frame.dt, levers, version, frame.still)
    this.light(f, yards, eye, frame.ms)
    this.stand(f, eye, detail)
  }

  /** Fetches the models once the camera nears a yard or a water tower. */
  private ask(f: SitesFile, yards: Yards, eye: Vector3, detail: number): void {
    if (this.asked) return
    const far = TOWER_NEAR * detail + 700
    if (yards.distance(eye) > YARD_ASK && !f.towers.some((t) => Math.hypot(t[0] - eye.x, t[1] + eye.z, eye.y - t[2]) < far)) return
    this.asked = true
    void loadBundle(this.ctx, 'models/industry.kit.bin', 4).then((kit) => {
      yards.build(kit, this.ctx)
      this.towers = TOWERS.map((name, i) => this.tower(kit.get(name)!, f.towers.filter((t) => t[3] === i).length))
      this.at.set(1e9, 0, 0)
    })
  }

  private tower(d: MeshData, n: number): SolidInstances {
    const s = new SolidInstances(d, n, this.ctx, { reflect: true, fade: this.near })
    s.mesh.name = `industry.${d.name}`
    s.mesh.visible = false
    this.ctx.engine.scene.add(s.mesh)
    return s
  }

  /** The full models of the water towers near the camera. */
  private stand(f: SitesFile, eye: Vector3, detail: number): void {
    if (!this.towers.length) return
    const far = TOWER_NEAR * detail
    let least = Infinity
    for (const t of f.towers) least = Math.min(least, Math.hypot(t[0] - eye.x, t[1] + eye.z, eye.y - t[2]))
    this.near.value = saturate((far - least) / (far * 0.15))
    if (eye.distanceToSquared(this.at) < 900) return
    this.at.copy(eye)
    for (const s of this.towers) s.begin()
    for (const [e, n, y, kind, scale, , tint] of f.towers as unknown as [number, number, number, number, number, string, [number, number, number]][]) {
      if (Math.hypot(e - eye.x, n + eye.z, eye.y - y) < far) this.towers[kind]!.add({ x: e, y, z: -n, heading: (e * 0.37 + n * 0.11) % 6.28, scale, tint })
    }
    for (const s of this.towers) s.end()
  }

  /** Flames, the light of the arc and dust. */
  private burn(f: SitesFile, frame: Frame, eye: Vector3): void {
    const { levers } = this.ctx.city
    const { ms } = frame
    const wind = G.uWind.value
    const blow = wind.length()
    const { fires } = this
    fires.begin()
    this.flames = f.flares.map(({ at, feeder }, i) => {
      const [x, y, n] = at
      if (Math.hypot(x - eye.x, n + eye.z) > FLAME_FAR) return 0
      const length = flameAt(i, ms, feeder >= levers.outage)
      // The wind lays a small flame flat, a big one only leans.
      const lean = blow / (2.4 + 1.5 * Math.sqrt(length))
      const to = blow > 0.01 ? ([(wind.x / blow) * lean, (wind.y / blow) * lean] as const) : ([0, 0] as const)
      fires.add({ kind: FLAME, x, y: y - 0.1, z: -n, height: length, width: 1.1 + 0.3 * length, lean: to, strength: 7, seed: 3 + i * 5.3 })
      return length
    })
    const mill = f.furnace
    const [ve, vy, vn] = mill.vent
    if (Math.hypot(ve - eye.x, vn + eye.z) < MILL_FAR) {
      const { arc, glow } = furnaceAt(ms, mill.feeder >= levers.outage)
      const all = Math.max(arc, glow, 0.004)
      const colour = clamp(arc / all) * 0.7
      mill.openings.forEach(([x, y, n, width, height, facing], i) => {
        fires.add({ kind: OPENING, x, y, z: -n, height, width, strength: (height < 3 ? 0.16 : 0.09) * all, seed: i * 3.1 + 1, colour, heading: (facing * Math.PI) / 180 })
      })
      // Fume finds its way out along the ridge, lit from below.
      const to: readonly [number, number] = [wind.x / 3.5, wind.y / 3.5]
      for (const k of [-1.5, -0.5, 0.5, 1.5]) if (all > 0.01) fires.add({ kind: FUME, x: ve, y: vy - 3, z: -vn + k * 24, height: 26 + 5 * Math.abs(k), width: 50, lean: to, strength: 0.5 * all, seed: 11 + k * 3, colour })
    }
    f.docks.forEach((d, i) => {
      if (!d.spout && d.kind !== 'stone' && d.kind !== 'bulk') return
      const [x, y, n] = d.spout ?? [d.lamps[0]![0], 6.5, d.lamps[0]![2]]
      if (Math.hypot(x - eye.x, n + eye.z, y - eye.y) > DUST_FAR) return
      const { dust } = dockAt(d.kind, i, ms, levers, d.feeder >= levers.outage)
      if (dust < 0.02) return
      const lean = blow / 4
      fires.add({ kind: CLOUD, x, y: y - 6, z: -n, height: 9 + 5 * dust, width: 10 + 5 * dust, lean: blow > 0.01 ? [(wind.x / blow) * lean, (wind.y / blow) * lean] : [0, 0], strength: 0.42 * dust, seed: i * 1.7, colour: d.kind === 'grain' ? 0 : 1 })
    })
    fires.end()
  }

  /** Lamps over the barges that are being worked, and those of the cranes. */
  private light(f: SitesFile, yards: Yards, eye: Vector3, ms: number): void {
    if (!this.lamps) return
    const { levers } = this.ctx.city
    let state = ''
    f.docks.forEach((d, i) => {
      const seen = Math.hypot(d.lamps[0]![0] - eye.x, d.lamps[0]![2] + eye.z) < DOCK_FAR
      state += seen && dockAt(d.kind, i, ms, levers, d.feeder >= levers.outage).busy ? '1' : '0'
    })
    if (state === this.lit && !yards.fresh) return
    this.lit = state
    this.lamps.begin()
    f.docks.forEach((d, i) => {
      if (state[i] === '0') return
      const bright = d.kind === 'liquid' ? 1100 : 3600
      for (const [x, y, n] of d.lamps) this.lamps!.add({ x, y, z: -n, size: 0.2, color: d.kind === 'liquid' ? TINT.ledWarm : TINT.led, candela: bright, dir: [0, -1, 0], cone: 0.25, spill: 0.16, power: WITH_LAMPS })
    })
    yards.lights(this.lamps)
    this.lamps.end()
  }

  pick(ray: Ray, pixel: number): Pick | null {
    const { f } = this
    if (!f) return null
    let best = this.yards?.pick(ray) ?? null
    const put = (p: Omit<Pick, 'at'>) => {
      if (p.distance < (best?.distance ?? Infinity)) best = { ...p, at: ray.at(p.distance, new Vector3()) }
    }
    f.flares.forEach(({ at: [x, y, n] }, i) => {
      const length = this.flames[i] ?? 0
      if (!length) return
      const middle = new Vector3(x, y + length / 2, -n)
      const distance = middle.distanceTo(ray.origin)
      if (ray.distanceToPoint(middle) > length * 0.7 + distance * pixel * 6) return
      const detail =
        length > 25
          ? `Without power the refinery’s units shut down and send what they hold up here. The flame is about ${Math.round(length)} m high.`
          : length > 8
            ? `More gas than the compressors can take back is being burnt. The flame is about ${Math.round(length)} m high.`
            : `A small flame of pilots and purge gas, about ${Math.round(length)} m high tonight. Since 2009 compressors take back most of what used to burn here.`
      put({ title: 'Refinery flare', detail, basis: BEHIND.flare.basis, distance })
    })
    for (const [e, n, y, kind, scale, how, , town] of f.towers as unknown as [number, number, number, number, number, string, unknown, string][]) {
      const distance = Math.hypot(e - ray.origin.x, n + ray.origin.z)
      if (distance > 9000) continue
      const [top, under, radius] = TANK[kind]!
      const r = radius * scale + distance * pixel * 2
      const hit = Math.min(hitBox(ray, e, y + ((top + under) / 2) * scale, -n, 0, r, ((top - under) / 2) * scale, r), hitBox(ray, e, y + (under / 2) * scale, -n, 0, r * 0.6, (under / 2) * scale, r * 0.6))
      if (hit === Infinity) continue
      const tall = Math.round(top * scale)
      const source = how[0] === 'l' ? 'measured in the laser survey of 2017' : how[0] === 'f' ? 'from the FAA’s list of obstacles' : 'its height is assumed'
      put({
        title: `Water tower, ${town}`,
        detail: `${tall} m high (${source}). Water that stands this high reaches the taps with about ${Math.round(((under + top) / 2) * scale * 1.42)} pounds per square inch without a pump.`,
        basis: 'reconstructed',
        distance: hit,
      })
    }
    const { levers } = this.ctx.city
    f.docks.forEach((d, i) => {
      const [x, , n] = d.lamps[0]!
      const middle = new Vector3(x, 8, -n)
      if (ray.distanceToPoint(middle) > 14) return
      const { busy } = dockAt(d.kind, i, this.ms, levers, d.feeder >= levers.outage)
      if (busy) put({ title: 'A barge at work', detail: WHAT[d.kind], basis: BEHIND.docks.basis, channel: 'river', distance: middle.distanceTo(ray.origin) })
    })
    return best
  }
}
