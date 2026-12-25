/**
 * The close-up set: what a person on the sidewalk sees standing out from the walls. Porch posts and railings, steps,
 * gutters, awnings, fire escapes, balconies and condensers, made for one 320 m block of the city at a time.
 * Where the porch, the door and the columns of windows are comes from the same functions as the walls themselves.
 */
import { BlockRole, Form, HEIGHT_OFFSET, Role, Roof, STEP, type BuildingTile } from './buildings.decode'
import { kindIndex, Shop } from './buildings.looks'
import {
  BUILDING_WORDS, blocksOf, chance, clear, columns, Door, drawnIn, edgesOf, entrance, finish, gallery, K_BUNGALOW, K_FOUR, K_HARBOR, K_LOFT, K_MAIN, K_RANCH, K_SHED, K_SHOTGUN, K_VILLA,
  mainHeight, Mat, onSide, openPart, OUT_U, OUT_V, recordOf, Sheet, sideLength, siteOf, stretches, TABLE_WIDTH, wallPlan, type Block, type BuildingMesh, type Edge, type Recess, type Site, type Stretch,
} from './buildings.mesh' // prettier-ignore

export interface DetailOptions {
  /** Metres per position step in the tile file. */
  unit: number
  /** Corner of the block inside the tile's grid, its size and the margin round it, metres. */
  e: number
  n: number
  size: number
  margin: number
}

const K_GARDEN = kindIndex('garden_flats')
const K_NEW = kindIndex('new_flats')
const K_TOWER = kindIndex('tower_flats')
const K_TRAILER = kindIndex('trailer')

type Flank = { u: number; v: number; du: number; dv: number; nu: number; nv: number }

/** A wall seen as a line with a direction and an outside, `at` metres from its left end. */
const place = (f: Flank, t: number, out: number): [number, number] => [f.u + f.du * t + f.nu * out, f.v + f.dv * t + f.nv * out]

/** A box in front of a wall: from a to b along it, from p to q away from it. */
function slab(m: Sheet, mat: Mat, f: Flank, a: number, b: number, p: number, q: number, h0: number, h1: number, faces = 63, top: Mat = mat): void {
  const [u0, v0] = place(f, a, p)
  const [u1, v1] = place(f, b, p)
  const [u2, v2] = place(f, b, q)
  const [u3, v3] = place(f, a, q)
  if (faces & 1) m.upright(mat, u3, v3, u2, v2, h0, h1) // front
  if (faces & 2) m.upright(mat, u2, v2, u1, v1, h0, h1) // right end
  if (faces & 4) m.upright(mat, u0, v0, u3, v3, h0, h1) // left end
  if (faces & 8) m.upright(mat, u1, v1, u0, v0, h0, h1) // back
  if (faces & 16) {
    m.face(top, 0, 0, 1)
    m.quad(0, 0, 1, u0, v0, h1, 0, u1, v1, h1, 0, u2, v2, h1, 0, u3, v3, h1, 0)
  }
  if (faces & 32) {
    m.face(mat, 0, 0, -1, 0, 0.6)
    m.quad(0, 0, -1, u0, v0, h0, 0, u1, v1, h0, 0, u2, v2, h0, 0, u3, v3, h0, 0)
  }
}

/** A see-through railing between two points, seen from both sides. */
function rail(m: Sheet, u0: number, v0: number, u1: number, v1: number, h: number, height = 0.9, mat: Mat = Mat.Rail): void {
  const slats = mat === Mat.Rail ? Mat.Rail : Mat.Bars
  m.upright(slats, u0, v0, u1, v1, h + 0.08, h + height)
  m.upright(slats, u1, v1, u0, v0, h + 0.08, h + height)
  const l = Math.hypot(u1 - u0, v1 - v0) || 1
  const nu = ((v1 - v0) / l) * 0.03
  const nv = (-(u1 - u0) / l) * 0.03
  const top = mat === Mat.Rail ? Mat.Trim : Mat.Iron
  m.upright(top, u0 + nu, v0 + nv, u1 + nu, v1 + nv, h + height - 0.03, h + height + 0.03)
  m.upright(top, u1 - nu, v1 - nv, u0 - nu, v0 - nv, h + height - 0.03, h + height + 0.03)
  m.face(top, 0, 0, 1)
  m.quad(0, 0, 1, u0 + nu, v0 + nv, h + height + 0.03, 0, u1 + nu, v1 + nv, h + height + 0.03, 0, u1 - nu, v1 - nv, h + height + 0.03, 0, u0 - nu, v0 - nv, h + height + 0.03, 0)
}

