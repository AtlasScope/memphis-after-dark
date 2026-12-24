/** Streams adaptive terrain meshes and picks a level of detail for each part of the view. */
import { Box3, BufferAttribute, BufferGeometry, Frustum, GLSL3, Group, Matrix4, Mesh, PerspectiveCamera, ShaderMaterial } from 'three'
import { globals, ORTHO, SURFACE } from '../render/globals'
import { LAYER_REFLECT, LAYER_SHADOW } from '../render/Shadows'
import type { TerrainTileData } from '../workers/terrain.decode'
import type { WorkerPool } from '../workers/pool'
import type { Loader } from './loader'
import { ROOT_MIN, TileIndex, tileKey, tileSize } from './quadtree'
import vert from '../render/shaders/terrain.vert.glsl?raw'
import frag from '../render/shaders/terrain.frag.glsl?raw'

const ERROR = [60, 14, 8, 4.5, 2.4, 1.2, 0.55, 0.26, 0.13, 0.07]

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
  private busy = 0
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
      uniforms: globals(...SURFACE, ...ORTHO, 'uBendCenter', 'uSeason'),
      defines: highShadows ? { HIGH_SHADOWS: 1 } : {},
    })
    this.group.matrixAutoUpdate = false
  }

  async load(): Promise<void> {
    this.index = new TileIndex(await (await fetch(this.loader.base + 'terrain/index.json')).json())
    await new Promise<void>((ok) => this.request('base', 0, ok))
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

  /** Shows the right tiles for a camera. Called once per scene pass. */
  update(camera: PerspectiveCamera, pixelAngle: number, coarser = 1): void {
    for (const m of this.shown) m.visible = false
    this.shown.length = 0
    this.triangles = 0
    this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    this.frustum.setFromProjectionMatrix(this.pv, camera.coordinateSystem, camera.reversedDepth)
    const k = 1 / (pixelAngle * this.tolerance * coarser)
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
