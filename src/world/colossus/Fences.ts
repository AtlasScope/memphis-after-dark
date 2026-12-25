/** The fences around the sites: one transparent strip mesh, see fence.frag.glsl. */
import { BufferAttribute, BufferGeometry, CustomBlending, DoubleSide, GLSL3, Mesh, OneFactor, OneMinusSrcAlphaFactor, ShaderMaterial } from 'three'
import { belongs, globals, SURFACE, type U } from '../../render/globals'
import type { Context } from '../World'
import type { Manifest, SiteEntry } from './manifest'
import vert from '../../render/shaders/fence.vert.glsl?raw'
import frag from '../../render/shaders/fence.frag.glsl?raw'

export class Fences {
  readonly mesh: Mesh
  /** Phase of each number in `stand`. */
  readonly phases: string[]
  readonly stand: U<Float32Array>

  constructor(m: Pick<Manifest, 'fences'> & { sites: Pick<SiteEntry, 'name' | 'origin'>[] }, ctx: Context) {
    this.phases = [...new Set(m.fences.map((f) => f.phase))]
    this.stand = { value: new Float32Array(this.phases.length).fill(1) }
    const pos: number[] = []
    const run: number[] = []
    const stand: number[] = []
    const index: number[] = []
    for (const f of m.fences) {
      const [e, n] = m.sites.find((s) => s.name === f.site)!.origin
      const phase = this.phases.indexOf(f.phase)
      let along = 0
      for (let i = 0; i < f.at.length; i += 3) {
        const x = e + f.at[i]! / 20
        const y = f.at[i + 1]! / 100
        const z = -(n + f.at[i + 2]! / 20)
        if (i) along += Math.hypot(f.at[i]! - f.at[i - 3]!, f.at[i + 2]! - f.at[i - 1]!) / 20
        const k = pos.length / 3
        pos.push(x, y - 0.1, z, x, y + f.height, z)
        run.push(along, -0.1, along, f.height)
        stand.push(f.height, phase, f.height, phase)
        if (i) index.push(k - 2, k, k - 1, k - 1, k, k + 1)
      }
    }
    const g = new BufferGeometry()
    g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 3))
    g.setAttribute('aRun', new BufferAttribute(new Float32Array(run), 2))
    g.setAttribute('aStand', new BufferAttribute(new Float32Array(stand), 2))
    g.setIndex(index)
    const material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      defines: { PHASES: this.phases.length },
      uniforms: { ...globals(...SURFACE, 'uBendCenter'), ...belongs('power'), uStand: this.stand },
      side: DoubleSide,
      transparent: true,
      depthWrite: false,
      premultipliedAlpha: true,
      blending: CustomBlending,
      blendSrc: OneFactor,
      blendDst: OneMinusSrcAlphaFactor,
    })
    this.mesh = new Mesh(g, material)
    this.mesh.name = 'colossus.fences'
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 555
    ctx.engine.scene.add(this.mesh)
  }
}