function post(m: Sheet, s: Site, u: number, v: number, h0: number, h1: number): void {
  const kind = s.t.kind[s.b]!
  if (h1 - h0 < 1.2) return
  if (kind === K_BUNGALOW) {
    // Brick pier with a short, stout wooden column.
    m.box(Mat.Plain, u - 0.27, v - 0.27, u + 0.27, v + 0.27, h0 - 0.5, h0 + 1.0, 15)
    m.box(Mat.Concrete, u - 0.32, v - 0.32, u + 0.32, v + 0.32, h0 + 1.0, h0 + 1.08, 31)
    m.box(Mat.Trim, u - 0.16, v - 0.16, u + 0.16, v + 0.16, h0 + 1.08, h1, 15)
    return
  }
  const r = kind === K_FOUR || kind === K_VILLA ? 0.17 : kind === K_RANCH || kind === K_SHOTGUN ? 0.06 : 0.09
  m.box(Mat.Trim, u - r, v - r, u + r, v + r, h0, h1, 15)
  if (r > 0.12) {
    m.box(Mat.Trim, u - r - 0.05, v - r - 0.05, u + r + 0.05, v + r + 0.05, h0, h0 + 0.18, 31)
    m.box(Mat.Trim, u - r - 0.05, v - r - 0.05, u + r + 0.05, v + r + 0.05, h1 - 0.14, h1, 47)
  }
}

/** Steps from a floor down to the ground in front of a wall. */
function steps(m: Sheet, f: Flank, at: number, width: number, from: number, floor: number, ground: number, rails: Mat | 0): void {
  const rise = floor - ground
  if (rise < 0.1) return
  const n = Math.min(24, Math.max(1, Math.round(rise / 0.17)))
  const h = rise / n
  for (let i = 0; i < n; i++) slab(m, Mat.Concrete, f, at - width / 2, at + width / 2, from + i * 0.29 - 0.02, from + (i + 1) * 0.29, ground - 0.3, floor - (i + 1) * h + h * 0.98, 23)
  if (rails && rise > 0.55) {
    for (const side of [-1, 1]) {
      const [a, b] = place(f, at + (side * width) / 2, from)
      const [c, d] = place(f, at + (side * width) / 2, from + n * 0.29)
      handrail(m, a, b, floor, c, d, ground, rails === Mat.Rail ? Mat.Trim : Mat.Iron)
    }
  }
}

/** A sloping rail with an upright at each end. */
function handrail(m: Sheet, u0: number, v0: number, h0: number, u1: number, v1: number, h1: number, mat: Mat): void {
  const l = Math.hypot(u1 - u0, v1 - v0) || 1
  const nu = (v1 - v0) / l
  const nv = -(u1 - u0) / l
  for (const w of [-1, 1]) {
    m.face(mat, nu * w, nv * w, 0)
    m.quad(nu * w, nv * w, 0, u0 + nu * 0.02 * w, v0 + nv * 0.02 * w, h0 + 0.82, 0, u1 + nu * 0.02 * w, v1 + nv * 0.02 * w, h1 + 0.82, 0, u1 + nu * 0.02 * w, v1 + nv * 0.02 * w, h1 + 0.89, 0, u0 + nu * 0.02 * w, v0 + nv * 0.02 * w, h0 + 0.89, 0)
  }
  m.box(mat, u0 - 0.02, v0 - 0.02, u0 + 0.02, v0 + 0.02, h0, h0 + 0.88, 15)
  m.box(mat, u1 - 0.02, v1 - 0.02, u1 + 0.02, v1 + 0.02, h1 - 0.1, h1 + 0.88, 15)
}

const flankOf = (w: readonly number[], side: number): Flank => {
  const [u, v] = onSide(w, side, 0)
  const [a, b] = onSide(w, side, 1)
  return { u, v, du: a - u, dv: b - v, nu: OUT_U[side]!, nv: OUT_V[side]! }
}

