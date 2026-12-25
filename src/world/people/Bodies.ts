/**
 * Draws everybody in one call. The shapes lie in a texture in chunks of 64 triangles; for every camera a list says which chunks
 * of which people it sees: near by a body, a face, hair and what somebody carries, each on its own, in the middle distance
 * the same with a sixth of the triangles, and far away one chunk for the whole figure.
 */
import {
  AddEquation,
  CustomBlending,
  DataTexture,
  DoubleSide,
  FloatType,
  GLSL3,
  Group,
  HalfFloatType,
  InstancedBufferGeometry,
  LinearFilter,
  Mesh,
  NearestFilter,
  OneFactor,
  OneMinusSrcAlphaFactor,
  RedIntegerFormat,
  RGBAFormat,
  RGBAIntegerFormat,
  ShaderMaterial,
  Sphere,
  UnsignedIntType,
  Vector3,
  Vector4,
  type Camera,
  type OrthographicCamera,
  type PerspectiveCamera,
} from 'three'
import { belongs, G, globals, SKY, SURFACE, type U } from '../../render/globals'
import { LAYER_REFLECT, LAYER_SHADOW } from '../../render/Shadows'
import { CHUNK, FRAMES, MESH_WIDTH, ROWS, type PeopleData } from '../../workers/people.decode'
import { palette } from './colours'
import vert from '../../render/shaders/people.vert.glsl?raw'
import frag from '../../render/shaders/people.frag.glsl?raw'
import floorVert from '../../render/shaders/people.floor.vert.glsl?raw'
import floorFrag from '../../render/shaders/people.floor.frag.glsl?raw'

/** Texels for one person, see people.vert.glsl, and people in a row of the texture. */
export const TEXELS = 5
export const PER_ROW = 256
/** Body, face, hair and up to three things. */
export const PARTS = 6
export const NOTHING = 0xffff

export interface BodiesOptions {
  /** Room for people and for entries of a list. */
  people: number
  list: number
  /** Below 1 the finer levels start closer to the camera. */
  detail: number
  /** Triangles that one picture may use. */
  triangles: number
  highShadows: boolean
}

/** Pixels that a metre must cover for the near and the middle level. */
const SHARP = [62, 19] as const
/** The same for the dark under the feet. */
const FLOOR = 7
/** Below the first number nobody is drawn, at the second everybody is; in between people leave one by one. */
export const VANISH = [1.05, 2.2] as const

export class Bodies {
  readonly group = new Group()
  readonly data: Float32Array<ArrayBuffer>
  /** Pieces of everybody, `PARTS` each, and the chunk of the figure for far away. */
  readonly parts: Uint16Array
  readonly far: Uint16Array
  /** What the pointer may want to know: number of the person in the crowd. */
  readonly who: Int32Array
  n = 0
  /** Figures and triangles of the last picture. */
  shown = 0
  triangles = 0
  private readonly names = new Map<string, number>()
  private readonly first: Uint16Array
  private readonly count: Uint8Array
  private readonly body: Drawn
  private readonly shade: Drawn
  private readonly floor: Drawn
  private readonly texture: DataTexture
  private readonly planes = new Float64Array(16)
  private pass: 'main' | 'reflection' = 'main'
  private readonly metres: Float32Array
  private readonly picked: Uint16Array

