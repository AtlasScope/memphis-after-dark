/**
 * Freight trains, the City of New Orleans, and what guards the streets they cross. Which train is where follows from
 * src/city/rail.ts; here its cars are set on the rails, each on its own two trucks, and drawn in one call per pass.
 */
import { Vector2, Vector3, type Ray } from 'three'
import { calls, closing, closings, DAILY, doorsOpen, blowing, trainAt, trains, WAYS, type Call, type Train } from '../city/rail'
import { railChannel } from '../city/railChannel'
import { loadRailWays, type RailWays } from '../city/railWays'
import { tell, titleOf } from '../city/railWords'
import { formatTime } from '../core/time'
import { clamp } from '../core/math'
import { hash01 } from '../core/random'
import { LENS } from '../render/globals'
import { LightField } from '../render/Lights'
import { PathField } from '../render/Paths'
import type { FleetData } from '../workers/fleet.decode'
import { Beams, type Shining } from './trains/beams'
import { Gear, streetOf } from './trains/gear'
import { engineLamps, LAMPS, tailLamp } from './trains/lamps'
import { dress, type Look } from './trains/looks'
import { pose, Rail, seat, spot, sway, through, type Box } from './trains/ride'
import { routesOf } from './trains/routes'
import { Shade, type Shape } from './trains/Shade'
import { blank, Stock, type StockOptions } from './trains/Stock'
import type { Ground } from './ground'
import { loadLookup } from './loader'
import type { Context, Followable, Frame, Pick, System } from './World'

/** Cars farther away than this are smaller than a pixel. */
const REACH = 17000
/** Metres over which a train comes and goes at the edge of the map. */
const EDGE = 150
/** Cars are at most this long: how far a list of them may be skipped at once. */
const LONGEST = 29
/** Ways that end in a yard do not fade there. */
const YARD = /sargent|ramp|yard|forrest|leewood/
/** Metres from the top of the rail down to the ties. */
const BED = 0.165
/** Railroads that burn the headlight above the windshield; the others have it in the nose. */
const ROOF = new Set(['NS', 'CN', 'CSX'])

type Pictures = globalThis.Pick<StockOptions, 'letters' | 'graffiti'>
let pictures: Promise<Pictures> | null = null
/** The lettering and the paintings, shared by trains and trolleys. */
export const stockPictures = (ctx: Context): Promise<Pictures> =>
  (pictures ??= Promise.all([
    loadLookup(ctx.loader.base + 'models/trains.letters.webp', { mipmaps: true, anisotropy: 8 }),
    loadLookup(ctx.loader.base + 'models/trains.graffiti.webp', { mipmaps: true, anisotropy: 8 }),
  ]).then(([letters, graffiti]) => ({ letters, graffiti })))

/** One car as it stood in the last frame, for pointing at it. */
interface Seen extends Box {
  train: Train
  car: number
}

