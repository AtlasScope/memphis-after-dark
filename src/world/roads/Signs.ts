/**
 * Traffic signals, stop signs and street names.
 *
 * Close to the camera they are one mesh, filled again as the camera moves on. Farther away only the lights are left, one
 * point each, so that the junctions of the whole city turn from red to green at night. What burns stands in a small
 * texture, written from the phases in the file by the same rule that holds the traffic.
 */
import { AdditiveBlending, BufferAttribute, BufferGeometry, DataTexture, DoubleSide, DynamicDrawUsage, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, NearestFilter, RGBAFormat, ShaderMaterial, Sphere, UnsignedByteType, Vector2, Vector3, type Texture } from 'three'
import { crossingOf, LIGHT, lightOf, readColumns, readSignals, type Column, type Signal } from '../../city/network'
import { belongs, globals, SKY, SURFACE } from '../../render/globals'
import { castShadow, LAYER_REFLECT } from '../../render/Shadows'
import { gunzip, loadLookup } from '../loader'
import type { Context, Frame } from '../World'
import vert from '../../render/shaders/road.sign.vert.glsl?raw'
import frag from '../../render/shaders/road.sign.frag.glsl?raw'
import lampVert from '../../render/shaders/road.lamp.vert.glsl?raw'
import lampFrag from '../../render/shaders/light.frag.glsl?raw'

/** The rows of the file; the same numbers as in pipeline/roads/signs.py. */
const THING = { mast: 0, arm: 1, pedestal: 2, head: 3, person: 4, stop: 5, name: 6, oneway: 7 } as const
const FLAG = { arrow: 1, all: 2, pale: 4 } as const
/** Paints and faces of road.sign.frag.glsl. */
const PAINT = { green: 0, steel: 1, black: 2, yellow: 3, plate: 4, stop: 5, back: 6, lens: 7, person: 8, frame: 9, dark: 10, way: 11 } as const

/** Texels for one signal: for each of four directions the lamps of the street and those of its left turn. */
const SLOTS = 8
const ACROSS = 32
/** Scene seconds per second from which lamps no longer blink but show how long each of them burns. */
const LAPSE = 24
/** Metres above the walk at which things of a kind hang; the light in the street depends on it. */
const HANGS = [0, 5.9, 0, 5.3, 2.6, 0, 5.4, 5.9] as const
/** Letters are only set where they can be read, metres. */
const LEGIBLE = 95
/** Cells of the sheet of letters. */
const CELLS = [16, 8] as const
const SYMBOL = { stop: 0, right: 1, left: 2, all: 6 } as const

/** Corners of one thing in its own frame: x to the right of who reads it, y up, z towards the reader. */
class Shape {
  readonly p: number[] = []
  readonly n: number[] = []
  readonly uv: number[] = []
  readonly paint: number[] = []
  readonly index: number[] = []

  corner(x: number, y: number, z: number, nx: number, ny: number, nz: number, u: number, v: number, paint: number): number {
    this.p.push(x, y, z)
    this.n.push(nx * 127, ny * 127, nz * 127)
    this.uv.push(u, v)
    this.paint.push(paint)
    return this.paint.length - 1
  }

  /** A flat piece with corners from the lower left round to the upper left. */
  quad(c: readonly (readonly [number, number, number])[], n: readonly [number, number, number], paint: number, uv: readonly number[] = [0, 0, 1, 0, 1, 1, 0, 1]): this {
    const k = c.map((q, i) => this.corner(q[0], q[1], q[2], n[0], n[1], n[2], uv[i * 2]!, uv[i * 2 + 1]!, paint))
    this.index.push(k[0]!, k[1]!, k[2]!, k[0]!, k[2]!, k[3]!)
    return this
  }

  /** A plate that faces the reader (or away from him), its middle at x, y. */
  plate(x: number, y: number, z: number, w: number, h: number, paint: number, uv?: readonly number[], back = false): this {
    const s = back ? -1 : 1
    return this.quad([[x - (s * w) / 2, y - h / 2, z], [x + (s * w) / 2, y - h / 2, z], [x + (s * w) / 2, y + h / 2, z], [x - (s * w) / 2, y + h / 2, z]], [0, 0, s], paint, uv)
  }

