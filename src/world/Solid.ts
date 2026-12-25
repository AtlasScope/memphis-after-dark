/** Meshes from bundles: one-off models placed with a matrix, and instanced fleets. */
import {
  BufferAttribute,
  BufferGeometry,
  DataTexture,
  DoubleSide,
  DynamicDrawUsage,
  FloatType,
  FrontSide,
  GLSL3,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  OrthographicCamera,
  RGBAFormat,
  ShaderMaterial,
  Sphere,
  Vector3,
  Vector4,
} from 'three'
import { belongs, G, globals, SURFACE, type U } from '../render/globals'
import type { ChannelId } from '../city/types'
import { castShadow, LAYER_REFLECT } from '../render/Shadows'
import { CELLS, partsAbove, type MeshData } from '../workers/meshes.decode'
import type { Context } from './World'
import vert from '../render/shaders/solid.vert.glsl?raw'
import frag from '../render/shaders/solid.frag.glsl?raw'
import depthVert from '../render/shaders/solid.depth.vert.glsl?raw'

const DEPTH_FRAG = 'out vec4 o; void main() { o = vec4(1.0); }'

export interface SolidOptions {
  shadow?: boolean
  reflect?: boolean
  doubleSided?: boolean
  /** Ground height under a one-off model, for street light falloff. */
  ground?: number
  /** 1 to 0 where fine detail dissolves with distance. */
  fade?: U<number>
  /** Colour (linear) and level for glowing parts that follow a light programme. */
  show?: U<Vector4>
  /** The channel this belongs to, for the lens. */
  channel?: ChannelId
}

/** Fetches a bundle and returns its meshes by name. */
export async function loadBundle(ctx: Context, url: string, priority = 1): Promise<Map<string, MeshData>> {
  return new Promise((ok) => {
    ctx.loader.add(url, priority, async (r) => {
      const list = await ctx.pool.run<MeshData[]>('meshes', await r.arrayBuffer())
      ok(new Map(list.map((m) => [m.name, m])))
    })
  })
}

function fill(g: BufferGeometry, d: MeshData): void {
  const pos = new BufferAttribute(d.position, 4)
  g.setAttribute('position', pos)
  g.setAttribute('aPos', pos)
  g.setAttribute('aNrm', new BufferAttribute(d.normal, 4, true))
  g.setAttribute('aCol', new BufferAttribute(d.color, 4, true))
  g.setAttribute('aGlow', new BufferAttribute(d.glow, 4))
  g.setAttribute('aUv', new BufferAttribute(d.uv, 2))
  g.setIndex(new BufferAttribute(d.index, 1))
  // Positions are quantised, so the sphere is given; the margin covers the curve of the earth far away.
  g.boundingSphere = new Sphere(new Vector3(d.sphere[0], d.sphere[1], d.sphere[2]), d.sphere[3] * 1.05 + 10)
}

function materials(d: MeshData, ctx: Context, o: SolidOptions, instanced: boolean): { main: ShaderMaterial; depth: ShaderMaterial } {
  const quant = { value: new Vector4(...d.origin, d.scale) }
  const defines: Record<string, number> = {}
  if (ctx.quality.highShadows) defines['HIGH_SHADOWS'] = 1
  if (instanced) defines['INSTANCED'] = 1
  const uniforms: Record<string, { value: unknown }> = {
    ...globals(...SURFACE, 'uBendCenter', 'uLampOn', 'uSeason'),
    uQuant: quant,
    uCell: { value: 0 },
    uGround: { value: o.ground ?? 0 },
    ...belongs(o.channel),
    uShow: o.show ?? { value: new Vector4(1, 1, 1, 1) },
  }
  if (d.glazing.length > 0) {
    defines['GLAZED'] = 1
    const t = new DataTexture(d.glazing, 6, d.glazing.length / 24, RGBAFormat, FloatType)
    t.needsUpdate = true
    uniforms['tGlazing'] = { value: t }
  }
  if (o.fade) {
    defines['FADED'] = 1
    uniforms['uFade'] = o.fade
  }
  const side = o.doubleSided ? DoubleSide : FrontSide
  return {
    main: new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      defines,
      side,
      uniforms,
    }),
    depth: new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: depthVert,
      fragmentShader: DEPTH_FRAG,
      defines: instanced ? { INSTANCED: 1 } : {},
      uniforms: { uQuant: quant, uCell: { value: 0 } },
      side: DoubleSide,
    }),
  }
}

const place = new Vector3()

/**
 * Leaves out the parts that are smaller than a pixel of the picture, of the mirror on the river or of the shadow map, and
 * gathers corners that such a pixel cannot tell apart.
 */
