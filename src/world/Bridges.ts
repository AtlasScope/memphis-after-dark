/**
 * The five bridges of the river: Hernando de Soto, Harahan with Big River Crossing, Frisco, Memphis & Arkansas, and the
 * footbridge and tram to Mud Island. Steel is drawn by BridgeSteel; here are decks, piers, plates, lamps, light shows,
 * signs, the tram cars and everything that changes with the date.
 */
import {
  Box3,
  BufferAttribute,
  BufferGeometry,
  DataTexture,
  DoubleSide,
  FloatType,
  GLSL3,
  InstancedBufferGeometry,
  InstancedInterleavedBuffer,
  InterleavedBufferAttribute,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  NearestFilter,
  OrthographicCamera,
  type PerspectiveCamera,
  RGBAFormat,
  Ray,
  SRGBColorSpace,
  ShaderMaterial,
  Sphere,
  UnsignedByteType,
  Vector3,
  Vector4,
} from 'three'
import { fromLocal, localParts, localWeekday } from '../core/time'
import { clamp, smoothstep } from '../core/math'
import { BRIDGES, clearanceOf, deckAt, lengthOf, placeOn, trams, type BridgeId, type Place } from '../city/crossings'
import { archAt, describeLights, HARAHAN_LEDS, lightAt, programmeAt, SPAN, type Programme } from '../city/bridgeLights'
import { G, globals, LENS, SURFACE, type U } from '../render/globals'
import { ALWAYS, LightField, TINT, WITH_LAMPS, WITH_POWER, type LightSpec } from '../render/Lights'
import { castShadow, LAYER_REFLECT } from '../render/Shadows'
import type { BridgeFile, BridgeSolid } from '../workers/bridges.decode'
import belong from '../render/shaders/bridge.belong.glsl?raw'
import car from '../render/shaders/bridge.car.glsl?raw'
import tools from '../render/shaders/bridge.tools.glsl?raw'
import showLight from '../render/shaders/bridge.show.glsl?raw'
import globe from '../render/shaders/bridge.globe.glsl?raw'
import solidVert from '../render/shaders/bridge.solid.vert.glsl?raw'
import solidFrag from '../render/shaders/bridge.solid.frag.glsl?raw'
import solidCast from '../render/shaders/bridge.solid.cast.vert.glsl?raw'
import signVert from '../render/shaders/bridge.sign.vert.glsl?raw'
import signFrag from '../render/shaders/bridge.sign.frag.glsl?raw'
import { BridgeSteel } from './BridgeSteel'
import type { River } from './River'
import type { Context, Followable, Frame, Pick, System } from './World'

const FOOT = 0.3048
/** Texels along the bridges in the light show table, and up the hangers. */
const WIDE = 256
const TALL = 56
const HANGERS = 49
/** Where the outboard side of the north tie girder of the east arch tore, beside a weld. */
const CRACK = new Vector3(-130, 37.11, -912.35)
const CRACK_SEEN = fromLocal(2019, 5, 1)
const CLOSED = fromLocal(2021, 5, 11, 12)
/** Stages of the repair: the platform under the girder, two plates to hold it, rods to unload it, the plates that stayed. */
type Stage = readonly [from: number, until: number, needsClosure: boolean]
const STAGES: Record<string, Stage> = {
  platform: [fromLocal(2021, 5, 19), fromLocal(2021, 7, 31, 18), true],
  splice: [fromLocal(2021, 5, 25), fromLocal(2021, 6, 24), true],
  rods: [fromLocal(2021, 6, 20), fromLocal(2021, 7, 7), true],
  cover: [fromLocal(2021, 6, 27), Infinity, false],
}
const stands = (stage: Stage, ms: number, torn: boolean) => ms >= stage[0] && ms < stage[1] && (!stage[2] || torn)
/** From then on the torn part is cut out and covered. */
const REPAIRED = fromLocal(2021, 6, 24)
/** First and last day of the tram. */
const TRAM_OPENS = fromLocal(1982, 7, 3, 10)
const TRAM_CLOSES = fromLocal(2018, 7, 6)

