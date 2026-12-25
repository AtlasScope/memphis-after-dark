import { PerspectiveCamera, Vector3, type Ray } from 'three'
import { describe, expect, test, vi } from 'vitest'
import { Clock } from '../src/city/clock'
import { openingMoment } from '../src/city/evening'
import { fromLocal } from '../src/core/time'
import { G } from '../src/render/globals'
import { BRIDGES, Film, FILM_SECONDS, filmPose, RAIL_CROSSING } from '../src/view/film'
import { hashToView, viewToHash } from '../src/view/link'
import { Rig } from '../src/view/Rig'
import type { CameraPose, Touchpoint } from '../src/view/types'
import { World, type Context, type Followable, type System } from '../src/world/World'

// Minutes of film and travel, frame by frame: a busy machine needs its time for them.
vi.setConfig({ testTimeout: 60000 })

const RAD = Math.PI / 180
const WIDTH = 1200
const HEIGHT = 675
const OPENING = openingMoment(fromLocal(2026, 12, 24))
const wrap = (a: number) => a - 2 * Math.PI * Math.round(a / (2 * Math.PI))

type Land = (east: number, north: number) => number

/** A page, a flat city and a clock, stepped frame by frame. */
class Scene {
  readonly page = new EventTarget()
  readonly fade = { value: 1 }
  readonly camera: PerspectiveCamera
  readonly world: World
  readonly rig: Rig
  readonly things: Followable[] = []
  readonly log: { t: number; dt: number; pose: CameraPose; fade: number }[] = []
  readonly taps: Touchpoint[] = []
  modes: string[] = []
  loaded = true
  ms = OPENING
  rate = 1
  t = 0
  private dom: EventTarget & { getBoundingClientRect(): object }

  constructor(
    readonly fps = 60,
    land: Land = () => 20,
    readonly size = { width: WIDTH, height: HEIGHT },
  ) {
    G.uWaterLevel.value = 3
    this.dom = Object.assign(new EventTarget(), {
      style: {},
      ownerDocument: { defaultView: this.page },
      getBoundingClientRect: () => ({ left: 0, top: 0, ...size }),
      setPointerCapture: () => {},
    })
    this.camera = new PerspectiveCamera(46, size.width / size.height, 1, 1e5)
    const context = { engine: { post: { look: { uFade: this.fade } } }, loader: { pending: 0 }, pool: { pending: 0 } }
    this.world = new World(context as unknown as Context)
    this.world.add({ name: 'ground', terrain: { heightAt: land }, settled: () => this.loaded } as System)
    this.rig = new Rig(this.camera, this.dom as unknown as HTMLElement, this.world)
    this.rig.onMode((m) => this.modes.push(m))
    this.rig.onTap((t) => this.taps.push(t))
  }

  frame(dt = 1 / this.fps): void {
    this.ms += dt * this.rate * 1000
    this.rig.update(dt, this.ms)
    this.t += dt
    this.log.push({ t: this.t, dt, pose: { ...this.rig.pose }, fade: this.fade.value })
  }

  run(seconds: number, each?: (share: number) => void): this {
    const n = Math.max(1, Math.round(seconds * this.fps))
    for (let i = 0; i < n; i++) {
      each?.((i + 1) / n)
      this.frame()
    }
    return this
  }

  /** Stands still somewhere, with a first frame already shown. */
  at(pose: Partial<CameraPose>): this {
    this.rig.set({ east: 0, north: 0, up: 100, yaw: 0, pitch: -30 * RAD, fov: 46, ...pose })
    return this.run(0.1)
  }

  pointer(type: string, x: number, y: number, o: object = {}): void {
    const e = new Event(type, { cancelable: true })
    Object.defineProperty(e, 'timeStamp', { value: this.t * 1000 })
    this.dom.dispatchEvent(Object.assign(e, { clientX: x, clientY: y, pointerId: 1, pointerType: 'mouse', button: 0, ctrlKey: false, shiftKey: false, metaKey: false, ...o }))
  }

  drag(x0: number, y0: number, x1: number, y1: number, seconds: number, o: object = {}): this {
    this.pointer('pointerdown', x0, y0, o)
    // A hand gathers way and slows down again.
    this.run(seconds, (s) => this.pointer('pointermove', x0 + (x1 - x0) * s * s * (3 - 2 * s), y0 + (y1 - y0) * s * s * (3 - 2 * s), o))
    return this
  }

  wheel(x: number, y: number, deltaY: number, o: object = {}): Event {
    const e = Object.assign(new Event('wheel', { cancelable: true }), { clientX: x, clientY: y, deltaY, deltaMode: 0, ctrlKey: false, ...o })
    this.dom.dispatchEvent(e)
    return e
  }

  key(type: 'keydown' | 'keyup', code: string, o: object = {}): Event {
    const e = Object.assign(new Event(type, { cancelable: true }), { code, key: code, ctrlKey: false, metaKey: false, altKey: false, shiftKey: false, ...o })
    this.page.dispatchEvent(e)
    return e
  }

  /** The point of the ground (at 20 m) that is drawn at a pixel. */
  under(x: number, y: number, pose: CameraPose = this.rig.pose): Vector3 {
    const c = new PerspectiveCamera(pose.fov, this.size.width / this.size.height, 1, 1e5)
    const v = this.camera.view
    if (v?.enabled) c.setViewOffset(v.fullWidth, v.fullHeight, v.offsetX, v.offsetY, v.width, v.height)
    c.position.set(pose.east, pose.up, -pose.north)
    c.rotation.set(pose.pitch, -pose.yaw, 0, 'YXZ')
    c.updateMatrixWorld()
    const far = new Vector3((x / this.size.width) * 2 - 1, 1 - (y / this.size.height) * 2, 0.5).unproject(c)
    const d = far.sub(c.position).normalize()
    return c.position.clone().addScaledVector(d, (20 - c.position.y) / d.y)
  }

  /** Where a point of the city is drawn, in pixels. */
  pixel(p: Vector3): { x: number; y: number } {
    this.camera.updateMatrixWorld()
    const v = p.clone().project(this.camera)
    return { x: ((v.x + 1) / 2) * this.size.width, y: ((1 - v.y) / 2) * this.size.height }
  }
}

/** Greatest accelerations between two moments of a log: metres, degrees and degrees of lens, each per second squared. */
function jolts(log: Scene['log'], from = -Infinity, to = Infinity) {
  const out = { move: 0, turn: 0, lens: 0, top: 0 }
  const speed = (a: Scene['log'][0], b: Scene['log'][0]) => {
    const [p, q] = [a.pose, b.pose]
    return [q.east - p.east, q.north - p.north, q.up - p.up, wrap(q.yaw - p.yaw), q.pitch - p.pitch, q.fov - p.fov].map((x) => x / b.dt)
  }
  for (let i = 2; i < log.length; i++) {
    const [a, b, c] = [log[i - 2]!, log[i - 1]!, log[i]!]
    if (b.t < from || b.t > to) continue
    const w = speed(b, c)
    const u = speed(a, b)
    const d = w.map((x, k) => (x - u[k]!) / c.dt)
    out.move = Math.max(out.move, Math.hypot(d[0]!, d[1]!, d[2]!))
    out.turn = Math.max(out.turn, Math.hypot(d[3]! * Math.cos(b.pose.pitch), d[4]!) / RAD)
    out.lens = Math.max(out.lens, Math.abs(d[5]!))
    out.top = Math.max(out.top, Math.hypot(w[0]!, w[1]!, w[2]!))
  }
  return out
}

/** A lorry going round a wide bend, 20 m a second. */
const lorry = (o: Partial<Followable> = {}): Followable => ({
  id: 'lorry',
  channel: 'road',
  title: 'Lorry',
  detail: '',
  basis: 'simulated',
  length: 18,
  pose: (ms) => {
    const a = ((ms - OPENING) / 1000) * 0.05
    return { x: 400 * Math.sin(a), y: 20, z: 400 * Math.cos(a), heading: Math.PI / 2 - a, speed: 20 }
  },
  ...o,
})

/** Something in the sky, for the eyes to follow while the camera stays where it is. */
const moon = (o: Partial<Followable> = {}): Followable =>
  lorry({ id: 'moon', channel: 'runway', length: 1, pose: () => null, gaze: (ms) => ({ yaw: 1.9 + ((ms - OPENING) / 3600000) * 0.26, pitch: 0.55 }), ...o })

const PLACE = { from: [500, -500, 100], to: [800, -600, 40], fov: 50 } as const
const OTHER = { from: [-560, 380, 60], to: [-150, 897, 46], fov: 56 } as const