function houseDetail(m: Sheet, s: Site): void {
  const kind = s.t.kind[s.b]!
  if (kind === K_SHED || !s.house) return
  const blocks = blocksOf(s)
  const walls = stretches(blocks)
  const door = entrance(s, blocks, walls)
  const w = walls[door.wall]
  const floor = s.floor0
  if (w) {
    const k = blocks[w.block]!
    const f = flankOf(k.w, w.side)
    const at = w.a + w.len * door.at
    const [gu, gv] = place(f, at, 2)
    const ground = s.ground(gu, gv)
    const own = door.porch >= 0 ? blocks[door.porch]! : null
    const fancy = kind === K_HARBOR || kind === K_VILLA || kind === K_SHOTGUN || floor - ground > 0.62
    if (own) {
      const o = openPart(own, blocks)!
      porchPosts(m, s, drawnIn(o, 0.35), w.side, floor, own.eave - 0.33, fancy, at, f)
      const deep = [o.r[2] - k.w[2], o.r[3] - k.w[3], k.w[0] - o.r[0], k.w[1] - o.r[1]][w.side]!
      steps(m, f, at, kind === K_VILLA ? 2.6 : 1.5, Math.max(deep - 0.22, 0.4), floor - 0.04, ground, fancy ? Mat.Rail : 0)
    } else if (door.recess) {
      const r = door.recess
      recessPosts(m, s, f, r, floor, k, fancy, at)
      steps(m, f, at, r.full ? 1.4 : Math.min(r.b - r.a, 1.5), 0, floor - 0.04, ground, fancy ? Mat.Rail : 0)
    } else {
      // A plain stoop, some with a little roof over the door.
      slab(m, Mat.Concrete, f, at - 0.85, at + 0.85, 0, 1.15, ground - 0.4, floor - 0.04, 23)
      steps(m, f, at, 1.7, 1.13, floor - 0.04, ground, floor - ground > 0.6 ? Mat.Iron : 0)
      if (kind !== K_TRAILER && chance(s.seed, 41) < 0.3) {
        slab(m, Mat.Accent, f, at - 0.8, at + 0.8, 0, 0.95, floor + 2.32, floor + 2.4, 55)
      }
    }
  }
  // Porches at the side and at the back, and carports.
  blocks.forEach((p, i) => {
    if (p.role === BlockRole.Body || (w && i === door.porch)) return
    const o = openPart(p, blocks)
    if (!o) return
    const r = drawnIn(o, 0.35)
    // Posts stand along the side away from the house; with nothing behind it, on both long sides.
    const long = sideLength(r, 0) > sideLength(r, 1) ? 0 : 1
    const held = [0, 1, 2, 3].filter((q) => o.free[q] && !o.free[(q + 2) % 4]).sort((a, b) => sideLength(r, b) - sideLength(r, a))[0]
    const [cu, cv] = [(r[0] + r[2]) / 2, (r[1] + r[3]) / 2]
    const ground = s.ground(cu, cv)
    const deck = p.role === BlockRole.Porch
    for (const side of held === undefined ? [long, long + 2] : [held]) {
      porchPosts(m, s, r, side, deck ? floor : ground - 0.4, p.eave - 0.33, deck && floor - ground > 0.62, NaN, flankOf(r, side))
    }
  })
  // Gutters and downspouts came with the wars; older eaves were open.
  if (kind !== K_SHOTGUN && kind !== K_TRAILER) {
    for (const k of blocks) {
      if (k.role !== BlockRole.Body || k.kind > Roof.GableV) continue
      for (let side = 0; side < 4; side++) {
        const eaves = k.kind === Roof.GableU ? side & 1 : !(side & 1)
        if (!eaves || k.back[side]! < 0.04) continue
        const f = flankOf([k.u0, k.v0, k.u1, k.v1], side)
        const len = sideLength([k.u0, k.v0, k.u1, k.v1], side)
        for (const [a, b] of clear(k, side, len)) slab(m, Mat.Trim, f, a, b, 0.005, 0.115, k.eave - 0.15, k.eave - 0.03, 39)
        const at = spoutAt(s, k, side, blocks, walls, door.recess)
        if (at < 0) continue
        const [a, b] = onSide(k.w, side, at, 0.05)
        m.box(Mat.Trim, a - 0.045, b - 0.045, a + 0.045, b + 0.045, s.ground(a, b) + 0.1, k.eave - 0.1, 15)
      }
    }
  }
  // Brackets under the wide gables of bungalows.
  if (kind === K_BUNGALOW) {
    for (const k of blocks) {
      if (k.role !== BlockRole.Body || k.kind > Roof.GableV || k.slope < 0.2) continue
      for (let side = 0; side < 4; side++) {
        const gable = k.kind === Roof.GableU ? !(side & 1) && !(k.hips & (side ? 1 : 2)) : side & 1 && !(k.hips & (side === 1 ? 2 : 1))
        if (!gable || k.back[side]! < 0.2 || (k.hips && (side & 1 ? k.v1 - k.v0 : k.u1 - k.u0) < (side & 1 ? k.u1 - k.u0 : k.v1 - k.v0) / 2)) continue
        const f = flankOf(k.w, side)
        const len = sideLength(k.w, side)
        const half = len / 2
        for (const p of [0.04, 0.5, 0.96]) {
          const t = len * p
          const top = k.eave + k.slope * (half - Math.abs(t - half) + Math.min(k.back[(side + 1) % 4]!, 1)) - 0.2
          slab(m, Mat.Trim, f, t - 0.05, t + 0.05, 0, k.back[side]! - 0.05, top - 0.1, top, 39)
          slab(m, Mat.Trim, f, t - 0.05, t + 0.05, 0, 0.09, top - 0.55, top - 0.1, 39)
        }
      }
    }
  }
  // The condenser of the air conditioner stands beside or behind the house.
  const rear = walls.filter((q) => q.side !== s.front && q.foot < 0.3 && q.len > 3.5)
  const c = rear[Math.floor(chance(s.seed, 60) * rear.length)]
  if (c && chance(s.seed, 61) < 0.85) {
    const f = flankOf(blocks[c.block]!.w, c.side)
    const t = c.a + 0.8 + chance(s.seed, 62) * (c.len - 2)
    const [u, v] = place(f, t, 1)
    const g = s.ground(u, v)
    slab(m, Mat.Machine, f, t - 0.38, t + 0.38, 0.45, 1.2, g - 0.1, g + 0.82, 31, Mat.Grate)
  }
}

