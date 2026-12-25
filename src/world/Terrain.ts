/** Streams adaptive terrain meshes and picks a level of detail for each part of the view. */
import { Box3, BufferAttribute, BufferGeometry, Frustum, GLSL3, Group, Matrix4, Mesh, PerspectiveCamera, ShaderMaterial } from 'three'
import { globals, ORTHO, SURFACE } from '../render/globals'
import { LAYER_REFLECT, LAYER_SHADOW } from '../render/Shadows'
import type { TerrainTileData } from '../workers/terrain.decode'
import type { WorkerPool } from '../workers/pool'
import { farLand } from './farLand'
import type { Loader } from './loader'
import { ROOT_MIN, TileIndex, tileKey, tileSize } from './quadtree'
import vert from '../render/shaders/terrain.vert.glsl?raw'
import frag from '../render/shaders/terrain.frag.glsl?raw'

const ERROR = [60, 14, 8, 4.5, 2.4, 1.2, 0.55, 0.26, 0.13, 0.07]

/** Lower than this the horizon lies on the map, metres. */
const HIGH = 70

/** Steps per tile side for height lookups. */
const GRID = 128

interface Node {
  data: TerrainTileData
  mesh: Mesh | null
  box: Box3
}

export class Terrain {
  readonly group = new Group()
  readonly material: ShaderMaterial
  private nodes = new Map<number, Node>()
  private packs = new Map<string, 'loading' | 'ready'>()
  private index!: TileIndex
  private frustum = new Frustum()
  private pv = new Matrix4()
  private shown: Mesh[] = []
  private grids = new Map<Node, Float32Array>()
  private busy = 0
  private far: Mesh | null = null
  /** Allowed geometric error on screen, in pixels. */
  tolerance = 1.6
  triangles = 0

