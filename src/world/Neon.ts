/**
 * The signs of Beale Street: glass tubes, running bulbs, painted boards that glow under them, their light on the wall and
 * the pavement, and the lit rooms behind the shop windows. Everything is baked by pipeline/models/beale/neon.py from the
 * tubes themselves; here it only gets current, by the clock of each house and the state of the grid.
 *
 * Near: every bend of glass. From about 40 m: the same with fewer corners. From 150 m a small picture of each sign takes
 * over, and from 600 m one point of light, so that the street stays one bright line however far away it is seen.
 */
import {
  AdditiveBlending,
  BufferAttribute,
  BufferGeometry,
  CustomBlending,
  DataTexture,
  DoubleSide,
  FloatType,
  FrontSide,
  GLSL3,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  InterleavedBuffer,
  InterleavedBufferAttribute,
  Mesh,
  NearestFilter,
  OneFactor,
  OneMinusSrcAlphaFactor,
  RGBAFormat,
  ShaderMaterial,
  Vector3,
  Vector4,
  ZeroFactor,
  type IUniform,
  type Texture,
} from 'three'
import { clamp, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { crowd, open, signed } from '../city/beale'
import type { City } from '../city/City'
import { G, SKY, SURFACE, belongs, globals } from '../render/globals'
import { dazzle } from '../render/Lighting'
import { LightField, WITH_POWER } from '../render/Lights'
import programs from '../render/shaders/neon.programs.glsl?raw'
import tubeVert from '../render/shaders/neon.vert.glsl?raw'
import tubeFrag from '../render/shaders/neon.frag.glsl?raw'
import sheetVert from '../render/shaders/neon.sheet.vert.glsl?raw'
import sheetFrag from '../render/shaders/neon.sheet.frag.glsl?raw'
import { gunzip, loadLookup } from './loader'
import { BYTES_A_VERTEX, decodeNeon, type NeonFile, type NeonSign } from './neon.decode'
import type { Context, Frame, System } from './World'

type Rgba = readonly [number, number, number, number]
/** The rooms behind the glass: walls and light on the tables (klx), colour of the lamps and how many guests, coloured light at the back and ceiling height. */
const ROOMS: Record<string, readonly [Rgba, Rgba, Rgba]> = {
  bar: [
    [0.3, 0.17, 0.1, 0.045],
    [1.5, 0.9, 0.42, 0.55],
    [0.05, 0.02, 0.004, 3.5],
  ],
  club: [
    [0.16, 0.12, 0.13, 0.03],
    [1.45, 0.88, 0.5, 0.75],
    [0.035, 0.012, 0.09, 4.2],
  ],
  stage: [
    [0.12, 0.1, 0.12, 0.025],
    [1.3, 0.85, 0.7, 0.8],
    [0.1, 0.02, 0.13, 4.5],
  ],
  shop: [
    [0.5, 0.43, 0.33, 0.25],
    [1.18, 0.98, 0.68, 0.22],
    [0.03, 0.02, 0.01, 3.4],
  ],
  diner: [
    [0.52, 0.38, 0.28, 0.12],
    [1.25, 0.96, 0.6, 0.5],
    [0.04, 0.01, 0.004, 3.3],
  ],
  dark: [
    [0.1, 0.09, 0.08, 0.0012],
    [1.2, 0.95, 0.7, 0],
    [0, 0, 0, 3.5],
  ],
  kitchen: [
    [0.6, 0.6, 0.56, 0.3],
    [1, 1, 0.96, 0.25],
    [0, 0, 0, 3],
  ],
  candy: [
    [0.55, 0.35, 0.42, 0.3],
    [1.12, 0.96, 0.86, 0.25],
    [0.05, 0.015, 0.05, 3.3],
  ],
  blue: [
    [0.16, 0.2, 0.3, 0.016],
    [0.6, 0.95, 1.9, 0.4],
    [0.01, 0.03, 0.12, 3.6],
  ],
  museum: [
    [0.42, 0.38, 0.33, 0.08],
    [1.2, 0.97, 0.7, 0.12],
    [0.01, 0.008, 0.004, 3.6],
  ],
}

/** Distances in metres: simplified glass from here on, pictures between these two, and where even the pictures end. */
const REACH = [38, 130, 190, 700] as const

/** Luminance of a tube (kcd/m2), where its colour and its hot core burn out, how strong the glare around it is. */
const GLASS = [1.15, 1.8, 6.5, 0.006] as const

/** The middle of the roadway from Second to Fourth, x and z, with its height. */
const ROADWAY = [
  [598, 19.5, 560],
  [741, 18.6, 606],
  [824, 18.3, 615],
  [938, 18.4, 629],
] as const
/** On Beale a camera is set for the signs and not for the dark city: it does not open wider than this many times per kcd/m2. */
const STREET_EXPOSURE = 95

/** 1 for a camera on the street, 0 for one that sees it as a bright line in the city. */
function onTheStreet(x: number, y: number, z: number): number {
  let best = Infinity
  for (let i = 1; i < ROADWAY.length; i++) {
    const [ax, ay, az] = ROADWAY[i - 1]!
    const [bx, by, bz] = ROADWAY[i]!
    const t = clamp(((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2))
    best = Math.min(best, Math.hypot(x - ax - t * (bx - ax), z - az - t * (bz - az), Math.max(y - ay - t * (by - ay) - 6, 0)))
  }
  return 1 - smoothstep(25, 230, best)
}

export class Neon implements System {
  readonly name = 'neon'
  private city?: City
  private signs: NeonSign[] = []
  private state?: DataTexture
  private tubes?: Mesh<InstancedBufferGeometry, ShaderMaterial>
  private sheets?: Mesh<BufferGeometry, ShaderMaterial>
  private wet?: Mesh<BufferGeometry, ShaderMaterial>
  private points?: LightField
  private count = { pieces: 0, coarse: 0 }
  private reach = new Vector4(...REACH)
  private calm: IUniform<number> = { value: 0 }
  private guests: IUniform<number> = { value: 0.5 }
  /** Whether the visitor prefers less motion: the system's own setting until the page says otherwise. */
  still: { matches: boolean } = matchMedia('(prefers-reduced-motion: reduce)')
  private ready = false
  private failed = false
  /** What the last fill of the state texture was made for. */
  private minute = ''
  /** 0..1: share of the light of all signs that is on. */
  private lit = 0
  private glass = new Vector4(...GLASS)

  load(ctx: Context): Promise<void> {
    this.city = ctx.city
    this.reach.set(REACH[0] * clamp(ctx.quality.detail, 0.6, 1.4), REACH[1], REACH[2], REACH[3])
    ctx.loader.add('models/beale.neon.bin', 3, async (r) => {
      try {
        const data = decodeNeon(await gunzip(r))
        const glow = await loadLookup(`${ctx.loader.base}models/beale.glow.webp`, { mipmaps: true })
        this.build(ctx, data, glow)
        this.ready = true
      } catch (e) {
        this.failed = true
        throw e
      }
    })
    return Promise.resolve()
  }

  settled(): boolean {
    return this.ready || this.failed
  }

  private build(ctx: Context, data: NeonFile, glow: Texture): void {
    const { head, from, to, kind, vertices, index } = data
    const n = head.pieces
    this.signs = head.signs
    this.count = { pieces: n, coarse: head.coarse }
    const state = new DataTexture(new Float32Array(head.signs.length * 8), 2, head.signs.length, RGBAFormat, FloatType)
    state.minFilter = state.magFilter = NearestFilter
    this.state = state
    const shared: Record<string, IUniform> = {
      tSigns: { value: state },
      uCalm: this.calm,
      uReach: { value: this.reach },
      uGlass: { value: this.glass },
      ...belongs('rhythm'),
    }

    const ribbon = new InstancedBufferGeometry()
    ribbon.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3))
    ribbon.setIndex([0, 1, 2, 0, 2, 3])
    ribbon.setAttribute('aFrom', new InstancedBufferAttribute(from, 4))
    ribbon.setAttribute('aTo', new InstancedBufferAttribute(to, 4))
    ribbon.setAttribute('aKind', new InstancedBufferAttribute(kind, 4))
    ribbon.instanceCount = 0
    this.tubes = new Mesh(
      ribbon,
      new ShaderMaterial({
        name: 'neon tubes',
        glslVersion: GLSL3,
        vertexShader: programs + tubeVert,
        fragmentShader: programs + tubeFrag,
        defines: { GASES: head.gas.length },
        uniforms: { ...globals(...SURFACE, 'uBendCenter'), ...shared, uGas: { value: head.gas.map((c) => new Vector3(...c)) }, uCoarse: { value: head.coarse }, uHalo: { value: ctx.quality.detail < 0.6 ? 6 : 11 } },
        transparent: true,
        depthWrite: false,
        blending: CustomBlending,
        blendSrc: OneFactor,
        blendDst: OneMinusSrcAlphaFactor,
        blendSrcAlpha: ZeroFactor,
        blendDstAlpha: OneFactor,
        side: DoubleSide,
      }),
    )

    const flat = new BufferGeometry()
    const floats = new InterleavedBuffer(new Float32Array(vertices), BYTES_A_VERTEX / 4)
    const bytes = new Int8Array(vertices)
    const normals = new Int8Array(head.vertices * 4)
    const kinds = new Uint8Array(head.vertices * 4)
    for (let i = 0; i < head.vertices; i++)
      for (let k = 0; k < 4; k++) {
        normals[i * 4 + k] = bytes[i * BYTES_A_VERTEX + 48 + k]!
        kinds[i * 4 + k] = bytes[i * BYTES_A_VERTEX + 52 + k]!
      }
    flat.setAttribute('position', new InterleavedBufferAttribute(floats, 3, 0))
    flat.setAttribute('aUv', new InterleavedBufferAttribute(floats, 2, 3))
    flat.setAttribute('aTint', new InterleavedBufferAttribute(floats, 3, 5))
    flat.setAttribute('aExtra', new InterleavedBufferAttribute(floats, 4, 8))
    flat.setAttribute('aNormal', new BufferAttribute(normals, 4, true))
    flat.setAttribute('aKind', new BufferAttribute(kinds, 4))
    flat.setIndex(new BufferAttribute(index, 1))
    const looks = head.looks.map((name) => ROOMS[name] ?? ROOMS.dark!)
    const column = (k: 0 | 1 | 2) => ({ value: looks.map((l) => new Vector4(...l[k])) })
    const paint = (mirror: boolean) =>
      new ShaderMaterial({
        name: mirror ? 'neon on wet asphalt' : 'neon light',
        glslVersion: GLSL3,
        vertexShader: programs + sheetVert,
        fragmentShader: programs + sheetFrag,
        defines: mirror ? { MIRROR: 1 } : {},
        uniforms: {
          ...globals(...SKY, 'uBendCenter', 'uClipY', 'uPixel', 'uWet', 'uSnow'),
          ...shared,
          uOrigin: { value: new Vector3(...head.origin) },
          tGlow: { value: glow },
          uCrowd: this.guests,
          uWallOf: column(0),
          uLampOf: column(1),
          uGlowOf: column(2),
        },
        transparent: true,
        depthWrite: false,
        blending: AdditiveBlending,
        premultipliedAlpha: true,
        side: mirror ? DoubleSide : FrontSide,
      })
    this.sheets = new Mesh(flat, paint(false))
    // The same buffers once more, of which only the pictures are drawn.
    const laid = new BufferGeometry()
    for (const [name, a] of Object.entries(flat.attributes)) laid.setAttribute(name, a)
    laid.setIndex(flat.index)
    laid.setDrawRange(head.indices - head.pictures, head.pictures)
    this.wet = new Mesh(laid, paint(true))

    this.points = new LightField(head.signs.length, true, true, 'rhythm')
    // After the sky and everything solid, before the lamps
    ;[this.wet, this.sheets, this.tubes].forEach((mesh, i) => {
      mesh.frustumCulled = false
      mesh.renderOrder = 555 + i
      ctx.engine.scene.add(mesh)
    })
    ctx.engine.scene.add(this.points.mesh)
  }

  /** 0..1: how much current a sign gets. `sun` is the height of the sun in degrees. */
  private current(s: NeonSign, i: number, ms: number, sun: number, street: boolean): number {
    const luck = hash01(i, 71)
    switch (s.mode) {
      case 'dark':
        return 0
      case 'always':
        return s.lift
      case 'room':
        // When the last guest has left, a lamp stays on somewhere at the back.
        return open(s.place, ms) ? 1 : luck > 0.35 ? 0.05 : 0
      case 'night':
        return G.uLampOn.value > 0.15 + 0.7 * luck ? s.lift : 0
      case 'dusk':
        return street && sun < 2 - 4 * luck ? s.lift : 0
      default:
        return sun < 3.5 - 5 * luck && signed(s.place, ms) ? s.lift : 0
    }
  }

  update(frame: Frame): void {
    const { state, tubes, sheets, wet, points } = this
    if (!state || !tubes || !sheets || !wet || !points) return
    const cam = frame.camera.position
    const levers = this.city?.levers
    const people = crowd(frame.ms, levers)
    this.guests.value = 0.25 + 0.75 * smoothstep(0, 0.7, people)
    this.calm.value = this.still.matches ? 1 : smoothstep(3, 9, frame.rate)
    // Under heavy cloud the street lights up earlier.
    const gloom = levers && levers.weather !== 'clear' && levers.weather !== 'fair' ? 4 : 0
    const sun = frame.light.sun.altitude - gloom
    const minute = `${Math.floor(frame.ms / 20000)} ${sun.toFixed(1)} ${G.uLampOn.value.toFixed(2)}`
    if (minute !== this.minute) {
      this.minute = minute
      const a = state.image.data as Float32Array
      const street = people > 0.035
      let on = 0
      let all = 1e-6
      this.signs.forEach((s, i) => {
        const now = this.current(s, i, frame.ms, sun, street)
        a.set([...s.at, s.radius, now, s.floor, 0, hash01(i, 5)], i * 8)
        on += now * s.flux[1]
        all += s.flux[1]
      })
      this.lit = clamp(on / all)
      state.needsUpdate = true
    }
    // The eye adapts to the street as one walks into it, and with it the brightness at which glass burns out.
    const power = 1 - (levers?.outage ?? 0)
    dazzle.street = onTheStreet(cam.x, cam.y, cam.z) * frame.light.lamps * power * (0.5 + 0.5 * this.lit) * Math.max(0, Math.log2(G.uExposure.value / STREET_EXPOSURE))
    this.glass.set(GLASS[0], GLASS[1] * 2 ** (0.58 * dazzle.street), GLASS[2] * 2 ** (0.55 * dazzle.street), GLASS[3])
    let near = Infinity
    points.begin()
    const a = state.image.data as Float32Array
    this.signs.forEach((s, i) => {
      if (!s.radius) return
      const d = Math.max(Math.hypot(cam.x - s.at[0], cam.y - s.at[1], cam.z - s.at[2]) - s.radius, 0)
      near = Math.min(near, d)
      const on = a[i * 8 + 4]! * smoothstep(REACH[3] * 0.6, REACH[3], d)
      if (on <= 0) return
      const lumens = 0.2126 * s.flux[0] + 0.7152 * s.flux[1] + 0.0722 * s.flux[2]
      points.add({ x: s.at[0], y: s.at[1], z: s.at[2], size: Math.min(s.radius * 0.5, 1.5), color: [s.flux[0] / lumens, s.flux[1] / lumens, s.flux[2] / lumens], candela: (on * lumens) / 12.57, power: WITH_POWER })
    })
    points.end()
    tubes.visible = near < REACH[2]
    tubes.geometry.instanceCount = near < this.reach.x ? this.count.pieces : this.count.coarse
    sheets.visible = near < 1100
    // Close to the ground the engine mirrors the whole street; this cheap picture of the signs serves from higher up.
    wet.visible = near < 320 && G.uWet.value > 0.05 && G.uStreet.value.x < 0.5
  }
}
