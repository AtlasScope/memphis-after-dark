/**
 * The wide city on the page. The graphics card finds out from the courses of a window where everybody is, and draws lamps
 * and, by day, boxes. Within a few hundred metres of the camera the same is done here, and the vehicle gets a real body.
 */
import {
  DataTexture,
  FloatType,
  Group,
  GLSL3,
  NearestFilter,
  RGBAFormat,
  RGBAIntegerFormat,
  ShaderMaterial,
  UnsignedIntType,
  Vector2,
  Vector4,
  type WebGLRenderer,
} from 'three'
import { belongs, globals, SURFACE } from '../../render/globals'
import { LAYER_REFLECT } from '../../render/Shadows'
import { WINDOW } from '../../workers/traffic.core'
import { CELL, CELLS, WIDTH, type Strands, type WideWindow } from '../../workers/traffic.wide'
import { STATE, type Bodies } from './Bodies'
import type { Scene } from './Core'
import { MODEL } from './fleet'
import { glide, nodePlace, nodeRest, nodeTime, NODE } from './glide'
import { lampMaterial } from './Lamps'
import { Listed } from './Listed'
import { TONES, type Tones } from './tones'
import find from '../../render/shaders/traffic.wide.glsl?raw'
import light from '../../render/shaders/traffic.light.glsl?raw'
import lampVert from '../../render/shaders/traffic.lamp.vert.glsl?raw'
import boxVert from '../../render/shaders/traffic.box.vert.glsl?raw'
import boxFrag from '../../render/shaders/traffic.box.frag.glsl?raw'

export interface WideDrawing {
  /** Metres from the camera within which vehicles have bodies, to which they have boxes, and to which they shine. */
  near: number
  boxes: number
  lamps: number
  /** Vehicles that one stands for. */
  more: number
}

interface Kept {
  w: WideWindow
  rows: DataTexture
  nodes: DataTexture
  warm: boolean
}

export class Wide {
  readonly group = new Group()
  /** 0 to 1, for changes that nobody could follow. */
  level = 1
  private readonly kept = new Map<number, Kept>()
  private readonly lamps: Listed
  private readonly boxes: Listed
  private readonly trim = new Vector4(1, 0, 0, 0)
  private readonly dark = new Vector2()
  private readonly far = new Vector2()
  private readonly now = { value: 0 }
  private readonly open = { value: 0 }
  private readonly tRows: { value: DataTexture | null } = { value: null }
  private readonly tNodes: { value: DataTexture | null } = { value: null }
  /** Strands near the camera with the stretch of each that matters, for the place where the camera was then. */
  private readonly close = { x: NaN, z: NaN, n: 0, strand: new Uint16Array(512), from: new Float32Array(512), to: new Float32Array(512) }

  constructor(
    readonly s: Strands,
    private readonly bodies: Bodies,
    private readonly tones: Tones,
    private readonly o: WideDrawing,
  ) {
    const wide = 2048
    const points = new Float32Array(Math.ceil(s.points.length / 4 / wide) * wide * 4)
    points.set(s.points)
    s.points = points
    const path = texture(points, wide)
    const lines = new Float32Array(Math.ceil(s.count / 256) * 256 * 4)
    for (let a = 0; a < s.count; a++) lines.set([s.first[a]!, s.step[a]!, s.first[a + 1]! - s.first[a]!], a * 4)
    const strand = texture(lines, 256)
    const shared = {
      tRows: this.tRows,
      tNodes: this.tNodes,
      tPath: { value: path },
      tStrand: { value: strand },
      tKinds: { value: bodies.kinds },
      uNow: this.now,
      uNear: { value: o.near },
    }
    this.lamps = new Listed(12288, 12, (tPick) =>
      lampMaterial(find + light + lampVert, { ...shared, tPick, uTrim: { value: this.trim }, uDark: { value: this.dark }, uOpen: this.open, uMore: { value: o.more } }, { WIDE: 1 }),
    )
    this.lamps.mesh.name = 'lamps of the wide city'
    this.lamps.mesh.renderOrder = 600.5
    this.lamps.mesh.layers.enable(LAYER_REFLECT)
    this.boxes = new Listed(
      4096,
      24,
      (tPick) =>
        new ShaderMaterial({
          glslVersion: GLSL3,
          vertexShader: find + boxVert,
          fragmentShader: boxFrag,
          uniforms: { ...globals(...SURFACE, 'uBendCenter'), ...belongs('road'), ...shared, tPick, tPaint: { value: tones.texture }, uFar: { value: this.far } },
        }),
    )
    this.boxes.mesh.name = 'vehicles of the wide city'
    this.boxes.mesh.renderOrder = 26.6
    this.group.add(this.lamps.mesh, this.boxes.mesh)
    this.group.name = 'wide traffic'
  }

