/**
 * Draws every vehicle of a picture in one call, or two where some are only a few pixels tall. The shapes lie in a texture
 * in chunks of 64 triangles; for every camera a list says which chunks of which vehicles it sees, each vehicle at the level
 * of detail that its size on screen deserves. This needs nothing beyond plain WebGL 2.
 */
import {
  DataTexture,
  DoubleSide,
  FloatType,
  FrontSide,
  GLSL3,
  Group,
  InstancedBufferGeometry,
  Mesh,
  NearestFilter,
  RedIntegerFormat,
  RGBAFormat,
  RGBAIntegerFormat,
  ShaderMaterial,
  Sphere,
  UnsignedIntType,
  Vector3,
  type Camera,
  type OrthographicCamera,
  type PerspectiveCamera,
  type Texture,
} from 'three'
import { belongs, G, globals, SURFACE, type U } from '../../render/globals'
import { LAYER_REFLECT, LAYER_SHADOW, LAYER_SHADOW_FAR } from '../../render/Shadows'
import { BOX, CHUNK, LEVELS, MESH_WIDTH, type ModelInfo, type VehicleData } from '../../workers/traffic.decode'
import { signTexture } from './signs'
import vert from '../../render/shaders/traffic.body.vert.glsl?raw'
import frag from '../../render/shaders/traffic.body.frag.glsl?raw'

/** Texels for one vehicle on the move and for a parked one, and vehicles in a row of the textures. */
export const TEXELS = 5
export const STILL_TEXELS = 3
export const PER_ROW = 256

/** Bits of a vehicle's state, the same as in traffic.body.frag.glsl. */
export const STATE = { lit: 1, brake: 2, left: 4, right: 8, alarm: 16, driver: 32, cabin: 64, day: 128 } as const

/** A group of parked vehicles that is looked at as a whole first. */
export interface Cell {
  x: number
  y: number
  z: number
  radius: number
  /** Slots of the parked, first and number. */
  first: number
  count: number
}

export interface BodiesOptions {
  /** Room for vehicles on the move, for parked ones, and for entries of a list. */
  moving: number
  still: number
  list: number
  highShadows: boolean
  /** Below 1 the finer levels start closer to the camera. */
  detail: number
  /** Triangles that one picture may use. */
  triangles: number
}

/** Pixels a metre must cover for the near, middle and far level and for the box. */
const SHARP = [30, 7.5, 1.7, 0.3] as const
/** The same for the shadow under a vehicle. */
const FLOOR = 4

export class Bodies {
  readonly group = new Group()
  /** Vehicles on the move, see traffic.body.vert.glsl for the five texels. */
  readonly data: Float32Array<ArrayBuffer>
  readonly texture: DataTexture
  /** The parked: place and heading; pitch and roll; paint, model and state, share shown, seed. */
  readonly parked: Float32Array<ArrayBuffer>
  readonly parkedTexture: DataTexture
  readonly kinds: DataTexture
  readonly models: readonly ModelInfo[]
  /** Vehicles on the move in this picture. */
  n = 0
  /** Who sits in each slot, for the pointer: a trip downtown (0 and up) or a row of the wide city (-1 and down). */
  readonly who: Int32Array
  cells: readonly Cell[] = []
  /** Triangles and vehicles of the last main picture, for the report. */
  triangles = 0
  shown = 0
  private readonly radius: Float32Array
  private readonly near: Drawn
  private readonly far: Drawn
  private readonly shade: Drawn
  private readonly shadeFar: Drawn
  private pass: 'main' | 'reflection' = 'main'
  /** What the signs of the buses say, see signs.ts. Dark until the timetable has come. */
  readonly signs: U<Texture> = { value: signTexture([['', '']]) }
  /** Told which vehicles are near enough to darken and light the road. */
  floor: { begin(): void; push(slot: number): void; end(): void } | null = null
  private readonly planes = new Float64Array(20)
  private readonly metres: Float32Array
  private readonly picked: Uint32Array

