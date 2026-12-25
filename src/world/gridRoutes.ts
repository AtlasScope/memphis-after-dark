/**
 * The grid seen through the lens: every high voltage line glows as strongly as power runs through it, and pulses move the
 * way it runs. When a lever changes what a district or a data center draws, the glow moves to the other lines. A circle of
 * light lies where the electricity is used, round every station and both Colossus sites, all at one scale.
 */
import { InstancedBufferAttribute, Vector2, type Scene, type ShaderMaterial, type WebGLRenderer } from 'three'
import { clamp, damp } from '../core/math'
import type { GridState } from '../city/gridFlow'
import type { SitePower } from '../city/power'
import { POWER_COLOR } from '../city/powerChannel'
import { LENS } from '../render/globals'
import { PathField, type PathSpec } from '../render/Paths'
import { PondField } from '../render/Ponds'
import type { Frame } from './World'
import type { GridFile } from './grid.decode'

/** Megawatts at which a line has the usual width and glow; the strongest get about twice that. */
const FULL = 400
const MOST = 4
/** Width of the glow round a line that carries nothing much; PathField counts in half pixels. */
const WIDTH = 7.5
/** Square metres of the circles for every megawatt: three acres. */
const ACRES = 3 * 4046.86
const SPAN = 1500
/** Metres a second for the pulses. Real power crosses the county in a tenth of a millisecond. */
const SPEED = 240
/** The glow may leave the wires by this many metres. */
const OFF = 4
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

/** A circle of light round a place where electricity is used. */
export interface Pond {
  e: number
  n: number
  /** Level of the ground. */
  y: number
  /** Its radius, metres. */
  r: number
  /** Number of the station in the network, or -1 and -2 for Colossus 1 and 2. */
  node: number
  /** Megawatts, following the true ones within a second. */
  mw: number
}

/**
 * Leaves out the points of a path (east, up, north, metres along) that lie within `off` metres of the line without them:
 * a third of the pieces draws the same glow.
 */
export function straighten(p: readonly number[], off: number): number[] {
  const last = p.length / 4 - 1
  const keep = new Set([0, last])
  const todo = [[0, last]]
  for (let q = todo.pop(); q; q = todo.pop()) {
    const [a, b] = q as [number, number]
    const from = [p[a * 4]!, p[a * 4 + 1]!, p[a * 4 + 2]!] as const
    const d = from.map((v, k) => p[b * 4 + k]! - v)
    const long = d.reduce((n, v) => n + v * v, 0)
    let most = off
    let at = -1
    for (let i = a + 1; i < b; i++) {
      const w = from.map((v, k) => p[i * 4 + k]! - v)
      const t = long > 0 ? clamp(w.reduce((n, v, k) => n + v * d[k]!, 0) / long) : 0
      const h = Math.hypot(w[0]! - d[0]! * t, w[1]! - d[1]! * t, w[2]! - d[2]! * t)
      if (h > most) [most, at] = [h, i]
    }
    if (at < 0) continue
    keep.add(at)
    todo.push([a, at], [at, b])
  }
  return p.filter((_, i) => keep.has(i >> 2))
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
}

export class GridRoutes {
  private field = new PathField({ channel: 'power', color: POWER_COLOR, width: WIDTH, span: SPAN, speed: SPEED, steady: 0.42, even: true })
  private routes: Route[] = []
  readonly ponds: Pond[] = []
  private circles: PondField
  private size = new Vector2()
  private fresh = true

  /** `sites`: what both Colossus sites draw at the moment. */
  constructor(
    file: GridFile,
    height: (e: number, n: number) => number,
    private sites: () => readonly [SitePower, SitePower],
    scene: Scene,
  ) {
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
      const straight = straighten(points, OFF)
      const n = straight.length / 4 - 1
      this.routes.push({ from: count, to: count + n, mw, shown: 0, way: 1 })
      count += n
      paths.push({ points: straight, weight: 0 })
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
    file.net.nodes.forEach((q, i) => {
      if (q.weight) this.ponds.push({ e: q.e, n: q.n, y: height(q.e, q.n) + 2, r: 0, node: i, mw: 0 })
    })
    SITES.forEach(([e, n], i) => this.ponds.push({ e, n, y: height(e, n) + 2, r: 0, node: -1 - i, mw: 0 }))
    this.circles = new PondField(
      'power',
      POWER_COLOR,
      this.ponds.map((p) => [p.e, p.y, p.n]),
    )
    this.circles.mesh.name = 'grid ponds'
    scene.add(this.circles.mesh)
    this.field.set(paths)
    this.field.addTo(scene)
    this.field.mesh.name = 'grid routes'
  }

  update(f: Frame, state: GridState, renderer: WebGLRenderer): void {
    if (LENS.power.value <= 0) {
      this.field.mesh.visible = this.circles.mesh.visible = false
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
      // A line without power stays as a dim thread; the glow grows with the square root, as the eye judges brightness
      const weight = -0.27 + 1.27 * Math.sqrt(Math.min(MOST, Math.abs(next) / FULL))
      for (let i = r.from; i < r.to; i++) style.array[i * 2] = weight
    }
    this.ponds.forEach((p, i) => {
      const mw = p.node < 0 ? this.sites()[p.node === -1 ? 0 : 1].demand : state.taken[p.node]!
      const next = this.fresh || f.still ? mw : damp(p.mw, mw, 3, f.dt)
      if (!this.fresh && Math.abs(next - p.mw) < 0.02) return
      p.mw = next
      p.r = Math.sqrt((ACRES * next) / Math.PI)
      this.circles.set(i, p.r)
    })
    this.fresh = false
    if (moved) style.needsUpdate = true
    if (turned) for (const a of ends) a.needsUpdate = true
    // When the clock runs fast the pulses keep their pace, or they would only flicker
    const clock = (f.ms / 1000 / Math.max(1, Math.abs(f.rate))) % 86400
    const glow = this.field.mesh.material as ShaderMaterial
    glow.uniforms['uWidth']!.value = WIDTH * Math.max(1, renderer.getPixelRatio())
    this.field.update(clock, renderer.getDrawingBufferSize(this.size))
    this.circles.update((clock * SPEED) / SPAN)
  }
}