/** Where the downspout of an eaves side comes down: at a corner of the house, not in the middle of a wall or on a porch. */
function spoutAt(s: Site, k: Block, side: number, blocks: Block[], walls: Stretch[], recess: Recess | null): number {
  const len = sideLength(k.w, side)
  const first = chance(s.seed, 50 + side) < 0.5
  for (const start of [first, !first]) {
    const at = start ? 0.12 : len - 0.12
    if (!walls.some((w) => blocks[w.block] === k && w.side === side && w.foot < 0.3 && at > w.a && at < w.b)) continue
    // A porch across the whole front leaves no wall at the corners next to it.
    if (recess?.full && blocks[recess.block] === k && (start ? (side + 3) % 4 : (side + 1) % 4) === s.front) continue
    const near = [onSide(k.w, side, at, 0.15), onSide(k.w, side, start ? -0.4 : len + 0.4, 0.2), onSide(k.w, side, start ? -0.4 : len + 0.4, -0.2)]
    if (!blocks.some((j) => j !== k && near.some(([u, v]) => u > j.u0 && u < j.u1 && v > j.v0 && v < j.v1))) return at
  }
  return -1
}

function porchPosts(m: Sheet, s: Site, r: [number, number, number, number], side: number, floor: number, top: number, rails: boolean, at: number, wall: Flank): void {
  const f = flankOf(r, side)
  const len = sideLength(r, side)
  const n = Math.max(1, Math.ceil(len / 3.3))
  const [du, dv] = place(wall, at, 0)
  const opening = (du - f.u) * f.du + (dv - f.v) * f.dv
  const deep = side & 1 ? r[3] - r[1] : r[2] - r[0]
  const up = gallery(s, top + 0.3)
  for (let i = 0; i <= n; i++) {
    const t = (len * i) / n
    if (Math.abs(t - opening) < 0.7 && i > 0 && i < n) continue
    const [u, v] = place(f, t, 0)
    post(m, s, u, v, floor, top)
    if (i === n) continue
    const b = (len * (i + 1)) / n
    if (up) {
      const [a0, a1] = place(f, t, 0)
      const [b0, b1] = place(f, b, 0)
      rail(m, a0, a1, b0, b1, up)
    }
    if (!rails) continue
    // Leave a gap where the steps come up.
    for (const [p, q] of opening > t && opening < b ? [[t, opening - 0.8], [opening + 0.8, b]] as const : [[t, b]] as const) {
      if (q - p < 0.3) continue
      const [a0, a1] = place(f, p, 0)
      const [b0, b1] = place(f, q, 0)
      rail(m, a0, a1, b0, b1, floor)
    }
  }
  for (const h of [rails ? floor : 0, up]) {
    if (h <= 0) continue
    for (const t of [0, len]) {
      const [a0, a1] = place(f, t, 0)
      const [b0, b1] = place(f, t, -deep)
      rail(m, a0, a1, b0, b1, h)
    }
  }
}

