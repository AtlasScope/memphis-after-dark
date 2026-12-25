/**
 * Buildings and structures modelled by hand, published by `save_area` in pipeline/mesh_format.py.
 *
 * Every area has one bundle with the shapes that make its silhouette and one with the fine work: railings, brackets,
 * the edges of letters. Fine work arrives when the camera comes close and dissolves again with distance.
 */
import type { Mesh, Ray } from 'three'
import { Vector3, Vector4 } from 'three'
import { crowded, showLight, type ShowName } from '../city/gameNights'
import type { Basis } from '../city/types'
import { hash01 } from '../core/random'
import { localParts } from '../core/time'
import type { U } from '../render/globals'
import { LightField, TINT, WITH_LAMPS, WITH_POWER, type LightSpec } from '../render/Lights'
import { floodlights } from './Festive'
import { Fences } from './colossus/Fences'
import { Skaters, type Rink } from './Skaters'
import { readJson } from './loader'
import { solidMesh } from './Solid'
import type { MeshData } from '../workers/meshes.decode'
import type { Outline } from './landWindow'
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
  /** What lights its SHOW parts, see src/city/gameNights.ts. */
  show?: ShowName
  /** First hour of the day it is there and the hour it leaves, in Memphis: [17, 11] stays overnight. For fine meshes only. */
  hours?: [number, number]
  /** Only there while people have come for its `show`: they themselves in the stands, their cars on the roof. For fine meshes only. */
  during?: boolean
  /** Not drawn as a mesh: every corner is a small bulb of its colour that shines with so many candela. For fine meshes only. */
  bulbs?: number
}

interface AreaFile {
  meshes: MeshEntry[]
  places: Landmark[]
  /** Metres from the area within which it loads at all. */
  reach?: number
  /** Lamps too small for a mesh but seen from afar, red ones on roofs above all. They burn with the street lights. Places are east, up, north. */
  lamps?: { tint: keyof typeof TINT; candela: number; at: [number, number, number][] }[]
  /** First and last day it is there, month * 100 + day in Memphis: pictures of light at the holidays. For fine meshes only. */
  season?: [number, number]
  /** Paved and mown ground, where the undergrowth of Trees.ts must not grow. The map of the streets knows nothing of it. */
  kept?: Outline[]
  /** Chain link round building sites: metres high, corners along the ground as east, up, north. */
  fences?: { height: number; at: [number, number, number][] }[]
  /** An ice rink with people on it, whose shapes are in the fine bundle. */
  rink?: Rink
}

interface Fine {
  mesh: Mesh
  center: Vector3
  radius: number
  near: number
  fade: U<number>
  hours?: [number, number]
  during?: ShowName
}

/** Whether an hour of the day lies between two others; the first may be the later one. */
const within = (h: number, [a, b]: [number, number]) => (a < b ? h >= a && h < b : h >= a || h < b)

/** Strings of bulbs, some of which twinkle. */
function strings(d: MeshData, at: [number, number, number], candela: number): Mesh {
  const n = d.position.length >> 2
  const field = new LightField(n)
  const linear = (v: number) => (v <= 10 ? v / 3294.6 : ((v / 255 + 0.055) / 1.055) ** 2.4)
  field.begin()
  for (let i = 0; i < n; i++) {
    const [x, y, z] = [0, 1, 2].map((k) => d.origin[k]! + d.position[i * 4 + k]! * d.scale) as [number, number, number]
    const l: LightSpec = {
      x: x + at[0],
      y: y + at[1],
      z: z - at[2],
      size: 0.03,
      color: [linear(d.color[i * 4]!), linear(d.color[i * 4 + 1]!), linear(d.color[i * 4 + 2]!)],
      candela,
      power: WITH_POWER,
    }
    if (hash01(i, n) > 0.82) Object.assign(l, { period: 2.2 + 3 * hash01(i, 3), duty: 0.8, phase: hash01(i, 4) })
    field.add(l)
  }
  field.end()
  return field.mesh
}