/** Ways into each mode, left running at speed. */
const BEFORE: Record<string, (s: Scene) => void> = {
  film: (s) => {
    s.rig.startFlight(0.9)
    s.run(1)
  },
  journey: (s) => {
    s.at({ east: 300, north: 300, up: 140 })
    void s.rig.travel(PLACE)
    s.run(1.4)
  },
  ride: (s) => {
    s.at({ east: 100, north: -300, up: 60 })
    s.rig.follow(lorry())
    s.run(6)
  },
  walk: (s) => {
    s.at({ east: 60, north: 0, up: 40 })
    s.rig.stand(0, 0)
    s.run(5)
    s.key('keydown', 'KeyW')
    s.run(1)
    s.key('keyup', 'KeyW')
  },
  gaze: (s) => {
    s.at({ east: 100, north: -300, up: 60, yaw: 0.4 })
    s.rig.follow(moon())
    s.run(1.2)
  },
  coasting: (s) => {
    s.at({})
    s.drag(600, 300, 800, 420, 0.4)
    s.pointer('pointerup', 800, 420)
    s.run(0.05)
  },
}
/** Ways to change it. */
const CHANGE: Record<string, (s: Scene) => void> = {
  'a drag': (s) => void s.drag(500, 400, 560, 420, 0.3),
  'a drag round a point': (s) => void s.drag(500, 400, 560, 420, 0.3, { button: 2 }),
  'the wheel': (s) => void s.wheel(500, 400, -100),
  'a finger': (s) => void s.drag(500, 400, 560, 420, 0.3, { pointerType: 'touch' }),
  'a key': (s) => void s.key('keydown', 'KeyD'),
  'letting go': (s) => s.rig.release(),
  'a journey': (s) => void s.rig.travel(OTHER),
  'something to follow': (s) => s.rig.follow(lorry({ id: 'other' })),
  'something in the sky': (s) => s.rig.follow(moon({ id: 'star' })),
  'standing somewhere': (s) => s.rig.stand(50, 80),
  'the film': (s) => s.rig.startFlight(0.4),
}

describe('changing hands', () => {
  for (const fps of [60, 20])
    for (const [before, begin] of Object.entries(BEFORE))
      test(`from ${before}, ${fps} frames a second`, () => {
        for (const [name, change] of Object.entries(CHANGE)) {
          const s = new Scene(fps)
          begin(s)
          const at = s.t
          const was = jolts(s.log, at - 0.2)
          change(s)
          s.run(0.6)
          // The first frame shows where the camera was going anyway: no jump in place, direction or lens.
          const n = s.log.findIndex((f) => f.t > at + 1e-6)
          const [x, y, z] = [n - 2, n - 1, n].map((i) => s.log[i]!.pose) as [CameraPose, CameraPose, CameraPose]
          const stray = (k: keyof CameraPose) => (k === 'yaw' ? wrap(z.yaw - y.yaw - wrap(y.yaw - x.yaw)) : z[k] - 2 * y[k] + x[k])
          const what = `${before}, ${name}`
          const zooms = name === 'the wheel'
          // Where the camera keeps its place the wheel turns the lens.
          const lens = zooms && (before === 'walk' || before === 'gaze')
          expect(Math.hypot(stray('east'), stray('north'), stray('up')), `${what}: place`).toBeLessThan((zooms ? 10 : 0.1) + (0.2 * was.top) / fps)
          expect(Math.hypot(stray('yaw'), stray('pitch')) / RAD, `${what}: view`).toBeLessThan(0.3)
          expect(Math.abs(stray('fov')), `${what}: field of view`).toBeLessThan(lens ? 1 : 0.03)
          // And over the next half second.
          const j = jolts(s.log, at - 1.5 / fps, at + 0.6)
          const byHand = zooms || name === 'a finger' || name.includes('drag')
          // Nothing but a hand on the picture may be abrupt: speed has to change over a good part of a second.
          expect(j.move, `${what}: movement`).toBeLessThan(140 + 6 * was.top + (byHand ? 12000 : 0))
          expect(j.turn, `${what}: direction`).toBeLessThan(byHand ? 4000 : 200)
          expect(j.lens, `${what}: lens`).toBeLessThan(lens ? 800 : 25)
        }
      })

  test('the camera is taken over where it is, with the speed it has', () => {
    for (const before of ['film', 'journey', 'ride']) {
      const s = new Scene(60)
      BEFORE[before]!(s)
      const last = s.log.at(-1)!.pose
      const v = jolts(s.log, s.t - 0.05).top
      s.rig.release()
      s.frame()
      const now = s.rig.pose
      expect(s.rig.mode).toBe('free')
      expect(Math.hypot(now.east - last.east, now.north - last.north, now.up - last.up) * 60).toBeCloseTo(v, before === 'journey' ? -1 : 0)
      s.run(4)
      const rest = jolts(s.log, s.t - 0.1).top
      expect(rest).toBeLessThan(0.02 * v)
    }
  })

  test('the same hands give the same path at any frame rate', () => {
    const ends = [120, 60, 20].map((fps) => {
      const s = new Scene(fps)
      BEFORE['film']!(s)
      s.key('keydown', 'KeyW')
      s.run(1)
      s.key('keyup', 'KeyW')
      s.wheel(700, 500, -200)
      return s.run(3).rig.pose
    })
    for (const p of ends) {
      expect(p.east).toBeCloseTo(ends[0]!.east, -0.5)
      expect(p.north).toBeCloseTo(ends[0]!.north, -0.5)
      expect(p.up).toBeCloseTo(ends[0]!.up, 0)
    }
  })
})

