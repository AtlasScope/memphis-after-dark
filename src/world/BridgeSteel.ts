/**
 * The steel of the bridges: some 40,000 bars kept as numbers in a texture. Every view picks the bars worth drawing, how
 * far each has faded in, and their order from far to near, and hands the graphics card nothing but that list.
 */
import {
  CustomBlending,
  DataTexture,
  DoubleSide,
  DynamicDrawUsage,
  Frustum,
  GLSL3,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Matrix4,
  Mesh,
  NearestFilter,
  OneFactor,
  OneMinusSrcAlphaFactor,
  RGBAIntegerFormat,
  ShaderMaterial,
  Sphere,
  StaticDrawUsage,
  UnsignedIntType,
  Vector3,
  ZeroFactor,
  type PerspectiveCamera,
  type Ray,
} from 'three'
import { globals, LENS, SURFACE, type U } from '../render/globals'
import { LAYER_REFLECT, LAYER_SHADOW, LAYER_SHADOW_FAR } from '../render/Shadows'
import type { Quality } from '../render/quality'
import { TABLE_WIDTH, type BridgeFile } from '../workers/bridges.decode'
import bars from '../render/shaders/bridge.bars.glsl?raw'
import belong from '../render/shaders/bridge.belong.glsl?raw'
import tools from '../render/shaders/bridge.tools.glsl?raw'
import showLight from '../render/shaders/bridge.show.glsl?raw'
import steelVert from '../render/shaders/bridge.steel.vert.glsl?raw'
import steelFrag from '../render/shaders/bridge.steel.frag.glsl?raw'
import castVert from '../render/shaders/bridge.cast.vert.glsl?raw'
import castFrag from '../render/shaders/bridge.cast.frag.glsl?raw'

/** Metres up to which each level of detail is drawn: main members, bracing, minor parts, fine, close, tiny. */
const REACH = [40000, 9000, 1700, 420, 190, 80]
/** Width in pixels from which a bar is drawn with its real sides. */
const SOLID = 2.2
const SCREEN = 5

/** Bars chosen for one view, as an instanced attribute. */
class List {
  readonly mesh: Mesh
  readonly ids: Uint32Array
  private attribute: InstancedBufferAttribute
  private geometry = new InstancedBufferGeometry()

  constructor(capacity: number, sides: number, material: ShaderMaterial, moving: boolean) {
    this.ids = new Uint32Array(capacity)
    this.attribute = new InstancedBufferAttribute(this.ids, 1)
    this.attribute.setUsage(moving ? DynamicDrawUsage : StaticDrawUsage)
    const index: number[] = []
    for (let q = 0; q < sides * 4; q += 4) index.push(q, q + 1, q + 2, q, q + 2, q + 3)
    this.geometry.setIndex(index)
    this.geometry.setAttribute('aBar', this.attribute)
    this.geometry.instanceCount = 0
    this.geometry.boundingSphere = new Sphere(new Vector3(), Infinity)
    this.mesh = new Mesh(this.geometry, material)
    this.mesh.frustumCulled = false
  }

  show(count: number): void {
    this.geometry.instanceCount = count
    this.mesh.visible = count > 0
    this.attribute.clearUpdateRanges()
    this.attribute.addUpdateRange(0, count)
    this.attribute.needsUpdate = true
  }

  get count(): number {
    return this.geometry.instanceCount
  }
}

const STEPS = 2048 // buckets of distance for sorting
const LAYERS = 8
/** South of this line stand the three old bridges, north of it the other two. */
const BETWEEN = 600

export class BridgeSteel {
  readonly meshes: Mesh[] = []
  /** Zones left out for the moment, such as the scaffolds of 2021. */
  readonly hidden = new Set<number>()
  private solid: List
  private thin: List
  private mirror: List
  private order: Uint32Array
  private bucket: Uint16Array
  private starts = new Uint32Array(STEPS * (LAYERS + 1) + 1)
  private ranks = new Uint8Array(LAYERS * 2)
  private frustum = new Frustum()
  private view = new Matrix4()
  private sphere = new Sphere()
  /** Camera, lens and zones of the last choice for each pass: 16 numbers of its matrix, field of view, aspect, pixel, turn. */
  private last = { main: new Float64Array(20), reflection: new Float64Array(20) }
  private turn = 1
  private first: number[] = []

