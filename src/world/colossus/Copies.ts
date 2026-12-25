/** Things drawn many times in one call: one model of machine near the camera, and the fan wheels in them. */
import { BufferAttribute, DynamicDrawUsage, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, ShaderMaterial } from 'three'
import type { Material } from 'three'
import { belongs, globals, SURFACE, type U } from '../../render/globals'
import type { MeshData } from '../../workers/meshes.decode'
import type { Context } from '../World'
import { plantMaterials } from './plant'
import type { View } from './view'
import vert from '../../render/shaders/rotor.vert.glsl?raw'
import frag from '../../render/shaders/rotor.frag.glsl?raw'

/** Instance attributes of four numbers each, written anew whenever the choice of what to draw changes. */
class Batch {
  readonly mesh: Mesh
  protected n = 0
  private rows: InstancedBufferAttribute[]

  constructor(
    protected geometry: InstancedBufferGeometry,
    names: readonly string[],
    readonly capacity: number,
    material: Material,
  ) {
    this.rows = names.map((name) => {
      const a = new InstancedBufferAttribute(new Float32Array(capacity * 4), 4)
      a.setUsage(DynamicDrawUsage)
      geometry.setAttribute(name, a)
      return a
    })
    geometry.instanceCount = 0
    this.mesh = new Mesh(geometry, material)
    this.mesh.frustumCulled = false
    this.mesh.visible = false
  }

  get count(): number {
    return this.n
  }

  begin(): void {
    this.n = 0
  }

  protected put(row: number, a: number, b: number, c: number, d: number): void {
    const to = this.rows[row]!.array
    const i = this.n * 4
    to[i] = a
    to[i + 1] = b
    to[i + 2] = c
    to[i + 3] = d
  }

  /** Sends what was put to the graphics card. */
  end(): void {
    this.geometry.instanceCount = this.n
    this.mesh.visible = this.n > 0
    if (!this.n) return
    for (const a of this.rows) {
      a.clearUpdateRanges()
      a.addUpdateRange(0, this.n * 4)
      a.needsUpdate = true
    }
  }
}

export interface Machine {
  x: number
  y: number
  z: number
  /** Radians clockwise from north. */
  heading: number
  scale: number
  paint: readonly [number, number, number]
  /** 0 to 1, fixed for each machine. */
  seed: number
}

/** Numbers kept of each machine: place and heading; step, swing and scale; paint and seed. */
const KEPT = 11

/** One model of machine, vehicle or lamp post near the camera. The plain fleet throws the shadows. */
export class Copies extends Batch {
  /** Draws them into the shadow maps, for those that no fleet stands in for. */
  readonly cast: ShaderMaterial
  /** All that were added; the instances are those of them that are in sight. */
  private all: Float32Array
  private total = 0
  private shown: Int32Array
  /** Whether machines were added since they were last shown. */
  private fresh = false
  /** Metres from the foot of the machine to its furthest point. */
  private reach: number

  constructor(d: MeshData, capacity: number, ctx: Context) {
    const g = new InstancedBufferGeometry()
    const pos = new BufferAttribute(d.position, 4)
    g.setAttribute('position', pos)
    g.setAttribute('aPos', pos)
    g.setAttribute('aNrm', new BufferAttribute(d.normal, 4, true))
    g.setAttribute('aCol', new BufferAttribute(d.color, 4, true))
    g.setAttribute('aGlow', new BufferAttribute(d.glow, 4))
    g.setAttribute('aUv', new BufferAttribute(d.uv, 2))
    g.setIndex(new BufferAttribute(d.index, 1))
    const { main, cast } = plantMaterials(ctx, [...d.origin, d.scale], { instanced: true })
    super(g, ['iPlace', 'iPose', 'iTint'], capacity, main)
    this.cast = cast
    this.mesh.name = `colossus.${d.name}`
    this.mesh.renderOrder = 25
    this.all = new Float32Array(capacity * KEPT)
    this.shown = new Int32Array(capacity)
    this.reach = Math.hypot(d.sphere[0], d.sphere[1], d.sphere[2]) + d.sphere[3]
  }

  override begin(): void {
    this.total = 0
    this.fresh = true
  }

  /** `step` and `swing`: see src/render/chunks/plant_place.glsl. */
  add(m: Machine, step = 0, swing = 0): void {
    if (this.total >= this.capacity) return
    const { all } = this
    const i = this.total++ * KEPT
    all[i] = m.x
    all[i + 1] = m.y
    all[i + 2] = m.z
    all[i + 3] = m.heading
    all[i + 4] = step % (2 * Math.PI)
    all[i + 5] = swing
    all[i + 6] = m.scale
    all[i + 7] = m.paint[0]
    all[i + 8] = m.paint[1]
    all[i + 9] = m.paint[2]
    all[i + 10] = m.seed
  }

  /** Draws those of the machines added that `view` can see, or all. Called in every frame, so it writes only what has changed. */
  show(view?: View): void {
    const { all, shown } = this
    let n = 0
    let same = !this.fresh
    for (let k = 0; k < this.total; k++) {
      const i = k * KEPT
      if (view && !view.ball(all[i]!, all[i + 1]!, all[i + 2]!, this.reach * all[i + 6]!)) continue
      if (shown[n] !== k) same = false
      shown[n++] = k
    }
    if (same && n === this.n) return
    this.fresh = false
    this.n = 0
    for (let j = 0; j < n; j++) {
      const i = shown[j]! * KEPT
      this.put(0, all[i]!, all[i + 1]!, all[i + 2]!, all[i + 3]!)
      this.put(1, all[i + 4]!, all[i + 5]!, all[i + 6]!, 0)
      this.put(2, all[i + 7]!, all[i + 8]!, all[i + 9]!, all[i + 10]!)
      this.n++
    }
    this.end()
  }
}

/** Fan wheels. They turn with scene time and blur with their speed. */
export class Rotors extends Batch {
  constructor(capacity: number, ctx: Context, open: U<number>) {
    const g = new InstancedBufferGeometry()
    g.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3))
    g.setIndex([0, 2, 1, 0, 3, 2]) // seen from above
    const material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      defines: ctx.quality.highShadows ? { HIGH_SHADOWS: 1 } : {},
      uniforms: { ...globals(...SURFACE, 'uBendCenter'), ...belongs('power'), uOpen: open },
    })
    super(g, ['iFan', 'iSpin'], capacity, material)
    this.mesh.name = 'colossus.rotors'
    this.mesh.renderOrder = 26
  }

  /** `turns` per second; what is above the ground by `height` sees more of the sky. */
  add(x: number, y: number, z: number, radius: number, turns: number, blades: number, seed: number, height: number): void {
    if (this.n >= this.capacity) return
    this.put(0, x, y, z, radius)
    this.put(1, Math.round(turns * 64) / 64, blades, seed, height)
    this.n++
  }
}
