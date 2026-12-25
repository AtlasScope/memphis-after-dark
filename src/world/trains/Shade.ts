/** The dark under cars and close beside them, for all cars near the camera in one call. The shaders say how it is reckoned. */
import {
  AddEquation,
  BufferAttribute,
  CustomBlending,
  DynamicDrawUsage,
  GLSL3,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  OneFactor,
  OneMinusSrcAlphaFactor,
  ShaderMaterial,
} from 'three'
import type { ChannelId } from '../../city/types'
import { belongs, globals, SURFACE } from '../../render/globals'
import vert from '../../render/shaders/stock.shade.vert.glsl?raw'
import frag from '../../render/shaders/stock.shade.frag.glsl?raw'
import type { Pose } from './ride'

/** Metres from the camera over which it fades out: a car is only a few pixels wide there. */
const FADE = [800, 1200] as const

export interface Shape {
  /** Half the length and half the width of the car, heights of its floor and of its roof above the ground. */
  half: number
  wide: number
  low: number
  high: number
  /** Metres from its middle to the middle of each truck. */
  trucks: number
}

export class Shade {
  readonly mesh: Mesh<InstancedBufferGeometry, ShaderMaterial>
  private readonly place: InstancedBufferAttribute
  private readonly size: InstancedBufferAttribute
  private readonly more: InstancedBufferAttribute
  private n = 0

  constructor(channel: ChannelId, readonly capacity = 256) {
    const g = new InstancedBufferGeometry()
    g.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3))
    g.setIndex([0, 1, 2, 0, 2, 3])
    const list = (n: number, name: string): InstancedBufferAttribute => {
      const a = new InstancedBufferAttribute(new Float32Array(capacity * n), n)
      a.setUsage(DynamicDrawUsage)
      g.setAttribute(name, a)
      return a
    }
    this.place = list(4, 'aPlace')
    this.size = list(4, 'aSize')
    this.more = list(3, 'aMore')
    g.instanceCount = 0
    const material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      uniforms: { ...globals(...SURFACE, 'uBendCenter'), ...belongs(channel) },
      transparent: true,
      depthWrite: false,
      blending: CustomBlending,
      blendEquation: AddEquation,
      blendSrc: OneFactor,
      blendDst: OneMinusSrcAlphaFactor,
      blendSrcAlpha: OneFactor,
      blendDstAlpha: OneMinusSrcAlphaFactor,
    })
    this.mesh = new Mesh(g, material)
    this.mesh.name = 'shade of cars'
    this.mesh.frustumCulled = false
    this.mesh.visible = false
    // Right after that of the vehicles, see src/world/traffic/Lamps.ts.
    this.mesh.renderOrder = 307
  }

  begin(): void {
    this.n = 0
  }

  /** `p` is the car on its rails, `bed` how far below them the ground lies, `away` its distance from the camera. */
  add(p: Pose, s: Shape, bed: number, strength: number, away: number): void {
    const much = strength * (1 - Math.min(1, Math.max(0, (away - FADE[0]) / (FADE[1] - FADE[0]))))
    if (much <= 0.01 || this.n >= this.capacity) return
    const k = this.n++
    this.place.setXYZW(k, p.x, p.y - bed + 0.012, p.z, p.heading)
    this.size.setXYZW(k, s.half, s.wide, s.low, much)
    this.more.setXYZ(k, s.high, Math.tan(p.pitch), s.trucks)
  }

  end(): void {
    this.mesh.visible = this.n > 0
    this.mesh.geometry.instanceCount = this.n
    for (const a of [this.place, this.size, this.more]) {
      a.clearUpdateRanges()
      a.addUpdateRange(0, this.n * a.itemSize)
      if (this.n) a.needsUpdate = true
    }
  }
}