  constructor(
    private readonly d: VehicleData,
    readonly o: BodiesOptions,
  ) {
    this.models = d.models
    this.radius = Float32Array.from(d.models, (m) => Math.hypot(m.size[0] / 2, m.size[1] / 2, m.size[2] / 2))
    this.data = new Float32Array(o.moving * TEXELS * 4)
    this.who = new Int32Array(o.moving)
    this.texture = table(this.data, TEXELS * PER_ROW, o.moving / PER_ROW)
    this.parked = new Float32Array(o.still * STILL_TEXELS * 4)
    this.parkedTexture = table(this.parked, STILL_TEXELS * PER_ROW, o.still / PER_ROW)
    this.kinds = kindTexture(d.models)
    this.metres = new Float32Array(o.moving + o.still)
    this.picked = new Uint32Array(o.moving + o.still)
    const mesh = new DataTexture(d.corners, MESH_WIDTH, d.height, RGBAIntegerFormat, UnsignedIntType)
    mesh.internalFormat = 'RGBA32UI'
    mesh.minFilter = mesh.magFilter = NearestFilter
    mesh.needsUpdate = true
    // The page has no more use for the shapes once they are on the graphics card
    mesh.onUpdate = () => {
      mesh.image.data = null as unknown as Uint32Array<ArrayBuffer>
    }
    const shared: Record<string, U<unknown>> = { tMesh: { value: mesh }, tCars: { value: this.texture }, tStill: { value: this.parkedTexture }, tKinds: { value: this.kinds }, uStep: { value: d.step } }
    const lit = (list: U<unknown>): ShaderMaterial =>
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: vert,
        fragmentShader: frag,
        defines: o.highShadows ? { HIGH_SHADOWS: 1 } : {},
        side: FrontSide,
        uniforms: { ...globals(...SURFACE, 'uBendCenter'), ...belongs('road'), ...shared, tList: list, tSigns: this.signs },
      })
    const dark = (list: U<unknown>): ShaderMaterial =>
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: vert,
        fragmentShader: 'out vec4 o; void main() { o = vec4(1.0); }',
        defines: { DEPTH_ONLY: 1 },
        side: DoubleSide,
        uniforms: { ...globals('uBendCenter'), ...shared, tList: list },
      })
    this.near = new Drawn(o.list, CHUNK * 3, lit)
    this.far = new Drawn(4096, BOX * 3, lit)
    this.shade = new Drawn(o.list / 2, CHUNK * 3, dark)
    this.shadeFar = new Drawn(4096, BOX * 3, dark)
    for (const x of [this.near, this.far]) {
      x.mesh.renderOrder = 26
      x.mesh.layers.enable(LAYER_REFLECT)
      this.group.add(x.mesh)
    }
    this.near.mesh.name = 'vehicles'
    this.far.mesh.name = 'vehicles far away'
    // Three.js calls this for the first of the two, which then knows what both have to show
    this.near.mesh.onBeforeRender = (_r, _s, camera) => this.look(camera)
    this.far.mesh.renderOrder = 26.5
    this.shade.mesh.layers.set(LAYER_SHADOW)
    this.shadeFar.mesh.layers.set(LAYER_SHADOW)
    this.shadeFar.mesh.layers.enable(LAYER_SHADOW_FAR)
    this.shade.mesh.onBeforeRender = (_r, _s, camera) => this.cast(camera as OrthographicCamera, this.shade)
    this.shadeFar.mesh.onBeforeRender = (_r, _s, camera) => this.cast(camera as OrthographicCamera, this.shadeFar)
    this.group.add(this.shade.mesh, this.shadeFar.mesh)
    this.group.name = 'traffic'
  }

  model(name: string): number {
    return this.models.findIndex((m) => m.name === name)
  }

  /** Puts one more vehicle into the picture and returns its slot. The caller makes sure that there is room. */
  add(who: number, x: number, y: number, z: number, heading: number, pitch: number, roll: number, steer: number, metres: number, paint: number, model: number, state: number, fade: number, seed: number, dive: number, sway: number, mx: number, my: number, mz: number, speed: number): number {
    const { data } = this
    const slot = this.n++
    let o = slot * TEXELS * 4
    data[o++] = x
    data[o++] = y
    data[o++] = z
    data[o++] = heading
    data[o++] = pitch
    data[o++] = roll
    data[o++] = steer
    data[o++] = metres
    data[o++] = paint
    data[o++] = model + 32 * state
    data[o++] = fade
    data[o++] = seed
    data[o++] = dive
    data[o++] = sway
    data[o++] = 0
    data[o++] = 0
    data[o++] = mx
    data[o++] = my
    data[o++] = mz
    data[o] = speed
    this.who[slot] = who
    return slot
  }

  /** Gives a bus the text on its front, a row of the texture of signs. */
  sign(slot: number, row: number): void {
    this.data[slot * TEXELS * 4 + 15] = row
  }

  /** Has to be called after `data` and `n` are up to date. */
  ready(): void {
    this.texture.needsUpdate = true
  }

  turn(pass: 'main' | 'reflection'): void {
    this.pass = pass
  }

  /** The four side planes of what a camera sees, normals inwards. */
  private frustum(camera: Camera): void {
    const p = camera.projectionMatrix.elements
    const v = camera.matrixWorldInverse.elements
    const m = (r: number, c: number): number => p[r]! * v[c * 4]! + p[4 + r]! * v[c * 4 + 1]! + p[8 + r]! * v[c * 4 + 2]! + p[12 + r]! * v[c * 4 + 3]!
    for (let k = 0; k < 4; k++) {
      const s = k & 1 ? -1 : 1
      const r = k >> 1
      const a = m(3, 0) + s * m(r, 0)
      const b = m(3, 1) + s * m(r, 1)
      const c = m(3, 2) + s * m(r, 2)
      const e = m(3, 3) + s * m(r, 3)
      const l = Math.hypot(a, b, c)
      this.planes[k * 4] = a / l
      this.planes[k * 4 + 1] = b / l
      this.planes[k * 4 + 2] = c / l
      this.planes[k * 4 + 3] = e / l
    }
  }

  private sees(x: number, y: number, z: number, r: number): boolean {
    const q = this.planes
    for (let k = 0; k < 16; k += 4) if (q[k]! * x + q[k + 1]! * y + q[k + 2]! * z + q[k + 3]! < -r) return false
    return true
  }

  /** Lists what the camera sees of the moving and the parked, and says how many pixels a metre covers there. */
  private gather(camera: Camera, least: number): number {
    this.frustum(camera)
    const e = camera.matrixWorldInverse.elements
    const persp = (camera as PerspectiveCamera).isPerspectiveCamera
    const o = camera as OrthographicCamera
    // Pixels a metre covers one metre away, or everywhere in a picture without perspective
    const scale = persp ? 1 / Math.max(G.uPixel.value, 1e-6) : 1024 / Math.max(o.right - o.left, 1)
    let count = 0
    const { data, parked, radius, metres, picked } = this
    for (let k = 0; k < this.n; k++) {
      const i = k * TEXELS * 4
      const x = data[i]!
      const y = data[i + 1]! + 1
      const z = data[i + 2]!
      if (data[i + 10]! <= 0) continue
      const r = radius[data[i + 9]! & 31]!
      const depth = persp ? -(e[2]! * x + e[6]! * y + e[10]! * z + e[14]!) : 1
      const metre = scale / Math.max(depth - r, 1)
      if (metre < least || !this.sees(x, y, z, r)) continue
      metres[count] = metre
      picked[count++] = k
    }
    for (const c of this.cells) {
      const depth = persp ? -(e[2]! * c.x + e[6]! * c.y + e[10]! * c.z + e[14]!) : 1
      if (scale / Math.max(depth - c.radius, 1) < least || !this.sees(c.x, c.y, c.z, c.radius)) continue
      for (let k = c.first; k < c.first + c.count; k++) {
        const i = k * STILL_TEXELS * 4
        if (parked[i + 10]! <= 0) continue
        const x = parked[i]!
        const y = parked[i + 1]! + 1
        const z = parked[i + 2]!
        const r = radius[parked[i + 9]! & 31]!
        const at = persp ? -(e[2]! * x + e[6]! * y + e[10]! * z + e[14]!) : 1
        const metre = scale / Math.max(at - r, 1)
        if (metre < least || !this.sees(x, y, z, r)) continue
        metres[count] = metre
        picked[count++] = k | 32768
      }
    }
    return count
  }

  private kindOf(k: number): number {
    return (k & 32768 ? this.parked[(k & 32767) * STILL_TEXELS * 4 + 9]! : this.data[k * TEXELS * 4 + 9]!) & 31
  }

  private look(camera: Camera): void {
    const main = this.pass === 'main'
    const share = this.o.detail * (main ? 1 : 0.4)
    const n = this.gather(camera, SHARP[3] / Math.min(share * 1.4, 1.5))
    const { first, count, triangles } = this.d
    // How near the finest levels may begin, so that a full car park does not cost more than a phone can give
    const most = this.o.triangles * (main ? 1 : 0.2)
    const sharp = [SHARP[0] / share, SHARP[1] / share, SHARP[2] / share]
    for (let k = 0; k < 6; k++) {
      let sum = 0
      for (let i = 0; i < n; i++) {
        const m = this.metres[i]!
        sum += triangles[this.kindOf(this.picked[i]!) * LEVELS + (m > sharp[0]! ? 0 : m > sharp[1]! ? 1 : m > sharp[2]! ? 2 : 3)]!
      }
      if (sum <= most) break
      for (let i = 0; i < 3; i++) sharp[i]! *= 1.35
    }
    this.near.begin()
    this.far.begin()
    if (main) this.floor?.begin()
    let sum = 0
    for (let i = 0; i < n; i++) {
      const m = this.metres[i]!
      const k = this.picked[i]!
      const level = m > sharp[0]! && main ? 0 : m > sharp[1]! ? 1 : m > sharp[2]! ? 2 : 3
      const at = this.kindOf(k) * LEVELS + level
      const to = level === 3 ? this.far : this.near
      for (let c = 0; c < count[at]!; c++) to.push((k | ((first[at]! + c) << 16)) >>> 0)
      sum += triangles[at]!
      if (main && m > FLOOR / share) this.floor?.push(k)
    }
    this.near.end()
    this.far.end()
    if (main) {
      this.floor?.end()
      this.triangles = sum
      this.shown = n
    }
  }

  /** Near the camera shadows show the shape of a vehicle, farther away a box is enough. */
  private cast(camera: OrthographicCamera, to: Drawn): void {
    const wide = camera.right - camera.left
    const fine = wide < 700
    to.begin()
    if (fine === (to === this.shade) && wide < 9000) {
      const n = this.gather(camera, 0)
      const { first, count } = this.d
      for (let i = 0; i < n; i++) {
        const k = this.picked[i]!
        const at = this.kindOf(k) * LEVELS + (fine ? (wide < 260 ? 1 : 2) : 3)
        for (let c = 0; c < count[at]!; c++) to.push((k | ((first[at]! + c) << 16)) >>> 0)
      }
    }
    to.end()
  }
}

