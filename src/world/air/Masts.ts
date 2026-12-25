/** Radio and television masts of the region as thin lattices with their guy ropes, all in one call. Their place and height
 * are published by the FAA; whether a mast stands free or on ropes, and how wide it is, follows from its height. */
import { BufferAttribute, CustomBlending, DoubleSide, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, OneFactor, OneMinusSrcAlphaFactor, ShaderMaterial } from 'three'
import { hash01 } from '../../core/random'
import { globals, SKY } from '../../render/globals'
import type { Around } from './around'
import vert from '../../render/shaders/mast.vert.glsl?raw'
import frag from '../../render/shaders/mast.frag.glsl?raw'

const PAINTED = 0
const BARE = 1
const ROPE = 2

export function mastMesh(a: Around): Mesh {
  const from: number[] = []
  const to: number[] = []
  const kind: number[] = []
  const strip = (x0: number, y0: number, z0: number, w0: number, x1: number, y1: number, z1: number, w1: number, k: number, up: number) => {
    from.push(x0, y0, z0, w0)
    to.push(x1, y1, z1, w1)
    kind.push(k, up)
  }
  a.masts.forEach(([e, n, ground, tall, code, what], i) => {
    if (what !== 'mast') return
    const luck = hash01(i, 11)
    const z = -n
    // Masts lit by white flashes need no paint.
    const paint = code === 'R' ? PAINTED : BARE
    const roped = tall > 95 || (tall > 60 && luck > 0.55)
    if (!roped) {
      strip(e, ground, z, tall * 0.055, e, ground + tall * 0.82, z, 0.7, paint, 0)
      strip(e, ground + tall * 0.82, z, 0.7, e, ground + tall, z, 0.25, paint, tall * 0.82)
      return
    }
    const half = tall > 250 ? 1.5 : tall > 150 ? 0.9 : 0.55
    strip(e, ground, z, half, e, ground + tall * 0.94, z, half, paint, 0)
    strip(e, ground + tall * 0.94, z, half * 0.35, e, ground + tall, z, half * 0.2, paint, tall * 0.94)
    const tiers = Math.max(2, Math.round(tall / 62))
    for (let k = 1; k <= tiers; k++) {
      const h = (tall * 0.93 * k) / tiers
      const reach = tall * (k > tiers / 2 ? 0.72 : 0.42)
      for (let j = 0; j < 3; j++) {
        const dir = (luck + j / 3) * Math.PI * 2
        strip(e + Math.sin(dir) * reach, ground, z + Math.cos(dir) * reach, 0.03, e, ground + h, z, 0.03, ROPE, 0)
      }
    }
  })
  const g = new InstancedBufferGeometry()
  g.setAttribute('position', new BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0]), 3))
  g.setIndex([0, 1, 2, 0, 2, 3])
  g.setAttribute('aFrom', new InstancedBufferAttribute(Float32Array.from(from), 4))
  g.setAttribute('aTo', new InstancedBufferAttribute(Float32Array.from(to), 4))
  g.setAttribute('aKind', new InstancedBufferAttribute(Float32Array.from(kind), 2))
  g.instanceCount = kind.length / 2
  const mesh = new Mesh(
    g,
    new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      uniforms: globals(...SKY, 'uBendCenter', 'uPixel', 'uClipY', 'uKeyDir', 'uKeyColor', 'uCloudShadow'),
      transparent: true,
      depthWrite: false,
      side: DoubleSide,
      blending: CustomBlending,
      blendSrc: OneFactor,
      blendDst: OneMinusSrcAlphaFactor,
      premultipliedAlpha: true,
    }),
  )
  mesh.name = 'masts'
  mesh.frustumCulled = false
  mesh.renderOrder = 595
  return mesh
}
