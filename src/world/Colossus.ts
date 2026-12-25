/**
 * The three Colossus sites: the first data centre in the former Electrolux factory on Paul R. Lowry Road, the second one on
 * Tulane Road with its halls and yards on both sides of the state line, and the power plant that feeds it in Southaven.
 *
 * Nothing of this is loaded until the camera comes within a few kilometres. Everything grows with the date: see
 * src/city/colossus.ts for what stood when, pipeline/models/colossus for the models.
 */
import { BufferAttribute, BufferGeometry, Mesh, Sphere, Vector3 } from 'three'
import type { Ray } from 'three'
import { airAt, parked, standing } from '../city/colossus'
import type { City } from '../city/City'
import { clamp } from '../core/math'
import { G, type U } from '../render/globals'
import { LightField, WITH_LAMPS } from '../render/Lights'
import { castShadow, LAYER_REFLECT } from '../render/Shadows'
import type { MeshData } from '../workers/meshes.decode'
import { between, BOXES, BROAD, broad, whole } from './colossus/casters'
import { Copies, Rotors } from './colossus/Copies'
import { Fences } from './colossus/Fences'
import { Fleet } from './colossus/Fleet'
import { Rounds } from './colossus/Rounds'
import type { Manifest, SiteEntry, SiteName, TextEntry, ZoneEntry } from './colossus/manifest'
import { PastGround, type PastIndex } from './colossus/pastGround'
import { plantMaterials } from './colossus/plant'
import { View } from './colossus/view'
import type { Ground } from './ground'
import { hitPrism } from './Landmarks'
import { readJson } from './loader'
import { loadBundle } from './Solid'
import type { Context, Frame, Pick, System } from './World'

/** Metres from the edge of a site within which it is fetched, and within which it is drawn. */
const FETCH = 9500
const DRAW = 13500
/** The camera must move this far before the choice between full and plain models is made again. */
const STEP = 4

function geometry(d: MeshData): BufferGeometry {
  const g = new BufferGeometry()
  const pos = new BufferAttribute(d.position, 4)
  g.setAttribute('position', pos)
  g.setAttribute('aPos', pos)
  g.setAttribute('aNrm', new BufferAttribute(d.normal, 4, true))
  g.setAttribute('aCol', new BufferAttribute(d.color, 4, true))
  g.setAttribute('aGlow', new BufferAttribute(d.glow, 4))
  g.setAttribute('aUv', new BufferAttribute(d.uv, 2))
  g.setIndex(new BufferAttribute(d.index, 1))
  g.boundingSphere = new Sphere(new Vector3(d.sphere[0], d.sphere[1], d.sphere[2]), d.sphere[3] * 1.05 + 40)
  return g
}

interface Zone {
  mesh: Mesh
  entry: ZoneEntry
  fade: U<number>
}

/** One site: its mesh for any distance, its zones of detail, its machines. */
class Site {
  readonly center: Vector3
  readonly radius: number
  readonly stand: U<Float32Array>
  private asked = [false, false]
  private whole?: Mesh
  private zones: Zone[] = []
  grown: number[] = []
  /** Distance from the camera to the edge of the site. */
  edge = Infinity

  constructor(
    readonly entry: SiteEntry,
    readonly fleet: Fleet,
    private ctx: Context,
  ) {
    this.stand = { value: new Float32Array(entry.phases.length).fill(1) }
    this.center = new Vector3()
    for (const z of entry.zones) this.center.add(new Vector3(z.at[0], z.at[1], -z.at[2]).divideScalar(entry.zones.length))
    this.radius = Math.max(...entry.zones.map((z) => Math.hypot(z.at[0] - this.center.x, -z.at[2] - this.center.z) + z.radius * 0.7))
  }

  private place(d: MeshData, fade?: U<number>): Mesh {
    const { tier, highShadows, shadowSize } = this.ctx.quality
    const { main, cast } = plantMaterials(this.ctx, [...d.origin, d.scale], { stand: this.stand, fade })
    const g = geometry(d)
    const mesh = new Mesh(g, main)
    mesh.name = d.name
    mesh.position.set(this.entry.origin[0], 0, -this.entry.origin[1])
    mesh.renderOrder = fade ? 23 : 20
    mesh.onBeforeRender = () => whole(g) // which its shadow, made of the same triangles, may have left at nothing
    if (!fade) {
      if (tier !== 'low') mesh.layers.enable(LAYER_REFLECT)
      between(castShadow(mesh, cast), shadowSize, 0, BROAD)
      const wide = castShadow(mesh, cast)
      wide.geometry = broad(g, d.scale, 1)
      between(wide, shadowSize, BROAD, Infinity)
    } else if (highShadows) between(castShadow(mesh, cast, false), shadowSize, 0, BOXES)
    this.ctx.engine.scene.add(mesh)
    return mesh
  }

