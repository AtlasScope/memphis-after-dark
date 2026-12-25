/* oxlint-disable no-underscore-dangle -- the renderer looks for these names on a batched mesh */
/**
 * Draws every aircraft and ramp vehicle in one call per pass. All meshes share one pair of buffers; a small texture says
 * where each copy stands and how far its gear, flaps and doors are out. The same technique as the vessels on the river.
 */
import {
  BufferAttribute,
  BufferGeometry,
  DataTexture,
  DoubleSide,
  FloatType,
  FrontSide,
  GLSL3,
  LinearFilter,
  LinearMipmapLinearFilter,
  Matrix4,
  RedFormat,
  RGBAFormat,
  ShaderMaterial,
  Sphere,
  UnsignedByteType,
  Vector3,
  Vector4,
  type Camera,
  type OrthographicCamera,
  type PerspectiveCamera,
} from 'three'
import { belongs, globals, SURFACE, type U } from '../../render/globals'
import { LAYER_REFLECT, LAYER_SHADOW } from '../../render/Shadows'
import type { CraftData, CraftInfo } from '../../workers/craft.decode'
import { Parts } from '../vessels/Fleet'
import { paint } from './liveries'
import vert from '../../render/shaders/aircraft.vert.glsl?raw'
import frag from '../../render/shaders/aircraft.frag.glsl?raw'
import gates from '../../render/shaders/gates.glsl?raw'
import { ARMS } from './field'
import type { Floods } from './lamps'

const TEXELS = 7
const PER_ROW = 32
const JOINT_WIDTH = 3 + 16 * 3

/** Where one copy stands and what is extended. Everything not given is at rest. */
export interface Posed {
  model: number
  x: number
  /** Height of the wheels on the ground. */
  y: number
  z: number
  heading: number
  pitch?: number
  roll?: number
  scale?: number
  /** Metres the wing tips are bent up. */
  flex?: number
  gear?: number
  flaps?: number
  spoilers?: number
  reverse?: number
  door?: number
  /** Angle of propellers, rotors and fans. */
  spin?: number
  /** 0 to 1: how much the eye blurs them. */
  blur?: number
  paint?: number
  seed?: number
  cabin?: number
  logo?: number
  ground?: number
  fade?: number
  /** Floodlight masts around it, see Airport.masts. */
  masts?: Floods
}

export class Fleet {
  readonly mesh: Parts
  readonly names: string[]
  readonly infos: CraftInfo[]
  private craft: boolean[]
  /** Triangles sent in the last main pass, for the report. */
  triangles = 0
  pass: 'main' | 'reflection' = 'main'
  private twin: Parts
  private data: Float32Array<ArrayBuffer>
  private texture: DataTexture
  private kind: Int32Array
  private sphere: Float64Array
  private n = 0
  private m = new Matrix4()

