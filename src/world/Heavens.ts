/**
 * What moves above the city's glow: the planets, the space station, eleven thousand Starlink satellites, and the strings of
 * lights of May 2021. Everything has its true brightness, so from downtown hardly a satellite is to be seen. That is right,
 * and `showSatellites` lifts them out of the glow for whoever wants to know what is up there.
 */
import { AdditiveBlending, BufferAttribute, DynamicDrawUsage, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, InstancedInterleavedBuffer, InterleavedBufferAttribute, Matrix3, Mesh, ShaderMaterial, Vector2, Vector3, Vector4, type PerspectiveCamera, type Ray } from 'three'
import { clamp, damp, smoothstep } from '../core/math'
import { BEND_STEP, CHANGE_STEP, FALLEN, Fleet, FLOOR, RADIUS_STEP, RATE_STEP, SHAPE_STEP, Sheet, SLOWEST, stringsAt, STRINGS_GROUP, TINT_STEP, type StringOfLights } from '../geo/fleet'
import { CURVES, dimming, dot, EARTH, HERE, isLit, lookAt, magnitudeOf, MEASURED, placeOf, RAD, SHADE, stationAt, stationBasis, stationMagnitude, STRING, sunlightOn, turnAt, vantage, type Look, type Vantage, type Vec } from '../geo/orbits'
import { PLANET_BV, planets, type Planet } from '../geo/planets'
import { clouded, describePlanet, describeSatellite, describeStation, describeString, faintest, happenings, limitAt, planetsUp, rideSatellite, rideStation, skyGlow, stationNow, type Air, type PlanetUp, type Told } from '../city/space'
import { G, globals, SKY } from '../render/globals'
import { LAYER_REFLECT } from '../render/Shadows'
import frag from '../render/shaders/heavens.frag.glsl?raw'
import streak from '../render/shaders/heavens.streak.glsl?raw'
import beacon from '../render/shaders/heavens.beacon.vert.glsl?raw'
import swarm from '../render/shaders/heavens.swarm.vert.glsl?raw'
import { gunzip } from './loader'
import type { Context, Followable, Frame, Pick, System } from './World'
import type { Weather } from './Weather'

/** What the interface writes beside the switch while it is on. */
export const MADE_VISIBLE = 'made visible'

/** Illuminance of a light of magnitude zero, klx. */
const ZERO = 2.54e-9
/** Seven planets, the station, and the satellite somebody is looking along with. */
const BEACONS = 9
const STRIDE = 15
/** How bright the picture shows the faintest light the eye can see at night, on the scale of the exposed scene. */
const FAINT = 0.034
/** How fast lights gain on that as they get brighter, powers of ten for each magnitude: a camera would have 0.4. */
const RISE = 0.34
/** The share of it that the calm river gives back, before the waves take theirs. */
const MIRRORED = 0.5
/** Seconds of flight that a trail shows. */
const TRAIL = 5
/** How long one satellite is offered for looking along, milliseconds: about as long as it climbs. */
const SPELL = 120000
/** Drop of a point below the plane of the camera, per square metre of distance: the curve of the earth, as the app draws it. */
const BEND = 6.73e-8
/** Planets are named and followed at this distance, metres: far enough that no step of the camera shifts them. */
const FAR = 1e7
/** Kilometres in an astronomical unit, and the pace of the Earth on its way round the sun, metres a second. */
const AU = 149597871
const EARTH_PACE = 29785
/** Mean distances from the sun, astronomical units: the pace of a planet follows from it. */
const ORBITS: Record<Planet['name'], number> = { Mercury: 0.387, Venus: 0.723, Mars: 1.524, Jupiter: 5.203, Saturn: 9.537, Uranus: 19.19, Neptune: 30.07 }

type Quads = Mesh<InstancedBufferGeometry, ShaderMaterial>

/** Something in orbit that is watched or drawn by itself. */
interface Body {
  /** Kilometres in the frame of the orbits, or null when it does not exist. */
  place(ms: number): Vec | null
  /** In full sun, above the air. */
  magnitude(look: Look, v: Vantage, ms: number): number
  /** Which one of the fleet it is. */
  index?: number
}