describe('free camera', () => {
  test('a drag keeps the ground under the cursor', () => {
    for (const pitch of [-88, -50, -20])
      for (const o of [{}, { pointerType: 'touch' }]) {
        const s = new Scene().at({ pitch: pitch * RAD, yaw: 0.7 })
        s.drag(500, 420, 520, 430, 0.1, o).run(0.3)
        const held = s.under(520, 430)
        s.run(0.5, (k) => s.pointer('pointermove', 520 + 300 * k, 430 + 150 * k, o)).run(0.3)
        const p = s.pixel(held)
        expect(Math.hypot(p.x - 820, p.y - 580)).toBeLessThan(0.5)
        expect(s.rig.pose.pitch / RAD).toBeCloseTo(pitch, 6)
        expect(s.rig.pose.up).toBe(100)
      }
  })

  test('nor does it slip when an open panel moves the picture aside', () => {
    const s = new Scene().at({ pitch: -40 * RAD, yaw: 0.7 })
    // A panel 380 px wide on the right: the picture is centred in what is left.
    s.camera.setViewOffset(WIDTH, HEIGHT, 190, 0, WIDTH, HEIGHT)
    const there = s.under(420, 460)
    s.pointer('pointerdown', 420, 460)
    s.pointer('pointerup', 420, 460)
    s.run(0.6)
    const { ray } = s.taps.at(-1)!
    expect(ray.direction.angleTo(there.clone().sub(s.camera.position)) / RAD).toBeLessThan(0.01)
    s.drag(420, 460, 440, 460, 0.1).run(0.3)
    const held = s.under(440, 460)
    s.run(0.5, (k) => s.pointer('pointermove', 440 + 260 * k, 460 - 90 * k)).run(0.3)
    const p = s.pixel(held)
    expect(Math.hypot(p.x - 700, p.y - 370)).toBeLessThan(0.5)
  })

  test('towards the horizon a drag turns the head instead of racing across the county', () => {
    const s = new Scene().at({ up: 60, pitch: 0 })
    s.drag(600, 350, 900, 450, 0.5).run(0.2)
    expect(s.rig.pose).toMatchObject({ east: 0, north: 0, up: 60 })
    expect(s.rig.pose.yaw).toBeLessThan(-0.2)
    expect(s.rig.pose.pitch).toBeGreaterThan(0.05)
    // From the ground into the sky and back: no farther than a few heights, and home again.
    const far = new Scene().at({ up: 60, pitch: -10 * RAD })
    far.drag(600, 600, 600, 60, 0.6).run(0.2)
    expect(-far.rig.pose.north).toBeGreaterThan(40)
    expect(-far.rig.pose.north).toBeLessThan(400)
    far.run(0.6, (k) => far.pointer('pointermove', 600, 60 + 540 * k)).run(0.3)
    expect(Math.abs(far.rig.pose.north)).toBeLessThan(2)
    expect(far.rig.pose.pitch / RAD).toBeCloseTo(-10, 1)
  })

  test('a picture let go of coasts and comes to rest, one held still does not', () => {
    const flick = new Scene().at({ pitch: -60 * RAD })
    flick.pointer('pointerdown', 600, 300)
    flick.run(0.2, (k) => flick.pointer('pointermove', 600 + 200 * k, 300))
    flick.pointer('pointerup', 800, 300)
    const from = flick.rig.pose.east
    flick.run(1.5)
    const slid = flick.rig.pose.east - from
    flick.run(0.5)
    expect(slid).toBeLessThan(-15)
    expect(Math.abs(flick.rig.pose.east - from - slid)).toBeLessThan(0.2)
    const calm = new Scene().at({ pitch: -60 * RAD })
    calm.drag(600, 300, 800, 300, 0.2).run(0.3)
    calm.pointer('pointerup', 800, 300)
    const at = calm.rig.pose.east
    calm.run(1)
    expect(calm.rig.pose.east).toBeCloseTo(at, 1)
  })

  test('the right button swings round the point under the cursor', () => {
    for (const o of [{ button: 2 }, { ctrlKey: true }, { shiftKey: true }]) {
      const s = new Scene().at({ pitch: -35 * RAD })
      const at = s.under(700, 450)
      s.drag(700, 450, 800, 400, 0.5, o).run(0.3)
      const p = s.pixel(at)
      expect(Math.hypot(p.x - 700, p.y - 450)).toBeLessThan(6)
      expect(s.rig.pose.yaw).toBeGreaterThan(0.4)
      expect(s.rig.pose.pitch).toBeGreaterThan(-25 * RAD)
      expect(s.rig.pose.up).toBeLessThan(90)
    }
  })

  test('swung down to the ground the camera looks up instead, and comes back the same way', () => {
    const s = new Scene().at({ pitch: -35 * RAD })
    s.drag(600, 340, 600, 100, 0.6, { button: 2 }).run(0.3)
    expect(s.rig.pose.up).toBeGreaterThan(21.5)
    expect(s.rig.pose.pitch).toBeGreaterThan(5 * RAD)
    expect(jolts(s.log).move).toBeLessThan(9000)
    s.run(0.6, (k) => s.pointer('pointermove', 600, 100 + 240 * k, { button: 2 })).run(0.3)
    expect(s.rig.pose.pitch / RAD).toBeCloseTo(-35, -0.5)
    expect(s.rig.pose.up).toBeGreaterThan(85)
  })

  test('the wheel goes towards the cursor and back again', () => {
    const s = new Scene().at({ pitch: -40 * RAD })
    const at = s.under(800, 500)
    const e = s.wheel(800, 500, -300)
    expect(e.defaultPrevented).toBe(true)
    s.run(1.2)
    const p = s.pixel(at)
    expect(Math.hypot(p.x - 800, p.y - 500)).toBeLessThan(0.1)
    expect(s.rig.pose.up).toBeLessThan(70)
    s.wheel(800, 500, 300)
    s.run(1.2)
    expect(s.rig.pose.east).toBeCloseTo(0, 3)
    expect(s.rig.pose.up).toBeCloseTo(100, 3)
  })

  test('zooming at the horizon moves by heights, not by miles, and backwards always gains height', () => {
    const s = new Scene().at({ up: 60, pitch: 0 })
    s.wheel(600, 336, -300)
    s.run(1.2)
    expect(s.rig.pose.north).toBeGreaterThan(50)
    expect(s.rig.pose.north).toBeLessThan(400)
    const back = new Scene().at({ up: 30, pitch: -5 * RAD })
    const at = back.under(600, 420)
    for (let i = 0; i < 6; i++) {
      back.wheel(600, 420, 100)
      back.run(0.15)
    }
    back.run(1)
    expect(back.rig.pose.up).toBeGreaterThan(60)
    const p = back.pixel(at)
    expect(Math.hypot(p.x - 600, p.y - 420)).toBeLessThan(1)
  })

  test('a double click goes towards its point', () => {
    const s = new Scene().at({ pitch: -40 * RAD })
    const at = s.under(300, 500)
    for (let i = 0; i < 2; i++) {
      s.pointer('pointerdown', 300, 500)
      s.frame()
      s.pointer('pointerup', 300, 500)
      s.frame()
    }
    s.run(2)
    const p = s.pixel(at)
    expect(Math.hypot(p.x - 300, p.y - 500)).toBeLessThan(0.1)
    expect(s.rig.pose.up).toBeCloseTo(20 + 80 * Math.exp(-1.05), 0)
    expect(s.taps).toHaveLength(1)
  })

  test('an unhurried double click counts, also on a page that draws slowly, two single ones do not', () => {
    for (const fps of [60, 4])
      for (const [pause, twice] of [
        [0.1, true],
        [0.36, true],
        [0.9, false],
      ] as const)
        for (const o of [{}, { pointerType: 'touch' }]) {
          const s = new Scene(fps).at({ pitch: -40 * RAD })
          for (const start of [0, 0.08 + pause]) {
            // Told late, all at once, when the page has time; the events still know when they happened.
            const began = s.t
            s.t = began + start
            s.pointer('pointerdown', 300, 500, o)
            s.t = began + start + 0.08
            s.pointer('pointerup', 300, 500, o)
            s.t = began
          }
          s.run(2)
          expect(s.rig.pose.up < 60, `${fps} frames a second, ${pause} s between them`).toBe(twice)
          expect(s.taps).toHaveLength(twice ? 1 : 2)
        }
  })

  test('two fingers pinch, twist and tilt', () => {
    const touch = (id: number) => ({ pointerId: id, pointerType: 'touch' })
    const hands = (s: Scene, a: readonly number[], b: readonly number[], c: readonly number[], d: readonly number[]) => {
      s.pointer('pointerdown', a[0]!, a[1]!, touch(1))
      s.pointer('pointerdown', b[0]!, b[1]!, touch(2))
      s.run(0.6, (k) => {
        s.pointer('pointermove', a[0]! + (c[0]! - a[0]!) * k, a[1]! + (c[1]! - a[1]!) * k, touch(1))
        s.pointer('pointermove', b[0]! + (d[0]! - b[0]!) * k, b[1]! + (d[1]! - b[1]!) * k, touch(2))
      }).run(0.3)
    }
    // Looking straight down both fingers stay on their spot: closer, turned and moved at once.
    const s = new Scene().at({ pitch: -89 * RAD })
    const [p, q] = [s.under(500, 300), s.under(700, 300)]
    hands(s, [500, 300], [700, 300], [420, 260], [820, 420])
    expect(Math.hypot(s.pixel(p).x - 420, s.pixel(p).y - 260)).toBeLessThan(6)
    expect(Math.hypot(s.pixel(q).x - 820, s.pixel(q).y - 420)).toBeLessThan(6)
    // Both sliding up tilt towards the horizon round the middle between them.
    const t = new Scene().at({ pitch: -60 * RAD })
    const at = t.under(600, 400)
    hands(t, [500, 400], [700, 400], [500, 250], [700, 250])
    expect(t.rig.pose.pitch / RAD).toBeGreaterThan(-35)
    expect(Math.hypot(t.pixel(at).x - 600, t.pixel(at).y - 400)).toBeLessThan(2)
    // One finger lifts, the other goes on dragging, without a jolt.
    s.pointer('pointerup', 820, 420, touch(2))
    s.run(0.2)
    const before = { ...s.rig.pose }
    s.run(0.2, (k) => s.pointer('pointermove', 420 + 60 * k, 260, touch(1))).run(0.2)
    expect(Math.hypot(s.rig.pose.east - before.east, s.rig.pose.north - before.north)).toBeGreaterThan(2)
    expect(jolts(s.log, 0.2).move).toBeLessThan(4000)
  })

  test('keys move with the view, faster higher up, and stay out of text fields', () => {
    const s = new Scene().at({ yaw: Math.PI / 2 })
    const slow = new Scene().at({ yaw: Math.PI / 2, up: 24 })
    for (const x of [s, slow]) {
      x.key('keydown', 'KeyW')
      x.run(1)
      x.key('keyup', 'KeyW')
      x.run(1.5)
    }
    expect(s.rig.pose.east).toBeGreaterThan(40)
    expect(Math.abs(s.rig.pose.north)).toBeLessThan(0.01)
    expect(slow.rig.pose.east).toBeLessThan(10)
    const still = { ...s.rig.pose }
    const field = { closest: (q: string) => (q.includes('input') ? {} : null) }
    const typed = Object.assign(new Event('keydown', { cancelable: true }), { code: 'KeyW', key: 'w' })
    Object.defineProperty(typed, 'target', { value: field })
    s.page.dispatchEvent(typed)
    s.key('keydown', 'KeyA', { ctrlKey: true })
    s.run(0.5)
    expect(Math.hypot(s.rig.pose.east - still.east, s.rig.pose.north - still.north)).toBeLessThan(0.05)
    // A key held while the window loses the keyboard is not held for ever.
    s.key('keydown', 'KeyE')
    s.run(0.5)
    s.page.dispatchEvent(new Event('blur'))
    s.run(1.5)
    const yaw = s.rig.pose.yaw
    expect(yaw).toBeGreaterThan(Math.PI / 2 + 0.2)
    s.run(1)
    expect(s.rig.pose.yaw).toBeCloseTo(yaw, 3)
  })

  test('a click is told with its line of sight, a drag is not', () => {
    const s = new Scene().at({ pitch: -40 * RAD })
    s.pointer('pointerdown', 700, 500)
    s.run(0.05)
    s.pointer('pointermove', 701, 501)
    s.pointer('pointerup', 701, 501)
    s.run(0.5)
    expect(s.taps).toHaveLength(1)
    expect(s.taps[0]).toMatchObject({ x: 701, y: 501, pointerType: 'mouse' })
    const { ray } = s.taps[0]!
    const spot = s.rig.ground(ray)!
    const at = s.under(701, 501)
    expect(spot.east).toBeCloseTo(at.x, 0)
    expect(spot.north).toBeCloseTo(-at.z, 0)
    s.drag(700, 500, 760, 500, 0.2)
    s.pointer('pointerup', 760, 500)
    s.run(0.5)
    s.pointer('pointerdown', 700, 500, { button: 2 })
    s.pointer('pointerup', 700, 500, { button: 2 })
    s.run(0.5)
    expect(s.taps).toHaveLength(1)
  })

  test('hovering is told now and then, and ends with the pointer', () => {
    const s = new Scene().at({})
    const seen: (Ray | null)[] = []
    s.rig.onHover((t) => seen.push(t && t.ray))
    s.run(1, (k) => s.pointer('pointermove', 100 + 500 * k, 300))
    expect(seen.length).toBeGreaterThan(12)
    expect(seen.length).toBeLessThan(22)
    s.pointer('pointerleave', 600, 300)
    s.run(0.2)
    expect(seen.at(-1)).toBeNull()
  })
})

