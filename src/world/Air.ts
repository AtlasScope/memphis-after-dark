/**
 * The sky over the city: aircraft of a recorded night at the same clock time, their lights and beams, the red
 * lights of masts and towers, hospital pads and the small airfields around. The airport itself loads when the
 * camera comes near.
 */
import { Vector2, Vector3, type Mesh, type PerspectiveCamera, type Ray } from 'three'
import { decodeApron } from './air/apron'
import { fillAround, type Around, type AroundState } from './air/around'
import { Fleet, type Posed } from './air/Fleet'
import { addDiscs, addLamps, addShades, axes, setAxes } from './air/lamps'
import { Lanes } from './air/lanes'
import { mastMesh } from './air/Masts'
import { DAY, decodeNight, type Flight } from './air/night'
import { archiveSeconds, infoFor, type NightIndex, type NightInfo } from './air/nights'
import { posed } from './air/pose'
import { Ramp } from './air/ramp'
import { describe, followable, rank } from './air/tell'
import { runwayLines, Traffic, type Craft } from './air/traffic'
import { Shades, Veils } from './air/Veils'
import { damp, smoothstep } from '../core/math'
import { G } from '../render/globals'
import { dazzle } from '../render/Lighting'
import { runwayChannel } from '../city/runway'
import { LightField } from '../render/Lights'
import type { AirfieldData } from '../workers/airfield.decode'
import type { CraftData } from '../workers/craft.decode'
import type { Airport } from './Airport'
import { gunzip } from './loader'
import type { Context, Followable, Frame, Pick, System } from './World'

/** Drop of a point below the plane of the camera, per square metre of distance: the curve of the earth. */
const BEND = 6.73e-8
const RAD = Math.PI / 180
const MANY = 1500
/** Middle of the airport, and how near the camera has to be before its ground movements are loaded. */
export const AIRPORT = { x: 7400, z: 11600, near: 9500 }
/** Models are fetched when an aircraft comes this close, in metres. */
const CLOSE = 7000
/** How far from the camera the work around parked aircraft is shown, and how many copies the fleet can hold. */
const REACH = { low: 550, medium: 900, high: 1400, ultra: 2200 } as const
const COPIES = { low: 768, medium: 1280, high: 2048, ultra: 3072 } as const
/** Top of the airport's own turning beacon: east, height, north. */
const BEACON = [7246.8, 58, -12064.7] as const