  has(index: number): boolean {
    return this.kept.has(index)
  }

  put(w: WideWindow): void {
    this.kept.get(w.index)?.rows.dispose()
    this.kept.get(w.index)?.nodes.dispose()
    this.kept.set(w.index, { w, rows: whole(w.rows), nodes: whole(w.nodes), warm: false })
  }

  /** Sends one window that has not been needed yet to the graphics card, so that nothing stutters when it is. */
  warm(renderer: WebGLRenderer): void {
    for (const k of this.kept.values()) {
      if (k.warm) continue
      renderer.initTexture(k.rows)
      renderer.initTexture(k.nodes)
      k.warm = true
      return
    }
  }

  tidy(index: number, reach: number): void {
    for (const [k, v] of this.kept) if (Math.abs(k - index) > reach) this.drop(k, v)
  }

  clear(): void {
    for (const [k, v] of this.kept) this.drop(k, v)
  }

  private drop(k: number, v: Kept): void {
    v.rows.dispose()
    v.nodes.dispose()
    this.kept.delete(k)
  }

  window(index: number): WideWindow | undefined {
    return this.kept.get(index)?.w
  }

  draw(scene: Scene): boolean {
    const index = Math.floor(scene.t / WINDOW)
    const kept = this.kept.get(index)
    this.lamps.begin()
    this.boxes.begin()
    if (!kept || this.level <= 0) {
      this.lamps.end()
      this.boxes.end()
      return !!kept
    }
    const { s, o } = this
    const { w } = kept
    const now = scene.t - index * WINDOW
    this.tRows.value = kept.rows
    this.tNodes.value = kept.nodes
    this.now.value = now
    this.open.value = scene.open
    this.trim.set(this.level, o.near, scene.open > 0.05 ? 1 : 0, 0)
    this.dark.set(scene.sun, scene.gloom ? 1 : 0)
    // In the dark a box is only seen where a lamp falls on it
    const light = Math.min(1, Math.max(0, (scene.sun + 7) / 8))
    const boxes = o.near * 1.3 + (o.boxes - o.near * 1.3) * light
    this.far.set(boxes * 0.75, boxes)
    const night = scene.gloom || scene.sun < 4
    const { camera, edges } = scene
    const tick = (now + NODE.before) * NODE.ticks
    for (let a = 0; a < s.count; a++) {
      const x = s.sphere[a * 4]!
      const y = s.sphere[a * 4 + 1]!
      const z = s.sphere[a * 4 + 2]!
      const r = s.sphere[a * 4 + 3]!
      const d = Math.hypot(x - camera.x, y - camera.y, z - camera.z) - r
      if (d > o.lamps || (!night && d > boxes)) continue
      let out = false
      for (let i = 0; i < 8; i += 4) if (edges[i]! * x + edges[i + 1]! * y + edges[i + 2]! * z + edges[i + 3]! < -r - 10) out = true
      if (out) continue
      const lo = after(w.ends, w.first[a]!, w.first[a + 1]!, tick)
      const hi = after(w.starts, lo, w.first[a + 1]!, tick + 1e-3)
      // By day only those who brake shine, and that is too little to be seen from far away
      if (night || d < 2500) this.lamps.push(lo, hi)
      if (d < boxes) this.boxes.push(lo, hi)
    }
    this.lamps.end()
    this.boxes.end()
    this.embody(scene, w, now, tick)
    return true
  }