/** Fastest the shown camera moved between two moments, metres a second. */
const fastest = (s: Scene, from = -Infinity) => jolts(s.log, from).top
const finger = (id = 1) => ({ pointerId: id, pointerType: 'touch' })

describe('hasty hands', () => {
  test('two wheel turns at different places bend the way and do not fling the camera', () => {
    const s = new Scene().at({ up: 300, pitch: -12 * RAD })
    s.wheel(200, 640, -200)
    s.run(0.05)
    s.wheel(1000, 340, -200)
    s.run(1)
    expect(fastest(s)).toBeLessThan(2500)
    expect(jolts(s.log).turn).toBeLessThan(1)
  })

  test('the wheel turned back turns the camera round at once', () => {
    const s = new Scene().at({ up: 300, pitch: -40 * RAD })
    for (let i = 0; i < 8; i++) {
      s.wheel(600, 337, -100)
      s.run(0.03)
    }
    const n = s.log.length
    for (let i = 0; i < 3; i++) {
      s.wheel(600, 337, 100)
      s.run(0.03)
    }
    s.run(1)
    const up = s.log.slice(n).map((f) => f.pose.up)
    // Three notches back count as three, whatever the eight before them still had in store.
    expect(up.indexOf(Math.min(...up))).toBeLessThan(6)
    expect(up.at(-1)! - 20).toBeGreaterThan(1.5 * (Math.min(...up) - 20))
  })

  test('with the pointer in the sky the wheel goes ahead and keeps its height', () => {
    const s = new Scene().at({ up: 60, pitch: 5 * RAD })
    s.wheel(600, 60, -300)
    s.run(1.5)
    expect(s.rig.pose.up).toBeCloseTo(60, 6)
    expect(s.rig.pose.north).toBeGreaterThan(50)
    expect(s.rig.pose.pitch / RAD).toBeCloseTo(5, 6)
  })

  test('swinging round nothing turns the head', () => {
    const s = new Scene().at({ up: 60, pitch: 20 * RAD })
    s.drag(600, 60, 800, 90, 0.4, { button: 2 })
    s.pointer('pointerup', 800, 90, { button: 2 })
    s.run(1.5)
    expect(s.rig.pose.yaw).toBeGreaterThan(0.8)
    expect(Math.hypot(s.rig.pose.east, s.rig.pose.north, s.rig.pose.up - 60)).toBeLessThan(5)
  })

  test('two fingers that tilt down out of the sky end over what was ahead, not in orbit', () => {
    for (const [up, most] of [
      [22, 110],
      [60, 650],
    ] as const) {
      const s = new Scene(60, () => 20, { width: 390, height: 844 }).at({ up, pitch: 11 * RAD })
      s.pointer('pointerdown', 140, 220, finger(1))
      s.pointer('pointerdown', 250, 224, finger(2))
      s.run(0.7, (k) => {
        s.pointer('pointermove', 140, 220 + 380 * k, finger(1))
        s.pointer('pointermove', 250, 224 + 380 * k, finger(2))
      })
      s.pointer('pointerup', 140, 600, finger(1))
      s.pointer('pointerup', 250, 604, finger(2))
      s.run(1.5)
      expect(s.rig.pose.pitch / RAD).toBeLessThan(-60)
      expect(s.rig.pose.up - 20).toBeLessThan(most)
      expect(jolts(s.log).move).toBeLessThan(200 * up)
    }
  })

  test('a notch of the wheel is a notch while Ctrl is down, a trackpad pinch is finer', () => {
    const after = (deltaY: number, ctrlKey: boolean) => {
      const s = new Scene().at({ pitch: -40 * RAD })
      s.wheel(600, 337, deltaY, { ctrlKey })
      return s.run(1).rig.pose.up
    }
    expect(after(-100, true)).toBeCloseTo(after(-100, false), 6)
    expect(after(-6.25, true)).toBeLessThan(after(-6.25, false) - 3)
  })

  test('a flick that is over before the next frame still counts', () => {
    for (const o of [{}, finger()]) {
      const s = new Scene(20).at({ pitch: -60 * RAD })
      s.pointer('pointerdown', 600, 300, o)
      for (const x of [612, 640, 670]) s.pointer('pointermove', x, 300, o)
      s.pointer('pointerup', 670, 300, o)
      s.run(1)
      expect(s.rig.pose.east).toBeLessThan(-8)
      expect(s.taps).toHaveLength(0)
    }
  })

  test('a button let go of where the page cannot see it lets go when the mouse comes back', () => {
    const s = new Scene().at({ pitch: -60 * RAD })
    s.drag(600, 300, 700, 300, 0.3)
    s.pointer('pointermove', 710, 300, { buttons: 0 })
    s.run(2)
    const there = { ...s.rig.pose }
    s.pointer('pointermove', 300, 500, { buttons: 0 })
    s.run(0.5)
    expect(Math.hypot(s.rig.pose.east - there.east, s.rig.pose.north - there.north)).toBeLessThan(0.05)
  })

  test('the last finger of a pinch neither pulls nor taps', () => {
    const s = new Scene().at({ pitch: -60 * RAD })
    s.pointer('pointerdown', 500, 300, finger(1))
    s.pointer('pointerdown', 700, 300, finger(2))
    s.run(0.4, (k) => s.pointer('pointermove', 700 + 60 * k, 300, finger(2))).run(0.6)
    const there = { ...s.rig.pose }
    s.pointer('pointerup', 760, 300, finger(2))
    s.run(0.05)
    s.pointer('pointermove', 503, 304, finger(1))
    s.run(0.05)
    s.pointer('pointerup', 503, 304, finger(1))
    s.run(0.8)
    expect(Math.hypot(s.rig.pose.east - there.east, s.rig.pose.north - there.north, s.rig.pose.up - there.up)).toBeLessThan(0.5)
    expect(s.taps).toHaveLength(0)
  })

  test('one finger zooms after a double tap, two fingers that tap move away', () => {
    const slide = (dy: number) => {
      const s = new Scene().at({ pitch: -60 * RAD })
      const at = s.under(600, 300)
      s.pointer('pointerdown', 600, 300, finger())
      s.run(0.05)
      s.pointer('pointerup', 600, 300, finger())
      s.run(0.1)
      s.pointer('pointerdown', 602, 301, finger())
      s.run(0.4, (k) => s.pointer('pointermove', 602, 301 + dy * k, finger()))
      s.pointer('pointerup', 602, 301 + dy, finger())
      s.run(1)
      // It goes to and from the place of the taps, wherever the finger has slid to.
      const p = s.pixel(at)
      expect(Math.hypot(p.x - 600, p.y - 300)).toBeLessThan(8)
      return s.rig.pose.up - 20
    }
    expect(slide(120)).toBeLessThan(45)
    expect(slide(-120)).toBeGreaterThan(140)
    const s = new Scene().at({ pitch: -60 * RAD })
    s.pointer('pointerdown', 500, 300, finger(1))
    s.pointer('pointerdown', 640, 310, finger(2))
    s.run(0.1)
    s.pointer('pointerup', 500, 300, finger(1))
    s.pointer('pointerup', 640, 310, finger(2))
    s.run(1.2)
    expect(s.rig.pose.up - 20).toBeGreaterThan(150)
    expect(s.taps).toHaveLength(0)
  })

  test('the view stops softly at its steepest and the lens stays a lens', () => {
    const s = new Scene().at({ pitch: -20 * RAD })
    s.pointer('pointerdown', 600, 100, { button: 2 })
    s.run(0.1, (k) => s.pointer('pointermove', 600, 100 + 330 * k, { button: 2 }))
    s.pointer('pointerup', 600, 430, { button: 2 })
    s.run(1.5)
    expect(Math.min(...s.log.map((f) => f.pose.pitch))).toBeGreaterThanOrEqual(-1.553)
    expect(jolts(s.log, 0.3).turn).toBeLessThan(2500)
    // Closer and closer through the lens, on foot, and then up and away.
    const foot = new Scene().at({ up: 40 })
    foot.rig.stand(0, 0)
    foot.run(4)
    for (let i = 0; i < 4; i++) {
      foot.wheel(600, 337, -400)
      foot.run(0.04)
    }
    foot.key('keydown', 'KeyR')
    foot.run(2)
    for (const f of foot.log) expect(f.pose.fov).toBeGreaterThan(5)
  })
})