  constructor(
    readonly d: PeopleData,
    private readonly o: BodiesOptions,
  ) {
    const names = Object.keys(d.pieces)
    this.first = new Uint16Array(names.length * 3)
    this.count = new Uint8Array(names.length * 3)
    names.forEach((name, i) => {
      this.names.set(name, i)
      const p = d.pieces[name]!
      for (let l = 0; l < 3; l++) {
        // A thing without a coarser version keeps the one it has
        const from = p.count[l] ? l : p.count[1] ? 1 : 0
        this.first[i * 3 + l] = p.first[from]!
        this.count[i * 3 + l] = p.count[from]!
      }
    })
    this.data = new Float32Array(o.people * TEXELS * 4)
    this.parts = new Uint16Array(o.people * PARTS).fill(NOTHING)
    this.far = new Uint16Array(o.people)
    this.who = new Int32Array(o.people)
    this.metres = new Float32Array(o.people)
    this.picked = new Uint16Array(o.people)
    const texture = new DataTexture(this.data, TEXELS * PER_ROW, o.people / PER_ROW, RGBAFormat, FloatType)
    texture.minFilter = texture.magFilter = NearestFilter
    texture.needsUpdate = true
    this.texture = texture
    const mesh = new DataTexture(d.corners, MESH_WIDTH, d.height, RGBAIntegerFormat, UnsignedIntType)
    mesh.internalFormat = 'RGBA32UI'
    mesh.minFilter = mesh.magFilter = NearestFilter
    const bones = new DataTexture(d.bones, d.bonesWidth, ROWS, RGBAFormat, HalfFloatType)
    bones.minFilter = bones.magFilter = LinearFilter
    for (const t of [mesh, bones]) {
      t.needsUpdate = true
      // The page has no more use for these once they are on the graphics card
      t.onUpdate = () => {
        t.image.data = null as unknown as Uint32Array<ArrayBuffer>
      }
    }
    const colours = palette()
    const shared: Record<string, U<unknown>> = {
      tMesh: { value: mesh },
      tBones: { value: bones },
      tPeople: { value: texture },
      tColours: { value: colours },
      uWide: { value: 0.95 },
      uFaces: { value: Array.from({ length: 8 }, (_, i) => new Vector4(...d.faces.subarray(i * 4, i * 4 + 4))) },
    }
    this.body = new Drawn(
      o.list,
      CHUNK * 3,
      (list) =>
        new ShaderMaterial({
          glslVersion: GLSL3,
          vertexShader: vert,
          fragmentShader: frag,
          defines: o.highShadows ? { HIGH_SHADOWS: 1 } : {},
          side: DoubleSide,
          uniforms: { ...globals(...SURFACE, 'uBendCenter'), ...belongs('rhythm'), ...shared, tList: list },
        }),
    )
    this.shade = new Drawn(
      o.list / 2,
      CHUNK * 3,
      (list) =>
        new ShaderMaterial({
          glslVersion: GLSL3,
          vertexShader: vert,
          fragmentShader: 'out vec4 o; void main() { o = vec4(1.0); }',
          defines: { DEPTH_ONLY: 1 },
          side: DoubleSide,
          uniforms: { ...globals('uBendCenter', 'uCam', 'uPixel'), ...shared, tList: list },
        }),
    )
    this.floor = new Drawn(
      o.people,
      6,
      (list) =>
        new ShaderMaterial({
          glslVersion: GLSL3,
          vertexShader: floorVert,
          fragmentShader: floorFrag,
          uniforms: { ...globals(...SKY, 'uBendCenter', 'uPixel', 'uClipY'), ...belongs('rhythm'), tPeople: shared.tPeople!, tList: list },
          transparent: true,
          depthWrite: false,
          blending: CustomBlending,
          blendEquation: AddEquation,
          blendSrc: OneFactor,
          blendDst: OneMinusSrcAlphaFactor,
        }),
    )
    this.body.mesh.name = 'people'
    this.body.mesh.renderOrder = 27
    this.body.mesh.layers.enable(LAYER_REFLECT)
    this.body.mesh.onBeforeRender = (_r, _s, camera) => this.look(camera)
    this.shade.mesh.name = 'shadows of people'
    this.shade.mesh.layers.set(LAYER_SHADOW)
    this.shade.mesh.onBeforeRender = (_r, _s, camera) => this.cast(camera as OrthographicCamera)
    this.floor.mesh.name = 'ground under people'
    this.floor.mesh.renderOrder = 307
    this.group.add(this.body.mesh, this.shade.mesh, this.floor.mesh)
    this.group.name = 'people'
  }

  /** Number of a piece, for `parts`. */
  piece(name: string): number {
    return this.names.get(name) ?? NOTHING
  }

  /** Chunk of a whole figure for far away. */
  figure(skeleton: number, outfit: number, hair: number): number {
    if (skeleton === FRAMES.indexOf('dog')) return this.first[this.names.get('dog')! * 3 + 2]!
    const f = this.d.far[skeleton]!
    return f.first + outfit * f.hairs.length + hair
  }

  ready(): void {
    this.texture.needsUpdate = true
  }

  turn(pass: 'main' | 'reflection'): void {
    this.pass = pass
  }

  /** The four side planes of what a camera sees, normals inwards. */
  sides(camera: Camera, out: Float64Array): void {
    const p = camera.projectionMatrix.elements
    const v = camera.matrixWorldInverse.elements
    const m = (r: number, c: number): number => p[r]! * v[c * 4]! + p[4 + r]! * v[c * 4 + 1]! + p[8 + r]! * v[c * 4 + 2]! + p[12 + r]! * v[c * 4 + 3]!
    for (let k = 0; k < 4; k++) {
      const s = k & 1 ? -1 : 1
      const r = k >> 1
      const q = [m(3, 0) + s * m(r, 0), m(3, 1) + s * m(r, 1), m(3, 2) + s * m(r, 2), m(3, 3) + s * m(r, 3)]
      const l = Math.hypot(q[0]!, q[1]!, q[2]!)
      for (let i = 0; i < 4; i++) out[k * 4 + i] = q[i]! / l
    }
  }