  /** Bodies for everybody near the camera. */
  private embody(scene: Scene, w: WideWindow, now: number, tick: number): void {
    const { o, close } = this
    const { camera } = scene
    if (camera.y > o.near + 200) return
    if (!(Math.hypot(camera.x - close.x, camera.z - close.z) < 60)) this.gather(camera.x, camera.z)
    const { rows, nodes } = w
    for (let j = 0; j < close.n; j++) {
      const a = close.strand[j]!
      const lo = after(w.ends, w.first[a]!, w.first[a + 1]!, tick)
      const hi = after(w.starts, lo, w.first[a + 1]!, tick + 1e-3)
      for (let r = lo; r < hi; r++) {
        const f = rows[r * 4 + 1]!
        const last = f + ((rows[r * 4]! >>> 16) & 31)
        let n = f
        while (n < last - 1 && (nodes[n + 1]! & 8191) < tick) n++
        if ((nodes[n]! & 8191) > tick || (nodes[n + 1]! & 8191) < tick) continue
        const metres = this.along(nodes, n, now)
        if (metres < close.from[j]! || metres > close.to[j]!) continue
        this.one(scene, w, a, r, f, n, now, metres)
      }
    }
  }

  private along(nodes: Uint32Array, n: number, now: number): number {
    const p = nodes[n]!
    const q = nodes[n + 1]!
    const t0 = nodeTime(p)
    const s0 = nodePlace(p)
    return s0 + glide(now - t0, nodeTime(q) - t0, nodePlace(q) - s0, nodeRest(p), nodeRest(q))
  }

  /** Strands within reach of the camera, each once. */
  private gather(x: number, z: number): void {
    const { s, close } = this
    close.x = x
    close.z = z
    close.n = 0
    const reach = this.o.near + 100
    const at = (v: number): number => Math.min(CELLS - 1, Math.max(0, Math.floor(v / CELL + CELLS / 2)))
    const seen = new Map<number, number>()
    for (let j = at(z - reach); j <= at(z + reach); j++) {
      for (let i = at(x - reach); i <= at(x + reach); i++) {
        const k = j * CELLS + i
        for (let e = s.cellFirst[k]!; e < s.cellFirst[k + 1]!; e++) {
          const a = s.cellStrand[e]!
          let n = seen.get(a)
          if (n === undefined) {
            if (close.n === close.strand.length) continue
            seen.set(a, (n = close.n++))
            close.strand[n] = a
            close.from[n] = Infinity
            close.to[n] = -Infinity
          }
          close.from[n] = Math.min(close.from[n]!, s.cellFrom[e]!)
          close.to[n] = Math.max(close.to[n]!, s.cellTo[e]!)
        }
      }
    }
  }

  /** The last place asked for. */
  private readonly p = { x: 0, y: 0, z: 0, dx: 0, dz: 0, share: 0 }
  private at(a: number, metres: number): void {
    const { s, p } = this
    const first = s.first[a]!
    const last = s.first[a + 1]! - first - 2
    const d = metres / s.step[a]!
    const k = Math.min(last, Math.max(0, Math.floor(d)))
    const f = d - k
    const i = (first + k) * 4
    const q = s.points
    p.dx = q[i + 4]! - q[i]!
    p.dz = q[i + 6]! - q[i + 2]!
    p.x = q[i]! + p.dx * f
    p.y = q[i + 1]! + (q[i + 5]! - q[i + 1]!) * f
    p.z = q[i + 2]! + p.dz * f
    p.share = q[i + 3]! + (q[i + 7]! - q[i + 3]!) * Math.min(1, Math.max(0, f))
  }

