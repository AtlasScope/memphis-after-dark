/**
 * All machines, vehicles and lamp posts of one site.
 *
 * Each is drawn in one of three ways: as a full model near the camera, as a plain one up to about a kilometre, as little
 * more than a box beyond. The two plainer ones are merged into a mesh for the whole site; a small texture says which of its
 * members to leave out, because a full model stands in their place or because they were not there yet on that day.
 */
import { DataTexture, Mesh, RGBAFormat, UnsignedByteType, type Vector3 } from 'three'
import { hash01 } from '../../core/random'
import { castShadow } from '../../render/Shadows'
import type { MeshData } from '../../workers/meshes.decode'
import type { Context } from '../World'
import { between, BOXES } from './casters'
import type { Copies, Machine, Rotors } from './Copies'
import type { GroupEntry, SiteEntry, TextEntry, UnitEntry } from './manifest'
import { merge, narrow, type Joined, type Placed } from './merge'
import { plantMaterials } from './plant'

interface Member extends Machine {
  unit: string
  info: UnitEntry
  /** Index into `phases`, and how far that phase must have grown for this one to stand. */
  phase: number
  need: number
  /** Parked vehicles: how busy the lot must be, or -1. */
  rank: number
  text: number
  cos: number
  sin: number
}

const PLAIN: readonly [number, number, number] = [0.5, 0.5, 0.5]
/** Metres from the edge of the site within which the plain models replace the boxes. */
const PLAIN_REACH = 1300
/** Metres from the edge of the site beyond which no machine is drawn in full. */
const FULL_REACH = 2500

export class Fleet {
  readonly members: Member[] = []
  readonly phases: string[]
  private near?: Mesh
  private far?: Mesh
  private boxes?: Joined
  private shown: DataTexture
  private bytes: Uint8Array
  private count: Map<string, number> = new Map()
  /** Whether the camera was within FULL_REACH when the machines were last chosen. */
  private close = false

  constructor(
    readonly site: SiteEntry,
    groups: readonly GroupEntry[],
    units: Record<string, UnitEntry>,
    private ctx: Context,
  ) {
    const mine = groups.filter((g) => g.site === site.name)
    this.phases = [...new Set(mine.map((g) => g.phase))]
    for (const [k, g] of mine.entries()) {
      const n = g.at.length / 4
      const info = units[g.unit]!
      this.count.set(g.unit, (this.count.get(g.unit) ?? 0) + n)
      for (let i = 0; i < n; i++) {
        const heading = (g.at[i * 4 + 3]! / 1800) * Math.PI
        this.members.push({
          unit: g.unit,
          info,
          phase: this.phases.indexOf(g.phase),
          need: g.order ? g.order[i]! / 1000 : (i + 0.5) / n,
          rank: g.rank ? (g.rank[i]! + 0.5) / 256 : -1,
          text: g.text ?? -1,
          x: site.origin[0] + g.at[i * 4]! / 20,
          y: g.at[i * 4 + 1]! / 100,
          z: -(site.origin[1] + g.at[i * 4 + 2]! / 20),
          heading,
          cos: Math.cos(heading),
          sin: Math.sin(heading),
          scale: g.scale ?? 1,
          paint: g.tint && g.paints ? g.paints[g.tint[i]!]! : PLAIN,
          seed: hash01(i + 1, k + 7, site.name.length),
        })
      }
    }
    // From north to south, so that whoever stands in the middle needs only a piece of the list: see `narrow`
    this.members.sort((a, b) => a.z - b.z)
    const rows = Math.max(1, Math.ceil(this.members.length / 64))
    this.bytes = new Uint8Array(64 * rows * 4)
    this.shown = new DataTexture(this.bytes, 64, rows, RGBAFormat, UnsignedByteType)
    this.shown.needsUpdate = true
  }

  /** How many of each unit this site has at most. */
  counts(): ReadonlyMap<string, number> {
    return this.count
  }

  /** Builds one of the two merged meshes: the boxes for far, or then the plain models for near. */
  build(models: ReadonlyMap<string, MeshData>, near: boolean): void {
    if (!this.members.length) return
    const list: Placed[] = this.members.map((m) => {
      const model = (near ? undefined : models.get(`${m.unit}.block`)) ?? models.get(`${m.unit}.far`)
      if (!model) throw new Error(`No plain model of ${m.unit}`)
      return { model, x: m.x, y: m.y, z: m.z, heading: m.heading, scale: m.scale, paint: m.paint }
    })
    const { main, cast } = plantMaterials(this.ctx, [0, 0, 0, 1], { shown: this.shown })
    const joined = merge(list)
    const mesh = new Mesh(joined.geometry, main)
    mesh.name = `colossus.${this.site.name}.${near ? 'fleet' : 'blocks'}`
    mesh.renderOrder = 24
    const { shadowSize } = this.ctx.quality
    mesh.onBeforeRender = (_renderer, _scene, camera) => narrow(joined, camera)
    const { boxes } = this
    between(castShadow(mesh, cast, false), shadowSize, 0, near && boxes ? BOXES : Infinity, (camera) => narrow(joined, camera))
    if (near && boxes) {
      const shadow = castShadow(mesh, cast, false)
      shadow.geometry = boxes.geometry
      between(shadow, shadowSize, BOXES, Infinity, (camera) => narrow(boxes, camera))
    }
    mesh.visible = false // only now, or the shadow would be a copy of something hidden and stay so
    this.ctx.engine.scene.add(mesh)
    if (near) this.near = mesh
    else {
      this.far = mesh
      this.boxes = joined
    }
  }

