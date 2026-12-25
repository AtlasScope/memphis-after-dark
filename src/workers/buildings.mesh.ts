/**
 * Turns the compact records of a building tile into triangles.
 *   level 0  closed shapes for the middle distance and for shadows
 *   level 1  eaves with soffits, parapets, porches, cornices and everything that stands on the roof
 * Windows, doors and materials are drawn by building.frag.glsl from two small tables made here: one row per wall and
 * one per building. Lengths are metres; heights are metres above the building's own base.
 */
import earcut from 'earcut'
import { BlockRole, Flag, Form, HEIGHT_OFFSET, HEIGHT_SCALE, Role, Roof, STEP, UnitKind, type BuildingTile } from './buildings.decode'
import { isHouse, kindIndex, lookOf, Shop, Style, Win, type Look } from './buildings.looks'

/** What a face is made of. Matches building.frag.glsl. */
export const enum Mat {
  Wall,
  Flat, // level roof
  Pitched,
  Trim,
  Soffit,
  Concrete,
  Machine, // rooftop equipment
  Plain, // wall material without openings
  Accent, // awnings, painted doors
  Iron,
  Glass,
  Porch, // ceiling under a porch lamp
  Coping,
  Rail, // slats, see-through
  Canopy, // underside of a lit canopy
  Grate,
  Bars, // iron slats, see-through
}
/** Extra facts about a wall, above the four bits of its role. */
export const enum WallBit {
  GarageLeft = 16,
  GarageRight = 32,
  Porch = 64, // stands back under a porch
  Upper = 128, // above another roof
}
export const enum Door {
  None,
  House,
  Glass,
  Service,
  Recessed, // between shop windows
  Gable, // no door at all: the triangle above a wall
}

/** Uint32 per building and per wall in the tables the shaders read. */
export const BUILDING_WORDS = 12
export const WALL_WORDS = 4
export const TABLE_WIDTH = 768

export interface MeshOptions {
  /** Metres per position step. */
  unit: number
  level: 0 | 1
  far: boolean
  /** Metres from the corner of the grid to the corner of the tile. */
  edge: number
}
export interface BuildingMesh {
  /** East, up, north (quantised) and building number. */
  position: Uint16Array
  /** Distance along the wall in 2 cm and wall number. */
  wall: Uint16Array
  /** Octahedral normal, material, occlusion. */
  info: Int8Array
  index: Uint16Array | Uint32Array
  walls: Uint32Array
  records: Uint32Array
  /** Bounds in metres from the corner of the tile's grid: east, height, north. */
  min: [number, number, number]
  max: [number, number, number]
  /**
   * Buildings follow each other in the file as neighbours do in the city, so a stretch of the index is a small part of the
   * tile. Per stretch: first index, then its bounds as in min and max. Only what a camera sees is drawn.
   */
  runs: Float32Array
  count: number
}
/** Numbers per stretch in `runs`. */
export const RUN = 7
/** Side of the squares that make a stretch, metres. */
const SQUARE = 160

export const seedOf = (t: BuildingTile, b: number): number => {
  let h = (t.cx[b]! * 73856093) ^ (t.cy[b]! * 19349663)
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d)
  h = Math.imul(h ^ (h >>> 12), 0x297a2d39)
  return (h ^ (h >>> 15)) >>> 0
}
/** A number from 0 to 1 that belongs to a building and a purpose. */
export const chance = (seed: number, k: number): number => {
  let h = Math.imul(seed ^ (k * 0x9e3779b1), 0x85ebca6b)
  h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35)
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296
}

/** Working memory of the last mesh; the next one in the same worker starts with it instead of growing anew. */
let spare: { position: Uint16Array; wall: Uint16Array; info: Int8Array; index: Uint32Array; walls: Uint32Array } | null = null

/** Growing vertex and index lists, written in the frame of one building at a time. */
export class Sheet {
  position: Uint16Array = spare?.position ?? new Uint16Array(4 * 32768)
  wall: Uint16Array = spare?.wall ?? new Uint16Array(2 * 32768)
  info: Int8Array = spare?.info ?? new Int8Array(4 * 32768)
  index: Uint32Array = spare?.index ?? new Uint32Array(3 * 32768)
  walls: Uint32Array = spare?.walls ?? new Uint32Array(WALL_WORDS * 4096)
  v = 0
  i = 0
  w = 0
  minX = 65535
  minY = 65535
  minZ = 65535
  maxX = 0
  maxY = 0
  maxZ = 0
  private ox = 0
  private oy = 0
  private ca = 1
  private sa = 0
  private lift = 0
  private id = 0
  private nx = 0
  private nz = 0
  private mat = 0
  private ao = 127
  private wallId = 0
  constructor(private unit: number) {
    spare = null // nobody else may write into it now
  }

  begin(id: number, e: number, n: number, angle: number, base: number): void {
    this.id = id
    this.ox = e
    this.oy = n
    this.ca = Math.cos(angle)
    this.sa = Math.sin(angle)
    this.lift = base
  }

  private reserve(v: number, i: number): void {
    if ((this.v + v) * 4 > this.position.length) {
      const grow = <T extends Uint16Array | Int8Array>(a: T, n: number): T => {
        const b = new (a.constructor as new (n: number) => T)(n)
        b.set(a)
        return b
      }
      const n = Math.max(this.v + v, (this.position.length / 4) * 2)
      this.position = grow(this.position, n * 4)
      this.wall = grow(this.wall, n * 2)
      this.info = grow(this.info, n * 4)
    }
    if (this.i + i > this.index.length) {
      const b = new Uint32Array(Math.max(this.i + i, this.index.length * 2))
      b.set(this.index)
      this.index = b
    }
  }

  /** Material, wall and direction of the faces that follow. The normal is given along u, v and up. */
  face(mat: Mat, nu: number, nv: number, nh: number, wall = 0, ao = 1): void {
    const e = nu * this.ca - nv * this.sa
    const n = -(nu * this.sa + nv * this.ca)
    const s = Math.abs(e) + Math.abs(n) + Math.abs(nh) || 1
    let x = e / s
    let z = n / s
    if (nh < 0) {
      const a = (1 - Math.abs(z)) * (x < 0 ? -1 : 1)
      z = (1 - Math.abs(x)) * (z < 0 ? -1 : 1)
      x = a
    }
    this.nx = Math.round(x * 127)
    this.nz = Math.round(z * 127)
    this.mat = mat
    this.wallId = wall
    this.ao = Math.round(ao * 127)
  }

  point(u: number, v: number, h: number, along = 0): number {
    const k = this.v++
    const x = Math.max(0, Math.min(65535, Math.round((this.ox + u * this.ca - v * this.sa) / this.unit)))
    const z = Math.max(0, Math.min(65535, Math.round((this.oy + u * this.sa + v * this.ca) / this.unit)))
    const y = Math.max(0, Math.min(65535, Math.round((this.lift + h - HEIGHT_OFFSET) / HEIGHT_SCALE)))
    const p = this.position
    p[k * 4] = x
    p[k * 4 + 1] = y
    p[k * 4 + 2] = z
    p[k * 4 + 3] = this.id
    this.wall[k * 2] = Math.max(0, Math.min(65535, along * 50 + 0.5))
    this.wall[k * 2 + 1] = this.wallId
    const f = this.info
    f[k * 4] = this.nx
    f[k * 4 + 1] = this.nz
    f[k * 4 + 2] = this.mat
    f[k * 4 + 3] = this.ao
    if (x < this.minX) this.minX = x
    if (x > this.maxX) this.maxX = x
    if (y < this.minY) this.minY = y
    if (y > this.maxY) this.maxY = y
    if (z < this.minZ) this.minZ = z
    if (z > this.maxZ) this.maxZ = z
    return k
  }

  /** Two triangles through four corners in order round the face, turned to face along the current normal. */
  quad(nu: number, nv: number, nh: number, u0: number, v0: number, h0: number, a0: number, u1: number, v1: number, h1: number, a1: number, u2: number, v2: number, h2: number, a2: number, u3: number, v3: number, h3: number, a3: number): void {
    this.reserve(4, 6)
    // Diagonals, so that a quad with one collapsed side still tells its direction.
    const ax = u2 - u0, ay = h2 - h0, az = v2 - v0
    const bx = u3 - u1, by = h3 - h1, bz = v3 - v1
    const d = (ay * bz - az * by) * nu + (az * bx - ax * bz) * nh + (ax * by - ay * bx) * nv
    const a = this.point(u0, v0, h0, a0)
    const b = this.point(u1, v1, h1, a1)
    const c = this.point(u2, v2, h2, a2)
    const e = this.point(u3, v3, h3, a3)
    const t = this.index
    let i = this.i
    if (d > 0) {
      t[i++] = a; t[i++] = b; t[i++] = c; t[i++] = a; t[i++] = c; t[i++] = e
    } else {
      t[i++] = a; t[i++] = c; t[i++] = b; t[i++] = a; t[i++] = e; t[i++] = c
    }
    this.i = i
  }

  tri(nu: number, nv: number, nh: number, u0: number, v0: number, h0: number, a0: number, u1: number, v1: number, h1: number, a1: number, u2: number, v2: number, h2: number, a2: number): void {
    this.reserve(3, 3)
    const ax = u1 - u0, ay = h1 - h0, az = v1 - v0
    const bx = u2 - u0, by = h2 - h0, bz = v2 - v0
    const d = (ay * bz - az * by) * nu + (az * bx - ax * bz) * nh + (ax * by - ay * bx) * nv
    const a = this.point(u0, v0, h0, a0)
    const b = this.point(u1, v1, h1, a1)
    const c = this.point(u2, v2, h2, a2)
    const t = this.index
    t[this.i++] = a
    t[this.i++] = d > 0 ? b : c
    t[this.i++] = d > 0 ? c : b
  }

  /** A triangulated outline lifted to `height`, facing up, or down when `under`. */
  fan(flat: number[], tris: number[], height: (u: number, v: number) => number, first: number, under = false): void {
    this.reserve(flat.length / 2, tris.length)
    for (let i = 0; i < flat.length; i += 2) this.point(flat[i]!, flat[i + 1]!, height(flat[i]!, flat[i + 1]!))
    for (let i = 0; i < tris.length; i += 3) {
      const a = tris[i]!
      const b = tris[i + 1]!
      const c = tris[i + 2]!
      const turn = (flat[b * 2]! - flat[a * 2]!) * (flat[c * 2 + 1]! - flat[a * 2 + 1]!) - (flat[c * 2]! - flat[a * 2]!) * (flat[b * 2 + 1]! - flat[a * 2 + 1]!)
      // Counter-clockwise on the map is clockwise in the grid of east, up and north.
      const swap = turn > 0 !== under
      this.index[this.i++] = first + a
      this.index[this.i++] = first + (swap ? c : b)
      this.index[this.i++] = first + (swap ? b : c)
    }
  }

  /** An upright rectangle from (u0, v0) to (u1, v1); outward is to the right of that direction. */
  upright(mat: Mat, u0: number, v0: number, u1: number, v1: number, h0: number, h1: number, wall = 0, ao = 1): void {
    const l = Math.hypot(u1 - u0, v1 - v0)
    if (l < 1e-3 || h1 - h0 < 1e-3) return
    const nu = (v1 - v0) / l
    const nv = -(u1 - u0) / l
    this.face(mat, nu, nv, 0, wall, ao)
    this.quad(nu, nv, 0, u0, v0, h0, 0, u1, v1, h0, l, u1, v1, h1, l, u0, v0, h1, 0)
  }

  level(mat: Mat, u0: number, v0: number, u1: number, v1: number, h: number, up = true, ao = 1): void {
    this.face(mat, 0, 0, up ? 1 : -1, 0, ao)
    this.quad(0, 0, up ? 1 : -1, u0, v0, h, 0, u1, v0, h, 0, u1, v1, h, 0, u0, v1, h, 0)
  }

  /** A box along the axes of the building. `faces` is a sum of 1 +u, 2 +v, 4 -u, 8 -v, 16 top, 32 bottom. */
  box(mat: Mat, u0: number, v0: number, u1: number, v1: number, h0: number, h1: number, faces = 31, top: Mat = mat, ao = 1): void {
    if (faces & 1) this.upright(mat, u1, v0, u1, v1, h0, h1, 0, ao)
    if (faces & 2) this.upright(mat, u1, v1, u0, v1, h0, h1, 0, ao)
    if (faces & 4) this.upright(mat, u0, v1, u0, v0, h0, h1, 0, ao)
    if (faces & 8) this.upright(mat, u0, v0, u1, v0, h0, h1, 0, ao)
    if (faces & 16) this.level(top, u0, v0, u1, v1, h1)
    if (faces & 32) this.level(mat, u0, v0, u1, v1, h0, false, 0.6)
  }