  private one(scene: Scene, w: WideWindow, a: number, r: number, f: number, n: number, now: number, metres: number): void {
    const { bodies, p } = this
    const { rows, nodes } = w
    const { camera, edges } = scene
    const word = rows[r * 4]!
    const random = rows[r * 4 + 2]!
    const model = (word >>> 21) & 31
    const trailer = word >>> 26
    const info = bodies.models[model]!
    this.at(a, metres - info.size[0] / 2)
    const shown = Math.min(1, Math.max(0, (p.share - (random & 65535) / 65536) / 0.02))
    if (shown <= 0 || bodies.n + 2 > bodies.o.moving) return
    const mx = p.x
    const my = p.y
    const mz = p.z
    const d = Math.hypot(mx - camera.x, my - camera.y, mz - camera.z)
    if (d >= this.o.near) return
    if (d > 90) for (let i = 0; i < 8; i += 4) if (edges[i]! * mx + edges[i + 1]! * my + edges[i + 2]! * mz + edges[i + 3]! < -30) return
    // Front axle, rear axle, and the middle of the body between them
    const nose = info.size[0] / 2 + info.axles[0]!
    const axle = info.axles.length > 2 ? 0.5 * (info.axles[1]! + info.axles[2]!) : info.axles[1]!
    const base = axle - info.axles[0]!
    const seed = (random >>> 16) / 65536
    const aside = model >= MODEL.tractor ? 0 : 0.5 * (seed - 0.5)
    this.at(a, metres - nose)
    const x = p.x
    const y = p.y
    const z = p.z
    const way = Math.atan2(p.dx, -p.dz)
    this.at(a, metres - nose - base)
    const dx = x - p.x
    const dz = z - p.z
    const heading = Math.atan2(dx, -dz)
    const pitch = Math.atan2(y - p.y, base)
    let steer = way - heading
    if (steer > Math.PI) steer -= 2 * Math.PI
    if (steer < -Math.PI) steer += 2 * Math.PI
    const l = Math.max(Math.hypot(dx, dz), 1e-6)
    const back = -info.axles[0]!
    const px = x - (dx / l) * back + Math.cos(heading) * aside
    const pz = z - (dz / l) * back + Math.sin(heading) * aside
    const py = y - Math.tan(pitch) * back

    // Speed and push from half a second before and after
    const soon = this.course(nodes, f, n, now + 0.5)
    const just = this.course(nodes, f, n, now - 0.5)
    const speed = Math.max(0, soon - just)
    const push = 4 * (soon + just - 2 * metres)
    let state = STATE.driver as number
    if (scene.gloom || scene.sun < 3 - 7 * ((seed * 37.7) % 1)) state |= STATE.lit
    else if ((seed * 53.1) % 1 < 0.66) state |= STATE.day
    if (push < -0.75 || speed < 0.35) state |= STATE.brake
    const soft = model === MODEL.tractor ? 0.35 : 1
    const dive = Math.max(-0.035, Math.min(0.03, push * 0.0065)) * soft
    let ex = 0
    let ey = 0
    let ez = 0
    if (scene.open > 0.05 && speed > 0.2) {
      this.at(a, this.course(nodes, f, n, now - scene.open) - info.size[0] / 2)
      ex = p.x - mx
      ey = p.y - my
      ez = p.z - mz
    }
    const tone = Math.floor(seed * 63.99)
    const who = -1 - r
    bodies.add(who, px, py, pz, heading, pitch, 0, steer, metres, this.tones.paints[model * TONES + tone]!, model, state, shown * this.level, seed, dive, 0, ex, ey, ez, speed)
    if (!trailer) return
    // The trailer hangs on the truck and its wheels run in the same lane
    const box = bodies.models[trailer]!
    const wheels = 0.5 * (box.axles[0]! + box.axles[1]!)
    const arm = wheels - box.hitch!
    const hx = px - Math.sin(heading) * info.hitch!
    const hz = pz + Math.cos(heading) * info.hitch!
    const hy = py - Math.tan(pitch) * info.hitch!
    this.at(a, metres - info.size[0] / 2 - info.hitch! - arm)
    const tx = hx - p.x
    const tz = hz - p.z
    const tl = Math.max(Math.hypot(tx, tz), 1e-6)
    const turn = Math.atan2(tx, -tz)
    const slope = Math.atan2(hy - p.y, arm)
    const m = -box.hitch!
    bodies.add(who, hx - (tx / tl) * m, hy - Math.tan(slope) * m, hz - (tz / tl) * m, turn, slope, 0, 0, metres, this.tones.paints[trailer * TONES + tone]!, trailer, state & ~STATE.driver, shown * this.level, seed, 0, 0, ex, ey, ez, speed)
  }

