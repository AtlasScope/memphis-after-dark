/**
 * The posts, close to the camera. All kinds go into one mesh that is filled again as the camera moves on, so that a whole
 * street of lamps is one draw call (and one more in each shadow map).
 */
import { Sphere, Vector3, type BufferAttribute, type Mesh } from 'three'
import { smoothstep } from '../core/math'
import type { MeshData } from '../workers/meshes.decode'
import { glassColour, type LampKind, type Lamps } from './lights.decode'
import { solidMesh } from './Solid'
import type { Context } from './World'

interface Model {
  count: number
  position: Float32Array
  normal: Float32Array
  color: Uint8Array
  glow: Uint8Array
  uv: Uint16Array
  index: Uint16Array | Uint32Array
}

/** Undoes the packing of a bundle, so that posts can be turned. */
function open(d: MeshData): Model {
  const count = d.position.length / 4
  const position = new Float32Array(count * 3)
  const normal = new Float32Array(count * 3)
  for (let i = 0; i < count; i++) {
    for (let k = 0; k < 3; k++) position[i * 3 + k] = d.position[i * 4 + k]! * d.scale + d.origin[k]!
    let x = d.normal[i * 4]! / 127
    let z = d.normal[i * 4 + 1]! / 127
    const y = 1 - Math.abs(x) - Math.abs(z)
    const t = Math.max(-y, 0)
    x += x >= 0 ? -t : t
    z += z >= 0 ? -t : t
    const l = Math.hypot(x, y, z) || 1
    normal.set([x / l, y / l, z / l], i * 3)
  }
  return { count, position, normal, color: d.color, glow: d.glow, uv: d.uv, index: d.index }
}

/** A quarter of a kcd/m2 in the code of the mesh format: burnt out in any night picture. The light in the glass is that of the sprite in front of it, and more would turn its halo white. */
const GLASS = 187
const srgb = (x: number): number => (x <= 0.0031308 ? x * 12.92 : 1.055 * x ** (1 / 2.4) - 0.055)

/** Something that stands on certain evenings: name of the model, foot and direction as for a lamp. */
export interface Extra {
  name: string
  e: number
  n: number
  y: number
  az: number
}

export interface PostOptions {
  /** Metres around the camera that are filled, and how far it may move before that is done again. */
  reach: number
  stride: number
  /** Metres per step of the packed positions. */
  step: number
  corners: number
  /** Masts and towers, or everything else. */
  tall: boolean
  /** Shows only what a long lens brings closer: the posts in the picture that stand beyond those of this other set. */
  beyond?: LampPosts
}

const TALL = new Set(['highmast', 'yardmast', 'mast', 'tower'])
/** Magnification from which a lens counts as long. */
const LONG = 1.3

export class LampPosts {
  readonly mesh: Mesh
  /** Posts standing at the moment. */
  count = 0
  /** Where they end: at the reach, or before it when there is no more room. */
  edge = 0
  /** Goes up whenever they are chosen again. */
  filled = 0
  /**
   * What burns. `dead` is the share of the city's lamps that are out of order: their glass stays dark. `led` is the share of
   * its lamps that are LED, `old` that of private lamps that are not. By day the glass has its own colour.
   */
  readonly burn = { dead: 0, led: 1, old: 0, night: false }
  private models: (Model | null)[]
  private byName = new Map<string, Model>()
  private wood: Model | null
  private roof: Model | null
  private extras: readonly Extra[] = []
  private data: MeshData
  private at = new Vector3(1e9, 0, 0)
  private look = new Vector3()
  private lens = 1
  private long = false
  private half = 0
  private follows = -1
  private shown = 0
  private found: { i: number; d: number }[] = []

  constructor(
    ctx: Context,
    bundle: Map<string, MeshData>,
    private lamps: Lamps,
    private kinds: LampKind[],
    readonly o: PostOptions,
  ) {
    const get = (name: string) => (bundle.has(name) && TALL.has(name) === o.tall ? open(bundle.get(name)!) : null)
    this.wood = get('cobra_wood')
    this.roof = get('canopy_roof')
    this.models = kinds.map((k) => (k.name === 'yard' ? this.wood : get(k.name)))
    if (!o.tall) for (const name of ['holiday_tree', 'stage']) if (bundle.has(name)) this.byName.set(name, open(bundle.get(name)!))
    const n = o.corners
    const half = 32767 * o.step
    this.data = {
      name: o.tall ? 'lamp masts' : 'lamp posts',
      origin: [-half, -half, -half],
      scale: o.step,
      position: new Uint16Array(n * 4),
      normal: new Int8Array(n * 4),
      color: new Uint8Array(n * 4),
      glow: new Uint8Array(n * 4),
      uv: new Uint16Array(n * 2),
      index: new Uint32Array(Math.ceil(n * 1.1) * 3),
      glazing: new Float32Array(0),
      sphere: [0, 0, 0, o.reach * 1.4],
    }
    this.mesh = solidMesh(this.data, ctx, { reflect: false, shadow: !o.beyond })
    this.mesh.geometry.boundingSphere = new Sphere(new Vector3(), o.beyond ? half * 1.8 : o.reach * 1.5)
    this.mesh.geometry.setDrawRange(0, 0)
    this.mesh.visible = false
  }