function recessPosts(m: Sheet, s: Site, f: Flank, r: Recess, floor: number, k: Block, rails: boolean, at: number): void {
  const top = k.eave - 0.2
  const a = r.a + 0.25
  const b = r.b - 0.25
  const n = Math.max(1, Math.ceil((b - a) / 3.4))
  const up = gallery(s, top + 0.2)
  if (up) {
    const [u0, v0] = place(f, r.full ? a : r.a, -0.25)
    const [u1, v1] = place(f, r.full ? b : r.b, -0.25)
    rail(m, u0, v0, u1, v1, up)
    if (r.full) {
      for (const t of [a, b]) {
        const [p0, p1] = place(f, t, -0.25)
        const [q0, q1] = place(f, t, -r.deep)
        rail(m, p0, p1, q0, q1, up)
      }
    }
  }
  if (r.b - r.a < 3 && !r.full) return
  for (let i = 0; i <= n; i++) {
    const t = a + ((b - a) * i) / n
    if (!r.full && (i === 0 || i === n)) continue
    if (Math.abs(t - at) < 0.7 && i > 0 && i < n) continue
    const [u, v] = place(f, t, -0.25)
    post(m, s, u, v, floor, top)
  }
  if (rails && r.full) {
    for (const [p, q] of [[a, at - 0.8], [at + 0.8, b]] as const) {
      if (q - p < 0.4) continue
      const [u0, v0] = place(f, p, -0.25)
      const [u1, v1] = place(f, q, -0.25)
      rail(m, u0, v0, u1, v1, floor)
    }
  }
}

// ------------------------------------------------------------------------------------------------ streets of the town

/** Width of one shop. The shader divides ground floors the same way. */
export const SHOP_BAY = 5.4
export const shops = (len: number): number => Math.max(1, Math.round((len - 0.6) / SHOP_BAY))

function awning(m: Sheet, f: Flank, a: number, b: number, h: number, out: number, drop: number): void {
  const p = (t: number, o: number) => place(f, t, o)
  const [u0, v0] = p(a, 0.03), [u1, v1] = p(b, 0.03), [u2, v2] = p(b, out), [u3, v3] = p(a, out)
  const l = Math.hypot(out, drop)
  const nh = out / l
  const no = drop / l
  m.face(Mat.Accent, f.nu * no, f.nv * no, nh)
  m.quad(f.nu * no, f.nv * no, nh, u0, v0, h, 0, u1, v1, h, b - a, u2, v2, h - drop, b - a, u3, v3, h - drop, 0)
  m.face(Mat.Accent, -f.nu * no, -f.nv * no, -nh, 0, 0.55)
  m.quad(-f.nu * no, -f.nv * no, -nh, u0, v0, h - 0.02, 0, u1, v1, h - 0.02, b - a, u2, v2, h - drop - 0.02, b - a, u3, v3, h - drop - 0.02, 0)
  m.upright(Mat.Accent, u3, v3, u2, v2, h - drop - 0.24, h - drop)
  m.upright(Mat.Accent, u2, v2, u3, v3, h - drop - 0.24, h - drop, 0, 0.6)
  for (const [t, w] of [[a, -1], [b, 1]] as const) {
    const [q0, q1] = p(t, 0.03)
    const [r0, r1] = p(t, out)
    for (const z of [w, -w]) {
      m.face(Mat.Accent, f.du * z, f.dv * z, 0, 0, 0.8)
      m.tri(f.du * z, f.dv * z, 0, q0, q1, h, 0, r0, r1, h - drop, 0, q0, q1, h - drop, 0)
    }
  }
}

