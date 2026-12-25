/** Circles of light on the ground, seen through the lens: the more is used at a place, the larger its circle. */
import { AdditiveBlending, BufferAttribute, Color, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, ShaderMaterial, Vector3, type Vector4 } from 'three'
import type { ChannelId } from '../city/types'
import { belongs, globals } from './globals'
import frag from './shaders/pond.frag.glsl?raw'
import vert from './shaders/pond.vert.glsl?raw'

export class PondField {
  readonly mesh: Mesh
  private at: InstancedBufferAttribute
  private material: ShaderMaterial

  /** `places`: east, up, north of every middle. */
  constructor(channel: ChannelId, color: string, places: readonly (readonly [number, number, number])[]) {
    const g = new InstancedBufferGeometry()
    g.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3))
    g.setIndex([0, 2, 1, 0, 3, 2])
    this.at = new InstancedBufferAttribute(Float32Array.from(places.flatMap(([e, u, n]) => [e, u, -n, 0])), 4)
    g.setAttribute('aPond', this.at)
    g.setAttribute(
      'aPhase',
      new InstancedBufferAttribute(
        Float32Array.from(places, (_, i) => (i * 0.618) % 1),
        1,
      ),
    )
    g.instanceCount = places.length
    const c = new Color(color)
    this.material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      uniforms: { ...globals('uBendCenter', 'uLens'), ...belongs(channel), uTone: { value: new Vector3(c.r, c.g, c.b).multiplyScalar(1.6) }, uNow: { value: 0 } },
      transparent: true,
      depthWrite: false,
      depthTest: false,
      blending: AdditiveBlending,
      premultipliedAlpha: true,
    })
    this.mesh = new Mesh(g, this.material)
    this.mesh.frustumCulled = false
    // Below the glowing lines, see Paths.ts
    this.mesh.renderOrder = 609
    this.mesh.visible = false
  }

  /** Radius of one circle, metres; small ones are left out. */
  set(i: number, radius: number): void {
    this.at.setW(i, radius)
    this.at.needsUpdate = true
  }

  /** `waves`: how many waves have run out so far, any running number. */
  update(waves: number): void {
    const u = this.material.uniforms
    u['uNow']!.value = waves
    this.mesh.visible = u['uBelong']!.value > 0 && (u['uLens']!.value as Vector4).w > 0.001
  }
}