  /** Remembers what the shader needs to know about a wall and returns its number. */
  addWall(len: number, top: number, foot: number, gA: number, gB: number, cols: number, role: number, doorAt: number, door: Door, parapet: number, seed: number, left = 0.4, right = 0.4): number {
    if (this.w >= 65535) return 65535
    if ((this.w + 1) * WALL_WORDS > this.walls.length) {
      const b = new Uint32Array(this.walls.length * 2)
      b.set(this.walls)
      this.walls = b
    }
    const q = (v: number, s: number, m: number) => Math.max(0, Math.min(m, Math.round(v * s)))
    const o = this.w * WALL_WORDS
    this.walls[o] = (q(len, 50, 65535) | (q(top, 50, 65535) << 16)) >>> 0
    this.walls[o + 1] = (q(foot, 50, 65535) | (q(gA, 10, 255) << 16) | (q(gB, 10, 255) << 24)) >>> 0
    this.walls[o + 2] = (Math.min(cols, 255) | (role << 8) | (q(doorAt, 255, 255) << 16) | (door << 24)) >>> 0
    this.walls[o + 3] = (q(parapet, 50, 255) | ((seed & 255) << 8) | (q(left, 20, 255) << 16) | (q(right, 20, 255) << 24)) >>> 0
    return this.w++
  }
}

/** Number of window columns on a wall. */
export const columns = (len: number, bay: number): number => Math.max(0, Math.floor((len - 0.8) / bay + 0.35))

/** Everything about one building that several functions need. */
export interface Site {
  t: BuildingTile
  b: number
  seed: number
  look: Look
  bay: number
  shop: Shop
  floor0: number
  groundH: number
  floorH: number
  house: boolean
  front: number
  corner: number
  porch: number
  garage: number
  oldTown: boolean
  /** Ground above the base at a point of the frame. */
  ground(u: number, v: number): number
}

export function siteOf(t: BuildingTile, b: number, extra: number): Site {
  const kind = t.kind[b]!
  const seed = seedOf(t, b)
  const look = lookOf(kind, chance(seed, 71))
  const f = t.front[b]!
  const tu = t.tiltU[b]! / 250
  const tv = t.tiltV[b]! / 250
  // The lowest corner of the building stands on its base.
  let low = 0
  let far = 0
  if ((t.form[b]! & 3) !== Form.Parts) {
    for (let k = t.firstBlock[b]!; k < t.firstBlock[b + 1]!; k++) {
      const u = t.bu[k]! * STEP, v = t.bv[k]! * STEP, hu = t.hu[k]! * STEP, hv = t.hv[k]! * STEP
      low = Math.min(low, tu * u + tv * v - Math.abs(tu) * hu - Math.abs(tv) * hv)
      far = Math.max(far, tu * u + tv * v + Math.abs(tu) * hu + Math.abs(tv) * hv)
    }
  }
  const corner = (f >> 2) & 3
  const front = f & 3
  return {
    t,
    b,
    seed,
    look,
    bay: extra >= 0 && t.xBay[extra]! ? t.xBay[extra]! * STEP : look.bay * (0.94 + 0.12 * chance(seed, 72)),
    shop: extra >= 0 && t.xStreet[extra]! < 255 ? t.xStreet[extra]! : look.shop,
    floor0: t.floor0[b]! / 10,
    groundH: t.groundH[b]! * STEP,
    floorH: Math.max(2.3, t.floorH[b]! * STEP),
    house: isHouse(kind),
    front,
    corner: corner === 1 ? (front + 1) % 4 : corner === 2 ? (front + 3) % 4 : -1,
    porch: (f >> 4) & 3,
    garage: (f >> 6) & 3,
    oldTown: (t.form[b]! & Flag.OldTown) !== 0,
    ground: (u, v) => Math.max(0, Math.min(far - low, tu * u + tv * v - low)),
  }
}

// ------------------------------------------------------------------------------------------------- houses from blocks

/** A block with its roof and where its walls stand under the eaves. */
export interface Block {
  u0: number
  v0: number
  u1: number
  v1: number
  kind: Roof
  hips: number
  role: BlockRole
  eave: number
  slope: number
  /** How far each wall stands back from the edge of the roof; negative where the block runs into its neighbour. */
  back: [number, number, number, number]
  /** Rectangle of the walls. */
  w: [number, number, number, number]
  /** How far the roof next door lies below this one's edge at most, on sides that run into a neighbour. */
  step: [number, number, number, number]
  /** Stretches of each side along which such neighbours stand, as `onSide` counts them. */
  shut: [number, number][][]
}

/** The stretches of a side that are open to the air. */
export function clear(k: Block, side: number, len: number): [number, number][] {
  const out: [number, number][] = []
  let from = 0
  for (const [a, b] of k.shut[side]!) {
    if (a - from > 0.05) out.push([from, a])
    from = Math.max(from, b)
  }
  if (len - from > 0.05) out.push([from, len])
  return out
}

export function insetOf(k: Block, u: number, v: number): number {
  switch (k.kind) {
    case Roof.Flat: return 0
    case Roof.ShedU0: return u - k.u0
    case Roof.ShedU1: return k.u1 - u
    case Roof.ShedV0: return v - k.v0
    case Roof.ShedV1: return k.v1 - v
    case Roof.GableU: {
      let d = Math.min(v - k.v0, k.v1 - v)
      if (k.hips & 1) d = Math.min(d, u - k.u0)
      if (k.hips & 2) d = Math.min(d, k.u1 - u)
      return d
    }
    default: {
      let d = Math.min(u - k.u0, k.u1 - u)
      if (k.hips & 1) d = Math.min(d, v - k.v0)
      if (k.hips & 2) d = Math.min(d, k.v1 - v)
      return d
    }
  }
}
export const roofAt = (k: Block, u: number, v: number): number => k.eave + k.slope * Math.max(0, insetOf(k, u, v))

const ALONG = [0.03, 0.25, 0.5, 0.75, 0.97]

export function blocksOf(s: Site): Block[] {
  const { t, b, look } = s
  const out: Block[] = []
  for (let i = t.firstBlock[b]!; i < t.firstBlock[b + 1]!; i++) {
    const u = t.bu[i]! * STEP, v = t.bv[i]! * STEP, hu = t.hu[i]! * STEP, hv = t.hv[i]! * STEP
    const form = t.bForm[i]!
    out.push({ u0: u - hu, v0: v - hv, u1: u + hu, v1: v + hv, kind: form & 7, hips: (form >> 3) & 3, role: form >> 5, eave: t.eave[i]! * STEP, slope: t.slope[i]! / 150, back: [0, 0, 0, 0], w: [0, 0, 0, 0], step: [0, 0, 0, 0], shut: [[], [], [], []] })
  }
  join(out)
  for (const k of out) if (k.role !== BlockRole.Body) nestle(k, out)
  for (const k of out) {
    const small = Math.min(k.u1 - k.u0, k.v1 - k.v0)
    const over = k.kind === Roof.Flat && !s.house ? 0 : Math.min(look.eaves, small * 0.16)
    const edge = [k.u0, k.v0, k.u1, k.v1]
    for (let side = 0; side < 4; side++) {
      const len = sideLength(edge, side)
      const shut: [number, number][] = []
      let step = 0
      for (const j of out) {
        if (j === k || j.role !== BlockRole.Body) continue
        const at = side & 1 ? (side === 1 ? k.v1 + 0.35 : k.v0 - 0.35) : side === 0 ? k.u1 + 0.35 : k.u0 - 0.35
        if (side & 1 ? at <= j.v0 || at >= j.v1 : at <= j.u0 || at >= j.u1) continue
        const lo = side === 0 ? j.v0 - k.v0 : side === 1 ? k.u1 - j.u1 : side === 2 ? k.v1 - j.v1 : j.u0 - k.u0
        const a = Math.max(0, lo)
        const b = Math.min(len, lo + (side & 1 ? j.u1 - j.u0 : j.v1 - j.v0))
        if (b - a < 0.1) continue
        // Next to a lower roof the side stays an outside wall.
        let deep = 0
        const [u, v] = onSide(edge, side, 0)
        for (const f of ALONG) {
          const t = a + (b - a) * f
          const x = side & 1 ? u - OUT_V[side]! * t : u
          const y = side & 1 ? v : v + OUT_U[side]! * t
          deep = Math.max(deep, roofAt(k, x, y) - roofAt(j, x + OUT_U[side]! * 0.35, y + OUT_V[side]! * 0.35))
        }
        if (deep >= 0.35) continue
        shut.push([a, b])
        step = Math.max(step, deep + 0.35 * j.slope)
      }
      shut.sort((p, q) => p[0] - q[0])
      let free = 0
      let end = 0
      for (const [a, b] of shut) {
        free += Math.max(0, a - end)
        end = Math.max(end, b)
      }
      free += Math.max(0, len - end)
      // A side with other blocks along its whole length belongs to the inside of the house. There the walls run on until
      // they are well inside the neighbour, whose own stand back under its eaves.
      k.back[side] = shut.length > 0 && free < 0.25 ? -(look.eaves + 0.1) : over
      k.step[side] = step
      k.shut[side] = shut
    }
    k.w = [k.u0 + k.back[2]!, k.v0 + k.back[3]!, k.u1 - k.back[0]!, k.v1 - k.back[1]!]
  }
  return out
}

/** Blocks are stored in steps of 5 cm, so two that touch can come one step apart and leave a slot between their roofs. */
function join(blocks: Block[]): void {
  for (const k of blocks) {
    for (const j of blocks) {
      if (k.role !== BlockRole.Body || j.role !== BlockRole.Body) continue
      if (j.u0 > k.u1 && j.u0 < k.u1 + 0.22 && Math.min(k.v1, j.v1) - Math.max(k.v0, j.v0) > 0.3) k.u1 = j.u0
      if (j.v0 > k.v1 && j.v0 < k.v1 + 0.22 && Math.min(k.u1, j.u1) - Math.max(k.u0, j.u0) > 0.3) k.v1 = j.v0
    }
  }
}

/** Height of the house's roof above a point of its frame, or -1 beside it. */
const houseRoof = (blocks: Block[], u: number, v: number): number => {
  let h = -1
  for (const j of blocks) if (j.role === BlockRole.Body && u > j.u0 && u < j.u1 && v > j.v0 && v < j.v1) h = Math.max(h, roofAt(j, u, v))
  return h
}

/**
 * Lets the roof of a porch or carport meet the roof of the house. Both were measured on their own, so one often ended in the
 * air above the other: a lean-to is laid flatter until it reaches the eaves, a gable or a level roof runs on until it dies away.
 */
function nestle(k: Block, blocks: Block[]): void {
  const edge = [k.u0, k.v0, k.u1, k.v1]
  if (k.kind >= Roof.ShedU0 && k.kind <= Roof.ShedV1) {
    const side = k.kind === Roof.ShedU0 ? 0 : k.kind === Roof.ShedV0 ? 1 : k.kind === Roof.ShedU1 ? 2 : 3
    const len = sideLength(edge, side)
    const deep = side & 1 ? k.v1 - k.v0 : k.u1 - k.u0
    let low = 99
    for (const f of [0.06, 0.28, 0.5, 0.72, 0.94]) {
      const [u, v] = onSide(edge, side, len * f, 0.1)
      const h = houseRoof(blocks, u, v)
      if (h > 0) low = Math.min(low, h + 0.03)
    }
    if (k.eave + k.slope * deep <= low || low < k.eave - 0.4) return
    k.slope = Math.max((low - k.eave) / deep, 0.03)
    k.eave = Math.min(k.eave, low - k.slope * deep)
    return
  }
  for (const side of k.kind === Roof.GableU ? [0, 2] : k.kind === Roof.GableV ? [1, 3] : [0, 1, 2, 3]) {
    if (k.kind !== Roof.Flat && !gabled(k, side)) continue
    const len = sideLength(edge, side)
    const top = k.kind === Roof.Flat ? k.eave : k.eave + (k.slope * len) / 2
    const from = onSide(edge, side, len / 2, 0.1)
    const first = houseRoof(blocks, from[0], from[1])
    if (first < 0 || first > top || first < k.eave - 0.8) continue
    for (let d = 0.25; d < 3.2; d += 0.15) {
      const [u, v] = onSide(edge, side, len / 2, d)
      const h = houseRoof(blocks, u, v)
      if (h < 0) break
      if (h < top) continue
      if (side === 0) k.u1 += d
      else if (side === 1) k.v1 += d
      else if (side === 2) k.u0 -= d
      else k.v0 -= d
      break
    }
  }
}