function dropTiny(mesh: Mesh, d: MeshData): void {
  const { steps, far } = d
  if (!steps) return
  const [x, y, z, radius] = d.sphere
  const material = mesh.material as ShaderMaterial
  mesh.onBeforeRender = (renderer, _scene, camera) => {
    let tiny: number
    let cell: number
    if (camera instanceof OrthographicCamera) cell = tiny = (camera.top - camera.bottom) / renderer.getRenderTarget()!.height
    else {
      tiny = Math.max(0, place.set(x, y, z).applyMatrix4(mesh.matrixWorld).distanceTo(camera.position) - radius) * G.uPixel.value
      // A corner moves by half a cell at most, which must not be seen.
      cell = tiny * 0.75
    }
    let k = -1
    if (far) while (k + 1 < CELLS.length && CELLS[k + 1]! <= cell) k++
    if (k < 0) mesh.geometry.setDrawRange(0, partsAbove(steps, tiny))
    else mesh.geometry.setDrawRange(far!.starts[k]!, far!.starts[k + 1]! - far!.starts[k]!)
    material.uniforms['uCell']!.value = k < 0 ? 0 : far!.unit << k
    material.uniformsNeedUpdate = true
  }
}

/** A single model. Place it with `position` and `rotation` like any Three.js object. */
export function solidMesh(d: MeshData, ctx: Context, o: SolidOptions = {}): Mesh {
  const g = new BufferGeometry()
  fill(g, d)
  if (d.far) g.setIndex(new BufferAttribute(d.far.index, 1))
  const m = materials(d, ctx, o, false)
  const mesh = new Mesh(g, m.main)
  mesh.name = d.name
  mesh.renderOrder = 20
  if (o.reflect ?? true) mesh.layers.enable(LAYER_REFLECT)
  dropTiny(mesh, d)
  // What dissolves with distance is far too small for the widest shadow map.
  if (o.shadow ?? true) dropTiny(castShadow(mesh, m.depth, !o.fade), d)
  return mesh
}

export interface Pose {
  x: number
  y: number
  z: number
  /** Radians clockwise from north. */
  heading: number
  pitch?: number
  roll?: number
  scale?: number
  /** Linear paint colour. */
  tint?: readonly [number, number, number]
  seed?: number
  /** Bit 0 lamps on, 1 braking, 2 left indicator, 3 right indicator. */
  state?: number
}

/** Many copies of one model in one draw call: `begin()`, `add(pose)`..., `end()` every frame. */
export class SolidInstances {
  readonly mesh: Mesh
  private g = new InstancedBufferGeometry()
  private place: InstancedBufferAttribute
  private pose: InstancedBufferAttribute
  private tint: InstancedBufferAttribute
  private n = 0

  constructor(
    data: MeshData,
    readonly capacity: number,
    ctx: Context,
    o: SolidOptions = {},
  ) {
    fill(this.g, data)
    const make = (name: string) => {
      const a = new InstancedBufferAttribute(new Float32Array(capacity * 4), 4)
      a.setUsage(DynamicDrawUsage)
      this.g.setAttribute(name, a)
      return a
    }
    this.place = make('iPlace')
    this.pose = make('iPose')
    this.tint = make('iTint')
    this.g.instanceCount = 0
    const m = materials(data, ctx, o, true)
    this.mesh = new Mesh(this.g, m.main)
    this.mesh.name = data.name
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 25
    if (o.reflect ?? false) this.mesh.layers.enable(LAYER_REFLECT)
    if (o.shadow ?? true) castShadow(this.mesh, m.depth, false).frustumCulled = false
  }

  get count(): number {
    return this.n
  }

  begin(): void {
    this.n = 0
  }

  add(p: Pose): void {
    if (this.n >= this.capacity) return
    const i = this.n++ * 4
    this.place.array[i] = p.x
    this.place.array[i + 1] = p.y
    this.place.array[i + 2] = p.z
    this.place.array[i + 3] = p.heading
    this.pose.array[i] = p.pitch ?? 0
    this.pose.array[i + 1] = p.roll ?? 0
    this.pose.array[i + 2] = p.scale ?? 1
    this.pose.array[i + 3] = p.state ?? 0
    this.tint.array[i] = p.tint?.[0] ?? 0.5
    this.tint.array[i + 1] = p.tint?.[1] ?? 0.5
    this.tint.array[i + 2] = p.tint?.[2] ?? 0.5
    this.tint.array[i + 3] = p.seed ?? 0
  }

  end(): void {
    this.g.instanceCount = this.n
    this.mesh.visible = this.n > 0
    for (const a of [this.place, this.pose, this.tint]) {
      a.clearUpdateRanges()
      a.addUpdateRange(0, this.n * 4)
      a.needsUpdate = true
    }
  }
}