const STATION: Body = { place: (ms) => (stationBasis(ms) ? stationAt(ms) : null), magnitude: stationMagnitude }

/** Kilometres from the centre of the Earth, in the frame of the orbits. */
function placeOfPlanet(p: Planet): Vec {
  const [ra, dec, r] = [p.ra * RAD, p.dec * RAD, p.distance * AU]
  return [r * Math.cos(dec) * Math.cos(ra), r * Math.cos(dec) * Math.sin(ra), r * Math.sin(dec)]
}

/** The colour of a star or planet by its index B-V, on the same scale as src/world/stars.ts. */
function tintOf(bv: number): Vec {
  const t = clamp((bv + 0.2) / 1.8)
  return [0.72 + 0.5 * t, 0.86 + 0.16 * Math.sin(t * Math.PI) - 0.1 * t, 1.25 - 0.8 * t]
}

const real = (x: number): string => (Number.isInteger(x) ? `${x}.0` : String(x))

/** What one frame needs to know. */
interface Scene {
  ms: number
  v: Vantage
  /** The camera, kilometres from downtown: east, up, south. */
  eye: Vec
  /** How far all satellites are made visible, and the one that is watched. */
  show: number
  regard: number
  /** Seconds that a trail reaches back, and that the shutter is open; negative when the clock runs backwards. */
  trail: number
  blur: number
}

export class Heavens implements System {
  readonly name = 'heavens'
  /** The satellites, once the snapshot has arrived. */
  fleet: Fleet | null = null
  private ctx!: Context
  private beacons!: Quads
  private lights = new InstancedInterleavedBuffer(new Float32Array(BEACONS * STRIDE), STRIDE)
  private swarm: Quads | null = null
  /** What the eye makes out, for the shaders: the limit, how bright the picture shows a light at the limit, and how fine its pixels are. */
  private eye = { value: new Vector3(4, 0, 1) }
  private least = 0
  private sheet: Sheet | null = null
  /** When the strings were last written to the sheet, and the days in the count of the fleet it was for. */
  private strung = { ms: NaN, days: NaN }
  private wanted = false
  private show = 0
  /** Which way the clock last went, and the trails on their swing round to it: 1 behind the satellites, -1 ahead of them. */
  private way = 1
  private drag = 1
  private ms = NaN
  /** Where the planets are, worked out every ten minutes. */
  private wander: { planet: Planet; at: Vec; light: Vec }[] = []
  private wanderAt = NaN
  private passing: { key: number; list: Followable[] } = { key: NaN, list: [] }
  private offered: { key: number; one: Followable[] } = { key: NaN, one: [] }
  /** What somebody looks along with: it is made visible where the eye alone would not see it. */
  private watched: Body | null = null
  private looked = false
  private regard = 0
  /** The satellites near enough to be up, by their number in the fleet, and the moment they were looked up for. */
  private found = new Uint16Array(3000)
  private near = { ms: NaN, count: 0 }

  /** Lifts the satellites to the brightness of the brightest stars, with short trails, or puts them back into the glow. */
  showSatellites(on: boolean): void {
    this.wanted = on
  }

