/** Flames, the glow of a furnace behind its louvres and clouds of dust, all in one call. */
import { BufferAttribute, CustomBlending, DoubleSide, DynamicDrawUsage, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, OneFactor, OneMinusSrcAlphaFactor, ShaderMaterial } from 'three'
import { belongs, globals, SKY } from '../../render/globals'
import { LAYER_REFLECT } from '../../render/Shadows'
import vert from '../../render/shaders/fire.vert.glsl?raw'
import frag from '../../render/shaders/fire.frag.glsl?raw'

export const FLAME = 0
export const OPENING = 1
export const CLOUD = 2
export const FUME = 3

export interface Fire {
  kind: typeof FLAME | typeof OPENING | typeof CLOUD | typeof FUME
  x: number
  y: number
  z: number
  height: number
  width: number
  /** Metres to the east and to the south for each metre of height. */
  lean?: readonly [number, number]
  /** Luminance in kcd/m2, or how thick a cloud is, 0 to 1. */
  strength: number
  seed: number
  /** For an opening and the fume above it: 0 glowing steel, 1 the arc. For a cloud: 0 grain, 1 stone. */
  colour?: number
  /** For an opening: the way it faces, radians clockwise from north. */
  heading?: number
}

export class Fires {
  readonly mesh: Mesh
  private g = new InstancedBufferGeometry()
  private rows: InstancedBufferAttribute[]
  private n = 0

  constructor(readonly capacity: number) {
    this.g.setAttribute('position', new BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0]), 3))
    this.g.setIndex([0, 1, 2, 0, 2, 3])
    this.rows = ['aAt', 'aSize', 'aLook'].map((name) => {
      const a = new InstancedBufferAttribute(new Float32Array(capacity * 4), 4)
      a.setUsage(DynamicDrawUsage)
      this.g.setAttribute(name, a)
      return a
    })
    this.g.instanceCount = 0
    this.mesh = new Mesh(
      this.g,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: vert,
        fragmentShader: frag,
        uniforms: { ...globals(...SKY, 'uBendCenter', 'uPixel', 'uClipY', 'uKeyDir', 'uKeyColor', 'uCloudShadow', 'uLampOn'), ...belongs() },
        transparent: true,
        depthWrite: false,
        side: DoubleSide,
        blending: CustomBlending,
        blendSrc: OneFactor,
        blendDst: OneMinusSrcAlphaFactor,
        premultipliedAlpha: true,
      }),
    )
    this.mesh.name = 'fires'
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 598
    this.mesh.layers.enable(LAYER_REFLECT)
  }

  begin(): void {
    this.n = 0
  }

  add(f: Fire): void {
    if (this.n >= this.capacity) return
    const i = this.n++
    this.rows[0]!.setXYZW(i, f.x, f.y, f.z, f.kind)
    this.rows[1]!.setXYZW(i, f.height, f.width, f.lean?.[0] ?? 0, f.lean?.[1] ?? 0)
    this.rows[2]!.setXYZW(i, f.strength, f.seed, f.colour ?? 0, f.heading ?? 0)
  }

  end(): void {
    this.g.instanceCount = this.n
    this.mesh.visible = this.n > 0
    for (const a of this.rows) a.needsUpdate = true
  }
}