describe('ground, sky and the edge of the map', () => {
  /** A bluff 25 m high, as steep as the lidar shows it. */
  const bluff: Land = (e) => 5 + 25 * Math.min(1, Math.max(0, (e - 100) / 12))

  test('the camera slides over a bluff and never touches it', () => {
    for (const fps of [60, 20])
      for (const speed of [15, 60]) {
        const s = new Scene(fps, bluff).at({ east: -60, up: 12, yaw: Math.PI / 2, pitch: 0 })
        s.rig.set({ ...s.rig.pose })
        const k = speed > 20 ? { shiftKey: true } : {}
        s.key('keydown', 'KeyW', k)
        for (let i = 0; i < 40 && s.rig.pose.east < 130; i++) s.run(1)
        const low = Math.min(...s.log.map((f) => f.pose.up - bluff(f.pose.east, f.pose.north)))
        expect(low).toBeGreaterThan(1.59)
        expect(s.rig.pose.east).toBeGreaterThan(110)
        // It rises over a second or so instead of snapping up the wall.
        const rise = s.log.slice(1).map((f, i) => (f.pose.up - s.log[i]!.pose.up) / f.dt)
        expect(Math.max(...rise)).toBeLessThan(speed > 20 ? 45 : 30)
        expect(jolts(s.log).move).toBeLessThan(700)
      }
  })

  test('it cannot be driven into the ground or the river', () => {
    const land = new Scene().at({ up: 60, pitch: -70 * RAD })
    for (let i = 0; i < 40; i++) {
      land.wheel(600, 337, -300)
      land.run(0.1)
    }
    land.key('keydown', 'KeyF')
    land.run(2)
    expect(Math.min(...land.log.map((f) => f.pose.up))).toBeGreaterThan(21.599)
    const river = new Scene(60, () => -4).at({ up: 30 })
    river.key('keydown', 'KeyF')
    river.run(4)
    expect(river.rig.pose.up).toBeGreaterThan(4.599)
    expect(river.rig.pose.up).toBeLessThan(5)
  })

  test('it is set down on the ground and not dropped there', () => {
    const softly = (s: Scene, floor: number, from = 1) => {
      for (let i = Math.max(1, from); i < s.log.length; i++) {
        const [a, b] = [s.log[i - 1]!, s.log[i]!]
        const height = Math.max(0, a.pose.up - floor)
        expect((a.pose.up - b.pose.up) / b.dt).toBeLessThan(6.5 * height + 0.01)
      }
    }
    for (const fps of [60, 20])
      for (const shiftKey of [false, true]) {
        const s = new Scene(fps).at({ up: 220 })
        s.key('keydown', 'KeyF', { shiftKey })
        s.run(9)
        expect(s.rig.pose.up).toBeCloseTo(21.6, 1)
        softly(s, 21.6)
      }
    // Falling out of a journey at a height where nothing else would catch it.
    const s = new Scene().at({ up: 900, pitch: -80 * RAD })
    void s.rig.travel({ from: [60, 60, 24], to: [90, 90, 22] })
    s.run(1.7)
    s.rig.release()
    const from = s.log.length
    s.run(4)
    softly(s, 21.6, from + 1)
  })

  test('finer ground that has just arrived lifts the camera, it does not throw it', () => {
    let fine = false
    const s = new Scene(60, (e) => (fine ? 21.2 : 20) + 0.01 * e).at({ up: 21.6 })
    s.key('keydown', 'KeyW')
    s.run(1)
    fine = true
    s.run(1.5)
    const steps = s.log.slice(1).map((f, i) => f.pose.up - s.log[i]!.pose.up)
    expect(Math.max(...steps)).toBeLessThan(0.06)
    for (const f of s.log) expect(f.pose.up).toBeGreaterThan(20.4 + 0.01 * f.pose.east)
    expect(s.rig.pose.up).toBeGreaterThan(22.79)
  })

  test('there is an end to the sky and to the county', () => {
    const s = new Scene().at({ pitch: -60 * RAD })
    for (let i = 0; i < 60; i++) {
      s.wheel(600, 337, 400)
      s.run(0.1)
    }
    s.run(2)
    expect(s.rig.pose.up).toBeGreaterThan(12000)
    expect(s.rig.pose.up).toBeLessThanOrEqual(14000)
    s.key('keydown', 'KeyD', { shiftKey: true })
    s.run(20)
    const far = Math.hypot(s.rig.pose.east, s.rig.pose.north)
    expect(far).toBeGreaterThan(36000)
    expect(far).toBeLessThanOrEqual(38001)
  })
})

describe('journeys', () => {
  test('arrive exactly, in 2.5 to 7 seconds, and say so', async () => {
    const trips = [
      [{ east: 520, north: -480, up: 90 }, PLACE],
      [{ east: -400, north: 300, up: 30 }, PLACE],
      [{ east: 9000, north: 12000, up: 900 }, OTHER],
      [{ east: 0, north: 0, up: 8000, pitch: -80 * RAD }, PLACE],
    ] as const
    for (const [from, to] of trips) {
      const s = new Scene().at(from)
      let arrived: boolean | null = null
      const t = s.t
      const trip = s.rig.travel(to).then((ok) => (arrived = ok))
      expect(s.rig.mode).toBe('travel')
      while (s.rig.mode === 'travel' && s.t < 20) s.frame()
      await trip
      expect(arrived).toBe(true)
      expect(s.t - t).toBeGreaterThan(2.4)
      expect(s.t - t).toBeLessThan(7.1)
      const p = s.rig.pose
      expect(Math.hypot(p.east - to.from[0], p.north - to.from[1], p.up - to.from[2])).toBeLessThan(0.05)
      const [e, n, u] = [to.to[0] - to.from[0], to.to[1] - to.from[1], to.to[2] - to.from[2]]
      expect(wrap(p.yaw - Math.atan2(e, n))).toBeCloseTo(0, 4)
      expect(p.pitch).toBeCloseTo(Math.atan2(u, Math.hypot(e, n)), 4)
      expect(p.fov).toBeCloseTo(to.fov, 2)
      expect(Math.min(...s.log.map((f) => f.pose.up))).toBeGreaterThan(21.59)
      expect(s.modes).toEqual(['travel', 'free'])
    }
  })

  test('a hand on the way ends them, and so does the next journey', async () => {
    const s = new Scene().at({ east: -400 })
    const first = s.rig.travel(PLACE)
    s.run(1)
    const second = s.rig.travel(OTHER)
    expect(await first).toBe(false)
    s.run(1)
    s.wheel(600, 300, 100)
    s.frame()
    expect(await second).toBe(false)
    expect(s.rig.mode).toBe('free')
  })

  test('from a look at the sky they pull back upwards and not down between the houses', () => {
    const s = new Scene().at({ east: 380, north: -545, up: 60, pitch: 40 * RAD })
    void s.rig.travel({ from: [-1200, 5200, 120], to: [-1100, 6200, 60] })
    while (s.rig.mode === 'travel') s.frame()
    // Heights a second: what makes a flight look calm or mad.
    const pace = s.log.slice(1).map((f, i) => Math.hypot(f.pose.east - s.log[i]!.pose.east, f.pose.north - s.log[i]!.pose.north) / f.dt / (f.pose.up - 20))
    expect(Math.max(...pace)).toBeLessThan(14)
    expect(Math.min(...s.log.map((f) => f.pose.up))).toBeGreaterThan(55)
    expect(Math.min(...s.log.map((f) => f.pose.pitch))).toBeGreaterThanOrEqual(-1.553)
  })

  test('cross a hill without touching it', () => {
    const hill: Land = (e, n) => 20 + 260 * Math.exp(-((e - 500) ** 2 + n ** 2) / 90000)
    const s = new Scene(60, hill).at({ up: 60, yaw: Math.PI / 2, pitch: 0 })
    void s.rig.travel({ from: [1000, 0, 60], to: [1100, 0, 55] })
    while (s.rig.mode === 'travel') s.frame()
    expect(Math.min(...s.log.map((f) => f.pose.up - hill(f.pose.east, f.pose.north)))).toBeGreaterThan(8)
  })

  test('a cut goes through dark and waits for the city there', async () => {
    const s = new Scene().at({ east: -400 })
    s.loaded = false
    const trip = s.rig.travel(PLACE, { cut: true })
    s.run(0.6)
    expect(s.fade.value).toBe(0)
    s.loaded = true
    s.run(0.1)
    expect(await trip).toBe(true)
    s.run(0.6)
    expect(s.fade.value).toBe(1)
    expect(s.rig.pose.east).toBeCloseTo(PLACE.from[0], 6)
    expect(s.rig.mode).toBe('free')
    // The leap itself is never seen.
    for (let i = 1; i < s.log.length; i++) {
      const [a, b] = [s.log[i - 1]!, s.log[i]!]
      if (Math.abs(a.pose.east - b.pose.east) > 1) expect(b.fade).toBe(0)
    }
    // A hand during the fade keeps the camera where it is.
    const no = s.rig.travel(OTHER, { cut: true })
    s.run(0.1)
    s.wheel(600, 300, 10)
    s.run(1)
    expect(await no).toBe(false)
    expect(s.fade.value).toBe(1)
    expect(Math.abs(s.rig.pose.east - PLACE.from[0])).toBeLessThan(20)
  })
})

