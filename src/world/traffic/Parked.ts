/**
 * Cars that stand: at the kerbs, in car parks, in front of houses. Near the camera they get bodies, farther out a box, and
 * far away the roof alone; the graphics card works out by itself which of the stalls are taken at the moment.
 */
import { DataTexture, FloatType, GLSL3, Group, NearestFilter, RGBAFormat, ShaderMaterial, Vector2, Vector3 } from 'three'
import type { Levers } from '../../city/levers'
import { belongs, globals, SURFACE } from '../../render/globals'
import { farOf, headingOf, slopeOf, STALL_WIDTH, useOf, USES, type Stalls } from '../../workers/traffic.stalls'
import { STILL_TEXELS, type Bodies, type Cell } from './Bodies'
import type { Scene } from './Core'
import { Listed } from './Listed'
import { occupant, stallHash, stay, Stays } from './stay'
import { TONES, type Tones } from './tones'
import find from '../../render/shaders/traffic.park.glsl?raw'
import boxVert from '../../render/shaders/traffic.box.vert.glsl?raw'
import boxFrag from '../../render/shaders/traffic.box.frag.glsl?raw'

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
  private readonly hash: Uint32Array
  private readonly boxes: Listed
  private readonly roofs: Listed
  private readonly from = new Vector3(NaN, NaN, NaN)
  private readonly farBoxes = new Vector2()
  private readonly farRoofs = new Vector2()
  private readonly cells: Cell[] = []
  private time = NaN
  private fading = false

  constructor(
    readonly s: Stalls,
    private readonly bodies: Bodies,
    private readonly tones: Tones,
    private readonly o: ParkedDrawing,
  ) {
    this.stall = new Int32Array(bodies.o.still)
    this.hash = new Uint32Array(s.count)
    for (let i = 0; i < s.count; i++) this.hash[i] = stallHash(s.data[i * 4]!, s.data[i * 4 + 2]!)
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
    this.boxes = new Listed(2048, 24, material(new Vector2(0, o.boxes), this.farBoxes))
    this.boxes.mesh.name = 'parked cars'
    this.roofs = new Listed(8192, 6, material(new Vector2(o.boxes, 1e9), this.farRoofs))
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
      const { cells, spheres } = s
      for (let c = 0; c < cells.length / 2; c++) {
        const x = spheres[c * 4]!
        const y = spheres[c * 4 + 1]!
        const z = spheres[c * 4 + 2]!
        const r = spheres[c * 4 + 3]!
        const dx = x - camera.x
        const dz = z - camera.z
        if (Math.abs(dx) > o.roofs + r || Math.abs(dz) > o.roofs + r) continue
        const d = Math.hypot(dx, y - camera.y, dz)
        if (d - r > o.roofs || d + r < o.near) continue
        let out = false
        for (let i = 0; i < 8; i += 4) if (edges[i]! * x + edges[i + 1]! * y + edges[i + 2]! * z + edges[i + 3]! < -r - 6) out = true
        if (out) continue
        const lo = cells[c * 2]!
        const hi = lo + cells[c * 2 + 1]!
        if (d - r < o.boxes) boxes.push(lo, hi)
        if (d + r > o.boxes) roofs.push(lo, hi)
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
    for (let c = 0; c < s.cells.length / 2; c++) {
      const x = s.spheres[c * 4]!
      const y = s.spheres[c * 4 + 1]!
      const z = s.spheres[c * 4 + 2]!
      const r = s.spheres[c * 4 + 3]!
      const reach = o.near + r
      if (Math.abs(x - from.x) > reach || Math.abs(z - from.z) > reach || Math.hypot(x - from.x, y - from.y, z - from.z) > reach) continue
      const lo = s.cells[c * 2]!
      const hi = lo + s.cells[c * 2 + 1]!
      const first = n
      for (let i = lo; i < hi && n < bodies.o.still; i++) {
        const code = s.data[i * 4 + 3]!
        occupant(this.stays, useOf(code), farOf(code), this.hash[i]!)
        if (stay.shown <= 0) continue
        if (this.stand(parked, n, i, code)) this.stall[n++] = i
      }
      if (n === first) continue
      const cell = (cells[used++] ??= { x: 0, y: 0, z: 0, radius: 0, first: 0, count: 0 })
      cell.x = x
      cell.y = y
      cell.z = z
      cell.radius = r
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
    const y = s.data[i * 4 + 1]!
    let z = s.data[i * 4 + 2]!
    let heading = headingOf(code)
    let slope = slopeOf(code)
    if (((car >>> 12) & 7) === 0) {
      heading += Math.PI
      slope = -slope
    }
    const along = (((car >>> 15) & 63) / 63 - 0.5) * 0.7
    const aside = (((car >>> 21) & 63) / 63 - 0.5) * 0.3
    x += Math.sin(heading) * along + Math.cos(heading) * aside
    z += -Math.cos(heading) * along + Math.sin(heading) * aside
    heading += ((car >>> 27) / 31 - 0.5) * 0.05
    if (Math.hypot(x - from.x, y - from.y, z - from.z) >= this.o.near) return false
    if (shown < 1) this.fading = true
    const model = tones.cars[car & 63]!
    let k = slot * STILL_TEXELS * 4
    out[k++] = x
    out[k++] = y
    out[k++] = z
    out[k++] = heading
    out[k++] = Math.atan(slope)
    out[k++] = 0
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