  update(eye: Vector3, detail: number): void {
    this.edge = Math.max(0, Math.hypot(eye.x - this.center.x, eye.z - this.center.z, Math.max(0, eye.y - this.center.y)) - this.radius)
    const { name } = this.entry
    if (!this.asked[0] && this.edge < FETCH) {
      this.asked[0] = true
      void loadBundle(this.ctx, `models/colossus.${name}.bin`, 3).then((m) => {
        this.whole = this.place(m.get(this.entry.main)!)
      })
    }
    // A little early, so that detail is there by the time it can be seen
    if (!this.asked[1] && this.edge < 1500) {
      this.asked[1] = true
      void loadBundle(this.ctx, `models/colossus.${name}.fine.bin`, 6).then((m) => {
        for (const entry of this.entry.zones) {
          const fade = { value: 0 }
          const mesh = this.place(m.get(entry.name)!, fade)
          mesh.visible = false
          this.zones.push({ entry, fade, mesh })
        }
      })
    }
    const seen = this.edge < DRAW
    if (this.whole) this.whole.visible = seen
    this.fleet.show(this.edge, detail, seen)
    for (const { entry, fade, mesh } of this.zones) {
      const far = entry.near * detail
      const [x, y, n] = entry.at
      const d = Math.max(0, Math.hypot(eye.x - x, eye.y - y, eye.z + n) - entry.radius)
      fade.value = clamp((far - d) / (far * 0.18))
      mesh.visible = fade.value > 0
    }
  }

  /** Sets how much of each phase stands. */
  date(ms: number): void {
    this.entry.phases.forEach((p, i) => (this.stand.value[i] = standing(p, ms)))
    this.grown = this.fleet.phases.map((p) => standing(p, ms))
  }
}