describe('following', () => {
  /** Bearing and distance of the camera from the lorry, and where it is on the screen. */
  const seen = (s: Scene, f: Followable) => {
    const q = f.pose(s.ms)!
    const p = s.rig.pose
    const [e, n] = [p.east - q.x, p.north + q.z]
    return { behind: Math.abs(wrap(Math.atan2(e, n) - q.heading)) / RAD, away: Math.hypot(e, n, p.up - q.y), up: p.up - q.y, ...s.pixel(new Vector3(q.x, q.y, q.z)) }
  }

  test('sits behind and above, in proportion to the length, and turns along', () => {
    const aways = [5, 18, 345].map((length) => {
      const s = new Scene().at({ east: 100, north: -300, up: 60 })
      const f = lorry({ length })
      s.rig.follow(f)
      expect(s.rig.following).toBe(f)
      s.run(12)
      const v = seen(s, f)
      expect(v.behind).toBeGreaterThan(135)
      expect(v.up).toBeGreaterThan(4)
      expect(Math.abs(v.x - WIDTH / 2)).toBeLessThan(20)
      expect(Math.abs(v.y - HEIGHT / 2)).toBeLessThan(90)
      return v.away
    })
    expect(aways[0]).toBeLessThan(35)
    expect(aways[1]).toBeGreaterThan(aways[0]!)
    expect(aways[2]).toBeGreaterThan(200)
  })

  test('the visitor looks at it from anywhere without letting go, until a movement key', () => {
    const s = new Scene().at({ east: 100, north: -300, up: 60 })
    const f = lorry()
    s.rig.follow(f)
    s.run(6)
    const before = seen(s, f)
    s.drag(500, 300, 800, 200, 0.5)
    s.pointer('pointerup', 800, 200)
    s.wheel(600, 300, 400)
    s.run(1)
    const after = seen(s, f)
    expect(s.rig.mode).toBe('follow')
    expect(Math.abs(after.behind - before.behind)).toBeGreaterThan(20)
    expect(after.away).toBeGreaterThan(before.away * 1.8)
    expect(Math.abs(after.x - WIDTH / 2)).toBeLessThan(20)
    s.key('keydown', 'KeyW')
    s.frame()
    expect(s.rig.mode).toBe('free')
    expect(s.rig.following).toBeNull()
  })

  test('a double click sits down by its shoulder and looks where it goes, another one goes back', () => {
    for (const length of [18, 54, 345]) {
      const s = new Scene().at({ east: 100, north: -300, up: 60 })
      const f = lorry({ length })
      s.rig.follow(f)
      s.run(8)
      const chase = seen(s, f)
      const click = () => {
        for (let i = 0; i < 2; i++) {
          s.pointer('pointerdown', 600, 300)
          s.frame()
          s.pointer('pointerup', 600, 300)
          s.frame()
        }
      }
      const from = s.t
      click()
      s.run(5)
      expect(jolts(s.log, from - 0.1).move).toBeLessThan(120 + 3 * length)
      expect(jolts(s.log, from - 0.1).turn).toBeLessThan(120)
      expect(s.rig.mode).toBe('follow')
      const q = f.pose(s.ms)!
      const p = s.rig.pose
      const shoulder = seen(s, f)
      expect(Math.abs(wrap(p.yaw - q.heading)) / RAD).toBeLessThan(12)
      expect(shoulder.up).toBeLessThan(chase.up)
      expect(shoulder.behind).toBeGreaterThan(130)
      expect(shoulder.away).toBeGreaterThan(length * 0.5)
      expect(shoulder.away).toBeLessThan(length * 0.5 + 45)
      // In the picture, but not in the way.
      expect(shoulder.x).toBeGreaterThan(-WIDTH * 0.1)
      expect(shoulder.x).toBeLessThan(WIDTH * 1.1)
      expect(Math.abs(shoulder.x - WIDTH / 2)).toBeGreaterThan(40)
      click()
      s.run(6)
      expect(seen(s, f).away).toBeCloseTo(chase.away, 0)
      expect(Math.abs(seen(s, f).x - WIDTH / 2)).toBeLessThan(20)
    }
  })

  test('survives a clock that runs fast, backwards or leaps, and ends when the thing is gone', () => {
    const f = lorry()
    const gone = OPENING + 3600000
    const s = new Scene().at({ east: 100, north: -300, up: 60 })
    s.rig.follow({ ...f, pose: (ms) => (ms > gone ? null : f.pose(ms)) })
    s.run(6)
    for (const rate of [60, -60, -1, 1]) {
      s.rate = rate
      s.run(1.5)
      const v = seen(s, f)
      expect(v.away).toBeLessThan(120)
      expect(Math.abs(v.x - WIDTH / 2)).toBeLessThan(40)
    }
    s.ms += 1800000
    s.run(3)
    expect(seen(s, f).away).toBeLessThan(120)
    s.ms = gone - 200
    s.run(2)
    const last = { ...s.rig.pose }
    expect(s.rig.mode).toBe('free')
    s.run(1)
    expect(Math.hypot(s.rig.pose.east - last.east, s.rig.pose.north - last.north)).toBeLessThan(30)
    // Asking for something that is not there leaves the camera where it is.
    s.rig.follow({ ...f, id: 'ghost', pose: () => null })
    s.run(0.2)
    expect(s.rig.mode).toBe('free')
  })

  test('when the clock is set to another time the picture is the same one there, from the first frame', () => {
    const s = new Scene().at({ east: 100, north: -300, up: 60 })
    const f = lorry()
    s.rig.follow(f)
    s.run(8)
    const before = seen(s, f)
    s.ms += 5400000
    s.frame()
    for (const wait of [0, 0.5]) {
      s.run(wait || 1 / 60)
      const after = seen(s, f)
      expect(after.behind).toBeCloseTo(before.behind, 0)
      expect(after.away).toBeCloseTo(before.away, 0)
      expect(Math.hypot(after.x - before.x, after.y - before.y)).toBeLessThan(6)
    }
  })

  test('and it is the same picture in the valley as on the hill, after an hour or after a minute', () => {
    const land = (_: number, north: number) => 40 + 25 * Math.tanh(north / 60)
    for (const fps of [60, 20]) {
      const s = new Scene(fps, land).at({ east: 100, north: -300, up: 90 })
      const f = lorry()
      const over = { ...f, pose: (ms: number) => ((q) => ({ ...q, y: land(q.x, -q.z) + 1 }))(f.pose(ms)!) }
      s.rig.follow(over)
      s.run(8)
      for (const minutes of [60, 1, -7, 61, -240, 1, 1]) {
        const before = seen(s, over)
        const from = s.log.length
        s.ms += minutes * 60000
        s.run(0.2)
        const after = seen(s, over)
        // Where a slope is in the way the camera stands higher, but the lorry stays in the middle.
        expect(Math.hypot(after.x - before.x, after.y - before.y), `${minutes} min at ${fps} fps`).toBeLessThan(8)
        expect(Math.abs(after.behind - before.behind)).toBeLessThan(4)
        for (const v of s.log.slice(from)) expect(v.pose.up).toBeGreaterThan(land(v.pose.east, v.pose.north) + 1.59)
        s.run(2)
      }
    }
  })

  test('left while the clock races, the camera glides on and does not end in the next county', () => {
    const s = new Scene().at({ east: 100, north: -300, up: 60 })
    s.rig.follow(lorry({ pose: (ms) => ({ x: 0, y: 20, z: (-(ms - OPENING) / 1000) * 25, heading: 0, speed: 25 }) }))
    s.run(6)
    s.rate = 600
    s.run(2)
    const { north } = s.rig.pose
    s.rig.release()
    s.run(6)
    expect(Math.abs(s.rig.pose.north - north)).toBeLessThan(700)
    expect(fastest(s, s.t - 0.5)).toBeLessThan(0.1)
  })

  test('turns the eyes to something in the sky and keeps its place, until it sets', () => {
    const s = new Scene(60).at({ east: 100, north: -300, up: 60, yaw: 0.4 })
    let up = true
    const place = moon().gaze!
    s.rig.follow(moon({ gaze: (ms, from) => (up ? place(ms, from) : null) }))
    s.run(5)
    expect(s.rig.mode).toBe('follow')
    const { pose } = s.rig
    expect([pose.east, pose.north, pose.up].map(Math.round)).toEqual([100, -300, 60])
    // It stands in the upper half of the picture, in the middle across.
    const sky = place(s.ms, { east: 0, north: 0, up: 0 })!
    expect(Math.abs(wrap(pose.yaw - sky.yaw)) / RAD).toBeLessThan(0.5)
    const above = (sky.pitch - pose.pitch) / RAD
    expect(above).toBeGreaterThan(3)
    expect(above).toBeLessThan(pose.fov / 2)
    // A drag looks past it without letting go.
    s.drag(600, 300, 700, 330, 0.4)
    s.pointer('pointerup', 700, 330)
    s.run(1.5)
    expect(s.rig.mode).toBe('follow')
    expect(Math.abs(wrap(s.rig.pose.yaw - sky.yaw)) / RAD).toBeGreaterThan(3)
    up = false
    s.run(0.2)
    expect(s.rig.mode).toBe('free')
  })

  test('letting go of nothing does not stop a film or a journey', () => {
    const s = new Scene()
    s.rig.startFlight()
    s.run(0.5)
    s.rig.follow(null)
    s.run(0.1)
    expect(s.rig.mode).toBe('flight')
  })
})

