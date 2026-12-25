/**
 * The small things that come out in the warm half of the year: fireflies over the grass in the hour after sunset, moths
 * round the lamps, and by day dragonflies at the water's edge and monarch butterflies on their way.
 *
 * One draw call of two quads for each. The vertex shader places them on two grids round the viewer from the time alone and
 * leaves out all that are dark at the moment, which is nine in ten; here only their numbers and the nearest lamps are found.
 */
import { BufferAttribute, CustomBlending, DoubleSide, GLSL3, InstancedBufferGeometry, Mesh, OneFactor, OneMinusSrcAlphaFactor, ShaderMaterial, Vector3, Vector4, type Ray } from 'three'
import { DRAGONFLY, dragonflies, FIREFLY, fireflies, MONARCH, monarchs, monarchsHead, moths, MOTHS } from '../city/nature'
import { lerp, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { G, globals, ORTHO, SKY, type U } from '../render/globals'
import frag from '../render/shaders/firefly.frag.glsl?raw'
import vert from '../render/shaders/firefly.vert.glsl?raw'
import { LandWindow } from './landWindow'
import type { StreetLights } from './StreetLights'
import type { Context, Frame, Pick, System } from './World'

const BULBS = 8
/** Moths round one lamp, dragonflies and monarchs in the square that repeats. */
const MANY = [6, 30, 12] as const
/** Nobody sees a firefly from higher up than this, meters. */
const CEILING = 90
/** Light of a lamp towards the ground, kcd. */
const LAMP = 1.2
/** Sides of the squares in which dragonflies and monarchs repeat, meters: more than one can see them. */
const SQUARES = [46, 230] as const
/** Lawns and meadows where the pointer can ask for fireflies: middle and radius. */
const MEADOWS: readonly [e: number, n: number, r: number][] = [
  [6120, 260, 330],
  [70, 20, 75],
  [-267, -910, 330],
  [-277, -1087, 150],
  [544, 243, 60],
]

export class Fireflies implements System {
  readonly name = 'fireflies'
  private ctx!: Context
  private mesh!: Mesh<InstancedBufferGeometry, ShaderMaterial>
  private land = new LandWindow(4, 24)
  private much: U<Vector4> = { value: new Vector4() }
  /** Dragonflies, then monarchs: place and heading. */
  private flying: U<Vector4[]> = { value: Array.from({ length: MANY[1] + MANY[2] }, () => new Vector4()) }
  private head = 0
  private bulbs: U<Vector4[]> = { value: Array.from({ length: BULBS }, () => new Vector4()) }
  private asked = { ms: NaN, levers: '' }
  private lamps = { at: new Vector3(1e9, 0, 0), ms: NaN, lit: 0 }
  private side = 52

  load(ctx: Context): Promise<void> {
    this.ctx = ctx
    this.side = ctx.quality.tier === 'low' ? 32 : ctx.quality.tier === 'medium' ? 44 : 52
    const g = new InstancedBufferGeometry()
    const corners = [0, 1].flatMap((quad) => [-1, -1, quad, 1, -1, quad, 1, 1, quad, -1, 1, quad])
    g.setAttribute('position', new BufferAttribute(new Float32Array(corners), 3))
    g.setIndex([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7])
    const mesh = new Mesh(
      g,
      new ShaderMaterial({
        name: 'fireflies',
        glslVersion: GLSL3,
        vertexShader: vert,
        fragmentShader: frag,
        uniforms: {
          ...globals(...SKY, ...ORTHO, 'uBendCenter', 'uPixel', 'uFall', 'uKeyDir', 'uKeyColor', 'tGround', 'uGroundRect', 'tLight', 'uLightRect', 'uLightFarRect', 'uLampColor', 'uLampLevel', 'uWarmLevel'),
          tLand: { value: this.land.texture },
          uMuch: this.much,
          uMany: { value: new Vector4(...MANY, this.side) },
          uBulbs: this.bulbs,
          uFlyers: this.flying,
        },
        side: DoubleSide,
        transparent: true,
        depthWrite: false,
        blending: CustomBlending,
        blendSrc: OneFactor,
        blendDst: OneMinusSrcAlphaFactor,
      }),
    )
    mesh.frustumCulled = false
    mesh.visible = false
    mesh.renderOrder = 566
    ctx.engine.scene.add(mesh)
    this.mesh = mesh
    return Promise.resolve()
  }

  update(f: Frame): void {
    const { levers } = this.ctx.city
    const { mesh, much, asked } = this
    const { x, y, z } = f.camera.position
    const key = `${levers.weather}|${levers.windSpeed}`
    if (!(Math.abs(f.ms - asked.ms) < 2000) || key !== asked.levers || f.still) {
      this.asked = { ms: f.ms, levers: key }
      much.value.set(fireflies(f.ms, levers), moths(f.ms, levers), dragonflies(f.ms, levers), monarchs(f.ms, levers))
      this.head = monarchsHead(f.ms)
    }
    const m = much.value
    const any = Math.max(m.x, m.y, m.z, m.w) > 0.02
    mesh.visible = any && y - this.ground(x, -z) < CEILING
    if (!mesh.visible) return
    this.land.update(x, z, (e, n) => this.ground(e, n), f.still)
    if (m.y > 0.02) this.light(f)
    this.drift(f)
    mesh.geometry.instanceCount = MANY[0] * BULBS + MANY[1] + MANY[2] + (m.x > 0.02 ? this.side * this.side * 2 : 0)
  }

  private ground(e: number, n: number): number {
    return this.ctx.engine.ground?.(e, n) ?? 20
  }

  /** Where the day's flyers are. All of them repeat in squares across the city, and the viewer sees the nearest. */
  private drift(f: Frame): void {
    const t = (f.ms / 1000) % 86400
    const { x, z } = f.camera.position
    const { z: dragons, w: butterflies } = this.much.value
    const level = G.uWaterLevel.value + G.uFall.value
    const wrap = (p: number, c: number, side: number) => c + ((((p - c + side / 2) % side) + side) % side) - side / 2
    this.flying.value.forEach((v, i) => {
      const [a, b, c] = [hash01(i, 41), hash01(i, 42), hash01(i, 43)]
      if (i >= MANY[1]) {
        // Monarchs: each its own way at walking pace or a little faster
        if (i - MANY[1] + 0.5 > MANY[2] * butterflies) return v.set(0, 0, 0, 0)
        const heading = this.head + (a - 0.5) * 0.7
        const pace = 2.6 + 1.6 * b
        const px = wrap(b * 1610 + Math.sin(heading) * pace * t + 1.4 * Math.sin(t * 0.61 + b * 40), x, SQUARES[1])
        const pz = wrap(c * 1610 - Math.cos(heading) * pace * t + 1.4 * Math.sin(t * 0.53 + c * 40), z, SQUARES[1])
        return v.set(px, Math.max(this.ground(px, -pz), level) + 1.3 + 8 * a * c + 0.55 * Math.sin(t * 0.7 + c * 40), pz, heading)
      }
      // Dragonflies: they hang in the air over the water's edge and dart from one spot to the next
      const hx = wrap(a * SQUARES[0], x, SQUARES[0])
      const hz = wrap(b * SQUARES[0], z, SQUARES[0])
      const y = this.ground(hx, -hz)
      if (hash01(i, 44) > dragons * 0.8 || y < level - 1.2 || y > level + 6) return v.set(0, 0, 0, 0)
      const turn = t / (1.5 + 1.6 * c) + a * 9
      const slot = Math.floor(turn)
      const go = smoothstep(0, 0.17, turn - slot)
      const [x0, z0] = [hash01(slot, i, 45) - 0.5, hash01(slot, i, 46) - 0.5]
      const [x1, z1] = [hash01(slot + 1, i, 45) - 0.5, hash01(slot + 1, i, 46) - 0.5]
      const px = hx + 3.2 * lerp(x0, x1, go)
      const pz = hz + 3.2 * lerp(z0, z1, go)
      const high = 0.35 + 1.2 * lerp(hash01(slot, i, 47), hash01(slot + 1, i, 47), go) + 0.02 * Math.sin(t * 5 + a * 40)
      return v.set(px, Math.max(this.ground(px, -pz), level) + high, pz, Math.atan2(x1 - x0, z0 - z1) || 1)
    })
  }

  /** Finds the lamps that are near enough to see what flies round them. */
  private light(f: Frame): void {
    const { lamps, bulbs } = this
    const { position: p } = f.camera
    if (lamps.at.distanceToSquared(p) < 9 && Math.abs(f.ms - lamps.ms) < 5000 && lamps.lit === G.uLampOn.value && !f.still) return
    lamps.at.copy(p)
    lamps.ms = f.ms
    lamps.lit = G.uLampOn.value
    const field = this.ctx.world?.get<StreetLights>('streetlights')?.field
    const near: { i: number; d: number }[] = []
    if (field && lamps.lit > 0) {
      const { heads, luck } = field.all
      for (const { start, count, box } of field.cells) {
        if (box.distanceToPoint(p) > 38) continue
        for (let i = start; i < start + count; i++) {
          const d = (heads[i * 3]! - p.x) ** 2 + (heads[i * 3 + 1]! - p.y) ** 2 + (heads[i * 3 + 2]! - p.z) ** 2
          if (d < 1444 && luck[i]! > 0.03) near.push({ i, d })
        }
      }
      near.sort((a, b) => a.d - b.d)
      bulbs.value.forEach((v, k) => {
        const l = near[k]
        if (l) v.set(heads[l.i * 3]!, heads[l.i * 3 + 1]!, heads[l.i * 3 + 2]!, LAMP * lamps.lit)
        else v.w = 0
      })
    } else for (const v of bulbs.value) v.w = 0
  }

  pick(ray: Ray, pixel: number): Pick | null {
    const m = this.much.value
    if (!this.mesh.visible) return null
    if (m.y > 0.1) {
      for (const b of this.bulbs.value) {
        const at = new Vector3(b.x, b.y, b.z)
        const distance = at.distanceTo(ray.origin)
        if (b.w > 0 && distance < 25 && ray.distanceToPoint(at) < 0.7) return { ...MOTHS, basis: 'simulated', at, distance: distance - 1 }
      }
    }
    for (const [i, v] of this.flying.value.entries()) {
      if (!v.w) continue
      const at = new Vector3(v.x, v.y, v.z)
      const distance = at.distanceTo(ray.origin)
      if (distance < (i < MANY[1] ? 20 : 60) && ray.distanceToPoint(at) < 0.1 + 10 * pixel * distance) return { ...(i < MANY[1] ? DRAGONFLY : MONARCH), basis: 'simulated', at, distance }
    }
    if (m.x < 0.25) return null
    // Where the ray meets the grass
    const at = new Vector3()
    for (let d = 3; d < 42; d += 0.5 + d * 0.04) {
      ray.at(d, at)
      const above = at.y - this.ground(at.x, -at.z)
      if (above > 0.3) continue
      return MEADOWS.some(([e, n, r]) => Math.hypot(at.x - e, -at.z - n) < r) ? { ...FIREFLY, basis: 'simulated', at, distance: d - 0.5 } : null
    }
    return null
  }
}