/** The part of a porch or carport that stands clear of the walls of the house, and which of its sides are open. */
export interface Open {
  r: [number, number, number, number]
  free: [boolean, boolean, boolean, boolean]
}

export function openPart(k: Block, blocks: Block[]): Open | null {
  const r: Open['r'] = [k.u0, k.v0, k.u1, k.v1]
  const free: Open['free'] = [true, true, true, true]
  for (const j of blocks) {
    if (j.role !== BlockRole.Body) continue
    const du = Math.min(j.u1, k.u1) - Math.max(j.u0, k.u0)
    const dv = Math.min(j.v1, k.v1) - Math.max(j.v0, k.v0)
    if (du < -0.4 || dv < -0.4) continue
    // The house takes away the end it covers, up to its wall, where it runs along most of that end.
    const alongU = du / (k.u1 - k.u0)
    const alongV = dv / (k.v1 - k.v0)
    if (alongU >= alongV) {
      if (alongU < 0.55) continue
      if (j.v0 + j.v1 > k.v0 + k.v1) {
        r[3] = free[1] ? j.w[1] : Math.min(r[3], j.w[1])
        free[1] = false
      } else {
        r[1] = free[3] ? j.w[3] : Math.max(r[1], j.w[3])
        free[3] = false
      }
    } else {
      if (alongV < 0.55) continue
      if (j.u0 + j.u1 > k.u0 + k.u1) {
        r[2] = free[0] ? j.w[0] : Math.min(r[2], j.w[0])
        free[0] = false
      } else {
        r[0] = free[2] ? j.w[2] : Math.max(r[0], j.w[2])
        free[2] = false
      }
    }
  }
  return r[2] - r[0] > 0.7 && r[3] - r[1] > 0.7 ? { r, free } : null
}

/** That part with its open sides drawn in. */
export const drawnIn = (o: Open, by: number, wall = 0): [number, number, number, number] => [
  o.r[0] + (o.free[2] ? by : -wall), o.r[1] + (o.free[3] ? by : -wall), o.r[2] - (o.free[0] ? by : -wall), o.r[3] - (o.free[1] ? by : -wall),
] // prettier-ignore

/** Porch cut into the front of a house: stretch along the front wall and depth. */
export interface Recess {
  block: number
  a: number
  b: number
  deep: number
  /** The whole front stands back, side walls included. */
  full: boolean
}

/** One stretch of outside wall of a house. */
export interface Stretch {
  block: number
  side: number
  a: number
  b: number
  foot: number
  len: number
  /** The wall ends here at the latest, where it only closes a slot next to a lower block. */
  top?: number
  /** How far the wall stands behind the line that `onSide` walks along. */
  behind?: number
}

/** Point on side `side` of a wall rectangle, `t` metres along it and `out` metres in front. */
export function onSide(w: readonly number[], side: number, t: number, out = 0): [number, number] {
  if (side === 0) return [w[2]! + out, w[1]! + t]
  if (side === 1) return [w[2]! - t, w[3]! + out]
  if (side === 2) return [w[0]! - out, w[3]! - t]
  return [w[0]! + t, w[1]! - out]
}
export const sideLength = (w: readonly number[], side: number): number => (side & 1 ? w[2]! - w[0]! : w[3]! - w[1]!)
export const OUT_U = [1, 0, -1, 0] as const
export const OUT_V = [0, 1, 0, -1] as const

/** Under eaves a wall ends inside the thickness of the roof: ending on its surface it would sparkle through. */
const under = (k: Block, side: number): number => (Math.abs(k.back[side]!) > 0.04 ? 0.03 + 0.03 * k.slope : 0)

/** Where the slopes of a gable end begin on its two sides, how high the wall is there and up to where all of it is level. */
function gableEnd(k: Block, side: number): { a: number; b: number; ha: number; hb: number; base: number } {
  // Where the house goes on beside it, the wall runs further than the roof above it.
  const p = k.back[(side + 3) % 4]!
  const q = k.back[(side + 1) % 4]!
  const ha = k.eave + k.slope * Math.max(p, 0) - under(k, side)
  const hb = k.eave + k.slope * Math.max(q, 0) - under(k, side)
  return { a: Math.max(-p, 0), b: sideLength(k.w, side) - Math.max(-q, 0), ha, hb, base: Math.min(ha, hb) }
}

/** Height of a house's wall at a point of one side: under the roof there. */
function wallTop(k: Block, side: number, t: number): number {
  if (k.kind === Roof.Flat) return k.eave - (k.back[side]! > 0 ? 0.18 : 0)
  // On a gable end the wall proper stops at the eaves and the gable is added on top.
  if (k.kind === Roof.GableU ? !(side & 1) : k.kind === Roof.GableV && side & 1) return gableEnd(k, side).base
  const [u, v] = onSide(k.w, side, t)
  return roofAt(k, Math.max(k.u0, Math.min(k.u1, u)), Math.max(k.v0, Math.min(k.v1, v))) - under(k, side)
}

export function stretches(blocks: Block[]): Stretch[] {
  const out: Stretch[] = []
  blocks.forEach((k, i) => {
    if (k.role !== BlockRole.Body) return
    for (let side = 0; side < 4; side++) {
      const len = sideLength(k.w, side)
      if (len < 0.4) continue
      // Inside the house nobody sees a wall. Only a corner between two neighbours needs one (see nook), and the few
      // centimetres that show where the walls next door are not quite flush.
      const inner = k.back[side]! < 0
      const [before, after] = [k.back[(side + 3) % 4]! < 0, k.back[(side + 1) % 4]! < 0]
      if (inner && after) nook(out, blocks, i, side)
      const cuts = [0, len]
      const over: [number, number, Block][] = []
      const [pu, pv] = onSide(k.w, side, 0, 0.03)
      for (const j of blocks) {
        if (j === k || j.role !== BlockRole.Body) continue
        const inside = side & 1 ? pv > j.w[1] && pv < j.w[3] : pu > j.w[0] && pu < j.w[2]
        if (!inside) continue
        // Where along this side the other block begins and ends.
        const lo = side === 0 ? j.w[1] - k.w[1] : side === 1 ? k.w[2] - j.w[2] : side === 2 ? k.w[3] - j.w[3] : j.w[0] - k.w[0]
        const a = Math.max(0, lo)
        const b = Math.min(len, lo + (side & 1 ? j.w[2] - j.w[0] : j.w[3] - j.w[1]))
        if (b - a < 0.05) continue
        cuts.push(a, b)
        over.push([a, b, j])
      }
      cuts.sort((a, b) => a - b)
      let last: Stretch | null = null
      for (let c = 0; c + 1 < cuts.length; c++) {
        const a = cuts[c]!
        const b = cuts[c + 1]!
        if (b - a < (inner ? 0.01 : 0.05)) continue
        const m = (a + b) / 2
        if (inner) {
          if (b - a > 0.9 || (before && a < 0.01) || (after && b > len - 0.01) || over.some(([p, q]) => m > p && m < q)) continue
          const h = houseRoof(blocks, ...onSide(k.w, side, m, 0.03))
          out.push({ block: i, side, a, b, foot: 0, len: b - a, top: h > 0 ? h - 0.05 : 99 })
          continue
        }
        let foot = 0
        for (const [p, q, j] of over) {
          if (m < p || m > q) continue
          let low = 1e9
          for (const x of [a + 0.02, m, b - 0.02]) {
            const [u, v] = onSide(k.w, side, x, 0.03)
            low = Math.min(low, roofAt(j, u, v))
          }
          foot = Math.max(foot, low)
        }
        if (foot > Math.min(wallTop(k, side, a), wallTop(k, side, b)) - 0.12) {
          last = null
          continue
        }
        if (last && Math.abs(last.foot - foot) < 0.2 && Math.abs(last.b - a) < 0.01) {
          last.b = b
          last.len = b - last.a
        } else out.push((last = { block: i, side, a, b, foot, len: b - a }))
      }
      if (!inner) bridge(out, blocks, i, side)
    }
  })
  return out
}

/**
 * Two blocks that stand side by side but not flush: each keeps its walls back under its own eaves, which would leave a
 * slot between them. The wall round the corner that lies against the other block is led across it.
 */
function bridge(out: Stretch[], blocks: Block[], i: number, side: number): void {
  const k = blocks[i]!
  if (k.back[side]! < 0) return
  const across = (side + 2) % 4
  const odd = (side & 1) === 1
  for (let n = 0; n < blocks.length; n++) {
    const j = blocks[n]!
    if (n === i || j.role !== BlockRole.Body || j.back[across]! < 0) continue
    const apart = side === 0 ? j.u0 - k.u1 : side === 1 ? j.v0 - k.v1 : side === 2 ? k.u0 - j.u1 : k.v0 - j.v1
    const gap = apart + k.back[side]! + j.back[across]!
    if (apart < -0.7 || apart > 0.4 || gap < 0.03) continue
    const [k0, k1, j0, j1] = odd ? [k.w[0], k.w[2], j.w[0], j.w[2]] : [k.w[1], k.w[3], j.w[1], j.w[3]]
    if (Math.min(k1, j1) - Math.max(k0, j0) < 0.05) continue
    for (const low of [true, false]) {
      const by = low ? k0 - j0 : j1 - k1
      if (by < -0.005 || (by < 0.005 && i > n)) continue
      const round = odd ? (low ? 2 : 0) : low ? 3 : 1
      if (k.back[round]! < 0) continue
      const len = sideLength(k.w, round)
      const [a, b] = round === (side + 3) % 4 ? [len, len + gap] : [-gap, 0]
      const [u, v] = onSide(k.w, round, (a + b) / 2)
      const top = roofAt(j, Math.max(j.u0, Math.min(j.u1, u)), Math.max(j.v0, Math.min(j.v1, v))) - 0.05
      out.push({ block: i, side: round, a, b, foot: 0, len: gap, top })
    }
  }
}

/**
 * Where a block touches one neighbour on this side and another on the next, the walls of both stand back under their eaves
 * and leave its corner open. Two short walls lead theirs on until they meet.
 */
function nook(out: Stretch[], blocks: Block[], i: number, side: number): void {
  const k = blocks[i]!
  const next = (side + 1) % 4
  const edge = [k.u0, k.v0, k.u1, k.v1]
  const len = sideLength(edge, side)
  const [pu, pv] = onSide(edge, side, len + 0.35, 0.35)
  if (houseRoof(blocks, pu, pv) >= 0) return
  const run = -k.back[side]!
  const over = run - 0.1
  let top = 99
  for (const [t, o] of [[len - over, -over], [len + 0.1, -over], [len - over, 0.1]] as const) {
    const [u, v] = onSide(edge, side, t, o)
    const h = houseRoof(blocks, u, v)
    if (h > 0) top = Math.min(top, h - 0.05)
  }
  const wide = run + over
  const end = sideLength(k.w, side)
  out.push({ block: i, side, a: end - wide, b: end, foot: 0, len: wide, top, behind: wide })
  out.push({ block: i, side: next, a: 0, b: wide, foot: 0, len: wide, top, behind: wide })
}