  /** `lens` is how much closer things look than in the usual picture 46 degrees high, `half` half the width of the picture in radians. */
  update(camera: Vector3, look: Vector3, lens: number, half: number): void {
    const { beyond, stride } = this.o
    const long = lens > LONG
    if (beyond && !long) {
      this.mesh.visible = false
      this.count = 0
      this.follows = -1
      return
    }
    const still = Math.hypot(camera.x - this.at.x, camera.z - this.at.z) < stride && Math.abs(camera.y - this.at.y) < stride * 2
    const same = !beyond || (beyond.filled === this.follows && look.dot(this.look) > Math.cos(0.3 * half + 0.015) && Math.abs(lens / this.lens - 1) < 0.2)
    const { dead, led, old, night } = this.burn
    const mark = Math.round(dead * 500) + (night ? 1000 + 2000 * Math.round(led * 40) + 100000 * Math.round(old * 40) : 0)
    if (still && same && long === this.long && mark === this.shown) return
    this.shown = mark
    this.at.copy(camera)
    this.look.copy(look)
    this.lens = lens
    this.long = long
    this.half = half
    this.follows = beyond ? beyond.filled : 0
    this.fill()
  }

  /** Sets what stands besides the lamps. */
  show(extras: readonly Extra[]): void {
    if (extras.length === this.extras.length && extras.every((x, i) => x.name === this.extras[i]!.name)) return
    this.extras = extras
    this.at.x = 1e9
  }

  /** The model for a number in `found`: lamps count from 0, extras from -1 downwards. */
  private modelOf(i: number): Model {
    if (i < 0) return this.byName.get(this.extras[-1 - i]!.name)!
    const { flags, kind } = this.lamps
    const other = !(flags[i]! & 2) ? null : this.kinds[kind[i]!]!.name === 'canopy' ? this.roof : this.wood
    return other ?? this.models[kind[i]!]!
  }