  /** Whether they are being made visible; the picture must then say so. */
  get satellitesShown(): boolean {
    return this.wanted
  }

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    ctx.city.others.push(happenings)
    this.lights.setUsage(DynamicDrawUsage)
    this.beacons = this.quads(beacon, {})
    const g = this.beacons.geometry
    ;[['aHead', 4, 0] as const, ['aTail', 4, 4] as const, ['aLight', 4, 8] as const, ['aMade', 3, 12] as const].forEach(([name, size, at]) => g.setAttribute(name, new InterleavedBufferAttribute(this.lights, size, at)))
    g.instanceCount = BEACONS
    this.beacons.renderOrder = 513
    ctx.engine.scene.add(this.beacons)
    ctx.loader.add('space/starlink.bin', 3, async (r) => this.launch(new Fleet(await gunzip(r))))
  }

  /** One quad for each light, drawn like the stars: at the far end of the picture and behind the clouds. */
  private quads(vertex: string, uniforms: ShaderMaterial['uniforms'], defines: Record<string, string> = {}): Quads {
    const geometry = new InstancedBufferGeometry()
    geometry.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3))
    geometry.setIndex([0, 1, 2, 0, 2, 3])
    const sky = (this.ctx.engine.sky.stars.material as ShaderMaterial).uniforms
    const clouds = Object.fromEntries(['tCloudA', 'tCloudB', 'uCloudMix', 'uCloudDip'].map((n) => [n, sky[n]!]))
    const material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: streak + vertex,
      fragmentShader: frag,
      uniforms: { ...globals(...SKY, 'uPixel'), ...clouds, uEye: this.eye, ...uniforms },
      defines: { ...defines, RISE: real(RISE) },
      depthWrite: false,
      transparent: true,
      blending: AdditiveBlending,
    })
    const mesh = new Mesh(geometry, material)
    mesh.frustumCulled = false
    return mesh
  }

  private launch(fleet: Fleet): void {
    const sheet = new Sheet(fleet)
    const mesh = this.quads(
      swarm,
      {
        uTurn: { value: new Matrix3() },
        uHere: { value: new Vector3() },
        uSunward: { value: new Vector3() },
        uSunHere: { value: new Vector3() },
        uEra: { value: new Vector4() },
        uShare: { value: new Float32Array(6) },
        uTurned: { value: new Float32Array(6) },
        uMix: { value: new Float32Array(6) },
        uCurve: { value: CURVES.map((c) => new Vector4(...c)) },
        uMeasured: { value: MEASURED.map((m) => new Vector2(...m)) },
        uLost: { value: new Float32Array(SHADE.lost.flat()) },
        uLow: { value: [SHADE.low, SHADE.step] },
        uShow: { value: new Vector3() },
      },
      Object.fromEntries(Object.entries({ SLOWEST, RATE_STEP, CHANGE_STEP, BEND_STEP, SHAPE_STEP, TINT_STEP, FLOOR, RADIUS_STEP, FALLEN, EARTH, J2: 1.082616e-3 }).map(([k, v]) => [k, real(v)])),
    )
    mesh.material.defines['LOST'] = SHADE.lost.length
    const g = mesh.geometry
    g.setAttribute('aOrbit', new InstancedBufferAttribute(sheet.orbit, 4))
    g.setAttribute('aSeat', new InstancedBufferAttribute(sheet.seat, 4))
    g.setAttribute('aFine', new InstancedBufferAttribute(sheet.fine, 4))
    g.instanceCount = sheet.count
    mesh.renderOrder = 512
    mesh.visible = false
    this.ctx.engine.scene.add(mesh)
    this.fleet = fleet
    this.sheet = sheet
    this.swarm = mesh
  }

  update(f: Frame): void {
    this.ms = f.ms
    const ease = (value: number, goal: number) => {
      const next = f.still ? goal : damp(value, goal, 3.5, f.dt)
      return Math.abs(next - goal) < 0.003 ? goal : next
    }
    this.show = ease(this.show, this.wanted ? 1 : 0)
    // The camera asks for the place of what it watches before every frame; while the clock of the page stands still it need not.
    if (f.dt > 0 || this.looked) this.regard = ease(this.regard, this.looked ? 1 : 0)
    if (!this.regard) this.watched = null
    this.looked = false
    // When time flies they cross the sky in a blink: hundreds of flashes that say nothing.
    const slow = (1 - smoothstep(300, 1500, Math.abs(f.rate))) * this.seam(f.ms)
    // Trails keep their side while the clock stands still, and when somebody jumps to another hour.
    if (f.rate && slow) this.way = Math.sign(f.rate)
    this.drag = f.still ? this.way : damp(this.drag, this.way, 7, f.dt)
    // The shutter is open for a sixtieth of a second, in which a fast clock moves things on.
    const blur = f.still ? 0 : clamp(f.rate / 60, -8, 8)
    const { x, y, z } = f.camera.position
    this.adapt(f.ms, f.pixel)
    this.draw({ ms: f.ms, v: vantage(f.ms), eye: [x / 1000, y / 1000, z / 1000], show: this.show * slow, regard: this.regard * slow, trail: TRAIL * this.drag, blur })
  }

  /** Every six days the snapshot is read again from its start: they go out for a moment, instead of leaping all at once. */
  private seam(ms: number): number {
    return this.fleet ? smoothstep(0, 120, (this.fleet.span - Math.abs(this.fleet.era(ms).days)) * 86400) : 1
  }

  /** In the mirror of the river a dot covers more of the sky, and the waves spread it further: a part of its strength is enough. */
  beforePass(_: PerspectiveCamera, pass: 'main' | 'reflection'): void {
    this.eye.value.y = pass === 'main' ? this.least : MIRRORED * this.least
  }

  /** The eye in the sky of this hour. */
  private adapt(ms: number, pixel: number): void {
    const glow = skyGlow(ms, this.air)
    const limit = faintest(glow)
    const exposure = G.uExposure.value
    // A light at the limit stands out by a fifth from a bright sky; on a dark one it needs what a screen can show.
    this.least = Math.max(FAINT, 0.2 * 108 * glow * exposure)
    // Dots grow with the number of pixels, or they would vanish on a fine screen.
    this.eye.value.set(limit, this.least, clamp(this.ctx.engine.drawingSize.y / 900, 1, 2.4))
    // The stars follow the same rule, set for one of the second magnitude halfway up: their dots do the rest.
    const above = limit - 2.33
    const eye = this.least * 10 ** (RISE * above) * smoothstep(-0.7, 0.3, above)
    this.ctx.engine.sky.uniforms.uStarGain.value = Math.max(1, (eye * pixel * pixel * 10.2) / (ZERO * 10 ** (-0.4 * 2.33) * exposure))
  }

  private draw(s: Scene): void {
    const { ms, v } = s
    if (!(Math.abs(ms - this.wanderAt) < 600000)) {
      this.wanderAt = ms
      this.wander = planets(ms).map((planet) => {
        const flux = ZERO * 10 ** (-0.4 * planet.magnitude)
        const c = tintOf(PLANET_BV[planet.name])
        return { planet, at: placeOfPlanet(planet), light: [c[0] * flux, c[1] * flux, c[2] * flux] }
      })
    }
    const a = this.lights.array as Float32Array
    a.fill(0, 7 * STRIDE)
    let bright = false
    this.wander.forEach((w, i) => {
      const { dir } = lookAt(w.at, v.turn, s.eye)
      a.set([...dir, 0.08, ...dir, 0, ...w.light, 0, 0, 0, 0], i * STRIDE)
      if (dir[1] > 0 && w.planet.magnitude < -1.5) bright = true
    })
    if (this.orbiting(7, STATION, s, true) < -1.5) bright = true
    // The light of a satellite is drawn with the others; here it gets what makes it visible.
    if (this.watched && this.watched !== STATION) this.orbiting(8, this.watched, s, false)
    this.lights.needsUpdate = true
    // Calm water shows them too, but only the bright ones, and only against a dark sky.
    if (bright && v.sunHere[1] < -0.08) this.beacons.layers.enable(LAYER_REFLECT)
    else this.beacons.layers.disable(LAYER_REFLECT)
    this.drawSwarm(s)
  }

  /** Sets one light in orbit with the way it has come, and returns its magnitude above the air. */
  private orbiting(slot: number, body: Body, { ms, v, eye, show, regard, trail, blur }: Scene, own: boolean): number {
    const p = body.place(ms)
    const l = p && lookAt(p, v.turn, eye)
    if (!l || l.altitude < 0) return 99
    const sun = sunlightOn(p, v.sun)
    const full = body.magnitude(l, v, ms)
    const now = full - 2.5 * Math.log10(Math.max(1e-9, sun[1]))
    const clear = smoothstep(-0.3, 0.7, this.eye.value.x - now - dimming(l.altitude))
    const made = Math.max(own ? show : 0, body === this.watched ? regard * (1 - clear * (1 - show)) : 0)
    const back = trail * made + blur
    const before = back ? body.place(ms - back * 1000) : null
    const tail = before ? lookAt(before, turnAt(ms - back * 1000), eye).dir : l.dir
    const flux = own ? 0.97 * ZERO * 10 ** (-0.4 * full) : 0
    // Made visible, it glows red on its way into the shadow of the Earth and stays as a faint blue spark, as in the shader of the satellites.
    const [r, g, b] = sun.map((x) => Math.max(x, 1e-6)) as Vec
    const dark = smoothstep(8, 13, -2.5 * Math.log10(g))
    const spark = [r, g, b].map((x, k) => made * (1.5 * [1, 0.9, 0.72][k]! * r ** 0.25 * (x / r) ** 0.625 + [0.14, 0.24, 0.5][k]! * dark))
    ;(this.lights.array as Float32Array).set([...l.dir, 0, ...tail, made * 1.7, flux * sun[0], flux * sun[1], 0.9 * flux * sun[2], back ? clamp(blur / back) : 0, ...spark], slot * STRIDE)
    return now
  }

  private drawSwarm({ ms, v, eye, show, trail, blur }: Scene): void {
    const { swarm, fleet, sheet } = this
    if (!swarm || !fleet || !sheet) return
    const era = fleet.era(ms)
    const strings = stringsAt(ms).length > 0
    // By day the sky outshines them, deep in the night all are in the shadow of the Earth.
    const sun = v.sunHere[1]
    swarm.visible = era.total > 0 && (show > 0 || (sun < -0.03 && sun > -0.62))
    if (!swarm.visible) return
    if (strings && !(Math.abs(ms - this.strung.ms) < 10800000 && Math.abs(era.days - this.strung.days) < 1)) {
      this.strung = { ms, days: era.days }
      sheet.strings(ms, era.days)
      for (const name of ['aOrbit', 'aSeat', 'aFine']) {
        const attribute = swarm.geometry.getAttribute(name) as InstancedBufferAttribute
        attribute.addUpdateRange(sheet.first * 4, (sheet.count - sheet.first) * 4)
        attribute.needsUpdate = true
      }
    }
    const u = swarm.material.uniforms
    ;(u['uTurn']!.value as Matrix3).set(...v.turn[0], ...v.turn[1], ...v.turn[2])
    ;(u['uHere']!.value as Vector3).set(HERE[0] + eye[0], HERE[1] + eye[1], HERE[2] + eye[2])
    ;(u['uSunward']!.value as Vector3).set(...v.sun)
    ;(u['uSunHere']!.value as Vector3).set(...v.sunHere)
    ;(u['uEra']!.value as Vector4).set(era.days, (SLOWEST * era.days) % 1, era.lift, era.actual ? 1 : 0)
    const share = u['uShare']!.value as Float32Array
    share.set(era.share)
    share[STRINGS_GROUP] = strings ? 1 : 0
    ;(u['uTurned']!.value as Float32Array).set(era.turned)
    ;(u['uMix']!.value as Float32Array).set(era.mix)
    ;(u['uShow']!.value as Vector3).set(show, trail, blur)
  }

  /** What stands between the eye and the sky at the moment. */
  private get air(): Air {
    return { outage: G.uOutage.value, cover: this.ctx.world?.get<Weather>('weather')?.air?.cover ?? 0 }
  }

  pick(ray: Ray, pixel: number): Pick | null {
    const { ms, fleet, found, watched } = this
    const d: Vec = [ray.direction.x, ray.direction.y, ray.direction.z]
    if (!(d[1] > 0.005) || Number.isNaN(ms)) return null
    const eye: Vec = [ray.origin.x / 1000, ray.origin.y / 1000, ray.origin.z / 1000]
    const v = vantage(ms)
    const { air } = this
    const limit = limitAt(ms, air)
    const through = !clouded(air)
    const shown = through && this.show > 0.5
    // The further off, the less it was meant; the bright ones may be missed by a little more.
    let least = Math.cos(Math.max(pixel * 16, 0.004))
    let name: (() => Told & { follow: Followable }) | null = null
    const nearer = (dir: Readonly<Vec>, reach = 1) => {
      const c = 1 - (1 - dot(dir, d)) / (reach * reach)
      if (c <= least) return false
      least = c
      return true
    }
    if (fleet) {
      const era = fleet.era(ms)
      const n = shown || watched || (through && v.sunHere[1] < -0.03) ? this.nearby(ms, fleet) : 0
      for (let k = 0; k < n; k++) {
        const i = found[k]!
        const p = fleet.placeOf(i, era)
        const l = lookAt(p, v.turn, eye)
        if (dot(l.dir, d) <= least) continue
        const seen = through && isLit(p, v.sun) && magnitudeOf(fleet.modelOf(i, era), l, v) + fleet.tint[i]! + dimming(l.altitude) < limit
        if ((shown || seen || watched?.index === i) && nearer(l.dir)) name = () => ({ ...describeSatellite(ms, fleet, i, limit), follow: this.satellite(ms, i) })
      }
      for (const s of stringsAt(ms))
        for (let i = 0; i < s.count; i++) {
          const p = placeOf(s.orbit(i, ms), 0)
          const l = lookAt(p, v.turn, eye)
          const seen = through && isLit(p, v.sun) && magnitudeOf(STRING, l, v) + dimming(l.altitude) < limit
          if (l.altitude > 0 && (shown || seen) && nearer(l.dir)) name = () => ({ ...describeString(s), follow: this.string(s, i) })
        }
    }
    if (through)
      for (const p of planetsUp(ms, limit)) {
        const w = p.visible && this.wander.find((x) => x.planet.name === p.planet.name)
        if (w && nearer(lookAt(w.at, v.turn, eye).dir, 2)) name = () => ({ ...describePlanet(p), follow: this.planet(p) })
      }
    const station = stationNow(ms, limit)
    if (station && station.altitude > 0 && (shown || watched === STATION || (through && station.visible)) && nearer(lookAt(stationAt(ms), v.turn, eye).dir, 2)) name = () => ({ ...describeStation(station), follow: this.station(ms) })
    if (!name) return null
    const { follow, ...told } = name()
    const q = follow.pose(ms)
    // Anything else under the pointer is nearer than this.
    return { ...told, at: q ? new Vector3(q.x, q.y, q.z) : ray.at(FAR, new Vector3()), distance: FAR, follow }
  }

  /** Looking through eleven thousand takes a millisecond, and in ten seconds they come no more than half a degree nearer. */
  private nearby(ms: number, fleet: Fleet): number {
    if (!(Math.abs(ms - this.near.ms) < 10000)) this.near = { ms, count: fleet.near(ms, 0.43, this.found) }
    return this.near.count
  }

  /**
   * The station and the strings of May 2021 while they are up, and one satellite in good view: a new one every two minutes.
   * None behind closed clouds.
   */
  followables(ms: number): Followable[] {
    if (clouded(this.air)) return []
    const now = Math.floor(ms / 10000)
    if (this.passing.key !== now) {
      const up = (p: Vec) => lookAt(p, turnAt(ms)).altitude > 5
      const list = stringsAt(ms).filter((s) => up(placeOf(s.orbit(0, ms), 0))).map((s) => this.string(s, 0))
      if (stationBasis(ms) && up(stationAt(ms))) list.unshift(this.station(ms))
      this.passing = { key: now, list }
    }
    const spell = Math.floor(ms / SPELL)
    if (this.fleet && this.offered.key !== spell) this.offered = { key: spell, one: this.offer(spell * SPELL, this.fleet) }
    return [...this.passing.list, ...this.offered.one]
  }

  /** The satellite that will be highest at the end of a spell, one in sunlight if there is any. */
  private offer(ms: number, fleet: Fleet): Followable[] {
    const later = ms + SPELL
    const v = vantage(later)
    const high = new Uint16Array(600)
    const n = fleet.near(later, 0.12, high)
    const rank: [i: number, score: number][] = []
    for (const i of high.subarray(0, n)) {
      const p = fleet.placeOf(i, fleet.era(later))
      rank.push([i, lookAt(p, v.turn).altitude + (isLit(p, v.sun) ? 40 : 0)])
    }
    const best = rank.sort((a, b) => b[1] - a[1]).find(([i]) => lookAt(fleet.placeOf(i, fleet.era(ms)), turnAt(ms)).altitude > 8)
    return best ? [this.satellite(ms, best[0])] : []
  }

  private station(ms: number): Followable {
    return this.skyward('station', rideStation(ms, limitAt(ms, this.air)), 109, STATION)
  }

  private satellite(ms: number, i: number): Followable {
    const fleet = this.fleet!
    // Where the snapshot is read again from its start, another one stands at this number's place.
    const { turns } = fleet.era(ms)
    const place = (t: number) => (fleet.era(t).turns === turns ? fleet.placeOf(i, fleet.era(t)) : null)
    const magnitude = (l: Look, v: Vantage, t: number) => magnitudeOf(fleet.modelOf(i, fleet.era(t)), l, v) + fleet.tint[i]!
    return this.skyward(`starlink-${fleet.number[i]}`, rideSatellite(ms, fleet, i, limitAt(ms, this.air)), 30, { place, magnitude, index: i })
  }

  private string(s: StringOfLights, i: number): Followable {
    const place = (t: number) => (t > s.from && t < s.until ? placeOf(s.orbit(i, t), 0) : null)
    return this.skyward(`string-${s.launch}`, describeString(s), 9, { place, magnitude: (l, v) => magnitudeOf(STRING, l, v) })
  }

  private planet(p: PlanetUp): Followable {
    const at = placeOfPlanet(p.planet)
    return this.skyward(`planet-${p.planet.name.toLowerCase()}`, describePlanet(p), 1, { place: () => at, magnitude: () => p.planet.magnitude }, EARTH_PACE / Math.sqrt(ORBITS[p.planet.name]))
  }

  /**
   * Something in the sky as the app handles it: metres from downtown, lifted by what distant things sink on the page. For a
   * planet `pace` is its speed round the sun; it shines or it does not, nothing is added to it.
   */
  private skyward(id: string, told: Told, length: number, body: Body, pace?: number): Followable {
    const at = (ms: number): Vec | null => {
      const p = body.place(ms)
      const l = p && lookAt(p, turnAt(ms))
      if (!l || l.altitude < 0) return null
      const r = Math.min(l.range * 1000, FAR)
      return [l.dir[0] * r, l.dir[1] * r, l.dir[2] * r]
    }
    return {
      id,
      channel: 'runway',
      ...told,
      length,
      pose: (ms) => {
        const a = at(ms)
        if (!a) return null
        const b = at(ms - 500) ?? a
        const speed: Vec = [2 * (a[0] - b[0]), 2 * (a[1] - b[1]), 2 * (a[2] - b[2])]
        return { x: a[0], y: a[1] + BEND * (a[0] ** 2 + a[2] ** 2), z: a[2], heading: Math.atan2(speed[0], -speed[2]), speed: pace ?? Math.hypot(...speed) }
      },
      gaze: (ms, { east, north, up }) => {
        const p = body.place(ms)
        const l = p && lookAt(p, turnAt(ms), [east / 1000, up / 1000, -north / 1000])
        if (!l || l.altitude < 0) return null
        if (pace === undefined) {
          this.watched = body
          this.looked = true
        }
        return { yaw: l.azimuth * RAD, pitch: l.altitude * RAD }
      },
    }
  }
}