describe('on foot', () => {
  const stand = (fps = 60) => {
    const s = new Scene(fps).at({ up: 200, pitch: -60 * RAD, yaw: 0.3 })
    s.rig.stand(40, 60)
    return s.run(7)
  }

  test('lands with eyes at 1.65 m, looking level', () => {
    const p = stand().rig.pose
    expect(p).toMatchObject({ east: expect.closeTo(40, 1), north: expect.closeTo(60, 1), up: expect.closeTo(21.65, 2) })
    expect(Math.abs(p.pitch / RAD)).toBeLessThan(5)
  })

  test('walks at 1.4 m a second, runs at 5, with a finger too', () => {
    const s = stand()
    const way = (seconds: number) => {
      const a = { ...s.rig.pose }
      s.run(seconds)
      return Math.hypot(s.rig.pose.east - a.east, s.rig.pose.north - a.north)
    }
    s.key('keydown', 'KeyW')
    s.run(1)
    expect(way(1)).toBeCloseTo(1.4, 2)
    s.key('keyup', 'KeyW')
    s.key('keydown', 'KeyW', { shiftKey: true })
    s.run(1.5)
    expect(way(1)).toBeCloseTo(5, 2)
    s.key('keyup', 'KeyW')
    s.run(1.5)
    s.pointer('pointerdown', 600, 300, { pointerType: 'touch' })
    s.run(1.8)
    expect(way(1)).toBeCloseTo(1.4, 2)
    const yaw = s.rig.pose.yaw
    s.run(0.5, (k) => s.pointer('pointermove', 600 - 200 * k, 300, { pointerType: 'touch' }))
    expect(s.rig.pose.yaw).toBeGreaterThan(yaw + 0.1)
    expect(way(1)).toBeCloseTo(1.4, 1)
    s.pointer('pointerup', 400, 300, { pointerType: 'touch' })
    s.run(2)
    expect(way(1)).toBeLessThan(0.01)
    expect(s.rig.mode).toBe('stand')
    expect(s.rig.pose.up).toBeCloseTo(21.65, 2)
  })

  test('keeps its eyes at one height while the ground goes up and down', () => {
    const land: Land = (_, n) => 20 + 0.35 * Math.min(40, Math.max(0, n - 70)) - 0.25 * Math.min(40, Math.max(0, n - 130))
    for (const fps of [60, 20]) {
      const s = new Scene(fps, land).at({ up: 200, pitch: -60 * RAD, yaw: 0 })
      s.rig.stand(40, 60)
      s.run(7)
      const from = s.log.length
      s.key('keydown', 'KeyW', { shiftKey: true })
      s.run(24)
      expect(s.rig.pose.north).toBeGreaterThan(170)
      for (const f of s.log.slice(from)) {
        const eyes = f.pose.up - land(f.pose.east, f.pose.north)
        expect(eyes).toBeGreaterThan(1.3)
        expect(eyes).toBeLessThan(2.05)
      }
    }
  })

  test('a drag looks around on the spot', () => {
    const s = stand()
    const p = { ...s.rig.pose }
    s.drag(600, 300, 800, 380, 0.4).run(0.2)
    s.pointer('pointerup', 800, 380)
    s.run(1)
    expect(s.rig.mode).toBe('stand')
    expect(s.rig.pose).toMatchObject({ east: p.east, north: p.north })
    expect(s.rig.pose.yaw).toBeLessThan(p.yaw - 0.1)
    expect(s.rig.pose.pitch).toBeGreaterThan(p.pitch + 0.03)
  })

  test('rising or zooming out leaves', () => {
    const s = stand()
    s.wheel(600, 300, -300)
    s.run(1)
    expect(s.rig.mode).toBe('stand')
    expect(s.rig.pose.fov).toBeLessThan(40)
    for (let i = 0; i < 8 && s.rig.mode === 'stand'; i++) {
      s.wheel(600, 300, 200)
      s.run(0.1)
    }
    s.run(3)
    expect(s.rig.mode).toBe('free')
    expect(s.rig.pose.up).toBeGreaterThan(35)
    const r = stand()
    r.key('keydown', 'KeyR')
    r.run(1.5)
    expect(r.rig.mode).toBe('free')
    expect(r.rig.pose.up).toBeGreaterThan(24)
  })

  test('looks along the street and steps out from under a roof', () => {
    // Two rows of houses along a street that runs north east, 14 m wide.
    const a = 40 * RAD
    const s = new Scene()
    const inside = (e: number, n: number) => {
      const off = Math.abs(e * Math.cos(a) - n * Math.sin(a))
      return off > 7 && off < 40
    }
    s.world.add({
      name: 'houses',
      pick(ray: Ray) {
        for (let t = 0; t < 1100; t += 0.5) {
          const [x, y, z] = [ray.origin.x + ray.direction.x * t, ray.origin.y + ray.direction.y * t, ray.origin.z + ray.direction.z * t]
          if (y < 32 && y > 20 && inside(x, -z)) return { title: '', detail: '', at: new Vector3(x, y, z), distance: t }
        }
        return null
      },
    })
    s.at({ up: 200, pitch: -60 * RAD, yaw: 0 })
    s.rig.stand(12, 2)
    s.run(7)
    const p = s.rig.pose
    expect(inside(p.east, p.north)).toBe(false)
    expect(Math.abs(wrap(p.yaw - a)) / RAD).toBeLessThan(7)
    // Walking into a wall ends in front of it.
    s.key('keydown', 'KeyD')
    s.run(12)
    expect(inside(s.rig.pose.east, s.rig.pose.north)).toBe(false)
  })
})