  private fill(): void {
    const { lamps, o, data, found, at, look } = this
    const e = at.x
    const n = -at.z
    const reach = o.beyond ? Math.min(o.reach * this.lens, 32000 * o.step) : o.reach
    const from = o.beyond ? o.beyond.edge : 0
    // The posts beyond are those in the picture and a little to either side of it. Looking steeply up or down, all count.
    const level = Math.hypot(look.x, look.z)
    const narrow = o.beyond && level > 0.7 ? Math.cos(Math.min(this.half * 1.5 + 0.06, 3)) * level : -2
    this.filled++
    found.length = 0
    for (const c of lamps.cells) {
      const de = Math.max(c.x * 1280 - e, e - (c.x + 1) * 1280, 0)
      const dn = Math.max(c.y * 1280 - n, n - (c.y + 1) * 1280, 0)
      if (de * de + dn * dn > reach * reach) continue
      for (let i = c.start; i < c.start + c.count; i++) {
        const east = lamps.e[i]! - e
        const north = lamps.n[i]! - n
        const d = Math.hypot(east, north, (lamps.y[i]! - at.y) * 0.8)
        if (d >= reach || d < from || !this.models[lamps.kind[i]!] || lamps.flags[i]! & 9) continue
        if (narrow > -1 && east * look.x - north * look.z < narrow * Math.hypot(east, north)) continue
        found.push({ i, d })
      }
    }
    this.extras.forEach((x, i) => {
      // From its edge: whoever stands inside it is no distance away.
      const d = Math.max(Math.hypot(x.e - e, x.n - n) - 60, 0)
      if (d < reach && d >= from && this.byName.has(x.name)) found.push({ i: -1 - i, d })
    })
    found.sort((a, b) => a.d - b.d)
    this.mesh.visible = found.length > 0
    this.count = 0
    this.edge = reach
    if (!found.length) return
    const first = found[0]!.i
    const ground = first < 0 ? this.extras[-1 - first]!.y : lamps.y[first]!
    const ox = Math.round(at.x)
    const oz = Math.round(at.z)
    this.mesh.position.set(ox, ground, oz)
    this.mesh.updateMatrixWorld()
    const mid = 32767
    const inv = 1 / o.step
    // As far as there is room. Towards that distance the shafts get thinner than a pixel, so that none of them pops up.
    let edge = reach
    let room = 0
    let flat = 0
    let fit = 0
    for (; fit < found.length; fit++) {
      const m = this.modelOf(found[fit]!.i)
      room += m.count
      flat += m.index.length
      if (room > o.corners || flat > data.index.length) {
        edge = found[fit]!.d
        break
      }
    }
    this.edge = edge
    // Behind a long lens the row goes on in the other set.
    const thins = o.beyond || !this.long
    let v = 0
    let t = 0
    for (let k = 0; k < fit; k++) {
      const { i, d } = found[k]!
      const x = i < 0 ? this.extras[-1 - i]! : { e: lamps.e[i]!, n: lamps.n[i]!, y: lamps.y[i]!, az: (lamps.az[i]! / 128) * Math.PI }
      const m = this.modelOf(i)
      const thin = i < 0 || !thins ? 1 : smoothstep(edge, edge * 0.72, d)
      const turn = x.az
      // Models reach out towards -Z; the direction of the arm counts from east towards north.
      const cos = Math.sin(turn)
      const sin = Math.cos(turn)
      const x0 = x.e - ox
      const y0 = x.y - ground
      const z0 = -x.n - oz
      const code = Math.min(Math.max(Math.round((y0 + 32.5) * 2), 1), 255)
      for (let j = 0; j < m.count; j++) {
        const a = j * 3
        const b = (v + j) * 4
        let px = m.position[a]!
        let pz = m.position[a + 2]!
        if (thin < 1 && px * px + pz * pz < 0.2) {
          px *= thin
          pz *= thin
        }
        data.position[b] = (px * cos - pz * sin + x0) * inv + mid + 0.5
        data.position[b + 1] = (m.position[a + 1]! + y0) * inv + mid + 0.5
        data.position[b + 2] = (px * sin + pz * cos + z0) * inv + mid + 0.5
        const nx = m.normal[a]! * cos - m.normal[a + 2]! * sin
        const ny = m.normal[a + 1]!
        const nz = m.normal[a]! * sin + m.normal[a + 2]! * cos
        const l = Math.abs(nx) + Math.abs(ny) + Math.abs(nz)
        let p = nx / l
        let q = nz / l
        if (ny < 0) {
          const r = (1 - Math.abs(q)) * (p >= 0 ? 1 : -1)
          q = (1 - Math.abs(p)) * (q >= 0 ? 1 : -1)
          p = r
        }
        data.normal[b] = Math.round(p * 127)
        data.normal[b + 1] = Math.round(q * 127)
        data.glow[b + 3] = code
      }
      data.color.set(m.color, v * 4)
      const kind = i < 0 ? null : this.kinds[lamps.kind[i]!]!
      const { dead, led, old, night } = this.burn
      const dark = kind !== null && (lamps.lum[i] === 0 || (kind.own === 'city' && lamps.luck[i]! < dead))
      if (night && kind && !dark && kind.own !== 'police') {
        const light = glassColour(kind, x.e, x.n, (lamps.flags[i]! & 4) !== 0, lamps.luck[i]!, led, old)
        const most = Math.max(...light)
        const glass = light.map((c) => Math.round(255 * srgb(c / most)))
        for (let j = 0; j < m.count; j++) if (m.glow[j * 4]! > 0) data.color.set(glass, (v + j) * 4)
      }
      for (let j = 0; j < m.count; j++) {
        data.glow[(v + j) * 4] = dark ? 0 : kind ? Math.min(m.glow[j * 4]!, GLASS) : m.glow[j * 4]!
        data.glow[(v + j) * 4 + 1] = m.glow[j * 4 + 1]!
        data.glow[(v + j) * 4 + 2] = m.glow[j * 4 + 2]!
      }
      data.uv.set(m.uv, v * 2)
      for (let j = 0; j < m.index.length; j++) data.index[t + j] = m.index[j]! + v
      v += m.count
      t += m.index.length
      this.count++
    }
    const g = this.mesh.geometry
    g.setDrawRange(0, t)
    for (const name of ['position', 'aNrm', 'aCol', 'aGlow', 'aUv']) {
      const a = g.getAttribute(name) as BufferAttribute
      a.clearUpdateRanges()
      a.addUpdateRange(0, v * a.itemSize)
      a.needsUpdate = true
    }
    const index = g.getIndex()!
    index.clearUpdateRanges()
    index.addUpdateRange(0, t)
    index.needsUpdate = true
  }
}