/** Where the front door is and how the porch lies. The close-up set asks the same question, so the two agree. */
export function entrance(s: Site, blocks: Block[], walls: Stretch[]): { wall: number; at: number; recess: Recess | null; porch: number } {
  let porch = -1
  let best = -1
  let score = -1
  walls.forEach((w, i) => {
    if (w.side !== s.front || w.foot > 0.6 || w.len < 1.6) return
    const k = blocks[w.block]!
    const ahead = [k.w[2], k.w[3], -k.w[0], -k.w[1]][s.front]!
    let q = Math.min(w.len, 14) + ahead * 0.8 + 40
    let own = -1
    let most = 0.9
    blocks.forEach((p, j) => {
      const o = p.role === BlockRole.Porch ? openPart(p, blocks) : null
      if (!o || o.free[(w.side + 2) % 4]) return
      const near = [o.r[0], o.r[1], -o.r[2], -o.r[3]][w.side]! - ahead
      const a = along(o.r, w.side, k)
      const shared = Math.min(w.b, a + sideLength(o.r, w.side)) - Math.max(w.a, a)
      if (Math.abs(near) < 0.8 && shared > most) {
        most = shared
        own = j
      }
    })
    if (own >= 0) q += 60
    if (q > score) {
      score = q
      best = i
      porch = own
    }
  })
  if (best < 0) return { wall: -1, at: 0.5, recess: null, porch }
  const w = walls[best]!
  const k = blocks[w.block]!
  const r = chance(s.seed, 3)
  const kind = s.t.kind[s.b]!
  let at = 0.35 + 0.3 * r
  if (kind === K_SHOTGUN) at = r < 0.5 ? 0.27 : 0.73
  if (kind === K_FOUR) at = r < 0.6 ? 0.28 : 0.5
  let recess: Recess | null = null
  if (porch >= 0) {
    // The door opens onto the porch.
    const p = openPart(blocks[porch]!, blocks)!
    const a = along(p.r, w.side, k)
    const span = sideLength(p.r, w.side)
    at = (Math.max(w.a, Math.min(w.b, a + span * (0.35 + 0.3 * r))) - w.a) / w.len
  } else if (s.porch === 1 && w.len > 4) {
    const depth = w.side & 1 ? k.w[3] - k.w[1] : k.w[2] - k.w[0]
    const whole = Math.abs(w.len - sideLength(k.w, w.side)) < 0.1 && k.back[(w.side + 1) % 4]! >= 0 && k.back[(w.side + 3) % 4]! >= 0
    const wide = kind === K_SHOTGUN || ((kind === K_BUNGALOW || kind === K_FOUR || kind === K_HARBOR) && chance(s.seed, 4) < 0.62)
    if (wide && whole && depth > 6) recess = { block: w.block, a: 0, b: w.len, deep: Math.min(2.3, depth * 0.24), full: true }
    else {
      const small = kind === K_RANCH || kind === K_SUBURB || kind === K_COTTAGE || kind === K_TUDOR
      const span = Math.min(small ? 2.6 : w.len * 0.55, w.len - 1.2)
      const mid = Math.max(span / 2 + 0.6, Math.min(w.len - span / 2 - 0.6, w.len * at))
      recess = { block: w.block, a: w.a + mid - span / 2, b: w.a + mid + span / 2, deep: Math.min(small ? 1.3 : 2.1, depth * 0.24), full: false }
    }
    at = recess.full ? at : 0.5
  }
  return { wall: best, at: Math.max(0.06, Math.min(0.94, at)), recess, porch }
}
/** Where a rectangle begins, measured along one side of block k. */
const along = (p: readonly number[], side: number, k: Block): number => (side === 0 ? p[1]! - k.w[1] : side === 1 ? k.w[2] - p[2]! : side === 2 ? k.w[3] - p[3]! : p[0]! - k.w[0])

const K_SHOTGUN = kindIndex('shotgun')
const K_BUNGALOW = kindIndex('bungalow')
const K_FOUR = kindIndex('foursquare')
const K_HARBOR = kindIndex('harbor')
const K_RANCH = kindIndex('ranch')
const K_SUBURB = kindIndex('suburb')
const K_COTTAGE = kindIndex('cottage')
const K_TUDOR = kindIndex('tudor')
const K_VILLA = kindIndex('villa')
const K_CANOPY = kindIndex('canopy')
const K_SHED = kindIndex('shed')
const K_LOFT = kindIndex('loft')
const K_MAIN = kindIndex('mainstreet')
const K_EARLY = kindIndex('office_early')
const K_CHURCH = kindIndex('church')
const K_PARKING = kindIndex('parking')

const gabled = (k: Block, side: number): boolean => k.kind <= Roof.GableV && !HIPPED(k, side)
const HIPPED = (k: Block, side: number): boolean => (k.kind === Roof.GableU ? (side === 0 ? (k.hips & 2) !== 0 : side === 2 ? (k.hips & 1) !== 0 : true) : k.kind === Roof.GableV ? (side === 1 ? (k.hips & 2) !== 0 : side === 3 ? (k.hips & 1) !== 0 : true) : true)

/** Roofs that touch overlap a little: their edges have different corners, and rounding would open cracks between them. */
const lap = (k: Block, side: number): number => (k.shut[side]!.length ? 0.04 : 0)

/** Roof planes of a block and, close up, the boards along its edges and the boxed eaves below. */
function roofOf(m: Sheet, s: Site, k: Block, level: number): void {
  const S = k.slope
  const E = k.eave
  const u0 = k.u0 - lap(k, 2), v0 = k.v0 - lap(k, 3), u1 = k.u1 + lap(k, 0), v1 = k.v1 + lap(k, 1)
  const thick = s.t.kind[s.b] === K_SHED ? 0.1 : 0.17
  if (k.kind === Roof.Round) return
  if (k.kind === Roof.Flat) {
    m.level(Mat.Flat, u0, v0, u1, v1, E)
    if (level === 0) return
    const edge = [k.u0, k.v0, k.u1, k.v1]
    for (let side = 0; side < 4; side++) {
      if (s.house && k.back[side]! >= 0) m.upright(Mat.Trim, ...onSide(edge, side, 0), ...onSide(edge, side, sideLength(edge, side)), E - 0.22, E)
      // The roof next door may lie a hand's breadth lower: nobody shall look under this one there.
      else if (k.step[side]! > 0.02) for (const [a, b] of k.shut[side]!) m.upright(Mat.Flat, ...onSide(edge, side, a), ...onSide(edge, side, b), E - k.step[side]! - 0.05, E, 0, 0.8)
    }
    if (s.house) m.level(Mat.Soffit, u0, v0, u1, v1, E - 0.2, false, 0.7)
    return
  }
  if (k.kind >= Roof.ShedU0) {
    const alongU = k.kind <= Roof.ShedU1
    const l = Math.hypot(S, 1)
    const sign = k.kind === Roof.ShedU0 || k.kind === Roof.ShedV0 ? -1 : 1
    const nu = alongU ? (sign * S) / l : 0
    const nv = alongU ? 0 : (sign * S) / l
    const h = (u: number, v: number) => E + S * (k.kind === Roof.ShedU0 ? u - k.u0 : k.kind === Roof.ShedU1 ? k.u1 - u : k.kind === Roof.ShedV0 ? v - k.v0 : k.v1 - v)
    m.face(Mat.Pitched, nu, nv, 1 / l)
    m.quad(nu, nv, 1 / l, u0, v0, h(u0, v0), 0, u1, v0, h(u1, v0), 0, u1, v1, h(u1, v1), 0, u0, v1, h(u0, v1), 0)
    if (level > 0) edges(m, [[u0, v0, h(u0, v0)], [u1, v0, h(u1, v0)], [u1, v1, h(u1, v1)], [u0, v1, h(u0, v1)]], k, thick)
    return
  }
  // Gables and hips. The ridge runs along u or v; a hip at both ends of a short block turns it round.
  let alongU = k.kind === Roof.GableU
  if (k.hips === 3 && (alongU ? u1 - u0 < v1 - v0 : v1 - v0 < u1 - u0)) alongU = !alongU
  const half = (alongU ? v1 - v0 : u1 - u0) / 2
  const a0 = alongU ? u0 : v0
  const a1 = alongU ? u1 : v1
  const mid = alongU ? (v0 + v1) / 2 : (u0 + u1) / 2
  let ra = k.hips & 1 ? a0 + half : a0
  let rb = k.hips & 2 ? a1 - half : a1
  if (ra > rb) ra = rb = k.hips === 1 ? a1 : k.hips === 2 ? a0 : (ra + rb) / 2
  const R = E + S * half
  const l = Math.hypot(S, 1)
  const q = (x: number, y: number): [number, number] => (alongU ? [x, y] : [y, x])
  const c0 = alongU ? v0 : u0
  const c1 = alongU ? v1 : u1
  if ((k.hips === 1 || k.hips === 2) && a1 - a0 < half - 0.05) {
    // The hip reaches the far end before it reaches the ridge, which leaves a level top there.
    const L = a1 - a0
    const x = k.hips === 1 ? a0 : a1
    const y = k.hips === 1 ? a1 : a0
    const T = E + S * L
    const [nu, nv] = q(((x < y ? -1 : 1) * S) / l, 0)
    const [au, av] = q(x, c0), [bu, bv] = q(x, c1), [cu, cv] = q(y, c1 - L), [du, dv] = q(y, c0 + L)
    m.face(Mat.Pitched, nu, nv, 1 / l)
    m.quad(nu, nv, 1 / l, au, av, E, 0, bu, bv, E, 0, cu, cv, T, 0, du, dv, T, 0)
    for (const side of [-1, 1]) {
      const [ou, ov] = q(0, (side * S) / l)
      const c = side < 0 ? c0 : c1
      const [pu, pv] = q(x, c), [ru, rv] = q(y, c), [tu, tv] = q(y, c - side * L)
      m.face(Mat.Pitched, ou, ov, 1 / l)
      m.tri(ou, ov, 1 / l, pu, pv, E, 0, ru, rv, E, 0, tu, tv, T, 0)
    }
    if (level > 0) {
      const ring: [number, number, number][] = []
      const add = (e: number, f: number, h: number) => {
        const [u, v] = q(e, f)
        ring.push([u, v, h])
      }
      add(a0, c0, E)
      add(a1, c0, E)
      if (k.hips === 1) {
        add(a1, c0 + L, T)
        add(a1, c1 - L, T)
      }
      add(a1, c1, E)
      add(a0, c1, E)
      if (k.hips === 2) {
        add(a0, c1 - L, T)
        add(a0, c0 + L, T)
      }
      if (!alongU) ring.reverse()
      edges(m, ring, k, thick)
    }
    return
  }
  for (const side of [-1, 1]) {
    const c = side < 0 ? c0 : c1
    const [nu, nv] = q(0, (side * S) / l)
    const [au, av] = q(a0, c), [bu, bv] = q(a1, c), [cu, cv] = q(rb, mid), [du, dv] = q(ra, mid)
    m.face(Mat.Pitched, nu, nv, 1 / l)
    if (rb - ra < 0.02) m.tri(nu, nv, 1 / l, au, av, E, 0, bu, bv, E, 0, cu, cv, R, 0)
    else m.quad(nu, nv, 1 / l, au, av, E, 0, bu, bv, E, 0, cu, cv, R, 0, du, dv, R, 0)
  }
  for (const end of [0, 1]) {
    if (!(k.hips & (end ? 2 : 1))) continue
    const x = end ? a1 : a0
    const p = end ? rb : ra
    const run = Math.max(Math.abs(p - x), 0.3)
    const sl = (R - E) / run
    const n = Math.hypot(sl, 1)
    const [nu, nv] = q(((end ? 1 : -1) * sl) / n, 0)
    const [au, av] = q(x, c0), [bu, bv] = q(x, c1), [cu, cv] = q(p, mid)
    m.face(Mat.Pitched, nu, nv, 1 / n)
    m.tri(nu, nv, 1 / n, au, av, E, 0, bu, bv, E, 0, cu, cv, R, 0)
  }
  if (level > 0) {
    const ring: [number, number, number][] = []
    const add = (x: number, y: number, h: number) => {
      const [u, v] = q(x, y)
      ring.push([u, v, h])
    }
    add(a0, c0, E)
    add(a1, c0, E)
    if (!(k.hips & 2)) add(a1, mid, R)
    add(a1, c1, E)
    add(a0, c1, E)
    if (!(k.hips & 1)) add(a0, mid, R)
    if (!alongU) ring.reverse()
    edges(m, ring, k, thick)
  }
}