describe('the film', () => {
  /** A scene whose clock the film may set, wired as the app does it. */
  const cinema = (from?: number, fps = 60) => {
    const s = new Scene(fps)
    const clock = new Clock(OPENING)
    s.rig.conduct(clock)
    const times: { ms: number; rate: number; dt: number }[] = []
    const run = (seconds: number) => {
      for (let i = 0; i < seconds * fps; i++) {
        s.ms = clock.tick(1 / fps)
        s.rig.update(1 / fps, s.ms)
        s.t += 1 / fps
        s.log.push({ t: s.t, dt: 1 / fps, pose: { ...s.rig.pose }, fade: s.fade.value })
        times.push({ ms: clock.ms, rate: clock.rate, dt: 1 / fps })
      }
    }
    if (from !== undefined) s.rig.startFlight(from)
    return { s, clock, times, run, film: new Film(OPENING) }
  }
  /** The clock may run fast, but it never leaps and its speed never does either. */
  const smooth = (times: { ms: number; rate: number; dt: number }[]) => {
    let leap = 0
    let jolt = 0
    for (let i = 1; i < times.length; i++) {
      const [a, b] = [times[i - 1]!, times[i]!]
      const most = Math.max(Math.abs(a.rate), Math.abs(b.rate))
      leap = Math.max(leap, Math.abs((b.ms - a.ms) / 1000 / b.dt - (a.rate + b.rate) / 2) / (0.045 * most + 1))
      jolt = Math.max(jolt, Math.abs(b.rate - a.rate) / ((150 + 16 * most) * b.dt))
    }
    expect(leap).toBeLessThan(1)
    expect(jolt).toBeLessThan(1)
  }

  test('begins with its first picture and sets the clock', () => {
    const { s, clock, run, film } = cinema(0)
    s.rig.update(0, clock.ms)
    expect(s.rig.mode).toBe('flight')
    const first = filmPose(0, WIDTH / HEIGHT, 3)
    expect(s.rig.pose.east).toBeCloseTo(first.east, 9)
    expect(s.rig.pose.up).toBeCloseTo(first.up, 9)
    expect(clock.ms).toBeCloseTo(OPENING, -1)
    run(60)
    expect(s.rig.flight.progress * FILM_SECONDS).toBeCloseTo(60, 5)
    expect(clock.ms).toBeCloseTo(film.timeAt(60 / FILM_SECONDS), -1)
    expect(clock.rate).toBeGreaterThan(20)
    expect(s.rig.conducting).toEqual({ ms: clock.ms, rate: clock.rate })
  })

  test('goes round without a seam in picture or time', () => {
    const { s, times, run, clock } = cinema(0.93, 30)
    run(30)
    expect(s.rig.mode).toBe('flight')
    expect(s.rig.flight.progress).toBeLessThan(0.1)
    expect(jolts(s.log).move).toBeLessThan(8)
    expect(jolts(s.log).turn).toBeLessThan(4)
    smooth(times)
    // The next evening.
    expect(Math.abs(clock.ms - openingMoment(OPENING + 86400000))).toBeLessThan(120000)
  })

  test('leaves the clock alone once somebody has set it', () => {
    const { s, clock, run } = cinema(0.2)
    run(1)
    clock.seek(clock.ms + 7200000)
    clock.run(60)
    const from = clock.ms
    run(1)
    expect(s.rig.mode).toBe('flight')
    expect(s.rig.conducting).toBeNull()
    expect(clock.ms - from).toBeCloseTo(60000, -2)
    // The same without being told: the time handed to the rig is not the one it asked for.
    const t = new Scene()
    t.rig.startFlight(0.2)
    t.rig.update(1 / 60, OPENING)
    const asked = t.rig.conducting!
    t.rig.update(1 / 60, asked.ms + 1000 / 60)
    expect(t.rig.conducting).not.toBeNull()
    t.rig.update(1 / 60, asked.ms - 600000)
    expect(t.rig.conducting).toBeNull()
  })

  test('hands back a clock that runs at the pace of life', () => {
    // At its fastest: the day after the film goes by in seconds.
    const { s, clock, times, run } = cinema(215 / FILM_SECONDS)
    run(1)
    expect(clock.rate).toBeGreaterThan(5000)
    s.wheel(600, 300, 100)
    run(3)
    expect(s.rig.mode).toBe('free')
    expect(clock.rate).toBe(1)
    expect(s.rig.conducting).toBeNull()
    smooth(times)
    expect(s.rig.flight.resumable).toBe(true)
    expect(s.rig.flight.progress).toBeCloseTo(216 / FILM_SECONDS, 3)
  })

  test('is picked up again where it was left, picture and time together', () => {
    const { s, clock, times, run, film } = cinema(0.4)
    run(2)
    s.rig.release()
    run(3)
    void s.rig.travel(OTHER)
    run(8)
    s.rig.startFlight()
    run(14)
    expect(s.rig.mode).toBe('flight')
    const { progress } = s.rig.flight
    expect(progress * FILM_SECONDS).toBeGreaterThan(0.4 * FILM_SECONDS + 8)
    expect(Math.abs(clock.ms - film.timeAt(progress))).toBeLessThan(5000)
    const now = filmPose(progress, WIDTH / HEIGHT, 3)
    expect(Math.hypot(s.rig.pose.east - now.east, s.rig.pose.north - now.north, s.rig.pose.up - now.up)).toBeLessThan(0.01)
    smooth(times)
    // In another month it is that month's evening.
    s.rig.release()
    run(1)
    clock.seek(OPENING - 40 * 86400000)
    s.rig.startFlight(0.6)
    run(10)
    expect(Math.abs(clock.ms - new Film(OPENING - 40 * 86400000).timeAt(s.rig.flight.progress))).toBeLessThan(5000)
  })

  test('shows the old bridges in the minute a train crosses them, and the clock never leaps for it', () => {
    const due = fromLocal(2026, 12, 24, 22, 36)
    const pose = (ms: number) => ({ x: RAIL_CROSSING.east + ((ms - due) / 1000) * 11, y: 35, z: -RAIL_CROSSING.north, heading: Math.PI / 2, speed: 11 })
    // From the beginning, and joining the film when the way to that minute is already being made.
    for (const from of [0, 45 / FILM_SECONDS]) {
      const { s, clock, times, run } = cinema()
      s.world.add({ name: 'rail', followables: () => [lorry({ id: 'freight', channel: 'rail', length: 1800, pose })] })
      s.at({ east: 300 })
      s.rig.startFlight(from)
      while (s.rig.flight.progress * FILM_SECONDS < BRIDGES) run(1)
      expect(Math.abs(clock.ms - due)).toBeLessThan(45000)
      smooth(times)
    }
  })

  test('with less motion every way there is a cut, and the film still runs', () => {
    const { s, run } = cinema()
    s.at({ east: 300 })
    s.rig.calm = true
    s.rig.startFlight(0.5)
    run(3)
    expect(s.log.filter((f) => f.fade === 0).length).toBeGreaterThan(2)
    expect(s.fade.value).toBe(1)
    expect(s.rig.mode).toBe('flight')
    expect(s.rig.flight.progress).toBeGreaterThan(0.5)
    for (const go of [() => s.rig.follow(lorry()), () => s.rig.stand(0, 0), () => void s.rig.travel(PLACE)]) {
      const from = s.log.length
      go()
      run(2)
      const seen = s.log.slice(from - 1)
      expect(s.fade.value).toBe(1)
      for (let i = 1; i < seen.length; i++) {
        const [a, b] = [seen[i - 1]!, seen[i]!]
        if (Math.hypot(a.pose.east - b.pose.east, a.pose.north - b.pose.north) > 3) expect(b.fade).toBe(0)
      }
    }
  })

  test('follows the river: the opening floats 3 m above it at any stage', () => {
    for (const water of [-3.6, 3, 14.8]) {
      const s = new Scene()
      G.uWaterLevel.value = water
      s.rig.startFlight(0)
      s.run(3)
      expect(s.rig.pose.up - water).toBeCloseTo(3, 1)
    }
  })

  test('glides after a river that a lever moves at a stroke, and never goes under', () => {
    for (const fps of [60, 20]) {
      const s = new Scene(fps)
      s.rig.startFlight(0)
      s.run(3)
      let water = 3
      // A foot up, half a meter down, up a flood and all the way back.
      for (const to of [3.3, 2.8, 14.8, 3]) {
        const from = s.log.length
        const rise = Math.max(0, to - water)
        water = G.uWaterLevel.value = to
        s.run(5)
        const seen = s.log.slice(from - 1).map((f) => f.pose.up)
        // Lifted at once only as far as it has to be to stay dry.
        const most = Math.max(0.03, rise - 1) + 12 / fps
        for (let i = 1; i < seen.length; i++) {
          expect(Math.abs(seen[i]! - seen[i - 1]!)).toBeLessThan(i === 1 ? most : 12 / fps)
          expect(seen[i]!).toBeGreaterThan(to + 0.3)
        }
        expect(s.rig.pose.up).toBeCloseTo(filmPose(s.rig.flight.progress, WIDTH / HEIGHT, to).up, 1)
      }
    }
  })
})

describe('a view as text', () => {
  test('comes back to within 0.1 m and 0.01 degrees', () => {
    let seed = 7
    const next = (from: number, to: number) => from + ((seed = (seed * 48271) % 2147483647) / 2147483647) * (to - from)
    for (let i = 0; i < 400; i++) {
      const p = { east: next(-38000, 38000), north: next(-38000, 38000), up: next(-2, 14000), yaw: next(-20, 20), pitch: next(-1.55, 1.4), fov: next(12, 78) }
      const text = viewToHash(p)
      const q = hashToView(text)!
      expect(text.length).toBeLessThan(50)
      expect(text).toMatch(/^[-\d.,]+$/u)
      for (const k of ['east', 'north', 'up', 'fov'] as const) expect(Math.abs(q[k] - p[k])).toBeLessThanOrEqual(0.0501)
      expect(Math.abs(wrap(q.yaw - p.yaw)) / RAD).toBeLessThanOrEqual(0.00501)
      expect(Math.abs(q.pitch - p.pitch) / RAD).toBeLessThanOrEqual(0.00501)
      // The same view always reads the same.
      expect(viewToHash(q)).toBe(text)
    }
  })

  test('is short, wraps the compass and shrugs off nonsense', () => {
    expect(viewToHash({ east: 412.5, north: -530.12, up: 64, yaw: 98.25 * RAD, pitch: -12.3 * RAD, fov: 42 })).toBe('412.5,-530.1,64,98.25,-12.3,42')
    expect(viewToHash({ east: -0.04, north: 0, up: 0, yaw: -0.001 * RAD, pitch: 0, fov: 46 })).toBe('0,0,0,0,0,46')
    expect(hashToView('1,2,3,-90,0')).toMatchObject({ yaw: 270 * RAD, fov: 46 })
    expect(hashToView('1,2,3,4,95,400')).toMatchObject({ pitch: 89.9 * RAD, fov: 90 })
    for (const text of ['', 'north', '1,2,3', '1,2,,4,5', '1,2,x,4,5', '1,2,Infinity,4,5']) expect(hashToView(text)).toBeNull()
  })
})