export class Colossus implements System {
  readonly name = 'colossus'
  private ctx!: Context
  private asked = false
  private todo: (() => void)[] = []
  private manifest?: Manifest
  private sites: Site[] = []
  private copies = new Map<string, Copies>()
  private view = new View()
  private rotors: Rotors | null = null
  private lamps?: LightField
  private fences?: Fences
  private rounds?: Rounds
  private past: PastGround | null = null
  private open: U<number> = { value: 1 / 90 }
  private at = new Vector3(1e9, 0, 0)
  private minute = NaN
  private share = 0.6
  private ms = 0

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    // Known from the start: the ground is seen from far away, long before anything else here is fetched
    try {
      this.past = new PastGround(await readJson<PastIndex>(ctx.loader.base + 'colossus/ground/index.json'))
    } catch (e) {
      console.warn('The sites keep the ground of today at every date', e)
    }
  }

  settled(): boolean {
    return !this.todo.length
  }

  update(frame: Frame): void {
    const eye = frame.camera.position
    this.ms = frame.ms
    this.ground(frame.ms)
    if (!this.asked) {
      // Middle between the sites; the nearest edge is what counts, so this only saves asking for the list downtown
      const d = Math.min(Math.hypot(eye.x + 8750, eye.z - 9400), Math.hypot(eye.x - 2000, eye.z - 17300))
      if (d > FETCH + 1200) return
      this.asked = true
      this.fetch()
    }
    if (!this.manifest) return
    for (let k = frame.still ? this.todo.length : 1; k > 0; k--) this.todo.shift()?.()
    const { detail } = this.ctx.quality
    for (const s of this.sites) s.update(eye, detail)
    // A still shows what an eye would: a hundredth of a second. When time runs fast, more of it passes.
    this.open.value = Math.min(4, Math.max(1, Math.abs(frame.rate)) / 90)

    const minute = Math.floor(frame.ms / 60000)
    const later = minute !== this.minute
    if (later) {
      this.minute = minute
      this.date(frame.ms, this.ctx.city)
    }
    if (later || eye.distanceToSquared(this.at) > STEP * STEP) this.choose(eye, detail, later)
    this.view.from(frame.camera)
    for (const c of this.copies.values()) c.show(this.view)
    this.rounds?.update(frame.ms, eye, detail, G.uLampOn.value)
  }

  /** Before the pads, roads and yards of today, older pictures of the ground. */
  private ground(ms: number): void {
    const ortho = this.past && this.ctx.world?.get<Ground>('ground')?.ortho
    if (!ortho) return
    ortho.dated ??= this.past!.file
    if (this.past!.date(ms)) ortho.renew()
  }

  /** What depends on the date and the hour. */
  private date(ms: number, city: City): void {
    this.share = clamp(0.45 + (airAt(ms, city.levers).celsius - 5) / 35, 0.3, 1)
    for (const s of this.sites) s.date(ms)
    const f = this.fences
    f?.phases.forEach((p, i) => (f.stand.value[i] = standing(p, ms)))
    this.rounds?.date(
      (p) => standing(p, ms),
      (s) => this.busy(s),
    )
    this.light(ms)
  }

  /** Share of the parking places taken: Colossus 1 is run by few people at night, at the building sites the work goes on. */
  private busy(site: SiteName): number {
    return parked(this.ms, site !== 'one')
  }

  private choose(eye: Vector3, detail: number, dated: boolean): void {
    this.at.copy(eye)
    for (const c of this.copies.values()) c.begin()
    this.rotors?.begin()
    for (const s of this.sites) if (s.fleet.due(s.edge, dated)) s.fleet.choose(eye, detail, s.grown, this.busy(s.entry.name), this.copies, this.rotors, this.share)
    this.rotors?.end()
  }

  private fetch(): void {
    this.ctx.loader.add('colossus/sites.json', 2, async (r) => {
      const m = (await r.json()) as Manifest
      this.manifest = m
      this.sites = m.sites.map((s) => new Site(s, new Fleet(s, m.groups, m.units, this.ctx), this.ctx))
      this.fences = new Fences(m, this.ctx)
      this.lamps = new LightField(m.lamps.rows.length * 2 + 8, false, false, 'power')
      this.ctx.engine.scene.add(this.lamps.mesh)
      void loadBundle(this.ctx, 'models/colossus.units.bin', 4).then((models) => {
        const { scene } = this.ctx.engine
        for (const name of Object.keys(m.units)) {
          const n = this.sites.reduce((a, s) => a + (s.fleet.counts().get(name) ?? 0), 0)
          const model = models.get(name)
          if (!n || !model) continue
          const c = new Copies(model, n, this.ctx)
          this.copies.set(name, c)
          scene.add(c.mesh)
        }
        this.rounds = new Rounds(m.routes ?? [], models, this.ctx)
        this.rotors = new Rotors(this.ctx.quality.detail < 0.6 ? 900 : 4000, this.ctx, this.open)
        scene.add(this.rotors.mesh)
        // One mesh in every frame: all six at once would hold up a phone
        const eye = this.ctx.engine.camera.position
        const nearest = [...this.sites].sort((a, b) => a.center.distanceTo(eye) - b.center.distanceTo(eye))
        this.todo = nearest.flatMap((s) => [false, true].map((near) => () => s.fleet.build(models, near)))
        this.minute = NaN
      })
      this.minute = NaN
    })
  }

  /** Points of light: the glare of the fittings. What they throw on the ground is in the light maps of the city. */
  private light(ms: number): void {
    const f = this.lamps
    const m = this.manifest
    if (!f || !m) return
    f.begin()
    for (const [site, phase, k, x, y, n, turn] of m.lamps.rows) {
      if (standing(phase, ms) < 0.5) continue
      const kind = m.lamps.kinds[k]!
      const origin = m.sites.find((s) => s.name === site)!.origin
      const a = (turn / 180) * Math.PI
      const flat = Math.sqrt(1 - kind.down * kind.down)
      const twin = kind.name === 'pole_twin' ? [-0.86, 0.86] : [0]
      for (const side of twin)
        f.add({
          x: origin[0] + x / 20 + side * Math.cos(a),
          y: y / 100,
          z: -(origin[1] + n / 20) + side * Math.sin(a),
          size: kind.size,
          color: kind.color,
          candela: kind.candela,
          dir: kind.cone > -1 ? [Math.sin(a) * flat, -kind.down, -Math.cos(a) * flat] : undefined,
          cone: kind.cone,
          spill: kind.spill,
          power: WITH_LAMPS,
        })
    }
    f.end()
  }

  /** The words for a place at the present date, or null when there was nothing yet. */
  private words(t: TextEntry): boolean {
    const day = new Date(this.ms).toISOString().slice(0, 10)
    return (!t.since || day >= t.since) && (!t.until || day < t.until)
  }

  pick(ray: Ray): Pick | null {
    const m = this.manifest
    if (!m) return null
    let best: TextEntry | null = null
    let near = Infinity
    for (const p of m.places) {
      const t = hitPrism(ray, p)
      if (t >= near || !this.words(m.texts[p.text]!)) continue
      near = t
      best = m.texts[p.text]!
    }
    for (const s of this.sites) {
      if (s.edge > 6000) continue
      const h = s.fleet.hit(ray.origin, ray.direction, s.grown, this.busy(s.entry.name), m.texts)
      if (!h || h.distance > near + 1) continue
      near = h.distance
      best = m.texts[h.member.text]!
    }
    if (!best) return null
    return { title: best.title, detail: best.detail, basis: best.basis, channel: 'power', at: ray.at(near, new Vector3()), distance: near }
  }
}