/** Fascia and rake boards round the edge of a roof, and the soffit behind them. The ring runs counter-clockwise. */
function edges(m: Sheet, ring: [number, number, number][], k: Block, thick: number): void {
  const walked = [-lap(k, 3), -lap(k, 0), -lap(k, 1), -lap(k, 2)]
  for (let i = 0; i < ring.length; i++) {
    const [pu, pv, ph] = ring[i]!
    const [qu, qv, qh] = ring[(i + 1) % ring.length]!
    const l = Math.hypot(qu - pu, qv - pv)
    if (l < 0.05) continue
    const du = (qu - pu) / l
    const dv = (qv - pv) / l
    const nu = dv
    const nv = -du
    const side = nu > 0.7 ? 0 : nv > 0.7 ? 1 : nu < -0.7 ? 2 : 3
    const rise = (qh - ph) / l
    const start = walked[side]!
    walked[side] = start + l
    const back = k.back[side]!
    const low = k.step[side]! + 0.05
    const whole = start + l
    const open = back < 0 ? [] : clear(k, side, whole)
    if (low > 0.07) {
      // As on level roofs, a board closes the step to a roof that lies a little lower.
      m.face(Mat.Pitched, nu, nv, 0, 0, 0.8)
      for (const [x, y] of back < 0 ? [[start, whole] as const] : k.shut[side]!) {
        const a = Math.max(x, start) - start, b = Math.min(y, whole) - start
        if (b - a < 0.05) continue
        const ha = ph + rise * a, hb = ph + rise * b
        m.quad(nu, nv, 0, pu + du * a, pv + dv * a, ha - low, 0, pu + du * b, pv + dv * b, hb - low, l, pu + du * b, pv + dv * b, hb, l, pu + du * a, pv + dv * a, ha, 0)
      }
    }
    for (const [x, y] of open) {
      const a = Math.max(x, start) - start, b = Math.min(y, whole) - start
      if (b - a < 0.05) continue
      const ua = pu + du * a, va = pv + dv * a, ha = ph + rise * a
      const ub = pu + du * b, vb = pv + dv * b, hb = ph + rise * b
      m.face(Mat.Trim, nu, nv, 0)
      m.quad(nu, nv, 0, ua, va, ha - thick, a, ub, vb, hb - thick, b, ub, vb, hb, b, ua, va, ha, a)
      if (back < 0.04) continue
      // Behind the board: level under the eaves, along the slope at a gable, and falling with the roof at its high edge.
      const o = back + 0.02
      const sink = Math.abs(rise) < 0.01 && ph > k.eave + 0.02 ? k.slope * o : 0
      m.face(Mat.Soffit, 0, 0, -1, 0, 0.75)
      m.quad(0, 0, -1, ua, va, ha - thick, 0, ub, vb, hb - thick, 0, ub - nu * o, vb - nv * o, hb - thick - sink, 0, ua - nu * o, va - nv * o, ha - thick - sink, 0)
      // At the foot of a gable the boxed eaves show their end: a small triangle between the board and the wall.
      const reach = Math.min(k.back[(side + (rise > 0 ? 3 : 1)) % 4]!, b - a)
      if (Math.abs(rise) < 0.1 || reach < 0.04 || (rise > 0 ? a > 0.01 : b < l - 0.01)) continue
      m.face(Mat.Trim, nu, nv, 0)
      if (rise > 0) m.tri(nu, nv, 0, ua, va, ha - thick, 0, ua + du * reach, va + dv * reach, ha - thick, reach, ua + du * reach, va + dv * reach, ha - thick + rise * reach, reach)
      else m.tri(nu, nv, 0, ub - du * reach, vb - dv * reach, hb - thick, 0, ub, vb, hb - thick, reach, ub - du * reach, vb - dv * reach, hb - thick - rise * reach, 0)
    }
  }
}

function houseWalls(m: Sheet, s: Site, blocks: Block[], level: number): void {
  const walls = stretches(blocks)
  const door = entrance(s, blocks, walls)
  const deepAll = level > 0 && door.recess?.full ? door.recess : null
  walls.forEach((w, i) => {
    const k = blocks[w.block]!
    let a = w.a
    let b = w.b
    let bits = 0
    const role = w.side === s.front ? Role.Front : w.side === s.corner ? Role.Street : Role.Yard
    if (w.foot > 0.6) bits |= WallBit.Upper
    if (deepAll && w.block === deepAll.block) {
      // The side walls of a house with a porch across its front begin behind the porch.
      if (w.side === (s.front + 1) % 4) a = Math.max(a, deepAll.deep)
      if (w.side === (s.front + 3) % 4) b = Math.min(b, sideLength(k.w, w.side) - deepAll.deep)
      if (b - a < 0.3) return
    }
    const isDoor = i === door.wall
    const r = level > 0 && isDoor ? door.recess : null
    if (r && !r.full) {
      const parts: [number, number, number][] = [[a, r.a, 0], [r.a, r.b, r.deep], [r.b, b, 0]]
      const [ua, va] = onSide(k.w, w.side, r.a)
      const [ub, vb] = onSide(k.w, w.side, r.b)
      const iu = -OUT_U[w.side]! * r.deep
      const iv = -OUT_V[w.side]! * r.deep
      const top = wallTop(k, w.side, (r.a + r.b) / 2) - 0.02
      const id = m.addWall(r.deep, top, 0, 0, 0, 0, Role.Yard | WallBit.Porch, 0, Door.None, 0, s.seed)
      m.upright(Mat.Wall, ua, va, ua + iu, va + iv, s.floor0 - 0.1, top, id, 0.8)
      m.upright(Mat.Wall, ub + iu, vb + iv, ub, vb, s.floor0 - 0.1, top, id, 0.8)
      porchBox(m, s, k, w.side, r, top)
      for (const [p, q, deep] of parts) if (q - p > 0.02) plainStretch(m, s, blocks, w, p, q, deep, role | bits | (deep ? WallBit.Porch : 0), deep ? 0.5 : -1)
      return
    }
    if (r) porchBox(m, s, k, w.side, r, wallTop(k, w.side, w.len / 2) - 0.02)
    let g = 0
    if (isDoor && s.garage && w.len > 11 && !r) g = s.garage === 1 ? WallBit.GarageLeft : WallBit.GarageRight
    const own = isDoor && door.porch >= 0 ? WallBit.Porch : r ? WallBit.Porch : 0
    plainStretch(m, s, blocks, w, a, b, r ? r.deep : 0, role | bits | g | own, isDoor ? door.at : -1)
  })
  // Gables above the walls.
  for (let n = 0; n < blocks.length; n++) {
    const k = blocks[n]!
    if (k.role !== BlockRole.Body || k.kind > Roof.GableV) continue
    for (let side = 0; side < 4; side++) {
      if (HIPPED(k, side)) continue
      const len = sideLength(k.w, side)
      const { a, b, ha, hb, base } = gableEnd(k, side)
      const half = (side & 1 ? k.u1 - k.u0 : k.v1 - k.v0) / 2
      // A hip that comes from the far end can cut the gable off below its ridge.
      const deep = (side & 1 ? k.v1 - k.v0 : k.u1 - k.u0) - k.back[side]!
      const flat = k.hips ? Math.max(half - deep, 0) : 0
      const peak = k.eave + k.slope * (half - flat) - under(k, side)
      if (peak - base < 0.08 || k.back[side]! < 0) continue
      const mid = side & 1 ? (k.u0 + k.u1) / 2 - k.w[0] : (k.v0 + k.v1) / 2 - k.w[1]
      const t = side === 1 || side === 2 ? len - mid : mid
      const nu = OUT_U[side]!, nv = OUT_V[side]!
      const [ua, va] = onSide(k.w, side, a)
      const [ub, vb] = onSide(k.w, side, b)
      const [uc, vc] = onSide(k.w, side, t + flat)
      const [ud, vd] = onSide(k.w, side, t - flat)
      const id = m.addWall(len, base, 0, 0, 0, 0, (side === s.front ? Role.Front : Role.Yard) | WallBit.Upper, 0, Door.Gable, peak - base, s.seed)
      m.face(Mat.Wall, nu, nv, 0, id)
      if (ha - base > 0.02) m.tri(nu, nv, 0, ua, va, base, a, ud, vd, peak, t - flat, ua, va, ha, a)
      if (hb - base > 0.02) m.tri(nu, nv, 0, ub, vb, base, b, ub, vb, hb, b, uc, vc, peak, t + flat)
      if (flat > 0.05) {
        m.quad(nu, nv, 0, ua, va, base, a, ub, vb, base, b, uc, vc, peak, t + flat, ud, vd, peak, t - flat)
        continue
      }
      // With a corner wherever the wall below has one, or light would sparkle through the seam.
      const seams = [b]
      walls.forEach((w, i) => {
        if (w.block !== n || w.side !== side) return
        seams.push(w.a, w.b)
        if (i === door.wall && door.recess && !door.recess.full && level > 0) seams.push(door.recess.a, door.recess.b)
      })
      seams.sort((x, y) => x - y)
      let from = a
      for (const to of seams) {
        if (to - from < 0.02 || to > b) continue
        const [p, q] = onSide(k.w, side, from)
        const [x, y] = onSide(k.w, side, to)
        m.tri(nu, nv, 0, p, q, base, from, x, y, base, to, uc, vc, peak, t)
        from = to
      }
    }
  }
}

function plainStretch(m: Sheet, s: Site, blocks: Block[], w: Stretch, a: number, b: number, deep: number, role: number, doorAt: number): void {
  const k = blocks[w.block]!
  const back = deep + (w.behind ?? 0)
  const at = (t: number): [number, number] => onSide(k.w, w.side, t, -back)
  const top = (t: number): number => Math.min(wallTop(k, w.side, t), w.top ?? 99)
  const [ua, va] = at(a)
  const [ub, vb] = at(b)
  const len = b - a
  const id = m.addWall(len, Math.min(top(a), top(b)), w.foot, s.ground(ua, va), s.ground(ub, vb), columns(len, s.bay), role, Math.max(doorAt, 0), doorAt >= 0 ? Door.House : Door.None, 0, s.seed + w.side * 31 + w.block * 7)
  const low = w.foot > 0.6 ? w.foot - 0.4 : deep ? Math.min(s.floor0, 9) - 0.15 : -0.6
  const nu = OUT_U[w.side]!
  const nv = OUT_V[w.side]!
  m.face(Mat.Wall, nu, nv, 0, id, deep ? 0.75 : 1)
  const piece = (from: number, to: number, h0: number, h1: number): void => {
    const [u0, v0] = at(from)
    const [u1, v1] = at(to)
    m.quad(nu, nv, 0, u0, v0, low, from - a, u1, v1, low, to - a, u1, v1, h1, to - a, u0, v0, h0, from - a)
  }
  let from = a
  let to = b
  if (!back) {
    // Where the wall runs on into the block next door it stays below the roof there.
    const p = -k.back[(w.side + 3) % 4]!
    const q = sideLength(k.w, w.side) + k.back[(w.side + 1) % 4]!
    for (const [x, y] of [[a, p], [q, b]] as const) {
      if (y - x < 0.05 || x < a || y > b) continue
      const h = Math.min(...[x + 0.02, y - 0.02].map((t) => houseRoof(blocks, ...at(t)))) - 0.05
      if (h < low + 0.5 || h > top(x) - 0.02) continue
      piece(x, y, h, h)
      if (x === a) from = y
      else to = x
    }
  }
  piece(from, to, top(from), top(to))
}

/** Height of the upper floor of a porch two storeys tall, as in Harbor Town and on the great houses; 0 for any other. */
export function gallery(s: Site, top: number): number {
  const kind = s.t.kind[s.b]!
  return (kind === K_HARBOR || kind === K_VILLA || kind === K_FOUR) && top - s.floor0 > 2 * s.floorH - 0.9 ? s.floor0 + s.floorH : 0
}

/** Floor, ceiling and front beam of a porch cut into the house. */
function porchBox(m: Sheet, s: Site, k: Block, side: number, r: Recess, top: number): void {
  const [ua, va] = onSide(k.w, side, r.a)
  const [ub, vb] = onSide(k.w, side, r.b)
  const iu = -OUT_U[side]! * (r.deep + 0.05)
  const iv = -OUT_V[side]! * (r.deep + 0.05)
  const u0 = Math.min(ua, ub, ua + iu, ub + iu), u1 = Math.max(ua, ub, ua + iu, ub + iu)
  const v0 = Math.min(va, vb, va + iv, vb + iv), v1 = Math.max(va, vb, va + iv, vb + iv)
  const f = Math.max(s.floor0 - 0.04, 0.05)
  m.box(Mat.Concrete, u0, v0, u1, v1, -0.6, f, 31)
  m.level(Mat.Porch, u0, v0, u1, v1, top - 0.03, false, 0.85)
  const up = gallery(s, top)
  if (up) {
    m.box(Mat.Trim, u0, v0, u1, v1, up - 0.3, up, 31)
    m.level(Mat.Porch, u0, v0, u1, v1, up - 0.3, false, 0.85)
  }
  const h = Math.min(0.34, top - s.floor0 - 2.05)
  if (h > 0.08) {
    m.upright(Mat.Trim, ua, va, ub, vb, top - h, top + 0.02)
    m.upright(Mat.Trim, ub - OUT_U[side]! * 0.16, vb - OUT_V[side]! * 0.16, ua - OUT_U[side]! * 0.16, va - OUT_V[side]! * 0.16, top - h, top)
    if (r.full) {
      m.upright(Mat.Trim, ub, vb, ub + iu, vb + iv, top - h, top + 0.02)
      m.upright(Mat.Trim, ua + iu, va + iv, ua, va, top - h, top + 0.02)
    }
  }
}