  constructor(
    private loader: Loader,
    private pool: WorkerPool,
    highShadows: boolean,
  ) {
    this.material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      uniforms: globals(...SURFACE, ...ORTHO, 'uBendCenter', 'uSeason', 'tShore', 'uShore', 'uFall', 'uPixel', 'tDetail', 'tGround', 'uGroundRect'),
      defines: highShadows ? { HIGH_SHADOWS: 1 } : {},
    })
    this.group.matrixAutoUpdate = false
  }

  async load(): Promise<void> {
    this.index = new TileIndex(await (await fetch(this.loader.base + 'terrain/index.json')).json())
    await new Promise<void>((ok) => this.request('base', 0, ok))
    this.far = farLand((e, n) => this.heightAt(e, n), this.material)
    this.group.add(this.far)
  }

  get settled(): boolean {
    return this.busy === 0
  }

  private request(name: string, priority: number, done?: () => void): void {
    if (this.packs.has(name)) return
    this.packs.set(name, 'loading')
    this.busy++
    this.loader.add(`terrain/${name}.bin`, priority, async (r) => {
      const tiles = await this.pool.run<TerrainTileData[]>('terrain', await r.arrayBuffer())
      for (const t of tiles) {
        const s = tileSize(t.level)
        const e = ROOT_MIN + t.x * s
        const n = ROOT_MIN + t.y * s
        const box = new Box3()
        box.min.set(e, t.minZ - 2, -(n + s))
        box.max.set(e + s, t.maxZ + 1, -n)
        this.nodes.set(tileKey(t.level, t.x, t.y), { data: t, mesh: null, box })
      }
      this.packs.set(name, 'ready')
      this.busy--
      done?.()
    })
  }

  private packOf(level: number, x: number, y: number): string {
    if (level <= 3) return 'base'
    if (level <= 6) return `L3_${x >> (level - 3)}_${y >> (level - 3)}`
    return `L6_${x >> (level - 6)}_${y >> (level - 6)}`
  }

  private meshOf(node: Node): Mesh {
    if (node.mesh) return node.mesh
    const t = node.data
    const g = new BufferGeometry()
    g.setAttribute('position', new BufferAttribute(t.position, 4))
    g.setAttribute('aNormal', new BufferAttribute(t.normal, 4, true))
    g.setIndex(new BufferAttribute(t.index, 1))
    const m = new Mesh(g, this.material)
    const s = tileSize(t.level)
    m.matrixAutoUpdate = false
    // Tile space is east, up, north; the vertex shader turns north into -Z.
    m.matrix.makeScale(s / 256, 0.02, s / 256)
    m.matrix.setPosition(ROOT_MIN + t.x * s, -40, ROOT_MIN + t.y * s)
    m.matrixWorld.copy(m.matrix)
    m.matrixWorldAutoUpdate = false
    m.frustumCulled = false
    m.layers.enable(LAYER_REFLECT)
    m.layers.disable(LAYER_SHADOW)
    m.renderOrder = 300 - t.level
    m.visible = false
    this.group.add(m)
    node.mesh = m
    return m
  }

  /** Ground height at a place from the finest tile loaded so far, or 0 before anything has arrived. */
  heightAt(east: number, north: number): number {
    for (let level = this.index.maxLevel; level >= 1; level--) {
      const s = tileSize(level)
      const x = Math.floor((east - ROOT_MIN) / s)
      const y = Math.floor((north - ROOT_MIN) / s)
      const node = this.nodes.get(tileKey(level, x, y))
      if (!node) continue
      const grid = this.gridOf(node)
      const u = ((east - ROOT_MIN) / s - x) * GRID
      const v = ((north - ROOT_MIN) / s - y) * GRID
      const i = Math.min(GRID - 1, Math.floor(u))
      const j = Math.min(GRID - 1, Math.floor(v))
      const a = j * (GRID + 1) + i
      const fu = u - i
      const fv = v - j
      return (grid[a]! * (1 - fu) + grid[a + 1]! * fu) * (1 - fv) + (grid[a + GRID + 1]! * (1 - fu) + grid[a + GRID + 2]! * fu) * fv
    }
    return 0
  }

  /** Heights of one tile on a regular grid, drawn from its triangles the first time they are asked for. */
  private gridOf(node: Node): Float32Array {
    const known = this.grids.get(node)
    if (known) return known
    const g = new Float32Array((GRID + 1) * (GRID + 1))
    const p = node.data.position
    const t = node.data.index
    const k = GRID / 256
    for (let i = 0; i < t.length; i += 3) {
      const a = t[i]! * 4
      const b = t[i + 1]! * 4
      const c = t[i + 2]! * 4
      const ax = p[a]! * k
      const ay = p[a + 2]! * k
      const bx = p[b]! * k
      const by = p[b + 2]! * k
      const cx = p[c]! * k
      const cy = p[c + 2]! * k
      const area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
      if (Math.abs(area) < 1e-9) continue // skirts stand upright
      for (let y = Math.ceil(Math.min(ay, by, cy)); y <= Math.max(ay, by, cy); y++) {
        for (let x = Math.ceil(Math.min(ax, bx, cx)); x <= Math.max(ax, bx, cx); x++) {
          const w1 = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / area
          const w2 = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / area
          if (w1 < -1e-6 || w2 < -1e-6 || w1 + w2 > 1 + 1e-6) continue
          g[y * (GRID + 1) + x] = (p[a + 1]! + w1 * (p[b + 1]! - p[a + 1]!) + w2 * (p[c + 1]! - p[a + 1]!)) * 0.02 - 40
        }
      }
    }
    if (this.grids.size > 40) this.grids.delete(this.grids.keys().next().value!)
    this.grids.set(node, g)
    return g
  }

  /** Shows the right tiles for a camera. Called once per scene pass. */
  update(camera: PerspectiveCamera, pixelAngle: number, coarser = 1): void {
    for (const m of this.shown) m.visible = false
    this.shown.length = 0
    this.triangles = 0
    this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    this.frustum.setFromProjectionMatrix(this.pv, camera.coordinateSystem, camera.reversedDepth)
    const k = 1 / (pixelAngle * this.tolerance * coarser)
    if (this.far) this.far.visible = camera.position.y > HIGH // the camera of the mirror looks up from below the river
    for (let y = 0; y < 2; y++) for (let x = 0; x < 2; x++) this.visit(1, x, y, camera, k)
  }

  private visit(level: number, x: number, y: number, camera: PerspectiveCamera, k: number): void {
    const node = this.nodes.get(tileKey(level, x, y))
    if (!node) return
    if (!this.frustum.intersectsBox(node.box)) return
    const d = Math.max(node.box.distanceToPoint(camera.position), 1)
    if (ERROR[level]! * k > d && this.index.has(level + 1, x * 2, y * 2)) {
      const first = this.nodes.get(tileKey(level + 1, x * 2, y * 2))
      if (first) {
        for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) this.visit(level + 1, x * 2 + i, y * 2 + j, camera, k)
        return
      }
      this.request(this.packOf(level + 1, x * 2, y * 2), 1 + d / 3000)
    }
    const m = this.meshOf(node)
    m.visible = true
    this.shown.push(m)
    this.triangles += node.data.index.length / 3
  }
}