  private gather(camera: Camera, least: number): number {
    this.sides(camera, this.planes)
    const e = camera.matrixWorldInverse.elements
    const persp = (camera as PerspectiveCamera).isPerspectiveCamera
    const o = camera as OrthographicCamera
    const scale = persp ? 1 / Math.max(G.uPixel.value, 1e-6) : 1024 / Math.max(o.right - o.left, 1)
    const { data, planes: q, metres, picked } = this
    let count = 0
    for (let k = 0; k < this.n; k++) {
      const i = k * TEXELS * 4
      const x = data[i]!
      const y = data[i + 1]! + 0.95
      const z = data[i + 2]!
      const depth = persp ? -(e[2]! * x + e[6]! * y + e[10]! * z + e[14]!) : 1
      const metre = scale / Math.max(depth, 0.5)
      if (depth < -2 || metre < least) continue
      let seen = true
      for (let p = 0; p < 16 && seen; p += 4) seen = q[p]! * x + q[p + 1]! * y + q[p + 2]! * z + q[p + 3]! > -1.7
      if (!seen) continue
      metres[count] = metre
      picked[count++] = k
    }
    return count
  }

  /** Chunks of somebody at a level: 0 near, 1 middle, 2 far. */
  private cost(k: number, level: number): number {
    if (level === 2) return 1 + this.large(k)
    let sum = 0
    for (let p = k * PARTS; p < (k + 1) * PARTS; p++) if (this.parts[p]! !== NOTHING) sum += this.count[this.parts[p]! * 3 + level]!
    return sum
  }

  /** Things that change the outline from far away, a bicycle or an umbrella, stay; they have no far level of their own. */
  private large(k: number): number {
    const p = this.parts[k * PARTS + 3]!
    return p === NOTHING ? 0 : this.count[p * 3 + 2]!
  }

  private put(to: Drawn, k: number, level: number): void {
    const { parts, first, count } = this
    if (level === 2) {
      to.push((k | (this.far[k]! << 16)) >>> 0)
      const p = parts[k * PARTS + 3]!
      if (p !== NOTHING) for (let c = 0; c < count[p * 3 + 2]!; c++) to.push((k | ((first[p * 3 + 2]! + c) << 16)) >>> 0)
      return
    }
    for (let i = k * PARTS; i < (k + 1) * PARTS; i++) {
      const p = parts[i]!
      if (p === NOTHING) continue
      const at = first[p * 3 + level]!
      for (let c = 0; c < count[p * 3 + level]!; c++) to.push((k | ((at + c) << 16)) >>> 0)
    }
  }

  private look(camera: Camera): void {
    const main = this.pass === 'main'
    // A puddle does not show buttons
    const share = this.o.detail * (main ? 1 : 0.3)
    const n = this.gather(camera, VANISH[0])
    const most = (this.o.triangles * (main ? 1 : 0.25)) / CHUNK
    const sharp = [SHARP[0] / share, SHARP[1] / share]
    const { metres, picked } = this
    for (let k = 0; k < 8; k++) {
      let sum = 0
      for (let i = 0; i < n; i++) sum += this.cost(picked[i]!, metres[i]! > sharp[0]! ? 0 : metres[i]! > sharp[1]! ? 1 : 2)
      if (sum <= most) break
      for (let i = 0; i < 2; i++) sharp[i]! *= 1.3
    }
    this.body.begin()
    if (main) this.floor.begin()
    for (let i = 0; i < n; i++) {
      const k = picked[i]!
      const m = metres[i]!
      this.put(this.body, k, main && m > sharp[0]! ? 0 : m > sharp[1]! ? 1 : 2)
      if (main && m > FLOOR / share) this.floor.push(k)
    }
    this.body.end()
    if (main) {
      this.floor.end()
      this.shown = n
      this.triangles = this.body.n * CHUNK
    }
  }

  private cast(camera: OrthographicCamera): void {
    const wide = camera.right - camera.left
    this.shade.begin()
    if (wide < 700) {
      const n = this.gather(camera, 0)
      for (let i = 0; i < n; i++) this.put(this.shade, this.picked[i]!, wide < 200 ? 1 : 2)
    }
    this.shade.end()
  }
}

/** One mesh with its list. */
class Drawn {
  readonly mesh: Mesh<InstancedBufferGeometry, ShaderMaterial>
  private readonly list: Uint32Array<ArrayBuffer>
  private readonly texture: DataTexture
  n = 0

  constructor(capacity: number, vertices: number, material: (list: U<unknown>) => ShaderMaterial) {
    this.list = new Uint32Array(capacity)
    this.texture = new DataTexture(this.list, 256, capacity / 256, RedIntegerFormat, UnsignedIntType)
    this.texture.internalFormat = 'R32UI'
    this.texture.minFilter = this.texture.magFilter = NearestFilter
    this.texture.needsUpdate = true
    const g = new InstancedBufferGeometry()
    g.setDrawRange(0, vertices)
    g.instanceCount = 0
    g.boundingSphere = new Sphere(new Vector3(), 1e6)
    this.mesh = new Mesh(g, material({ value: this.texture }))
    this.mesh.frustumCulled = false
  }

  begin(): void {
    this.n = 0
  }

  push(x: number): void {
    if (this.n < this.list.length) this.list[this.n++] = x
  }

  end(): void {
    this.mesh.geometry.instanceCount = this.n
    if (this.n) {
      this.texture.needsUpdate = true
      this.mesh.material.uniformsNeedUpdate = true
    }
  }
}
