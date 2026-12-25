/**
 * Wires, and the straight members of whatever holds them up.
 *
 * Supports, the bars each kind of them is made of and the places where wires hang are numbers in textures. A draw call is
 * a list of small integers: which bar of which support, or from which hold to which other. So thousands of spans cost two
 * draw calls, a new view only means a new list, and nothing is stored for a tower but its place and height.
 *
 * Whatever is thinner than a pixel is drawn a pixel wide and pale: as much of the background is covered as the real thing
 * would cover, or as many times more as a pixel is coarser than the eye, so that a far wire stands as plainly against the
 * sky as it does for somebody who is there (plain() in wire_light). That neither flickers nor makes a black line of it.
 */
import {
  CustomBlending,
  DataTexture,
  DoubleSide,
  DynamicDrawUsage,
  Float32BufferAttribute,
  FloatType,
  GLSL3,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  NearestFilter,
  OneFactor,
  OneMinusSrcAlphaFactor,
  RGBAFormat,
  ShaderMaterial,
  Sphere,
  Vector2,
  Vector3,
  Vector4,
  ZeroFactor,
  type Scene,
} from 'three'
import { BAR, type Bars } from './bars'
import { belongs, globals, SKY, SURFACE, type U } from './globals'
import { LAYER_REFLECT, LAYER_SHADOW } from './Shadows'
import type { Quality } from './quality'
import barFrag from './shaders/wire.bar.frag.glsl?raw'
import barVert from './shaders/wire.bar.vert.glsl?raw'
import castFrag from './shaders/wire.cast.frag.glsl?raw'
import castVert from './shaders/wire.cast.vert.glsl?raw'
import wireFrag from './shaders/wire.frag.glsl?raw'
import wireVert from './shaders/wire.vert.glsl?raw'

/** x across the line, y up, z along it, length of the insulator string, and what is held: 0 phase, 1 shield, 2 neutral, 3 cable. */
export type Hold = readonly [x: number, y: number, z: number, string: number, what: number]

export interface Kind {
  name: string
  /** Height as modelled, height of the waist below which it stretches, half width at the foot and at the waist. */
  size: readonly [number, number, number, number]
  /** Number of the first bar, then how many there are of each level: main, bracing, small parts, far, and those drawn near and far. */
  bars: readonly [first: number, main: number, brace: number, fine: number, far: number, both: number]
  holds: readonly Hold[]
}

/** Every support that may hold a wire. Arrays of equal length; x east, y up, z south. */
export interface Supports {
  count: number
  x: Float32Array
  y: Float32Array
  z: Float32Array
  /** Direction of the line, radians clockwise from north. */
  turn: Float32Array
  height: Float32Array
  kind: Uint8Array
  /** 1 where the line ends or bends, so that the insulators lie in the line. */
  pull: Uint8Array
  /** 1 on street poles that carry a lamp: they are drawn a little stouter, round the pole that comes with the lamp. */
  lamp: Uint8Array
}

/** What a wire is; the thickness goes with it. */
export const WIRE = { hv161: 0, hv500: 1, shield: 2, phase: 3, neutral: 4, cable: 5, hv115: 6, taut: 7 } as const

/**
 * How tight each kind of wire hangs: metres of tension over weight, at 15 degrees. The three high voltage kinds are measured,
 * middle values of 28 spans in the lidar of 2017 and 2023 (pipeline/grid_lidar.py sag); the others are usual ones. The last
 * is for the longest spans, which would touch the ground otherwise (pipeline/grid.py lift).
 */
export const CURVE = [1300, 1350, 1750, 480, 400, 330, 1000, 2400] as const

const WIDE = 1024

function table(texels: number): { data: Float32Array<ArrayBuffer>; rows: number } {
  const rows = Math.max(1, Math.ceil(texels / WIDE))
  return { data: new Float32Array(rows * WIDE * 4), rows }
}