  constructor(
    readonly file: BridgeFile,
    private quality: Quality,
    uniforms: Record<string, U<unknown>>,
    /** Whether a zone stands in every year; only such steel casts shadows. */
    always: (zone: string) => boolean,
  ) {
    const table = new DataTexture(file.table, TABLE_WIDTH, file.rows, RGBAIntegerFormat, UnsignedIntType)
    table.internalFormat = 'RGBA32UI'
    table.minFilter = table.magFilter = NearestFilter
    table.generateMipmaps = false
    table.unpackAlignment = 4
    table.needsUpdate = true
    const shared = { tBars: { value: table }, ...uniforms }
    const make = (thin: boolean) =>
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: `${tools}\n${bars}\n${belong}\n${showLight}\n${steelVert}`,
        fragmentShader: `${tools}\n${bars}\n${showLight}\n${steelFrag}`,
        uniforms: { ...globals(...SURFACE, 'uBendCenter', 'uLampOn', 'uPixel'), uRoadLens: LENS.road, uRailLens: LENS.rail, ...shared },
        defines: { ...(thin ? { THIN: 1 } : {}), ...(quality.highShadows ? { HIGH_SHADOWS: 1 } : {}) },
        side: DoubleSide,
        transparent: true,
        depthWrite: !thin,
        blending: CustomBlending,
        blendSrc: OneFactor,
        blendDst: OneMinusSrcAlphaFactor,
        blendSrcAlpha: ZeroFactor,
        blendDstAlpha: OneFactor,
      })
    const strips = make(true)
    const n = file.head.bars
    this.order = new Uint32Array(n)
    this.bucket = new Uint16Array(n)
    this.solid = new List(n, 6, make(false), true)
    this.thin = new List(n, 1, strips, true)
    this.mirror = new List(n, 1, strips, true)
    this.solid.mesh.renderOrder = 530
    this.thin.mesh.renderOrder = 531
    this.mirror.mesh.renderOrder = 531
    this.mirror.mesh.layers.set(LAYER_REFLECT)

    // Shadows: main members and bracing, always the same list
    const cast = new List(
      n,
      1,
      new ShaderMaterial({ glslVersion: GLSL3, vertexShader: `${tools}\n${bars}\n${castVert}`, fragmentShader: castFrag, uniforms: { tBars: shared.tBars, uMapSize: { value: quality.shadowSize } }, side: DoubleSide }),
      false,
    )
    cast.mesh.layers.set(LAYER_SHADOW)
    cast.mesh.layers.enable(LAYER_SHADOW_FAR)
    let at = 0
    let k = 0
    for (const b of file.head.blocks) {
      this.first.push(at)
      if (always(file.head.zones[b[15]!]![0])) for (let i = 0; i < b[9]! + b[10]!; i++) cast.ids[k++] = at + i
      at += b[9]! + b[10]! + b[11]! + b[12]! + b[13]! + b[14]!
    }
    cast.show(k)
    this.meshes.push(this.solid.mesh, this.thin.mesh, this.mirror.mesh, cast.mesh)
  }

  /** Bars drawn with all sides, as strips, and in the mirror: for measurements. */
  get counts(): [number, number, number] {
    return [this.solid.count, this.thin.count, this.mirror.count]
  }

  /** Puts a zone on stage or takes it away. */
  show(zone: number, on: boolean): void {
    if (on !== this.hidden.has(zone)) return
    if (on) this.hidden.delete(zone)
    else this.hidden.add(zone)
    this.turn++
  }

  /** Chooses and sorts the bars for a camera; does nothing while it stands still. */
  choose(camera: PerspectiveCamera, pass: 'main' | 'reflection', pixel: number): void {
    const e = camera.matrixWorld.elements
    const last = this.last[pass]
    let same = last[16] === camera.fov && last[17] === camera.aspect && last[18] === pixel && last[19] === this.turn
    for (let i = 0; same && i < 16; i++) same = last[i] === e[i]
    if (same) return
    last.set(e)
    last[16] = camera.fov
    last[17] = camera.aspect
    last[18] = pixel
    last[19] = this.turn
    this.frustum.setFromProjectionMatrix(this.view.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), camera.coordinateSystem, camera.reversedDepth)
    const mirror = pass === 'reflection'
    const { place, girth, kind, layer, head } = this.file
    const x = e[12]!
    const y = e[13]!
    const z = e[14]!
    // Strips write no depth, and the distance of their middles does not tell which of two long ones lies on the other. So
    // floor beams, stringers, ties and rails are drawn in layers: upwards for a camera above them, else downwards.
    const ranks = this.ranks
    for (let l = 0; l < LAYERS - 1; l++) {
      const up = l ? l - 1 : LAYERS - 2
      ranks[l] = z < BETWEEN ? up : up + 1
      ranks[LAYERS + l] = LAYERS - 2 - up + (z < BETWEEN ? 0 : 1)
    }
    ranks[LAYERS - 1] = ranks[2 * LAYERS - 1] = z < BETWEEN ? LAYERS - 1 : 0
    const reach = this.quality.detail ** 0.6 * Math.min(1.6, 0.0011 / pixel) // fewer pixels, shorter reach
    const least = this.quality.samples > 2 ? SOLID : SOLID * 1.3
    const classes = mirror ? 2 : 6
    const starts = this.starts.fill(0)
    let n = 0
    for (let k = 0; k < head.blocks.length; k++) {
      const b = head.blocks[k]!
      if (this.hidden.has(b[15]!)) continue
      this.sphere.center.set(b[3]!, b[4]!, b[5]!)
      this.sphere.radius = b[6]!
      if (!this.frustum.intersectsSphere(this.sphere)) continue
      const near = Math.hypot(b[3]! - x, b[4]! - y, b[5]! - z) - b[6]!
      let i = this.first[k]!
      for (let c = 0; c < classes; c++) {
        const end = i + b[9 + c]!
        const far = REACH[c]! * reach
        if (near > far) {
          i = end
          continue
        }
        for (; i < end; i++) {
          const dx = place[i * 4]! - x
          const dy = place[i * 4 + 1]! - y
          const dz = place[i * 4 + 2]! - z
          const d = Math.sqrt(dx * dx + dy * dy + dz * dz)
          if (d > far + place[i * 4 + 3]!) continue
          let fade = (far - d) / (0.18 * far)
          fade = fade >= 1 ? 255 : fade <= 0 ? 0 : Math.round(fade * 255)
          if (!fade) continue
          const size = Math.max(girth[i * 2]!, girth[i * 2 + 1]!) / (Math.max(d - place[i * 4 + 3]!, 1) * pixel)
          const strip = mirror || size < least || kind[i]! >> 4 === SCREEN
          // Far bars first: logarithmic steps, a quarter of a percent of the distance
          const s = STEPS - 1 - Math.min(STEPS - 1, Math.floor(Math.log2(1 + d) * 128))
          const q = strip ? (1 + ranks[layer[i]! + (dy < 0 ? 0 : LAYERS)]!) * STEPS + s : s
          this.order[n] = (i | (fade << 24)) >>> 0
          this.bucket[n++] = q
          starts[q + 1]!++
        }
      }
    }
    let solids = 0
    for (let q = 0; q < STEPS * (LAYERS + 1); q++) {
      starts[q + 1]! += starts[q]!
      if (q === STEPS - 1) solids = starts[STEPS]!
    }
    const a = this.solid.ids
    const b = mirror ? this.mirror.ids : this.thin.ids
    for (let j = 0; j < n; j++) {
      const to = starts[this.bucket[j]!]!++
      if (to < solids) a[to] = this.order[j]!
      else b[to - solids] = this.order[j]!
    }
    if (mirror) this.mirror.show(n)
    else {
      this.solid.show(solids)
      this.thin.show(n - solids)
    }
  }

  /** The nearest bar along a ray: its distance and zone. */
  pick(ray: Ray, pixel: number): { distance: number; zone: number } | null {
    const { place, girth, table, head } = this.file
    const { origin: o, direction: d } = ray
    const f = new Float32Array(table.buffer)
    let best: { distance: number; zone: number } | null = null
    head.blocks.forEach((b, k) => {
      if (this.hidden.has(b[15]!)) return
      this.sphere.center.set(b[3]!, b[4]!, b[5]!)
      this.sphere.radius = b[6]! + 6
      if (!ray.intersectsSphere(this.sphere)) return
      const end = this.first[k]! + b[9]! + b[10]! + b[11]! + b[12]!
      for (let i = this.first[k]!; i < end; i++) {
        // Closest approach of the ray and the middle line of the bar
        const t = i * 12
        const half = place[i * 4 + 3]!
        const ax = (f[t + 4]! - f[t]!) / (2 * half)
        const ay = (f[t + 5]! - f[t + 1]!) / (2 * half)
        const az = (f[t + 6]! - f[t + 2]!) / (2 * half)
        const wx = o.x - place[i * 4]!
        const wy = o.y - place[i * 4 + 1]!
        const wz = o.z - place[i * 4 + 2]!
        const m = d.x * ax + d.y * ay + d.z * az
        const wd = wx * d.x + wy * d.y + wz * d.z
        const wa = wx * ax + wy * ay + wz * az
        const det = 1 - m * m
        const s = Math.max(-half, Math.min(half, det > 1e-6 ? (wa - m * wd) / det : 0))
        const r = m * s - wd
        if (r <= 0 || (best && r >= best.distance)) continue
        const gap = Math.hypot(wx + d.x * r - ax * s, wy + d.y * r - ay * s, wz + d.z * r - az * s)
        if (gap < 0.5 * Math.max(girth[i * 2]!, girth[i * 2 + 1]!) + r * pixel * 2) best = { distance: r, zone: b[15]! }
      }
    })
    return best
  }
}
