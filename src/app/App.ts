/** Starts the city, keeps the picture moving and connects it with the desk. */
import { Vector3 } from 'three'
import { eventOn } from '../city/calendar'
import { City } from '../city/City'
import { Clock } from '../city/clock'
import { openingMoment } from '../city/evening'
import { fromOutline } from '../city/places'
import { fillMissing } from '../city/provisional'
import { smoothstep } from '../core/math'
import { fromLocal, localParts } from '../core/time'
import { Engine } from '../render/Engine'
import { G } from '../render/globals'
import { LightField } from '../render/Lights'
import { QUALITY, type Tier } from '../render/quality'
import { Sound } from '../sound/Sound'
import { momentText } from '../ui/format'
import type { Host } from '../ui/host'
import { UI } from '../ui/UI'
import { lensFor } from '../view/film'
import { Rig } from '../view/Rig'
import type { CameraPose } from '../view/types'
import type { Ground } from '../world/ground'
import { Loader } from '../world/loader'
import { loadNightSky } from '../world/stars'
import type { Landmarks } from '../world/Landmarks'
import type { River } from '../world/River'
import type { Neon } from '../world/Neon'
import { World, type System } from '../world/World'
import { WorkerPool } from '../workers/pool'
import type { ViewSpec } from '../city/types'
import { Bench, benchTime, benchView } from './bench'
import { Governor } from './governor'
import { guard } from './guard'
import { askNow } from './live'
import { saveFile, takePhoto } from './photo'
import { Shift, toPage } from './picture'
import { recall, remember } from './prefs'
import { LOST, NOT_LOADED, showProblem, STOPPED } from './problems'
import { Session, TONIGHT } from './Session'
import { packState, unpackState } from './share'
import { Stage } from './Stage'
import { buildSystems } from './systems'
import { guessTier, isTier, type DeviceHints } from './tier'

/** Where the city's files are: a published copy has the fingerprint of the data in the name of the folder. */
const DATA = import.meta.env.BASE_URL + (typeof __DATA__ === 'string' ? __DATA__ : 'data/')

/** Longest step the scene takes at once, seconds: after a hitch it goes on, it does not jump. */
const LONGEST = 0.1

export const poseOf = (v: ViewSpec): CameraPose => {
  const [e, n, u] = v.from
  const [a, b, c] = v.to
  return { east: e, north: n, up: u, yaw: Math.atan2(a - e, b - n), pitch: Math.atan2(c - u, Math.hypot(a - e, b - n)), fov: v.fov ?? 46 }
}

export class App {
  readonly engine: Engine
  readonly city = new City()
  readonly world: World
  readonly stage: Stage
  readonly rig: Rig
  readonly clock: Clock
  readonly session: Session
  readonly sound: Sound
  /** False for stills and measurements, which need the bare picture. */
  readonly dressed: boolean
  ready = false
  ui: UI | null = null
  private readonly hold: boolean
  /** The calendar has set the event of the moment being held. */
  private eve = false
  private readonly tier: Tier
  private readonly chosen: boolean
  private readonly governor: Governor
  private readonly shift: Shift
  private bench: Bench | null = null
  private reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
  private strain = 0
  private readonly fixed: number
  private raf = 0
  private last = 0
  private drawn = 0
  private failures = 0
  private faults = new Map<string, number>()
  private width = 1
  private height = 1

  constructor(
    readonly params: URLSearchParams,
    private canvas: HTMLCanvasElement,
    private hints: DeviceHints,
  ) {
    this.hold = params.has('hold')
    this.dressed = params.has('ui') || (!this.hold && !params.has('bench'))
    const asked = params.get('q') ?? recall('tier')
    this.chosen = isTier(asked)
    this.tier = isTier(asked) ? asked : this.hold ? 'high' : lighter(guessTier(hints), recall('lighter'))
    // A copy: the governor and the photo button change limits while the city runs.
    const quality = { ...QUALITY[this.tier] }
    this.engine = new Engine(canvas, quality)
    // Before the camera rig exists: it takes a change of shape for a turned phone and widens the lens.
    this.resize()
    this.world = new World({ engine: this.engine, loader: new Loader(DATA), pool: new WorkerPool(), quality, city: this.city })
    for (const s of buildSystems(params.get('only')?.split(','))) this.world.add(s)
    this.stage = new Stage(this.engine, this.world, this.city)
    this.rig = new Rig(this.engine.camera, canvas, this.world)
    const now = Date.now()
    const t = Date.parse(params.get('t') ?? '')
    this.clock = new Clock(Number.isFinite(t) ? t : this.hold ? fromLocal(2026, 12, 24, 17, 15) : openingMoment(now))
    this.session = new Session(this.clock, this.city, this.world, this.rig, now, () => this.calm)
    if (!this.hold) this.rig.conduct(this.clock)
    this.sound = new Sound(this.world.ctx, this.world)
    this.shift = new Shift(this.engine.camera)
    this.governor = new Governor(
      (scale) => {
        this.engine.resolutionScale = scale
        this.resize()
      },
      () => this.relieve(),
    )
    // A fixed share of the resolution, for tests on machines without graphics hardware.
    this.fixed = Number(params.get('scale')) || 0
    if (this.fixed > 0) this.engine.resolutionScale = Math.min(1, this.fixed)
    this.watch()
    this.resize()
  }

