/** Lines of light that show how a channel moves while it is seen through the lens. */
import { AdditiveBlending, BufferAttribute, Color, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, ShaderMaterial, Vector2, Vector3, Vector4 } from 'three'
import { belongs, globals } from './globals'
import type { ChannelId } from '../city/types'
import vert from './shaders/path.vert.glsl?raw'
import frag from './shaders/path.frag.glsl?raw'

export interface PathSpec {
  /** East, up, north, and a fourth number: metres along the path, or for timed paths seconds on the caller's clock. */
  points: ArrayLike<number>
  /** 0..1, how important: brightness and width. */
  weight?: number
  phase?: number
}

export interface PathOptions {
  channel: ChannelId
  /** sRGB hex. */
  color: string
  /** Half width in pixels. */
  width?: number
  /** Timed paths draw the trail behind whatever passed; otherwise pulses run along the line. */
  timed?: boolean
  /** Trail length in seconds, or distance between pulses in metres. */
  span?: number
  /** Pulse speed, metres per second. */
  speed?: number
  /** Brightness of the line between pulses, 0..1. */
  steady?: number
  /** Hide behind terrain and buildings. */
  occluded?: boolean
  /** The pieces of a line overlap at every joint, which shines twice as bright; with this both fade there and the line is even. */
  even?: boolean
}

export class PathField {
  readonly mesh: Mesh
  private geometry = new InstancedBufferGeometry()
  private material: ShaderMaterial

  constructor(o: PathOptions) {
    this.geometry.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3))
    this.geometry.setIndex([0, 1, 2, 0, 2, 3])
    this.geometry.instanceCount = 0
    const c = new Color(o.color)
    this.material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      uniforms: {
        ...globals('uBendCenter', 'uPixel', 'uTime', 'uCam', 'uLens'),
        ...belongs(o.channel),
        uTone: { value: new Vector3(c.r, c.g, c.b).multiplyScalar(1.6) },
        uWidth: { value: o.width ?? 2.2 },
        uView: { value: new Vector2(1280, 720) },
        uFlow: { value: new Vector4(o.timed ? 1 : 0, o.span ?? (o.timed ? 240 : 900), o.speed ?? 25, o.steady ?? 0.12) },
        uNow: { value: 0 },
        uEven: { value: o.even ? 1 : 0 },
      },
      transparent: true,
      depthWrite: false,
      depthTest: o.occluded ?? false,
      blending: AdditiveBlending,
      premultipliedAlpha: true,
    })
    this.mesh = new Mesh(this.geometry, this.material)
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 610
    this.mesh.visible = false
  }

  set(paths: readonly PathSpec[]): void {
    let n = 0
    for (const p of paths) n += Math.max(0, p.points.length / 4 - 1)
    const start = new Float32Array(n * 4)
    const end = new Float32Array(n * 4)
    const style = new Float32Array(n * 2)
    let k = 0
    paths.forEach((p, i) => {
      const q = p.points
      for (let j = 0; j + 7 < q.length; j += 4, k++) {
        start.set([q[j]!, q[j + 1]!, -q[j + 2]!, q[j + 3]!], k * 4)
        end.set([q[j + 4]!, q[j + 5]!, -q[j + 6]!, q[j + 7]!], k * 4)
        style.set([p.weight ?? 1, p.phase ?? (i * 0.618) % 1], k * 2)
      }
    })
    this.geometry.setAttribute('aStart', new InstancedBufferAttribute(start, 4))
    this.geometry.setAttribute('aEnd', new InstancedBufferAttribute(end, 4))
    this.geometry.setAttribute('aStyle', new InstancedBufferAttribute(style, 2))
    this.geometry.instanceCount = n
  }

  /** `now`: seconds on the same clock as the points of timed paths; any running clock otherwise. */
  update(now: number, size: Vector2): void {
    const u = this.material.uniforms
    u['uNow']!.value = now
    ;(u['uView']!.value as Vector2).copy(size)
    this.mesh.visible = this.geometry.instanceCount > 0 && u['uBelong']!.value > 0 && (u['uLens']!.value as Vector4).w > 0.001
  }

  /** Attaches the mesh; returns itself so it can be kept. */
  addTo(scene: { add(o: Mesh): unknown }): this {
    scene.add(this.mesh)
    return this
  }
}
