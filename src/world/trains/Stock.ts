/* oxlint-disable no-underscore-dangle -- the renderer looks for these names on a batched mesh */
/**
 * Draws all rolling stock of one file in one call per pass, as src/world/vessels/Fleet.ts does with boats. New here: trucks
 * are copies of their own that take the level of the car above them, thin rails keep their share of a pixel, lettering and
 * graffiti come from lists, and panes that can be seen through are drawn in a pass of their own.
 */
import {
  BufferAttribute,
  BufferGeometry,
  CustomBlending,
  DataTexture,
  DoubleSide,
  FloatType,
  FrontSide,
  GLSL3,
  Matrix4,
  NearestFilter,
  OneFactor,
  OneMinusSrcAlphaFactor,
  RGBAFormat,
  ShaderMaterial,
  Sphere,
  UnsignedByteType,
  Vector3,
  type Camera,
  type OrthographicCamera,
  type PerspectiveCamera,
  type Texture,
} from 'three'
import type { ChannelId } from '../../city/types'
import { belongs, globals, SURFACE, type U } from '../../render/globals'
import { LAYER_REFLECT, LAYER_SHADOW } from '../../render/Shadows'
import type { FleetData } from '../../workers/fleet.decode'
import { Parts } from '../vessels/Fleet'
import vert from '../../render/shaders/stock.vert.glsl?raw'
import frag from '../../render/shaders/stock.frag.glsl?raw'
import pane from '../../render/shaders/stock.pane.glsl?raw'

const TEXELS = 4
const WIDE = 64

/** kind, x, y, z, and the direction it faces: -1 the front, 1 the rear. Red lamps of crossings add which of the pair they are. */
export type StockLamp = readonly [kind: 'head' | 'nose' | 'ditch' | 'marker' | 'red', x: number, y: number, z: number, facing: number, turn?: number]

export interface StockInfo {
  /** Which stored mesh serves the near, middle and far level; -1 for none. */
  levels: number[]
  lamps: StockLamp[]
  marks: {
    /** Metres from the middle of the car to the middle of each truck, and the model that hangs there near by. */
    trucks?: number
    bogie?: string
    stack?: number[]
    doors?: number[][]
    bulbs?: number[][]
    /** Eyes of a passenger by the window, looking ahead. */
    seat?: number[]
    wire?: number
  }
}

export interface StockHead {
  meshes: [string, number, number][]
  models: Record<string, StockInfo>
  paint: number[][][]
  rows: string[]
  names: string[]
  places: number[][]
  schemes: [string, number[]][]
  cards: number[][]
  signs: number[][]
}

/** Where one copy stands and how it looks. */
export interface Placed {
  model: number
  x: number
  /** Top of the rail. */
  y: number
  z: number
  /** Radians clockwise from north. */
  heading: number
  pitch: number
  roll: number
  /** Metres run, for the wheels. */
  run: number
  /** Doors: 0 shut to 1 open on the right side, negative on the left. Engines: bits of the lamps that burn. */
  state: number
  paint: number
  scheme: number
  number: number
  seed: number
  /** 0 to 1; between the two the copy dissolves. */
  fade: number
  /** Light inside and on the number boards. */
  lit: number
  words: number
  /** Rows of paint of two containers, the upper one times 256; -1 without. */
  boxes: number
  /** The copy whose level this one takes; -1 for itself. */
  lead: number
}

export const blank = (): Placed => ({ model: 0, x: 0, y: 0, z: 0, heading: 0, pitch: 0, roll: 0, run: 0, state: 0, paint: 0, scheme: 0, number: 0, seed: 0, fade: 1, lit: 0, words: 0, boxes: -1, lead: -1 })

export interface StockOptions {
  channel: ChannelId
  highShadows: boolean
  /** Below 1 the finer levels start closer to the camera. */
  detail: number
  letters: Texture
  graffiti: Texture
  /** Whether water and wet streets mirror it. */
  reflect?: boolean
}

export class Stock {
  readonly mesh: Parts
  /** Windows one looks through; only trolleys have them. */
  readonly panes: Parts | null = null
  readonly models: string[]
  readonly names: readonly string[]
  /** Triangles sent in the last main pass, for the report. */
  triangles = 0
  copies = 0
  private twin: Parts
  private info: StockInfo[]
  private levels: Int32Array
  private glazed: Uint8Array
  private spans: Float64Array
  private data: Float32Array<ArrayBuffer>
  private texture: DataTexture
  private kind: Int32Array
  private lead: Int32Array
  private sphere: Float64Array
  private rows: Map<string, number>
  private lists: Map<string, number>
  private n = 0
  private pass: 'main' | 'reflection' = 'main'
  private m = new Matrix4()
  private planes = new Float64Array(16)
  private near: U<number> = { value: 100 }

