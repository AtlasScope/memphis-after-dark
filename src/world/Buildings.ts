/**
 * Every building that is not modelled by hand. Tiles hold compact records; workers turn them into meshes at three
 * levels: closed shapes to the edge of the near range, eaves and parapets within a kilometre or so, and posts,
 * railings, awnings and steps in the blocks around the camera. Large and tall buildings also exist in a light
 * city-wide set, which fills the distance, the river's reflection and the widest shadow map.
 */
import {
  Box3, BufferAttribute, BufferGeometry, Camera, DataTexture, DoubleSide, Frustum, FrontSide, GLSL3, LOD, Matrix4, Mesh, NearestFilter, OrthographicCamera,
  RedFormat, RGBAIntegerFormat, ShaderMaterial, UnsignedByteType, UnsignedIntType, Vector3, type Ray,
} from 'three' // prettier-ignore
import { globals, ORTHO, SURFACE, type U } from '../render/globals'
import { LAYER_REFLECT, LAYER_SHADOW, LAYER_SHADOW_FAR } from '../render/Shadows'
import { FIRST_YEAR, Flag, HEIGHT_OFFSET, HEIGHT_SCALE, type BuildingTile } from '../workers/buildings.decode'
import type { BuildingReply, BuildingRequest } from '../workers/buildings.build'
import { KINDS, KIND_WORDS, STYLE_WORDS, USES } from '../workers/buildings.looks'
import { RUN, TABLE_WIDTH, type BuildingMesh } from '../workers/buildings.mesh'
import { gunzip, readJson } from './loader'
import { pickBuilding, reaches } from './buildings.pick'
import { ROOT_MIN, TileIndex, tileKey, tileSize } from './quadtree'
import type { Context, Frame, Pick, System } from './World'
import vert from '../render/shaders/building.vert.glsl?raw'
import frag from '../render/shaders/building.frag.glsl?raw'
import depthVert from '../render/shaders/building.depth.vert.glsl?raw'

const NEAR = 6
const FAR = 4
/** Buildings may hang over the edge of their tile; coordinates cover this much extra on each side. */
const BLEED = { near: 0.3, far: 0.125 }
/** The close-up set is made in blocks this wide. */
const BLOCK = 320
const MARGIN = 60
/** Shadow maps wider than this are drawn from the city-wide set: a house is less than two of their pixels. */
const WIDE_SHADOW = 3200
/** Unseen triangles that are drawn along rather than spend another draw call on leaving them out. */
const GAP = { low: 9000, other: 6000 }
/** A tile is drawn in at most this many calls. */
const PARTS = { low: 2, other: 3 }
/** A block of the city-wide set rests while its tallest building covers fewer pixels than this; the picture on the ground shows its roofs. */
const LEAST = 2.5
/** Small devices draw this share of each block of the city-wide set, which begins with the buildings that count most. */
const SHARE = 0.6
const FEET = 3.28084
/** Last of USES: nobody works or lives there. */
const VACANT = USES.length - 1
const HOUSE = 0

/** Entry of a building in the National Register nomination of its district. */
interface Entry {
  year: number
  circa: boolean
  style: string
  area: string
}
/** names.bin. Places are metres times ten; those of the register run from one entry to the next. */
interface NameFile {
  names: [number, number, string, number][]
  register: { e: number[]; n: number[]; year: number[]; circa: number[]; style: number[]; area: number[]; styles: string[]; areas: string[] }
}
const spot = (e: number, n: number): string => `${Math.round(e)},${Math.round(n)}`
/** What is known of the building whose centre is here. The file rounds centres to a few centimetres, so the next metre is tried too. */
function around<T>(all: Map<string, T> | null, e: number, n: number): T | undefined {
  if (!all) return undefined
  let v = all.get(spot(e, n))
  for (let k = 0; v === undefined && k < 9; k++) v = all.get(spot(e + (k % 3) - 1, n + Math.floor(k / 3) - 1))
  return v
}

