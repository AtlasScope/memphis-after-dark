import { BufferAttribute, BufferGeometry, GLSL3, Mesh, NoBlending, OrthographicCamera, Scene, ShaderMaterial, WebGLRenderer, WebGLRenderTarget } from 'three'
import type { IUniform } from 'three'
import './glsl'
import vert from './shaders/fullscreen.vert.glsl?raw'

const geometry = new BufferGeometry()
geometry.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3))
geometry.setAttribute('uv', new BufferAttribute(new Float32Array([0, 0, 2, 0, 0, 2]), 2))
const camera = new OrthographicCamera(-1, 1, 1, -1, 0, 1)

/** One full-screen shader pass. */
export class FullscreenPass {
  readonly material: ShaderMaterial
  private scene = new Scene()

  constructor(fragmentShader: string, uniforms: Record<string, IUniform>, defines: Record<string, string | number> = {}, blending = NoBlending, vertexShader = vert) {
    this.material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader,
      fragmentShader,
      uniforms,
      defines,
      depthTest: false,
      depthWrite: false,
      blending,
      toneMapped: false,
    })
    const mesh = new Mesh(geometry, this.material)
    mesh.frustumCulled = false
    this.scene.add(mesh)
  }

  render(renderer: WebGLRenderer, target: WebGLRenderTarget | null, layer = 0): void {
    renderer.setRenderTarget(target, layer)
    renderer.render(this.scene, camera)
  }
}