type Part = BridgeId | 'crossing'
const ZONES: Record<string, Part> = { harahan: 'harahan', crossing: 'crossing', frisco: 'frisco', arkansas: 'memphis_arkansas', mud: 'mud_island' }
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
const longDate = (iso: string) => {
  const [y, m, d] = iso.split('-').map(Number)
  return `${MONTHS[m! - 1]} ${d}, ${y}`
}
const linear = (v: number) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)

interface Flood {
  x: number
  y: number
  z: number
  /** Place along the arches and whether it stands on the upper chord. */
  u: number
  top: boolean
}

export class Bridges implements System {
  readonly name = 'bridges'
  /** Set for visitors who prefer less motion: a light show then holds still and changes once a minute. */
  calm = false
  steel: BridgeSteel | null = null
  private ctx!: Context
  private solids: { mesh: Mesh; data: BridgeSolid }[] = []
  private cars: InstancedInterleavedBuffer | null = null
  private floods: Flood[] = []
  private sprites = new LightField(420, true)
  private lamps = new LightField(420, false)
  private show = new Uint8Array(WIDE * 4 * 4)
  private hang = new Uint8Array(HANGERS * TALL * 4)
  private tShow = table(this.show, WIDE, 4)
  private tHang = table(this.hang, HANGERS, TALL)
  private uniforms = {
    tShow: { value: this.tShow } as U<unknown>,
    tHang: { value: this.tHang } as U<unknown>,
    tPaints: { value: null } as U<unknown>,
    tLines: { value: null } as U<unknown>,
    tDetail: globals('tDetail').tDetail!,
    uCrack: { value: new Vector4(CRACK.x, CRACK.y, CRACK.z, 0) },
    uFlood: { value: 8 },
    uArches: { value: new Vector4() },
    uOldAxis: { value: new Vector4() },
  }
  /** What the two lit bridges do now, and what the tables were last filled with. */
  private plan = [programmeAt('m', 0), programmeAt('harahan', 0)] as const
  private drawn = [programmeAt('m', 0), programmeAt('harahan', 0)] as const
  private lit = false
  /** Zones of steel that stood for a few weeks in 2021 only. */
  private stages: { zone: number; stage: Stage }[] = []
  /** The machines of the repair crew on the closed lanes. */
  private crew: Mesh | null = null
  /** The ground as the engine knows it while this system is loaded: with the decks. */
  private paved: ((east: number, north: number) => number) | null = null
  private floodDay = 0
  private ms = 0

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    ctx.loader.add('models/bridges.bin', 1, async (r) => {
      this.build(await ctx.pool.run<BridgeFile>('bridges', await r.arrayBuffer()))
    })
  }

  settled(): boolean {
    return this.steel !== null
  }

  private build(file: BridgeFile): void {
    const { ctx, uniforms: u } = this
    const { head } = file
    const { scene } = ctx.engine
    u.tPaints.value = paints(head.paints)
    u.tLines.value = lines(head.layouts)
    const floods = head.lights.filter((l) => l[0] === 'flood')
    const west = Math.min(...floods.map((f) => f[1]))
    const { origin, along } = head.frame
    u.uArches.value.set(west, 1 / SPAN, origin[0]!, origin[2]!)
    u.uOldAxis.value.set(along[0]!, along[2]!, 60, 1 / 1560)

    const steel = new BridgeSteel(file, ctx.quality, u, (zone) => !STAGES[zone])
    this.steel = steel
    scene.add(...steel.meshes)
    head.zones.forEach(([name], zone) => {
      const stage = STAGES[name]
      if (stage) this.stages.push({ zone, stage })
    })

    const shared = { ...globals(...SURFACE, 'uBendCenter', 'uLampOn', 'tDetail', 'tGround', 'uGroundRect'), uRoadLens: LENS.road, uRailLens: LENS.rail, ...u }
    const material = (tram: boolean) =>
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: tram ? `${belong}\n${car}\n${globe}\n${solidVert}` : `${belong}\n${globe}\n${solidVert}`,
        fragmentShader: `${tools}\n${showLight}\n${solidFrag}`,
        uniforms: shared,
        defines: { ...(tram ? CAR : {}), ...(ctx.quality.highShadows ? { HIGH_SHADOWS: 1 } : {}) },
        side: DoubleSide,
      })
    const depth = (tram: boolean) =>
      new ShaderMaterial({ glslVersion: GLSL3, vertexShader: tram ? `${car}\n${globe}\n${solidCast}` : `${globe}\n${solidCast}`, fragmentShader: 'out vec4 o; void main() { o = vec4(1.0); }', defines: tram ? { ...CAR } : {}, side: DoubleSide })
    const look = material(false)
    const cast = depth(false)
    for (const s of file.solids) {
      const tram = s.name === 'tram'
      const g = tram ? new InstancedBufferGeometry() : new BufferGeometry()
      g.setAttribute('position', new BufferAttribute(s.position, 3))
      g.setAttribute('aNormal', new BufferAttribute(s.normal, 4, true))
      g.setAttribute('aLook', new BufferAttribute(s.look, 4))
      g.setAttribute('aUv', new BufferAttribute(s.uv, 4))
      g.setIndex(new BufferAttribute(s.index, 1))
      g.boundingSphere = new Sphere(new Vector3(s.sphere[0], s.sphere[1], s.sphere[2]), s.sphere[3])
      if (tram && g instanceof InstancedBufferGeometry) {
        this.cars = new InstancedInterleavedBuffer(new Float32Array(18), 9)
        g.setAttribute('iFore', new InterleavedBufferAttribute(this.cars, 4, 0))
        g.setAttribute('iAft', new InterleavedBufferAttribute(this.cars, 4, 4))
        g.setAttribute('iHigh', new InterleavedBufferAttribute(this.cars, 1, 8))
        g.instanceCount = 2
        g.boundingSphere.set(new Vector3(404, 32, -466), 270)
      }
      const mesh = new Mesh(g, tram ? material(true) : look)
      mesh.renderOrder = 24
      mesh.layers.enable(LAYER_REFLECT)
      const twin = castShadow(mesh, tram ? depth(true) : cast)
      // In the wider shadow maps a gusset plate is smaller than a texel
      const range = g.drawRange
      let had = 0
      twin.onBeforeRender = (_renderer, _scene, camera) => {
        had = range.count
        const wide = camera instanceof OrthographicCamera && camera.right - camera.left > 0.4 * ctx.quality.shadowSize
        range.count = wide && s.coarse ? s.coarse : s.index.length
      }
      twin.onAfterRender = () => {
        range.count = had
      }
      scene.add(mesh)
      this.solids.push({ mesh, data: s })
      if (s.name === 'repair') this.crew = mesh
    }
    if (head.atlas && file.atlas) scene.add(signs(file, shared, ctx.quality.highShadows))
    this.place(head.lights)
    this.floods = floods.map(([, x, y, z, a, b]) => ({ x, y, z, u: a, top: b > 0.5 }))
    scene.add(this.sprites.mesh, this.lamps.mesh)
  }

  /** For a camera close above a bridge the deck is the ground, so that a wet road mirrors what stands on the bridge. */
  private pave(): void {
    const { engine } = this.ctx
    const { ground } = engine
    if (!ground || ground === this.paved) return
    const eye = engine.camera.position
    this.paved = engine.ground = (e, n) => {
      const here = G.uWet.value > 0 ? deckAt(eye.x, -eye.z, eye.y) : null
      return here !== null && eye.y - here < 17 ? (deckAt(e, n, eye.y + 1) ?? here) : ground(e, n)
    }
  }

  /** Lamps that never change: roadway, walkway, navigation and aviation lights. */
  private place(all: BridgeFile['head']['lights']): void {
    const f = this.lamps
    f.begin()
    for (const [kind, x, y, z, , b] of all) {
      const at = { x, y, z }
      if (kind === 'road') f.add({ ...at, size: 0.17, color: TINT.sodium, candela: 2600, dir: [0, -1, 0], cone: 0.3, spill: 0.06, power: WITH_LAMPS })
      else if (kind === 'beacon') f.add({ ...at, size: 0.14, color: TINT.red, candela: 32, power: ALWAYS })
      else if (kind === 'red') f.add({ ...at, size: 0.11, color: TINT.red, candela: 22, power: ALWAYS })
      // The green lights in mid channel show to both sides of the bridge
      else if (kind === 'green') f.add({ ...at, size: 0.12, color: TINT.green, candela: 26, power: ALWAYS, ...(b ? { dir: [0, 0, b] as const, cone: -0.1, spill: 0.03 } : {}) })
      else if (kind === 'path') f.add({ ...at, size: 0.05, color: TINT.ledWarm, candela: 40, dir: [0, -1, 0], cone: 0.35, spill: 0.12, power: WITH_LAMPS })
      else if (kind === 'portal') f.add({ ...at, size: 0.1, color: TINT.led, candela: 420, dir: [0, -1, 0], cone: 0.1, spill: 0.2, power: WITH_LAMPS })
      else if (kind === 'globe') f.add({ ...at, size: 0.2, color: TINT.ledWarm, candela: 42, power: WITH_LAMPS })
    }
    f.end()
  }

  update(f: Frame): void {
    this.ms = f.ms
    const { steel } = this
    if (!steel) return
    this.pave()
    const { levers } = this.ctx.city
    // With the clock racing the figures of a show would only flash: the plain colour takes over
    this.shine(this.calm ? Math.floor(f.ms / 60000) * 60000 : f.ms, 1 - smoothstep(4, 30, Math.abs(f.rate)))

    // The highest water since last autumn leaves its mud on the piers
    const day = Math.floor(f.ms / 86400000)
    if (day !== this.floodDay) {
      this.floodDay = day
      let high = -20
      for (let k = 0; k < 40; k++) high = Math.max(high, this.ctx.city.stageFt(f.ms - k * 6 * 86400000))
      this.uniforms.uFlood.value = high * FOOT + 0.1
    }

    // The crack: a hairline on film from 2019, torn wide open when it was found, gone with the repair
    const torn = f.ms >= CLOSED && !levers.i40
    this.uniforms.uCrack.value.w = f.ms < CRACK_SEEN || f.ms >= REPAIRED ? 0 : torn ? 1 : 0.35
    for (const { zone, stage } of this.stages) steel.show(zone, stands(stage, f.ms, torn))
    if (this.crew) this.crew.visible = stands(STAGES.platform!, f.ms, torn)

    if (this.cars) {
      const a = this.cars.array
      for (let i = 0; i < 2; i++) {
        const line = trams()[i]!
        const middle = tramStand(i, f.ms).metres
        for (let k = 0; k < 4; k++) {
          // The arms of a car reach around the outer side of its beam: the two face opposite ways
          const p = placeOn(line, middle + (1.5 - k) * SECTION * (i ? -1 : 1), onBeam)
          a[i * 9 + k * 2] = p.east
          a[i * 9 + k * 2 + 1] = -p.north
          a[i * 9 + 8] = p.up
        }
      }
      this.cars.needsUpdate = true
    }
  }

  beforePass(camera: PerspectiveCamera, pass: 'main' | 'reflection', pixel: number): void {
    this.steel?.choose(camera, pass, pixel)
    const c = camera.matrixWorld.elements
    const reach = 2600 * this.ctx.quality.detail ** 0.6 * Math.min(1.6, 0.0011 / pixel)
    for (const { mesh, data } of this.solids) {
      const { center: o, radius } = mesh.geometry.boundingSphere!
      const all = pass === 'main' && Math.hypot(o.x - c[12]!, o.y - c[13]!, o.z - c[14]!) - radius < reach
      mesh.geometry.setDrawRange(0, all ? data.index.length : data.coarse)
    }
  }

  /** Fills the tables the shaders read the light shows from, and the points of light at the joints. */
  private shine(ms: number, moving = 1): void {
    const { event } = this.ctx.city.levers
    const [m, h] = this.plan
    const [hadM, hadH] = this.drawn
    programmeAt('m', ms, event, m)
    programmeAt('harahan', ms, event, h)
    // A show turns into the plain colour over its last three seconds
    m.left = Math.min(m.left, 3 * moving)
    h.left = Math.min(h.left, 3 * moving)
    if (this.lit && alike(m, hadM) && alike(h, hadH)) return
    this.lit = true
    Object.assign(hadM, m)
    Object.assign(hadH, h)
    const bulbs = m.kind === 'bulbs'
    for (let i = 0; i < WIDE; i++) {
      const x = (i + 0.5) / WIDE
      lightAt(m, x, archAt(x, true), tint)
      put(this.show, i * 4, bulbs ? 0.06 : 1)
      lightAt(m, x, archAt(x, false), tint)
      put(this.show, (WIDE + i) * 4, bulbs ? 0 : 1)
      // The Harahan is counted from Memphis
      lightAt(h, 1 - x, 0.045, tint)
      put(this.show, (2 * WIDE + i) * 4, 1)
    }
    h.t += 9 // the strip along the walkway runs nine seconds ahead
    for (let i = 0; i < WIDE; i++) {
      lightAt(h, 1 - (i + 0.5) / WIDE, 0, tint)
      put(this.show, (3 * WIDE + i) * 4, 1)
    }
    for (let j = 0; j < TALL; j++) {
      for (let i = 0; i < HANGERS; i++) {
        // Between the shows the hangers stay dark
        if (m.kind === 'show') lightAt(m, i / (HANGERS - 1), ((j + 0.5) / TALL) * (48 / SPAN), tint)
        else tint.fill(0)
        put(this.hang, (j * HANGERS + i) * 4, 1)
      }
    }
    this.tShow.needsUpdate = true
    this.tHang.needsUpdate = true

    const f = this.sprites
    f.begin()
    lamp.size = bulbs ? 0.12 : 0.2
    lamp.candela = bulbs ? 700 : 260
    if (m.kind !== 'dark')
      for (const p of this.floods) {
        if (bulbs && !p.top) continue
        lightAt(m, p.u, archAt(p.u, p.top), tint)
        lamp.x = p.x
        lamp.y = p.y
        lamp.z = p.z
        f.add(lamp)
      }
    f.end()
  }

  pick(ray: Ray, pixel: number): Pick | null {
    const { steel } = this
    if (!steel) return null
    const hit = steel.pick(ray, pixel)
    let distance = hit?.distance ?? Infinity
    let id: Part | null = hit ? (ZONES[steel.file.head.zones[hit.zone]![0]] ?? 'hernando_de_soto') : null
    for (const { mesh, data } of this.solids) {
      if (data.name === 'tram' || !mesh.visible) continue
      const t = strike(ray, data)
      if (t < distance) {
        distance = t
        id = data.name === 'deso' || data.name === 'repair' ? 'hernando_de_soto' : data.name === 'mud' ? 'mud_island' : this.which(ray.at(t, new Vector3()))
      }
    }
    const car = strikeCar(ray, this.ms)
    if (car < distance) return { ...this.aboutTram(), at: ray.at(car, new Vector3()), distance: car }
    if (!id) return null
    const at = ray.at(distance, new Vector3())
    if (this.uniforms.uCrack.value.w > 0 && at.distanceTo(CRACK) < 1.5) {
      return {
        title: 'The crack',
        detail:
          this.ms < CLOSED
            ? 'Nobody has noticed it yet. It shows on an inspection film from 2019.'
            : 'North tie girder of the east arch, found on May 11, 2021. The outer side plate and the top cover plate are torn through beside a weld from the 1970s.',
        basis: 'reconstructed',
        channel: 'road',
        at,
        distance,
      }
    }
    return { ...this.about(id), at, distance }
  }

  private aboutTram(): Omit<Pick, 'at' | 'distance'> {
    const runs = tramRuns(this.ms)
    const state = runs ? 'On its way between Front Street and the island.' : this.ms < TRAM_CLOSES ? 'At rest in its station.' : 'Parked: the tram closed in July 2018.'
    return {
      title: 'Mud Island tram',
      detail: `${state} One of two cars, each for up to 180 people, hung under the footbridge and drawn by a cable at 7 miles an hour. The first ride was on July 3, 1982.`,
      basis: runs ? 'simulated' : 'reconstructed',
      channel: 'rhythm',
    }
  }

  private about(id: Part): Omit<Pick, 'at' | 'distance'> {
    if (id === 'crossing') {
      const open = this.ms >= HARAHAN_LEDS
      return {
        title: 'Big River Crossing',
        detail: open
          ? 'About a mile on foot or by bike across the Mississippi, on the old north roadway of the Harahan Bridge. Opened October 22, 2016. The gates open at 6 am and close at 10 pm.'
          : 'The old north roadway of the Harahan Bridge. It opens as Big River Crossing on October 22, 2016.',
        basis: 'reconstructed',
        channel: 'rhythm',
      }
    }
    const b = BRIDGES[id]
    const river = this.ctx.world?.get<River>('river')
    const room = clearanceOf(id, (e, n) => river?.levelAt(e, n) ?? G.uWaterLevel.value)
    const parts = [
      `${b.known ? `${b.known[0]!.toUpperCase()}${b.known.slice(1)}. ` : ''}Opened ${longDate(b.opened)}.`,
      b.engineer ? `Engineer: ${b.engineer}.` : '',
      `Carries ${b.carries}.`,
      id === 'mud_island' ? '' : `Room for boats now: ${Math.round(room.official ?? room.feet)} feet.`,
      b.story,
    ]
    const { event } = this.ctx.city.levers
    const light = id === 'hernando_de_soto' ? describeLights(this.ms, event) : id === 'harahan' ? describeLights(this.ms, event, 'harahan') : null
    if (light) parts.push(`${light.text}.`)
    return {
      title: b.name,
      detail: parts.filter(Boolean).join(' '),
      basis: 'reconstructed',
      ...(id === 'mud_island' ? {} : { channel: id === 'harahan' || id === 'frisco' ? ('rail' as const) : ('road' as const) }),
    }
  }

  /** Tells the three old bridges and the crossing apart by their distance from the common axis. */
  private which(p: Vector3): Part {
    const { origin, along, across } = this.steel!.file.head.frame
    const v = (p.x - origin[0]!) * across[0]! + (p.z - origin[2]!) * across[2]!
    const u = (p.x - origin[0]!) * along[0]! + (p.z - origin[2]!) * along[2]!
    if (v > 44.6 || u > 1490 && v < 33 && v > -60 && p.y < 23) return 'crossing'
    return v > 5 ? 'harahan' : v > -45 ? 'frisco' : 'memphis_arkansas'
  }

  followables(ms: number): Followable[] {
    if (!tramRuns(ms)) return []
    return [0, 1].map((i) => ({
      id: `tram-${i + 1}`,
      channel: 'rhythm',
      title: 'Mud Island tram',
      detail: 'Hung under the footbridge and drawn by a cable at 7 miles an hour. It ran from 1982 to 2018.',
      basis: 'simulated',
      length: 18,
      pose: (t) => (tramRuns(t) ? tramPose(i, t) : null),
    }))
  }
}