  constructor(
    d: FleetData,
    readonly capacity: number,
    private o: StockOptions,
  ) {
    const head = d.head as unknown as StockHead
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
    this.spans = d.spans
    this.models = Object.keys(head.models)
    this.names = head.names
    this.info = Object.values(head.models)
    const number = new Map(head.meshes.map(([name], k) => [name, k]))
    this.levels = new Int32Array(this.models.length * 3).fill(-1)
    this.models.forEach((name, k) => this.info[k]!.levels.forEach((l, i) => l >= 0 && (this.levels[k * 3 + i] = number.get(`${name}@${l}`)!)))
    this.glazed = Uint8Array.from(this.models, (name) => (name.endsWith('.glass') ? 1 : 0))
    this.rows = new Map(head.rows.map((r, k) => [r, k]))
    this.lists = new Map(head.schemes.map(([name], k) => [name, k]))

    this.data = new Float32Array(capacity * TEXELS * 4)
    this.texture = new DataTexture(this.data, 64 * TEXELS, capacity / 64, RGBAFormat, FloatType)
    this.kind = new Int32Array(capacity)
    this.lead = new Int32Array(capacity)
    this.sphere = new Float64Array(capacity * 4)

    const uniforms = {
      ...globals(...SURFACE, 'uBendCenter'),
      ...belongs(o.channel),
      uNear: this.near,
      tPaint: { value: paintTexture(head.paint) },
      tMarks: { value: marksTexture(head) },
      tLetters: { value: o.letters },
      tGraffiti: { value: o.graffiti },
    }
    const main = new ShaderMaterial({ glslVersion: GLSL3, vertexShader: vert, fragmentShader: frag, defines: o.highShadows ? { HIGH_SHADOWS: 1 } : {}, side: FrontSide, uniforms, alphaToCoverage: true })
    const depth = new ShaderMaterial({ glslVersion: GLSL3, vertexShader: vert, fragmentShader: 'out vec4 o; void main() { o = vec4(1.0); }', defines: { DEPTH_ONLY: 1 }, side: DoubleSide })
    this.mesh = new Parts(g, main, this.texture, capacity)
    this.mesh.name = 'stock'
    this.mesh.renderOrder = 27
    if (o.reflect !== false) this.mesh.layers.enable(LAYER_REFLECT)
    this.mesh.onBeforeRender = (_r, _s, camera) => {
      this.choose(this.mesh, camera, this.pass === 'main' ? 1 : 0.45)
      main.uniformsNeedUpdate = true
    }
    this.twin = new Parts(g, depth, this.texture, capacity)
    this.twin.layers.set(LAYER_SHADOW)
    this.twin.onBeforeRender = (_r, _s, camera) => this.choose(this.twin, camera, 1)
    this.mesh.add(this.twin)
    if (this.glazed.some((v) => v)) {
      const glass = new ShaderMaterial({ glslVersion: GLSL3, vertexShader: vert, fragmentShader: pane, side: DoubleSide, uniforms, transparent: true, depthWrite: false, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor })
      this.panes = new Parts(g, glass, this.texture, 64)
      this.panes.renderOrder = 508
      this.panes.onBeforeRender = (_r, _s, camera) => {
        this.choose(this.panes!, camera, 1)
        glass.uniformsNeedUpdate = true
      }
      this.mesh.add(this.panes)
    }
  }

  model(name: string): number {
    const k = this.models.indexOf(name)
    if (k < 0) throw new Error(`no model called ${name}`)
    return k
  }
  about(model: number): StockInfo {
    return this.info[model]!
  }
  paint(row: string): number {
    return this.rows.get(row) ?? 0
  }
  /** The list of lettering of a kind of car, or none. */
  scheme(name: string): number {
    return this.lists.get(name) ?? 0
  }
  word(name: string): number {
    return Math.max(this.names.indexOf(name), 0)
  }

  /** Metres from the camera within which copies are drawn in their finest form, by what the last picture was taken with. */
  reach(): number {
    return this.near.value
  }

  begin(): void {
    this.n = 0
  }

  /** Puts one copy on the list and returns its number, for the trucks below it. */
  add(p: Placed): number {
    if (this.n >= this.capacity) return -1
    const k = this.n++
    const d = this.data
    let o = k * TEXELS * 4
    d[o++] = p.x
    d[o++] = p.y
    d[o++] = p.z
    d[o++] = p.heading
    d[o++] = p.pitch
    d[o++] = p.roll
    d[o++] = p.run
    d[o++] = p.state
    d[o++] = p.paint
    d[o++] = p.scheme
    d[o++] = p.number
    d[o++] = p.seed
    d[o++] = p.fade
    d[o++] = p.lit
    d[o++] = p.words
    d[o] = p.boxes
    this.kind[k] = p.model
    this.lead[k] = p.lead < 0 ? k : p.lead
    const s = this.levels[p.model * 3]! * 6
    const c = Math.cos(p.heading)
    const q = Math.sin(p.heading)
    const e = this.spans[s + 2]!
    const z = this.spans[s + 4]!
    this.sphere[k * 4] = p.x + e * c - z * q
    this.sphere[k * 4 + 1] = p.y + this.spans[s + 3]!
    this.sphere[k * 4 + 2] = p.z + e * q + z * c
    this.sphere[k * 4 + 3] = this.spans[s + 5]!
    return k
  }

