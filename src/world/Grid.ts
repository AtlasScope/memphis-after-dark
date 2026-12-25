/**
 * The power network: high voltage lines and their towers, substations, the poles and wires along the streets.
 *
 * What stands where is in data/grid/grid.bin (pipeline/grid.py, unpacked by grid.decode.ts). This system picks what is
 * worth drawing from where the camera is; the drawing itself is in render/Wires.ts.
 */
import type { PerspectiveCamera, Ray } from 'three'
import { Vector3 } from 'three'
import { DEFAULT_LEVERS, type Levers } from '../city/levers'
import { Flow, type GridState, wireWarmth } from '../city/gridFlow'
import { colossus1, colossus2, loadDays, type SitePower } from '../city/power'
import { powerChannel } from '../city/powerChannel'
import { on } from '../city/powerTables'
import { G, LENS } from '../render/globals'
import { LightField, TINT, WITH_LAMPS } from '../render/Lights'
import { BAR, LACE, MESH, STUFF } from '../render/bars'
import { BarField, BarShadows, WIRE, WireField, WireTables } from '../render/Wires'
import type { Quality } from '../render/quality'
import type { GridFile } from './grid.decode'
import { pickGrid } from './gridPick'
import { GridRoutes } from './gridRoutes'
import { SolarFields, tablesIn } from './gridSolar'
import { STREET_CELL, type Streets } from './gridStreets'
import { gunzip } from './loader'
import { loadBundle, SolidInstances } from './Solid'
import type { Context, Frame, Pick, System } from './World'

/** Metres the camera may move before the lists are made anew; everything is drawn that much further than needed. */
const STEP = 40
/** Distance within which bars may show their sides, times the size of a pixel. */
const SIDES = 2.2
/** The new lines round Colossus 2 stand from the month its first computers ran (assumed; seen complete in October 2026). */
const CAMPUS = on('2025-10-15')
/** Metres within which the transformers of a station are drawn, and how far the camera may be from their yard. */
const UNITS = 2400
/** The same for the tables of solar modules; from further away the photograph on the ground shows them. */
const PANELS = 1600
/** Towers above 200 feet carry red lights by federal rule (not seen on these, assumed). */
const TALL = 61
/** Scene time after which the flows are worked out anew. */
const EVERY = 4 * 60000

