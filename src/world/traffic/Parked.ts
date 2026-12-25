/**
 * Cars that stand: at the kerbs, in car parks, in front of houses. Near the camera they get bodies, farther out a box, and
 * far away the roof alone; the graphics card works out by itself which of the stalls are taken at the moment.
 */
import { DataTexture, FloatType, GLSL3, Group, NearestFilter, RGBAFormat, ShaderMaterial, Vector2, Vector3 } from 'three'
import type { Levers } from '../../city/levers'
import { belongs, globals, SURFACE } from '../../render/globals'
import { atKerb, farOf, headingOf, slopeOf, STALL_WIDTH, useOf, USES, wide, type Stalls } from '../../workers/traffic.stalls'
import { STILL_TEXELS, type Bodies, type Cell } from './Bodies'
import type { Scene } from './Core'
import { Listed } from './Listed'
import { occupant, stay, Stays } from './stay'
import { TONES, type Tones } from './tones'
import find from '../../render/shaders/traffic.park.glsl?raw'
import boxVert from '../../render/shaders/traffic.box.vert.glsl?raw'
import boxFrag from '../../render/shaders/traffic.box.frag.glsl?raw'

/** Metres from the camera within which one could see that tyres float over the ground or sink into it. */
const FEET = 90
/** Half the distance between the axles and between the wheels of a car. */
const BASE = 1.38
const TRACK = 0.8

export interface ParkedDrawing {
  /** Metres from the camera within which cars have bodies, within which boxes, and within which a roof. */
  near: number
  boxes: number
  roofs: number
}

export class Parked {
  readonly group = new Group()
  level = 1
  /** Cars with bodies in this picture. */
  bodied = 0
  /** Number of the stall of each parked body, for the pointer. */
  readonly stall: Int32Array
  private readonly stays = new Stays()
  private readonly boxes: Listed
  private readonly roofs: Listed
  private readonly from = new Vector3(NaN, NaN, NaN)
  private readonly farBoxes = new Vector2()
  private readonly farRoofs = new Vector2()
  private readonly cells: Cell[] = []
  private readonly near: number[] = []
  private time = NaN
  private fading = false