  box(x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, paint: number, front = true): this {
    this.quad([[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]], [-1, 0, 0], paint)
    this.quad([[x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1]], [1, 0, 0], paint)
    this.quad([[x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0]], [0, 1, 0], paint)
    this.quad([[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]], [0, -1, 0], paint)
    this.quad([[x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0]], [0, 0, -1], paint)
    if (front) this.quad([[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], [0, 0, 1], paint)
    return this
  }

  /** A turned post: rings of radius and height. */
  post(rings: readonly (readonly [number, number])[], sides: number, paint: number, x = 0, z = 0): this {
    let last = -1
    for (const [r, y] of rings) {
      const first = this.paint.length
      for (let i = 0; i <= sides; i++) {
        const a = (i / sides) * Math.PI * 2
        this.corner(x + r * Math.sin(a), y, z + r * Math.cos(a), Math.sin(a), 0, Math.cos(a), 0, 0, paint)
        if (last >= 0 && i) this.index.push(last + i - 1, last + i, first + i, last + i - 1, first + i, first + i - 1)
      }
      last = first
    }
    return this
  }

  /** The tube of an arm, one metre long towards +z; `add` stretches it. */
  arm(sides: number, paint: number): this {
    let last = -1
    for (const [r, z] of [[0.105, 0], [0.085, 0.45], [0.06, 1], [0.0, 1.0]] as const) {
      const first = this.paint.length
      for (let i = 0; i <= sides; i++) {
        const a = (i / sides) * Math.PI * 2
        this.corner(r * Math.sin(a), r * Math.cos(a), z, Math.sin(a), Math.cos(a), 0, 0, 0, paint)
        if (last >= 0 && i) this.index.push(last + i - 1, first + i - 1, first + i, last + i - 1, first + i, last + i)
      }
      last = first
    }
    return this
  }

  /** The hood over a lens: open at the bottom, as it is seen from below. */
  hood(y: number, steps: number): this {
    const r = 0.168
    let last = -1
    for (let i = 0; i <= steps; i++) {
      const a = ((-58 + (296 * i) / steps) * Math.PI) / 180
      const [c, s] = [Math.cos(a), Math.sin(a)]
      const long = 0.2 + 0.05 * Math.max(s, 0)
      const k = this.corner(r * c, y + r * s, 0.11, c, s, 0, 0, 0, PAINT.dark)
      this.corner(r * c, y + r * s, 0.11 + long, c, s, 0, 1, 0, PAINT.dark)
      if (last >= 0) this.index.push(last, last + 1, k + 1, last, k + 1, k)
      last = k
    }
    return this
  }
}

/** Texture coordinates of a symbol of two by two cells, for a plate. */
function symbol(k: number, inset = 0): number[] {
  const [a, b] = [(2 * k + inset) / CELLS[0], (2 * k + 2 - inset) / CELLS[0]]
  const [low, high] = [8 / CELLS[1], 6 / CELLS[1]]
  return [a, low, b, low, b, high, a, high]
}

/** Two shapes of everything: one to walk up to and one for the middle distance. */
function shapes(fine: boolean): Record<'mast' | 'pale' | 'arm' | 'armPale' | 'pedestal' | 'pedestalPale' | 'head' | 'person' | 'stop' | 'stopAll' | 'right' | 'left', Shape> {
  const n = fine ? 10 : 5
  const mast = (paint: number): Shape => new Shape().post(fine ? [[0.24, 0], [0.24, 0.1], [0.19, 0.16], [0.165, 0.5], [0.135, 0.55], [0.1, 6.15], [0.11, 6.17], [0.085, 6.26], [0, 6.3]] : [[0.17, 0], [0.13, 0.55], [0.1, 6.28]], n, paint)
  const low = (paint: number): Shape => new Shape().post(fine ? [[0.2, 0], [0.2, 0.07], [0.15, 0.2], [0.1, 0.36], [0.058, 0.42], [0.058, 3.1], [0.075, 3.12], [0, 3.2]] : [[0.14, 0], [0.058, 0.4], [0.058, 3.18]], fine ? 8 : 4, paint)
  const head = new Shape().box(-0.178, 0.178, -0.535, 0.535, -0.1, 0.11, PAINT.yellow, false)
  head.plate(0, 0, 0.11, 0.356, 1.07, PAINT.lens, [-1, 0, 1, 0, 1, 3, -1, 3])
  head.plate(0, 0, 0.0, 0.76, 1.46, PAINT.frame, [-0.38, -0.73, 0.38, -0.73, 0.38, 0.73, -0.38, 0.73])
  head.plate(0, 0, -0.012, 0.76, 1.46, PAINT.black, undefined, true)
  if (fine) for (const y of [-0.357, 0, 0.357]) head.hood(y, 7)
  const person = new Shape().box(-0.23, 0.23, -0.225, 0.225, -0.13, 0.1, PAINT.black, false)
  person.plate(0, 0, 0.09, 0.46, 0.45, PAINT.person, [0, 0, 1, 0, 1, 1, 0, 1])
  if (fine) {
    person.quad([[-0.24, 0.235, 0.1], [0.24, 0.235, 0.1], [0.24, 0.235, 0.27], [-0.24, 0.235, 0.27]], [0, 1, 0], PAINT.dark)
    for (const x of [-0.24, 0.24]) person.quad([[x, -0.05, 0.1], [x, 0.02, 0.27], [x, 0.235, 0.27], [x, 0.235, 0.1]], [Math.sign(x), 0, 0], PAINT.dark)
  }
  const stop = (all: boolean): Shape => {
    const s = new Shape()
    if (fine) s.box(-0.026, 0.026, 0, 3.05, -0.05, -0.012, PAINT.back)
    else s.plate(0, 1.5, -0.02, 0.055, 3.0, PAINT.back).plate(0, 1.5, -0.03, 0.055, 3.0, PAINT.back, undefined, true)
    for (const z of [0, -0.008]) {
      const first = s.paint.length
      const [u0, , u1] = symbol(SYMBOL.stop)
      for (let i = 0; i < 8; i++) {
        const a = ((i + 0.5) * Math.PI) / 4
        const [x, y] = [Math.cos(a) / Math.cos(Math.PI / 8) / 2, Math.sin(a) / Math.cos(Math.PI / 8) / 2]
        s.corner(x * 0.76, 2.5 + y * 0.76, z, 0, 0, z ? -1 : 1, z ? 0 : u0! + (x + 0.5) * (u1! - u0!), z ? 0 : (7 - y * 2) / CELLS[1], z ? PAINT.back : PAINT.stop)
        if (i > 1) s.index.push(first, first + (z ? i : i - 1), first + (z ? i - 1 : i))
      }
    }
    if (all) s.plate(0, 1.99, 0, 0.46, 0.17, PAINT.stop, symbol(SYMBOL.all)).plate(0, 1.99, -0.008, 0.46, 0.17, PAINT.back, undefined, true)
    return s
  }
  const way = (k: number): Shape => new Shape().plate(0, 0, 0.12, 0.92, 0.32, PAINT.way, symbol(k)).plate(0, 0, 0.11, 0.92, 0.32, PAINT.back, undefined, true)
  return { mast: mast(PAINT.green), pale: mast(PAINT.steel), arm: new Shape().arm(fine ? 8 : 4, PAINT.green), armPale: new Shape().arm(fine ? 8 : 4, PAINT.steel), pedestal: low(PAINT.green), pedestalPale: low(PAINT.steel), head, person, stop: stop(false), stopAll: stop(true), right: way(SYMBOL.right), left: way(SYMBOL.left) }
}

export class Signs {
  /** Things standing at the moment, for tests and statistics. */
  count = 0
  private c!: Record<'kind' | 'x' | 'y' | 'h' | 'turn' | 'a' | 'b' | 'c', Column>
  private names: string[] = []
  private glyph = new Map<string, number>()
  private advance: number[] = []
  private signals: Signal[] = []
  private state!: Uint8Array<ArrayBuffer>
  private phase!: DataTexture
  private written = NaN
  private next = 0
  private lapse = false
  private near: Mesh<BufferGeometry> | null = null
  private far: Mesh<InstancedBufferGeometry> | null = null
  private at = new Vector3(1e9, 0, 0)
  private origin = new Vector3()
  private fine = shapes(true)
  private plain = shapes(false)
  private reach: number
  private room: number
  private v = 0
  private k = 0
  private wait = 0
  private found: { i: number; d: number }[] = []
  private blades = new Map<string, Shape>()

