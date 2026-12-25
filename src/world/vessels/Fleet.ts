/* oxlint-disable no-underscore-dangle -- the renderer looks for these names on a batched mesh */
/**
 * Draws every hull, barge, dock and buoy in one call per pass. All meshes share one pair of buffers; one small texture says
 * where each copy stands, another which copy each part of the call belongs to. Three.js sends this as a multi-draw because
 * the mesh answers to `isBatchedMesh`; without the WebGL extension it falls back to a loop by itself.
 */
import {
  BufferAttribute,
  BufferGeometry,
  DataTexture,
  DoubleSide,
  FloatType,
  FrontSide,
  GLSL3,
  Matrix4,
  Mesh,
  NearestFilter,
  RedIntegerFormat,
  RGBAFormat,
  ShaderMaterial,
  Sphere,
  UnsignedByteType,
  UnsignedIntType,
  Vector3,
  type Camera,
  type Material,
  type OrthographicCamera,
  type PerspectiveCamera,
  type Texture,
} from 'three'
import { belongs, globals, SURFACE, type U } from '../../render/globals'
import { LAYER_REFLECT, LAYER_SHADOW } from '../../render/Shadows'
import type { FleetData, Lamp, ModelInfo } from '../../workers/fleet.decode'
import vert from '../../render/shaders/vessel.vert.glsl?raw'
import frag from '../../render/shaders/vessel.frag.glsl?raw'

const TEXELS = 4
/** Lamps that may light one spot, and how many stretches a hull is cut into for finding them. */
const NEAR_LAMPS = 8
const STRETCHES = 16

/** Where one copy stands and how it looks. */
export interface Placed {
  model: number
  x: number
  /** Height of the model's origin: the waterline of boats, the keel of barges. */
  y: number
  z: number
  /** Radians clockwise from north. */
  heading: number
  pitch?: number
  roll?: number
  scale?: number
  /** Turn about the east axis before anything else: paddle wheels, searchlights. */
  spin?: number
  paint?: number
  /** Cell of the lettering atlas, or -1. */
  name?: number
  seed?: number
  /** Height of the water above the model's origin. */
  water?: number
  /** 0 to 1; between the two the copy dissolves. */
  fade?: number
  /** Level of its lamps and windows. */
  lit?: number
}

/** What three.js reads from a batched mesh, without its bookkeeping. */
export class Parts extends Mesh<BufferGeometry, Material> {
  readonly isBatchedMesh = true
  readonly _multiDrawInstances = null
  readonly _colorsTexture = null
  readonly _multiDrawStarts: Int32Array
  readonly _multiDrawCounts: Int32Array
  _multiDrawCount = 0
  readonly _indirectTexture: DataTexture
  readonly order: Uint32Array<ArrayBuffer>

  constructor(
    geometry: BufferGeometry,
    material: Material,
    readonly _matricesTexture: DataTexture,
    capacity: number,
  ) {
    super(geometry, material)
    this._multiDrawStarts = new Int32Array(capacity)
    this._multiDrawCounts = new Int32Array(capacity)
    this.order = new Uint32Array(capacity)
    this._indirectTexture = new DataTexture(this.order, 64, capacity / 64, RedIntegerFormat, UnsignedIntType)
    this._indirectTexture.internalFormat = 'R32UI'
    this._indirectTexture.minFilter = this._indirectTexture.magFilter = NearestFilter
    this.frustumCulled = false
  }
}

export interface FleetOptions {
  highShadows: boolean
  /** Below 1 the finer levels start closer to the camera. */
  detail: number
  names: Texture
}

export class Fleet {
  readonly mesh: Parts
  /** Triangles sent in the last main pass, for the report. */
  triangles = 0
  readonly models: string[]
  private twin: Parts
  private info: ModelInfo[]
  /** Mesh number for each model and level. */
  private levels: Int32Array
  private spans: Float64Array
  private data: Float32Array<ArrayBuffer>
  private texture: DataTexture
  private kind: Int32Array
  private sphere: Float64Array
  private paintRows: Map<string, number>
  private n = 0
  private pass: 'main' | 'reflection' = 'main'
  private m = new Matrix4()
  private detail: number
  readonly uniforms: Record<string, U<unknown>>

