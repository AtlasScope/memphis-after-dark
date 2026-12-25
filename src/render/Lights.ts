/** Visible light sources: street lamps, headlights, navigation lights, beacons, signals. */
import { AdditiveBlending, BufferAttribute, DynamicDrawUsage, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, ShaderMaterial, StaticDrawUsage } from 'three'
import { belongs, globals, SKY } from './globals'
import type { ChannelId } from '../city/types'
import { LAYER_REFLECT } from './Shadows'
import vert from './shaders/light.vert.glsl?raw'
import frag from './shaders/light.frag.glsl?raw'

export const ALWAYS = 0
export const WITH_LAMPS = 1
export const WITH_POWER = 2

export interface LightSpec {
  x: number
  y: number
  z: number
  /** Radius of the luminous part, metres. */
  size?: number
  /** Linear colour, normalised so that intensity carries the brightness. */
  color: readonly [number, number, number]
  /** Peak luminous intensity in candela. */
  candela: number
  /** Beam axis; leave out for a light that shines every way. */
  dir?: readonly [number, number, number]
  /** Cosine of the beam half angle. */
  cone?: number
  /** Share of the peak still visible from outside the beam. */
  spill?: number
  period?: number
  duty?: number
  phase?: number
  power?: number
}

const shared = new Map<ChannelId | '', ShaderMaterial>()
function material(channel?: ChannelId): ShaderMaterial {
  const known = shared.get(channel ?? '')
  if (known) return known
  const m = new ShaderMaterial({
    glslVersion: GLSL3,
    vertexShader: vert,
    fragmentShader: frag,
    uniforms: { ...globals(...SKY, 'uBendCenter', 'uPixel', 'uLampOn', 'uWindowLevel', 'uClipY'), ...belongs(channel) },
    transparent: true,
    depthWrite: false,
    blending: AdditiveBlending,
    premultipliedAlpha: true,
  })
  shared.set(channel ?? '', m)
  return m
}

/**
 * A set of lights drawn in one call. Fill it once for things that stay put, or every frame for things
 * that move: `begin()`, `add(...)` for each light, `end()`.
 */
export class LightField {
  readonly mesh: Mesh
  private geometry = new InstancedBufferGeometry()
  private place: InstancedBufferAttribute
  private glow: InstancedBufferAttribute
  private beam: InstancedBufferAttribute
  private blink: InstancedBufferAttribute
  private n = 0

  constructor(
    readonly capacity: number,
    moving = true,
    reflect = true,
    channel?: ChannelId,
  ) {
    const g = this.geometry
    g.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3))
    g.setIndex([0, 1, 2, 0, 2, 3])
    const make = (name: string) => {
      const a = new InstancedBufferAttribute(new Float32Array(capacity * 4), 4)
      a.setUsage(moving ? DynamicDrawUsage : StaticDrawUsage)
      g.setAttribute(name, a)
      return a
    }
    this.place = make('aPlace')
    this.glow = make('aGlow')
    this.beam = make('aBeam')
    this.blink = make('aBlink')
    g.instanceCount = 0
    this.mesh = new Mesh(g, material(channel))
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 600
    if (reflect) this.mesh.layers.enable(LAYER_REFLECT)
  }

  get count(): number {
    return this.n
  }

  begin(): void {
    this.n = 0
  }

  add(s: LightSpec): void {
    if (this.n >= this.capacity) return
    const i = this.n++ * 4
    const p = this.place.array
    p[i] = s.x
    p[i + 1] = s.y
    p[i + 2] = s.z
    p[i + 3] = s.size ?? 0.12
    const k = s.candela / 1000
    const c = this.glow.array
    c[i] = s.color[0] * k
    c[i + 1] = s.color[1] * k
    c[i + 2] = s.color[2] * k
    c[i + 3] = s.spill ?? 0.02
    const b = this.beam.array
    b[i] = s.dir?.[0] ?? 0
    b[i + 1] = s.dir?.[1] ?? 1
    b[i + 2] = s.dir?.[2] ?? 0
    b[i + 3] = s.dir ? (s.cone ?? 0.5) : -2
    const f = this.blink.array
    f[i] = s.period ?? 0
    f[i + 1] = s.duty ?? 0.5
    f[i + 2] = s.phase ?? 0
    f[i + 3] = s.power ?? ALWAYS
  }

  end(): void {
    this.geometry.instanceCount = this.n
    this.mesh.visible = this.n > 0
    for (const a of [this.place, this.glow, this.beam, this.blink]) {
      a.clearUpdateRanges()
      a.addUpdateRange(0, this.n * 4)
      a.needsUpdate = true
    }
  }

  dispose(): void {
    this.mesh.removeFromParent()
    this.geometry.dispose()
  }
}

/** Common light colours, linear sRGB with unit luminance. */
export const TINT = {
  led: [0.98, 1.0, 1.07] as const,
  ledWarm: [1.25, 0.98, 0.58] as const,
  sodium: [1.95, 0.82, 0.12] as const,
  halogen: [1.2, 0.99, 0.66] as const,
  xenon: [0.93, 1.0, 1.2] as const,
  red: [4.2, 0.13, 0.05] as const,
  green: [0.05, 1.32, 0.38] as const,
  amber: [2.2, 0.72, 0.03] as const,
  white: [1, 1, 1] as const,
}
