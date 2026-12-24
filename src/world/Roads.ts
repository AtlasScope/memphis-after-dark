/**
 * Streets, walks, car parks and everything painted on them.
 *
 * Two sets of tiles: detailed ones (kerbs, crowns, joints, every mark) close to the camera and flat
 * strips for the middle distance, which melt into the aerial picture. A dither hands over from one
 * to the other at the distance up to which all detailed tiles have arrived.
 */
import { Box3, BufferAttribute, BufferGeometry, CustomBlending, DataTexture, FrontSide, Frustum, GLSL3, Matrix4, Mesh, OneFactor, OneMinusSrcAlphaFactor, PerspectiveCamera, RedFormat, ShaderMaterial, SrcAlphaFactor, Texture, UnsignedByteType, Vector4, ZeroFactor } from 'three'
import { belongs, globals, ORTHO, SURFACE } from '../render/globals'
import { damp } from '../core/math'
import { MESH_H, type StreetMesh } from '../workers/roads.decode'
import { ROOT_MIN, TileIndex, tileKey, tileSize } from './quadtree'
import type { Context, Frame, System } from './World'
import vert from '../render/shaders/road.vert.glsl?raw'
import frag from '../render/shaders/road.frag.glsl?raw'

const NEAR_LEVEL = 7
const WIDE_LEVEL = 5

interface Tile {
  key: number
  near: boolean
  level: number
  x: number
  y: number
  box: Box3
  mesh: Mesh | null
  ready: boolean
  used: number
}

interface Reply extends StreetMesh {
  east: number
  north: number
  base: number
  step: number
}