/** Landings, railings and flights of an iron fire escape. */
function fireEscape(m: Sheet, f: Flank, at: number, floors: number[]): void {
  const w = 3.4
  const o = 1.05
  floors.forEach((h, i) => {
    slab(m, Mat.Grate, f, at, at + w, 0.02, o, h - 0.05, h, 48, Mat.Grate)
    slab(m, Mat.Iron, f, at, at + w, o - 0.05, o, h - 0.12, h, 9)
    const c = [place(f, at, 0), place(f, at, o), place(f, at + w, o), place(f, at + w, 0)] as const
    for (let k = 0; k < 3; k++) rail(m, c[k]![0], c[k]![1], c[k + 1]![0], c[k + 1]![1], h, 1.05, Mat.Iron)
    if (i === 0) return
    // The flight down to the landing below, alternating in direction.
    const low = floors[i - 1]!
    const [t0, t1] = i & 1 ? [at + w - 0.4, at + 0.6] : [at + 0.4, at + w - 0.6]
    const [a, b] = place(f, t0, 0.3)
    const [c0, d0] = place(f, t1, 0.3)
    const [c1, d1] = place(f, t1, 0.9)
    const [a1, b1] = place(f, t0, 0.9)
    const run = t1 - t0
    const l = Math.hypot(run, h - low)
    const nh = Math.abs(run) / l
    const nd = ((h - low) / l) * Math.sign(run)
    for (const z of [1, -1]) {
      m.face(Mat.Grate, f.du * nd * z, f.dv * nd * z, nh * z)
      m.quad(f.du * nd * z, f.dv * nd * z, nh * z, a, b, h, 0, c0, d0, low, l, c1, d1, low, l, a1, b1, h, 0)
    }
    handrail(m, a1, b1, h, c1, d1, low, Mat.Iron)
  })
}

function balcony(m: Sheet, f: Flank, a: number, b: number, h: number, out: number, iron: boolean): void {
  slab(m, Mat.Concrete, f, a, b, 0, out, h - 0.22, h, 55)
  const c = [place(f, a + 0.04, 0), place(f, a + 0.04, out - 0.05), place(f, b - 0.04, out - 0.05), place(f, b - 0.04, 0)] as const
  for (let k = 0; k < 3; k++) rail(m, c[k]![0], c[k]![1], c[k + 1]![0], c[k + 1]![1], h, 1.02, iron ? Mat.Iron : Mat.Rail)
}

function townDetail(m: Sheet, s: Site): void {
  const { t, b } = s
  const kind = t.kind[b]!
  const edges = edgesOf(s)
  const H = mainHeight(s)
  let escapes = 0
  let hung = 0
  const flats = kind === K_GARDEN || kind === K_NEW || kind === K_TOWER
  const style = chance(s.seed, 70)
  const flat = (e: Edge): Flank => ({ u: e.ua, v: e.va, du: (e.ub - e.ua) / e.len, dv: (e.vb - e.va) / e.len, nu: (e.vb - e.va) / e.len, nv: -(e.ub - e.ua) / e.len })
  for (const e of edges) {
    if (e.role === Role.Hidden || e.role === Role.Inner || e.role === Role.Party) continue
    const f = flat(e)
    const street = e.role === Role.Front || e.role === Role.Street
    const top = Math.min(e.ha, e.hb)
    const r = (k: number) => chance(s.seed, 80 + k + Math.round(e.ua * 5 + e.va * 11))
    const slope = Math.abs(e.gA - e.gB) > 1.6
    if (street && s.groundH > 2.6 && (s.shop === Shop.Old || s.shop === Shop.Plate) && e.len > 3 && !slope && top > s.floor0 + s.groundH - 0.3) {
      const n = shops(e.len)
      const bay = (e.len - 0.6) / n
      const h = s.floor0 + Math.min(s.groundH - 0.75, 3.35)
      if (style < 0.34) {
        for (let i = 0; i < n; i++) if (r(i) < 0.72) awning(m, f, 0.3 + i * bay + 0.25, 0.3 + (i + 1) * bay - 0.25, h, 1.25, 0.72)
      } else if (style < 0.52) {
        // A flat iron canopy hung from the wall by rods.
        slab(m, Mat.Iron, f, 0.35, e.len - 0.35, 0, 2.1, h - 0.1, h + 0.14, 55)
        for (let i = 0; i <= n; i++) {
          const x = Math.min(Math.max(0.3 + i * bay, 0.6), e.len - 0.6)
          const [u0, v0] = place(f, x, 0.02)
          const [u1, v1] = place(f, x, 1.9)
          handrail(m, u0, v0, h + 0.7, u1, v1, h - 0.7, Mat.Iron)
        }
      }
    }
    if (e.role === Role.Front && e.len > 2.4) {
      const plan = wallPlan(s, e)
      const at = e.len * plan.at
      const g = e.gA + (e.gB - e.gA) * plan.at
      if (plan.door !== Door.None && s.groundH === 0 && s.floor0 - g > 0.25 && s.floor0 - g < 4) {
        slab(m, Mat.Concrete, f, at - 1.3, at + 1.3, 0, 1.5, g - 0.4, s.floor0 - 0.03, 23)
        steps(m, f, at, 2.6, 1.48, s.floor0 - 0.03, g, Mat.Iron)
      }
    }
    const old = kind === K_LOFT || kind === K_MAIN
    const gH = s.groundH > 0 ? s.groundH : s.floorH
    if (old && e.role !== Role.Front && escapes < 2 && e.len > 7 && top - s.floor0 > gH + s.floorH * 1.6 && r(40) < 0.4) {
      const n = Math.min(12, Math.floor((top - s.floor0 - gH - 0.6) / s.floorH + 0.2))
      const floors: number[] = []
      const fh = storey(s, H)
      for (let i = 0; i < n; i++) floors.push(s.floor0 + gH + i * fh)
      if (floors.length > 1) {
        fireEscape(m, f, 0.8 + r(41) * (e.len - 5.2), floors)
        escapes++
      }
    }
    if (flats && e.len > 6 && hung < 56) {
      const every = kind === K_GARDEN ? 2 : 1
      if (kind === K_GARDEN && style > 0.62) continue
      const cols = columns(e.len, s.bay)
      const pitch = (e.len - 0.8) / Math.max(cols, 1)
      const fh = storey(s, H)
      const n = Math.floor((top - s.floor0 - (s.groundH || 0)) / fh + 0.15)
      for (let c = Math.floor(r(50) * 2); c + 1 < cols && hung < 56; c += every + 2) {
        for (let i = s.groundH > 0 ? 0 : 1; i < n && hung < 56; i++) {
          const x = 0.4 + (c + 0.5) * pitch
          balcony(m, f, x - 0.4, x + pitch + 0.4, s.floor0 + s.groundH + i * fh, kind === K_NEW ? 1.5 : 1.35, kind !== K_GARDEN || style < 0.3)
          hung++
        }
      }
    }
  }
}

