/** The streets as lines of light, for a clock that runs too fast to follow anybody, and while a moment is being worked out. */
import { BufferGeometry, DataTexture, DoubleSide, Mesh, NearestFilter, RGBAIntegerFormat, Sphere, UnsignedIntType, Vector2, Vector3, type ShaderMaterial } from 'three'
import type { Levers } from '../../city/levers'
import { bridgeFlow, inwardShare, rate, weatherOnRoads } from '../../city/road'
import { LAYER_REFLECT } from '../../render/Shadows'
import { TIDES, type Ribbons as Lines } from '../../workers/traffic.ribbons'
import type { Scene } from './Core'
import { lampMaterial } from './Lamps'
import light from '../../render/shaders/traffic.light.glsl?raw'
import vert from '../../render/shaders/traffic.ribbon.vert.glsl?raw'
import frag from '../../render/shaders/traffic.ribbon.frag.glsl?raw'

const BRIDGES = [
  ['i40', 'east'],
  ['i40', 'west'],
  ['i55', 'east'],
  ['i55', 'west'],
] as const

export class Ribbons {
  readonly mesh: Mesh<BufferGeometry, ShaderMaterial>
  /** How much of the light downtown and outside the lines give, 0 to 1. The vehicles give the rest. */
  readonly level = new Vector2(0, 0)
  private readonly tide = TIDES.map(() => new Vector2())
  private readonly dark = new Vector2()
  private readonly now = new Vector2()

  constructor(private readonly lines: Lines) {
    const t = new DataTexture(lines.points as Uint32Array<ArrayBuffer>, 1024, lines.points.length / 4096, RGBAIntegerFormat, UnsignedIntType)
    t.internalFormat = 'RGBA32UI'
    t.minFilter = t.magFilter = NearestFilter
    t.needsUpdate = true
    const g = new BufferGeometry()
    g.setDrawRange(0, Math.max(0, lines.count - 1) * 6)
    g.boundingSphere = new Sphere(new Vector3(), 1e6)
    this.mesh = new Mesh(g, lampMaterial(light + vert, { tLines: { value: t }, uTide: { value: this.tide }, uLevel: { value: this.level }, uDark: { value: this.dark }, uNow: { value: this.now } }, {}, frag))
    this.mesh.name = 'streets as lines of light'
    this.mesh.material.side = DoubleSide // the mirror of the river sees them the other way round
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 600.4
    this.mesh.layers.enable(LAYER_REFLECT)
    this.mesh.visible = false
  }

  draw(s: Scene, levers: Readonly<Levers>): void {
    const { mesh, level, tide, lines } = this
    mesh.visible = (level.x > 0 || level.y > 0) && (s.gloom || s.sun < 4)
    if (!mesh.visible) return
    const ms = s.t * 1000
    const thin = weatherOnRoads(levers.weather).volume * (1 - 0.35 * levers.outage)
    for (const [k, kind] of (['street', 'motorway'] as const).entries()) tide[k]!.set(rate(kind, ms) * thin, 2 * inwardShare(kind, ms) - 1)
    for (const [k, [bridge, toward]] of BRIDGES.entries()) tide[k + 2]!.set(bridgeFlow(bridge, toward, ms, levers).all / Math.max(1, lines.day[k]!), 0)
    this.dark.set(s.sun, s.gloom ? 1 : 0)
    // Within a picture everybody covers so many seconds
    this.now.set((s.t / 3600) % 24, Math.max(s.open, 2))
  }
}
