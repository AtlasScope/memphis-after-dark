/**
 * Everything that floats: tows, harbour tugs, moored fleets, excursion boats, buoys and docks. Boats replay recorded AIS days
 * (src/sim/river.ts); hulls are drawn in one call (vessels/Fleet.ts), their lights in another.
 */
import { Vector3, type PerspectiveCamera, type Ray } from 'three'
import { openingMoment } from '../city/evening'
import { riverChannel } from '../city/river'
import { usualStage } from '../city/stage'
import { damp, saturate, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { G } from '../render/globals'
import { LightField, TINT } from '../render/Lights'
import { PITCH } from '../sim/tow'
import { fix, Traffic, type Boat, type Choice, type DayFile, type RiverIndex } from '../sim/river'
import type { FleetData } from '../workers/fleet.decode'
import { Extras, type Dredge } from './vessels/extras'
import { Fleet } from './vessels/Fleet'
import { Flow } from './vessels/flow'
import { Landing, type Standing } from './vessels/Landing'
import { floods, moored, running, type Duty } from './vessels/lamps'
import { Names } from './vessels/names'
import { Searchlights } from './vessels/search'
import { describe, describeRaft, worksHere } from './vessels/tell'
import { Yard, type Afloat, type Hull, type Spot } from './vessels/Yard'
import { gunzip } from './loader'
import type { River } from './River'
import { Wakes, type WakeSource } from './Wakes'
import type { Context, Followable, Frame, Pick, System } from './World'

const RAD = Math.PI / 180
/** Farther away, metres, a flag is only a pixel or two. */
const FLAGS = 1500
/** East, north and reach of the bridges, which carry their own navigation lights. */
const BRIDGES = [
  [-150, 897, 420],
  [-1500, -1800, 620],
] as const

export class Vessels implements System {
  readonly name = 'vessels'
  traffic!: Traffic
  /** What is on the river now, nearest first. */
  afloat: Afloat[] = []
  choice!: Choice
  /** River stage the boats sail on: the recorded one until somebody moves the lever. */
  stage = 0
  changed = false
  private ms = 0
  private ctx!: Context
  private fleet!: Fleet
  private yard!: Yard
  private names!: Names
  private lamps!: LightField
  private wakes!: Wakes
  private search!: Searchlights
  private extras!: Extras
  private flow!: Flow
  private landing!: Landing
  private dredge: Dredge | null = null
  private asked = new Map<string, { wait: number; again: number }>()
  private leaving: { day: string; closed: boolean } | null = null
  private shown: { day: string; closed: boolean } | null = null
  private swap = 1
  private river: River | undefined

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const { loader, pool, quality } = ctx
    const r = await fetch(loader.base + 'river/index.json')
    if (!r.ok) throw new Error(`${r.status} for the river days`)
    const index = (await r.json()) as RiverIndex
    this.river = ctx.world?.get<River>('river')
    this.traffic = new Traffic(index, this.river && ((stage) => this.river!.speedAt(stage)))
    const data = await new Promise<FleetData>((ok) => loader.add('models/vessels.bin', 1, async (a) => ok(await pool.run<FleetData>('fleet', await a.arrayBuffer()))))
    this.names = new Names(quality.tier === 'low')
    this.fleet = new Fleet(data, 4096, { highShadows: quality.highShadows, detail: quality.detail, names: this.names.texture })
    this.yard = new Yard(this.fleet, this.names, index, data.head)
    this.lamps = new LightField(2400, true, true, 'river')
    this.wakes = new Wakes(quality.tier === 'low' || quality.tier === 'medium' ? 1024 : 2048)
    const { uniforms } = ctx.engine.water
    uniforms['tWake']!.value = this.wakes.target.texture
    uniforms['uWakeTiles']!.value = this.wakes.tiles
    this.search = new Searchlights(this.traffic, this.fleet)
    const level = (e: number, n: number) => this.levelAt(e, n)
    this.extras = new Extras(this.yard, this.fleet, this.traffic, level, this.names)
    this.flow = new Flow(this.traffic, level, ctx.engine.scene)
    this.landing = new Landing(this.yard, this.fleet, this.names, index.landings, level)
    ctx.engine.scene.add(this.fleet.mesh, this.lamps.mesh, this.search.mesh)
    // Without the river itself (while working on boats alone) a straight line stands in for the measured flow.
    this.join()
  }

  /** Once at the start and again with every recorded day that arrives: until then the tape has only a guess for its hours. */
  private join(): void {
    const { city } = this.ctx
    city.add(riverChannel(city, { traffic: this.traffic, discharge: (ft) => this.river?.dischargeAt(ft) ?? 3e5 + 19000 * ft, need: (day) => void this.need(day) }))
  }

  levelAt(east: number, north: number): number {
    return this.river?.levelAt(east, north) ?? G.uWaterLevel.value
  }

  /**
   * Fetches a recorded day. The loader gives up after a second without a connection, so a day that has not come is asked for again,
   * each time after a longer wait: a slow download must be able to finish.
   */
  private need(day: string): boolean {
    if (this.traffic.days.has(day)) return true
    const asked = this.asked.get(day)
    const now = performance.now()
    if (!asked || now > asked.again) {
      const wait = asked ? asked.wait * 3 : 15000
      this.asked.set(day, { wait, again: now + wait })
      const entry = this.traffic.index.days.find((d) => d.day === day)!
      this.ctx.loader.add(`river/${entry.file}`, 1, async (r) => {
        const file = JSON.parse(new TextDecoder().decode(await gunzip(r))) as DayFile
        if (this.traffic.days.has(day)) return
        this.traffic.put(file)
        this.join()
      })
    }
    return false
  }

  settled(): boolean {
    return !!this.choice && this.traffic.days.has(this.choice.entry.day)
  }

  update(f: Frame): void {
    const { city } = this.ctx
    const { levers } = city
    this.choice = this.traffic.choose(f.ms, levers.riverClosed, openingMoment, usualStage)
    const ready = this.need(this.choice.entry.day)
    const known = this.choice.entry.stage
    // A few feet between the recorded day and the scene's own date are left out; moving the lever counts in full.
    const now = city.stageFt(f.ms)
    this.changed = levers.stage !== null || Math.abs(now - known) > 9
    const goal = this.changed ? now : known
    this.stage = f.still || !this.shown ? goal : damp(this.stage, goal, 5, f.dt)

    const want = { day: this.choice.entry.day, closed: levers.riverClosed }
    if (ready && (this.shown?.day !== want.day || this.shown.closed !== want.closed)) {
      this.leaving = this.shown
      this.shown = want
      this.swap = this.leaving ? 0 : 1
    }
    this.swap = f.still ? 1 : saturate(this.swap + f.dt / 1.5)
    if (this.swap === 1) this.leaving = null

    this.ms = f.ms
    const eye = f.camera.position
    const lit = f.light.lamps
    // For everything that sways and drifts: a day long, begun again at noon in Memphis, when the recordings change as well.
    const seconds = (((f.ms / 1000 + 21600) % 86400) + 86400) % 86400
    this.names.tidy()
    this.fleet.begin()
    this.lamps.begin()
    this.wakes.begin(f.camera)
    this.afloat = []
    const on = city.visible('river')
    if (this.shown && on) this.sail(this.choice, this.swap, eye, lit, seconds)
    if (this.leaving && on) this.sail(this.traffic.choose(f.ms, this.leaving.closed, openingMoment, usualStage), 1 - this.swap, eye, lit, seconds)
    this.afloat.sort((a, b) => a.away - b.away)
    this.still(eye, lit, seconds)
    this.extras.anglers(seconds, now, smoothstep(-3, 1, f.light.sun.altitude))
    this.extras.driftwood(seconds, now, (this.river?.speedAt(now) ?? 6) * 0.3048)
    // On the day of the lowest water the dredge and the far end of her pipe are in the recording.
    const digger = this.afloat.find((a) => a.boat.raw.model === 'dredge')
    const outlet = this.afloat.find((a) => a.boat.raw.model === 'pontoon')
    if (digger && outlet) this.extras.pipe(digger.spot, outlet.spot, seconds, lit, Math.min(digger.boat.fade, outlet.boat.fade))
    this.dredge = levers.riverClosed || outlet ? null : this.extras.dredge(seconds, now, lit)
    if (this.dredge && lit > 0) floods(this.lamps, this.dredge.spot, 1, this.fleet.about(this.fleet.model('dredge')), lit * this.dredge.fade)
    this.churn(eye, lit)
    this.sweep(f.light.sun.altitude)
    this.fleet.end()
    this.lamps.end()
    this.lamps.mesh.visible = lit > 0
    this.flow.update(f.ms, f.rate, this.afloat, this.stage, (this.river?.speedAt(now) ?? 5) * 0.3048, this.ctx.engine.renderer)
  }

  private sail(choice: Choice, share: number, eye: Vector3, lit: number, seconds: number): void {
    const boats = this.traffic.boats(choice, this.stage) ?? []
    for (const boat of boats) {
      const hull = this.hullOf(boat)
      const spot = this.yard.spot(hull, boat.at, this.levelAt(boat.at.e, boat.at.n))
      const mid = (hull.ahead - hull.astern) / 2
      const away = Math.max(1, Math.hypot(spot.x + spot.sin * mid - eye.x, spot.y - eye.y, spot.z - spot.cos * mid - eye.z) - (hull.ahead + hull.astern) / 2)
      // The dredge is either at home or out at the bar.
      const fade = boat.fade * share * (boat.raw.model === 'dredge' && !worksHere(boat) ? 1 - this.extras.digging(this.ctx.city.stageFt(this.ms)) : 1)
      if (fade <= 0) continue
      const speed = Math.hypot(boat.at.ve - boat.at.ce, boat.at.vn - boat.at.cn)
      this.yard.boat(hull, spot, fade, lit, seconds, speed, away < 1500, boat.track.through(boat.t))
      if (away < 700 && hull.riders) this.yard.riders(hull, spot, fade * aboard(boat), lit)
      if (away < FLAGS) this.yard.flag(hull.model, spot, boat.raw.scale, hull.seed, boat.at.ve, boat.at.vn, seconds, fade, lit)
      this.yard.tow(hull, spot, fade * boat.load, lit, away < 420)
      if (lit > 0 && away < 16000) {
        const info = this.fleet.about(hull.model)
        // Running lights belong to the time between sunset and sunrise.
        if (away < 9000) running(this.lamps, hull, spot, info, duty(boat, hull), fade * saturate(lit * 12), boat.load)
        floods(this.lamps, spot, boat.raw.scale, info, fade * lit, away < 700 ? 0 : away < 3000 ? 0.5 : 1)
      }
      if (share >= 0.5) this.afloat.push({ boat, hull, spot, away })
    }
  }

  private hullOf({ day, raw }: Boat): Hull {
    return this.yard.hull({ raw }, day.whole[day.vessels.indexOf(raw)]!, this.stage)
  }

  /** Wakes of the boats around the camera, and the light of their decks on the water. */
  private churn(eye: Vector3, lit: number): void {
    let room = 10
    for (const { boat, hull, away } of this.afloat) {
      if (away > 5000 || room <= 0) break
      const { at, raw } = boat
      if (raw.model === 'pontoon') continue
      room--
      const seed = hull.seed
      // A boat that lies still over the ground has her engines idling.
      const works = raw.kind === 'dredge' ? 0 : smoothstep(0.05, 0.6, Math.hypot(at.ve, at.vn))
      const speed = Math.hypot(at.ve - at.ce, at.vn - at.cn)
      const source: WakeSource = {
        where: (ago, out) => void this.traffic.place(boat, ago, this.stage, out, seed),
        ahead: 2 - hull.astern - hull.antenna,
        half: hull.width / 2,
        speed,
        engine: works * (raw.kind === 'towboat' ? (raw.way > 0 ? 1.15 : 0.95) : raw.kind === 'harbour' ? 0.8 : 0.5),
        long: hull.length - 4,
        clock: boat.t,
        fade: boat.fade,
        wheels: true,
      }
      this.wakes.add(source, eye)
      this.wakes.add({ ...source, ahead: hull.ahead - hull.antenna, half: hull.half, engine: hull.tow ? hull.length + 1000 * hull.tow.gaps : 0, long: hull.ahead + hull.astern, wheels: false }, eye)
    }
    if (lit <= 0) return
    for (const { boat, hull, spot, away } of this.afloat.slice(0, 3)) {
      if (away > 1500) break
      this.wakes.shine(spot.x, spot.z, away)
      const scale = boat.raw.scale
      for (const [x, y, z, power, tint, , fx, fz] of this.fleet.about(hull.model).lamps) {
        // Decks further up keep most of their light to themselves.
        if (y! > 7.5 || fx || fz) continue
        this.wakes.lamp(
          spot.x - spot.sin * z! * scale + spot.cos * x! * scale,
          spot.z + spot.cos * z! * scale + spot.sin * x! * scale,
          y! * scale,
          power! * 0.42 * (y! > 4.2 ? 0.4 : 1),
          tint !== 0,
          boat.fade * lit,
        )
      }
    }
  }

  /** Searchlights of the nearest tows, and the ones that lie on the wheelhouse roof unlit. */
  private sweep(sun: number): void {
    this.search.begin()
    for (const a of this.afloat.slice(0, 6)) {
      if (a.away > 7000) break
      this.search.add(this.lamps, a, this.fleet.about(a.hull.model), this.stage, this.levelAt(a.boat.at.e, a.boat.at.n), sun)
    }
    this.search.end()
  }

  /** What stays in its place: rafts, docks, the riverboats' landing, buoys. */
  private still(eye: Vector3, lit: number, seconds: number): void {
    const { index } = this.traffic
    const near = (s: Spot) => Math.hypot(s.x - eye.x, s.z - eye.z) < FLAGS
    index.fleets.forEach(([, e, n], k) => {
      const level = this.levelAt(e, n)
      const s = this.yard.raft(k, level, lit, Math.sin(seconds / 47 + k * 1.7) + 0.6 * Math.sin(seconds / 19 + k))
      if (lit > 0) moored(this.lamps, s.x, level + 4.4, s.z, s.h, s.long, s.wide, lit)
    })
    index.docks.forEach(([model, e, n, heading, scale], k) => this.dock(model, e, n, heading * RAD, scale, k, lit, eye))
    // A boat lies at her berth unless the recording shows her under way or somewhere else.
    const out = new Map<string, number>()
    for (const { boat } of this.afloat) if (boat.raw.name) out.set(boat.raw.name.toLowerCase(), boat.fade)
    this.landing.draw(this.choice.day, out, this.lamps, lit, eye, seconds, FLAGS)
    if (!out.has('kankakee')) {
      const spot = this.dock('tender', 838, 1575, 50 * RAD, 1, 3, lit, eye)
      if (near(spot)) this.yard.flag(this.fleet.model('tender'), spot, 1, 5, 0, 0, seconds, 1, lit)
    }
    // Lights on the bank mark the crossings; the ones on the bridges belong to the bridges.
    if (lit > 0)
      index.lights.forEach(([e, n, color, , period], k) => {
        if (BRIDGES.some(([x, y, r]) => Math.hypot(e - x, n - y) < r)) return
        const every = typeof period === 'number' ? period : 4
        this.lamps.add({
          x: e,
          y: this.levelAt(e, n) + 9,
          z: -n,
          size: 0.14,
          color: color === 'r' ? TINT.red : color === 'g' ? TINT.green : TINT.white,
          candela: 90 * lit,
          period: every,
          duty: 0.22,
          phase: hash01(k, 55),
        })
      })
    // Buoys lean with the current and nod in it.
    const speed = 1.05 * (0.6 + 0.012 * Math.max(-12, this.stage + 12))
    index.buoys.forEach(([e, n, color], k) => {
      const { s } = this.traffic.channel.project(e, n)
      const [ue, un] = this.traffic.channel.along(s)
      const nod = Math.sin(seconds * 1.9 + k * 2.1) * 0.05 + Math.sin(seconds * 0.7 + k) * 0.07
      this.yard.fixed(color === 'r' ? 'buoy_red' : 'buoy_green', e, this.levelAt(e, n) - 0.12, -n, Math.atan2(-ue, -un), {
        pitch: -(0.32 * speed + nod),
        roll: Math.sin(seconds * 1.3 + k * 3) * 0.05,
        seed: hash01(k, 77),
      })
    })
  }

  private dock(model: string, e: number, n: number, h: number, scale: number, k: number, lit: number, eye: Vector3): Spot {
    const spot: Spot = { x: e, y: this.levelAt(e, n), z: -n, h, sin: Math.sin(h), cos: Math.cos(h) }
    this.yard.fixed(model, e, spot.y, -n, h, { scale, seed: hash01(k, 301), lit })
    if (lit > 0 && Math.hypot(e - eye.x, -n - eye.z) < 6000) floods(this.lamps, spot, scale, this.fleet.about(this.fleet.model(model)), lit, 0, true)
    return spot
  }

  beforePass(_camera: PerspectiveCamera, pass: 'main' | 'reflection'): void {
    this.fleet.beforePass(pass)
    if (pass === 'main') this.wakes.render(this.ctx.engine.renderer)
  }

  /** The boat, tow or raft a ray meets first; far ones have a margin of a few pixels. */
  pick(ray: Ray, pixel: number): Pick | null {
    let best: Pick | null = null
    const meet = (spot: Spot, box: Box, away: number): number | null => {
      const near = through(ray, spot, box, away * pixel * 7)
      return near !== null && (!best || near < best.distance) ? near : null
    }
    for (const a of this.afloat) {
      const { hull } = a
      // The boat itself is high and narrow, the barges low and wide.
      const near = meet(a.spot, [hull.width / 2, 13, -hull.astern, hull.length / 2], a.away) ?? (hull.tow && meet(a.spot, [hull.half, 5.5, hull.length / 2, hull.ahead], a.away))
      if (near !== null) best = { ...describe(a.boat, hull, this.choice, this.changed), channel: 'river', at: ray.at(near, new Vector3()), distance: near, follow: this.follow(a) }
    }
    for (const s of this.standing()) {
      const near = meet(s.spot, s.box, Math.hypot(s.spot.x - ray.origin.x, s.spot.z - ray.origin.z))
      if (near !== null) best = { title: s.title, detail: s.detail, basis: s.basis, channel: 'river', at: ray.at(near, new Vector3()), distance: near }
    }
    return best
  }

  /** What lies still and can be asked about. */
  private standing(): Standing[] {
    const { index } = this.traffic
    const place = (e: number, n: number, h: number): Spot => ({ x: e, y: this.levelAt(e, n), z: -n, h, sin: Math.sin(h), cos: Math.cos(h) })
    const list: Standing[] = index.fleets.map(([owner, e, n, heading, rows, abreast, kind]) => {
      const [long, wide] = PITCH[kind]
      return { spot: place(e, n, heading * RAD), box: [(abreast * wide) / 2, 5, (-rows * long) / 2, (rows * long) / 2], ...describeRaft(owner, rows * abreast, kind) }
    })
    const out = new Set(this.afloat.map((a) => a.boat.raw.name?.toLowerCase()))
    list.push(...this.landing.standing(this.choice.day, out))
    if (!out.has('kankakee'))
      list.push({
        spot: place(838, 1575, 50 * RAD),
        box: [4, 9, -12, 12],
        title: 'Kankakee',
        detail: 'Coast Guard buoy tender at her dock on Mud Island. She keeps the buoys of the Lower Mississippi in their places.',
        basis: 'reconstructed',
      })
    if (this.dredge)
      list.push({
        spot: this.dredge.spot,
        box: [11, 16, -54, 54],
        title: 'Hurley',
        detail:
          'When the river falls this far, the Corps of Engineers cuts its bars open. The dredge Hurley was recorded at this one on October 17, 2023, the day of the lowest water ever measured here.',
        basis: 'simulated',
      })
    return list
  }

  private follow(a: Afloat): Followable {
    const { boat, hull } = a
    const told = describe(boat, hull, this.choice, this.changed)
    const k = boat.day.vessels.indexOf(boat.raw)
    return {
      id: `river-${boat.id}`,
      channel: 'river',
      ...told,
      length: hull.ahead + hull.astern,
      pose: (ms) => {
        const choice = this.traffic.choose(ms, this.ctx.city.levers.riverClosed, openingMoment, usualStage)
        const now = choice.entry.day === boat.day.entry.day ? this.traffic.boats(choice, this.stage, k)?.[0] : undefined
        if (!now) return null
        const own = this.hullOf(now)
        const { at } = now
        const s = this.yard.spot(own, at, this.levelAt(at.e, at.n))
        const mid = (own.ahead - own.astern) / 2
        return { x: s.x + s.sin * mid, y: s.y + 4, z: s.z - s.cos * mid, heading: at.h, speed: Math.hypot(at.ve, at.vn) }
      },
    }
  }

  followables(): Followable[] {
    return this.afloat
      .filter((a) => a.boat.fade > 0.5 && a.boat.raw.model !== 'pontoon' && (a.boat.raw.way !== 0 || Math.hypot(a.boat.at.ve, a.boat.at.vn) > 0.6 || worksHere(a.boat)))
      .sort((a, b) => rank(b) - rank(a))
      .map((a) => this.follow(a))
  }
}

