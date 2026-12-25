/**
 * The grid seen through the lens: every high voltage line glows as strongly as power runs through it, and pulses move the
 * way it runs. When a lever changes what a district or a data center draws, the glow moves to the other lines. A column of
 * light stands where the electricity is used, over every station and both Colossus sites, all at one scale.
 */
import { InstancedBufferAttribute, Vector2, type Scene, type WebGLRenderer } from 'three'
import { damp } from '../core/math'
import type { GridState } from '../city/gridFlow'
import type { SitePower } from '../city/power'
import { POWER_COLOR } from '../city/powerChannel'
import { LENS } from '../render/globals'
import { PathField, type PathSpec } from '../render/Paths'
import type { Frame } from './World'
import type { GridFile } from './grid.decode'

/** Megawatts at which a line has the usual width and glow; the strongest get about twice that. */
const FULL = 400
const MOST = 4
/** Height of the columns: a yard for every megawatt. */
const YARD = 0.9144
const SPAN = 1500
/** Metres a second for the pulses. Real power crosses the county in a tenth of a millisecond. */
const SPEED = 240
/** The last stretch from the 500,000-volt station to Colossus 2 is on no map yet; it is drawn straight. */
const TO_CAMPUS = [
  [1035, -16490],
  [1330, -16478],
  [1600, -16470],
] as const

/** Middle of Colossus 1 and of the campus of Colossus 2. */
const SITES = [
  [-8793, -9431],
  [2150, -16450],
] as const

/** A column of light over a place where electricity is used. */
export interface Column {
  e: number
  n: number
  /** Level of the ground. */
  foot: number
  /** Its height, metres. */
  tall: number
  /** Number of the station in the network, or -1 and -2 for Colossus 1 and 2. */
  node: number
  /** Megawatts, following the true ones within a second. */
  mw: number
}

interface Route {
  /** First and last segment. */
  from: number
  to: number
  mw: (s: GridState) => number
  /** Megawatts as shown now, which follow the true ones within a second. */
  shown: number
  /** Direction the pulses run in, 1 from the first point to the last. */
  way: number
  column?: Column
}

export class GridRoutes {
  private field = new PathField({ channel: 'power', color: POWER_COLOR, width: 2.6, span: SPAN, speed: SPEED, steady: 0.42 })
  private routes: Route[] = []
  readonly columns: Column[] = []
  private size = new Vector2()
  private fresh = true

  /** `sites`: what both Colossus sites draw at the moment. */
  constructor(file: GridFile, height: (e: number, n: number) => number, sites: () => readonly [SitePower, SitePower], scene: Scene) {
    const { supports: s, branches, campus } = file
    const paths: PathSpec[] = []
    let count = 0
    const put = (path: ArrayLike<number>, mw: Route['mw']): void => {
      if (path.length < 2) return
      const points: number[] = []
      let along = 0
      const at = (i: number) => [s.x[i]!, s.y[i]! + s.height[i]! * 0.84, -s.z[i]!] as const
      for (let i = 0; i < path.length; i++) {
        const [e, u, n] = at(path[i]!)
        if (i > 0) {
          const [e0, u0, n0] = at(path[i - 1]!)
          const span = Math.hypot(e - e0, n - n0)
          // Along the wires, which hang a little lower in the middle
          const sag = (span * span) / 11200
          const parts = span > 150 ? 4 : span > 60 ? 2 : 1
          for (let k = 1; k <= parts; k++) {
            const t = k / parts
            points.push(e0 + (e - e0) * t, u0 + (u - u0) * t - 4 * t * (1 - t) * sag, n0 + (n - n0) * t, along + span * t)
          }
          along += span
        } else points.push(e, u, n, 0)
      }
      const n = points.length / 4 - 1
      this.routes.push({ from: count, to: count + n, mw, shown: 0, way: 1 })
      count += n
      paths.push({ points, weight: 0 })
    }
    branches.forEach((b, i) => put(b.path, (q) => q.mw[i]!))
    for (const [name, path] of campus) {
      // Both rows of poles carry about half of what the plant in Southaven sends to the campus
      const half = /exit|rail|north/u.test(name) ? 0.5 : 1
      put(path, () => sites()[1].turbines * half)
    }
    const points: number[] = []
    let along = 0
    TO_CAMPUS.forEach(([e, n], i) => {
      if (i) along += Math.hypot(e - TO_CAMPUS[i - 1]![0], n - TO_CAMPUS[i - 1]![1])
      points.push(e, height(e, n) + 22, n, along)
    })
    this.routes.push({ from: count, to: count + TO_CAMPUS.length - 1, mw: (q) => q.colossus2, shown: 0, way: 1 })
    paths.push({ points, weight: 0 })
    count += TO_CAMPUS.length - 1
    const column = (e: number, n: number, node: number, mw: Route['mw']): void => {
      const c: Column = { e, n, foot: height(e, n), tall: 0, node, mw: 0 }
      this.columns.push(c)
      this.routes.push({ from: count, to: ++count, mw, shown: 0, way: 1, column: c })
      // Pulses climb it in half of the time between two of them
      paths.push({ points: [e, c.foot, n, 0, e, c.foot, n, SPAN / 2], weight: 0 })
    }
    file.net.nodes.forEach((q, i) => {
      if (q.weight) column(q.e, q.n, i, (state) => state.taken[i]!)
    })
    SITES.forEach(([e, n], i) => column(e, n, -1 - i, () => sites()[i]!.demand))
    this.field.set(paths)
    this.field.addTo(scene)
    this.field.mesh.name = 'grid routes'
  }

  update(f: Frame, state: GridState, renderer: WebGLRenderer): void {
    if (LENS.power.value <= 0) {
      this.field.mesh.visible = false
      this.fresh = true
      return
    }
    const g = this.field.mesh.geometry
    const style = g.getAttribute('aStyle') as InstancedBufferAttribute
    const ends = [g.getAttribute('aStart'), g.getAttribute('aEnd')] as InstancedBufferAttribute[]
    let moved = false
    let turned = false
    for (const r of this.routes) {
      const mw = r.mw(state)
      const next = this.fresh || f.still ? mw : damp(r.shown, mw, 3, f.dt)
      const way = next < 0 ? -1 : 1
      if (way !== r.way) {
        for (const a of ends) for (let i = r.from; i < r.to; i++) a.array[i * 4 + 3] = -a.array[i * 4 + 3]!
        r.way = way
        turned = true
      }
      if (!this.fresh && Math.abs(next - r.shown) < 0.05) continue
      r.shown = next
      moved = true
      if (r.column) {
        r.column.mw = next
        r.column.tall = next * YARD
        ends[1]!.array[r.from * 4 + 1] = r.column.foot + r.column.tall
        turned = true
        style.array[r.from * 2] = next > 0.5 ? 0.9 : -0.33
        continue
      }
      // A line without power stays as a dim thread; the glow grows with the square root, as the eye judges brightness
      const weight = -0.27 + 1.27 * Math.sqrt(Math.min(MOST, Math.abs(next) / FULL))
      for (let i = r.from; i < r.to; i++) style.array[i * 2] = weight
    }
    this.fresh = false
    if (moved) style.needsUpdate = true
    if (turned) for (const a of ends) a.needsUpdate = true
    // When the clock runs fast the pulses keep their pace, or they would only flicker
    const clock = (f.ms / 1000 / Math.max(1, Math.abs(f.rate))) % 86400
    this.field.update(clock, renderer.getDrawingBufferSize(this.size))
  }
}
