/**
 * The airport as a place: pavement, markings and airfield lights. Loaded by the Air system when the camera comes near;
 * the halls and the terminal come with the landmarks, aircraft and ramp vehicles with the fleet.
 */
import { BufferAttribute, BufferGeometry, CustomBlending, FrontSide, GLSL3, Mesh, OneFactor, OneMinusSrcAlphaFactor, ShaderMaterial, Sphere, SrcAlphaFactor, Vector2, Vector3, Vector4, ZeroFactor, type PerspectiveCamera } from 'three'
import { smoothstep } from '../core/math'
import { belongs, globals, ORTHO, SURFACE } from '../render/globals'
import { LightField } from '../render/Lights'
import { heightOn, type AirfieldData } from '../workers/airfield.decode'
import { addSlopeLights, ARMS, fillField, inUse, type FieldState } from './air/field'
import type { Floods } from './air/lamps'
import type { NightInfo } from './air/nights'
import type { Context, Frame } from './World'
import vert from '../render/shaders/airfield.vert.glsl?raw'
import frag from '../render/shaders/airfield.frag.glsl?raw'
import gates from '../render/shaders/gates.glsl?raw'

/** Weather in which the tower turns the lights up and leaves them on by day. */
const POOR = new Set(['rain', 'storm', 'fog', 'snow'])

const D = new Vector3()
/** Metres to the furthest mast that still counts, and the four least distances found so far. */
const LIT = 95
const DARK = -204
const LEAST = new Float64Array(4)

export class Airport {
  private lights: LightField
  private state: FieldState = { use: [], level: 0, full: false }
  private drawn = ''
  private pavement: Mesh

  constructor(
    private ctx: Context,
    readonly data: AirfieldData,
  ) {
    this.pavement = new Mesh(geometry(data), material(ctx, data))
    this.pavement.name = 'airfield'
    this.pavement.renderOrder = 60
    this.lights = new LightField(13000, false, false, 'runway')
    ctx.engine.scene.add(this.pavement, this.lights.mesh)
  }

  /** Height of the pavement; aircraft and vehicles stand on it. */
  readonly surface = (east: number, north: number): number => heightOn(this.data.ground, east, north) ?? 30

  /** `t` is the archive second, `lamps` the field of moving lights, already begun for this frame. */
  update(f: Frame, info: NightInfo, t: number, lamps: LightField): void {
    const { levers } = this.ctx.city
    const poor = POOR.has(levers.weather)
    const dark = Math.round(f.light.lamps * 6) / 6
    const level = Math.max(dark * (poor ? 4 : 1), poor ? 4 : 0)
    const use = inUse(info, t)
    const key = `${level.toFixed(2)} ${poor} ${use.join()}`
    if (key !== this.drawn) {
      this.drawn = key
      this.state = { use, level, full: levers.weather === 'fog' || levers.weather === 'storm' }
      fillField(this.lights, this.data, this.state)
    }
    addSlopeLights(lamps, this.data, this.state, f.camera.position)
  }

  /**
   * The four masts closest to an aircraft, whose lamps are mirrored in its paint and throw its shadows: how far east and
   * south of it each of them stands. Places that stay empty are far away; false if there is none.
   */
  masts(east: number, north: number, out: Floods): boolean {
    const m = this.data.masts
    out.fill(DARK)
    LEAST.fill(LIT * LIT)
    for (let i = 0; i < m.length; i += 3) {
      const e = m[i]! - east
      const s = north - m[i + 1]!
      const d = e * e + s * s
      if (d >= LEAST[3]!) continue
      let k = 3
      for (; k > 0 && LEAST[k - 1]! > d; k--) {
        LEAST[k] = LEAST[k - 1]!
        out[k * 2] = out[k * 2 - 2]!
        out[k * 2 + 1] = out[k * 2 - 1]!
      }
      LEAST[k] = d
      out[k * 2] = e
      out[k * 2 + 1] = s
    }
    return LEAST[0]! < LIT * LIT
  }

  /** How much of the view a floodlit ramp fills, 0..1: the light there is five times that of a street. */
  glare(camera: PerspectiveCamera): number {
    const eye = camera.position
    camera.getWorldDirection(D)
    const high = eye.y - 32
    const here = this.floodlit(eye.x, -eye.z) * (1 - smoothstep(60, 420, high))
    // Where the middle of the view meets the ground.
    const far = D.y < -0.02 ? Math.min(high / -D.y, 3000) : 3000
    const there = this.floodlit(eye.x + D.x * far, -eye.z - D.z * far) * (1 - smoothstep(500, 2200, far))
    return Math.max(here, 0.7 * there)
  }

  /** Stands are where the masts are: full light among several of them, none a few hundred metres off. */
  private floodlit(east: number, north: number): number {
    let sum = 0
    for (const [x, y] of this.data.stands) {
      const d = ((x - east) ** 2 + (y - north) ** 2) / 32400
      if (d < 9) sum += Math.exp(-d)
    }
    return smoothstep(0.1, 1.6, sum)
  }

  get shown(): boolean {
    return this.pavement.visible
  }

  /** Only drawn while the camera is somewhere near. */
  set shown(on: boolean) {
    this.pavement.visible = on
    this.lights.mesh.visible = on && this.lights.count > 0
  }
}

function geometry(d: AirfieldData): BufferGeometry {
  const g = new BufferGeometry()
  const pos = new BufferAttribute(d.position, 4)
  g.setAttribute('position', pos)
  g.setAttribute('aPos', pos)
  g.setAttribute('aWay', new BufferAttribute(d.way, 4))
  g.setIndex(new BufferAttribute(d.index, 1))
  const { west, south, cell, columns, rows } = d.ground
  const w = (columns * cell) / 2
  const h = (rows * cell) / 2
  g.boundingSphere = new Sphere(new Vector3(west + w, 35, -(south + h)), Math.hypot(w, h))
  return g
}

function material(ctx: Context, d: AirfieldData): ShaderMaterial {
  return new ShaderMaterial({
    glslVersion: GLSL3,
    vertexShader: vert,
    fragmentShader: gates + frag,
    uniforms: {
      ...globals(...SURFACE, ...ORTHO, 'uBendCenter', 'uLampOn'),
      uGates: { value: ARMS.map((a) => new Vector4(...a)) },
      ...belongs('runway'),
      uStrips: { value: d.runways.map(([, [e0, n0, e1, n1]]) => new Vector4(e0, -n0, e1, -n1)) },
      uLay: { value: new Vector2((d.hub * Math.PI) / 180, -9760) },
    },
    defines: ctx.quality.highShadows ? { HIGH_SHADOWS: 1 } : {},
    side: FrontSide,
    // Blending inside the opaque pass: paint and stains cover the concrete drawn just before them by the same call.
    blending: CustomBlending,
    blendSrc: SrcAlphaFactor,
    blendDst: OneMinusSrcAlphaFactor,
    blendSrcAlpha: ZeroFactor,
    blendDstAlpha: OneFactor,
  })
}