class Area {
  readonly center = new Vector3()
  private asked = [false, false]
  private fine: Fine[] = []
  private near = 0
  private skaters?: Skaters
  /** Whether it is there at all at this time of the year. */
  open = true

  constructor(
    readonly name: string,
    readonly file: AreaFile,
    private ctx: Context,
    private shows: Map<ShowName, U<Vector4>>,
  ) {
    for (const m of file.meshes) {
      if (m.show && !shows.has(m.show)) shows.set(m.show, { value: new Vector4(1, 1, 1, 0) })
      this.center.x += m.at[0] / file.meshes.length
      this.center.z -= m.at[2] / file.meshes.length
      this.near = Math.max(this.near, m.near ?? 0)
    }
    // An area of fine meshes alone has no main bundle.
    this.asked[0] = file.meshes.every((m) => m.near !== undefined)
  }

  update(frame: Frame, detail: number, day: number, hour: number, full: ReadonlySet<ShowName>): void {
    const s = this.file.season
    const eye = frame.camera.position
    // A last day before the first one lies in the next year.
    this.open = !s || (s[0] <= s[1] ? day >= s[0] && day <= s[1] : day >= s[0] || day <= s[1])
    this.skaters?.update(frame, detail, this.open && within(hour, this.file.rink!.hours))
    if (!this.open) {
      for (const f of this.fine) f.mesh.visible = false
      return
    }
    const d = Math.hypot(eye.x - this.center.x, eye.z - this.center.z)
    if (!this.asked[0] && d < (this.file.reach ?? Infinity)) this.fetch(false)
    // A little early, so that detail is there by the time it can be seen.
    if (!this.asked[1] && this.near > 0 && d < this.near * detail + 900) this.fetch(true)
    for (const f of this.fine) {
      const far = f.near * detail
      const t = (far - Math.max(0, eye.distanceTo(f.center) - f.radius)) / (far * 0.18)
      f.fade.value = Math.min(1, Math.max(0, t))
      f.mesh.visible = t > 0 && (!f.hours || within(hour, f.hours)) && (!f.during || full.has(f.during))
    }
  }

  private fetch(fine: boolean): void {
    this.asked[fine ? 1 : 0] = true
    const { loader, pool, engine } = this.ctx
    loader.add(`models/${this.name}${fine ? '.fine' : ''}.bin`, fine ? 6 : 1.5, async (r) => {
      const data = new Map((await pool.run<MeshData[]>('meshes', await r.arrayBuffer(), { far: !fine })).map((m) => [m.name, m]))
      for (const e of this.file.meshes) {
        if ((e.near !== undefined) !== fine) continue
        const d = data.get(e.name)
        if (!d) throw new Error(`${this.name} has no mesh called ${e.name}`)
        const fade = fine ? { value: 0 } : undefined
        const mesh = e.bulbs
          ? strings(d, e.at, e.bulbs)
          : solidMesh(d, this.ctx, { shadow: e.shadow ?? !fine, reflect: e.reflect ?? !fine, doubleSided: e.doubleSided, fade, show: e.show && this.shows.get(e.show) })
        mesh.name = e.name
        if (!e.bulbs) mesh.position.set(e.at[0], e.at[1], -e.at[2])
        engine.scene.add(mesh)
        if (!fade) continue
        const [x, y, z, radius] = d.sphere
        this.fine.push({ mesh, fade, radius, near: e.near!, hours: e.hours, during: e.during ? e.show : undefined, center: new Vector3(x + e.at[0], y + e.at[1], z - e.at[2]) })
      }
      const { rink } = this.file
      if (fine && rink) this.skaters = new Skaters(data, rink, this.ctx)
    })
  }
}