  end(): void {
    this.texture.needsUpdate = true
    this.copies = this.n
    this.mesh.visible = this.n > 0
  }

  /** Tells the drawer which pass comes next. */
  beforePass(pass: 'main' | 'reflection'): void {
    this.pass = pass
  }

  /** Lists what a camera sees, each copy at the level of detail its size on screen deserves. */
  private choose(parts: Parts, camera: Camera, share: number): void {
    const m = this.m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).elements
    const persp = (camera as PerspectiveCamera).isPerspectiveCamera
    const eye = camera.matrixWorld.elements
    // Pixels per metre at one metre away (or anywhere, for the parallel light of the shadow maps).
    const sharp = (persp ? 1 / Math.tan(((camera as PerspectiveCamera).fov * Math.PI) / 360) : 1) * 540 * share * this.o.detail
    const flat = persp ? 0 : 2048 / Math.max((camera as OrthographicCamera).right - (camera as OrthographicCamera).left, 1)
    if (persp) this.near.value = sharp / 8
    const q = this.planes
    for (let k = 0; k < 4; k++) {
      const s = k & 1 ? -1 : 1
      const r = k >> 1
      const a = m[3]! + s * m[r]!
      const b = m[7]! + s * m[4 + r]!
      const c = m[11]! + s * m[8 + r]!
      const l = Math.hypot(a, b, c)
      q[k * 4] = a / l
      q[k * 4 + 1] = b / l
      q[k * 4 + 2] = c / l
      q[k * 4 + 3] = (m[15]! + s * m[12 + r]!) / l
    }
    const glass = parts === this.panes
    let count = 0
    let triangles = 0
    for (let k = 0; k < this.n; k++) {
      const kind = this.kind[k]!
      if ((this.glazed[kind] === 1) !== glass) continue
      const x = this.sphere[k * 4]!
      const y = this.sphere[k * 4 + 1]!
      const z = this.sphere[k * 4 + 2]!
      const r = this.sphere[k * 4 + 3]!
      let out = false
      for (let j = 0; j < 16 && !out; j += 4) out = q[j]! * x + q[j + 1]! * y + q[j + 2]! * z + q[j + 3]! < -r
      if (out) continue
      const l = this.lead[k]! * 4
      const big = this.sphere[l + 3]!
      let metre = flat
      if (persp) {
        // By distance and not by depth, as reach() is: else a car at the edge of the picture would stand there without its trucks.
        const away = Math.hypot(eye[12]! - this.sphere[l]!, eye[13]! - this.sphere[l + 1]!, eye[14]! - this.sphere[l + 2]!)
        metre = sharp / Math.max(away - big * 0.7, 1)
      }
      if (metre * r < 0.7) continue // smaller than a pixel
      const level = !persp ? (metre > 6 ? 1 : 2) : metre > 8 ? 0 : metre > 1.7 ? 1 : 2
      const mesh = this.levels[kind * 3 + level]!
      if (mesh < 0 || count >= this.capacity || (glass && count >= 64)) continue
      const s = mesh * 6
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
  rows.forEach((row, r) => row.forEach((c, k) => data.set(c, (r * 16 + k) * 4)))
  const t = new DataTexture(data, 16, rows.length, RGBAFormat, UnsignedByteType)
  t.needsUpdate = true
  return t
}

/** First row: the words single cars choose from. Second: advertising cards, and from texel 32 the boards and figures. Then a row for each list. */
function marksTexture(head: StockHead): DataTexture {
  const rows = head.schemes.length + 2
  const data = new Float32Array(WIDE * rows * 4)
  head.places.forEach((p, k) => data.set(p, k * 8))
  head.cards.forEach((c, k) => data.set(c, (WIDE + k * 2) * 4))
  head.signs.forEach((c, k) => data.set(c, (WIDE + 32 + k) * 4))
  head.schemes.forEach(([, list], k) => data.set(list, (k + 2) * WIDE * 4))
  const t = new DataTexture(data, WIDE, rows, RGBAFormat, FloatType)
  t.minFilter = t.magFilter = NearestFilter
  t.needsUpdate = true
  return t
}