  constructor(private ctx: Context) {
    const d = ctx.quality.detail
    this.reach = d < 0.6 ? 130 : d < 0.9 ? 220 : 330
    this.room = d < 0.6 ? 16000 : d < 0.9 ? 36000 : 65000
    ctx.loader.add('roads/signs.bin', 3.6, async (r) => {
      const [data, letters] = await Promise.all([gunzip(r), loadLookup(ctx.loader.base + 'roads/letters.png')])
      this.open(data, letters)
    })
  }

  private open(data: ArrayBuffer, letters: Texture): void {
    const c = readColumns(data)
    const get = (k: string): Column => c.get('thing.' + k)
    this.c = { kind: get('kind'), x: get('x'), y: get('y'), h: get('h'), turn: get('turn'), a: get('a'), b: get('b'), c: get('c') }
    this.names = c.info.names as string[]
    this.advance = c.info.advance as number[]
    for (const [i, x] of [...(c.info.letters as string)].entries()) this.glyph.set(x, i)
    this.signals = readSignals(c)
    const rows = Math.max(1, Math.ceil(this.signals.length / ACROSS))
    this.state = new Uint8Array(ACROSS * SLOTS * rows * 4)
    this.phase = new DataTexture(this.state, ACROSS * SLOTS, rows, RGBAFormat, UnsignedByteType)
    this.phase.minFilter = this.phase.magFilter = NearestFilter
    this.near = this.mesh(letters)
    this.far = this.lamps()
    this.ctx.engine.scene.add(this.near, this.far)
  }