  constructor(
    d: FleetData,
    readonly capacity: number,
    o: FleetOptions,
  ) {
    const g = new BufferGeometry()
    const pos = new BufferAttribute(d.position, 4)
    g.setAttribute('position', pos)
    g.setAttribute('aPos', pos)
    g.setAttribute('aNrm', new BufferAttribute(d.normal, 4, true))
    g.setAttribute('aCol', new BufferAttribute(d.color, 4, true))
    g.setAttribute('aGlow', new BufferAttribute(d.glow, 4))
    g.setAttribute('aUv', new BufferAttribute(d.uv, 2))
    g.setIndex(new BufferAttribute(d.index, 1))
    g.boundingSphere = new Sphere(new Vector3(), 1e6)
    this.detail = o.detail
    this.spans = d.spans
    this.models = Object.keys(d.head.models)
    this.info = Object.values(d.head.models)
    const number = new Map(d.head.meshes.map(([name], k) => [name, k]))
    this.levels = new Int32Array(this.models.length * 3)
    this.models.forEach((name, k) => {
      for (let l = 0; l < 3; l++) this.levels[k * 3 + l] = number.get(`${name}@${this.info[k]!.levels[l]!}`)!
    })
    this.paintRows = new Map(d.head.rows.map((r, k) => [r, k]))

    this.data = new Float32Array(capacity * TEXELS * 4)
    this.texture = new DataTexture(this.data, 64 * TEXELS, capacity / 64, RGBAFormat, FloatType)
    this.kind = new Int32Array(capacity)
    this.sphere = new Float64Array(capacity * 4)

    this.uniforms = {
      ...globals(...SURFACE, 'uBendCenter', 'uLampOn'),
      ...belongs('river'),
      tPaint: { value: paintTexture(d.head.paint) },
      tLamps: { value: lampTexture(this.info.map((i) => i.lamps)) },
      tNames: { value: o.names },
    }
    // Three.js sets batchingTexture and batchingIdTexture itself; listing them here would overwrite them.
    const main = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      defines: o.highShadows ? { HIGH_SHADOWS: 1 } : {},
      side: FrontSide,
      uniforms: this.uniforms,
    })
    const depth = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: 'out vec4 o; void main() { o = vec4(1.0); }',
      defines: { DEPTH_ONLY: 1 },
      side: DoubleSide,
    })
    this.mesh = new Parts(g, main, this.texture, capacity)
    this.mesh.name = 'vessels'
    this.mesh.renderOrder = 26
    this.mesh.layers.enable(LAYER_REFLECT)
    this.mesh.onBeforeRender = (_r, _s, camera) => this.choose(this.mesh, camera, this.pass === 'main' ? 1 : 0.45)
    this.twin = new Parts(g, depth, this.texture, capacity)
    this.twin.layers.set(LAYER_SHADOW)
    this.twin.onBeforeRender = (_r, _s, camera) => this.choose(this.twin, camera, 1)
    this.mesh.add(this.twin)
  }

  model(name: string): number {
    return this.models.indexOf(name)
  }
  about(model: number): ModelInfo {
    return this.info[model]!
  }
  paint(row: string): number {
    return this.paintRows.get(row) ?? 0
  }

  begin(): void {
    this.n = 0
  }

  add(p: Placed): void {
    if (this.n >= this.capacity) return
    const k = this.n++
    const scale = p.scale ?? 1
    const d = this.data
    let o = k * TEXELS * 4
    d[o++] = p.x
    d[o++] = p.y
    d[o++] = p.z
    d[o++] = p.heading
    d[o++] = p.pitch ?? 0
    d[o++] = p.roll ?? 0
    d[o++] = scale
    d[o++] = p.spin ?? 0
    d[o++] = p.paint ?? 0
    d[o++] = p.name ?? -1
    d[o++] = p.seed ?? 0
    d[o++] = p.water ?? 0
    d[o++] = p.fade ?? 1
    d[o++] = p.lit ?? 1
    d[o] = p.model
    this.kind[k] = p.model
    // The near mesh gives the sphere; its middle turns with the heading.
    const s = this.levels[p.model * 3]! * 6
    const c = Math.cos(p.heading)
    const q = Math.sin(p.heading)
    const e = this.spans[s + 2]! * scale
    const z = this.spans[s + 4]! * scale
    this.sphere[k * 4] = p.x + e * c - z * q
    this.sphere[k * 4 + 1] = p.y + this.spans[s + 3]! * scale
    this.sphere[k * 4 + 2] = p.z + e * q + z * c
    // Pitch and roll turn that middle about the origin: a flag that hangs down is no longer where the cloth was modelled.
    const swing = (Math.abs(p.pitch ?? 0) + Math.abs(p.roll ?? 0)) * Math.hypot(this.spans[s + 2]!, this.spans[s + 3]!, this.spans[s + 4]!)
    this.sphere[k * 4 + 3] = (this.spans[s + 5]! + swing) * scale
  }

  end(): void {
    this.texture.needsUpdate = true
  }

  /** Tells the drawer which pass comes next. */
  beforePass(pass: 'main' | 'reflection'): void {
    this.pass = pass
  }

  /** Lists what a camera sees, each copy at the level of detail its size on screen deserves. */
  private choose(parts: Parts, camera: Camera, share: number): void {
    const m = this.m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).elements
    const persp = (camera as PerspectiveCamera).isPerspectiveCamera
    const view = camera.matrixWorldInverse.elements
    // Pixels per metre at one metre away (or anywhere, for the parallel light of the shadow maps).
    const sharp = (persp ? 1 / Math.tan(((camera as PerspectiveCamera).fov * Math.PI) / 360) : 1) * 540 * share * this.detail
    const flat = persp ? 0 : 2048 / Math.max((camera as OrthographicCamera).right - (camera as OrthographicCamera).left, 1)
    const planes = [0, 1, 2, 3].map((k) => {
      const s = k & 1 ? -1 : 1
      const r = k >> 1
      const p = [m[3]! + s * m[r]!, m[7]! + s * m[4 + r]!, m[11]! + s * m[8 + r]!, m[15]! + s * m[12 + r]!]
      const l = Math.hypot(p[0]!, p[1]!, p[2]!)
      return p.map((v) => v / l)
    })
    let count = 0
    let triangles = 0
    for (let k = 0; k < this.n; k++) {
      const x = this.sphere[k * 4]!
      const y = this.sphere[k * 4 + 1]!
      const z = this.sphere[k * 4 + 2]!
      const r = this.sphere[k * 4 + 3]!
      if (planes.some((p) => p[0]! * x + p[1]! * y + p[2]! * z + p[3]! < -r)) continue
      let metre = flat
      if (persp) {
        const depth = -(view[2]! * x + view[6]! * y + view[10]! * z + view[14]!)
        metre = sharp / Math.max(depth - r * 0.7, 1)
      }
      if (metre * r < 0.7) continue // smaller than a pixel
      const level = metre > 8 ? 0 : metre > 1.7 ? 1 : 2
      const s = this.levels[this.kind[k]! * 3 + level]! * 6
      parts._multiDrawStarts[count] = this.spans[s]! * 4
      parts._multiDrawCounts[count] = this.spans[s + 1]!
      parts.order[count++] = k
      triangles += this.spans[s + 1]! / 3
    }
    parts._multiDrawCount = count
    parts._indirectTexture.needsUpdate = true
    if (parts === this.mesh && this.pass === 'main') this.triangles = triangles
  }
}