function texture(data: Float32Array<ArrayBuffer>, width: number, rows: number): DataTexture {
  const t = new DataTexture(data, width, rows, RGBAFormat, FloatType)
  t.minFilter = t.magFilter = NearestFilter
  t.generateMipmaps = false
  t.needsUpdate = true
  return t
}

/** The tables all lists refer to. */
export class WireTables {
  readonly uniforms: Record<string, U<unknown>>
  /** Load of each line as a share of what it can carry; set `load.needsUpdate` after a change. */
  readonly load: DataTexture
  /** Where the levels end: small parts, single members, whole street poles, whole towers. */
  readonly steps = new Vector4(350, 1300, 1100, 8500)
  readonly reach = new Vector2(900, 2600)
  /** Warmth of the conductors above 15 degrees: what air and sun do, what a full load adds, street wires. */
  readonly warm = new Vector4(10, 40, 20, 0)

  constructor(
    readonly kinds: readonly Kind[],
    readonly bars: Bars,
    readonly supports: Supports,
    /** Number of the first pole of the street network; those are drawn less far. */
    readonly street: number,
    lines: number,
  ) {
    const s = supports
    const a = table(s.count * 2)
    for (let i = 0, o = 0; i < s.count; i++, o += 8) {
      a.data[o] = s.x[i]!
      a.data[o + 1] = s.y[i]!
      a.data[o + 2] = s.z[i]!
      a.data[o + 3] = s.turn[i]!
      a.data[o + 4] = s.height[i]!
      a.data[o + 5] = s.kind[i]! * 2 + s.pull[i]!
      a.data[o + 6] = s.lamp[i] ? 1.3 : 1
      a.data[o + 7] = ((i * 0.61803398875) % 1) as number
    }
    const n = bars.length / BAR
    const b = table(n * 3)
    for (let i = 0; i < n; i++) {
      const o = i * 12
      const q = i * BAR
      for (let k = 0; k < 8; k++) b.data[o + k] = bars[q + k]!
      b.data[o + 8] = bars[q + 8]!
      b.data[o + 9] = bars[q + 10]!
      b.data[o + 10] = bars[q + 9]!
      b.data[o + 11] = bars[q + 11]!
    }
    const rows = kinds.length
    const size = new Float32Array(rows * 8)
    const holds = new Float32Array(32 * rows * 4)
    kinds.forEach((k, i) => {
      size.set(k.size, i * 4)
      size[(rows + i) * 4] = k.bars[0]
      k.holds.forEach((h, j) => holds.set(h.slice(0, 4), (i * 32 + j) * 4))
    })
    this.load = texture(new Float32Array(Math.max(lines, 1) * 4), Math.max(lines, 1), 1)
    this.uniforms = {
      tSupport: { value: texture(a.data, WIDE, a.rows) },
      tBar: { value: texture(b.data, WIDE, b.rows) },
      tKind: { value: texture(size, rows, 2) },
      tHold: { value: texture(holds, 32, rows) },
      tLoad: { value: this.load },
      uSteps: { value: this.steps },
      uReach: { value: this.reach },
      uWarm: { value: this.warm },
      uStreet: { value: street },
    }
  }

  /** Sets how far things are drawn for a number of pixels per radian and a tier of detail. */
  aim(pixel: number, detail: number): void {
    const zoom = Math.min(5, Math.max(0.6, 0.00077 / pixel)) * detail ** 0.45
    this.steps.set(330 * zoom, 1250 * zoom, 1050 * zoom, Math.min(8500 * zoom, 26000))
    this.reach.set(820 * zoom, 2600 * zoom)
  }

  /** Where a wire leaves a support, world metres, without the sway of its string. */
  held(support: number, hold: number, out = new Vector3()): Vector3 {
    const s = this.supports
    const k = this.kinds[s.kind[support]!]!
    const h = k.holds[hold]!
    const c = Math.cos(s.turn[support]!)
    const q = Math.sin(s.turn[support]!)
    const y = h[1] + s.height[support]! - k.size[0] - (s.pull[support] ? 0 : h[3])
    return out.set(s.x[support]! + h[0] * c + h[2] * q, s.y[support]! + y, s.z[support]! + h[0] * q - h[2] * c)
  }
}