/** One mesh with its list. */
class Drawn {
  readonly mesh: Mesh<InstancedBufferGeometry, ShaderMaterial>
  private readonly list: Uint32Array<ArrayBuffer>
  private readonly texture: DataTexture
  private n = 0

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

function table(data: Float32Array<ArrayBuffer>, width: number, height: number): DataTexture {
  const t = new DataTexture(data, width, height, RGBAFormat, FloatType)
  t.minFilter = t.magFilter = NearestFilter
  t.needsUpdate = true
  return t
}

/** Measures of the models, eight texels each. */
function kindTexture(models: readonly ModelInfo[]): DataTexture {
  const data = new Float32Array(8 * 4 * models.length)
  models.forEach((m, k) => {
    const put = (i: number, v: readonly number[]): void => data.set(v, (k * 8 + i) * 4)
    put(0, [...m.size, m.track])
    put(1, [m.r, m.r2 ?? m.r, m.steer, m.hitch ?? 0])
    put(2, [0, 1, 2, 3].map((i) => m.axles[i] ?? 999))
    put(3, m.cabin ? m.cabin.slice(0, 4) : [0, 0, 0, 0])
    put(4, [m.cabin?.[4] ?? 0, ...(m.lamps[0] ?? [0, 0, 0])])
    put(5, [...m.lamps[1], m.lamps[0] ? 1 : 0])
    if (m.legs) {
      put(6, m.legs[0]!)
      put(7, m.legs[2]!)
    }
  })
  return table(data, 8, models.length)
}