/** Height of a storey after fitting whole storeys under the main roof, as recordOf does. */
function storey(s: Site, tallest: number): number {
  const probe = new Uint32Array(BUILDING_WORDS * (s.b + 1))
  recordOf(s, -1, false, tallest, probe)
  return (probe[s.b * BUILDING_WORDS + 4]! & 0xffff) / 1000
}

export function meshDetail(t: BuildingTile, o: DetailOptions): BuildingMesh {
  const span = o.size + 2 * o.margin
  const unit = span / 65535
  const m = new Sheet(unit)
  const mine: number[] = []
  for (let b = 0; b < t.count; b++) {
    const e = t.cx[b]! * o.unit - o.e
    const n = t.cy[b]! * o.unit - o.n
    if (e >= 0 && n >= 0 && e < o.size && n < o.size) mine.push(b)
  }
  const extras = new Int32Array(t.count).fill(-1)
  t.xAt.forEach((b, i) => (extras[b] = i))
  const records = new Uint32Array(Math.ceil(Math.max(mine.length, 1) / (TABLE_WIDTH / 3)) * TABLE_WIDTH * 4)
  const scratch = new Uint32Array(BUILDING_WORDS * t.count)
  m.addWall(1, 3, 0, 0, 0, 0, Role.Yard, 0, Door.None, 0, 0)
  mine.forEach((b, i) => {
    const s = siteOf(t, b, extras[b]!)
    const e = t.cx[b]! * o.unit - o.e + o.margin
    const n = t.cy[b]! * o.unit - o.n + o.margin
    m.begin(i, e, n, (t.angle[b]! / 65535) * (Math.PI / 2), t.base[b]! * STEP + HEIGHT_OFFSET)
    const form = t.form[b]! & 3
    if (form === Form.Blocks) houseDetail(m, s)
    else if (form === Form.Parts) townDetail(m, s)
    recordOf(s, extras[b]!, false, mainHeight(s), scratch, Math.round(e / unit) | (Math.round(n / unit) << 16))
    records.set(scratch.subarray(b * BUILDING_WORDS, (b + 1) * BUILDING_WORDS), i * BUILDING_WORDS)
  })
  return finish(m, records, unit, mine.length)
}
