/**
 * Streets, walks, car parks and everything painted on them.
 *
 * Three sets of tiles: detailed ones (kerbs, crowns, joints, every mark) close to the camera, flat
 * strips for the middle distance, which melt into the aerial picture, and raised roads as solid
 * bodies. A dither hands over from the first to the second at the distance up to which all detailed
 * tiles have arrived. Signals and signs are in roads/Signs.ts.
 */
import {
  Box3,
  BufferAttribute,
  BufferGeometry,
  CustomBlending,
  DataTexture,
  DoubleSide,
  DynamicDrawUsage,
  FrontSide,
  Frustum,
  GLSL3,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Matrix4,
  Mesh,
  OneFactor,
  OneMinusSrcAlphaFactor,
  PerspectiveCamera,
  RedFormat,
  ShaderMaterial,
  Sphere,
  SrcAlphaFactor,
  Texture,
  UnsignedByteType,
  Vector3,
  Vector4,
  ZeroFactor,
} from 'three'
import { belongs, globals, ORTHO, SURFACE } from '../render/globals'
import { castShadow } from '../render/Shadows'
import { damp } from '../core/math'
import { readColumns } from '../city/network'
import { SIDE, type MeshOptions, type StreetMesh } from '../workers/roads.decode'
import { gunzip, loadLookup, readJson } from './loader'
import { ROOT_MIN, TileIndex, tileKey, tileSize } from './quadtree'
import { Signs } from './roads/Signs'
import type { Context, Frame, System } from './World'
import vert from '../render/shaders/road.vert.glsl?raw'
import frag from '../render/shaders/road.frag.glsl?raw'
import depthVert from '../render/shaders/road.depth.vert.glsl?raw'
import wireVert from '../render/shaders/road.wire.vert.glsl?raw'
import wireFrag from '../render/shaders/road.wire.frag.glsl?raw'

const NEAR_LEVEL = 7
const WIDE_LEVEL = 5
type Set = MeshOptions['set']
/** Raised roads share the level of the flat strips, so their keys are moved out of the way. */
const DECKS = 1 << 28
/** Metres from which the trolley's overhead line is drawn, and from which its arms and stays are too; on phones less. */
const WIRES = 1300
const ARMS = 500
const NOTHING = new Uint32Array(0)

interface Tile {
  key: number
  set: Set
  level: number
  x: number
  y: number
  box: Box3
  mesh: Mesh | null
  /** The paint of a detailed tile. Crosswalks and stalls may reach over the neighbour's paving, so they wait until all of it is drawn. */
  paint: Mesh | null
  /** All triangles, sorted by square, and where each square begins; the mesh holds those that are drawn. */
  index: Uint32Array
  cells: Uint32Array
  /** One bit for every square that is drawn now. */
  drawn: number
  ready: boolean
  used: number
}

function show(mesh: Mesh, visible: boolean): void {
  if (visible) mesh.layers.enable(0)
  else mesh.layers.disable(0)
}