export class Landmarks implements System {
  readonly name = 'landmarks'
  private areas: Area[] = []
  /** Kept ground of all areas with its limits: west, south, east, north. */
  private grounds: { rings: Outline; box: [number, number, number, number] }[] = []
  private shows = new Map<ShowName, U<Vector4>>()
  /** The programmes that have an audience at the moment. */
  private full = new Set<ShowName>()
  private ctx!: Context
  private detail = 1
  private quarter = NaN
  private day = 0
  private clock = 0

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    this.detail = ctx.quality.detail
    const base = ctx.loader.base + 'models/'
    const names = await readJson<string[]>(base + 'areas.json')
    // One area that cannot be read must not take all the others with it.
    const read = async (name: string): Promise<Area[]> => {
      try {
        return [new Area(name, await readJson<AreaFile>(`${base}${name}.area.json`), ctx, this.shows)]
      } catch (e) {
        console.error(`${name} is missing`, e)
        return []
      }
    }
    this.areas = (await Promise.all(names.map(read))).flat()
    const files = this.areas.map((a) => a.file)
    this.grounds = files
      .flatMap((f) => f.kept ?? [])
      .filter((rings) => rings[0]?.length)
      .map((rings) => {
        const [e, n] = [0, 1].map((k) => rings[0]!.filter((_, i) => i % 2 === k)) as [number[], number[]]
        return { rings, box: [Math.min(...e), Math.min(...n), Math.max(...e), Math.max(...n)] }
      })
    const lamps = files.flatMap((f) => f.lamps ?? [])
    const points = new LightField(
      lamps.reduce((n, l) => n + l.at.length, 0),
      false,
    )
    points.begin()
    for (const l of lamps) for (const [x, y, north] of l.at) points.add({ x, y, z: -north, size: 0.15, color: TINT[l.tint], candela: l.candela, power: WITH_LAMPS })
    points.end()
    ctx.engine.scene.add(points.mesh)
    const fences = files.flatMap((f) => f.fences ?? [])
    if (!fences.length) return
    // The veil of wire that Colossus uses, in its units of 5 cm on plan and 1 cm in height.
    const link = new Fences(
      {
        sites: [{ name: 'one', origin: [0, 0] }],
        fences: fences.map((f) => ({ site: 'one', phase: '', height: f.height, at: f.at.flatMap(([e, up, n]) => [e * 20, up * 100, n * 20]) })),
      },
      ctx,
    )
    link.mesh.name = 'landmarks.fences'
  }

  update(frame: Frame): void {
    const quarter = Math.floor(frame.ms / 900000)
    if (quarter !== this.quarter) {
      const p = localParts(frame.ms)
      this.quarter = quarter
      this.day = p.month * 100 + p.day
      this.clock = p.hour + p.minute / 60
    }
    if (this.shows.size) {
      const { ballpark, stadium } = floodlights(localParts(frame.ms))
      const { event } = this.ctx.city.levers
      this.full.clear()
      for (const [name, u] of this.shows) {
        const floodlit = name === 'stadium' ? stadium : ballpark
        u.value.set(...showLight(name, frame.ms, frame.light.lamps, floodlit, event))
        if (crowded(name, frame.ms, floodlit, event)) this.full.add(name)
      }
    }
    for (const a of this.areas) a.update(frame, this.detail, this.day, this.clock, this.full)
  }

  /** Paved and mown ground of these places within `reach` of a point to each side. */
  *kept(east: number, north: number, reach: number): Generator<Outline> {
    for (const { rings, box } of this.grounds) if (box[0] < east + reach && box[2] > east - reach && box[1] < north + reach && box[3] > north - reach) yield rings
  }

  /** Every landmark that can be pointed at. */
  *all(): Generator<Landmark> {
    for (const a of this.areas) yield* a.file.places
  }

  pick(ray: Ray): Pick | null {
    let best: Landmark | null = null
    let near = Infinity
    for (const a of this.areas) {
      if (!a.open) continue
      for (const l of a.file.places) {
        const t = hitPrism(ray, l)
        if (t >= near) continue
        near = t
        best = l
      }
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