/** Colour of the point being worked on, and the lamp that takes it. */
const tint: [number, number, number] = [0, 0, 0]
const lamp: LightSpec = { x: 0, y: 0, z: 0, size: 0.2, color: tint, candela: 260, power: WITH_POWER }
/** Square roots keep the dark end smooth in eight bits. */
function put(a: Uint8Array, i: number, k: number): void {
  for (let c = 0; c < 3; c++) a[i + c] = Math.round(255 * Math.sqrt(tint[c]! * k))
  a[i + 3] = 255
}
/** Whether two moments look the same: only a show moves. */
const alike = (a: Programme, b: Programme): boolean => a.kind === b.kind && a.level === b.level && a.theme === b.theme && (a.kind !== 'show' || (a.t === b.t && a.left === b.left))

/** Eight-bit table read with smooth steps between its cells. */
function table(data: Uint8Array, width: number, height: number): DataTexture {
  const t = new DataTexture(data as Uint8Array<ArrayBuffer>, width, height, RGBAFormat, UnsignedByteType)
  t.magFilter = t.minFilter = LinearFilter
  t.needsUpdate = true
  return t
}

function floats(data: Float32Array<ArrayBuffer>, width: number, height: number): DataTexture {
  const t = new DataTexture(data, width, height, RGBAFormat, FloatType)
  t.magFilter = t.minFilter = NearestFilter
  t.needsUpdate = true
  return t
}

