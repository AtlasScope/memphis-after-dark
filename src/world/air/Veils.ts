/** Beams of landing lamps in haze, blurred propellers, and the soft shade under what stands on the ramp. */
import {
  BufferAttribute,
  CustomBlending,
  DoubleSide,
  DynamicDrawUsage,
  FrontSide,
  GLSL3,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  OneFactor,
  OneMinusSrcAlphaFactor,
  ShaderMaterial,
  ZeroFactor,
} from 'three'
import { belongs, globals, SKY } from '../../render/globals'
import veilVert from '../../render/shaders/veil.vert.glsl?raw'
import veilFrag from '../../render/shaders/veil.frag.glsl?raw'
import shadeVert from '../../render/shaders/shade.vert.glsl?raw'
import shadeFrag from '../../render/shaders/shade.frag.glsl?raw'

/** Copies of one strip whose numbers are written anew every frame. */
class Strips {
  readonly mesh: Mesh
  protected n = 0
  private geometry = new InstancedBufferGeometry()
  protected columns: InstancedBufferAttribute[]

  constructor(
    readonly capacity: number,
    steps: number,
    names: readonly (readonly [string, number])[],
    material: ShaderMaterial,
  ) {
    const at: number[] = []
    const index: number[] = []
    for (let i = 0; i <= steps; i++) at.push(i / steps, -1, 0, i / steps, 1, 0)
    for (let i = 0; i < steps; i++) index.push(i * 2, i * 2 + 1, i * 2 + 3, i * 2, i * 2 + 3, i * 2 + 2)
    this.geometry.setAttribute('position', new BufferAttribute(new Float32Array(at), 3))
    this.geometry.setIndex(index)
    this.columns = names.map(([name, size]) => {
      const a = new InstancedBufferAttribute(new Float32Array(capacity * size), size)
      a.setUsage(DynamicDrawUsage)
      this.geometry.setAttribute(name, a)
      return a
    })
    this.mesh = new Mesh(this.geometry, material)
    this.mesh.frustumCulled = false
  }

  begin(): void {
    this.n = 0
  }

  end(): void {
    this.geometry.instanceCount = this.n
    this.mesh.visible = this.n > 0
    for (const a of this.columns) {
      a.clearUpdateRanges()
      a.addUpdateRange(0, this.n * a.itemSize)
      a.needsUpdate = true
    }
  }
}

export class Veils extends Strips {
  constructor(capacity: number) {
    super(
      capacity,
      14,
      [
        ['aFrom', 4],
        ['aTo', 4],
        ['aSpread', 1],
      ],
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: veilVert,
        fragmentShader: veilFrag,
        uniforms: { ...globals(...SKY, 'uBendCenter', 'uPixel', 'uClipY', 'uLampOn'), ...belongs('runway') },
        transparent: true,
        depthWrite: false,
        side: DoubleSide,
        blending: CustomBlending,
        blendSrc: OneFactor,
        blendDst: OneMinusSrcAlphaFactor,
        premultipliedAlpha: true,
      }),
    )
    this.mesh.name = 'aircraft beams'
    this.mesh.renderOrder = 598
  }

  /** `kcd`: thousands of candela on the axis; `spread`: tangent of the angle at which it has fallen to a third. */
  beam(x: number, y: number, z: number, dx: number, dy: number, dz: number, kcd: number, spread: number, reach: number): void {
    this.put(x, y, z, kcd, dx, dy, dz, reach, spread)
  }

  disc(x: number, y: number, z: number, dx: number, dy: number, dz: number, radius: number, turn: number): void {
    this.put(x, y, z, turn, dx, dy, dz, radius, -1)
  }

  /** Lamp light on a level strip of road from (x, z) along (dx, dz): thousands of candela per square metre that come off it. */
  strip(x: number, y: number, z: number, dx: number, dz: number, long: number, half: number, kcd: number): void {
    this.put(x, y, z, kcd, dx, 0, dz, long, -2 - half)
  }

  private put(x: number, y: number, z: number, k: number, dx: number, dy: number, dz: number, long: number, spread: number): void {
    if (this.n >= this.capacity) return
    const i = this.n++
    const [from, to, wide] = this.columns as [InstancedBufferAttribute, InstancedBufferAttribute, InstancedBufferAttribute]
    from.setXYZW(i, x, y, z, k)
    to.setXYZW(i, dx, dy, dz, long)
    wide.setX(i, spread)
  }
}

export class Shades extends Strips {
  constructor(capacity: number) {
    super(
      capacity,
      1,
      [
        ['aPlace', 4],
        ['aForm', 4],
        ['aTilt', 3],
      ],
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: shadeVert,
        fragmentShader: shadeFrag,
        uniforms: { ...globals(...SKY, 'uBendCenter', 'uClipY'), ...belongs('runway') },
        // Drawn among the opaque things, right after the pavement it darkens.
        depthWrite: false,
        side: FrontSide,
        blending: CustomBlending,
        blendSrc: ZeroFactor,
        blendDst: OneMinusSrcAlphaFactor,
        blendSrcAlpha: ZeroFactor,
        blendDstAlpha: OneFactor,
        polygonOffset: true,
        polygonOffsetFactor: -1,
        polygonOffsetUnits: -8,
      }),
    )
    this.mesh.name = 'shade on the ramp'
    this.mesh.renderOrder = 61
  }

  /** `east` and `south`: rise of the ground in those directions; `taper`: 0.5 makes the rear end three times as wide as the front. */
  add(x: number, y: number, z: number, heading: number, halfWidth: number, halfLength: number, soft: number, strength: number, east = 0, south = 0, taper = 0): void {
    if (this.n >= this.capacity || strength < 0.01) return
    const i = this.n++
    this.columns[0]!.setXYZW(i, x, y, z, heading)
    this.columns[1]!.setXYZW(i, halfWidth, halfLength, soft, strength)
    this.columns[2]!.setXYZ(i, east, south, taper)
  }
}