/** A roofed porch or carport in front of the house: beam, ceiling and floor; posts belong to the close-up set. */
function openBlock(m: Sheet, s: Site, k: Block, blocks: Block[]): void {
  const o = openPart(k, blocks)
  if (!o) return
  const h = 0.3
  const r = drawnIn(o, 0.12)
  const [u0, v0, u1, v1] = r
  const e = k.eave - 0.05
  for (let side = 0; side < 4; side++) {
    if (!o.free[side]) continue
    const len = sideLength(r, side)
    const [a, b] = onSide(r, side, 0)
    const [c, d] = onSide(r, side, len)
    const nu = OUT_U[side]!, nv = OUT_V[side]!
    m.upright(Mat.Trim, a, b, c, d, e - h, e + 0.05)
    m.upright(Mat.Trim, c - nu * 0.15, d - nv * 0.15, a - nu * 0.15, b - nv * 0.15, e - h, e)
    // Between the beam and a roof that climbs along this side there is a wall: the triangle of a gable or of a lean-to.
    const mid = side & 1 ? (k.u0 + k.u1) / 2 - u0 : (k.v0 + k.v1) / 2 - v0
    const ridge = side === 0 || side === 3 ? mid : len - mid
    const stops = k.kind <= Roof.GableV && !HIPPED(k, side) && ridge > 0.1 && ridge < len - 0.1 ? [0, ridge, len] : [0, len]
    const tops = stops.map((t) => {
      const [u, v] = onSide(r, side, t)
      return roofAt(k, Math.max(k.u0, Math.min(k.u1, u)), Math.max(k.v0, Math.min(k.v1, v))) - 0.03
    })
    const peak = Math.max(...tops)
    if (peak - e < 0.15) continue
    const id = m.addWall(len, e, 0, 0, 0, 0, (side === s.front ? Role.Front : Role.Yard) | WallBit.Upper, 0, Door.Gable, peak - e, s.seed)
    m.face(Mat.Wall, nu, nv, 0, id)
    for (let i = 0; i + 1 < stops.length; i++) {
      const ta = stops[i]!, tb = stops[i + 1]!, ha = Math.max(tops[i]!, e), hb = Math.max(tops[i + 1]!, e)
      const [ua, va] = onSide(r, side, ta)
      const [ub, vb] = onSide(r, side, tb)
      if (ha - e < 0.1) m.tri(nu, nv, 0, ua, va, e, ta, ub, vb, e, tb, ub, vb, hb, tb)
      else if (hb - e < 0.1) m.tri(nu, nv, 0, ua, va, e, ta, ub, vb, e, tb, ua, va, ha, ta)
      else m.quad(nu, nv, 0, ua, va, e, ta, ub, vb, e, tb, ub, vb, hb, tb, ua, va, ha, ta)
    }
  }
  m.level(k.role === BlockRole.Porch ? Mat.Porch : Mat.Soffit, u0, v0, u1, v1, e - 0.08, false, 0.85)
  if (k.role !== BlockRole.Porch) return
  const [fu0, fv0, fu1, fv1] = drawnIn(o, 0.2, 0.03)
  m.box(Mat.Concrete, fu0, fv0, fu1, fv1, -0.6, Math.max(s.floor0 - 0.04, 0.1), 31)
  const up = gallery(s, e)
  if (up) {
    m.box(Mat.Trim, u0, v0, u1, v1, up - 0.3, up, 31)
    m.level(Mat.Porch, u0, v0, u1, v1, up - 0.3, false, 0.85)
  }
}

function house(m: Sheet, s: Site, level: number): void {
  const blocks = blocksOf(s)
  houseWalls(m, s, blocks, level)
  for (const k of blocks) {
    roofOf(m, s, k, level)
    if (k.role !== BlockRole.Body && level > 0) openBlock(m, s, k, blocks)
  }
  // Older houses had fires. Where the lidar was too coarse to see a chimney, one is assumed.
  const kind = s.t.kind[s.b]!
  const old = kind === K_BUNGALOW || kind === K_FOUR || kind === K_TUDOR || kind === K_VILLA || kind === K_COTTAGE
  if (level > 0 && old && !(s.t.form[s.b]! & Flag.Fine) && chance(s.seed, 8) < 0.72) {
    const k = blocks[0]!
    if (k && k.kind <= Roof.GableV) {
      const alongU = k.kind === Roof.GableU
      const f = 0.22 + 0.56 * chance(s.seed, 9)
      const u = alongU ? k.u0 + (k.u1 - k.u0) * f : (k.u0 + k.u1) / 2 + 0.7
      const v = alongU ? (k.v0 + k.v1) / 2 + 0.7 : k.v0 + (k.v1 - k.v0) * f
      chimney(m, u, v, 0.42, 0.32, roofAt(k, u, v) - 0.7, k.eave + (k.slope * Math.min(k.u1 - k.u0, k.v1 - k.v0)) / 2 + 0.75)
    }
  }
}

function chimney(m: Sheet, u: number, v: number, hu: number, hv: number, h0: number, h1: number): void {
  m.box(Mat.Plain, u - hu, v - hv, u + hu, v + hv, h0, h1, 15)
  m.box(Mat.Concrete, u - hu - 0.06, v - hv - 0.06, u + hu + 0.06, v + hv + 0.06, h1, h1 + 0.1, 31)
}

// -------------------------------------------------------------------------------------------- free outlines from parts

const TREAD = 0.28

/** Corners of one part in metres, with roof heights, and what lies beyond each edge. */
export interface Edge {
  part: number
  ring: number
  ua: number
  va: number
  ub: number
  vb: number
  len: number
  /** Roof of this part at both ends. */
  ha: number
  hb: number
  gA: number
  gB: number
  role: Role
  /** Roof of the part next door at both ends; -1 where the wall reaches the ground. */
  na: number
  nb: number
  lip: number
}

const edgeIds = new Map<number, number>()

export function edgesOf(s: Site): Edge[] {
  const { t, b } = s
  const p0 = t.firstPart[b]!
  const p1 = t.firstPart[b + 1]!
  const out: Edge[] = []
  const many = p1 - p0 > 1
  const ids = new Map<number, number>()
  const idOf = (k: number): number => {
    const key = ((t.u[k]! & 0xffff) << 16) | (t.v[k]! & 0xffff)
    let i = ids.get(key)
    if (i === undefined) ids.set(key, (i = ids.size))
    return i
  }
  edgeIds.clear()
  const h = heightsOf(t, p0, p1)
  const base = t.firstCorner[t.firstRing[p0]!]!
  if (many) {
    for (let p = p0; p < p1; p++) {
      for (let r = t.firstRing[p]!; r < t.firstRing[p + 1]!; r++) {
        const c0 = t.firstCorner[r]!
        const c1 = t.firstCorner[r + 1]!
        for (let c = c0; c < c1; c++) edgeIds.set(idOf(c) * 65536 + idOf(c + 1 < c1 ? c + 1 : c0), c)
      }
    }
  }
  for (let p = p0; p < p1; p++) {
    for (let r = t.firstRing[p]!; r < t.firstRing[p + 1]!; r++) {
      const c0 = t.firstCorner[r]!
      const c1 = t.firstCorner[r + 1]!
      for (let c = c0; c < c1; c++) {
        const d = c + 1 < c1 ? c + 1 : c0
        const ua = t.u[c]! * STEP, va = t.v[c]! * STEP, ub = t.u[d]! * STEP, vb = t.v[d]! * STEP
        const len = Math.hypot(ub - ua, vb - va)
        if (len < 0.04) continue
        const role = t.role[c]!
        let na = -1
        let nb = -1
        if (role === Role.Inner) {
          const q = many ? edgeIds.get(idOf(d) * 65536 + idOf(c)) : undefined
          if (q !== undefined) {
            nb = h[q - base]!
            na = h[after(t, q) - base]!
          }
        }
        out.push({ part: p, ring: r, ua, va, ub, vb, len, ha: h[c - base]!, hb: h[d - base]!, gA: t.gnd[c]! / 10, gB: t.gnd[d]! / 10, role, na, nb, lip: t.lip[p]! * STEP })
      }
    }
  }
  return out
}

/** The corner that follows another on its ring. */
function after(t: BuildingTile, c: number): number {
  let lo = 0
  let hi = t.firstCorner.length - 1
  while (hi - lo > 1) {
    const m = (lo + hi) >> 1
    if (t.firstCorner[m]! <= c) lo = m
    else hi = m
  }
  return c + 1 < t.firstCorner[lo + 1]! ? c + 1 : t.firstCorner[lo]!
}

/** Metres between two roofs at a corner below which they are meant to meet there. */
const WELD = 0.3

/**
 * Height of the roof at every corner of a building with a free outline. Slopes are stored in hundredths, so that the
 * planes of a dome or a hip miss each other by some centimetres where they meet: such corners get one height.
 */
export function heightsOf(t: BuildingTile, p0: number, p1: number): Float32Array {
  const base = t.firstCorner[t.firstRing[p0]!]!
  const h = new Float32Array(t.firstCorner[t.firstRing[p1]!]! - base)
  const tilted = new Uint8Array(h.length)
  let some = false
  for (let p = p0; p < p1; p++) {
    const tilt = t.pb[p] !== 0 || t.pc[p] !== 0 ? 1 : 0
    if (tilt) some = true
    for (let c = t.firstCorner[t.firstRing[p]!]!; c < t.firstCorner[t.firstRing[p + 1]!]!; c++) {
      h[c - base] = partHeight(t, p, t.u[c]! * STEP, t.v[c]! * STEP)
      tilted[c - base] = tilt
    }
  }
  if (!some || p1 - p0 < 2) return h
  const at = new Map<number, number[]>()
  for (let i = 0; i < h.length; i++) {
    const key = ((t.u[base + i]! & 0xffff) << 16) | (t.v[base + i]! & 0xffff)
    const list = at.get(key)
    if (list) list.push(i)
    else at.set(key, [i])
  }
  for (const list of at.values()) {
    if (list.length < 2) continue
    list.sort((a, b) => h[a]! - h[b]!)
    for (let i = 0; i < list.length; ) {
      let j = i + 1
      while (j < list.length && h[list[j]!]! - h[list[i]!]! < WELD) j++
      let sum = 0
      let level = NaN
      for (let k = i; k < j; k++) {
        sum += h[list[k]!]!
        if (!tilted[list[k]!]) level = h[list[k]!]!
      }
      const one = Number.isNaN(level) ? sum / (j - i) : level
      for (let k = i; k < j; k++) if (tilted[list[k]!]) h[list[k]!] = one
      i = j
    }
  }
  return h
}

export function partHeight(t: BuildingTile, p: number, u: number, v: number): number {
  const c = t.firstCorner[t.firstRing[p]!]!
  return t.pz[p]! * STEP + (t.pb[p]! / 100) * (u - t.u[c]! * STEP) + (t.pc[p]! / 100) * (v - t.v[c]! * STEP)
}

/** Which walls of a building with a free outline carry shops, doors and windows. */
export function wallPlan(s: Site, e: Edge): { cols: number; door: Door; at: number } {
  const r = chance(s.seed, 20 + Math.round(e.ua * 3 + e.va * 7))
  const street = e.role === Role.Front || e.role === Role.Street
  let door = Door.None
  if (e.role === Role.Front && e.len > 2.4) door = s.shop === Shop.Same || s.shop === Shop.Doors ? Door.House : s.shop === Shop.Old ? Door.Recessed : Door.Glass
  else if (!street && e.role !== Role.Party && e.len > 6 && r < 0.5) door = Door.Service
  return { cols: e.role === Role.Party ? 0 : columns(e.len, s.bay), door, at: 0.15 + 0.7 * r }
}