/** Two rows: linear colour and roughness, then metal, rust, chalk and how red its upper sides are. */
function paints(all: number[][]): DataTexture {
  const n = all.length
  const a = new Float32Array(n * 8)
  all.forEach((p, i) => {
    a.set([linear(p[0]!), linear(p[1]!), linear(p[2]!), p[3]!], i * 4)
    a.set([p[4]!, p[5]!, p[6]!, p[7]!], (n + i) * 4)
  })
  return floats(a, n, 2)
}

/** A row a stretch of deck, two texels an entry: its colour and worn lanes, then up to twelve painted lines. */
function lines(all: number[][][]): DataTexture {
  const wide = 2 * (1 + 12)
  const a = new Float32Array(wide * 4 * all.length)
  all.forEach((deck, j) => deck.forEach((entry, i) => a.set(entry, (j * wide + i * 2) * 4)))
  return floats(a, wide, all.length)
}

/** Light that falls on a sign after dark, as a share of what headlights throw on one over the road. */
const litSign = (name: string) => (/^board_\d/.test(name) ? 0.006 : /^(harahan|love)/.test(name) ? 0.02 : /^(crossing|state)/.test(name) ? 0.2 : 1)

function signs(file: BridgeFile, uniforms: Record<string, U<unknown>>, high: boolean): Mesh {
  const { atlas, signs: list } = file.head
  const t = new DataTexture(file.atlas as Uint8Array<ArrayBuffer>, atlas!.width, atlas!.height, RGBAFormat, UnsignedByteType)
  t.colorSpace = SRGBColorSpace
  t.magFilter = LinearFilter
  t.minFilter = LinearMipmapLinearFilter
  t.generateMipmaps = true
  t.anisotropy = 8
  t.needsUpdate = true
  const known = list.filter((s) => atlas!.at[s[0]])
  const p = new Float32Array(known.length * 12)
  const n = new Float32Array(known.length * 12)
  const uv = new Float32Array(known.length * 8)
  const lit = new Float32Array(known.length * 4)
  const index: number[] = []
  const a = new Vector3()
  const b = new Vector3()
  known.forEach(([name, corner, along, up], i) => {
    const [x, y, w, h] = atlas!.at[name]!
    a.fromArray(along).cross(b.fromArray(up)).normalize()
    lit.fill(litSign(name), i * 4, i * 4 + 4)
    const [cu, cv] = [
      [0, 1, 1, 0],
      [0, 0, 1, 1],
    ]
    for (let k = 0; k < 4; k++) {
      for (let c = 0; c < 3; c++) p[(i * 4 + k) * 3 + c] = corner[c]! + along[c]! * cu![k]! + up[c]! * cv![k]!
      n.set(a.toArray(), (i * 4 + k) * 3)
      uv.set([(x + w * cu![k]!) / atlas!.width, (y + h * (1 - cv![k]!)) / atlas!.height], (i * 4 + k) * 2)
    }
    index.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3)
  })
  const g = new BufferGeometry()
  g.setAttribute('position', new BufferAttribute(p, 3))
  g.setAttribute('normal', new BufferAttribute(n, 3))
  g.setAttribute('uv', new BufferAttribute(uv, 2))
  g.setAttribute('aLit', new BufferAttribute(lit, 1))
  g.setIndex(index)
  const m = new Mesh(g, new ShaderMaterial({ glslVersion: GLSL3, vertexShader: signVert, fragmentShader: signFrag, uniforms: { ...uniforms, tAtlas: { value: t } }, defines: high ? { HIGH_SHADOWS: 1 } : {}, side: DoubleSide }))
  m.renderOrder = 26
  return m
}