  /** Shows the right one of the two merged meshes. `edge` is the distance from the camera to the edge of the site. */
  show(edge: number, detail: number, visible: boolean): void {
    const plain = edge < PLAIN_REACH * Math.max(0.6, detail)
    if (this.near) this.near.visible = visible && plain
    if (this.far) this.far.visible = visible && !plain
  }

  /**
   * Whether `choose` has to be called. From afar all machines are plain, which has to be said only once after a jump from their
   * midst, and again for every new date.
   */
  due(edge: number, dated: boolean): boolean {
    const before = this.close
    this.close = edge < FULL_REACH
    return this.close || before || dated
  }

  /**
   * Chooses how each member is drawn, for a camera at `eye`. `grown` is how much of each phase stands, `busy` the share of
   * parking places taken.
   */
  choose(eye: Vector3, detail: number, grown: readonly number[], busy: number, copies: ReadonlyMap<string, Copies>, rotors: Rotors | null, share: number): void {
    const { bytes, members } = this
    for (let k = 0; k < members.length; k++) {
      const m = members[k]!
      const g = grown[m.phase]!
      const stands = m.rank >= 0 ? g > 0.5 && m.rank < busy : m.need < g
      const dx = m.x - eye.x
      const dy = m.y - eye.y
      const dz = m.z - eye.z
      const d2 = dx * dx + dy * dy + dz * dz
      const near = m.info.near * detail
      const full = stands && d2 < near * near
      if (full) copies.get(m.unit)?.add(m)
      bytes[k * 4] = stands && !full ? 255 : 0
      bytes[k * 4 + 1] = stands ? 255 : 0
      if (!stands || !rotors || !m.info.fans) continue
      for (const f of m.info.fans) {
        const r = f[3]! * m.scale
        // A wheel is worth drawing while its blades are wider than a pixel or two
        const reach = r * 420 * detail
        if (d2 > reach * reach) break
        const x = f[0]! * m.scale
        const z = f[2]! * m.scale
        const y = f[1]! * m.scale
        const own = hash01(k + 1, Math.round(x * 100) + 5000, Math.round(z * 100) + 5000)
        const runs = own < share
        rotors.add(m.x + x * m.cos - z * m.sin, m.y + y, m.z + x * m.sin + z * m.cos, r, runs ? f[4]! * (0.94 + 0.12 * m.seed) : 0, f[5]!, own, y)
      }
    }
    this.shown.needsUpdate = true
  }

  stands(m: Member, grown: readonly number[], busy: number): boolean {
    const g = grown[m.phase]!
    return m.rank >= 0 ? g > 0.5 && m.rank < busy : m.need < g
  }

  /** The nearest machine a ray meets, as boxes turned with their machines. */
  hit(o: Vector3, d: Vector3, grown: readonly number[], busy: number, texts: readonly TextEntry[]): { member: Member; distance: number } | null {
    let best: Member | null = null
    let far = Infinity
    for (const m of this.members) {
      if (m.text < 0 || !texts[m.text] || !this.stands(m, grown, busy)) continue
      const [sx, sy, sz] = m.info.size
      const s = m.scale
      const ox = o.x - m.x
      const oz = o.z - m.z
      // Into the frame of the machine
      const px = ox * m.cos + oz * m.sin
      const pz = -ox * m.sin + oz * m.cos
      const vx = d.x * m.cos + d.z * m.sin
      const vz = -d.x * m.sin + d.z * m.cos
      let a = 0
      let b = far
      for (const [p, v, lo, hi] of [
        [px, vx, -sx * s, sx * s],
        [o.y - m.y, d.y, m.info.low * s, sy * s],
        [pz, vz, -sz * s, sz * s],
      ] as const) {
        if (Math.abs(v) < 1e-9) {
          if (p < lo || p > hi) a = Infinity
          continue
        }
        const t0 = (lo - p) / v
        const t1 = (hi - p) / v
        a = Math.max(a, Math.min(t0, t1))
        b = Math.min(b, Math.max(t0, t1))
      }
      if (a > b || a <= 0 || a >= far) continue
      far = a
      best = m
    }
    return best && { member: best, distance: far }
  }
}
