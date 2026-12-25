/**
 * What boats do to the water, drawn from straight above into the wake map that the river shader reads: foam, calm water and
 * the height of the waves in three nested squares, and in a fourth one the light of the deck lamps on the water. A wake is the
 * boat's own past track carried along by the current, so it is right at any moment and when time runs backwards.
 */
import {
  AdditiveBlending,
  BufferAttribute,
  Color,
  DynamicDrawUsage,
  GLSL3,
  HalfFloatType,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  InterleavedBufferAttribute,
  InterleavedBuffer,
  LinearFilter,
  Mesh,
  OrthographicCamera,
  RGBAFormat,
  Scene,
  ShaderMaterial,
  Vector3,
  Vector4,
  WebGLRenderTarget,
  type PerspectiveCamera,
  type WebGLRenderer,
} from 'three'
import { fix, type Fix } from '../sim/river'
import vert from '../render/shaders/wake.vert.glsl?raw'
import frag from '../render/shaders/wake.frag.glsl?raw'

/** Half widths of the squares in metres: at the wheels, around the camera, the reach of the river; and of the light. */
const HALVES = [120, 480, 2000, 70] as const
/** Metres astern at which a wake is worked out. */
const STEPS = [-60, -14, -5, 0, 5, 12, 22, 34, 50, 70, 95, 125, 160, 200, 250, 310, 380, 460, 560, 680]
/** Metres that a mark on the water moves away in a second of the pattern; any constant keeps foam in its place. */
const PATTERN = 3
const FLOATS = 11

export interface WakeSource {
  /** Where the source was some seconds ago, and how the water moved there. */
  where: (ago: number, out: Fix) => void
  /** Metres from the recorded point ahead to the source. */
  ahead: number
  half: number
  /** Speed through the water, m/s. */
  speed: number
  /** At the wheels, how hard they turn, 0 to 1.3; at the head of a tow, the length of the boat behind the barges and a thousand times the missing corners (Tow.gaps). */
  engine: number
  /** Length of the hull ahead of the wheels, or of everything behind the head. */
  long: number
  /** Own time of the boat, seconds. */
  clock: number
  fade: number
  /** Wheels at the stern, or the head of something pushed through the water. */
  wheels: boolean
}

export class Wakes {
  readonly target: WebGLRenderTarget
  /**
   * East, north, half width and use of each square; the river shader reads the same values. Use is 0 or 1, and 2 for the first
   * one when the camera is so low and a wash so near that its crests hide the water behind them.
   */
  readonly tiles = HALVES.map((h) => new Vector4(0, 0, h, 0))
  private data: Float32Array<ArrayBuffer>
  private buffer: InterleavedBuffer
  private geometry = new InstancedBufferGeometry()
  private scene = new Scene()
  private camera = new OrthographicCamera(-1, 1, 1, -1, 0, 1)
  private index: Uint32Array
  private n = 0
  private triangles = 0
  private at = fix()
  private look = new Vector3()
  private color = new Color()
  private east = new Float64Array(STEPS.length)
  private north = new Float64Array(STEPS.length)
  private astern = new Float64Array(STEPS.length)
  private shed = new Float64Array(STEPS.length)
  /** Middle of the light square, once a boat has asked for it. */
  private lit: { x: number; z: number; away: number } | null = null
  private near: { e: number; n: number; away: number } | null = null
  private low = false