type Kind = 'near' | 'far' | 'close'
interface Piece {
  mesh: Mesh
  twin: Mesh
  box: Box3
  shade: ShaderMaterial
  uniforms: { uGrow: U<number> }
  /** Stretches of the index with their bounds in the scene, see BuildingMesh.runs. */
  runs: Float32Array
  /** Kept for the geometry's groups, so that no camera makes new ones. */
  parts: Part[]
}
/** Part of an index in one draw call. */
interface Part {
  start: number
  count: number
  materialIndex: number
}
interface Tile {
  key: number
  x: number
  y: number
  far: boolean
  box: Box3
  /** The file as it came, for making another level of detail from it. */
  file: ArrayBuffer | null
  piece: Piece | null
  level: number
  busy: boolean
  used: number
  records: BuildingTile | null
  size: { radius: Float32Array; top: Float32Array } | null
  /** Height of its tallest building, metres. */
  tall: number
  /** Whether any of it is large enough to be seen. */
  shown: boolean
}
interface Close {
  key: number
  tile: Tile
  e: number
  n: number
  box: Box3
  piece: Piece | null
  busy: boolean
  used: number
}

/** Decides for every camera, shadow maps included, which meshes it gets to see. */
class TileSet extends LOD {
  constructor(private choose: (camera: Camera) => void) {
    super()
    this.layers.enableAll()
    this.matrixAutoUpdate = false
  }
  override update(camera: Camera): void {
    this.choose(camera)
  }
}