function free(m: Sheet, s: Site, level: number, far: boolean): void {
  const { t, b, look } = s
  const kind = t.kind[b]!
  const edges = edgesOf(s)
  const heights = heightsOf(t, t.firstPart[b]!, t.firstPart[b + 1]!)
  const base = t.firstCorner[t.firstRing[t.firstPart[b]!]!]!
  const canopy = kind === K_CANOPY
  const raise = (lip: number) => (level > 0 ? 0 : lip * 0.6)
  const deckLip = kind === K_PARKING ? 1.05 : 0
  const crowned = !far && level > 0 && (look.style & Style.Cornice) !== 0 && (s.oldTown || kind === K_EARLY)
  for (let p = t.firstPart[b]!; p < t.firstPart[b + 1]!; p++) {
    const r0 = t.firstRing[p]!
    const flat: number[] = []
    const holes: number[] = []
    for (let r = r0; r < t.firstRing[p + 1]!; r++) {
      if (r > r0) holes.push(flat.length / 2)
      for (let c = t.firstCorner[r]!; c < t.firstCorner[r + 1]!; c++) flat.push(t.u[c]! * STEP, t.v[c]! * STEP)
    }
    const sb = t.pb[p]! / 100
    const sc = t.pc[p]! / 100
    const l = Math.hypot(sb, sc, 1)
    const steep = Math.hypot(sb, sc) > 0.09
    const up = raise(Math.max(t.lip[p]! * STEP, deckLip))
    m.face(steep ? Mat.Pitched : Mat.Flat, -sb / l, -sc / l, 1 / l)
    const first = m.v
    // Earcut wants plain lists; its triangles run the way the outline does.
    const tris = earcut(flat, holes.length ? holes : undefined)
    // The corners come in the order of the outline.
    const from = t.firstCorner[r0]! - base
    let at = from
    m.fan(flat, tris, () => heights[at++]! + up, first)
    if (canopy) {
      const depth = 0.85
      m.face(Mat.Canopy, 0, 0, -1)
      at = from
      m.fan(flat, tris, () => heights[at++]! - depth, m.v, true)
    }
  }
  for (const e of edges) {
    if (e.role === Role.Hidden) continue
    const inner = e.role === Role.Inner
    const lip = Math.max(e.lip, inner ? 0 : deckLip)
    let foot = 0
    let ba = -0.6
    let bb = -0.6
    if (canopy) {
      m.upright(Mat.Accent, e.ua, e.va, e.ub, e.vb, Math.min(e.ha, e.hb) - 0.85, Math.max(e.ha, e.hb))
      if (inner) m.upright(Mat.Accent, e.ub, e.vb, e.ua, e.va, Math.min(e.ha, e.hb) - 0.85, Math.max(e.ha, e.hb))
      continue
    }
    if (inner) {
      if (e.na < -0.5) {
        // Nothing next door: a light well or a yard inside the block.
        foot = 0
      } else {
        // Two slopes may cross on the way: then each side closes the wedge where it is the higher one.
        if (Math.max(e.ha - e.na, e.hb - e.nb) < 0.06) continue
        ba = Math.min(e.na, e.ha) - 0.05
        bb = Math.min(e.nb, e.hb) - 0.05
        foot = Math.min(e.na, e.nb)
      }
    } else if (e.role === Role.Party) {
      foot = Math.min(e.gA, e.gB)
      ba = bb = Math.max(foot - 0.4, -0.6)
    }
    const drop = inner && e.na > -0.5 ? Math.min(e.ha - e.na, e.hb - e.nb) : 99
    const par = drop > 0.9 ? lip : 0
    const rim = level > 0 ? par : raise(par)
    const nu = (e.vb - e.va) / e.len
    const nv = -(e.ub - e.ua) / e.len
    const top = Math.min(e.ha, e.hb)
    const plan = wallPlan(s, e)
    const upper = inner && foot > 0.5
    const cols = upper && (drop < 2.5 || e.len < 2.5) ? 0 : plan.cols
    const role = (inner ? Role.Yard : e.role) | (upper || e.role === Role.Party ? WallBit.Upper : 0)
    const id = m.addWall(e.len, top, foot, inner ? foot : e.gA, inner ? foot : e.gB, cols, role, plan.at, upper ? Door.None : plan.door, par, s.seed + Math.round(e.ua * 10 + e.va * 7))
    m.face(Mat.Wall, nu, nv, 0, id)
    m.quad(nu, nv, 0, e.ua, e.va, ba, 0, e.ub, e.vb, bb, e.len, e.ub, e.vb, e.hb + rim, e.len, e.ua, e.va, e.ha + rim, 0)
    if (crowned && !inner && (e.role === Role.Front || e.role === Role.Street) && e.len > 2) cornice(m, e, nu, nv, par, kind === K_EARLY || top > 24 ? 0.6 : 0.36)
  }
  if (level > 0) parapets(m, edges, deckLip)
  if (canopy && level > 0) canopyPosts(m, edges)
}

/** A moulded band that throws a shadow along the top of a street front. */
function cornice(m: Sheet, e: Edge, nu: number, nv: number, par: number, out: number): void {
  const h1 = Math.min(e.ha, e.hb) + par + 0.02
  for (const [lo, hi, o] of [[0.62, 0.3, out * 0.45], [0.3, 0.02, out]] as const) {
    const a: [number, number] = [e.ua + nu * o, e.va + nv * o]
    const b: [number, number] = [e.ub + nu * o, e.vb + nv * o]
    m.upright(Mat.Trim, a[0], a[1], b[0], b[1], h1 - lo, h1 - hi)
    m.face(Mat.Trim, 0, 0, 1)
    m.quad(0, 0, 1, a[0], a[1], h1 - hi, 0, b[0], b[1], h1 - hi, 0, e.ub, e.vb, h1 - hi, 0, e.ua, e.va, h1 - hi, 0)
    m.face(Mat.Trim, 0, 0, -1, 0, 0.6)
    m.quad(0, 0, -1, a[0], a[1], h1 - lo, 0, b[0], b[1], h1 - lo, 0, e.ub, e.vb, h1 - lo, 0, e.ua, e.va, h1 - lo, 0)
    m.upright(Mat.Trim, e.ua, e.va, a[0], a[1], h1 - lo, h1 - hi)
    m.upright(Mat.Trim, b[0], b[1], e.ub, e.vb, h1 - lo, h1 - hi)
  }
}

/** Inside faces and tops of the walls that run above a roof. */
function parapets(m: Sheet, edges: Edge[], deckLip: number): void {
  const thick = 0.26
  for (let i = 0; i < edges.length; ) {
    let j = i
    while (j < edges.length && edges[j]!.ring === edges[i]!.ring) j++
    const n = j - i
    const wide = (e: Edge): number => {
      const lip = Math.max(e.lip, e.role === Role.Inner ? 0 : deckLip)
      if (lip < 0.1) return 0
      if (e.role === Role.Inner && e.na > -0.5 && Math.min(e.ha - e.na, e.hb - e.nb) <= 0.9) return 0
      return lip
    }
    if (n >= 3) {
      // Corner of the inner line: where the offset lines of both edges meet.
      const at = (k: number): [number, number] => {
        const e = edges[i + (k % n)]!
        const f = edges[i + ((k + n - 1) % n)]!
        const oe = wide(e) ? thick : 0
        const of = wide(f) ? thick : 0
        const eu = -(e.vb - e.va) / e.len, ev = (e.ub - e.ua) / e.len
        const fu = -(f.vb - f.va) / f.len, fv = (f.ub - f.ua) / f.len
        const det = eu * fv - ev * fu
        if (Math.abs(det) < 0.2) return [e.ua + eu * Math.max(oe, of), e.va + ev * Math.max(oe, of)]
        return [e.ua + (oe * fv - of * ev) / det, e.va + (of * eu - oe * fu) / det]
      }
      for (let k = 0; k < n; k++) {
        const e = edges[i + k]!
        const lip = wide(e)
        if (!lip || e.len < 0.3) continue
        const [pu, pv] = at(k)
        const [qu, qv] = at(k + 1)
        const nu = -(e.vb - e.va) / e.len
        const nv = (e.ub - e.ua) / e.len
        m.face(Mat.Plain, nu, nv, 0, 0, 0.85)
        m.quad(nu, nv, 0, pu, pv, e.ha - 0.02, 0, qu, qv, e.hb - 0.02, e.len, qu, qv, e.hb + lip, e.len, pu, pv, e.ha + lip, 0)
        m.face(Mat.Coping, 0, 0, 1)
        m.quad(0, 0, 1, e.ua, e.va, e.ha + lip, 0, e.ub, e.vb, e.hb + lip, 0, qu, qv, e.hb + lip, 0, pu, pv, e.ha + lip, 0)
      }
    }
    i = j
  }
}

function canopyPosts(m: Sheet, edges: Edge[]): void {
  let u0 = 1e9, v0 = 1e9, u1 = -1e9, v1 = -1e9, h = 0
  for (const e of edges) {
    u0 = Math.min(u0, e.ua)
    u1 = Math.max(u1, e.ua)
    v0 = Math.min(v0, e.va)
    v1 = Math.max(v1, e.va)
    h = Math.max(h, Math.min(e.ha, e.hb))
  }
  const nu = Math.max(2, Math.round((u1 - u0) / 9))
  const nv = v1 - v0 > 9 ? 2 : 1
  for (let i = 0; i < nu; i++) {
    for (let j = 0; j < nv; j++) {
      const u = u0 + ((i + 0.5) / nu) * (u1 - u0)
      const v = nv === 1 ? (v0 + v1) / 2 : v0 + (0.25 + 0.5 * j) * (v1 - v0)
      m.box(Mat.Machine, u - 0.2, v - 0.2, u + 0.2, v + 0.2, -0.4, h - 0.8, 15)
    }
  }
}

// ------------------------------------------------------------------------------------------------- tanks, things on roofs

function tank(m: Sheet, s: Site): void {
  const { t, b } = s
  const k = t.firstBlock[b]!
  const R = t.hu[k]! * STEP
  const H = t.eave[k]! * STEP
  const dome = (t.slope[k]! / 150) * R
  const n = Math.max(12, Math.min(36, Math.round(10 + R * 1.4)))
  round(m, 0, 0, R, -0.6, H, dome, n, Mat.Machine, Mat.Machine)
}

/** A drum with an optional domed top. */
function round(m: Sheet, u: number, v: number, R: number, h0: number, h1: number, dome: number, n: number, side: Mat, top: Mat): void {
  const steps = dome > 0.4 ? 3 : 1
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2
    const b = ((i + 1) / n) * Math.PI * 2
    const c = (a + b) / 2
    const ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b)
    m.face(side, Math.cos(c), Math.sin(c), 0)
    m.quad(Math.cos(c), Math.sin(c), 0, u + ca * R, v + sa * R, h0, 0, u + cb * R, v + sb * R, h0, 1, u + cb * R, v + sb * R, h1, 1, u + ca * R, v + sa * R, h1, 0)
    for (let j = 0; j < steps; j++) {
      const r0 = R * Math.cos((j / steps) * (Math.PI / 2))
      const r1 = j + 1 === steps ? 0 : R * Math.cos(((j + 1) / steps) * (Math.PI / 2))
      const z0 = h1 + dome * Math.sin((j / steps) * (Math.PI / 2))
      const z1 = h1 + dome * Math.sin(((j + 1) / steps) * (Math.PI / 2))
      const l = Math.hypot(z1 - z0, r0 - r1) || 1
      const nh = (r0 - r1) / l
      const nr = (z1 - z0) / l
      m.face(top, Math.cos(c) * nr, Math.sin(c) * nr, nh)
      if (r1 < 1e-6) m.tri(Math.cos(c) * nr, Math.sin(c) * nr, nh, u + ca * r0, v + sa * r0, z0, 0, u + cb * r0, v + sb * r0, z0, 0, u, v, z1, 0)
      else m.quad(Math.cos(c) * nr, Math.sin(c) * nr, nh, u + ca * r0, v + sa * r0, z0, 0, u + cb * r0, v + sb * r0, z0, 0, u + cb * r1, v + sb * r1, z1, 0, u + ca * r1, v + sa * r1, z1, 0)
    }
  }
}

/** A tower with a pointed roof. */
function spire(m: Sheet, u: number, v: number, hu: number, hv: number, h0: number, h: number): void {
  const body = h0 + h * 0.36
  m.box(Mat.Plain, u - hu, v - hv, u + hu, v + hv, h0 - 0.3, body, 15)
  const o = 0.15
  const c: [number, number][] = [[u - hu - o, v - hv - o], [u + hu + o, v - hv - o], [u + hu + o, v + hv + o], [u - hu - o, v + hv + o]]
  for (let i = 0; i < 4; i++) {
    const [a, b] = [c[i]!, c[(i + 1) % 4]!]
    const l = Math.hypot(b[0] - a[0], b[1] - a[1])
    const nu = (b[1] - a[1]) / l
    const nv = -(b[0] - a[0]) / l
    const run = Math.abs(nu) > 0.5 ? hu + o : hv + o
    const rise = h0 + h - body
    const q = Math.hypot(run, rise)
    m.face(Mat.Pitched, (nu * rise) / q, (nv * rise) / q, run / q)
    m.tri((nu * rise) / q, (nv * rise) / q, run / q, a[0], a[1], body, 0, b[0], b[1], body, 0, u, v, h0 + h, 0)
  }
  m.level(Mat.Trim, u - hu - o, v - hv - o, u + hu + o, v + hv + o, body, false, 0.7)
}