export class Roads implements System {
  readonly name = 'roads'
  private ctx!: Context
  private detailed: TileIndex | null = null
  private wide: TileIndex | null = null
  private raised: TileIndex | null = null
  private tiles = new Map<number, Tile>()
  private busy = 0
  private tick = 0
  private frustum = new Frustum()
  private pv = new Matrix4()
  private fade = new Vector4(0, 1, 1500, 2600)
  private marks: { value: Texture } = { value: new DataTexture(new Uint8Array([0]), 1, 1, RedFormat, UnsignedByteType) }
  private materials!: Record<Set, ShaderMaterial>
  private depth!: ShaderMaterial
  /** How far the detailed tiles and the raised roads reach, metres. */
  private reach = 560
  private high = 6000
  /** Share of the full distances at which wires are drawn. */
  private wires = 1
  /** Overhead line of the trolley: one draw call after the sky. */
  private line: Mesh<InstancedBufferGeometry> | null = null
  private lineBox = new Box3()
  /** Contact wires come first in the list, then arms, hangers and stays. */
  private spans = [0, 0] as [number, number]
  private signs: Signs | null = null
  /** Goes up whenever the detailed tiles come or go, for those who keep something made with eachSurface(). */
  changes = 0

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const d = ctx.quality.detail
    this.reach = d < 0.6 ? 260 : d < 0.9 ? 400 : 560
    this.high = d < 0.6 ? 2600 : d < 0.9 ? 4000 : 6500
    this.wires = d < 0.6 ? 0.4 : 1
    this.fade.set(0, 1, d < 0.6 ? 600 : d < 0.9 ? 1100 : 1500, d < 0.6 ? 1000 : d < 0.9 ? 1900 : 2600)
    const read = async (path: string): Promise<TileIndex | null> => {
      try {
        return new TileIndex(await readJson(ctx.loader.base + path))
      } catch {
        return null // this set has not been built
      }
    }
    ;[this.detailed, this.wide, this.raised] = await Promise.all([read('roads/near/index.json'), read('roads/wide/index.json'), read('roads/decks/index.json')])
    this.marks.value = await loadLookup(ctx.loader.base + 'roads/marks.png', { mipmaps: false })
    this.materials = { near: this.material('near'), far: this.material('far'), deck: this.material('deck') }
    this.depth = new ShaderMaterial({ glslVersion: GLSL3, vertexShader: depthVert, fragmentShader: 'out vec4 o; void main() { o = vec4(1.0); }', side: DoubleSide })
    ctx.loader.add('roads/wire.bin', 4, async (r) => {
      this.line = this.overhead(await gunzip(r))
      ctx.engine.scene.add(this.line)
    })
    this.signs = new Signs(ctx)
  }

  /** The contact wire of the trolley and what holds it, drawn like the wires of the power network. */
  private overhead(data: ArrayBuffer): Mesh<InstancedBufferGeometry> {
    const c = readColumns(data)
    const [ax, ay, ah] = [c.get('span.ax'), c.get('span.ay'), c.get('span.ah')]
    const [bx, by, bh] = [c.get('span.bx'), c.get('span.by'), c.get('span.bh')]
    const radius = c.get('span.radius')
    const n = ax.length
    const wires = c.info.wires as number
    const p = new Vector3()
    const from = new Float32Array(n * 4)
    const to = new Float32Array(n * 4)
    for (let i = 0; i < n; i++) {
      const span = Math.hypot(bx[i]! - ax[i]!, by[i]! - ay[i]!)
      from.set([ax[i]!, ah[i]!, ay[i]!, radius[i]!], i * 4)
      to.set([bx[i]!, bh[i]!, by[i]!, i < wires ? 0.12 * (span / 30) ** 2 : 0], i * 4)
      this.lineBox.expandByPoint(p.set(ax[i]!, ah[i]!, -ay[i]!))
    }
    this.spans = [wires, n]
    const g = new InstancedBufferGeometry()
    const steps = this.wires < 1 ? 3 : 6
    const strip: number[] = []
    const index: number[] = []
    for (let k = 0; k <= steps; k++) {
      strip.push(k / steps, -1, 0, k / steps, 1, 0)
      if (k) index.push(2 * k - 2, 2 * k - 1, 2 * k + 1, 2 * k - 2, 2 * k + 1, 2 * k)
    }
    g.setAttribute('position', new BufferAttribute(new Float32Array(strip), 3))
    g.setAttribute('aFrom', new InstancedBufferAttribute(from, 4))
    g.setAttribute('aTo', new InstancedBufferAttribute(to, 4))
    g.setIndex(index)
    const mesh = new Mesh(
      g,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: wireVert,
        fragmentShader: wireFrag,
        uniforms: { ...globals(...SURFACE, 'uPixel'), ...belongs('rail'), uReach: { value: WIRES * this.wires } },
        side: DoubleSide,
        transparent: true,
        depthWrite: false,
        blending: CustomBlending,
        blendSrc: OneFactor,
        blendDst: OneMinusSrcAlphaFactor,
        blendSrcAlpha: ZeroFactor,
        blendDstAlpha: OneFactor,
      }),
    )
    mesh.frustumCulled = false
    mesh.matrixAutoUpdate = false
    mesh.renderOrder = 505 // after the sky, like all thin wires
    mesh.layers.disable(0)
    return mesh
  }

  private material(set: Set): ShaderMaterial {
    // Raised roads do not turn into the picture, which shows them on the ground: they fade out at their end.
    const fade = set === 'deck' ? new Vector4(this.high * 0.85, this.high, 1e9, 2e9) : this.fade
    return new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      uniforms: {
        ...globals(...SURFACE, ...ORTHO, 'uBendCenter', 'uSeason', 'tDetail', 'tGround', 'uGroundRect'),
        ...belongs('road'),
        uFade: { value: fade },
        uFar: { value: set === 'far' ? 1 : 0 },
        uLift: { value: set === 'far' ? -0.03 : 0 },
        tMarks: this.marks,
      },
      defines: this.ctx.quality.highShadows ? { HIGH_SHADOWS: 1 } : {},
      side: FrontSide,
      // Blending inside the opaque pass: paint covers the asphalt drawn just before it.
      blending: CustomBlending,
      blendSrc: SrcAlphaFactor,
      blendDst: OneMinusSrcAlphaFactor,
      blendSrcAlpha: ZeroFactor,
      blendDstAlpha: OneFactor,
    })
  }

  settled(): boolean {
    return this.busy === 0
  }

  private request(set: Set, x: number, y: number): void {
    const near = set === 'near'
    const level = near ? NEAR_LEVEL : WIDE_LEVEL
    const s = tileSize(level)
    const e = ROOT_MIN + x * s
    const n = ROOT_MIN + y * s
    const box = new Box3()
    box.min.set(e - 20, 0, -(n + s) - 20)
    box.max.set(e + s + 20, 90, -n + 20)
    const tile: Tile = {
      key: tileKey(level, x, y) + (set === 'deck' ? DECKS : 0),
      set,
      level,
      x,
      y,
      box,
      mesh: null,
      paint: null,
      index: NOTHING,
      cells: NOTHING,
      drawn: 0,
      ready: false,
      used: this.tick,
    }
    this.tiles.set(tile.key, tile)
    this.busy++
    const { loader, pool, engine } = this.ctx
    const own = near && this.detailed?.has(NEAR_LEVEL, x, y)
    // Beyond downtown the close view is built from the part of the wide tile that lies around the camera.
    const url = own ? `roads/near/${x}_${y}.bin` : set === 'deck' ? `roads/decks/${x}_${y}.bin` : `roads/wide/${near ? x >> 2 : x}_${near ? y >> 2 : y}.bin`
    loader.add(url, (near ? 1.2 : 2.5) + box.distanceToPoint(engine.camera.position) / 3000, async (r) => {
      const m = await pool.run<StreetMesh>('roads', await r.arrayBuffer(), {
        set,
        part: near && !own ? [e, n, s] : undefined,
        square: set === 'deck' ? undefined : [e, n, s],
      } satisfies MeshOptions)
      this.busy--
      if (this.tiles.get(tile.key) !== tile) return
      tile.ready = true
      if (!m.index.length) return
      box.min.set(m.east + m.min[0] - 1, m.base + m.min[1] - 1, -(m.north + m.max[2]) - 1)
      box.max.set(m.east + m.max[0] + 1, m.base + m.max[1] + 1, -(m.north + m.min[2]) + 1)
      tile.mesh = this.build(m, set, box)
      if (near) this.changes++
      tile.index = m.index
      tile.cells = m.cells
      engine.scene.add(tile.mesh)
      if (near) {
        const g = new BufferGeometry()
        for (const [name, a] of Object.entries(tile.mesh.geometry.attributes)) g.setAttribute(name, a)
        g.setIndex(tile.mesh.geometry.index)
        g.setDrawRange(0, 0)
        tile.paint = new Mesh(g, this.materials.near)
        tile.paint.matrixAutoUpdate = false
        tile.paint.matrix.copy(tile.mesh.matrix)
        tile.paint.matrixWorldNeedsUpdate = true
        tile.paint.frustumCulled = false
        tile.paint.renderOrder = 81
        tile.paint.layers.disable(0)
        engine.scene.add(tile.paint)
      }
    })
  }

  private build(m: StreetMesh, set: Set, box: Box3): Mesh {
    const g = new BufferGeometry()
    const corner = new BufferAttribute(m.position, 4)
    g.setAttribute('position', corner)
    g.setAttribute('aCorner', corner)
    g.setAttribute('aDir', new BufferAttribute(m.dir, 4, true))
    g.setAttribute('aUv', new BufferAttribute(m.uv, 2))
    g.setAttribute('aTone', new BufferAttribute(m.tone, 4, true))
    const small = m.position.length / 4 < 65536
    if (set === 'deck') g.setIndex(new BufferAttribute(small ? new Uint16Array(m.index) : m.index, 1))
    else {
      g.setIndex(new BufferAttribute(small ? new Uint16Array(m.index.length) : new Uint32Array(m.index.length), 1).setUsage(DynamicDrawUsage))
      g.setDrawRange(0, 0)
    }
    const mesh = new Mesh(g, this.materials[set])
    mesh.matrixAutoUpdate = false
    mesh.matrix.makeScale(m.step, m.stepH, m.step)
    mesh.matrix.setPosition(m.east, m.base, m.north)
    mesh.matrixWorldNeedsUpdate = true
    mesh.frustumCulled = false
    // Detailed tiles go before the terrain and hide it; the flat ones are blended over it.
    mesh.renderOrder = set === 'far' ? 305 : 80
    mesh.layers.disable(0)
    if (set === 'deck') {
      const body = new BufferGeometry()
      body.setAttribute('position', corner)
      body.setAttribute('aCorner', corner)
      body.setIndex(new BufferAttribute(m.index.slice(0, m.paint), 1)) // paint casts no shadow
      // The ball around it, in the packed numbers of the mesh; the shader turns north to south, the ball is there already.
      const ball = box.getBoundingSphere(new Sphere())
      ball.center.set((ball.center.x - m.east) / m.step, (ball.center.y - m.base) / m.stepH, (ball.center.z - m.north) / m.step)
      ball.radius /= Math.max(m.step, m.stepH)
      body.boundingSphere = ball
      const twin = castShadow(mesh, this.depth, false)
      twin.geometry = body
      twin.frustumCulled = true
      twin.renderOrder = 0
    }
    return mesh
  }

  /** Puts the squares between two distances of the camera into the index buffer: surfaces first, then their paint. */
  private select(t: Tile, p: Vector3, from: number, to: number): boolean {
    const s = tileSize(t.level) / SIDE
    const e = ROOT_MIN + t.x * SIDE * s
    const n = ROOT_MIN + t.y * SIDE * s
    const up = Math.max(p.y - t.box.max.y, t.box.min.y - p.y, 0)
    const most = Math.max(Math.abs(p.y - t.box.max.y), Math.abs(t.box.min.y - p.y))
    const many = SIDE * SIDE
    let want = 0
    for (let c = 0; c < many; c++) {
      const x = p.x - e - (c % SIDE) * s
      const y = -p.z - n - Math.floor(c / SIDE) * s
      // Things that belong to a square may stand out of it by a few metres.
      const near = Math.hypot(Math.max(-x, x - s, 0), Math.max(-y, y - s, 0), up) - 12
      const far = Math.hypot(Math.max(Math.abs(x), Math.abs(x - s)), Math.max(Math.abs(y), Math.abs(y - s)), most) + 12
      const any = t.cells[c + 1]! > t.cells[c]! || t.cells[c + many + 1]! > t.cells[c + many]!
      if (any && near < to && far > from) want |= 1 << c
    }
    if (want !== t.drawn) {
      t.drawn = want
      const g = t.mesh!.geometry
      const index = g.index!
      const out = index.array as Uint16Array | Uint32Array
      let k = 0
      let bare = 0
      for (let c = 0; c < 2 * many; c++) {
        if (c === many) bare = k
        if (!(want & (1 << (c % many)))) continue
        const part = t.index.subarray(t.cells[c]!, t.cells[c + 1]!)
        out.set(part, k)
        k += part.length
      }
      g.setDrawRange(0, t.paint ? bare : k)
      t.paint?.geometry.setDrawRange(bare, k - bare)
      index.clearUpdateRanges()
      index.addUpdateRange(0, k)
      index.needsUpdate = true
    }
    return want !== 0
  }

  /** Calls back for each triangle of the detailed surfaces, without paint, around a place: what it is made of, then east and north of its corners. */
  eachSurface(east: number, north: number, reach: number, visit: (kind: number, ax: number, ay: number, bx: number, by: number, cx: number, cy: number) => void): void {
    for (const t of this.tiles.values()) {
      if (t.set !== 'near' || !t.mesh) continue
      const p = t.mesh.geometry.getAttribute('position').array
      const m = t.mesh.matrix.elements
      const s = tileSize(t.level) / SIDE
      for (let c = 0; c < SIDE * SIDE; c++) {
        // Triangles are sorted by their middle and may stand out of their square a little.
        const x = ROOT_MIN + (t.x * SIDE + (c % SIDE) + 0.5) * s - east
        const y = ROOT_MIN + (t.y * SIDE + Math.floor(c / SIDE) + 0.5) * s - north
        if (Math.max(Math.abs(x), Math.abs(y)) > reach + s / 2 + 12) continue
        for (let k = t.cells[c]!; k < t.cells[c + 1]!; k += 3) {
          const [a, b, d] = [t.index[k]! * 4, t.index[k + 1]! * 4, t.index[k + 2]! * 4]
          visit(
            p[a + 3]!,
            m[12]! + p[a]! * m[0]!,
            m[14]! + p[a + 2]! * m[10]!,
            m[12]! + p[b]! * m[0]!,
            m[14]! + p[b + 2]! * m[10]!,
            m[12]! + p[d]! * m[0]!,
            m[14]! + p[d + 2]! * m[10]!,
          )
        }
      }
    }
  }

  private drop(t: Tile): void {
    if (t.set === 'near') this.changes++
    t.mesh?.removeFromParent()
    t.mesh?.geometry.dispose()
    t.paint?.removeFromParent()
    t.paint?.geometry.dispose()
    for (const c of t.mesh?.children ?? []) (c as Mesh).geometry.dispose()
    this.tiles.delete(t.key)
  }

  update(f: Frame): void {
    this.tick++
    if (!this.materials) return
    this.signs?.update(f)
    const cam = f.camera.position
    if (this.busy && this.ctx.loader.pending === 0) {
      // Some tiles could not be loaded: go on without them.
      for (const t of this.tiles.values()) t.ready = true
      this.busy = 0
    }
    // The detailed set ends where the first tile is missing.
    let complete = this.reach
    const visit = (set: Set, range: number): void => {
      const near = set === 'near'
      const level = near ? NEAR_LEVEL : WIDE_LEVEL
      const s = tileSize(level)
      const cx = Math.floor((cam.x - ROOT_MIN) / s)
      const cy = Math.floor((-cam.z - ROOT_MIN) / s)
      const k = Math.ceil(range / s)
      for (let y = cy - k; y <= cy + k; y++) {
        for (let x = cx - k; x <= cx + k; x++) {
          const there = near ? this.detailed?.has(level, x, y) || this.wide?.has(WIDE_LEVEL, x >> 2, y >> 2) : (set === 'deck' ? this.raised : this.wide)?.has(level, x, y)
          if (!there) continue
          const dx = Math.max(ROOT_MIN + x * s - cam.x, cam.x - ROOT_MIN - (x + 1) * s, 0)
          const dy = Math.max(ROOT_MIN + y * s + cam.z, -cam.z - ROOT_MIN - (y + 1) * s, 0)
          const flat = Math.hypot(dx, dy)
          if (Math.hypot(flat, Math.max(0, cam.y - 60)) > range) continue
          const t = this.tiles.get(tileKey(level, x, y) + (set === 'deck' ? DECKS : 0))
          if (t) t.used = this.tick
          else this.request(set, x, y)
          if (near && !t?.ready) complete = Math.min(complete, Math.hypot(flat, cam.y - 60) - 5)
        }
      }
    }
    visit('near', this.reach)
    visit('far', this.fade.w)
    visit('deck', this.high)
    const end = Math.max(complete, 0)
    const now = f.still || end < this.fade.y ? end : damp(this.fade.y, end, 2.5, f.dt)
    this.fade.x = now * 0.8
    this.fade.y = Math.max(now, 0.01)
    for (const t of this.tiles.values()) if (t.ready && t.used < this.tick - 300) this.drop(t)
  }

  beforePass(camera: PerspectiveCamera, pass: 'main' | 'reflection'): void {
    if (pass === 'reflection') return
    this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    this.frustum.setFromProjectionMatrix(this.pv, camera.coordinateSystem, camera.reversedDepth)
    const p = camera.position
    for (const t of this.tiles.values()) {
      if (!t.mesh) continue
      const visible =
        t.box.distanceToPoint(p) < (t.set === 'near' ? this.fade.y : t.set === 'deck' ? this.high : this.fade.w) &&
        this.frustum.intersectsBox(t.box) &&
        (t.set === 'deck' || this.select(t, p, t.set === 'near' ? 0 : this.fade.x, t.set === 'near' ? this.fade.y : this.fade.w))
      show(t.mesh, visible)
      if (t.paint) show(t.paint, visible)
    }
    if (this.line) {
      const d = this.lineBox.distanceToPoint(p)
      this.line.geometry.instanceCount = this.spans[d < ARMS * this.wires ? 1 : 0]
      show(this.line, d < WIRES * this.wires && this.frustum.intersectsBox(this.lineBox))
    }
  }
}