const tri = [new Vector3(), new Vector3(), new Vector3()] as const
const ball = new Sphere()
const spot = new Vector3()
/** Distance along a ray to the nearest triangle, or infinity. */
function strike(ray: Ray, s: BridgeSolid): number {
  let best = Infinity
  for (let c = 0; c < s.cells.length; c += 6) {
    ball.center.set(s.cells[c]!, s.cells[c + 1]!, s.cells[c + 2]!)
    ball.radius = s.cells[c + 3]!
    if (!ray.intersectsSphere(ball)) continue
    const first = s.cells[c + 4]!
    for (let i = first; i < first + s.cells[c + 5]!; i += 3) {
      for (let k = 0; k < 3; k++) tri[k]!.fromArray(s.position, s.index[i + k]! * 3)
      if (ray.intersectTriangle(tri[0], tri[1], tri[2], false, spot)) best = Math.min(best, spot.distanceTo(ray.origin))
    }
  }
  return best
}

/** Seconds of a ride at 7 miles an hour with soft ends, of the stop after it, and of the way there and back. */
const RIDE = 169
const STOP = 70
const ROUND = 2 * (RIDE + STOP)
/** Whole rounds between 10 am and 5 pm: nobody is left hanging over the harbor. */
const DAY_S = Math.floor((7 * 3600) / ROUND) * ROUND
/** Service changes on the hour only, and local time is slow to work out. */
const service = { hour: NaN, open: Infinity }
/** Seconds since the tram began its day, negative when it rests. It ran from April to October, daily but Monday, 10 am to 5 pm. The hours are typical ones. */
function tramClock(ms: number): number {
  if (ms < TRAM_OPENS || ms >= TRAM_CLOSES) return -1
  const now = Math.floor(ms / 3600000)
  if (now !== service.hour) {
    const { month, hour } = localParts(now * 3600000)
    service.hour = now
    service.open = month > 3 && month < 11 && hour >= 10 && hour < 17 && localWeekday(ms) !== 1 ? (now - hour + 10) * 3600000 : Infinity
  }
  const s = (ms - service.open) / 1000
  return s < DAY_S ? s : -1
}
/** Whether the tram was in service. */
export const tramRuns = (ms: number): boolean => tramClock(ms) >= 0