export class Trains implements System {
  readonly name = 'trains'
  ways!: RailWays
  stock!: Stock
  private ctx!: Context
  private lamps!: LightField
  private gear!: Gear
  private beams = new Beams()
  private shade = new Shade('rail')
  private routes!: PathField
  private rails: Rail[] = []
  private looks = new Map<string, Look[]>()
  private seen: Seen[] = []
  private ms = 0
  private copy = blank()
  private wheels = blank()
  /** Model of the box on the last coupler. */
  private box = 0
  private under = pose()
  private shape: Shape = { half: 9, wide: 1.55, low: 1.15, high: 4.7, trucks: 6 }
  private readonly at: [number, number, number] = [0, 0, 0]
  private size = new Vector2()

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const { loader, pool, quality } = ctx
    const [ways, images, data] = await Promise.all([
      loadRailWays(loader.base),
      stockPictures(ctx),
      new Promise<FleetData>((ok) => loader.add('models/trains.bin', 1, async (r) => ok(await pool.run<FleetData>('fleet', await r.arrayBuffer())))),
    ])
    this.ways = ways
    this.rails = WAYS.map((name) => new Rail(ways.path(name)))
    this.stock = new Stock(data, 2048, { channel: 'rail', highShadows: quality.highShadows, detail: quality.detail, ...images })
    this.lamps = new LightField(500, true, true, 'rail')
    this.gear = new Gear(this.stock, ways)
    this.box = this.stock.model('tail')
    this.routes = new PathField({ channel: 'rail', color: '#D9A066', width: 1.7, span: 1500, speed: 11, steady: 0.16, even: true }).addTo(ctx.engine.scene)
    this.routes.set(routesOf(ways, WAYS, DAILY))
    ctx.engine.scene.add(this.stock.mesh, this.lamps.mesh, this.shade.mesh)
    ctx.city.add(railChannel(ways.masts))
  }

  update(f: Frame): void {
    const { city, engine } = this.ctx
    const eye = f.camera.position
    this.ms = f.ms
    this.seen = []
    this.stock.begin()
    this.lamps.begin()
    this.shade.begin()
    let nearest: Shining | null = null
    if (city.visible('rail'))
      for (const t of trains(f.ms, city.levers)) {
        const s = this.train(t, eye, f.light.lamps)
        if (s && (!nearest || s.away < nearest.away)) nearest = s
      }
    this.gear.update(f.ms, eye, this.lamps)
    this.beams.update(nearest, eye, f.dt, f.still)
    this.stock.end()
    this.lamps.end()
    this.shade.end()
    if (LENS.rail.value > 0) engine.renderer.getDrawingBufferSize(this.size)
    this.routes.update((((f.ms / 1000) % 86400) + 86400) % 86400, this.size)
  }

  beforePass(_camera: unknown, pass: 'main' | 'reflection'): void {
    this.stock.beforePass(pass)
  }

  /** Paint and marks of the cars of a train; they never change while it lives. */
  private looksOf(t: Train): Look[] {
    let l = this.looks.get(t.id)
    if (!l) {
      if (this.looks.size > 120) this.looks.clear()
      this.looks.set(t.id, (l = dress(this.stock, t.consist, Number(t.id.split('-')[2]))))
    }
    return l
  }

  /** Puts the cars of one train on the list; returns its first engine when that throws light ahead. */
  private train(t: Train, eye: Vector3, dark: number): Shining | null {
    const { stock, copy: c, wheels: w } = this
    const rail = this.rails[t.way]!
    const { long } = rail
    const name = WAYS[t.way]!
    const yard = YARD.test(name)
    // Names count from the yard outwards or inwards: ">" ends in it, "<" begins there.
    const fades = [!(yard && name.endsWith('<')), !(yard && name.endsWith('>'))]
    const { cars } = t.consist
    const near = stock.reach() + 20
    let looks: Look[] | null = null
    let shining: Shining | null = null
    const awake = t.doing !== 'standing'
    const open = t.number ? doorsOpen(this.ms) : null
    const leaf = open ? clamp(Math.min((this.ms - open.opens) / 2600, (open.shuts - this.ms) / 2600), 0, 1) : 0
    const blink = blowing(t)
    for (let i = 0; i < cars.length; i++) {
      const car = cars[i]!
      looks ??= this.looksOf(t)
      const look = looks[i]!
      const half = car.half
      const m = t.head - car.at - half
      if (m > long) continue
      if (m < 0) break
      rail.at(m)
      const away = Math.hypot(rail.x - eye.x, rail.y - eye.y, rail.z - eye.z)
      if (away > REACH) {
        i += Math.floor((away - REACH) / LONGEST)
        continue
      }
      const p = seat(rail, m, look.trucks, pose())
      const roll = away < 500 ? sway(m / 19 + look.seed * 900) * 0.007 * Math.min(1, t.speed / 9) : 0
      const fade = Math.min(1, fades[0] ? m / EDGE : 1, fades[1] ? (long - m) / EDGE : 1)
      const last = i === cars.length - 1
      let bits = 0
      if (awake && look.engine) {
        if (i === 0) bits = LAMPS.front | LAMPS.ditch
        else if (last) bits = car.back ? LAMPS.front : LAMPS.rear
        if (ROOF.has(car.owner) || car.type === 'gp38') bits |= LAMPS.roof
      }
      const turn = car.back ? -1 : 1
      const heading = car.back ? p.heading + Math.PI : p.heading
      c.model = look.model
      c.x = p.x
      c.y = p.y
      c.z = p.z
      c.heading = heading
      c.pitch = p.pitch * turn
      c.roll = roll * turn
      c.run = (m % 2000) * turn
      c.state = look.engine ? bits : look.doors ? (t.number === '58' ? leaf : -leaf) : 0
      c.paint = look.paint
      c.scheme = look.scheme
      c.number = look.number
      c.seed = look.seed
      c.fade = fade
      c.lit = look.engine ? (awake ? 1 : 0) : t.number ? (last ? 2 : 1) : 0
      c.words = look.words
      c.boxes = look.boxes
      const body = stock.add(c)
      if (away < near && body >= 0) {
        w.model = look.bogie
        w.paint = look.paint
        w.seed = look.seed
        w.fade = fade
        w.lead = body
        for (const s of [1, -1]) {
          const q = seat(rail, m + s * look.trucks, 0.9, this.under)
          w.x = q.x
          w.y = q.y
          w.z = q.z
          w.heading = turn < 0 ? q.heading + Math.PI : q.heading
          w.pitch = q.pitch * turn
          w.run = ((m + s * look.trucks) % 2000) * turn
          stock.add(w)
        }
      }
      if (away < 1200) {
        this.shape.half = half
        this.shape.high = look.high
        this.shape.trucks = look.trucks
        this.shade.add(p, this.shape, BED, fade * this.grounded(p), away)
      }
      if (away < 12000) this.seen.push({ train: t, car: i, x: p.x, y: p.y, z: p.z, heading: p.heading, half, high: look.high })
      if (bits) {
        p.heading = heading
        p.pitch *= turn
        const { lamps } = stock.about(look.model)
        // An engine that pushes at the end shows a dimmed headlight to whatever follows.
        engineLamps(this.lamps, lamps, p, bits, fade, blink && i === 0, i === 0 ? 1 : 0.04)
        if (i === 0) shining = { pose: p, lamps, bits, away }
      } else if (last && !look.engine) {
        if (t.number) engineLamps(this.lamps, stock.about(look.model).lamps.filter((l) => l[4] > 0), p, LAMPS.red, fade, false)
        else if (awake) {
          tailLamp(this.lamps, p, half, dark * fade, hash01(look.seed * 1e6, 5))
          if (away < near && body >= 0) {
            spot(p, 0, 0, half, this.at)
            w.model = this.box
            w.paint = look.paint
            w.lead = body
            w.x = this.at[0]
            w.y = this.at[1]
            w.z = this.at[2]
            w.heading = p.heading
            w.pitch = p.pitch
            stock.add(w)
          }
        }
      }
    }
    return shining
  }

  /** 1 for a car on the ground, 0 on a bridge or a trestle, whose open deck takes no shade. */
  private grounded(p: { x: number; y: number; z: number }): number {
    const ground = this.ctx.world?.get<Ground>('ground')?.terrain?.heightAt(p.x, -p.z)
    return ground === undefined ? 1 : clamp(2.4 - (p.y - ground), 0, 1)
  }

  /** The car under the pointer; far away the whole width of the train answers. */
  pick(ray: Ray, pixel: number): Pick | null {
    let best: { s: Seen; along: number } | null = null
    const { origin, direction } = ray
    for (const s of this.seen) {
      const along = through(ray, s, 1.6 + 6 * pixel * Math.hypot(s.x - origin.x, s.y - origin.y, s.z - origin.z))
      if (along !== null && (!best || along < best.along)) best = { s, along }
    }
    const mast = this.gear.nearest(origin, direction, pixel * 8)
    if (mast && (!best || mast.along < best.along)) {
      const street = streetOf(mast.stand)
      return { title: `Level crossing, ${street}`, detail: this.crossing(mast.stand.crossing), basis: 'simulated', channel: 'rail', at: ray.at(mast.along, new Vector3()), distance: mast.along }
    }
    if (!best) return null
    const { train: t, car } = best.s
    return { ...this.told(t, car), channel: 'rail', at: ray.at(best.along, new Vector3()), distance: best.along, follow: this.follow(t) }
  }

  private crossing(id: number): string {
    const now = closing(id, this.ms)
    if (now) {
      const t = trainAt(now.train, this.ms)
      const left = Math.max(1, Math.round((now.until - this.ms) / 1000))
      return `Closed for ${left > 90 ? `${Math.round(left / 60)} more minutes` : `${left} more seconds`}${t ? ` by a train of ${t.consist.cars.length} cars and engines` : ''}.`
    }
    const next = closings(id, this.ms, this.ms + 24 * 3600000)[0]
    return next ? `Open. The next train comes at ${formatTime(next.arrives)}.` : 'Open. No train comes here within a day.'
  }

  private call(t: Train): Call | null {
    return t.number ? (calls(this.ms - 7200000, this.ms + 7200000).find((c) => c.number === t.number) ?? null) : null
  }
  private told(t: Train, car?: number): globalThis.Pick<Pick, 'title' | 'detail' | 'basis'> {
    // Amtrak runs by its printed timetable, freight trains only as often as the inventory counts them.
    return { title: titleOf(t), detail: tell(t, this.call(t), this.ms, car), basis: t.number ? 'reconstructed' : 'simulated' }
  }

  private follow(t: Train): Followable {
    const rail = new Rail(this.rails[t.way]!.points)
    const { title, detail, basis } = this.told(t)
    return {
      id: t.id,
      channel: 'rail',
      title,
      detail,
      basis: basis!,
      length: t.length,
      pose: (ms) => {
        const now = trainAt(t.id, ms)
        if (!now || now.head < 0 || now.head > rail.long) return null
        const p = seat(rail, now.head - 11, 7, pose())
        rail.at(now.head)
        return { x: rail.x, y: rail.y + 2, z: rail.z, heading: p.heading, speed: now.speed }
      },
    }
  }

  /** Every train on the map, the most telling first: on or near the bridges and downtown, passengers before freight. */
  followables(ms: number): Followable[] {
    const rank = (t: Train): number => {
      const rail = this.rails[t.way]!.at(clamp(t.head - Math.min(t.length, 300) / 2, 0, this.rails[t.way]!.long))
      return Math.hypot(rail.x + 700, rail.z - 1500) / 1000 - (t.number ? 6 : 0) - (t.doing === 'running' ? 4 : 0) - t.length / 1500
    }
    return trains(ms)
      .filter((t) => t.head > 0 && t.head - t.length < this.rails[t.way]!.long)
      .map((t) => [rank(t), t] as const)
      .sort((a, b) => a[0] - b[0])
      .map(([, t]) => this.follow(t))
  }
}