const premultiplied = {
  transparent: true,
  depthWrite: false,
  blending: CustomBlending,
  blendSrc: OneFactor,
  blendDst: OneMinusSrcAlphaFactor,
  blendSrcAlpha: ZeroFactor,
  blendDstAlpha: OneFactor,
} as const

/** A growing list of whole numbers for one instanced draw call. */
class List {
  readonly mesh: Mesh
  readonly geometry = new InstancedBufferGeometry()
  protected data: Uint32Array
  protected n = 0
  private attribute: InstancedBufferAttribute

  constructor(
    private name: string,
    private size: number,
    capacity: number,
    material: ShaderMaterial,
  ) {
    this.data = new Uint32Array(capacity * size)
    this.attribute = this.attach()
    this.geometry.instanceCount = 0
    this.geometry.boundingSphere = new Sphere(new Vector3(), Infinity)
    this.mesh = new Mesh(this.geometry, material)
    this.mesh.frustumCulled = false
    this.mesh.matrixAutoUpdate = false
  }

  private attach(): InstancedBufferAttribute {
    const a = new InstancedBufferAttribute(this.data, this.size)
    a.setUsage(DynamicDrawUsage)
    this.geometry.setAttribute(this.name, a)
    return a
  }

  begin(): void {
    this.n = 0
  }

  /** Makes room for more; a list that has outgrown its buffer gets a new one. */
  protected room(more: number): void {
    if ((this.n + more) * this.size <= this.data.length) return
    const old = this.data
    this.data = new Uint32Array(Math.max(old.length * 2, (this.n + more) * this.size))
    this.data.set(old)
    this.geometry.deleteAttribute(this.name)
    this.attribute = this.attach()
    // A geometry whose attribute was replaced has to forget its bindings
    this.geometry.dispose()
  }

  end(): void {
    this.geometry.instanceCount = this.n
    this.mesh.visible = this.n > 0
    this.attribute.clearUpdateRanges()
    this.attribute.addUpdateRange(0, this.n * this.size)
    this.attribute.needsUpdate = true
  }

  get count(): number {
    return this.n
  }

  addTo(scene: Scene): this {
    scene.add(this.mesh)
    return this
  }
}

/** Wires as ribbons along their hanging curves. One draw call. */
export class WireField extends List {
  constructor(
    readonly tables: WireTables,
    capacity: number,
    segments: number,
  ) {
    super(
      'aWire',
      4,
      capacity,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: wireVert,
        fragmentShader: wireFrag,
        defines: { SEGMENTS: segments },
        uniforms: {
          ...globals(
            ...SKY,
            'uBendCenter',
            'uPixel',
            'uWind',
            'uKeyDir',
            'uKeyColor',
            'uCloudShadow',
            'uClipY',
            'tLight',
            'uLightRect',
            'uLightFarRect',
            'uLampColor',
            'uLampLevel',
            'uWarmLevel',
          ),
          ...belongs('power'),
          ...tables.uniforms,
        },
        side: DoubleSide,
        ...premultiplied,
      }),
    )
    const at: number[] = []
    const index: number[] = []
    for (let i = 0; i <= segments; i++) {
      at.push(i / segments, -1, 0, i / segments, 1, 0)
      if (i < segments) index.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2)
    }
    this.geometry.setAttribute('position', new Float32BufferAttribute(at, 3))
    this.geometry.setIndex(index)
    this.mesh.renderOrder = 540
  }

  /** A wire from hold `ha` of support `a` to hold `hb` of support `b`. `line` is the row in the table of loads, or 0. */
  add(a: number, b: number, ha: number, hb: number, kind: number, line = 0): void {
    this.put(a | (ha << 20), b | (hb << 20), kind, line, CURVE[kind]!)
  }

  /** The slack that carries the current round support `m`, coming from `a` and going on to `b`. */
  loop(a: number, m: number, b: number, ha: number, hm: number, hb: number, kind: number, line = 0): void {
    this.put(a | (ha << 20), b | (hb << 20), kind | (hm << 11), line, -(m + 1))
  }

  private put(a: number, b: number, kind: number, line: number, curve: number): void {
    const bundle = (kind & 255) === WIRE.hv500 ? 3 : 1
    this.room(bundle)
    for (let i = 0; i < bundle; i++) {
      const o = this.n++ * 4
      this.data[o] = a
      this.data[o + 1] = b
      this.data[o + 2] = (kind | ((bundle > 1 ? i + 1 : 0) << 8) | (line << 16)) >>> 0
      bits[0] = curve
      this.data[o + 3] = whole[0]!
    }
  }
}
const bits = new Float32Array(1)
const whole = new Uint32Array(bits.buffer)