  constructor(
    readonly size: number,
    private capacity = 4000,
  ) {
    this.target = new WebGLRenderTarget(size, size, {
      type: HalfFloatType,
      format: RGBAFormat,
      minFilter: LinearFilter,
      magFilter: LinearFilter,
      depthBuffer: false,
      generateMipmaps: false,
    })
    this.data = new Float32Array(capacity * FLOATS)
    this.buffer = new InterleavedBuffer(this.data, FLOATS)
    this.buffer.setUsage(DynamicDrawUsage)
    const g = this.geometry
    g.setAttribute('aPlace', new InterleavedBufferAttribute(this.buffer, 2, 0))
    g.setAttribute('aStrip', new InterleavedBufferAttribute(this.buffer, 4, 2))
    g.setAttribute('aBoat', new InterleavedBufferAttribute(this.buffer, 4, 6))
    g.setAttribute('aLong', new InterleavedBufferAttribute(this.buffer, 1, 10))
    g.setAttribute('iTile', new InstancedBufferAttribute(new Float32Array([0, 1, 2, 3]), 1))
    this.index = new Uint32Array(capacity * 3)
    const index = new BufferAttribute(this.index, 1)
    index.setUsage(DynamicDrawUsage)
    g.setIndex(index)
    g.instanceCount = 4
    const mesh = new Mesh(
      g,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: vert,
        fragmentShader: frag,
        defines: { TILE_PIXELS: (size / 2).toFixed(1) },
        uniforms: { uTiles: { value: this.tiles }, uTime: { value: 0 } },
        depthTest: false,
        depthWrite: false,
        blending: AdditiveBlending,
        premultipliedAlpha: true,
        transparent: true,
        toneMapped: false,
      }),
    )
    mesh.frustumCulled = false
    this.scene.add(mesh)
  }

  begin(camera: PerspectiveCamera): void {
    this.n = 0
    this.triangles = 0
    this.lit = null
    this.near = null
    camera.getWorldDirection(this.look)
    const flat = Math.hypot(this.look.x, this.look.z) || 1
    this.look.set(this.look.x / flat, 0, this.look.z / flat)
    const { x, y, z } = camera.position
    this.low = y < 130
    const middle = [100, 360, 1500]
    for (let k = 0; k < 3; k++) {
      const t = this.tiles[k]!
      const reach = middle[k]! * Math.min(1, flat * 2)
      this.put(k, x + this.look.x * reach, -(z + this.look.z * reach))
      t.w = y < t.z * 5 ? 1 : 0
    }
    this.tiles[3]!.w = 0
  }

  /** Centres a square on its own grid, so that what stands still on the water does not shimmer when the camera moves. */
  private put(k: number, e: number, n: number): void {
    const t = this.tiles[k]!
    const step = (t.z * 2) / (this.size / 2)
    t.x = Math.round(e / step) * step
    t.y = Math.round(n / step) * step
  }

  private vertex(e: number, n: number, a: number, b: number, s: WakeSource, shed: number): void {
    const d = this.data
    let o = this.n++ * FLOATS
    d[o++] = e
    d[o++] = n
    d[o++] = a
    d[o++] = b
    d[o++] = s.speed
    d[o++] = s.wheels ? 0 : 1
    d[o++] = s.half
    d[o++] = s.engine
    d[o++] = shed
    d[o++] = s.fade
    d[o] = s.long
  }

  /** One strip along the past track. `eye` is the camera, for choosing where the finest square goes. */
  add(s: WakeSource, eye: Vector3): void {
    if (s.speed < 0.35 || this.n + STEPS.length * 2 > this.capacity) return
    const at = this.at
    const last = STEPS.length
    // Along the hull the strip follows the hull, which in a bend lies at an angle to its course; behind it, the past track.
    const hull = s.wheels ? 0 : s.long
    const stretch = s.wheels ? 1 : Math.max(1, (s.long + 520) / STEPS.at(-1)!)
    const joint = s.wheels ? -1 : STEPS.reduce((b, v, i) => (Math.abs(v * stretch - hull) < Math.abs(STEPS[b]! * stretch - hull) ? i : b), 0)
    for (let i = 0; i < last; i++) {
      const wanted = i === joint ? hull : STEPS[i]! * (STEPS[i]! > 0 ? stretch : 1)
      const ago = Math.max(0, (wanted - hull) / s.speed)
      s.where(ago, at)
      const past = Math.min(wanted, hull)
      const lead = s.ahead - past
      // The water has carried the mark along since it was made.
      this.east[i] = at.e + Math.sin(at.h) * lead + at.ce * ago
      this.north[i] = at.n + Math.cos(at.h) * lead + at.cn * ago
      this.shed[i] = (s.clock - ago) * PATTERN - past
    }
    const zero = STEPS.indexOf(0)
    this.astern[zero] = 0
    for (let i = zero + 1; i < last; i++) this.astern[i] = this.astern[i - 1]! + Math.hypot(this.east[i]! - this.east[i - 1]!, this.north[i]! - this.north[i - 1]!)
    for (let i = zero - 1; i >= 0; i--) this.astern[i] = this.astern[i + 1]! - Math.hypot(this.east[i]! - this.east[i + 1]!, this.north[i]! - this.north[i + 1]!)
    const wave = (6.2832 * s.speed * s.speed) / 9.81 / 1.5
    const first = this.n
    for (let i = 0; i < last; i++) {
      const j = Math.max(0, i - 1)
      const k = Math.min(last - 1, i + 1)
      let ae = this.east[k]! - this.east[j]!
      let an = this.north[k]! - this.north[j]!
      const l = Math.hypot(ae, an) || 1
      ae /= l
      an /= l
      const a = this.astern[i]!
      const wide = s.half + Math.max(0, a) * 0.3536 + 2.4 * (0.9 + wave * 0.16 + 0.055 * Math.max(0, a)) + 5
      // Starboard is to the left when looking astern.
      this.vertex(this.east[i]! - an * wide, this.north[i]! + ae * wide, a, wide, s, this.shed[i]!)
      this.vertex(this.east[i]! + an * wide, this.north[i]! - ae * wide, a, -wide, s, this.shed[i]!)
      if (i > 0) this.quad(first + i * 2 - 2, first + i * 2 - 1, first + i * 2 + 1, first + i * 2)
      if (s.wheels && a >= -20 && a < 260) {
        const away = Math.hypot(this.east[i]! - eye.x, -this.north[i]! - eye.z)
        if (away < 900 && away < (this.near?.away ?? Infinity)) this.near = { e: this.east[i]!, n: this.north[i]!, away }
      }
    }
  }

  private quad(a: number, b: number, c: number, d: number): void {
    this.index.set([a, b, c, a, c, d], this.triangles * 3)
    this.triangles += 2
  }

  /** Asks for the light square around a boat; the nearest one gets it. */
  shine(x: number, z: number, away: number): void {
    if (away < 1500 && away < (this.lit?.away ?? Infinity)) this.lit = { x, z, away }
  }

  /** A lamp at a height above the water, thousands of candela, cool or warm. */
  lamp(x: number, z: number, height: number, power: number, warm: boolean, fade: number): void {
    const lit = this.lit
    if (!lit || Math.max(Math.abs(x - lit.x), Math.abs(z - lit.z)) > HALVES[3] || this.n + 4 > this.capacity) return
    const r = Math.min(34, height * 5 + 6)
    const first = this.n
    const d = this.data
    for (const [u, v] of [
      [-1, -1],
      [1, -1],
      [1, 1],
      [-1, 1],
    ] as const)
      d.set([x + u * r, -z + v * r, u * r, v * r, 0, 8, height, power, warm ? 1 : 0, fade, r], this.n++ * FLOATS)
    this.quad(first, first + 1, first + 2, first + 3)
  }

  /** Draws the map. Call after the last strip and before the river is drawn. */
  render(renderer: WebGLRenderer): void {
    if (this.near) {
      this.put(0, this.near.e, this.near.n)
      if (this.low) this.tiles[0]!.w = 2
    }
    if (this.lit) {
      this.put(3, this.lit.x, -this.lit.z)
      this.tiles[3]!.w = 1
    }
    this.geometry.setDrawRange(0, this.triangles * 3)
    this.buffer.needsUpdate = true
    this.geometry.index!.needsUpdate = true
    const keep = renderer.getRenderTarget()
    const alpha = renderer.getClearAlpha()
    renderer.getClearColor(this.color)
    renderer.setRenderTarget(this.target)
    renderer.setClearColor(0, 0)
    renderer.clear(true, false, false)
    if (this.triangles) renderer.render(this.scene, this.camera)
    renderer.setClearColor(this.color, alpha)
    renderer.setRenderTarget(keep)
  }
}