export class Grid implements System {
  readonly name = 'grid'
  file: GridFile | null = null
  tables: WireTables | null = null
  private streets!: Streets
  private solid!: BarField
  private thin!: BarField
  private shadow!: BarShadows
  private near!: WireField
  private far!: WireField
  private quality!: Quality
  private girth!: Float32Array
  private last = { x: 1e9, y: 0, z: 0, pixel: 0 }
  private ctx!: Context
  private units: SolidInstances | null = null
  private solar: SolarFields | null = null
  private routes: GridRoutes | null = null
  private flow: Flow | null = null
  private state: GridState | null = null
  private stateAt = { ms: NaN, version: -1 }
  /** What both Colossus sites draw at that moment. */
  private sites: [SitePower, SitePower] = [colossus1(0), colossus2(0)]
  private campus = false

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    this.quality = ctx.quality
    const { city, loader } = ctx
    city.add(powerChannel(city.levers))
    loader.add('grid/grid.bin', 40, async (r) => {
      // The street lights have asked for the lamps long before, so they come from the cache
      const lamps = await fetch(`${loader.base}light/lamps.bin`)
        .then((q) => (q.ok ? gunzip(q) : null))
        .catch(() => null)
      const { file, streets } = await ctx.pool.run<{ file: GridFile; streets: Streets }>('grid', await r.arrayBuffer(), { lamps })
      this.streets = streets
      this.build(ctx, file)
    })
    loader.add('grid/days.bin', 45, async (r) => {
      loadDays(await gunzip(r))
      // The same channel once more, so that everyone who has drawn it asks again
      city.add(powerChannel(city.levers))
    })
  }

  private build(ctx: Context, file: GridFile): void {
    this.file = file
    const t = (this.tables = new WireTables(file.kinds, file.bars, file.supports, file.street, file.lines.length + 1))
    const detail = this.quality.detail
    this.solid = new BarField(t, this.quality, 4000, true).addTo(ctx.engine.scene)
    this.thin = new BarField(t, this.quality, Math.round(30000 * detail), false).addTo(ctx.engine.scene)
    this.shadow = new BarShadows(t, this.quality, 3000).addTo(ctx.engine.scene)
    this.near = new WireField(t, 2000, detail < 0.6 ? 16 : 28).addTo(ctx.engine.scene)
    this.far = new WireField(t, 6000, detail < 0.6 ? 6 : 8).addTo(ctx.engine.scene)
    // The thickest bar of each kind says from how far its sides can be seen
    this.girth = Float32Array.from(file.kinds, (k) => {
      let r = 0
      for (let i = k.bars[0] * BAR; i < (k.bars[0] + k.bars[1] + k.bars[2]) * BAR; i += BAR) r = Math.max(r, file.bars[i + 3]!, file.bars[i + 7]!)
      return r
    })
    this.last.x = 1e9
    this.flow = new Flow(file.net)
    this.stateAt.version = -1
    const s = file.supports
    const ground = (e: number, n: number): number => {
      let best = 0
      let near = Infinity
      for (let i = 0; i < file.street; i++) {
        const d = Math.hypot(s.x[i]! - e, -s.z[i]! - n)
        if (d < near) {
          near = d
          best = s.y[i]!
        }
      }
      return best
    }
    this.routes = new GridRoutes(file, ground, () => this.sites, ctx.engine.scene)
    this.beacons(file)
    void loadBundle(ctx, 'models/grid.units.bin', 41).then((m) => {
      this.units = new SolidInstances(m.get('transformer')!, file.units.length / 5, ctx, { channel: 'power' })
      const tables = file.panels.reduce((n, r) => n + tablesIn(r), 0)
      this.solar = new SolarFields(file.panels, new SolidInstances(m.get('panels')!, tables, ctx, { channel: 'power' }))
      ctx.engine.scene.add(this.units.mesh, this.solar.field.mesh)
      this.last.x = 1e9
    })
  }

  /** Red lights on the towers that hold the lines over the river, and the lamps of the two gas plants. */
  private beacons(file: GridFile): void {
    const s = file.supports
    const tall: number[] = []
    for (let i = 0; i < file.towers; i++) if (s.height[i]! >= TALL) tall.push(i)
    const lights = new LightField(tall.length * 3 + file.lamps.length, false, true, 'power')
    lights.begin()
    for (const i of tall) {
      lights.add({ x: s.x[i]!, y: s.y[i]! + s.height[i]! + 0.6, z: s.z[i]!, size: 0.2, color: TINT.red, candela: 2000, period: 2, duty: 0.45, power: WITH_LAMPS })
      for (const side of [-1, 1])
        lights.add({
          x: s.x[i]! + side * 2.2 * Math.cos(s.turn[i]!),
          y: s.y[i]! + s.height[i]! * 0.5,
          z: s.z[i]! + side * 2.2 * Math.sin(s.turn[i]!),
          size: 0.08,
          color: TINT.red,
          candela: 32,
          power: WITH_LAMPS,
        })
    }
    for (const [e, n, up] of file.lamps) lights.add({ x: e, y: up, z: -n, size: 0.2, color: TINT.halogen, candela: 900, power: WITH_LAMPS })
    lights.end()
    this.ctx.engine.scene.add(lights.mesh)
  }

  settled(): boolean {
    return this.file !== null && this.units !== null
  }

  update(f: Frame): void {
    const { tables, flow, file } = this
    if (!tables || !flow || !file) return
    tables.aim(f.pixel, this.quality.detail)
    const { city, engine } = this.ctx
    if (this.stateAt.version !== city.version || !(Math.abs(f.ms - this.stateAt.ms) < EVERY)) {
      this.stateAt = { ms: f.ms, version: city.version }
      this.run(f.ms, city.levers)
    }
    const campus = f.ms >= CAMPUS
    if (campus !== this.campus) {
      this.campus = campus
      this.last.x = 1e9
    }
    this.routes!.update(f, this.state!, engine.renderer)
    this.solar?.turn(G.uSunDir.value)
  }

  /** Works out the flows, and from them and the weather how warm the wires are and how low they hang. */
  private run(ms: number, levers: Readonly<Levers> = DEFAULT_LEVERS): void {
    const [tables, flow, file] = [this.tables!, this.flow!, this.file!]
    const state = (this.state = flow.at(ms, levers))
    this.sites = [colossus1(ms, levers), colossus2(ms, levers)]
    const load = tables.load.image.data as Float32Array
    load.fill(0)
    file.branches.forEach((b, i) => {
      if (b.line >= 0) load[b.line * 4 + 4] = Math.max(load[b.line * 4 + 4]!, Math.abs(state.mw[i]!) / file.net.mw[i]!)
    })
    tables.load.needsUpdate = true
    const w = wireWarmth(ms, levers)
    tables.warm.set(w.still, w.load, w.street, 0)
  }

  /** Megawatts on a line at this moment, on the branch that carries the most. */
  megawattsOn(line: number): number {
    let most = 0
    this.file?.branches.forEach((b, i) => {
      if (b.line === line) most = Math.max(most, Math.abs(this.state?.mw[i] ?? 0))
    })
    return most
  }

  pick(ray: Ray, pixel: number): Pick | null {
    return this.file && this.state ? pickGrid(this.file, this.state, ray, pixel, LENS.power.value > 0.5 ? this.routes!.ponds : null, this.campus) : null
  }

  beforePass(camera: PerspectiveCamera, pass: 'main' | 'reflection', pixel: number): void {
    if (pass !== 'main' || !this.tables) return
    const p = camera.position
    const l = this.last
    if (Math.hypot(p.x - l.x, p.y - l.y, p.z - l.z) < STEP && Math.abs(pixel / l.pixel - 1) < 0.06) return
    this.last = { x: p.x, y: p.y, z: p.z, pixel }
    this.choose(p, pixel)
  }

  /** Fills the lists for a camera: which bars of which supports, and which wires. */
  private choose(eye: Vector3, pixel: number): void {
    const { file, tables } = this as { file: GridFile; tables: WireTables }
    const s = file.supports
    const { steps, reach } = tables
    const lists = [this.solid, this.thin, this.shadow, this.near, this.far]
    for (const q of lists) q.begin()
    const support = (i: number, single: number, end: number): void => {
      const dx = s.x[i]! - eye.x
      const dy = s.y[i]! - eye.y
      const dz = s.z[i]! - eye.z
      const d = Math.sqrt(dx * dx + dy * dy + dz * dz) - STEP
      if (d > end) return
      const k = file.kinds[s.kind[i]!]!
      const [, main, brace, fine, far, both] = k.bars
      if (d < single) {
        const n = main + brace + (d < steps.x ? fine : 0)
        this.thin.run(i, 0, n)
        if (d < (2 * this.girth[s.kind[i]!]!) / (SIDES * pixel) + s.height[i]!) this.solid.run(i, 0, n)
        if (d < 420) this.shadow.run(i, 0, main)
      }
      if (far > 0 && d > 0.8 * single) this.thin.run(i, main + brace + fine, far)
      if (both > 0 && d < 0.5 * end) {
        this.thin.run(i, main + brace + fine + far, both)
        if (d < 0.075 / (0.5 * SIDES * pixel) + 90) this.solid.run(i, main + brace + fine + far, both)
        if (d < 420) this.shadow.run(i, main + brace + fine + far, both)
      }
    }
    // A yard is up to 700 metres wide, so every bar of it is asked for itself
    const yard = (i: number): void => {
      const [x0, y0, z0] = [s.x[i]! - eye.x, s.y[i]! - eye.y, s.z[i]! - eye.z]
      if (Math.hypot(x0, y0, z0) > 0.5 * steps.w + 400) return
      const [first, main, brace, fine, far, both] = file.kinds[s.kind[i]!]!.bars
      const b = file.bars
      const until = [steps.y, steps.y, steps.x, 0, 0.5 * steps.w]
      for (let k = 0, o = first * BAR; k < main + brace + fine + far + both; k++, o += BAR) {
        const [dx, dy, dz] = [b[o + 4]! - b[o]!, b[o + 5]! - b[o + 1]!, b[o + 6]! - b[o + 2]!]
        const x = x0 + (b[o]! + b[o + 4]!) / 2
        const y = y0 + (b[o + 1]! + b[o + 5]!) / 2
        const z = z0 - (b[o + 2]! + b[o + 6]!) / 2
        const d = Math.sqrt(x * x + y * y + z * z) - STEP
        if (d > until[b[o + 9]!]!) continue
        this.thin.run(i, k, 1)
        const stuff = b[o + 8]! & STUFF
        const r = stuff === LACE ? 0.075 : stuff === MESH ? 0 : Math.max(b[o + 3]!, b[o + 7]!)
        if (d - 0.5 * Math.sqrt(dx * dx + dy * dy + dz * dz) < (2 * r) / (SIDES * pixel)) this.solid.run(i, k, 1)
        if (d < 420 && (stuff === LACE || r > 0.1)) this.shadow.run(i, k, 1)
      }
    }
    for (let i = 0; i < file.yard; i++) if (this.campus || i < file.towers) support(i, steps.y, steps.w)
    for (let i = file.yard; i < file.street; i++) yard(i)
    const middle = (a: number, b: number) => Math.hypot((s.x[a]! + s.x[b]!) / 2 - eye.x, (s.y[a]! + s.y[b]!) / 2 - eye.y, (s.z[a]! + s.z[b]!) / 2 - eye.z)
    const w = file.wires
    for (let i = 0; i < w.length; i += 6) {
      const [a, b] = [w[i]!, w[i + 1]!]
      const d = middle(a, b) - STEP
      if (d > reach.y) continue
      const span = Math.abs(s.x[a]! - s.x[b]!) + Math.abs(s.z[a]! - s.z[b]!)
      ;(d < span * 1.5 + 60 ? this.near : this.far).add(a, b, w[i + 2]!, w[i + 3]!, w[i + 4]!, w[i + 5]! + 1)
    }
    const q = file.loops
    for (let i = 0; i < q.length; i += 8) {
      const m = q[i + 1]!
      if (middle(m, m) - STEP < reach.y * 0.4) this.far.loop(q[i]!, m, q[i + 2]!, q[i + 3]!, q[i + 4]!, q[i + 5]!, q[i + 6]!, q[i + 7]! + 1)
    }
    if (this.campus)
      for (const [, path] of file.campus)
        for (let i = 1; i < path.length; i++) {
          const [a, b] = [path[i - 1]!, path[i]!]
          const d = middle(a, b) - STEP
          if (d > reach.y) continue
          const list = d < 90 ? this.near : this.far
          const n = file.kinds[s.kind[a]!]!.holds.length
          for (let k = 0; k < n; k++) list.add(a, b, k, k, file.kinds[s.kind[a]!]!.holds[k]![4] === 1 ? WIRE.shield : WIRE.hv161)
        }
    if (this.units) {
      const u = file.units
      this.units.begin()
      for (let i = 0; i < u.length; i += 5) {
        const d = Math.hypot(u[i]! - eye.x, u[i + 1]! - eye.y, u[i + 2]! - eye.z)
        if (d < UNITS * this.quality.detail + STEP)
          this.units.add({ x: u[i]!, y: u[i + 1]!, z: u[i + 2]!, heading: u[i + 3]!, scale: u[i + 4]! >= 400 ? 1.5 : 1, seed: (i * 0.618) % 1 })
      }
      this.units.end()
    }
    this.solar?.choose(eye, PANELS * this.quality.detail + STEP)
    for (const c of this.streets.cells) {
      const d = Math.hypot(Math.max(Math.abs(c.x - eye.x) - STREET_CELL / 2, 0), Math.max(Math.abs(c.z - eye.z) - STREET_CELL / 2, 0)) - STEP
      if (d < steps.z) for (let k = c.poles[0]; k < c.poles[1]; k++) support(this.streets.poles[k]!, 0.55 * steps.z, steps.z)
      if (d < reach.x) for (let k = c.spans[0]; k < c.spans[1]; k++) this.span(this.streets.spans[k]!, middle, reach.x)
    }
    for (const x of lists) x.end()
  }

  /** The wires of one span along a street: the phases on top, the neutral, and mostly the cables of telephone and television. */
  private span(i: number, middle: (a: number, b: number) => number, end: number): void {
    const { spans, supports, kinds } = this.file!
    const a = spans.a[i]!
    const b = spans.b[i]!
    const d = middle(a, b) - STEP
    if (d > end) return
    const ka = kinds[supports.kind[a]!]!.holds
    const kb = kinds[supports.kind[b]!]!.holds
    const list = d < 130 ? this.near : this.far
    const [pa, pb] = [ka.length - 3, kb.length - 3]
    const n = Math.min(spans.wires[i]!, pa, pb)
    for (let k = 0; k < n; k++) list.add(a, b, k, k, WIRE.phase)
    list.add(a, b, pa, pb, WIRE.neutral)
    if (spans.luck[i]! < 0.8) list.add(a, b, pa + 1, pb + 1, WIRE.cable)
    if (spans.luck[i]! < 0.45) list.add(a, b, pa + 2, pb + 2, WIRE.cable)
  }

  /** Numbers for measurements: bars with sides, bars as strips, shadows, wires near and far. */
  get counts(): number[] {
    return [this.solid, this.thin, this.shadow, this.near, this.far].map((x) => x?.count ?? 0)
  }
}