  /** Who row r of the window at a moment is. */
  traveller(r: number, t: number): Traveller | null {
    const w = this.window(Math.floor(t / WINDOW))
    if (!w) return null
    const word = w.rows[r * 4]!
    const model = (word >>> 21) & 31
    const seed = (w.rows[r * 4 + 2]! >>> 16) / 65536
    return { strand: word & 65535, number: w.rows[r * 4 + 3]!, model, trailer: word >>> 26, paint: this.tones.paints[model * TONES + Math.floor(seed * 63.99)]!, seed }
  }

  private readonly pose = { x: 0, y: 0, z: 0, heading: 0, pitch: 0, speed: 0 }
  /** Where somebody is at a moment within the windows at hand. */
  where(strand: number, number: number, t: number): Wide['pose'] | null {
    const index = Math.floor(t / WINDOW)
    const w = this.window(index)
    if (!w) return null
    const { rows, nodes } = w
    const now = t - index * WINDOW
    const { p, pose } = this
    for (let r = w.first[strand]!; r < w.first[strand + 1]!; r++) {
      if (rows[r * 4 + 3] !== number) continue
      const f = rows[r * 4 + 1]!
      const last = f + ((rows[r * 4]! >>> 16) & 31)
      let n = f
      while (n < last - 1 && nodeTime(nodes[n + 1]!) < now) n++
      if (nodeTime(nodes[n]!) > now || nodeTime(nodes[n + 1]!) < now) return null
      const metres = this.along(nodes, n, now)
      const half = this.bodies.models[(rows[r * 4]! >>> 21) & 31]!.size[0] / 2
      this.at(strand, metres - half - 1.5)
      const { x, y, z } = p
      this.at(strand, metres - half + 1.5)
      pose.heading = Math.atan2(p.x - x, z - p.z)
      pose.pitch = Math.atan2(p.y - y, 3)
      pose.x = (x + p.x) / 2
      pose.y = (y + p.y) / 2
      pose.z = (z + p.z) / 2
      pose.speed = Math.max(0, this.course(nodes, f, n, now + 0.5) - this.course(nodes, f, n, now - 0.5))
      return pose
    }
    return null
  }

  /** Metres driven at a moment that may lie on one of the neighbouring parts of the course. */
  private course(nodes: Uint32Array, first: number, n: number, now: number): number {
    while (n > first && now < nodeTime(nodes[n]!)) n--
    const t0 = nodeTime(nodes[n]!)
    const t1 = nodeTime(nodes[n + 1]!)
    if (now > t1) return this.along(nodes, n, t1) + (now - t1) * this.pace(nodes, n)
    return now < t0 ? nodePlace(nodes[n]!) - (t0 - now) * this.pace(nodes, n) : this.along(nodes, n, now)
  }

  /** Speed at which a part of the course ends or begins. */
  private pace(nodes: Uint32Array, n: number): number {
    if (nodeRest(nodes[n + 1]!)) return 0
    const t1 = nodeTime(nodes[n + 1]!)
    return (nodePlace(nodes[n + 1]!) - this.along(nodes, n, t1 - 0.2)) / 0.2
  }
}

/** Somebody in the wide city: `number` stays the same from window to window. */
export interface Traveller {
  strand: number
  number: number
  model: number
  trailer: number
  paint: number
  seed: number
}

/** First place from lo to hi at which a list that only grows is not below x. */
function after(list: Uint16Array, lo: number, hi: number, x: number): number {
  while (lo < hi) {
    const m = (lo + hi) >> 1
    if (list[m]! < x) lo = m + 1
    else hi = m
  }
  return lo
}

function texture(data: Float32Array<ArrayBuffer>, width: number): DataTexture {
  const t = new DataTexture(data, width, data.length / 4 / width, RGBAFormat, FloatType)
  t.minFilter = t.magFilter = NearestFilter
  t.needsUpdate = true
  return t
}

function whole(data: Uint32Array): DataTexture {
  const t = new DataTexture(data as Uint32Array<ArrayBuffer>, WIDTH, data.length / 4 / WIDTH, RGBAIntegerFormat, UnsignedIntType)
  t.internalFormat = 'RGBA32UI'
  t.minFilter = t.magFilter = NearestFilter
  t.needsUpdate = true
  return t
}
