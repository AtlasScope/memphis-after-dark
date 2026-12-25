/** Grass, meadow, weeds at the water and fallen leaves within sixty metres of the viewer, in one draw call. */
import { DoubleSide, GLSL3, InstancedBufferGeometry, Mesh, NoBlending, ShaderMaterial, Vector4 } from 'three'
import type { IUniform, Scene } from 'three'
import { globals, ORTHO, SURFACE } from '../render/globals'
import type { Tier } from '../render/quality'
import type { LandWindow } from './landWindow'
import { quads } from './treeDrawing'
import vert from '../render/shaders/grass.vert.glsl?raw'
import frag from '../render/shaders/grass.frag.glsl?raw'

/** Plants along one side of the fine, the middle and the wide grid; the last number leaves out the leaves. */
const RINGS: Record<Tier, [number, number, number, number]> = { low: [36, 36, 48, 1], medium: [60, 70, 80, 0], high: [92, 110, 114, 0], ultra: [124, 140, 128, 0] }
/** Above this height over the ground nothing of it can be seen. */
export const CEILING = 38

export class Undergrowth {
  private mesh: Mesh

  constructor(scene: Scene, tier: Tier, cards: Record<string, IUniform>, land: LandWindow, high: boolean) {
    const g = new InstancedBufferGeometry()
    g.setIndex(quads(1))
    const rings = RINGS[tier]
    g.instanceCount = rings[0] ** 2 + rings[1] ** 2 + rings[2] ** 2
    const material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      uniforms: {
        ...globals(...SURFACE, ...ORTHO, 'uBendCenter', 'uSeason', 'uWind', 'uFall', 'tShore', 'uShore', 'tDetail', 'tGround', 'uGroundRect'),
        tCard: cards['tCard']!,
        tCardAux: cards['tCardAux']!,
        tLand: { value: land.texture },
        uRings: { value: new Vector4(...rings) },
      },
      defines: high ? { HIGH_SHADOWS: 1 } : {},
      side: DoubleSide,
      blending: NoBlending,
    })
    material.alphaToCoverage = true
    this.mesh = new Mesh(g, material)
    this.mesh.frustumCulled = false
    this.mesh.matrixAutoUpdate = false
    this.mesh.renderOrder = 320 // after the ground, which hides most of it
    this.mesh.visible = false
    scene.add(this.mesh)
  }

  /** `above`: height of the viewer over the ground. */
  show(above: number): void {
    this.mesh.visible = above < CEILING
  }
}
