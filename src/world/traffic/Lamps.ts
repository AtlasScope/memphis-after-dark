/** Lamps of the vehicles as points of light, and what vehicles do to the road under and ahead of them. */
import {
  AdditiveBlending,
  AddEquation,
  CustomBlending,
  DataTexture,
  GLSL3,
  InstancedBufferGeometry,
  Mesh,
  NearestFilter,
  OneFactor,
  OneMinusSrcAlphaFactor,
  RedIntegerFormat,
  ShaderMaterial,
  Sphere,
  UnsignedIntType,
  Vector3,
  Vector4,
} from 'three'
import { belongs, globals, SKY } from '../../render/globals'
import { LAYER_REFLECT } from '../../render/Shadows'
import type { Bodies } from './Bodies'
import light from '../../render/shaders/traffic.light.glsl?raw'
import vert from '../../render/shaders/traffic.lamp.vert.glsl?raw'
import frag from '../../render/shaders/traffic.lamp.frag.glsl?raw'
import floorVert from '../../render/shaders/traffic.floor.vert.glsl?raw'
import floorFrag from '../../render/shaders/traffic.floor.frag.glsl?raw'

/** Quads for one vehicle: see the shaders. */
const QUADS = 6
const STRIPS = 5

const blank = (vertices: number): InstancedBufferGeometry => {
  const g = new InstancedBufferGeometry()
  g.setDrawRange(0, vertices)
  g.instanceCount = 0
  g.boundingSphere = new Sphere(new Vector3(), 1e6)
  return g
}

/** Everything the sprites of lamps have in common, for those of the core and those of the wide city. */
export function lampMaterial(vertexShader: string, own: ShaderMaterial['uniforms'], defines: Record<string, number> = {}, fragmentShader = frag): ShaderMaterial {
  return new ShaderMaterial({
    glslVersion: GLSL3,
    vertexShader,
    fragmentShader,
    defines,
    uniforms: { ...globals(...SKY, 'uBendCenter', 'uPixel', 'uClipY', 'uWet'), ...belongs('road'), ...own },
    transparent: true,
    depthWrite: false,
    blending: AdditiveBlending,
    premultipliedAlpha: true,
  })
}

export class Lamps {
  readonly mesh: Mesh<InstancedBufferGeometry, ShaderMaterial>
  readonly trim = new Vector4(1, 260, 0, 0)

  constructor(private readonly bodies: Bodies) {
    this.mesh = new Mesh(blank(QUADS * 6), lampMaterial(light + vert, { tCars: { value: bodies.texture }, tKinds: { value: bodies.kinds }, uTrim: { value: this.trim } }))
    this.mesh.name = 'vehicle lamps'
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 601
    this.mesh.layers.enable(LAYER_REFLECT)
  }

  /** `streaks` when a picture covers so much time that lamps are lines. */
  update(streaks: boolean): void {
    this.mesh.geometry.instanceCount = this.bodies.n
    this.trim.z = streaks ? 1 : 0
  }
}

/** Shadows of contact and pools of light, for the vehicles near by. */
export class Floor {
  readonly mesh: Mesh<InstancedBufferGeometry, ShaderMaterial>
  private readonly list: Uint32Array<ArrayBuffer>
  private readonly texture: DataTexture
  private n = 0

  constructor(bodies: Bodies, capacity: number, reach: number) {
    this.list = new Uint32Array(capacity)
    this.texture = new DataTexture(this.list, 256, capacity / 256, RedIntegerFormat, UnsignedIntType)
    this.texture.internalFormat = 'R32UI'
    this.texture.minFilter = this.texture.magFilter = NearestFilter
    this.texture.needsUpdate = true
    const material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: floorVert,
      fragmentShader: floorFrag,
      uniforms: {
        ...globals(...SKY, 'uBendCenter', 'uPixel', 'uClipY', 'uWet', 'uSnow'),
        ...belongs('road'),
        tList: { value: this.texture },
        tCars: { value: bodies.texture },
        tStill: { value: bodies.parkedTexture },
        tKinds: { value: bodies.kinds },
        uReach: { value: reach },
      },
      transparent: true,
      depthWrite: false,
      blending: CustomBlending,
      blendEquation: AddEquation,
      blendSrc: OneFactor,
      blendDst: OneMinusSrcAlphaFactor,
      blendSrcAlpha: OneFactor,
      blendDstAlpha: OneMinusSrcAlphaFactor,
    })
    this.mesh = new Mesh(blank(STRIPS * 6), material)
    this.mesh.name = 'vehicles on the road'
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 306
  }

  begin(): void {
    this.n = 0
  }

  push(slot: number): void {
    if (this.n < this.list.length) this.list[this.n++] = slot
  }

  end(): void {
    this.mesh.geometry.instanceCount = this.n
    if (this.n) this.texture.needsUpdate = true
  }
}