export class Air implements System {
  readonly name = 'air'
  index!: NightIndex
  traffic!: Traffic
  private ctx!: Context
  private lamps!: LightField
  private shown: NightInfo | null = null
  private asked = ''
  private swap = 0
  private crafts: readonly Craft[] = []
  private known = new Map<Flight, Followable>()
  private a = axes()
  private seam = 1
  fleet: Fleet | null = null
  airport: Airport | null = null
  private wanted = false
  private field = false
  private grounded = ''
  private pose: Posed = { model: 0, x: 0, y: 0, z: 0, heading: 0 }
  private lanes = new Lanes()
  private around: Around | null = null
  private fixed = new LightField(1700, false, true, 'runway')
  private masts: Mesh | null = null
  private lit = ''
  private veils = new Veils(160)
  private shades = new Shades(1600)
  private ramp: Ramp | null = null
  private size = new Vector2()
  /** False from the arrival of a file until a frame has been laid out with it. */
  private calm = false

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const r = await fetch(ctx.loader.base + 'air/nights.json')
    if (!r.ok) throw new Error(`${r.status} for the list of nights`)
    this.index = (await r.json()) as NightIndex
    this.traffic = new Traffic(runwayLines(this.index.strips))
    this.lamps = new LightField(ctx.quality.tier === 'low' ? 900 : MANY, true, true, 'runway')
    ctx.engine.scene.add(this.lamps.mesh, this.fixed.mesh, this.veils.mesh, this.shades.mesh)
    this.lanes.field.addTo(ctx.engine.scene)
    ctx.loader.add('air/lights.json', 3, async (r) => {
      this.around = (await r.json()) as Around
      this.masts = mastMesh(this.around)
      ctx.engine.scene.add(this.masts)
    })
    ctx.city.add(runwayChannel(ctx.city, this.index, { aloft: (ms) => this.aloft(ms) }))
    this.fetchNight()
  }

  /** Number of aircraft in the air, once the recording is there. */
  private aloft(ms: number): number | null {
    const n = this.traffic.night
    if (!n || this.shown !== infoFor(this.index, this.ctx.city.levers)) return null
    const t = archiveSeconds(ms)
    let count = 0
    for (const f of n.buckets[Math.floor(t / 300)]!) {
      if (t < (f.kind === 1 && f.event ? f.event : f.t0) || t > (f.kind === 0 && f.event ? f.event : f.t1)) continue
      count++
    }
    return count
  }

  /** Loads the night that fits the wind and weather, and swaps it in when it has arrived. */
  private fetchNight(): void {
    const info = infoFor(this.index, this.ctx.city.levers)
    if (info.date === this.asked) return
    this.asked = info.date
    const thin = this.ctx.quality.tier === 'low'
    this.ctx.loader.add(`air/${info.date}${thin ? '-s' : ''}.bin`, 1.5, async (r) => {
      const night = decodeNight(await gunzip(r), this.index.runways)
      if (this.asked !== info.date) return
      this.traffic.night = night
      this.traffic.apron = null
      this.ramp = null
      this.grounded = ''
      this.shown = info
      this.known.clear()
      this.swap = 0
      this.calm = false
    })
  }

  /** Models and ground movements come over the line only when somebody is near enough to see them. */
  private fetchNear(cam: Vector3): void {
    const { loader, pool, quality, engine } = this.ctx
    const night = this.traffic.night
    if (!night) return
    const here = Math.hypot(cam.x - AIRPORT.x, cam.z - AIRPORT.z) < AIRPORT.near
    if (!this.wanted && (here || this.crafts.some((c) => Math.hypot(c.x - cam.x, c.z - cam.y, -c.y - cam.z) < CLOSE))) {
      this.wanted = true
      loader.add('models/air.fleet.bin', 2, async (r) => {
        const data = await pool.run<CraftData>('craft', await r.arrayBuffer())
        this.fleet = new Fleet(data, COPIES[quality.tier], quality)
        engine.scene.add(this.fleet.mesh)
        this.staff()
      })
    }
    if (here && !this.field) {
      this.field = true
      loader.add('air/airfield.bin', 1.7, async (r) => {
        const code = import('./Airport')
        const data = await pool.run<AirfieldData>('airfield', await r.arrayBuffer())
        const { Airport } = await code
        this.airport = new Airport(this.ctx, data)
        this.traffic.surface = this.airport.surface
        this.staff()
      })
    }
    if (this.airport) this.airport.shown = Math.hypot(cam.x - AIRPORT.x, cam.z - AIRPORT.z) < AIRPORT.near * 1.4
    if (here && this.grounded !== night.date) {
      this.grounded = night.date
      loader.add(`air/${night.date}-ground.bin`, 1.8, async (r) => {
        const apron = decodeApron(await gunzip(r), night)
        if (this.traffic.night !== night) return
        this.traffic.apron = apron
        this.staff()
      })
    }
  }

  /** Vehicles go to work once stands, models and the ground they drive on are all there. */
  private staff(): void {
    this.calm = false
    const { apron } = this.traffic
    this.ramp = apron && this.fleet && this.airport ? new Ramp(this.airport.data, apron, this.fleet, this.airport.surface) : null
  }

  /** Lights that stay where they are only change when the day does. */
  private fix(f: Frame): void {
    if (!this.around) return
    const on = this.ctx.city.visible('runway')
    const dim = f.light.sun.altitude * RAD
    const s: AroundState = { dusk: dim < 0.045, dark: f.light.lamps > 0.4 || this.ctx.city.levers.weather === 'fog' }
    const key = `${on} ${s.dusk} ${s.dark}`
    if (key === this.lit) return
    this.lit = key
    if (on) fillAround(this.fixed, this.around, s, [BEACON])
    else {
      this.fixed.begin()
      this.fixed.end()
    }
  }

  beforePass(_camera: PerspectiveCamera, pass: 'main' | 'reflection'): void {
    if (this.fleet) this.fleet.pass = pass
  }

  update(f: Frame): void {
    this.fetchNight()
    const { city } = this.ctx
    const t = archiveSeconds(f.ms)
    const on = city.visible('runway') && this.traffic.night !== null
    this.swap = f.still ? 1 : damp(this.swap, 1, 2.2, f.dt)
    // The recorded day repeats at six in the evening; what is aloft then fades over.
    this.seam = smoothstep(0, 45, Math.min(t, DAY - t))
    this.crafts = on ? this.traffic.at(t) : []
    const steady = Math.abs(f.rate) > 2
    const cam = f.camera.position
    const { lamps, fleet, veils, shades } = this
    const dark = f.light.night
    const seconds = f.ms / 1000
    this.fetchNear(cam)
    this.fix(f)
    lamps.begin()
    fleet?.begin()
    veils.begin()
    shades.begin()
    for (const c of this.crafts) {
      const fade = this.swap * this.seam * this.edge(c, t)
      if (fade < 0.004) continue
      const a = setAxes(c, this.a)
      const far = Math.hypot(c.x - cam.x, c.z - cam.y, c.y + cam.z)
      addLamps(lamps, c, a, cam, { fade, steady, veils: far < 5000 ? veils : null, dark })
      if (!fleet) continue
      const p = posed(fleet, c, t, seconds, fade, this.pose)
      if (far > 2600) {
        fleet.add(p)
        continue
      }
      const info = fleet.infos[p.model]!
      const surface = this.traffic.surface
      if (surface && c.phase !== 'air' && far < 1100) {
        p.ground = surface(c.x, c.y)
        addShades(shades, c, info, p.ground, (0.75 + 0.25 * dark) * fade * (1 - smoothstep(800, 1100, far)))
      } else p.ground = undefined
      fleet.add(p)
      if ((p.blur ?? 0) > 0.6 && fade > 0.5 && (info.props || info.rotor)) addDiscs(veils, c, a, info, p.spin ?? 0)
    }
    if (this.airport && this.shown) this.airport.update(f, this.shown, t, lamps)
    if (this.ramp && on && this.airport?.shown) this.ramp.add({ t, cam, reach: REACH[this.ctx.quality.tier] * (f.still ? 1.3 : 1), lamps, shades, dark: f.light.lamps, steady })
    if (this.airport?.shown && fleet) this.socks(cam)
    lamps.end()
    fleet?.end()
    veils.end()
    shades.end()
    dazzle.stops = this.airport?.shown ? 2.1 * f.light.lamps * (1 - city.levers.outage) * this.airport.glare(f.camera) : 0
    this.ctx.engine.renderer.getDrawingBufferSize(this.size)
    this.lanes.update(this.traffic.night, t, on && G.uLens.value.w > 0.001, this.size)
    this.calm = this.traffic.night !== null
  }

  /** Wind cones turn with the wind the visitor has set, and droop when it dies down. */
  private socks(cam: Vector3): void {
    const { windFrom, windSpeed } = this.ctx.city.levers
    const model = this.fleet!.model('sock')
    if (model < 0) return
    for (const [e, n] of this.airport!.data.cones) {
      if (Math.hypot(e - cam.x, -n - cam.z) > 2500) continue
      this.fleet!.add({ model, x: e, y: this.airport!.surface(e, n), z: -n, heading: ((windFrom + 180) * Math.PI) / 180, flaps: 1 - smoothstep(0.5, 7.5, windSpeed) })
    }
  }

  /** Tracks begin and end where reception did; lights come and go softly there. */
  private edge(c: Craft, t: number): number {
    const f = c.flight
    if (c.visit) return 1
    return smoothstep(0, 9, t - f.t0) * smoothstep(0, 9, Math.max(f.t1, f.stay) - t)
  }

  pick(ray: Ray, pixel: number): Pick | null {
    let best: Pick | null = null
    let least = Infinity
    const p = new Vector3()
    for (const c of this.crafts) {
      const shape = c.flight.type
      p.set(c.x, c.z + 4, -c.y).sub(ray.origin)
      const flat = Math.hypot(p.x, p.z)
      p.y -= flat * flat * BEND
      const d = p.length()
      const angle = p.angleTo(ray.direction)
      const reach = Math.max(pixel * 14, (shape.cls === 'heavy' ? 26 : 16) / d)
      if (angle > reach || angle / reach > least) continue
      least = angle / reach
      const told = describe(c, this.shown!)
      best = { ...told, channel: 'runway', at: new Vector3(c.x, c.z + 4, -c.y), distance: d, follow: this.follow(c.flight) }
    }
    return best
  }

  private follow(f: Flight): Followable {
    let known = this.known.get(f)
    if (!known) this.known.set(f, (known = followable(f, this.traffic, this.shown!)))
    return known
  }

  settled(): boolean {
    return this.calm
  }

  followables(ms: number): Followable[] {
    const n = this.traffic.night
    if (!n) return []
    const t = archiveSeconds(ms)
    const list = n.buckets[Math.floor(t / 300)]!.filter((f) => t >= f.t0 && t <= f.t1)
    return list.sort((a, b) => rank(b, t) - rank(a, t) || a.index - b.index).map((f) => this.follow(f))
  }
}