  constructor(
    readonly s: Stalls,
    private readonly bodies: Bodies,
    private readonly tones: Tones,
    private readonly o: ParkedDrawing,
    /** Height of the ground as it is drawn: east, north. */
    private readonly ground: () => ((east: number, north: number) => number) | null,
  ) {
    this.stall = new Int32Array(bodies.o.still)
    const stalls = new DataTexture(s.data as Float32Array<ArrayBuffer>, STALL_WIDTH, s.data.length / 4 / STALL_WIDTH, RGBAFormat, FloatType)
    stalls.minFilter = stalls.magFilter = NearestFilter
    stalls.needsUpdate = true
    const material = (ring: Vector2, far: Vector2) => (tPick: { value: DataTexture }) =>
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: find + boxVert,
        fragmentShader: boxFrag,
        defines: { PARK: 1 },
        uniforms: {
          ...globals(...SURFACE, 'uBendCenter'),
          ...belongs('road'),
          tPick,
          tStalls: { value: stalls },
          tKinds: { value: bodies.kinds },
          tPaint: { value: tones.texture },
          uFull: { value: this.stays.full },
          uTurn: { value: this.stays.turn },
          uFrom: { value: this.from },
          uNear: { value: o.near },
          uRing: { value: ring },
          uFar: { value: far },
        },
      })
    this.farBoxes.set(1e8, 1e9)
    this.farRoofs.set(o.roofs * 0.75, o.roofs)
    this.boxes = new Listed(4096, 24, material(new Vector2(0, o.boxes), this.farBoxes))
    this.boxes.mesh.name = 'parked cars'
    this.roofs = new Listed(16384, 6, material(new Vector2(o.boxes, 1e9), this.farRoofs))
    this.roofs.mesh.name = 'parked cars far away'
    this.boxes.mesh.renderOrder = 26.7
    this.roofs.mesh.renderOrder = 26.8
    this.group.add(this.boxes.mesh, this.roofs.mesh)
    this.group.name = 'parked traffic'
  }

  draw(scene: Scene, ms: number, zone: number, levers: Readonly<Levers>, rate: number): void {
    const { s, o, boxes, roofs } = this
    const { camera, edges } = scene
    // A car takes three seconds to come or go, or a third of a second of the visitor's time when the clock runs fast
    this.stays.update(ms, levers, zone, Math.min(600, Math.max(3, Math.abs(rate) * 0.35)))
    this.embody(scene)
    boxes.begin()
    roofs.begin()
    if (this.level > 0) {
      const { cells, spheres, blocks, around } = s
      // How far away, or -1 when it is out of reach or out of the picture
      const seen = (v: Float32Array, k: number): number => {
        const r = v[k + 3]!
        const dx = v[k]! - camera.x
        const dz = v[k + 2]! - camera.z
        if (Math.abs(dx) > o.roofs + r || Math.abs(dz) > o.roofs + r) return -1
        const dy = v[k + 1]! - camera.y
        const d = Math.sqrt(dx * dx + dy * dy + dz * dz)
        if (d - r > o.roofs || d + r < o.near) return -1
        for (let i = 0; i < 8; i += 4) if (edges[i]! * v[k]! + edges[i + 1]! * v[k + 1]! + edges[i + 2]! * v[k + 2]! + edges[i + 3]! < -r - 6) return -1
        return d
      }
      for (let b = 0; b < blocks.length; b += 2) {
        if (seen(around, b * 2) < 0) continue
        for (let c = blocks[b]!, end = c + blocks[b + 1]!; c < end; c++) {
          const d = seen(spheres, c * 4)
          if (d < 0) continue
          const r = spheres[c * 4 + 3]!
          const lo = cells[c * 2]!
          const hi = lo + cells[c * 2 + 1]!
          if (d - r < o.boxes) boxes.push(lo, hi)
          if (d + r > o.boxes) roofs.push(lo, hi)
        }
      }
    }
    boxes.end()
    roofs.end()
  }

  /** Bodies for the cars around the camera. Only done again when the camera has moved or somebody comes or goes. */
  private embody(scene: Scene): void {
    const { camera, t } = scene
    const { from, bodies, s, o, cells } = this
    const moved = !(Math.hypot(camera.x - from.x, camera.y - from.y, camera.z - from.z) < 10)
    if (!moved && !this.fading && Math.abs(t - this.time) < 1) return
    from.set(camera.x, camera.y, camera.z)
    this.time = t
    this.fading = false
    const { parked } = bodies
    let n = 0
    let used = 0
    let found = 0
    const near = (v: Float32Array, k: number): boolean => Math.hypot(v[k]! - from.x, v[k + 1]! - from.y, v[k + 2]! - from.z) <= o.near + v[k + 3]!
    for (let b = 0; b < s.blocks.length; b += 2) {
      if (!near(s.around, b * 2)) continue
      for (let c = s.blocks[b]!, end = c + s.blocks[b + 1]!; c < end; c++) if (near(s.spheres, c * 4)) this.near[found++] = c
    }
    for (let f = 0; f < found; f++) {
      const c = this.near[f]!
      const lo = s.cells[c * 2]!
      const hi = lo + s.cells[c * 2 + 1]!
      const first = n
      for (let i = lo; i < hi && n < bodies.o.still; i++) {
        const code = s.data[i * 4 + 3]!
        occupant(this.stays, useOf(code), farOf(code), s.hash[i]!)
        if (stay.shown <= 0) continue
        if (this.stand(parked, n, i, code)) this.stall[n++] = i
      }
      if (n === first) continue
      const cell = (cells[used++] ??= { x: 0, y: 0, z: 0, radius: 0, first: 0, count: 0 })
      cell.x = s.spheres[c * 4]!
      cell.y = s.spheres[c * 4 + 1]!
      cell.z = s.spheres[c * 4 + 2]!
      cell.radius = s.spheres[c * 4 + 3]!
      cell.first = first
      cell.count = n - first
    }
    this.bodied = n
    cells.length = used
    bodies.cells = cells
    bodies.parkedTexture.needsUpdate = true
  }

  /** The body of the car that was found last. False when it is too far away for one. */
  private stand(out: Float32Array, slot: number, i: number, code: number): boolean {
    const { s, from, tones } = this
    const { car, shown } = stay
    let x = s.data[i * 4]!
    let y = s.data[i * 4 + 1]!
    let z = s.data[i * 4 + 2]!
    let heading = headingOf(code)
    let slope = slopeOf(code)
    if (((car >>> 12) & 7) === 0 && !atKerb(code)) {
      heading += Math.PI
      slope = -slope
    }
    const along = (((car >>> 15) & 63) / 63 - 0.5) * 0.7
    const aside = (((car >>> 21) & 63) / 63 - 0.5) * 0.3
    x += Math.sin(heading) * along + Math.cos(heading) * aside
    z += -Math.cos(heading) * along + Math.sin(heading) * aside
    heading += ((car >>> 27) / 31 - 0.5) * 0.05
    const d = Math.hypot(x - from.x, y - from.y, z - from.z)
    if (d >= this.o.near) return false
    let lean = 0
    const under = d < FEET + 10 && wide(x, z) ? this.ground() : null
    if (under) {
      // Outside downtown the car parks are part of the terrain. Decks of garages lie far above it and keep their own height
      const fx = Math.sin(heading)
      const fz = -Math.cos(heading)
      const front = under(x + fx * BASE, -(z + fz * BASE))
      const rear = under(x - fx * BASE, -(z - fz * BASE))
      const on = (front + rear) / 2
      if (Math.abs(on - y) < 0.8) {
        const right = under(x - fz * TRACK, -(z + fx * TRACK))
        const left = under(x + fz * TRACK, -(z - fx * TRACK))
        const near = Math.min(1, Math.max(0, (FEET + 10 - d) / 20))
        y += (on - y) * near
        slope = Math.min(0.15, Math.max(-0.15, (front - rear) / (2 * BASE))) * near
        lean = Math.min(0.15, Math.max(-0.15, (left - right) / (2 * TRACK))) * near
      }
    }
    if (shown < 1) this.fading = true
    const model = tones.cars[car & 63]!
    let k = slot * STILL_TEXELS * 4
    out[k++] = x
    out[k++] = y
    out[k++] = z
    out[k++] = heading
    out[k++] = Math.atan(slope)
    out[k++] = Math.atan(lean)
    out[k++] = 0
    out[k++] = 0
    out[k++] = tones.paints[model * TONES + ((car >>> 6) & 63)]!
    out[k++] = model
    out[k++] = shown * this.level
    out[k] = ((car >>> 8) & 0xffff) / 65536
    return true
  }

  /** What the pointer may say about a stall: who parks there. */
  use(slot: number): (typeof USES)[number] {
    return USES[useOf(this.s.data[this.stall[slot]! * 4 + 3]!)]!
  }
}