  /** The mesh that is filled again and again. */
  private mesh(letters: Texture): Mesh<BufferGeometry> {
    const g = new BufferGeometry()
    const make = (name: string, a: BufferAttribute): void => void g.setAttribute(name, a.setUsage(DynamicDrawUsage))
    make('position', new BufferAttribute(new Float32Array(this.room * 3), 3))
    make('aNormal', new BufferAttribute(new Int8Array(this.room * 4), 4, true))
    make('aUv', new BufferAttribute(new Float32Array(this.room * 2), 2))
    make('aSignal', new BufferAttribute(new Uint16Array(this.room * 2), 2))
    g.setIndex(new BufferAttribute(new Uint32Array(this.room * 2), 1).setUsage(DynamicDrawUsage))
    g.setDrawRange(0, 0)
    g.boundingSphere = new Sphere(new Vector3(), this.reach + 60)
    const mesh = new Mesh(
      g,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: vert,
        fragmentShader: frag,
        uniforms: { ...globals(...SURFACE, 'uBendCenter'), ...belongs('road'), tPhase: { value: this.phase }, tLetters: { value: letters } },
        defines: this.ctx.quality.highShadows ? { HIGH_SHADOWS: 1 } : {},
        side: DoubleSide,
      }),
    )
    mesh.renderOrder = 22
    mesh.layers.enable(LAYER_REFLECT)
    mesh.visible = false
    castShadow(mesh, new ShaderMaterial({ glslVersion: GLSL3, vertexShader: 'void main() { gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: 'out vec4 o; void main() { o = vec4(1.0); }', side: DoubleSide }), false)
    return mesh
  }

  /** All lights of the city as points of light. */
  private lamps(): Mesh<InstancedBufferGeometry> {
    const { kind, x, y, h, turn, a, b } = this.c
    const which: number[] = []
    for (let i = 0; i < kind.length; i++) if (kind[i] === THING.head) which.push(i)
    const place = new Float32Array(which.length * 4)
    const signal = new Uint16Array(which.length)
    which.forEach((i, k) => {
      place.set([x[i]!, h[i]!, -y[i]!, turn[i]!], k * 4)
      signal[k] = slot(a[i]! - 1, b[i]!)
    })
    const g = new InstancedBufferGeometry()
    g.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3))
    g.setAttribute('aPlace', new InstancedBufferAttribute(place, 4))
    g.setAttribute('aSignal', new InstancedBufferAttribute(signal, 1))
    g.setIndex([0, 1, 2, 0, 2, 3])
    g.instanceCount = which.length
    const mesh = new Mesh(
      g,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: lampVert,
        fragmentShader: lampFrag,
        uniforms: { ...globals(...SKY, 'uBendCenter', 'uPixel', 'uClipY'), ...belongs('road'), tPhase: { value: this.phase }, uTake: { value: new Vector2(this.reach * 0.3, this.reach * 0.75) } },
        transparent: true,
        depthWrite: false,
        blending: AdditiveBlending,
        premultipliedAlpha: true,
      }),
    )
    mesh.frustumCulled = false
    mesh.renderOrder = 600
    mesh.layers.enable(LAYER_REFLECT)
    return mesh
  }

  /** Writes what burns at a moment for some of the signals. */
  private burn(ms: number, from: number, to: number): boolean {
    const { state, signals } = this
    let any = false
    const set = (i: number, v: number): void => {
      if (state[i] === v) return
      state[i] = v
      any = true
    }
    const share = [0, 0, 0, 0, 0, 0, 0, 0]
    for (let s = from; s < to; s++) {
      const sig = signals[s]!
      for (let axis = 0; axis < 4; axis++) {
        const looks = this.lapse ? 24 : 1
        share.fill(0)
        for (let j = 0; j < looks; j++) {
          const at = this.lapse ? ((j + 0.5) / looks) * sig.cycle * 1000 : ms
          const on = lightOf(sig, axis, false, at)
          share[on]! += 1 / looks
          const turn = lightOf(sig, axis, true, at)
          // Whoever may turn once the way is clear sees the yellow arrow blink.
          if (turn === LIGHT.clear) share[5]! += this.lapse || Math.floor(at / 500) % 2 ? 1 / looks : 0
          else share[4 + turn]! += 1 / looks
          const people = crossingOf(sig, axis, at)
          if (people === 0) share[3]! += 1 / looks
          else if (people > 0 && !this.lapse) share[7] = Math.ceil(people) / 255
        }
        const i = (s * SLOTS + axis * 2) * 4
        for (let j = 0; j < 8; j++) set(i + j, Math.round(share[j]! * 255))
      }
    }
    return any
  }

  update(f: Frame): void {
    if (!this.near || !this.far) return
    const n = this.signals.length
    const lapse = Math.abs(f.rate) >= LAPSE && !f.still
    const jump = !(Math.abs(f.ms - this.written) < 900 * Math.max(1, Math.abs(f.rate))) || lapse !== this.lapse || f.still
    this.lapse = lapse
    // A sixth of them each time: every lamp is right within a tenth of a second.
    const part = Math.ceil(n / 6)
    const from = jump ? 0 : this.next
    const to = jump ? n : Math.min(n, from + part)
    if (jump || !lapse) {
      if (this.burn(f.ms, from, to)) this.phase.needsUpdate = true
      this.next = to >= n ? 0 : to
    }
    this.written = f.ms
    const p = f.camera.position
    this.wait -= f.dt
    if ((this.wait <= 0 || f.still) && (Math.hypot(p.x - this.at.x, p.z - this.at.z) > 30 || Math.abs(p.y - this.at.y) > 45)) {
      this.wait = 0.25
      this.fill(p)
    }
  }

  private fill(p: Vector3): void {
    const { found, c } = this
    const mesh = this.near!
    this.at.copy(p)
    found.length = 0
    for (let i = 0; i < c.kind.length; i++) {
      const x = c.x[i]! - p.x
      const y = c.y[i]! + p.z
      if (Math.abs(x) > this.reach || Math.abs(y) > this.reach) continue
      const d = Math.hypot(x, y, (c.h[i]! - p.y) * 0.8)
      if (d < this.reach) found.push({ i, d })
    }
    found.sort((a, b) => a.d - b.d)
    this.v = this.k = this.count = 0
    mesh.visible = found.length > 0
    if (!found.length) return
    this.origin.set(Math.round(p.x), Math.round(c.h[found[0]!.i]!), Math.round(p.z))
    mesh.position.copy(this.origin)
    mesh.updateMatrixWorld()
    for (const { i, d } of found) {
      if (!this.set(i, d)) break
      this.count++
    }
    const g = mesh.geometry
    g.setDrawRange(0, this.k)
    for (const a of [...Object.values(g.attributes), g.index!] as BufferAttribute[]) {
      a.clearUpdateRanges()
      a.addUpdateRange(0, a === g.index ? this.k : this.v * a.itemSize)
      a.needsUpdate = true
    }
  }

  /** Puts one thing into the mesh; false when it is full. */
  private set(i: number, d: number): boolean {
    const { c } = this
    const kit = d < 75 ? this.fine : this.plain
    const kind = c.kind[i]!
    const a = c.a[i]!
    const b = c.b[i]!
    const pale = (b & FLAG.pale) > 0
    if (kind === THING.mast) return this.add(pale ? kit.pale : kit.mast, i)
    if (kind === THING.arm) return this.add(pale ? kit.armPale : kit.arm, i, 0, a / 10)
    if (kind === THING.pedestal) return this.add(pale ? kit.pedestalPale : kit.pedestal, i)
    if (kind === THING.head) return this.add(kit.head, i, slot(a - 1, b))
    if (kind === THING.person) return this.add(kit.person, i, slot(a - 1, b))
    if (kind === THING.oneway) return this.add(b ? kit.right : kit.left, i)
    if (kind === THING.name) return this.blade(this.names[a]!, i, 0, 0.14, 0, 0.42, d)
    if (!this.add(b & FLAG.all ? kit.stopAll : kit.stop, i)) return false
    // The names cross each other on top of the post: that of the street ahead faces the driver.
    return !a || (this.blade(this.names[a]!, i, 3.17, 0.01, 0, 0.23, d) && this.blade(this.names[c.c[i]!]!, i, 3.41, 0.01, Math.PI / 2, 0.23, d))
  }

  private add(s: Shape, i: number, signal = 0, long = 1, up = 0, turn = 0): boolean {
    const g = this.near!.geometry
    const n = s.paint.length
    if (this.v + n > this.room || this.k + s.index.length > g.index!.count) return false
    const p = g.attributes.position!.array
    const q = g.attributes.aNormal!.array
    const uv = g.attributes.aUv!.array
    const extra = g.attributes.aSignal!.array
    const { c, origin } = this
    const at = c.turn[i]! + turn
    const [dx, dy] = [Math.cos(at), Math.sin(at)]
    const [ox, oy, oz] = [c.x[i]! - origin.x, c.h[i]! + up - origin.y, -c.y[i]! - origin.z]
    const foot = HANGS[c.kind[i]!]! + up
    for (let j = 0; j < n; j++) {
      const o = (this.v + j) * 3
      const x = s.p[j * 3]!
      const z = s.p[j * 3 + 2]! * long
      p[o] = ox - x * dy + z * dx
      p[o + 1] = oy + s.p[j * 3 + 1]!
      p[o + 2] = oz - x * dx - z * dy
      const m = (this.v + j) * 4
      const nx = s.n[j * 3]!
      const nz = s.n[j * 3 + 2]!
      q[m] = nx * -dy + nz * dx
      q[m + 1] = s.n[j * 3 + 1]!
      q[m + 2] = -(nx * dx + nz * dy)
      q[m + 3] = Math.min(127, (Math.max(foot + s.p[j * 3 + 1]!, 0) / 8) * 127)
      const e = (this.v + j) * 2
      uv[e] = s.uv[j * 2]!
      uv[e + 1] = s.uv[j * 2 + 1]!
      extra[e] = signal
      extra[e + 1] = s.paint[j]!
    }
    const index = g.index!.array
    for (let j = 0; j < s.index.length; j++) index[this.k + j] = this.v + s.index[j]!
    this.v += n
    this.k += s.index.length
    return true
  }

  /** A green plate with a name: on top of a post it can be read from both sides. */
  private blade(name: string, i: number, up: number, out: number, turn: number, high: number, d: number): boolean {
    const letters = d < LEGIBLE
    const key = `${name}|${high}|${letters}`
    let s = this.blades.get(key)
    if (!s) this.blades.set(key, (s = this.engrave(name, out, high, letters)))
    return this.add(s, i, 0, 1, up, turn)
  }

  private engrave(name: string, out: number, high: number, letters: boolean): Shape {
    const size = high * 0.72
    const width = (l: string): number => (l === ' ' ? 0.3 : (this.advance[this.glyph.get(l) ?? 0] ?? 0.6))
    let wide = 0
    for (const l of name) wide += width(l)
    // Long names are set closer.
    const step = Math.min(size, (high > 0.3 ? 2.6 : 1.15) / wide)
    const full = wide * step + high * 0.5
    const both = high < 0.3
    const blank = [0, 0, 0, 0, 0, 0, 0, 0]
    const s = new Shape().plate(0, 0, out, full, high, PAINT.plate, blank).plate(0, 0, both ? -out : out - 0.01, full, high, both ? PAINT.plate : PAINT.back, blank, true)
    if (!letters) return s
    for (const side of both ? [1, -1] : [1]) {
      let x = (-wide * step) / 2
      for (const l of name) {
        const k = this.glyph.get(l)
        const w = width(l)
        if (k !== undefined) {
          const u = k % CELLS[0]
          const v = Math.floor(k / CELLS[0])
          // The letter stands in the middle of its cell, its foot at 0.78 of the height.
          const [u0, u1, v0, v1] = [(u + 0.5 - w / 2) / CELLS[0], (u + 0.5 + w / 2) / CELLS[0], (v + 0.99) / CELLS[1], (v + 0.03) / CELLS[1]]
          s.plate(side * (x + (w * step) / 2), high * 0.01, side * (out + 0.004), w * step, size * 0.96, PAINT.plate, [u0, v0, u1, v0, u1, v1, u0, v1], side < 0)
        }
        x += w * step
      }
    }
    return s
  }
}

/** The texel of a light: its signal, the direction it speaks to, and whether it is for the left turn. */
function slot(signal: number, b: number): number {
  return signal * SLOTS + (b & 15) * 2 + ((b >> 4) & FLAG.arrow)
}
