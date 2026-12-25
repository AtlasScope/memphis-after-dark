/**
 * What the river parks need beyond fixed models: their ground seen from eye height, the dock of Beale Street Landing that
 * rides on the river, and the parts that hang in the wind. Data: pipeline/ground_detail/build.py and pipeline/models/parks.
 */
import { BufferAttribute, BufferGeometry, FrontSide, GLSL3, Mesh, ShaderMaterial, Sphere, Vector2, Vector3, Vector4 } from 'three'
import { G, globals, ORTHO, SURFACE } from '../render/globals'
import type { MeshData } from '../workers/meshes.decode'
import type { River } from './River'
import { type Deck, Decks } from './decks'
import { readJson } from './loader'
import { loadBundle, SolidInstances, solidMesh } from './Solid'
import type { Context, Frame, System } from './World'
import vert from '../render/shaders/park.vert.glsl?raw'
import frag from '../render/shaders/park.frag.glsl?raw'

/** One place in models/parks.moving.json: metres east, up and north, and where it faces in radians clockwise from north. */
interface Hung {
  at: [number, number, number]
  heading: number
  /** Mesh in the bundle. */
  mesh: string
  /** Seconds of one swing to and fro, or of one turn. */
  period: number
  /** Largest angle of a swing in a fresh breeze, radians; without it the part turns round and round. */
  swing?: number
}

interface MovingFile {
  /** `y` counts from the water, `at` and `heading` are fixed. */
  floating: { mesh: string; at: [number, number]; heading: number }[]
  hung: Hung[]
  decks: Deck[]
}

/** The parks reach from Union Avenue to the old bridges; their middle, metres east and north. */
const MIDDLE = new Vector3(-250, 0, 900)
const TURN = Math.PI * 2

export class Riverside implements System {
  readonly name = 'riverside'
  private ctx!: Context
  private reach = new Vector2(400, 600)
  private asked = 0
  private waiting = 0
  private ground: { mesh: Mesh; center: Vector3; radius: number }[] = []
  private floating: { mesh: Mesh; east: number; north: number }[] = []
  private hung: { set: SolidInstances; list: Hung[] }[] = []
  private decks: Decks | null = null

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const d = ctx.quality.detail
    this.reach.set(d < 0.6 ? 200 : 460, d < 0.6 ? 270 : 640)
  }

  settled(): boolean {
    return this.waiting === 0
  }

  /**
   * The highest floor at a place that is not above `most`, or -Infinity where there is none: the lawn roof of Beale Street
   * Landing, its ramp and dock, the Flyway, bridges and stairs. For feet, `most` is a step above where they stand.
   */
  deckAt(east: number, north: number, most: number): number {
    return this.decks?.at(east, north, most, () => this.ctx.world?.get<River>('river')?.levelAt(east, north) ?? G.uWaterLevel.value) ?? -Infinity
  }

  private async fetchGround(): Promise<void> {
    this.waiting++
    const data = await loadBundle(this.ctx, 'models/parks.ground.bin', 2)
    const material = (d: MeshData): ShaderMaterial =>
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: vert,
        fragmentShader: frag,
        uniforms: {
          ...globals(...SURFACE, ...ORTHO, 'uBendCenter', 'uLampOn', 'uSeason', 'tDetail', 'tGround', 'uGroundRect'),
          uQuant: { value: new Vector4(...d.origin, d.scale) },
          uReach: { value: this.reach },
        },
        defines: this.ctx.quality.highShadows ? { HIGH_SHADOWS: 1 } : {},
        side: FrontSide,
      })
    for (const d of data.values()) {
      const g = new BufferGeometry()
      const at = new BufferAttribute(d.position, 4)
      g.setAttribute('position', at)
      g.setAttribute('aPos', at)
      g.setAttribute('aNrm', new BufferAttribute(d.normal, 4, true))
      g.setAttribute('aCol', new BufferAttribute(d.color, 4, true))
      g.setAttribute('aGlow', new BufferAttribute(d.glow, 4))
      g.setAttribute('aUv', new BufferAttribute(d.uv, 2))
      g.setIndex(new BufferAttribute(d.index, 1))
      const [x, y, z, radius] = d.sphere
      g.boundingSphere = new Sphere(new Vector3(x, y, z), radius + 5)
      const mesh = new Mesh(g, material(d))
      mesh.name = `park ground ${d.name}`
      // Drawn before the terrain, which lies a hand's breadth lower and is hidden where there is paving.
      mesh.renderOrder = 81
      mesh.visible = false
      this.ctx.engine.scene.add(mesh)
      this.ground.push({ mesh, center: new Vector3(x, y, z), radius })
    }
    this.waiting--
  }

  private async fetchMoving(): Promise<void> {
    this.waiting++
    const file = await readJson<MovingFile>(this.ctx.loader.base + 'models/parks.moving.json')
    const data = await loadBundle(this.ctx, 'models/parks.moving.bin', 2)
    this.decks = new Decks(file.decks)
    for (const f of file.floating) {
      const d = data.get(f.mesh)
      if (!d) continue
      const mesh = solidMesh(d, this.ctx)
      mesh.position.set(f.at[0], 0, -f.at[1])
      mesh.rotation.y = -f.heading
      this.ctx.engine.scene.add(mesh)
      this.floating.push({ mesh, east: f.at[0], north: f.at[1] })
    }
    for (const name of new Set(file.hung.map((h) => h.mesh))) {
      const d = data.get(name)
      const list = file.hung.filter((h) => h.mesh === name)
      if (!d) continue
      const set = new SolidInstances(d, list.length, this.ctx)
      this.ctx.engine.scene.add(set.mesh)
      this.hung.push({ set, list })
    }
    this.waiting--
  }

  update(f: Frame): void {
    const eye = f.camera.position
    const away = Math.max(0, Math.abs(eye.z - MIDDLE.z) - 1300)
    const d = Math.hypot(eye.x - MIDDLE.x, away, eye.y)
    if (this.asked < 1 && d < 2600) {
      this.asked = 1
      void this.fetchMoving()
    }
    if (this.asked < 2 && d < 1500) {
      this.asked = 2
      void this.fetchGround()
    }
    for (const g of this.ground) g.mesh.visible = eye.distanceTo(g.center) - g.radius < this.reach.y
    const river = this.ctx.world?.get<River>('river')
    for (const p of this.floating) p.mesh.position.y = river ? river.levelAt(p.east, p.north) : G.uWaterLevel.value + G.uFall.value
    if (!this.hung.length || d > 900) {
      for (const h of this.hung) h.set.mesh.visible = false
      return
    }
    const wind = G.uWind.value.length()
    const s = f.ms / 1000
    for (const { set, list } of this.hung) {
      set.begin()
      list.forEach((h, i) => {
        const phase = ((s / h.period + i * 0.37) % 1) * TURN
        const [x, y, north] = h.at
        if (h.swing === undefined) set.add({ x, y, z: -north, heading: h.heading, roll: phase })
        else set.add({ x, y, z: -north, heading: h.heading, pitch: Math.sin(phase) * h.swing * Math.min(1, wind / 7) })
      })
      set.end()
    }
  }
}