  /** Less motion: asked for by the system, or chosen on the About sheet. */
  get calm(): boolean {
    const own = recall('calm')
    return own === null ? this.reduced : own === '1'
  }

  set calm(on: boolean) {
    remember('calm', on === this.reduced ? null : on ? '1' : '0')
    this.soothe()
  }

  private soothe(): void {
    document.documentElement.classList.toggle('calm', this.calm)
    this.rig.calm = this.calm
    for (const name of ['weather', 'streetlights', 'bridges', 'fireworks']) {
      const s = this.world.get<System & { calm: boolean }>(name)
      if (s) s.calm = this.calm
    }
    const neon = this.world.get<Neon>('neon')
    if (neon) neon.still = { matches: this.calm }
  }

  async run(): Promise<void> {
    const { params, world, engine, session, rig } = this
    if (params.has('model')) world.add(new (await import('../dev/ModelViewer')).ModelViewer(params))
    const curtain = document.getElementById('curtain')
    if (this.dressed) this.ui = new UI(this.host(), rig.help)
    else curtain?.remove()
    const link = this.hold ? null : unpackState(location.hash)
    if (this.hold) this.view({ p: [-420, 9, 700], t: [700, 60, -500] })
    else if (link) session.restore(link)
    else rig.set({ ...poseOf(TONIGHT.view), fov: lensFor(TONIGHT.view.fov ?? 46, engine.camera.aspect) })
    const wantsGround = world.systems.some((s) => s.name === 'ground')
    const progress = (share: number) => this.ui?.loading(share)
    progress(0.06)
    await Promise.all([loadNightSky(engine.sky, DATA).catch((e: unknown) => console.error('night sky', e)), world.load((done, total) => progress(0.06 + (0.94 * done) / total))])
    if (wantsGround && !world.get('ground')) {
      showProblem(NOT_LOADED)
      return
    }
    fillMissing(this.city)
    this.soothe()
    this.ready = true
    if (this.hold) {
      this.ui?.ready()
      curtain?.remove()
      return
    }
    if (params.has('bench')) await this.measure()
    else {
      const film = !link && !params.has('t') && !this.calm
      if (film) rig.startFlight()
      session.resumeFollow(link?.follow)
      this.ui?.opening(film, !!link)
      await this.settle(3500)
    }
    curtain?.classList.add('up')
    window.setTimeout(() => curtain?.remove(), 2600)
    this.start()
  }

  /** Draws unseen until what the first view needs has arrived, but never keeps anybody waiting for long. */
  private async settle(longest: number): Promise<void> {
    const t0 = performance.now()
    for (let i = 0; i < 200; i++) {
      this.step(0)
      if (i > 2 && (this.world.settled() || performance.now() - t0 > longest)) return
      await new Promise((ok) => setTimeout(ok, 30))
    }
  }

  private start(): void {
    this.last = performance.now()
    this.governor.reset()
    const loop = (now: number) => {
      this.raf = requestAnimationFrame(loop)
      const gap = now - this.last
      this.last = now
      this.step(Math.min(LONGEST, Math.max(0, gap / 1000)))
      if (this.bench) this.bench.frame(gap / 1000)
      else if (!this.fixed) this.governor.frame(gap)
    }
    cancelAnimationFrame(this.raf)
    this.raf = requestAnimationFrame(loop)
  }

  private stop(): void {
    cancelAnimationFrame(this.raf)
    this.raf = 0
  }

  /** One frame. An error in it is reported and the next frame gets its chance. */
  private step(dt: number): void {
    try {
      const { session, rig, stage, bench, engine } = this
      if (bench) {
        this.clock.ms = benchTime(bench.time)
        rig.set(poseOf(benchView(bench.time)))
      }
      const ms = bench ? this.clock.ms : session.tick(dt)
      rig.update(dt, ms)
      // The film may have moved the clock.
      const now = this.clock.ms
      this.shift.update(this.ui?.cover() ?? { right: 0, bottom: 0 }, this.width, this.height, dt, this.calm)
      stage.attend()
      const frame = stage.update(now, dt, dt > 0 && this.drawn ? (now - this.drawn) / 1000 / dt : this.clock.rate, false)
      this.drawn = now
      stage.render()
      this.failures = 0
      this.beside('sound', () => this.sound.update(frame))
      this.beside('desk', () => this.ui?.frame(dt))
      if (engine.renderer.getContext().isContextLost()) this.stop()
    } catch (e) {
      if (++this.failures <= 3) console.error('frame', e)
      if (this.failures === 90) {
        this.stop()
        showProblem(STOPPED)
      }
    }
  }

