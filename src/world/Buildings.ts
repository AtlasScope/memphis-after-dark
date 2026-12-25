/** Streams building tiles, meshed in workers, with a lighter city-wide set for the distance. */
import {
  Box3,
  BufferAttribute,
  BufferGeometry,
  DataTexture,
  DoubleSide,
  Frustum,
  FrontSide,
  GLSL3,
  Matrix4,
  Mesh,
  NearestFilter,
  PerspectiveCamera,
  RedFormat,
  RGBAFormat,
  ShaderMaterial,
  Sphere,
  UnsignedByteType,
  Vector3,
} from 'three'
import { globals, ORTHO, SURFACE } from '../render/globals'
import { castShadow, LAYER_REFLECT } from '../render/Shadows'
import { BUILDING_TEX_WIDTH, type BuildingMesh } from '../workers/buildings.decode'
import { ROOT_MIN, TileIndex, tileKey, tileSize } from './quadtree'
import type { Context, Frame, System } from './World'
import vert from '../render/shaders/building.vert.glsl?raw'
import frag from '../render/shaders/building.frag.glsl?raw'
import depthVert from '../render/shaders/building.depth.vert.glsl?raw'

const NEAR_LEVEL = 6
const FAR_LEVEL = 4
/** Buildings may hang over the edge of their tile; coordinates cover this much extra on each side. */
const BLEED = { near: 0.3, far: 0.125 }

interface Tile {
  key: number
  box: Box3
  mesh: Mesh | null
  state: 'loading' | 'ready'
  used: number
  x: number
  y: number
  far: boolean
}

