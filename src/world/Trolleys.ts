/**
 * The trolleys. On dates when a line ran its cars go round with the headways of that time; today they stand in the barn
 * (src/city/trolley.ts). The models are fetched when the first car comes near enough to be seen.
 */
import { Vector2, Vector3, type Ray } from 'three'
import { loadRailWays, type RailWays } from '../city/railWays'
import { inShed, LENGTH, RETURN, tellTrolley, trolleyAt, trolleys, type Trolley, type TrolleyType } from '../city/trolley'
import { clamp } from '../core/math'
import { hash01 } from '../core/random'
import { LENS } from '../render/globals'
import { LightField } from '../render/Lights'
import { PathField } from '../render/Paths'
import type { FleetData } from '../workers/fleet.decode'
import { stockPictures } from './Trains'
import { aim } from './trains/lamps'
import { pose, seatOn, spot, sway, through, type Box, type Pose } from './trains/ride'
import { routesOf } from './trains/routes'
import { Shade, type Shape } from './trains/Shade'
import { blank, Stock } from './trains/Stock'
import type { Context, Followable, Frame, Pick, System } from './World'

/** Metres. Beyond the first a car is a pixel or two. One out of service is a small matter and goes earlier, and those in the shed show only from close by. */
const REACH = 7000
const STORED = 1100
const SHED = 80
const PAINT = ['red', 'green', 'white', 'blue', 'lilac', 'gold', 'orange', 'ochre', 'sky'] as const
const SIGN = { main: 'MAIN STREET', riverfront: 'RIVERFRONT LOOP', madison: 'MEDICAL CENTER', barn: 'NOT IN SERVICE' } as const
/** The tracks of each line, for the lens; the barn is none. */
const TRACKS = { main: ['main>', 'main<'], riverfront: ['riverfront'], madison: ['madison>', 'madison<'], barn: [] } as const
/** Half the distance between the trucks; the small cars have one, whose axles are this far from the middle. */
const TRUCKS: Record<TrolleyType, number> = { w2: 3.88, gomaco: 3.75, birney: 1.2 }

interface Seen extends Box {
  id: string
  car: number
  trolley: Trolley
}