  constructor(
    private d: CraftData,
    readonly capacity: number,
    o: { highShadows: boolean; detail: number },
  ) {
    this.detail = o.detail
    this.names = d.names
    this.infos = d.names.map((n) => d.head.models[n]!)
    this.craft = this.infos.map((i) => i.body !== undefined)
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

    this.data = new Float32Array(capacity * TEXELS * 4)
    this.texture = new DataTexture(this.data, PER_ROW * TEXELS, capacity / PER_ROW, RGBAFormat, FloatType)
    this.kind = new Int32Array(capacity)
    this.sphere = new Float64Array(capacity * 4)
    const joints = { value: jointTexture(this.infos) }
    const [w, h] = d.head.words.size
    const field = new DataTexture(d.field, w, h, RedFormat, UnsignedByteType)
    field.minFilter = LinearMipmapLinearFilter
    field.magFilter = LinearFilter
    field.generateMipmaps = true
    field.anisotropy = 8
    field.needsUpdate = true
    const rows = paint(d.head.words.order)
    const colors = new DataTexture(rows, 16, rows.length / 64, RGBAFormat, UnsignedByteType)
    colors.needsUpdate = true
    const uniforms: Record<string, U<unknown>> = {
      ...globals(...SURFACE, 'uBendCenter', 'uLampOn'),
      ...belongs('runway'),
      tJoints: joints,
      tPaint: { value: colors },
      tWords: { value: field },
      uGates: { value: ARMS.map((a) => new Vector4(...a)) },
      uWord: { value: d.head.words.at.map(([x, y, wide, , split]) => new Vector4(x, y, wide, split)) },
      // Three.js sets batchingTexture and batchingIdTexture itself; listing them here would overwrite them.
    }
    const main = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: gates + frag,
      defines: { WORDS: d.head.words.at.length, ...(o.highShadows ? { HIGH_SHADOWS: 1 } : {}) },
      side: FrontSide,
      uniforms,
    })
    const depth = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: 'out vec4 o; void main() { o = vec4(1.0); }',
      defines: { DEPTH_ONLY: 1 },
      side: DoubleSide,
      uniforms: { ...globals('uBendCenter'), tJoints: joints },
    })
    for (const m of [main, depth]) (m.extensions as { multiDraw?: boolean }).multiDraw = true
    this.mesh = new Parts(g, main, this.texture, capacity)
    this.mesh.name = 'aircraft'
    this.mesh.renderOrder = 27
    this.mesh.layers.enable(LAYER_REFLECT)
    this.mesh.onBeforeRender = (_r, _s, camera) => this.choose(this.mesh, camera, this.pass === 'main' ? 1 : 0.4)
    this.twin = new Parts(g, depth, this.texture, capacity)
    this.twin.layers.set(LAYER_SHADOW)
    this.twin.onBeforeRender = (_r, _s, camera) => this.choose(this.twin, camera, 1)
    this.mesh.add(this.twin)
  }

  private detail: number

  model(name: string): number {
    return this.names.indexOf(name)
  }

  begin(): void {
    this.n = 0
  }

  add(p: Posed): void {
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
    d[o++] = p.flex ?? 0
    d[o++] = p.gear ?? 1
    d[o++] = p.flaps ?? 0
    d[o++] = p.spoilers ?? 0
    d[o++] = p.reverse ?? 0
    d[o++] = p.door ?? 0
    d[o++] = p.spin ?? 0
    d[o++] = p.paint ?? 0
    d[o++] = p.seed ?? 0
    d[o++] = p.cabin ?? 0
    d[o++] = p.logo ?? 0
    d[o++] = p.blur ?? 0
    d[o++] = p.model
    d[o++] = p.ground ?? p.y
    d[o] = p.fade ?? 1
    o += 3
    // Two distances in steps of ten centimetres fit into one number exactly.
    for (let i = 0; i < 4; i++) d[o + i] = p.masts ? Math.round((p.masts[i * 2]! + 204.8) * 10) * 4096 + Math.round((p.masts[i * 2 + 1]! + 204.8) * 10) : 0
    this.kind[k] = p.model
    const s = p.model * 4
    const c = Math.cos(p.heading)
    const q = Math.sin(p.heading)
    const e = this.d.spheres[s]! * scale
    const z = this.d.spheres[s + 2]! * scale
    this.sphere[k * 4] = p.x + e * c - z * q
    this.sphere[k * 4 + 1] = p.y + this.d.spheres[s + 1]! * scale
    this.sphere[k * 4 + 2] = p.z + e * q + z * c
    this.sphere[k * 4 + 3] = this.d.spheres[s + 3]! * scale
  }

  end(): void {
    this.texture.needsUpdate = true
    this.mesh.visible = this.n > 0
  }

  /** Lists what a camera sees, each copy at the level of detail its size on screen deserves. */
  private choose(parts: Parts, camera: Camera, share: number): void {
    const m = this.m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).elements
    const persp = (camera as PerspectiveCamera).isPerspectiveCamera
    const view = camera.matrixWorldInverse.elements
    const sharp = (persp ? 1 / Math.tan(((camera as PerspectiveCamera).fov * Math.PI) / 360) : 1) * 540 * share * this.detail
    const flat = persp ? 0 : 1024 / Math.max((camera as OrthographicCamera).right - (camera as OrthographicCamera).left, 1)
    const planes = [0, 1, 2, 3].map((k) => {
      const s = k & 1 ? -1 : 1
      const r = k >> 1
      const p = [m[3]! + s * m[r]!, m[7]! + s * m[4 + r]!, m[11]! + s * m[8 + r]!, m[15]! + s * m[12 + r]!]
      const l = Math.hypot(p[0]!, p[1]!, p[2]!)
      return p.map((v) => v / l)
    })
    let count = 0
    let triangles = 0
    // Shadows and mirror images need no rivets, and of small things far away nobody misses them.
    const cast = parts === this.twin
    const least = cast ? 3 : this.pass === 'main' ? 0.8 : 5
    // The mirror of the river begins at its bank, which may be miles away: what stands before that is not in the picture.
    const near = persp ? (camera as PerspectiveCamera).near : 0
    for (let k = 0; k < this.n; k++) {
      const x = this.sphere[k * 4]!
      const y = this.sphere[k * 4 + 1]!
      const z = this.sphere[k * 4 + 2]!
      const r = this.sphere[k * 4 + 3]!
      if (planes.some((p) => p[0]! * x + p[1]! * y + p[2]! * z + p[3]! < -r)) continue
      let metre = flat
      if (persp) {
        const depth = -(view[2]! * x + view[6]! * y + view[10]! * z + view[14]!)
        if (depth + r < near) continue
        metre = sharp / Math.max(depth - r * 0.7, 1)
      }
      if (metre * r < least) continue
      // Vehicles have two levels, aircraft three.
      const level = this.craft[this.kind[k]!] ? (metre > 12 && !cast ? 0 : metre > (cast ? 2.6 : 2) ? 1 : 2) : metre > (cast ? 9 : 4.5) ? 0 : 2
      const s = (this.kind[k]! * 3 + level) * 2
      parts._multiDrawStarts[count] = this.d.ranges[s]! * 4
      parts._multiDrawCounts[count] = this.d.ranges[s + 1]!
      parts.order[count++] = k
      triangles += this.d.ranges[s + 1]! / 3
    }
    parts._multiDrawCount = count
    parts._indirectTexture.needsUpdate = true
    if (parts === this.mesh && this.pass === 'main') this.triangles = triangles
  }
}

/** One row for each model: sizes, fin, then kind and driver, pivot and axis of each moving part. */
function jointTexture(infos: readonly CraftInfo[]): DataTexture {
  const data = new Float32Array(JOINT_WIDTH * infos.length * 4)
  infos.forEach((info, row) => {
    const put = (k: number, v: readonly number[]) => data.set(v, (row * JOINT_WIDTH + k) * 4)
    put(0, [info.root, info.span, info.tail, info.body?.[0] ?? 1])
    const f = info.fin ?? [0, 0, 1, 1, 0, 1]
    put(1, [f[0]!, f[1]!, f[2]!, f[3]!])
    put(2, [f[4]!, f[5]!, info.body?.[1] ?? 1, 0])
    for (const [part, kind, driver, px, py, pz, ax, ay, az] of info.joints as [number, number, number, number, number, number, number, number, number][]) {
      put(3 + part * 3, [kind, driver, 0, 1])
      put(4 + part * 3, [px, py, pz, 0])
      put(5 + part * 3, [ax, ay, az, 0])
    }
  })
  const t = new DataTexture(data, JOINT_WIDTH, infos.length, RGBAFormat, FloatType)
  t.needsUpdate = true
  return t
}
