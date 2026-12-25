/** A mesh without vertices of its own that draws the entries of a list, sixteen neighbours in one entry. */
import {
  DataTexture,
  InstancedBufferGeometry,
  Mesh,
  NearestFilter,
  RedIntegerFormat,
  Sphere,
  UnsignedIntType,
  Vector3,
  type ShaderMaterial,
} from 'three'

/** Things in one entry, the same as in traffic.wide.glsl and traffic.park.glsl. */
export const GROUP = 16

export class Listed {
  readonly mesh: Mesh<InstancedBufferGeometry, ShaderMaterial>
  private readonly list: Uint32Array<ArrayBuffer>
  private readonly texture: DataTexture
  private n = 0

  /** `vertices` for each thing; `material` gets the uniform with the list. */
  constructor(capacity: number, vertices: number, material: (list: { value: DataTexture }) => ShaderMaterial) {
    this.list = new Uint32Array(capacity)
    this.texture = new DataTexture(this.list, 256, capacity / 256, RedIntegerFormat, UnsignedIntType)
    this.texture.internalFormat = 'R32UI'
    this.texture.minFilter = this.texture.magFilter = NearestFilter
    this.texture.needsUpdate = true
    const g = new InstancedBufferGeometry()
    g.setDrawRange(0, vertices)
    g.instanceCount = 0
    g.boundingSphere = new Sphere(new Vector3(), 1e6)
    this.mesh = new Mesh(g, material({ value: this.texture }))
    this.mesh.frustumCulled = false
  }

  begin(): void {
    this.n = 0
  }

  /** Things number lo to hi - 1. */
  push(lo: number, hi: number): void {
    for (let k = lo; k < hi && this.n < this.list.length; k += GROUP) this.list[this.n++] = (k | ((Math.min(GROUP, hi - k) - 1) << 24)) >>> 0
  }

  end(): void {
    this.mesh.geometry.instanceCount = this.n * GROUP
    if (this.n) this.texture.needsUpdate = true
  }
}