export class Trolleys implements System {
  readonly name = 'trolleys'
  stock: Stock | null = null
  private ctx!: Context
  private ways!: RailWays
  private lamps!: LightField
  private shade = new Shade('rail', 32)
  private routes!: PathField
  private shown = ''
  private size = new Vector2()
  private asked = false
  private seen: Seen[] = []
  private ms = 0
  private copy = blank()
  private under = pose()
  private shape: Shape = { half: 7, wide: 1.32, low: 0.75, high: 3.6, trucks: 4 }
  private at: [number, number, number] = [0, 0, 0]

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    this.ways = await loadRailWays(ctx.loader.base)
    // A phone has no calls to spare for trolleys in puddles.
    this.lamps = new LightField(96, true, ctx.quality.tier !== 'low', 'rail')
    this.lamps.mesh.visible = false
    ctx.engine.scene.add(this.lamps.mesh, this.shade.mesh)
    this.routes = new PathField({ channel: 'rail', color: '#D9A066', width: 1.7, span: 500, speed: 5, steady: 0.2, even: true }).addTo(ctx.engine.scene)
    this.routes.set([])
  }

  private fetch(): void {
    this.asked = true
    const { loader, pool, quality, engine } = this.ctx
    loader.add('models/trolleys.bin', 1, async (r) => {
      const [data, images] = await Promise.all([r.arrayBuffer().then((b) => pool.run<FleetData>('fleet', b)), stockPictures(this.ctx)])
      this.stock = new Stock(data, 128, { channel: 'rail', highShadows: quality.highShadows, detail: quality.detail, reflect: quality.tier !== 'low', ...images })
      this.stock.mesh.visible = false
      engine.scene.add(this.stock.mesh)
    })
  }

  settled(): boolean {
    return !this.asked || this.stock !== null
  }

  update(f: Frame): void {
    this.ms = f.ms
    this.seen = []
    const eye = f.camera.position
    const list: { t: Trolley; p: Pose; away: number }[] = []
    const lines = new Set<string>()
    if (this.ctx.city.visible('rail'))
      for (const t of trolleys(f.ms)) {
        for (const track of TRACKS[t.line]) lines.add(track)
        const p = seatOn(this.ways, t.way, t.metres, TRUCKS[t.car.type], pose())
        const away = Math.hypot(p.x - eye.x, p.y - eye.y, p.z - eye.z)
        if (away < (t.line !== 'barn' ? REACH : inShed(t) ? SHED : STORED)) list.push({ t, p, away })
      }
    if (list.length && !this.asked) this.fetch()
    // The lens shows the lines whose cars are out at this moment.
    if (LENS.rail.value > 0) {
      const names = [...lines]
      if (this.shown !== names.join()) {
        this.shown = names.join()
        this.routes.set(routesOf(this.ways, names, names.map(() => 9)))
      }
      this.ctx.engine.renderer.getDrawingBufferSize(this.size)
    }
    this.routes.update((((f.ms / 1000) % 86400) + 86400) % 86400, this.size)
    const { stock, lamps } = this
    if (!stock) return
    stock.begin()
    lamps.begin()
    this.shade.begin()
    for (const { t, p, away } of list) this.car(stock, t, p, away, f.light.lamps)
    stock.end()
    lamps.end()
    this.shade.end()
  }

  private car(stock: Stock, t: Trolley, p: Pose, away: number, dark: number): void {
    const { copy: c, lamps } = this
    const { car } = t
    const k = stock.model(car.type)
    const info = stock.about(k)
    const heading = p.heading
    const back = t.turned ? -1 : 1
    const serves = t.line !== 'barn'
    const small = car.type === 'birney'
    // On two trucks a car leans a little; the small ones nod over their single one.
    const rock = away < 400 ? Math.min(1, Math.abs(t.speed) / 5) : 0
    if (t.turned) p.heading += Math.PI
    p.pitch = p.pitch * back + (small ? sway(t.metres / 7) * 0.006 * rock : 0)
    // Lamps burn from dusk on; inside a few are on all day while it carries people.
    const lit = serves ? Math.max(0.12, dark) : 0
    c.model = k
    c.x = p.x
    c.y = p.y
    c.z = p.z
    c.heading = p.heading
    c.pitch = p.pitch
    c.roll = sway(t.metres / 11 + 40) * 0.006 * rock * back
    c.run = (t.metres % 2000) * back
    // The doors on the right-hand side as the car goes.
    c.state = t.second ? -t.doors : t.doors
    c.paint = stock.paint(PAINT[car.livery]!)
    c.scheme = stock.scheme(car.type)
    c.number = Number(car.number)
    c.seed = hash01(Number(car.number), 3)
    c.fade = serves ? 1 : clamp((STORED - away) / (STORED * 0.25), 0, 1)
    c.lit = lit
    c.words = stock.word(SIGN[t.line]) + (this.ms < RETURN ? 16384 : 0) + (t.second ? 32768 : 0)
    c.boxes = -1
    c.lead = -1
    const body = stock.add(c)
    c.lead = body
    const { shape } = this
    shape.half = LENGTH[car.type] / 2
    shape.trucks = TRUCKS[car.type]
    this.shade.add(p, shape, 0, c.fade, away)
    if (away < stock.reach() + 20) {
      const glass = `${car.type}.glass`
      c.model = stock.model(glass)
      stock.add(c)
      const { bogie, trucks } = info.marks
      if (bogie) {
        c.model = stock.model(bogie)
        c.roll = 0
        for (const s of [1, -1]) {
          const q = seatOn(this.ways, t.way, t.metres + s * trucks!, 0.8, this.under)
          c.x = q.x
          c.y = q.y
          c.z = q.z
          c.heading = t.turned ? q.heading + Math.PI : q.heading
          c.pitch = q.pitch * back
          stock.add(c)
        }
      }
    }
    if (serves) {
      // White ahead, red behind.
      const ahead = t.second ? 1 : -1
      for (const [kind, x, y, z, facing] of info.lamps) {
        if ((kind === 'head') !== (facing === ahead)) continue
        spot(p, x, y, z + facing * 0.04, this.at)
        const head = kind === 'head'
        lamps.add({ x: this.at[0], y: this.at[1], z: this.at[2], size: head ? 0.11 : 0.045, color: head ? [1.25, 0.96, 0.6] : [4.2, 0.13, 0.05], candela: head ? 9000 : 25, dir: aim(p, facing, 0, head ? -0.03 : 0), cone: head ? 0.97 : 0.5, spill: head ? 0.012 : 0.1 })
      }
    }
    this.seen.push({ id: car.number, car: 0, trolley: t, x: p.x, y: p.y, z: p.z, heading, half: LENGTH[car.type] / 2, high: 4 })
  }

  beforePass(_camera: unknown, pass: 'main' | 'reflection'): void {
    this.stock?.beforePass(pass)
  }

  pick(ray: Ray, pixel: number): Pick | null {
    let best: { s: Seen; along: number } | null = null
    for (const s of this.seen) {
      const along = through(ray, s, 1.5 + 6 * pixel * Math.hypot(s.x - ray.origin.x, s.y - ray.origin.y, s.z - ray.origin.z))
      if (along !== null && (!best || along < best.along)) best = { s, along }
    }
    if (!best) return null
    const { trolley: t } = best.s
    return {
      title: `Trolley ${t.car.number}`,
      detail: tellTrolley(t, this.ms),
      basis: t.line === 'barn' ? 'simulated' : 'reconstructed',
      channel: 'rail',
      at: ray.at(best.along, new Vector3()),
      distance: best.along,
      ...(t.line === 'barn' ? {} : { follow: this.follow(t, this.ms) }),
    }
  }

  private follow(t: Trolley, ms: number): Followable {
    return {
      id: t.id,
      channel: 'rail',
      title: `Trolley ${t.car.number}`,
      detail: tellTrolley(t, ms),
      basis: 'reconstructed',
      length: LENGTH[t.car.type],
      pose: (at) => {
        const now = trolleyAt(t.id, at)
        if (!now) return null
        const p = seatOn(this.ways, now.way, now.metres, TRUCKS[now.car.type], pose())
        const out = now.speed < 0 // backing out of the barn against the count of the metres
        return { x: p.x, y: p.y + 1.6, z: p.z, heading: out ? p.heading + Math.PI : p.heading, speed: Math.abs(now.speed) }
      },
      inside: (at) => {
        const now = trolleyAt(t.id, at)
        const seat = this.stock?.about(this.stock.model(t.car.type)).marks.seat
        if (!now || !seat) return null
        // By a window on the side of the sidewalk, behind the middle. The rows look the same from both ends of the car.
        const p = seatOn(this.ways, now.way, now.metres, TRUCKS[now.car.type], pose())
        if (now.speed < 0) p.heading += Math.PI
        const [x, y, z] = spot(p, seat[0]!, seat[1]!, seat[2]!)
        return { x, y, z, heading: p.heading }
      },
    }
  }

  followables(ms: number): Followable[] {
    return trolleys(ms)
      .filter((t) => t.line !== 'barn')
      .map((t) => this.follow(t, ms))
  }
}