export class Roads implements System {
  readonly name = 'roads'
  private ctx!: Context
  private detailed: TileIndex | null = null
  private wide: TileIndex | null = null
  private tiles = new Map<number, Tile>()
  private busy = 0
  private tick = 0
  private frustum = new Frustum()
  private pv = new Matrix4()
  private fade = new Vector4(0, 1, 1500, 2600)
  private marks: { value: Texture } = { value: new DataTexture(new Uint8Array([0]), 1, 1, RedFormat, UnsignedByteType) }
  private near!: ShaderMaterial
  private far!: ShaderMaterial
  /** How far the detailed tiles reach, metres. */
  private reach = 560

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const d = ctx.quality.detail
    this.reach = d < 0.6 ? 260 : d < 0.9 ? 400 : 560
    this.fade.set(0, 1, d < 0.6 ? 900 : 1500, d < 0.6 ? 1500 : 2600)
    const read = async (path: string): Promise<TileIndex | null> => {
      try {
        return new TileIndex(await (await fetch(ctx.loader.base + path)).json())
      } catch {
        return null // this set has not been built
      }
    }
    ;[this.detailed, this.wide] = await Promise.all([read('roads/near/index.json'), read('roads/wide/index.json')])
    this.near = this.material(0)
    this.far = this.material(1)
  }

  private material(far: 0 | 1): ShaderMaterial {
    return new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      uniforms: {
        ...globals(...SURFACE, ...ORTHO, 'uBendCenter', 'uSeason', 'tDetail', 'tGround', 'uGroundRect'),
        ...belongs('road'),
        uFade: { value: this.fade },
        uFar: { value: far },
        uLift: { value: far ? -0.03 : 0 },
        tMarks: this.marks,
      },
      defines: this.ctx.quality.highShadows ? { HIGH_SHADOWS: 1 } : {},
      side: FrontSide,
      // Blending inside the opaque pass: paint covers the asphalt drawn just before it by the same call.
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

  private request(near: boolean, x: number, y: number): void {
    const level = near ? NEAR_LEVEL : WIDE_LEVEL
    const s = tileSize(level)
    const e = ROOT_MIN + x * s
    const n = ROOT_MIN + y * s
    const box = new Box3()
    box.min.set(e - 20, 0, -(n + s) - 20)
    box.max.set(e + s + 20, 90, -n + 20)
    const tile: Tile = { key: tileKey(level, x, y), near, level, x, y, box, mesh: null, ready: false, used: this.tick }
    this.tiles.set(tile.key, tile)
    this.busy++
    const { loader, pool, engine } = this.ctx
    const own = near && this.detailed?.has(NEAR_LEVEL, x, y)
    // Beyond downtown the close view is built from the part of the wide tile that lies around the camera.
    const url = own ? `roads/near/${x}_${y}.bin` : `roads/wide/${near ? x >> 2 : x}_${near ? y >> 2 : y}.bin`
    loader.add(url, (near ? 1.2 : 2.5) + box.distanceToPoint(engine.camera.position) / 3000, async (r) => {
      const part = near && !own ? [e, n, e + s, n + s] : undefined
      const m = await pool.run<Reply>('roads', await r.arrayBuffer(), { near, part })
      this.busy--
      if (this.tiles.get(tile.key) !== tile) return
      tile.ready = true
      if (!m.index.length) return
      box.min.set(m.east + m.min[0] - 1, m.base + m.min[1] - 1, -(m.north + m.max[2]) - 1)
      box.max.set(m.east + m.max[0] + 1, m.base + m.max[1] + 1, -(m.north + m.min[2]) + 1)
      tile.mesh = this.build(m, near)
      engine.scene.add(tile.mesh)
    })
  }

  private build(m: Reply, near: boolean): Mesh {
    const g = new BufferGeometry()
    const corner = new BufferAttribute(m.position, 4)
    g.setAttribute('position', corner)
    g.setAttribute('aCorner', corner)
    g.setAttribute('aDir', new BufferAttribute(m.dir, 4, true))
    g.setAttribute('aUv', new BufferAttribute(m.uv, 2))
    g.setAttribute('aTone', new BufferAttribute(m.tone, 4, true))
    g.setIndex(new BufferAttribute(m.position.length / 4 < 65536 ? new Uint16Array(m.index) : m.index, 1))
    const mesh = new Mesh(g, near ? this.near : this.far)
    mesh.matrixAutoUpdate = false
    mesh.matrix.makeScale(m.step, MESH_H, m.step)
    mesh.matrix.setPosition(m.east, m.base, m.north)
    mesh.matrixWorldNeedsUpdate = true
    mesh.frustumCulled = false
    // Detailed tiles go before the terrain and hide it; the flat ones are blended over it.
    mesh.renderOrder = near ? 80 : 305
    mesh.layers.disable(0)
    return mesh
  }

  private drop(t: Tile): void {
    t.mesh?.removeFromParent()
    t.mesh?.geometry.dispose()
    this.tiles.delete(t.key)
  }

  update(f: Frame): void {
    this.tick++
    if (!this.near) return
    const cam = f.camera.position
    // The detailed set ends where the first tile is missing.
    let complete = this.reach
    const visit = (near: boolean, range: number): void => {
      const level = near ? NEAR_LEVEL : WIDE_LEVEL
      const s = tileSize(level)
      const cx = Math.floor((cam.x - ROOT_MIN) / s)
      const cy = Math.floor((-cam.z - ROOT_MIN) / s)
      const k = Math.ceil(range / s)
      for (let y = cy - k; y <= cy + k; y++) {
        for (let x = cx - k; x <= cx + k; x++) {
          const there = near ? this.detailed?.has(level, x, y) || this.wide?.has(WIDE_LEVEL, x >> 2, y >> 2) : this.wide?.has(level, x, y)
          if (!there) continue
          const dx = Math.max(ROOT_MIN + x * s - cam.x, cam.x - ROOT_MIN - (x + 1) * s, 0)
          const dy = Math.max(ROOT_MIN + y * s + cam.z, -cam.z - ROOT_MIN - (y + 1) * s, 0)
          const flat = Math.hypot(dx, dy)
          if (Math.hypot(flat, Math.max(0, cam.y - 60)) > range) continue
          const t = this.tiles.get(tileKey(level, x, y))
          if (t) t.used = this.tick
          else this.request(near, x, y)
          if (near && !t?.ready) complete = Math.min(complete, Math.hypot(flat, cam.y - 60) - 5)
        }
      }
    }
    visit(true, this.reach)
    visit(false, this.fade.w)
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
      const d = t.box.distanceToPoint(p)
      const farthest = Math.hypot(Math.max(Math.abs(t.box.min.x - p.x), Math.abs(t.box.max.x - p.x)), Math.max(Math.abs(t.box.min.z - p.z), Math.abs(t.box.max.z - p.z)), Math.max(Math.abs(t.box.min.y - p.y), Math.abs(t.box.max.y - p.y)))
      const visible = (t.near ? d < this.fade.y : d < this.fade.w && farthest > this.fade.x) && this.frustum.intersectsBox(t.box)
      if (visible) t.mesh.layers.enable(0)
      else t.mesh.layers.disable(0)
    }
  }
}