/** Bars with their real sides where they are wide enough, or everything thinner as ribbons. One draw call. */
export class BarField extends List {
  constructor(tables: WireTables, quality: Quality, capacity: number, solid: boolean) {
    super(
      'aBar',
      1,
      capacity,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: barVert,
        fragmentShader: barFrag,
        defines: { ...(solid ? { SOLID: 1 } : {}), ...(quality.highShadows ? { HIGH_SHADOWS: 1 } : {}) },
        uniforms: { ...globals(...SURFACE, 'uBendCenter'), ...belongs('power'), ...tables.uniforms },
        side: DoubleSide,
        ...(solid ? {} : premultiplied),
      }),
    )
    const at: number[] = []
    const index: number[] = []
    if (solid) {
      // Eight sides with two edges each at both ends, then rim and middle of the ends; the shader makes round, square and
      // angle steel of them (which end, which side, which part)
      for (let end = 0; end < 2; end++) for (let side = 0; side < 8; side++) at.push(end, side, 0, end, side, 1)
      for (let end = 0; end < 2; end++) for (let k = 0; k < 8; k++) at.push(end, k, 2)
      at.push(0, 0, 3, 1, 0, 3)
      for (let k = 0; k < 8; k++) {
        const s = k * 2
        const q = (k + 1) % 8
        index.push(s, s + 1, 16 + s, s + 1, 17 + s, 16 + s, 48, 32 + q, 32 + k, 49, 40 + k, 40 + q)
      }
    } else {
      at.push(0, -1, 0, 0, 1, 0, 1, -1, 0, 1, 1, 0)
      index.push(0, 1, 2, 1, 3, 2)
    }
    this.geometry.setAttribute('position', new Float32BufferAttribute(at, 3))
    this.geometry.setIndex(index)
    this.mesh.renderOrder = solid ? 60 : 535
    if (!solid) this.mesh.layers.enable(LAYER_REFLECT)
  }

  /** Neighbouring bars of one support, counted from the first bar of its kind. */
  run(support: number, first: number, count: number): void {
    this.room(count)
    for (let i = 0; i < count; i++) this.data[this.n++] = ((support << 15) | (first + i)) >>> 0
  }
}

/** Shadows of the main members, drawn into the shadow maps only. */
export class BarShadows extends List {
  constructor(tables: WireTables, quality: Quality, capacity: number) {
    super(
      'aBar',
      1,
      capacity,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: castVert,
        fragmentShader: castFrag,
        uniforms: { ...tables.uniforms, uMapSize: { value: quality.shadowSize } },
        side: DoubleSide,
      }),
    )
    this.geometry.setAttribute('position', new Float32BufferAttribute([0, -1, 0, 0, 1, 0, 1, -1, 0, 1, 1, 0], 3))
    this.geometry.setIndex([0, 1, 2, 1, 3, 2])
    this.mesh.layers.set(LAYER_SHADOW)
  }

  run(support: number, first: number, count: number): void {
    this.room(count)
    for (let i = 0; i < count; i++) this.data[this.n++] = ((support << 15) | (first + i)) >>> 0
  }
}