interface Pose {
  x: number
  y: number
  z: number
  heading: number
  speed: number
}
const onBeam: Place = { east: 0, north: 0, up: 0, heading: 0, slope: 0 }
/** A car has three stiff sections of this length, as in pipeline/models/bridges/tram.py. */
const SECTION = 5.23
const CAR = { CAR: 1, SECTION }
/** From the ends of a beam, on the island and at Front Street, to the middle of a docked car: its nose shows in the opening of the station. */
const DOCKS = [12.9, 10.7] as const
const stand = { metres: 0, speed: 0 }
/** Where a car is on its beam. The two balance each other on one cable: while one crosses to the island the other comes back. */
function tramStand(car: number, ms: number): typeof stand {
  const way = lengthOf(trams()[car]!) - DOCKS[0] - DOCKS[1]
  const clock = tramClock(ms)
  let k = 0
  stand.speed = 0
  if (clock >= 0) {
    const t = clock % ROUND
    const s = clamp((t % (RIDE + STOP)) / RIDE)
    // A flat speed between twelve seconds of speeding up and as many of braking
    const e = 12 / RIDE
    k = s < e ? (s * s) / (2 * e) : s > 1 - e ? 1 - e - (1 - s) ** 2 / (2 * e) : s - e / 2
    k /= 1 - e
    if (t >= RIDE + STOP) k = 1 - k
    stand.speed = (way / (RIDE - 12)) * clamp(Math.min(s, 1 - s) / e)
  }
  // At rest the car on the southern beam waits at Front Street, as in a photograph of 2008
  stand.metres = DOCKS[0] + (car === 0 ? 1 - k : k) * way
  return stand
}
/** The middle of a car. Fills `out` when given one. */
export function tramPose(car: number, ms: number, out: Pose = { x: 0, y: 0, z: 0, heading: 0, speed: 0 }): Pose {
  const { metres, speed } = tramStand(car, ms)
  const p = placeOn(trams()[car]!, metres, onBeam)
  out.x = p.east
  out.y = p.up
  out.z = -p.north
  out.heading = p.heading
  out.speed = speed
  return out
}

const CABIN = new Box3(new Vector3(-1.09, -3.54, -9.12), new Vector3(1.09, 0.11, 9.12))
const local = new Ray()
const seen: Pose = { x: 0, y: 0, z: 0, heading: 0, speed: 0 }
/** Distance along a ray to a car of the tram, or infinity. In a curve a car bends; to point at, a straight box is close enough. */
function strikeCar(ray: Ray, ms: number): number {
  let best = Infinity
  for (let i = 0; i < 2; i++) {
    const p = tramPose(i, ms, seen)
    const c = Math.cos(p.heading)
    const s = Math.sin(p.heading)
    const { origin: o, direction: d } = ray
    local.origin.set((o.x - p.x) * c + (o.z - p.z) * s, o.y - p.y, (o.z - p.z) * c - (o.x - p.x) * s)
    local.direction.set(d.x * c + d.z * s, d.y, d.z * c - d.x * s)
    if (local.intersectBox(CABIN, spot)) best = Math.min(best, spot.distanceTo(local.origin))
  }
  return best
}