function onRoof(m: Sheet, s: Site, level: number): void {
  const { t, b } = s
  for (let q = t.firstUnit[b]!; q < t.firstUnit[b + 1]!; q++) {
    const u = t.qu[q]! * STEP, v = t.qv[q]! * STEP, hu = t.qhu[q]! / 10, hv = t.qhv[q]! / 10, h = t.qh[q]! / 10
    const z = t.qz[q]! * STEP
    if (level === 0 && (h < 1.8 || Math.max(hu, hv) < 1.4)) continue
    const kind = t.qKind[q]!
    if (kind === UnitKind.Drum) round(m, u, v, Math.max(hu, hv), z, z + h, 0, level ? 12 : 8, Mat.Machine, Mat.Machine)
    else if (kind === UnitKind.Spire) spire(m, u, v, hu, hv, z, h)
    else if (kind === UnitKind.Chimney && level > 0) chimney(m, u, v, Math.max(hu, 0.22), Math.max(hv, 0.22), z - 0.6, z + h)
    else if (kind === UnitKind.Penthouse) {
      const id = m.addWall(4, z + h, z, z, z, 0, Role.Yard | WallBit.Upper, 0, Door.None, 0, s.seed)
      for (const [a, c, d, e] of [[u + hu, v - hv, u + hu, v + hv], [u + hu, v + hv, u - hu, v + hv], [u - hu, v + hv, u - hu, v - hv], [u - hu, v - hv, u + hu, v - hv]] as const) m.upright(Mat.Wall, a, c, d, e, z, z + h, id)
      m.level(Mat.Flat, u - hu, v - hv, u + hu, v + hv, z + h)
    } else if (kind === UnitKind.Mast) {
      const r = level ? 0.09 : 0.16
      m.box(Mat.Machine, u - r, v - r, u + r, v + r, z, z + h, 31)
    } else m.box(Mat.Machine, u - hu, v - hv, u + hu, v + hv, z, z + h, 31)
  }
}

// ----------------------------------------------------------------------------------------------------------- the tables

const rgb = (p: Uint8Array, i: number): number => p[i * 3]! | (p[i * 3 + 1]! << 8) | (p[i * 3 + 2]! << 16)

const FRAMES: Partial<Record<Win, number>> = {
  [Win.Steel]: 0x3a4240, [Win.Ribbon]: 0x5c5e60, [Win.Curtain]: 0x2c2e30, [Win.Fixed]: 0x34383a, [Win.Slider]: 0x8c8c88, [Win.Stained]: 0x3a3632, [Win.Loft]: 0x4a4a44, [Win.Casement]: 0x3c3632,
} // prettier-ignore
const GLASS: Partial<Record<Win, number>> = { [Win.Ribbon]: 0x3c3a34, [Win.Curtain]: 0x4a4a40, [Win.Stained]: 0x302a3c }

/** What the shaders need to know about a building, packed into twelve numbers. */
export function recordOf(s: Site, extra: number, far: boolean, tallest: number, out: Uint32Array, centre = 0): void {
  const { t, b, look } = s
  const o = b * BUILDING_WORDS
  const P = t.palette
  let gH = s.groundH
  let H = tallest - s.floor0
  if (gH > 0 && H < gH + 2.2) gH = Math.min(gH, Math.max(H - 0.4, 2.6))
  // Storeys fill the height of the main walls exactly.
  const band = s.house ? 0 : 0.55
  H -= band
  const rest = Math.max(H - gH, 0)
  const n = Math.max(gH > 0 ? 0 : 1, Math.round(rest / s.floorH))
  let fh = n > 0 ? rest / n : s.floorH
  if (fh > s.floorH * 1.4 || fh < s.floorH * 0.75) fh = s.floorH
  const window = extra >= 0 && t.xWindow[extra]! < 255 ? t.xWindow[extra]! : look.window
  const w = extra >= 0 && t.xW[extra]! ? t.xW[extra]! : Math.round(look.win[0] * 255)
  const h = extra >= 0 && t.xH[extra]! ? t.xH[extra]! : Math.round(look.win[1] * 255)
  const base = Math.round((t.base[b]! * STEP) / HEIGHT_SCALE)
  const kind = t.kind[b]!
  // A few old fronts have corners laid in stone.
  const quoins = (kind === K_MAIN || kind === K_EARLY || kind === K_VILLA) && (t.mats[b]! & 15) !== 2 && chance(s.seed, 90) < 0.08
  const style = look.style | (extra >= 0 && t.xNight[extra]! ? Style.Flood : 0) | (quoins ? Style.Quoins : 0)
  const trim = rgb(P, t.trim[b]!)
  const frame = extra >= 0 && t.xBay[extra]! ? rgb(P, t.xFrame[extra]!) : (FRAMES[window as Win] ?? trim)
  const glass = extra >= 0 ? rgb(P, t.xGlass[extra]!) : window === Win.Curtain ? rgb(P, t.wall[b]!) : (GLASS[window as Win] ?? 0x2c2a26)
  const mirror = window === Win.Curtain ? 0.75 : window === Win.Ribbon ? 0.25 : 0
  const q = (v: number, k: number, m = 255) => Math.max(0, Math.min(m, Math.round(v * k)))
  out[o] = (base | (q(s.floor0, 50, 65535) << 16)) >>> 0
  out[o + 1] = (rgb(P, t.wall[b]!) | ((t.mats[b]! & 15) << 24)) >>> 0
  out[o + 2] = (trim | ((t.mats[b]! >> 4) << 24)) >>> 0
  out[o + 3] = (t.roofR[b]! | (t.roofG[b]! << 8) | (t.roofB[b]! << 16) | (t.use[b]! << 24)) >>> 0
  out[o + 4] = (q(fh, 1000, 65535) | (q(gH, 20) << 16) | ((s.seed & 255) << 24)) >>> 0
  out[o + 5] = (w | (h << 8) | (q(look.lift + 2.5, 50) << 16) | (q(s.bay, 20) << 24)) >>> 0
  out[o + 6] = (rgb(P, t.accent[b]!) | ((window | (s.shop << 4)) << 24)) >>> 0
  out[o + 7] = (frame | (style << 24)) >>> 0
  out[o + 8] = (glass | (q(mirror, 255) << 24)) >>> 0
  out[o + 9] = (t.cell[b]! | ((far ? 1 : 0) << 8) | (q(look.sparse, 255) << 16) | (kind << 24)) >>> 0
  out[o + 10] = (t.year[b]! | (t.form[b]! << 8) | (q(tallest, 50, 65535) << 16)) >>> 0
  out[o + 11] = centre >>> 0
}

/** Height that the storeys are fitted to: the roof of the largest high part, or the eaves of a house. */
export function mainHeight(s: Site): number {
  const { t, b } = s
  if ((t.form[b]! & 3) !== Form.Parts) {
    let best = -1, h = 3
    for (let k = t.firstBlock[b]!; k < t.firstBlock[b + 1]!; k++) {
      if (t.bForm[k]! >> 5 !== BlockRole.Body) continue
      const a = t.hu[k]! * t.hv[k]!
      if (a > best) {
        best = a
        const kind = t.bForm[k]! & 7
        h = t.eave[k]! * STEP + (kind === Roof.Flat ? 0 : (t.slope[k]! / 150) * Math.min(s.look.eaves, Math.min(t.hu[k]!, t.hv[k]!) * STEP * 0.32))
      }
    }
    return h
  }
  let best = 0
  let h = 3
  for (let p = t.firstPart[b]!; p < t.firstPart[b + 1]!; p++) {
    const c0 = t.firstCorner[t.firstRing[p]!]!
    const c1 = t.firstCorner[t.firstRing[p]! + 1]!
    let a = 0
    let low = 1e9
    for (let c = c0; c < c1; c++) {
      const d = c + 1 < c1 ? c + 1 : c0
      a += t.u[c]! * t.v[d]! - t.u[d]! * t.v[c]!
      low = Math.min(low, partHeight(t, p, t.u[c]! * STEP, t.v[c]! * STEP))
    }
    // Tall parts count for more than wide ones: the facade people see is theirs.
    const w = Math.sqrt((Math.abs(a) * STEP * STEP) / 2) * low
    if (w > best) {
      best = w
      h = low
    }
  }
  return h
}

/** Bounds of the vertices from v0 to v1 behind the first index they belong to. */
function run(m: Sheet, unit: number, i: number, v0: number, v1: number): number[] {
  const p = m.position
  const lo = [65535, 65535, 65535]
  const hi = [0, 0, 0]
  for (let k = v0 * 4; k < v1 * 4; k += 4) {
    for (let a = 0; a < 3; a++) {
      const v = p[k + a]!
      if (v < lo[a]!) lo[a] = v
      if (v > hi[a]!) hi[a] = v
    }
  }
  const metres = (v: number[]): number[] => [v[0]! * unit, v[1]! * HEIGHT_SCALE + HEIGHT_OFFSET, v[2]! * unit]
  return [i, ...metres(lo), ...metres(hi)]
}

export function meshBuildings(t: BuildingTile, o: MeshOptions): BuildingMesh {
  const m = new Sheet(o.unit)
  const runs: number[] = []
  let square = -1
  let from = [0, 0]
  const records = new Uint32Array(Math.ceil(Math.max(t.count, 1) / (TABLE_WIDTH / 3)) * TABLE_WIDTH * 4)
  const extras = new Int32Array(t.count).fill(-1)
  t.xAt.forEach((b, i) => (extras[b] = i))
  m.addWall(1, 3, 0, 0, 0, 0, Role.Yard, 0, Door.None, 0, 0) // wall 0: whatever is not a wall
  for (let b = 0; b < t.count; b++) {
    const s = siteOf(t, b, extras[b]!)
    const at = o.far ? 0 : Math.floor((t.cx[b]! * o.unit - o.edge) / SQUARE) * 64 + Math.floor((t.cy[b]! * o.unit - o.edge) / SQUARE)
    if (at !== square) {
      if (m.i > from[0]!) runs.push(...run(m, o.unit, from[0]!, from[1]!, m.v))
      from = [m.i, m.v]
      square = at
    }
    m.begin(b, t.cx[b]! * o.unit, t.cy[b]! * o.unit, (t.angle[b]! / 65535) * (Math.PI / 2), t.base[b]! * STEP + HEIGHT_OFFSET)
    const form = t.form[b]! & 3
    if (form === Form.Blocks) house(m, s, o.level)
    else if (form === Form.Parts) free(m, s, o.level, o.far)
    else tank(m, s)
    onRoof(m, s, o.level)
    recordOf(s, extras[b]!, o.far, mainHeight(s), records, t.cx[b]! | (t.cy[b]! << 16))
  }
  if (m.i > from[0]!) runs.push(...run(m, o.unit, from[0]!, from[1]!, m.v))
  return { ...finish(m, records, o.unit, t.count), runs: new Float32Array(runs) }
}

export function finish(m: Sheet, records: Uint32Array, unit: number, count: number): BuildingMesh {
  const rows = Math.ceil(m.w / TABLE_WIDTH)
  const walls = new Uint32Array(rows * TABLE_WIDTH * WALL_WORDS)
  walls.set(m.walls.subarray(0, m.w * WALL_WORDS))
  spare = m
  return {
    position: m.position.slice(0, m.v * 4),
    wall: m.wall.slice(0, m.v * 2),
    info: m.info.slice(0, m.v * 4),
    index: m.v < 65536 ? new Uint16Array(m.index.subarray(0, m.i)) : m.index.slice(0, m.i),
    walls,
    records,
    min: [m.minX * unit, m.minY * HEIGHT_SCALE + HEIGHT_OFFSET, m.minZ * unit],
    max: [m.maxX * unit, m.maxY * HEIGHT_SCALE + HEIGHT_OFFSET, m.maxZ * unit],
    runs: new Float32Array(0),
    count,
  }
}

export { K_CHURCH, K_LOFT, K_MAIN, K_BUNGALOW, K_CANOPY, K_COTTAGE, K_FOUR, K_HARBOR, K_RANCH, K_SHED, K_SHOTGUN, K_SUBURB, K_TUDOR, K_VILLA, TREAD, chimney }
