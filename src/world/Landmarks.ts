/**
 * Buildings and structures modelled by hand, published by `save_area` in pipeline/mesh_format.py.
 *
 * Every area has one bundle with the shapes that make its silhouette and one with the fine work: railings, brackets,
 * the edges of letters. Fine work arrives when the camera comes close and dissolves again with distance.
 */
import type { Mesh, Ray } from 'three'
import { Vector3 } from 'three'
import type { Basis } from '../city/types'
import type { U } from '../render/globals'
import { solidMesh } from './Solid'
import type { MeshData } from '../workers/meshes.decode'
import type { Context, Frame, Pick, System } from './World'

/** One building as something to point at: an upright prism. */
export interface Landmark {
  id: string
  name: string
  detail: string
  basis?: Basis
  /** Plan as east, north. */
  ring: [number, number][]
  base: number
  top: number
}

interface MeshEntry {
  name: string
  /** East, up, north. */
  at: [number, number, number]
  /** Set on fine meshes: metres within which they are drawn. */
  near?: number
  shadow?: boolean
  reflect?: boolean
  doubleSided?: boolean
}

interface AreaFile {
  meshes: MeshEntry[]
  places: Landmark[]
  /** Metres from the area within which it loads at all. */
  reach?: number
}

interface Fine {
  mesh: Mesh
  center: Vector3
  radius: number
  near: number
  fade: U<number>
}

class Area {
  readonly center = new Vector3()
  private asked = [false, false]
  private fine: Fine[] = []
  private near = 0

  constructor(
    readonly name: string,
    readonly file: AreaFile,
    private ctx: Context,
  ) {
    for (const m of file.meshes) {
      this.center.x += m.at[0] / file.meshes.length
      this.center.z -= m.at[2] / file.meshes.length
      this.near = Math.max(this.near, m.near ?? 0)
    }
  }

  update(eye: Vector3, detail: number): void {
    const d = Math.hypot(eye.x - this.center.x, eye.z - this.center.z)
    if (!this.asked[0] && d < (this.file.reach ?? Infinity)) this.fetch(false)
    // A little early, so that detail is there by the time it can be seen.
    if (!this.asked[1] && this.near > 0 && d < this.near * detail + 900) this.fetch(true)
    for (const f of this.fine) {
      const far = f.near * detail
      const t = (far - Math.max(0, eye.distanceTo(f.center) - f.radius)) / (far * 0.18)
      f.fade.value = Math.min(1, Math.max(0, t))
      f.mesh.visible = t > 0
    }
  }

  private fetch(fine: boolean): void {
    this.asked[fine ? 1 : 0] = true
    const { loader, pool, engine } = this.ctx
    loader.add(`models/${this.name}${fine ? '.fine' : ''}.bin`, fine ? 6 : 1.5, async (r) => {
      const data = new Map((await pool.run<MeshData[]>('meshes', await r.arrayBuffer())).map((m) => [m.name, m]))
      for (const e of this.file.meshes) {
        if ((e.near !== undefined) !== fine) continue
        const d = data.get(e.name)
        if (!d) throw new Error(`${this.name} has no mesh called ${e.name}`)
        const fade = fine ? { value: 0 } : undefined
        const mesh = solidMesh(d, this.ctx, { shadow: e.shadow ?? !fine, reflect: e.reflect ?? !fine, doubleSided: e.doubleSided, fade })
        mesh.position.set(e.at[0], e.at[1], -e.at[2])
        engine.scene.add(mesh)
        if (!fade) continue
        const [x, y, z, radius] = d.sphere
        this.fine.push({ mesh, fade, radius, near: e.near!, center: new Vector3(x, y, z).add(mesh.position) })
      }
    })
  }
}

export class Landmarks implements System {
  readonly name = 'landmarks'
  private areas: Area[] = []
  private detail = 1

  async load(ctx: Context): Promise<void> {
    this.detail = ctx.quality.detail
    const base = ctx.loader.base + 'models/'
    const names = (await (await fetch(base + 'areas.json')).json()) as string[]
    const files = await Promise.all(names.map(async (n) => (await (await fetch(`${base}${n}.area.json`)).json()) as AreaFile))
    this.areas = files.map((f, i) => new Area(names[i]!, f, ctx))
  }

  update(frame: Frame): void {
    for (const a of this.areas) a.update(frame.camera.position, this.detail)
  }

  /** Every landmark that can be pointed at. */
  *all(): Generator<Landmark> {
    for (const a of this.areas) yield* a.file.places
  }

  pick(ray: Ray): Pick | null {
    let best: Landmark | null = null
    let near = Infinity
    for (const l of this.all()) {
      const t = hitPrism(ray, l)
      if (t >= near) continue
      near = t
      best = l
    }
    if (!best) return null
    return { title: best.name, detail: best.detail, basis: best.basis ?? 'reconstructed', at: ray.at(near, new Vector3()), distance: near }
  }
}

/** Distance along a ray to an upright prism, Infinity when it misses. Works for plans of any shape. */
export function hitPrism(ray: Ray, l: Pick2D): number {
  const { origin: o, direction: d } = ray
  let best = Infinity
  // The lid, seen from above.
  if (d.y < -1e-6 && o.y > l.top) {
    const t = (l.top - o.y) / d.y
    if (inside(l.ring, o.x + d.x * t, -(o.z + d.z * t))) best = t
  }
  for (let i = 0, j = l.ring.length - 1; i < l.ring.length; j = i++) {
    const [ax, an] = l.ring[j]!
    const [bx, bn] = l.ring[i]!
    // Solve o + d t = a + (b - a) s in plan.
    const ex = bx - ax
    const en = bn - an
    const det = d.x * en + d.z * ex
    if (Math.abs(det) < 1e-9) continue
    const px = ax - o.x
    const pn = an + o.z
    const t = (px * en - pn * ex) / det
    const s = Math.abs(ex) > Math.abs(en) ? (d.x * t - px) / ex : (-d.z * t - pn) / en
    if (t <= 0 || t >= best || s < 0 || s > 1) continue
    const y = o.y + d.y * t
    if (y >= l.base && y <= l.top) best = t
  }
  return best
}

type Pick2D = { ring: [number, number][]; base: number; top: number }

function inside(ring: [number, number][], e: number, n: number): boolean {
  let odd = false
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [ax, an] = ring[i]!
    const [bx, bn] = ring[j]!
    if (an > n !== bn > n && e < ((bx - ax) * (n - an)) / (bn - an) + ax) odd = !odd
  }
  return odd
}