function paintTexture(rows: number[][][]): DataTexture {
  const data = new Uint8Array(rows.length * 16 * 4).fill(255)
  rows.forEach((row, r) => row.forEach((c, k) => data.set(c, (r * 16 + k + 1) * 4)))
  const t = new DataTexture(data, 16, rows.length, RGBAFormat, UnsignedByteType)
  t.needsUpdate = true
  return t
}

/**
 * For each model, side and stretch of its length, the lamps that matter there: a wall is lit by the fittings above it, not by
 * those on the far side of the house. Two texels per lamp: place and strength; tint, fixture, facing.
 */
function lampTexture(models: Lamp[][]): DataTexture {
  const width = STRETCHES * NEAR_LAMPS * 2
  const data = new Float32Array(width * models.length * 2 * 4)
  models.forEach((lamps, m) => {
    for (let side = 0; side < 2; side++)
      for (let k = 0; k < STRETCHES; k++) {
        const z = -80 + ((k + 0.5) * 160) / STRETCHES
        const near = lamps
          .filter((l) => (side ? l[0]! > -1.2 : l[0]! < 1.2) && Math.abs(l[2]! - z) < 17)
          .sort((a, b) => Math.abs(a[2]! - z) - 1.5 * Math.log(a[3]! + 0.05) - (Math.abs(b[2]! - z) - 1.5 * Math.log(b[3]! + 0.05)))
          .slice(0, NEAR_LAMPS)
        near.forEach((l, i) => data.set([l[0]!, l[1]!, l[2]!, l[3]!, l[4]!, l[5]!, l[6] ?? 0, l[7] ?? 0], ((m * 2 + side) * width + (k * NEAR_LAMPS + i) * 2) * 4))
      }
  })
  const t = new DataTexture(data, width, models.length * 2, RGBAFormat, FloatType)
  t.needsUpdate = true
  return t
}