export class Buildings implements System {
  readonly name = 'buildings'
  private ctx!: Context
  private near!: TileIndex
  private far!: TileIndex
  private tiles = new Map<number, Tile>()
  private mask = new Uint8Array(64 * 64)
  private maskTexture = new DataTexture(this.mask, 64, 64, RedFormat, UnsignedByteType)
  private frustum = new Frustum()
  private pv = new Matrix4()
  private tick = 0
  private busy = 0
  range = 5200

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    this.range = 5200 * ctx.quality.detail
    const json = await (await fetch(ctx.loader.base + 'buildings/index.json')).json()
    this.near = new TileIndex(json.near)
    this.far = new TileIndex(json.far)
    this.maskTexture.minFilter = this.maskTexture.magFilter = NearestFilter
    this.maskTexture.needsUpdate = true
    for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) if (this.far.has(FAR_LEVEL, x, y)) this.request(FAR_LEVEL, x, y, true)
  }

  settled(): boolean {
    return this.busy === 0
  }

  private request(level: number, x: number, y: number, far: boolean): void {
    const key = tileKey(level, x, y)
    const s = tileSize(level)
    const e = ROOT_MIN + x * s
    const n = ROOT_MIN + y * s
    const box = new Box3()
    box.min.set(e, 0, -(n + s))
    box.max.set(e + s, 140, -n)
    const tile: Tile = { key, box, mesh: null, state: 'loading', used: this.tick, x, y, far }
    this.tiles.set(key, tile)
    this.busy++
    const { loader, pool, engine } = this.ctx
    loader.add(`buildings/${far ? 'far' : 'near'}/${x}_${y}.bin`, far ? 1.5 : 2 + this.distance(box) / 4000, async (r) => {
      const m = await pool.run<BuildingMesh>('buildings', await r.arrayBuffer(), {
        unit: (s * (1 + 2 * (far ? BLEED.far : BLEED.near))) / 65535,
        parapets: !far && this.ctx.quality.detail > 0.6,
      })
      tile.mesh = this.build(m, s, e, n, far)
      box.min.y = m.minZ - 1
      box.max.y = m.maxZ + 2
      tile.state = 'ready'
      this.busy--
      engine.scene.add(tile.mesh)
      if (!far) this.setMask(x, y, 255)
    })
  }

  private setMask(x: number, y: number, v: number): void {
    this.mask[y * 64 + x] = v
    this.maskTexture.needsUpdate = true
  }

  private build(m: BuildingMesh, s: number, e: number, n: number, far: boolean): Mesh {
    const g = new BufferGeometry()
    const pos = new BufferAttribute(m.position, 4)
    g.setAttribute('position', pos)
    g.setAttribute('aWorld', pos)
    g.setAttribute('aWall', new BufferAttribute(m.wall, 2))
    g.setAttribute('aInfo', new BufferAttribute(m.info, 4, true))
    g.setIndex(new BufferAttribute(m.position.length / 4 < 65536 ? new Uint16Array(m.index) : m.index, 1))
    const tex = new DataTexture(m.data, BUILDING_TEX_WIDTH, m.dataHeight, RGBAFormat, UnsignedByteType)
    tex.minFilter = tex.magFilter = NearestFilter
    tex.needsUpdate = true
    const first = Math.round((e - ROOT_MIN) / tileSize(NEAR_LEVEL))
    const cover = { value: new Vector3(far ? 1 : 0, first, Math.round((n - ROOT_MIN) / tileSize(NEAR_LEVEL))) }
    const material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      uniforms: {
        ...globals(...SURFACE, ...ORTHO, 'uBendCenter', 'uSeason'),
        tBld: { value: tex },
        uCover: cover,
        tNearMask: { value: this.maskTexture },
      },
      defines: this.ctx.quality.highShadows ? { HIGH_SHADOWS: 1 } : {},
      side: FrontSide,
    })
    const mesh = new Mesh(g, material)
    mesh.matrixAutoUpdate = false
    const bleed = s * (far ? BLEED.far : BLEED.near)
    const unit = (s + 2 * bleed) / 65535
    mesh.matrix.makeScale(unit, 0.02, unit)
    mesh.matrix.setPosition(e - bleed, -40, n - bleed)
    mesh.matrixWorldNeedsUpdate = true
    mesh.frustumCulled = false
    mesh.layers.enable(LAYER_REFLECT)
    mesh.renderOrder = far ? 60 : 50
    const depth = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: depthVert,
      fragmentShader: 'out vec4 o; void main() { o = vec4(1.0); }',
      uniforms: { uCover: cover, tNearMask: { value: this.maskTexture } },
      side: DoubleSide,
    })
    // The picture and the mirror choose tiles in beforePass; for the shadow maps the sphere around the tile decides, given in packed units.
    const lift = 0.02
    g.boundingSphere = new Sphere(new Vector3(32767, 90 / lift, 32767), (Math.hypot(0.7072 * (s + 2 * bleed), 90) + 30) / Math.max(unit, lift))
    const twin = castShadow(mesh, depth)
    twin.frustumCulled = true
    twin.renderOrder = 0
    return mesh
  }

  private distance(box: Box3): number {
    return box.distanceToPoint(this.ctx.engine.camera.position)
  }

  update(f: Frame): void {
    this.tick++
    const cam = f.camera.position
    const s = tileSize(NEAR_LEVEL)
    const cx = Math.floor((cam.x - ROOT_MIN) / s)
    const cy = Math.floor((-cam.z - ROOT_MIN) / s)
    const reach = Math.ceil(this.range / s)
    for (let y = cy - reach; y <= cy + reach; y++) {
      for (let x = cx - reach; x <= cx + reach; x++) {
        if (!this.near.has(NEAR_LEVEL, x, y)) continue
        const dx = Math.max(ROOT_MIN + x * s - cam.x, cam.x - ROOT_MIN - (x + 1) * s, 0)
        const dy = Math.max(ROOT_MIN + y * s + cam.z, -cam.z - ROOT_MIN - (y + 1) * s, 0)
        if (Math.hypot(dx, dy) > this.range) continue
        const t = this.tiles.get(tileKey(NEAR_LEVEL, x, y))
        if (t) t.used = this.tick
        else this.request(NEAR_LEVEL, x, y, false)
      }
    }
    for (const t of this.tiles.values()) {
      if (t.far || t.state !== 'ready' || t.used > this.tick - 240) continue
      if (this.distance(t.box) < this.range * 1.4) continue
      const m = t.mesh!
      m.removeFromParent()
      m.geometry.dispose()
      const mat = m.material as ShaderMaterial
      ;(mat.uniforms['tBld']!.value as DataTexture).dispose()
      mat.dispose()
      ;((m.children[0] as Mesh).material as ShaderMaterial).dispose()
      this.tiles.delete(t.key)
      this.setMask(t.x, t.y, 0)
    }
  }

  beforePass(camera: PerspectiveCamera, pass: 'main' | 'reflection'): void {
    this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    this.frustum.setFromProjectionMatrix(this.pv, camera.coordinateSystem, camera.reversedDepth)
    for (const t of this.tiles.values()) {
      if (!t.mesh) continue
      const visible = this.frustum.intersectsBox(t.box) && (pass === 'main' || this.distance(t.box) < 4500 || t.far)
      // The shadow twin is a child on its own layer, so hide by layer rather than by `visible`.
      if (visible) t.mesh.layers.enable(pass === 'main' ? 0 : LAYER_REFLECT)
      else t.mesh.layers.disable(pass === 'main' ? 0 : LAYER_REFLECT)
    }
  }
}