  /** What accompanies the picture never stops it: an error here is reported a few times and then left alone. */
  private beside(what: string, f: () => void): void {
    try {
      f()
    } catch (e) {
      const n = (this.faults.get(what) ?? 0) + 1
      this.faults.set(what, n)
      if (n <= 3) console.error(what, e)
    }
  }

  private resize(): void {
    this.width = window.innerWidth
    this.height = window.innerHeight
    this.engine.resize(this.width, this.height, window.devicePixelRatio)
  }

  private watch(): void {
    let timer = 0
    const later = () => {
      window.clearTimeout(timer)
      // While a window is being dragged the last picture stretches; new targets every few pixels would stutter.
      timer = window.setTimeout(() => {
        this.resize()
        this.governor.reset()
      }, 90)
    }
    window.addEventListener('resize', this.hold ? () => this.resize() : later)
    if (this.hold) return
    window.addEventListener('orientationchange', later)
    const density = () => {
      matchMedia(`(resolution: ${window.devicePixelRatio}dppx)`).addEventListener(
        'change',
        () => {
          later()
          density()
        },
        { once: true },
      )
    }
    density()
    document.addEventListener('visibilitychange', () => {
      if (!this.ready || !this.raf) return
      if (document.hidden) return
      this.last = performance.now()
      this.governor.reset()
    })
    matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', (e) => {
      this.reduced = e.matches
      this.soothe()
    })
    window.addEventListener('hashchange', () => {
      const link = unpackState(location.hash)
      if (!link || !this.ready) return
      this.session.restore(link)
      this.session.resumeFollow(link.follow)
    })
    this.canvas.addEventListener('webglcontextlost', (e) => {
      e.preventDefault()
      this.stop()
      this.keep()
      showProblem(LOST)
    })
    // Tables computed on the graphics card are gone with the old context; starting over is quick and certain.
    this.canvas.addEventListener('webglcontextrestored', () => location.reload())
    this.rig.onTap((t) => this.ui?.tap(t))
    this.rig.onHover((t) => this.ui?.hover(t))
  }

  /** Writes place and time into the address, so that a reload comes back to them. */
  private keep(): void {
    history.replaceState(null, '', `#${packState(this.session.state())}`)
  }

  /** The lowest resolution was not enough: first thin out what costs most, then offer a lighter setting. */
  private relieve(): void {
    if (this.params.has('q')) return
    const { engine } = this
    if (this.strain++ === 0) {
      engine.quality.samples = Math.min(engine.quality.samples, 2)
      engine.quality.reflection = Math.min(engine.quality.reflection, 0.25)
      // The size is unchanged, so the engine has to be told twice to build new targets.
      engine.resize(2, 2, 1)
      this.resize()
      return
    }
    if (this.tier === 'low' || this.strain > 2) return
    const next = lighter(this.tier, '1')
    this.ui?.offer('The picture runs slowly on this device.', 'Use a lighter setting', () => {
      remember('lighter', String(Number(recall('lighter') ?? 0) + 1))
      if (this.chosen) remember('tier', next)
      this.keep()
      location.reload()
    })
  }

  private async measure(): Promise<void> {
    this.bench = new Bench(this.engine, this.hints)
    await this.settle(20000)
  }

  private host(): Host {
    const { engine, session, sound, canvas, world, rig } = this
    /** Whether somebody could stand there without getting wet. */
    const dry = (e: number, n: number) => (world.get<Ground>('ground')?.terrain?.heightAt(e, n) ?? 15) > (world.get<River>('river')?.levelAt(e, n) ?? G.uWaterLevel.value) + 0.2
    const host: Host = {
      session,
      sound,
      canvas,
      data: DATA,
      project: (p) => toPage(engine.camera, this.width, this.height, p),
      pick: (ray, touch) => guard('pick', () => world.pick(ray, ((2 * Math.tan((engine.camera.fov * Math.PI) / 360)) / this.height) * (touch ? 2 : 1)), null),
      ground: (ray) => {
        const at = rig.ground(ray)
        return at && dry(at.east, at.north) ? at : null
      },
      dry,
      modelled: (e, n) => [...(world.get<Landmarks>('landmarks')?.all() ?? [])].some((l) => fromOutline(l.ring, e, n) < 70),
      // From blue hour on nothing large in the picture is bright any more, long before it is night.
      darkness: () => 1 - smoothstep(-0.075, 0, G.uSunDir.value.y),
      photo: (o) => this.photo(o),
      link: () => `${location.origin}${location.pathname}#${packState(session.state())}`,
      ask: () => askNow(Date.now()),
      quality: { tier: this.tier, chosen: this.chosen, choose: (tier) => this.choose(tier) },
      calm: this.calm,
    }
    Object.defineProperty(host, 'calm', {
      get: () => this.calm,
      set: (on: boolean) => {
        this.calm = on
      },
    })
    return host
  }

  private async photo(o: { scale: number; caption: boolean }): Promise<void> {
    const { ms } = this.clock
    const blob = await takePhoto(this.engine, {
      scale: o.scale,
      caption: o.caption ? { title: 'Memphis, Tennessee', line: momentText(ms) + (this.session.satellites ? ', satellites made visible' : '') } : undefined,
      render: () => {
        // The whole picture, without the room made for an open panel.
        this.engine.camera.clearViewOffset()
        this.stage.update(ms, 0, 0, false)
        this.stage.render()
      },
      restore: () => this.resize(),
    })
    const p = localParts(ms)
    const two = (n: number) => String(n).padStart(2, '0')
    saveFile(blob, `memphis-${p.year}-${two(p.month)}-${two(p.day)}-${two(p.hour)}${two(p.minute)}.png`)
  }

  /** A new setting takes a fresh start; place and time come along in the address. */
  private choose(tier: Tier | null): void {
    remember('tier', tier)
    remember('lighter', null)
    this.keep()
    const url = new URL(location.href)
    url.searchParams.delete('q')
    if (url.href === location.href) location.reload()
    else location.replace(url)
  }

  // Used by tools/shoot.mjs and the tests through window.mad.

  /** Places the camera by scene coordinates: position, target and vertical field of view. */
  view(v: { p: [number, number, number]; t: [number, number, number]; fov?: number }): void {
    const { camera, focus } = this.engine
    if (v.fov) camera.fov = v.fov
    camera.position.set(...v.p)
    camera.up.set(0, 1, 0)
    camera.lookAt(new Vector3(...v.t))
    camera.updateProjectionMatrix()
    focus.set(...v.t)
    if (!this.hold)
      this.rig.set({
        east: v.p[0],
        north: -v.p[2],
        up: v.p[1],
        yaw: Math.atan2(v.t[0] - v.p[0], v.p[2] - v.t[2]),
        pitch: Math.atan2(v.t[1] - v.p[1], Math.hypot(v.t[0] - v.p[0], v.t[2] - v.p[2])),
        fov: camera.fov,
      })
  }

  time(iso: string): void {
    const ms = Date.parse(iso)
    if (!this.hold) return this.session.goTo(ms)
    this.clock.ms = ms
    // Without running frames nobody asks what the calendar puts on the desk; levers set for a still stay as they are.
    const event = eventOn(ms)
    if (event !== 'none' || this.eve) this.city.set({ event })
    this.eve = event !== 'none'
  }

  /** Loads everything the current view needs, then draws one finished frame. */
  async still(): Promise<number> {
    const t0 = performance.now()
    const { stage, engine, world, clock } = this
    for (let i = 0; i < 400; i++) {
      stage.update(clock.ms, 0, 1, true)
      engine.scene.updateMatrixWorld()
      world.beforePass(engine.camera, 'main', G.uPixel.value)
      if (i > 1 && world.settled()) break
      await new Promise((ok) => setTimeout(ok, 25))
    }
    stage.update(clock.ms, 0, 1, true)
    stage.render(true)
    this.ui?.frame(0.3)
    return performance.now() - t0
  }

  expose(): void {
    const { engine, world, city, rig, clock, session } = this
    const api = {
      view: (v: Parameters<App['view']>[0]) => this.view(v),
      time: (iso: string) => this.time(iso),
      still: () => this.still(),
      gl: () => {
        const { render, memory } = engine.renderer.info
        return { calls: render.calls, triangles: render.triangles, exposure: G.uExposure.value, size: engine.drawingSize, geometries: memory.geometries, textures: memory.textures }
      },
      ready: () => this.ready,
      bench: () => (this.bench?.done ? this.bench.result() : null),
      app: this,
      engine,
      world,
      city,
      rig,
      clock,
      session,
      G,
      LightField,
    }
    Object.assign(window, { mad: api })
  }
}

const ORDER: readonly Tier[] = ['low', 'medium', 'high', 'ultra']
/** The guess, lowered by as many steps as this device has asked for before. */
function lighter(tier: Tier, steps: string | null): Tier {
  return ORDER[Math.max(0, ORDER.indexOf(tier) - (Number(steps) || 0))]!
}