export class Buildings implements System {
  readonly name = 'buildings'
  private ctx!: Context
  private near!: TileIndex
  private far!: TileIndex
  private tiles = new Map<number, Tile>()
  private close = new Map<number, Close>()
  private mask = new Uint8Array(64 * 64)
  private tNearMask = { value: new DataTexture(this.mask, 64, 64, RedFormat, UnsignedByteType) }
  private uMasked = { value: 1 }
  private uRange = { value: 5200 }
  /** How far the close-up set reaches, metres. */
  private uReach = { value: 360 }
  private group = new TileSet((c) => this.choose(c))
  private frustum = new Frustum()
  private pv = new Matrix4()
  private tick = 0
  private pendingFar = 0
  private names: Map<string, string> | null = null
  private register: Map<string, Entry> | null = null
  range = 5200
  /** Calls and triangles offered to the last main and mirror cameras and to each shadow map; read by the tests of the budget. */
  readonly drawn = { main: [0, 0], mirror: [0, 0], shadow0: [0, 0], shadow1: [0, 0], shadow2: [0, 0] }
  /** Small devices take the widest shadow map from the city-wide set at any width. */
  private thrifty = false
  private box = new Box3()

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const q = ctx.quality
    this.range = 5200 * q.detail
    this.uRange.value = this.range
    this.uReach.value = q.tier === 'low' ? 170 : q.tier === 'medium' ? 260 : 380
    this.thrifty = q.tier === 'low'
    const json = await readJson<Record<'near' | 'far', ConstructorParameters<typeof TileIndex>[0]>>(ctx.loader.base + 'buildings/index.json')
    this.near = new TileIndex(json.near)
    this.far = new TileIndex(json.far)
    const t = this.tNearMask.value
    t.minFilter = t.magFilter = NearestFilter
    t.needsUpdate = true
    ctx.engine.scene.add(this.group)
    for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) if (this.far.has(FAR, x, y)) this.request(x, y, true)
    ctx.loader.add('buildings/names.bin', 9, async (r) => {
      const v = JSON.parse(new TextDecoder().decode(await gunzip(r))) as NameFile
      this.names = new Map(v.names.map(([e, n, name]) => [spot(e / 10, n / 10), name]))
      const { register: g } = v
      this.register = new Map()
      for (let i = 0, e = 0, n = 0; i < g.e.length; i++) {
        e += g.e[i]!
        n += g.n[i]!
        this.register.set(spot(e / 10, n / 10), { year: g.year[i]!, circa: g.circa[i] === 1, style: g.styles[g.style[i]!]!, area: g.areas[g.area[i]!]! })
      }
    })
  }

  settled(): boolean {
    if (this.pendingFar > 0) return false
    for (const t of this.tiles.values()) if (t.busy) return false
    for (const c of this.close.values()) if (c.busy) return false
    return true
  }

  private unit(far: boolean): number {
    return (tileSize(far ? FAR : NEAR) * (1 + 2 * (far ? BLEED.far : BLEED.near))) / 65535
  }
  /** East and north of the corner of a tile's grid. */
  private corner(t: { x: number; y: number; far: boolean }): [number, number] {
    const s = tileSize(t.far ? FAR : NEAR)
    const m = s * (t.far ? BLEED.far : BLEED.near)
    return [ROOT_MIN + t.x * s - m, ROOT_MIN + t.y * s - m]
  }

  private request(x: number, y: number, far: boolean): void {
    const level = far ? FAR : NEAR
    const s = tileSize(level)
    const e = ROOT_MIN + x * s
    const n = ROOT_MIN + y * s
    const box = new Box3(new Vector3(e, 0, -(n + s)), new Vector3(e + s, 140, -n))
    const tile: Tile = {
      key: tileKey(level, x, y),
      x,
      y,
      far,
      box,
      file: null,
      piece: null,
      level: -1,
      busy: true,
      used: this.tick,
      records: null,
      size: null,
      tall: 0,
      shown: far,
    }
    this.tiles.set(tile.key, tile)
    if (far) this.pendingFar++
    const away = this.distance(box)
    this.ctx.loader.add(`buildings/${far ? 'far' : 'near'}/${x}_${y}.bin`, far ? 1.5 + away / 6000 : 2 + away / 4000, async (r) => {
      const data = await r.arrayBuffer()
      if (!far) tile.file = data
      if (far) this.pendingFar--
      await this.build(tile, far ? 0 : this.wanted(tile), far ? data : data.slice(0))
    })
  }

  private wanted(t: Tile): number {
    if (t.far) return 0
    const near = 1250 * Math.min(1, this.ctx.quality.detail * 1.1)
    return this.distance(t.box) < near * (t.level === 1 ? 1.25 : 1) ? 1 : 0
  }

  /** Makes a tile's mesh in a worker; the old one stays until the new one is there. */
  private async build(t: Tile, level: number, data: ArrayBuffer): Promise<void> {
    t.busy = true
    const edge = tileSize(t.far ? FAR : NEAR) * (t.far ? BLEED.far : BLEED.near)
    const request: BuildingRequest = { mesh: { unit: this.unit(t.far), level: level ? 1 : 0, far: t.far, edge }, keep: !t.records }
    try {
      const { mesh, tile } = await this.ctx.pool.run<BuildingReply>('buildings', data, request)
      if (tile) {
        t.records = tile
        t.size = reaches(tile)
        t.tall = t.size.top.reduce((most, top, i) => Math.max(most, top - tile.floor0[i]! / 10), 0)
      }
      if (this.tiles.get(t.key) !== t) return
      const [e, n] = this.corner(t)
      const first = t.piece === null
      this.drop(t.piece)
      t.piece = this.piece(mesh, this.unit(t.far), e, n, t.far ? 'far' : 'near', t.x * 4, t.y * 4)
      t.box.copy(t.piece.box)
      t.level = level
      // A tile that arrives while the camera is already among its houses lets them rise instead of appearing.
      if (first && !this.still && (t.far || this.distance(t.box) < this.range * 0.8)) t.piece.uniforms.uGrow.value = 0
      if (!t.far) this.cover(t.x, t.y, 255)
    } finally {
      t.busy = false
    }
  }

  private async buildClose(c: Close): Promise<void> {
    const [e, n] = this.corner(c.tile)
    const request: BuildingRequest = { detail: { unit: this.unit(false), e: c.e - e, n: c.n - n, size: BLOCK, margin: MARGIN } }
    try {
      const { mesh } = await this.ctx.pool.run<BuildingReply>('buildings', c.tile.file!.slice(0), request)
      if (this.close.get(c.key) !== c || mesh.index.length === 0) return
      c.piece = this.piece(mesh, (BLOCK + 2 * MARGIN) / 65535, c.e - MARGIN, c.n - MARGIN, 'close', 0, 0)
      c.box.copy(c.piece.box)
    } finally {
      c.busy = false
    }
  }

  private table(data: Uint32Array): DataTexture {
    const t = new DataTexture(data, TABLE_WIDTH, data.length / 4 / TABLE_WIDTH, RGBAIntegerFormat, UnsignedIntType)
    t.internalFormat = 'RGBA32UI'
    t.minFilter = t.magFilter = NearestFilter
    t.needsUpdate = true
    return t
  }

  private piece(m: BuildingMesh, unit: number, e: number, n: number, set: Kind, firstX: number, firstY: number): Piece {
    const g = new BufferGeometry()
    const position = new BufferAttribute(m.position, 4)
    g.setAttribute('position', position)
    g.setAttribute('aWorld', position)
    g.setAttribute('aWall', new BufferAttribute(m.wall, 2))
    g.setAttribute('aInfo', new BufferAttribute(m.info, 4))
    g.setIndex(new BufferAttribute(m.index, 1))
    const uGrow = { value: 1 }
    const own = {
      tBld: { value: this.table(m.records) },
      tWall: { value: this.table(m.walls) },
      uCover: { value: new Vector3(set === 'far' ? 1 : 0, firstX, firstY) },
      tNearMask: this.tNearMask,
      uMasked: this.uMasked,
      uRange: set === 'near' ? this.uRange : { value: 1e9 },
      uGrow,
    }
    const defines: Record<string, number> = {}
    if (this.ctx.quality.highShadows) defines['HIGH_SHADOWS'] = 1
    if (set === 'close') defines['CLOSE'] = 1
    const shade = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      uniforms: { ...globals(...SURFACE, ...ORTHO, 'uBendCenter', 'uSeason'), ...own, uReach: this.uReach },
      defines,
      side: FrontSide,
      alphaToCoverage: set === 'close', // railings, and a soft edge where the set ends
    })
    // As a list of one, so that a tile can be drawn in parts (see `choose`).
    const mesh = new Mesh(g, [shade])
    this.stand(mesh, unit, e, n)
    mesh.layers.enable(LAYER_REFLECT)
    mesh.renderOrder = set === 'far' ? 60 : set === 'close' ? 40 : 50
    // Shadows need shapes only.
    const depth = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: depthVert,
      fragmentShader: 'out vec4 o; void main() { o = vec4(1.0); }',
      uniforms: { ...own, ...globals('uCam', 'uBendCenter') },
      side: DoubleSide,
    })
    const twin = new Mesh(g, [depth])
    this.stand(twin, unit, e, n)
    twin.layers.set(LAYER_SHADOW)
    twin.layers.enable(LAYER_SHADOW_FAR)
    this.group.add(mesh, twin)
    const box = new Box3(new Vector3(e + m.min[0], m.min[1] - 1, -(n + m.max[2])), new Vector3(e + m.max[0], m.max[1] + 1, -(n + m.min[2])))
    const { runs } = m
    for (let i = 1; i < runs.length; i += RUN) {
      const n0 = runs[i + 2]!
      runs[i]! += e
      runs[i + 1]! -= 1
      runs[i + 2] = -(n + runs[i + 5]!)
      runs[i + 3]! += e
      runs[i + 4]! += 1
      runs[i + 5] = -(n + n0)
    }
    return { mesh, twin, box, shade, uniforms: { uGrow }, runs, parts: [] }
  }

  /**
   * Leaves out the stretches of a tile that a camera does not see and returns how many triangles stay. Gaps too small to be
   * worth a draw call are drawn along, then the smallest gaps, until few enough parts are left.
   */
  private cut(p: Piece, set: Kind): number {
    const g = p.mesh.geometry
    const stop = set === 'far' && this.thrifty ? Math.ceil((g.index!.count / 3) * SHARE) * 3 : g.index!.count
    const { runs, parts } = p
    const { from, box } = this
    const gap = 3 * (this.thrifty ? GAP.low : GAP.other)
    let n = 0
    let end = 0
    for (let i = 0; i < runs.length; i += RUN) {
      box.min.set(runs[i + 1]!, runs[i + 2]!, runs[i + 3]!)
      box.max.set(runs[i + 4]!, runs[i + 5]!, runs[i + 6]!)
      if ((from && set === 'near' && box.distanceToPoint(from) > this.range) || !this.frustum.intersectsBox(box)) continue
      const start = runs[i]!
      end = this.put(parts, n, n > 0 && start - end < gap, start, runs[i + RUN] ?? stop)
      n = this.count
    }
    if (runs.length === 0) {
      this.put(parts, 0, false, 0, stop)
      n = 1
    }
    while (n > (this.thrifty ? PARTS.low : PARTS.other)) {
      let k = 1
      for (let i = 2; i < n; i++) if (this.gap(parts, i) < this.gap(parts, k)) k = i
      parts[k - 1]!.count = parts[k]!.start + parts[k]!.count - parts[k - 1]!.start
      const spare = parts[k]!
      for (let i = k; i < n - 1; i++) parts[i] = parts[i + 1]!
      parts[--n] = spare
    }
    g.groups.length = n
    let sum = 0
    for (let i = 0; i < n; i++) {
      g.groups[i] = parts[i]!
      sum += parts[i]!.count
    }
    this.count = n
    return sum / 3
  }
  /** Lengthens the last of n parts up to `stop`, or begins another. */
  private put(parts: Part[], n: number, on: boolean, start: number, stop: number): number {
    if (on) parts[n - 1]!.count = stop - parts[n - 1]!.start
    else {
      const q = (parts[n] ??= { start: 0, count: 0, materialIndex: 0 })
      q.start = start
      q.count = stop - start
    }
    this.count = on ? n : n + 1
    return stop
  }
  /** Parts of the tile in hand. */
  private count = 0
  /** Where the eye is while the picture itself is drawn: tiles reach beyond the near range, their houses need not. */
  private from: Vector3 | null = null
  private gap(parts: Part[], i: number): number {
    return parts[i]!.start - parts[i - 1]!.start - parts[i - 1]!.count
  }

  /** Grid steps to metres. The grid counts north upwards and the scene counts it down, hence the minus. */
  private stand(mesh: Mesh, unit: number, e: number, n: number): void {
    mesh.matrixAutoUpdate = false
    mesh.matrix.makeScale(unit, HEIGHT_SCALE, -unit)
    mesh.matrix.setPosition(e, HEIGHT_OFFSET, -n)
    mesh.matrixWorldNeedsUpdate = true
    mesh.frustumCulled = false // chosen per camera in `choose`
    mesh.visible = false
  }

  private drop(p: Piece | null): void {
    if (!p) return
    p.mesh.removeFromParent()
    p.twin.removeFromParent()
    p.mesh.geometry.dispose()
    ;(p.shade.uniforms['tBld']!.value as DataTexture).dispose()
    ;(p.shade.uniforms['tWall']!.value as DataTexture).dispose()
    p.shade.dispose()
    for (const m of p.twin.material as ShaderMaterial[]) m.dispose()
  }

  private cover(x: number, y: number, v: number): void {
    this.mask[y * 64 + x] = v
    this.tNearMask.value.needsUpdate = true
  }

  private distance(box: Box3): number {
    return box.distanceToPoint(this.ctx.engine.camera.position)
  }

  private still = false

  update(f: Frame): void {
    this.tick++
    this.still = f.still
    const cam = f.camera.position
    const s = tileSize(NEAR)
    const cx = Math.floor((cam.x - ROOT_MIN) / s)
    const cy = Math.floor((-cam.z - ROOT_MIN) / s)
    const reach = Math.ceil(this.range / s)
    for (let y = cy - reach; y <= cy + reach; y++) {
      for (let x = cx - reach; x <= cx + reach; x++) {
        if (!this.near.has(NEAR, x, y)) continue
        const dx = Math.max(ROOT_MIN + x * s - cam.x, cam.x - ROOT_MIN - (x + 1) * s, 0)
        const dy = Math.max(ROOT_MIN + y * s + cam.z, -cam.z - ROOT_MIN - (y + 1) * s, 0)
        if (Math.hypot(dx, dy, Math.max(cam.y - 60, 0)) > this.range) continue
        const t = this.tiles.get(tileKey(NEAR, x, y))
        if (t) t.used = this.tick
        else this.request(x, y, false)
      }
    }
    for (const t of this.tiles.values()) {
      const p = t.piece
      if (t.far) t.shown = t.tall > this.distance(t.box) * f.pixel * LEAST * (t.shown ? 0.85 : 1)
      if (p) {
        const { uGrow } = p.uniforms
        const goal = t.far && !t.shown ? 0 : 1
        if (uGrow.value !== goal) uGrow.value = f.still ? goal : Math.min(1, Math.max(0, uGrow.value + Math.sign(goal - uGrow.value) * f.dt * 1.6))
      }
      if (t.far) continue
      if (t.file && !t.busy && p) {
        const want = this.wanted(t)
        if (want !== t.level) void this.build(t, want, t.file.slice(0))
      }
      if (t.busy || t.used > this.tick - 240 || this.distance(t.box) < this.range * 1.4) continue
      this.drop(p)
      this.tiles.delete(t.key)
      this.cover(t.x, t.y, 0)
    }
    this.closeUp(cam)
  }

  /** Keeps the close-up blocks around the camera, one new block at a time. */
  private closeUp(cam: Vector3): void {
    const reach = this.uReach.value
    const e0 = Math.floor((cam.x - reach - ROOT_MIN) / BLOCK)
    const e1 = Math.floor((cam.x + reach - ROOT_MIN) / BLOCK)
    const n0 = Math.floor((-cam.z - reach - ROOT_MIN) / BLOCK)
    const n1 = Math.floor((-cam.z + reach - ROOT_MIN) / BLOCK)
    let started = 0
    for (let y = n0; y <= n1; y++) {
      for (let x = e0; x <= e1; x++) {
        const tile = this.tiles.get(tileKey(NEAR, x >> 2, y >> 2))
        if (!tile?.file || !tile.piece) continue
        const e = ROOT_MIN + x * BLOCK
        const n = ROOT_MIN + y * BLOCK
        const dx = Math.max(e - cam.x, cam.x - e - BLOCK, 0)
        const dy = Math.max(n + cam.z, -cam.z - n - BLOCK, 0)
        if (Math.hypot(dx, dy, Math.max(cam.y - tile.box.min.y - 30, 0)) > reach) continue
        const key = y * 65536 + x
        const c = this.close.get(key)
        if (c) c.used = this.tick
        else if (this.still || started++ < 1) {
          const fresh: Close = { key, tile, e, n, box: new Box3(), piece: null, busy: true, used: this.tick }
          this.close.set(key, fresh)
          void this.buildClose(fresh)
        }
      }
    }
    for (const c of this.close.values()) {
      if (c.busy || c.used > this.tick - 120) continue
      this.drop(c.piece)
      this.close.delete(c.key)
    }
  }

  private choose(camera: Camera): void {
    const shadow = (camera as OrthographicCamera).isOrthographicCamera === true
    const mirror = !shadow && !camera.layers.isEnabled(0)
    this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    this.frustum.setFromProjectionMatrix(this.pv, camera.coordinateSystem, camera.reversedDepth)
    const o = camera as OrthographicCamera
    const half = shadow ? (o.right - o.left) / 2 : 0
    const widest = shadow && camera.layers.isEnabled(LAYER_SHADOW_FAR)
    const nearSet = shadow ? half < WIDE_SHADOW && !(widest && this.thrifty) : !mirror
    this.uMasked.value = nearSet ? 1 : 0
    const { drawn } = this
    const count = widest ? drawn.shadow2 : shadow ? (half < 340 ? drawn.shadow0 : drawn.shadow1) : mirror ? drawn.mirror : drawn.main
    count[0] = count[1] = 0
    this.from = shadow || mirror ? null : camera.position
    for (const t of this.tiles.values()) this.show(t.piece, t.far ? !nearSet || !this.hidden(t) : nearSet, t.far ? 'far' : 'near', shadow, count)
    const fine = !mirror && (!shadow || half < 700)
    for (const c of this.close.values()) this.show(c.piece, fine && c.used === this.tick, 'close', shadow, count)
  }

  private show(p: Piece | null, on: boolean, set: Kind, shadow: boolean, count: number[]): void {
    if (!p) return
    const triangles = on && p.uniforms.uGrow.value > 0 && this.frustum.intersectsBox(p.box) ? this.cut(p, set) : 0
    p.mesh.visible = triangles > 0 && !shadow
    p.twin.visible = triangles > 0 && shadow
    if (triangles === 0) return
    count[0]! += this.count
    count[1]! += triangles
  }

  /** Whether every building of a distant tile is already drawn by the tiles close by. */
  private hidden(t: Tile): boolean {
    for (let y = 0; y < 4; y++) {
      for (let x = 0; x < 4; x++) if (this.near.has(NEAR, t.x * 4 + x, t.y * 4 + y) && !this.mask[(t.y * 4 + y) * 64 + t.x * 4 + x]) return false
    }
    return true
  }

  pick(ray: Ray, pixel: number): Pick | null {
    void pixel
    let best: { t: Tile; b: number; s: number } | null = null
    const at = new Vector3()
    for (const t of this.tiles.values()) {
      if (!t.records || !t.size || (t.far && this.hidden(t))) continue
      if (!ray.intersectBox(t.box, at) && !t.box.containsPoint(ray.origin)) continue
      const [e, n] = this.corner(t)
      const o = [ray.origin.x - e, ray.origin.y, -ray.origin.z - n] as const
      const hit = pickBuilding(t.records, t.size, this.unit(t.far), o, [ray.direction.x, ray.direction.y, -ray.direction.z], best?.s ?? Infinity)
      if (hit) best = { t, b: hit.building, s: hit.distance }
    }
    if (!best) return null
    return this.describe(best.t, best.b, ray, best.s)
  }

  private describe(t: Tile, b: number, ray: Ray, s: number): Pick {
    const r = t.records!
    const [e, n] = this.corner(t)
    const u = this.unit(t.far)
    const kind = KINDS[r.kind[b]!]!
    const flags = r.form[b]!
    const [x, y] = [e + r.cx[b]! * u, n + r.cy[b]! * u]
    const name = around(this.names, x, y)
    const entry = around(this.register, x, y)
    const what = (r.use[b] === HOUSE && entry && STYLE_WORDS[entry.style]) || KIND_WORDS[kind] || USES[r.use[b]!]!
    const height = Math.round((t.size!.top[b]! - r.floor0[b]! / 10) * FEET)
    const year = r.year[b]! ? r.year[b]! + FIRST_YEAR : 0
    const age = (flags & Flag.ExactYear) !== 0 ? `, built ${year}` : entry ? `, built about ${entry.year}` : year ? `, probably ${Math.floor(year / 10) * 10}s` : ''
    const empty = r.use[b] === VACANT && what !== USES[VACANT] ? ', standing empty' : ''
    const measured = (flags & Flag.Measured) !== 0
    return {
      title: name ?? what,
      detail: `${name ? `${what}, ` : ''}${measured ? '' : 'about '}${height} ft tall${age}${empty}${entry ? `, ${entry.area}` : ''}`,
      basis: measured ? 'observed' : 'reconstructed',
      at: ray.at(s, new Vector3()),
      distance: s,
    }
  }

  /** Numbers for the status page and for tests. */
  stats(): Record<string, number> {
    let bytes = 0
    for (const p of [...this.tiles.values(), ...this.close.values()]) {
      const g = p.piece?.mesh.geometry
      if (g) bytes += g.index!.array.byteLength + g.getAttribute('position')!.array.byteLength * 2
    }
    return {
      tiles: this.tiles.size,
      close: this.close.size,
      bytes,
      mainCalls: this.drawn.main[0]!,
      mainTriangles: this.drawn.main[1]!,
      mirrorCalls: this.drawn.mirror[0]!,
      shadowCalls: this.drawn.shadow0[0]! + this.drawn.shadow1[0]! + this.drawn.shadow2[0]!,
    }
  }
}