/** What a boat is doing: one that has not moved for ten minutes and has no barges to hold lies at a dock or against a fleet. */
function duty(boat: Boat, hull: Hull): Duty {
  const { track, t, raw } = boat
  if (raw.model === 'pontoon') return 'moored'
  if (worksHere(boat)) return 'dredging'
  if (hull.tow && boat.load > 0.5) return 'pushing'
  const [a, b] = [track.at(t - 300, before), track.at(t + 300, after)]
  return Math.hypot(b.e - a.e, b.n - a.n) < 5 && Math.hypot(boat.at.ve, boat.at.vn) < 0.25 ? 'moored' : 'alone'
}

/** Guests come on board a few minutes before an excursion boat leaves and go ashore after she is back: how many of them are there. */
function aboard({ track, t }: Boat): number {
  const [a, b] = [track.at(t - 600, before), track.at(t + 900, after)]
  return smoothstep(15, 60, Math.hypot(b.e - a.e, b.n - a.n))
}
const before = fix()
const after = fix()

/** Big tows near the middle of the city first. */
function rank(a: Afloat): number {
  return (a.hull.tow?.barges.length ?? 0) / 10 + (['excursion', 'cruise', 'dredge'].includes(a.boat.raw.kind) ? 3 : 0) - Math.hypot(a.spot.x + 300, a.spot.z + 600) / 2500
}

/** Half width, height, and how far a thing reaches astern (negative) and ahead of its middle. */
type Box = readonly [half: number, high: number, back: number, front: number]

/** Metres along a ray to a box that stands on the water, or null. */
function through(ray: Ray, s: Spot, [half, high, back, front]: Box, slack: number): number | null {
  const x = ray.origin.x - s.x
  const z = ray.origin.z - s.z
  const { x: dx, y: dy, z: dz } = ray.direction
  let near = 0
  let far = Infinity
  // Across, up and along, in the axes of the boat.
  for (const [p, d, lo, hi] of [
    [x * s.cos + z * s.sin, dx * s.cos + dz * s.sin, -half, half],
    [ray.origin.y - s.y, dy, 0, high],
    [x * s.sin - z * s.cos, dx * s.sin - dz * s.cos, back, front],
  ] as const) {
    if (Math.abs(d) < 1e-9) {
      if (p < lo - slack || p > hi + slack) return null
      continue
    }
    const a = (lo - slack - p) / d
    const b = (hi + slack - p) / d
    near = Math.max(near, Math.min(a, b))
    far = Math.min(far, Math.max(a, b))
  }
  return near <= far ? near : null
}
