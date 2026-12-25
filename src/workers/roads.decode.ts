/**
 * Unpacks street tiles (pipeline/roads/pack.py) and builds their meshes.
 *
 * One tile becomes one mesh: surfaces first, painted lines last, so that a single draw call lays
 * the paint over the asphalt. The shader tells the parts apart by the kind stored with each corner.
 * Detailed tiles bring their kerbs and walks as data. Tiles of the wider city only say which streets
 * have them, and they are built here once somebody comes close.
 */
import earcut from 'earcut'
import { ROOT_MIN, tileSize } from '../world/quadtree'

/** What a surface is made of. The same numbers are used in road.frag.glsl and pipeline/roads/core.py. */
export const SURFACE = { asphalt: 0, concrete: 1, sidewalk: 2, brick: 3, pavers: 4, cobble: 5, gravel: 6, verge: 7, apron: 8, kerb: 9, gutter: 10, structure: 11, steel: 12, ballast: 13, rail: 14, dirt: 15, planks: 16, stamped: 17, trackway: 18 } as const
/** Painted marks start here; the mark type is added. Types 1 to 9 are lane lines (pipeline/roads/lanes.py). */
export const PAINT = 32
export const MARK = { stop: 16, zebra: 17, ladder: 18, lines: 19, edge: 20, hatch: 21, band: 22, pad: 23, stalls: 24, bays: 25, arrow: 28, word: 29, lid: 30, crossbuck: 31, ties: 40, rails: 41, inlaid: 42 } as const
export const TRACK = { main: 0, yard: 1, street: 2, bridge: 3, tram: 4, crossing: 5 } as const
export const FLAG = { kerbLeft: 1, kerbRight: 2, deck: 4, minor: 8, walkLeft: 16, walkRight: 32, major: 64 } as const

const COLUMNS =
  'piece.n piece.surface piece.flags piece.r piece.g piece.b piece.lane0 piece.laneWidth piece.laneCount piece.lines piece.from piece.to station.x station.y station.h station.left station.right station.dl station.dr line.kind line.a line.m line.b poly.rings poly.surface poly.r poly.g poly.b poly.angle poly.flags ring.n vertex.x vertex.y vertex.h kerb.n kerb.flags kerb.x kerb.y kerb.h kerb.rise apron.n apron.x apron.y apron.h apron.drop mark.n mark.kind mark.width mark.param mark.x mark.y mark.h pier.x pier.y pier.h pier.top pier.size pier.angle track.n track.kind track.x track.y track.h track.tilt pole.x pole.y pole.h pole.kind pole.angle pole.tall piece.phase'.split(
    ' ',
  )

export interface StreetTile {
  /** Scene position of coordinate zero: east, north, height. */
  east: number
  north: number
  base: number
  /** Metres per step in plan and in height. */
  step: number
  stepH: number
  col: Record<string, Uint8Array | Uint16Array>
}

export function decodeStreets(data: ArrayBuffer): StreetTile {
  const v = new DataView(data)
  if (v.getUint32(0, true) !== 0x3244524d) throw new Error('not a street tile')
  const count = v.getUint32(24, true)
  if (count > COLUMNS.length || count < 62) throw new Error('street tile of another version')
  let at = 28 + count * 8
  const col: StreetTile['col'] = {}
  for (const name of COLUMNS) col[name] = new Uint8Array(0)
  for (let i = 0; i < count; i++) {
    const n = v.getUint32(32 + i * 8, true)
    if (v.getUint32(28 + i * 8, true) === 0) {
      col[COLUMNS[i]!] = new Uint8Array(data, at, n)
      at += n
    } else {
      const lo = new Uint8Array(data, at, n)
      const hi = new Uint8Array(data, at + n, n)
      const out = new Uint16Array(n)
      let x = 0
      for (let k = 0; k < n; k++) {
        const z = lo[k]! | (hi[k]! << 8)
        x += z & 1 ? -((z + 1) >> 1) : z >> 1
        out[k] = x
      }
      col[COLUMNS[i]!] = out
      at += 2 * n
    }
  }
  return { east: v.getFloat32(4, true), north: v.getFloat32(8, true), base: v.getFloat32(12, true), step: v.getFloat32(16, true), stepH: v.getFloat32(20, true), col }
}

export interface StreetMesh {
  /** Scene position of the origin of the mesh, and metres per step in plan and in height. */
  east: number
  north: number
  base: number
  step: number
  stepH: number
  /** East, height, north in steps, and the kind. */
  position: Uint16Array | Float32Array
  /** Surfaces: normal. Paint: the direction across the line, along the ground. */
  dir: Int8Array
  /** Metres along (2 cm steps) and lanes or metres across (2 mm steps around 32768). */
  uv: Uint16Array
  tone: Uint8Array
  index: Uint32Array
  /** Triangles before this index are surfaces, the rest is paint. */
  paint: number
  /** Where the triangles of every square of the tile begin: SIDE x SIDE squares of surfaces, then as many of paint, then the end. */
  cells: Uint32Array
  /** Extent in metres from the origin: east, height, north. */
  min: [number, number, number]
  max: [number, number, number]
}

/** Tiles are sorted into this many squares each way, so that only those near the camera need to be drawn. */
export const SIDE = 4

export interface MeshOptions {
  /** near: kerbs, crowned streets, every mark. far: flat strips of the streets that matter. deck: bridges and ramps as solid bodies. */
  set: 'near' | 'far' | 'deck'
  /** Only a square of the tile: its lower corner in scene metres (east, north) and its size. */
  part?: [number, number, number]
  /** Sort the triangles by the squares of this area, given in the same way. */
  square?: [number, number, number]
}

type Inside = (x: number, y: number) => boolean

/** Height steps of the meshes: a quarter of a centimetre, enough for a coat of paint. */
const MESH_H = 0.0025
/** Plan steps where a detailed mesh is cut from a coarse tile. */
const PART_STEP = 0.0125
/** Large junctions are cut along a grid of this size (pipeline/roads/wide.py); such cuts are no kerbs. */
const CUT = 48
/** Deck slab and girders, metres (pipeline/roads/decks.py). */
const DEPTH = 1.45

/** How far paint lies above the asphalt, so that both keep their order at a distance. */
const COAT = 0.012
/** Cells of the grid that finds the paving below a mark, metres. */
const DRAPE = 4
/** Surfaces that carry paint. */
const PAVED = new Uint8Array(PAINT)
for (const k of [SURFACE.asphalt, SURFACE.concrete, SURFACE.brick, SURFACE.pavers, SURFACE.cobble, SURFACE.stamped, SURFACE.trackway]) PAVED[k] = 1

/** Surfaces beside a kerb. */
const BESIDE = new Uint8Array(PAINT)
for (const k of [SURFACE.sidewalk, SURFACE.brick, SURFACE.pavers, SURFACE.cobble, SURFACE.gravel, SURFACE.verge, SURFACE.dirt]) BESIDE[k] = 1

/** Collects corners and triangles in growing arrays. */
class Pen {
  n = 0
  k = 0
  position: Uint16Array | Float32Array
  dir: Int8Array = new Int8Array(4 * 4096)
  uv: Uint16Array = new Uint16Array(2 * 4096)
  tone: Uint8Array = new Uint8Array(4 * 4096)
  index: Uint32Array = new Uint32Array(3 * 8192)
  readonly min: [number, number, number] = [1e9, 1e9, 1e9]
  readonly max: [number, number, number] = [-1e9, -1e9, -1e9]
  private readonly step: number
  private readonly ox: number
  private readonly oy: number
  private readonly exact: boolean
  private r = 0
  private g = 0
  private b = 0
  private a = 0

  constructor(step: number, ox: number, oy: number, exact: boolean) {
    this.step = step
    this.ox = ox
    this.oy = oy
    this.exact = exact
    this.position = exact ? new Float32Array(4 * 4096) : new Uint16Array(4 * 4096)
  }

  /** The colour of the corners that follow. */
  tint(r: number, g: number, b: number, a: number): void {
    this.r = r
    this.g = g
    this.b = b
    this.a = a
  }

  /** East, north and height in metres from the origin of the tile. */
  corner(x: number, y: number, h: number, kind: number, nx: number, ny: number, nh: number, s: number, t: number): number {
    const i = this.n++
    const p = i * 4
    if (p + 4 > this.position.length) this.grow()
    const u = x - this.ox
    const v = y - this.oy
    const o = this.position
    if (this.exact) {
      o[p] = u
      o[p + 1] = h
      o[p + 2] = v
    } else {
      o[p] = Math.max(0, Math.min(65535, Math.round(u / this.step)))
      o[p + 1] = Math.max(0, Math.min(65535, Math.round(h / MESH_H)))
      o[p + 2] = Math.max(0, Math.min(65535, Math.round(v / this.step)))
    }
    o[p + 3] = kind
    this.dir[p] = Math.round(nx * 127)
    this.dir[p + 1] = Math.round(nh * 127)
    this.dir[p + 2] = Math.round(ny * 127)
    this.uv[i * 2] = Math.max(0, Math.min(65535, Math.round(s * 50)))
    this.uv[i * 2 + 1] = Math.max(0, Math.min(65535, Math.round(t * 500 + 32768)))
    this.tone[p] = this.r
    this.tone[p + 1] = this.g
    this.tone[p + 2] = this.b
    this.tone[p + 3] = this.a
    if (u < this.min[0]) this.min[0] = u
    if (u > this.max[0]) this.max[0] = u
    if (h < this.min[1]) this.min[1] = h
    if (h > this.max[1]) this.max[1] = h
    if (v < this.min[2]) this.min[2] = v
    if (v > this.max[2]) this.max[2] = v
    return i
  }

  tri(a: number, b: number, c: number): void {
    if (this.k + 3 > this.index.length) {
      const n = new Uint32Array(this.index.length * 2)
      n.set(this.index)
      this.index = n
    }
    this.index[this.k++] = a
    this.index[this.k++] = b
    this.index[this.k++] = c
  }

  /** Two triangles; the corners run counter-clockwise seen from the lit side. */
  quad(a: number, b: number, c: number, d: number): void {
    this.tri(a, b, c)
    this.tri(a, c, d)
  }

  /**
   * Lays paint, gutters and the tops of kerbs on the triangles below them: paint from the corner `painted` on, the others
   * from `first` on, `end` being the end of the surfaces. A crosswalk from kerb to kerb would else dive into the crown of
   * the street, a broad bar across a hill would hang on one side, and a gutter would come and go along its street.
   */
  drape(first: number, painted: number, end: number): void {
    const { position: p, uv, index, n } = this
    const plan = this.exact ? 1 : this.step
    const rise = this.exact ? 1 : MESH_H
    const cell = DRAPE / plan
    /** 0 stays where it is, 1 lies on the street, 2 on the walk. */
    const bed = (i: number): number => {
      const kind = p[i * 4 + 3]!
      if (i >= painted) return kind === PAINT + MARK.pad ? 3 : 1
      if (kind === SURFACE.gutter) return 1
      return kind === SURFACE.kerb && uv[i * 2 + 1]! > 32768 + 50 ? 2 : 0
    }
    let x0 = Infinity
    let y0 = Infinity
    let x1 = -Infinity
    let y1 = -Infinity
    for (let i = first * 4; i < n * 4; i += 4) {
      if (p[i]! < x0) x0 = p[i]!
      if (p[i]! > x1) x1 = p[i]!
      if (p[i + 2]! < y0) y0 = p[i + 2]!
      if (p[i + 2]! > y1) y1 = p[i + 2]!
    }
    if (x0 > x1) return
    const wide = Math.floor((x1 - x0) / cell) + 1
    const tall = Math.floor((y1 - y0) / cell) + 1
    const head = new Int32Array(wide * tall).fill(-1)
    const next = new Int32Array(n - first)
    const best = new Float32Array(n - first).fill(-1e9)
    for (let i = first; i < n; i++) {
      if (!bed(i)) continue
      const c = Math.floor((p[i * 4]! - x0) / cell) + wide * Math.floor((p[i * 4 + 2]! - y0) / cell)
      next[i - first] = head[c]!
      head[c] = i
    }
    for (let k = 0; k < end; k += 3) {
      const a = index[k]! * 4
      const kind = p[a + 3]!
      // Brick lies on streets and on walks; plates for the blind lie on both.
      const lies = (PAVED[kind] ? 1 : 0) | (BESIDE[kind] ? 2 : 0)
      if (!lies) continue
      const b = index[k + 1]! * 4
      const c = index[k + 2]! * 4
      const ax = p[a]!
      const ay = p[a + 2]!
      const bx = p[b]! - ax
      const by = p[b + 2]! - ay
      const cx = p[c]! - ax
      const cy = p[c + 2]! - ay
      const area = bx * cy - by * cx
      if (Math.abs(area) < 1e-6) continue
      const j0 = Math.max(0, Math.floor((ay + Math.min(0, by, cy) - y0) / cell))
      const j1 = Math.min(tall - 1, Math.floor((ay + Math.max(0, by, cy) - y0) / cell))
      for (let j = j0; j <= j1; j++) {
        // How far the triangle reaches within this row of cells: long thin ones would else visit half the tile
        const low = y0 + j * cell - ay
        const high = low + cell
        let from = Infinity
        let to = -Infinity
        for (let e = 0; e < 3; e++) {
          const ux = e === 0 ? 0 : e === 1 ? bx : cx
          const uy = e === 0 ? 0 : e === 1 ? by : cy
          const vx = e === 0 ? bx : e === 1 ? cx : 0
          const vy = e === 0 ? by : e === 1 ? cy : 0
          const f0 = vy === uy ? 0 : Math.max(0, Math.min(1, ((vy > uy ? low : high) - uy) / (vy - uy)))
          const f1 = vy === uy ? 1 : Math.max(0, Math.min(1, ((vy > uy ? high : low) - uy) / (vy - uy)))
          if (Math.max(uy, vy) < low || Math.min(uy, vy) > high) continue
          const xa = ux + (vx - ux) * f0
          const xb = ux + (vx - ux) * f1
          from = Math.min(from, xa, xb)
          to = Math.max(to, xa, xb)
        }
        const i0 = Math.max(0, Math.floor((ax + from - x0) / cell))
        const i1 = Math.min(wide - 1, Math.floor((ax + to - x0) / cell))
        for (let i = i0; i <= i1; i++) {
          for (let q = head[i + j * wide]!; q >= 0; q = next[q - first]!) {
            const o = q * 4
            if (!(lies & bed(q))) continue
            const px = p[o]! - ax
            const py = p[o + 2]! - ay
            const s = (px * cy - py * cx) / area
            const t = (py * bx - px * by) / area
            // Kerbs run along the very edge of the paving.
            const over = q < painted ? 0.02 : 0.003
            if (s < -over || t < -over || s + t > 1 + over) continue
            const z = p[a + 1]! + s * (p[b + 1]! - p[a + 1]!) + t * (p[c + 1]! - p[a + 1]!)
            if (z > best[q - first]! && Math.abs(z - p[o + 1]!) < (q < painted ? 0.1 : 0.8) / rise) best[q - first] = z
          }
        }
      }
    }
    for (let q = first; q < n; q++) {
      const kind = p[q * 4 + 3]! - PAINT
      if (kind === MARK.ties) continue
      if (best[q - first]! < 0) {
        // The paving below belongs to the tile next door: a gutter that comes out a little too high looks better than one that is gone.
        if (kind === SURFACE.gutter - PAINT) p[q * 4 + 1] += 0.012 / rise
        continue
      }
      const z = best[q - first]! + (kind < 0 ? 0.005 : kind < MARK.stop ? COAT : COAT + 0.004) / rise
      p[q * 4 + 1] = this.exact ? z : Math.min(65535, Math.round(z))
    }
  }

  private grow(): void {
    const size = this.position.length * 2
    const p = this.exact ? new Float32Array(size) : new Uint16Array(size)
    p.set(this.position)
    this.position = p
    const d = new Int8Array(size)
    d.set(this.dir)
    this.dir = d
    const u = new Uint16Array(size / 2)
    u.set(this.uv)
    this.uv = u
    const t = new Uint8Array(size)
    t.set(this.tone)
    this.tone = t
  }

  done(t: StreetTile, paint: number): StreetMesh {
    return {
      east: t.east + this.ox,
      north: t.north + this.oy,
      base: t.base,
      step: this.exact ? 1 : this.step,
      stepH: this.exact ? 1 : MESH_H,
      position: this.position.slice(0, this.n * 4),
      dir: this.dir.slice(0, this.n * 4),
      uv: this.uv.slice(0, this.n * 2),
      tone: this.tone.slice(0, this.n * 4),
      index: this.index.slice(0, this.k),
      paint,
      cells: new Uint32Array(0),
      min: this.min,
      max: this.max,
    }
  }
}

/** Sorts the triangles of a mesh by the squares of an area, surfaces first, then paint. */
function sortSquares(m: StreetMesh, [e, n, size]: [number, number, number]): void {
  const { index, position: p } = m
  const many = SIDE * SIDE
  const scale = (SIDE * m.step) / size / 3
  const e0 = ((m.east - e) * SIDE) / size
  const n0 = ((m.north - n) * SIDE) / size
  const place = (v: number): number => Math.max(0, Math.min(SIDE - 1, Math.floor(v)))
  const of = new Uint8Array(index.length / 3)
  const cells = new Uint32Array(2 * many + 1)
  for (let k = 0; k < of.length; k++) {
    const a = index[3 * k]! * 4
    const b = index[3 * k + 1]! * 4
    const c = index[3 * k + 2]! * 4
    of[k] = place(e0 + (p[a]! + p[b]! + p[c]!) * scale) + SIDE * place(n0 + (p[a + 2]! + p[b + 2]! + p[c + 2]!) * scale) + (3 * k < m.paint ? 0 : many)
    cells[of[k]! + 1]! += 3
  }
  for (let i = 0; i < 2 * many; i++) cells[i + 1]! += cells[i]!
  const next = cells.slice()
  const out = new Uint32Array(index.length)
  for (let k = 0; k < of.length; k++) {
    const at = next[of[k]!]!
    out[at] = index[3 * k]!
    out[at + 1] = index[3 * k + 1]!
    out[at + 2] = index[3 * k + 2]!
    next[of[k]!] = at + 3
  }
  m.index = out
  m.cells = cells
}

/** A polyline with heights and its right-hand normals, stretched at kinks so that offsets keep their distance. */
class Line {
  n = 0
  x: Float64Array = new Float64Array(64)
  y: Float64Array = new Float64Array(64)
  h: Float64Array = new Float64Array(64)
  s: Float64Array = new Float64Array(64)
  nx: Float64Array = new Float64Array(64)
  ny: Float64Array = new Float64Array(64)

  clear(): void {
    this.n = 0
  }

  add(x: number, y: number, h: number): void {
    if (this.n === this.x.length) {
      const twice = (a: Float64Array): Float64Array => {
        const b = new Float64Array(a.length * 2)
        b.set(a)
        return b
      }
      this.x = twice(this.x)
      this.y = twice(this.y)
      this.h = twice(this.h)
      this.s = twice(this.s)
      this.nx = twice(this.nx)
      this.ny = twice(this.ny)
    }
    const i = this.n++
    this.x[i] = x
    this.y[i] = y
    this.h[i] = h
  }

  measure(closed = false): void {
    const { n, x, y, s, nx, ny } = this
    s[0] = 0
    for (let i = 1; i < n; i++) s[i] = s[i - 1]! + Math.hypot(x[i]! - x[i - 1]!, y[i]! - y[i - 1]!)
    for (let i = 0; i < n; i++) {
      const p = i > 0 ? i - 1 : closed ? n - 2 : -1
      const q = i < n - 1 ? i + 1 : closed ? 1 : -1
      let ax = 0
      let ay = 0
      let bx = 0
      let by = 0
      if (p >= 0) {
        const l = Math.hypot(x[i]! - x[p]!, y[i]! - y[p]!) || 1
        ax = (y[i]! - y[p]!) / l
        ay = -(x[i]! - x[p]!) / l
      }
      if (q >= 0) {
        const l = Math.hypot(x[q]! - x[i]!, y[q]! - y[i]!) || 1
        bx = (y[q]! - y[i]!) / l
        by = -(x[q]! - x[i]!) / l
      }
      if (p < 0) {
        ax = bx
        ay = by
      }
      if (q < 0) {
        bx = ax
        by = ay
      }
      const l = Math.hypot(ax + bx, ay + by) || 1
      const mx = (ax + bx) / l
      const my = (ay + by) / l
      const k = Math.min(1.6, 1 / Math.max(mx * ax + my * ay, 0.2))
      nx[i] = mx * k
      ny[i] = my * k
    }
  }
}

/** Reads `n` points of the columns `name`.x, .y and .h, beginning at `first`. */
function read(l: Line, t: StreetTile, name: string, first: number, n: number): void {
  const x = t.col[`${name}.x`]!
  const y = t.col[`${name}.y`]!
  const h = t.col[`${name}.h`]!
  l.clear()
  for (let k = first; k < first + n; k++) l.add(x[k]! * t.step, y[k]! * t.step, h[k]! * t.stepH)
  l.measure(n > 2 && x[first] === x[first + n - 1] && y[first] === y[first + n - 1])
}

/** Adds points where they stand more than `most` metres apart, so that paint can follow the paving. `also` keeps a value per point. */
function dense(l: Line, most: number, also?: number[]): void {
  const n = l.n
  let more = 0
  for (let i = 1; i < n; i++) more += Math.max(0, Math.ceil((l.s[i]! - l.s[i - 1]!) / most) - 1)
  if (!more) return
  const x = l.x.slice(0, n)
  const y = l.y.slice(0, n)
  const h = l.h.slice(0, n)
  const s = l.s.slice(0, n)
  const v = also ? also.slice(0, n) : []
  l.clear()
  for (let i = 0; i < n; i++) {
    const parts = i ? Math.max(1, Math.ceil((s[i]! - s[i - 1]!) / most)) : 1
    for (let k = 1; k <= parts; k++) {
      const f = k / parts
      const mix = (a: ArrayLike<number>): number => (i ? a[i - 1]! * (1 - f) + a[i]! * f : a[0]!)
      if (also) also[l.n] = mix(v)
      l.add(mix(x), mix(y), mix(h))
    }
  }
  l.measure(n > 2 && x[0] === x[n - 1] && y[0] === y[n - 1])
}

/** One face of a cross section: offset and height at both ends, kind, what the shader gets across, share of the kerb's rise at both ends. */
type Face = readonly [o0: number, h0: number, o1: number, h1: number, kind: number, t0: number, t1: number, r0: number, r1: number]
const face = (o0: number, h0: number, o1: number, h1: number, kind: number, t0: number, t1: number, r0 = 0, r1 = 0): Face => [o0, h0, o1, h1, kind, t0, t1, r0, r1]
const S = SURFACE

/** Gutter pan, then a kerb 6 inches high and wide. */
const KERB = [face(-0.42, 0.004, 0, -0.002, S.gutter, -0.42, 0), face(0, -0.04, 0.025, 0, S.kerb, -0.03, 0.15, 0, 1), face(0.025, 0, 0.17, 0.006, S.kerb, 0.15, 0.3, 1, 1)]
/** Round a narrow island between two lanes there is no room for a gutter. */
const SLIM = KERB.slice(1)
const WALK = [face(0.17, 0.156, 1.25, 0.19, S.verge, 0, 0.5), face(1.25, 0.19, 2.6, 0.22, S.sidewalk, 0, 1.35), face(2.6, 0.2, 3.9, -0.35, S.apron, 0, 1)]
const LAWN = [face(0.17, 0.156, 2.2, -0.3, S.apron, 0, 1)]
const SHOULDER = [face(0, 0, 1.3, -0.4, S.apron, 0, 1)]
/** Concrete safety barrier, edge of the slab, and the outer girder set back under it. */
const BARRIER = [
  face(0, 0, 0.15, 0.33, S.structure, 0, 0.36),
  face(0.15, 0.33, 0.21, 0.81, S.structure, 0.36, 0.84),
  face(0.21, 0.81, 0.39, 0.81, S.structure, 0.84, 1.02),
  face(0.39, 0.81, 0.42, -0.3, S.structure, 1.02, 2.13),
  face(0.42, -0.3, -0.45, -0.36, S.structure, 2.13, 3),
  face(-0.45, -0.36, -0.47, -DEPTH, S.structure, 3, 4.1),
]
/** The wall between the two directions of an interstate. */
const MEDIAN = [
  face(-0.31, -0.06, -0.17, 0.33, S.structure, 0, 0.4),
  face(-0.17, 0.33, -0.08, 0.81, S.structure, 0.4, 0.88),
  face(-0.08, 0.81, 0.08, 0.81, S.structure, 0.88, 1.04),
  face(0.08, 0.81, 0.17, 0.33, S.structure, 1.04, 1.52),
  face(0.17, 0.33, 0.31, -0.06, S.structure, 1.52, 1.92),
]
/** Abutment beside a street that passes below a railway: the street lies on the left, the bank on the right. */
const abutment = (behind: number): Face[] => [face(0, 0, 0, 0, S.structure, 0, 1, 0, 1), face(0, 0, 0.45, 0, S.structure, 1, 1.45, 1, 1), face(0.45, 0, behind, -0.12, S.apron, 0, 1, 1, 1)]
const rail = (c: number): Face[] => [face(c - 0.036, 0, c - 0.036, 0.165, S.rail, 0, 0.16), face(c - 0.036, 0.165, c + 0.036, 0.165, S.rail, 0.16, 0.23), face(c + 0.036, 0.165, c + 0.036, 0, S.rail, 0.23, 0.39)]
const RAILS = [...rail(-0.7535), ...rail(0.7535)]
const bed = (w: number, d: number): Face[] => [face(-w, -0.02, w, -0.02, S.ballast, -w, w), face(-w - d * 1.7, -d, -w, -0.02, S.ballast, -w, -w), face(w, -0.02, w + d * 1.7, -d, S.ballast, w, w)]
const BED: Record<number, readonly Face[]> = { [TRACK.main]: bed(1.7, 0.5), [TRACK.yard]: bed(2.2, 0.3), [TRACK.tram]: bed(1.6, 0.3) }
const GIRDER = [face(-1.7, -1.75, -1.7, -0.03, S.steel, 0, 1.7), face(-1.7, -0.03, 1.7, -0.03, S.steel, 1.7, 5.1), face(1.7, -0.03, 1.7, -1.75, S.steel, 5.1, 6.8), face(1.7, -1.75, -1.7, -1.75, S.steel, 6.8, 10.2)]

/** Sweeps a cross section along a line; offsets grow to the right, and the section runs from left to right over the top. */
function sweep(pen: Pen, l: Line, faces: readonly Face[], rise: ArrayLike<number> | number = 0): void {
  for (const [o0, h0, o1, h1, kind, t0, t1, r0, r1] of faces) {
    const dh = h1 - h0 + (r1 - r0) * 0.15
    const d = Math.hypot(o1 - o0, dh) || 1
    // Lawns take the light of the ground they stand for, not of the thin wedge drawn here.
    const lawn = kind === S.apron || kind === S.verge
    const out = lawn ? 0 : -dh / d
    const up = lawn ? 1 : (o1 - o0) / d
    let a = -1
    let b = -1
    for (let i = 0; i < l.n; i++) {
      const nx = l.nx[i]!
      const ny = l.ny[i]!
      const m = Math.hypot(nx, ny) || 1
      const q = typeof rise === 'number' ? rise : rise[i]!
      const c = pen.corner(l.x[i]! + nx * o0, l.y[i]! + ny * o0, l.h[i]! + h0 + r0 * q, kind, (nx / m) * out, (ny / m) * out, up, l.s[i]!, t0)
      const e = pen.corner(l.x[i]! + nx * o1, l.y[i]! + ny * o1, l.h[i]! + h1 + r1 * q, kind, (nx / m) * out, (ny / m) * out, up, l.s[i]!, t1)
      if (i) pen.quad(a, b, e, c)
      a = c
      b = e
    }
  }
}

/** A strip of paint along a line; `lift` keeps it above the asphalt, `tilt` is the rise per metre to the right. */
function strip(pen: Pen, l: Line, half: number, kind: number, param: number, lift: number, tilt?: number[]): void {
  pen.tint(Math.round(Math.sqrt(half / 8) * 255), param, 255, 255)
  let a = -1
  let b = -1
  for (let i = 0; i < l.n; i++) {
    const nx = l.nx[i]!
    const ny = l.ny[i]!
    const m = Math.hypot(nx, ny) || 1
    const q = tilt ? tilt[i]! * half : 0
    const c = pen.corner(l.x[i]! - nx * half, l.y[i]! - ny * half, l.h[i]! + lift - q, PAINT + kind, nx / m, ny / m, 0, l.s[i]!, -half)
    const d = pen.corner(l.x[i]! + nx * half, l.y[i]! + ny * half, l.h[i]! + lift + q, PAINT + kind, nx / m, ny / m, 0, l.s[i]!, half)
    if (i) pen.quad(a, b, d, c)
    a = c
    b = d
  }
}

/** Where streets end, so that a junction area can tell a kerb from the line where a street joins it. */
class Ends {
  readonly id: number[] = []
  readonly side: number[] = []
  readonly nx: number[] = []
  readonly ny: number[] = []
  private readonly x: number[] = []
  private readonly y: number[] = []
  private readonly next: number[] = []
  private readonly cell = new Map<number, number>()

  add(x: number, y: number, nx: number, ny: number, id: number, side: number): void {
    const key = Math.floor(x * 2) * 65536 + Math.floor(y * 2)
    this.next.push(this.cell.get(key) ?? -1)
    this.cell.set(key, this.id.length)
    this.x.push(x)
    this.y.push(y)
    this.nx.push(nx)
    this.ny.push(ny)
    this.id.push(id)
    this.side.push(side)
  }

  find(x: number, y: number): number {
    const i = Math.floor(x * 2)
    const j = Math.floor(y * 2)
    for (let a = i - 1; a <= i + 1; a++) {
      for (let b = j - 1; b <= j + 1; b++) {
        for (let k = this.cell.get(a * 65536 + b) ?? -1; k >= 0; k = this.next[k]!) {
          if (Math.abs(this.x[k]! - x) < 0.12 && Math.abs(this.y[k]! - y) < 0.12) return k
        }
      }
    }
    return -1
  }
}

/** Do both ends of a side lie on the same line of the cutting grid? */
const onGrid = (a: number, b: number): boolean => Math.abs(a - b) < 0.06 && Math.abs(a - Math.round(a / CUT) * CUT) < 0.06

/** Half widths of the painted lines, metres (US practice: 4 and 6 inch lines). */
const HALF = [0, 0.06, 0.06, 0.18, 0.06, 0.18, 0.18, 0.09, 0.09, 0.06]

export function meshStreets(t: StreetTile, options: MeshOptions): StreetMesh {
  const { col: c, step, stepH } = t
  const { set, part } = options
  const far = set === 'far'
  const deck = set === 'deck'
  const bare = set === 'near' && step > 0.02
  const lift = far ? 0.03 : COAT
  const margin = part ? (65535 * PART_STEP - part[2]) / 2 : 0
  const e0 = part ? part[0] - t.east : 0
  const n0 = part ? part[1] - t.north : 0
  const pen = part ? new Pen(PART_STEP, e0 - margin, n0 - margin, false) : new Pen(step, 0, 0, deck)
  // A wide tile holds what has its middle in it, but here one single point of a thing decides which square draws it. Where that
  // point lies across the border of the file, the nearest square inside draws it: no other file has it.
  const wide = tileSize(5)
  const west = part ? ROOT_MIN + Math.floor((part[0] - ROOT_MIN) / wide) * wide - t.east : 0
  const south = part ? ROOT_MIN + Math.floor((part[1] - ROOT_MIN) / wide) * wide - t.north : 0
  const held = (v: number, from: number): number => Math.min(Math.max(v, from), from + wide - 0.01)
  const within = (x: number, y: number, m: number): boolean => {
    if (!part) return true
    const u = held(x, west) - e0
    const v = held(y, south) - n0
    return u >= -m && v >= -m && u < part[2] + m && v < part[2] + m
  }
  const inside: Inside = (x, y) => within(x, y, 0)

  const rim = new Line()
  const ends = new Ends()
  /** Kerb, walk and lawn beside a street of the wider city. */
  const roadside = (kerb: boolean, walk: boolean): void => {
    const j = rim.n >> 1
    const turn = Math.atan2(rim.nx[j]!, -rim.ny[j]!) / Math.PI
    pen.tint(146, 142, 134, Math.round((turn - Math.floor(turn)) * 254))
    if (kerb) sweep(pen, rim, KERB, 0.15)
    sweep(pen, rim, kerb ? (walk ? WALK : LAWN) : SHOULDER)
  }

  // Streets
  const pieces = c['piece.n']!.length
  const starts = new Uint32Array(pieces + 1)
  const lines = new Uint32Array(pieces + 1)
  for (let i = 0; i < pieces; i++) {
    starts[i + 1] = starts[i]! + c['piece.n']![i]!
    lines[i + 1] = lines[i]! + c['piece.lines']![i]!
  }
  const road = new Line()
  const left: number[] = []
  const right: number[] = []
  const dl: number[] = []
  const dr: number[] = []
  const reach = (i: number, m: number): boolean => {
    const k = starts[i]! + (c['piece.n']![i]! >> 1)
    return within(c['station.x']![k]! * step, c['station.y']![k]! * step, m)
  }
  const use = (i: number): boolean => !(far && c['piece.flags']![i]! & FLAG.minor) && reach(i, 0)
  const open = (i: number): void => {
    const a = starts[i]!
    const n = c['piece.n']![i]!
    read(road, t, 'station', a, n)
    for (let k = 0; k < n; k++) {
      left[k] = c['station.left']![a + k]! * 0.01
      right[k] = c['station.right']![a + k]! * 0.01
      dl[k] = (c['station.dl']![a + k]! - 128) * 0.01
      dr[k] = (c['station.dr']![a + k]! - 128) * 0.01
    }
    // Dashes and slabs run on from the street before.
    const phase = (c['piece.phase']?.[i] ?? 0) * 0.01
    for (let k = 0; k < n; k++) road.s[k]! += phase
    // The ends meet a junction area, or the next street, along a cross section given by its direction.
    const from = (c['piece.from']![i]! / 65536) * Math.PI * 2
    const to = (c['piece.to']![i]! / 65536) * Math.PI * 2
    road.nx[0] = Math.cos(from)
    road.ny[0] = Math.sin(from)
    road.nx[n - 1] = Math.cos(to)
    road.ny[n - 1] = Math.sin(to)
  }
  for (let i = 0; i < pieces; i++) {
    const flags = c['piece.flags']![i]!
    const drawn = use(i)
    if (!drawn && !(bare && reach(i, 220))) continue
    open(i)
    const n = road.n
    if (drawn) {
      const kind = c['piece.surface']![i]!
      const lw = c['piece.laneWidth']![i]! * 0.02 || 3.3
      const lane0 = (c['piece.lane0']![i]! - 32768) * 0.01
      const r = c['piece.r']![i]!
      const g = c['piece.g']![i]!
      const b = c['piece.b']![i]!
      const count = c['piece.laneCount']![i]!
      let p0 = -1
      let p1 = -1
      let p2 = -1
      let u0 = -1
      let u1 = -1
      for (let k = 0; k < n; k++) {
        const x = road.x[k]!
        const y = road.y[k]!
        const h = road.h[k]!
        const nx = road.nx[k]!
        const ny = road.ny[k]!
        const s = road.s[k]!
        const L = left[k]!
        const R = right[k]!
        const j = k < n - 1 ? k : k - 1
        const grade = (road.h[j + 1]! - road.h[j]!) / Math.max(road.s[j + 1]! - road.s[j]!, 0.1)
        // Normals of the left and right half from their fall to the side and the grade of the street
        const sl = -dl[k]! / Math.max(L, 0.5)
        const sr = dr[k]! / Math.max(R, 0.5)
        const ax = -sl * nx + grade * ny
        const ay = -sl * ny - grade * nx
        const al = Math.hypot(ax, ay, 1)
        const bx = -sr * nx + grade * ny
        const by = -sr * ny - grade * nx
        const bl = Math.hypot(bx, by, 1)
        pen.tint(r, g, b, count)
        const a0 = pen.corner(x - nx * L, y - ny * L, h + dl[k]!, kind, ax / al, ay / al, 1 / al, s, (-L - lane0) / lw)
        const a1 = far ? 0 : pen.corner(x, y, h, kind, (ax / al + bx / bl) / 2, (ay / al + by / bl) / 2, (1 / al + 1 / bl) / 2, s, -lane0 / lw)
        const a2 = pen.corner(x + nx * R, y + ny * R, h + dr[k]!, kind, bx / bl, by / bl, 1 / bl, s, (R - lane0) / lw)
        if (k) {
          if (far) pen.quad(p0, p2, a2, a0)
          else {
            pen.quad(p0, p1, a1, a0)
            pen.quad(p1, p2, a2, a1)
          }
        }
        p0 = a0
        p1 = a1
        p2 = a2
        if (deck) {
          pen.tint(140, 137, 130, 0)
          const b0 = pen.corner(x + nx * (R - 0.47), y + ny * (R - 0.47), h + dr[k]! - DEPTH, S.structure, 0, 0, -1, s, 5)
          const b1 = pen.corner(x - nx * (L - 0.47), y - ny * (L - 0.47), h + dl[k]! - DEPTH, S.structure, 0, 0, -1, s, 5 + L + R)
          if (k) pen.quad(u0, u1, b1, b0)
          u0 = b0
          u1 = b1
        }
      }
    }
    if (!bare || flags & FLAG.minor) continue
    for (const z of [0, 1]) {
      const sign = z ? 1 : -1
      const width = z ? right : left
      const fall = z ? dr : dl
      rim.clear()
      for (let q = 0; q < n; q++) {
        const k = z ? q : n - 1 - q
        rim.add(road.x[k]! + road.nx[k]! * width[k]! * sign, road.y[k]! + road.ny[k]! * width[k]! * sign, road.h[k]! + fall[k]!)
      }
      rim.measure()
      const kerb = (flags & (z ? FLAG.kerbRight : FLAG.kerbLeft)) > 0
      const walk = (flags & (z ? FLAG.walkRight : FLAG.walkLeft)) > 0
      for (const q of [0, n - 1]) {
        const k = z ? q : n - 1 - q
        rim.nx[q] = road.nx[k]! * sign
        rim.ny[q] = road.ny[k]! * sign
        ends.add(rim.x[q]!, rim.y[q]!, rim.nx[q]!, rim.ny[q]!, i * 2 + (k ? 1 : 0), (kerb ? 1 : 0) | (walk ? 2 : 0))
      }
      if (drawn) roadside(kerb, walk)
    }
  }

  // Areas
  const flat: number[] = []
  const high: number[] = []
  const begin: number[] = []
  /** Kerbs around a junction area of the wider city: one ring, corners a to b. */
  const border = (a: number, b: number, flags: number): void => {
    const m = b - a
    const px = (k: number): number => flat[(a + (k % m)) * 2]!
    const py = (k: number): number => flat[(a + (k % m)) * 2 + 1]!
    const kerbed = (flags & FLAG.kerbLeft) > 0
    const hit: number[] = []
    for (let k = 0; k < m; k++) hit.push(ends.find(px(k), py(k)))
    const cut = (k: number): boolean => {
      const p = hit[k % m]!
      const q = hit[(k + 1) % m]!
      return (p >= 0 && q >= 0 && ends.id[p] === ends.id[q]) || onGrid(t.east + px(k), t.east + px(k + 1)) || onGrid(t.north + py(k), t.north + py(k + 1))
    }
    let s = 0
    while (s < m && !cut(s)) s++
    if (s === m) {
      rim.clear()
      for (let k = 0; k <= m; k++) rim.add(px(k), py(k), high[a + (k % m)]!)
      rim.measure(true)
      roadside(kerbed, false)
      return
    }
    let from = s + 1
    for (let k = s + 1; k <= s + m; k++) {
      if (!cut(k)) continue
      if (k > from) {
        rim.clear()
        for (let q = from; q <= k; q++) rim.add(px(q), py(q), high[a + (q % m)]!)
        rim.measure()
        let any = 0
        let all = 3
        for (const [q, z] of [
          [0, hit[from % m]!],
          [rim.n - 1, hit[k % m]!],
        ] as const) {
          if (z < 0) continue
          rim.nx[q] = ends.nx[z]!
          rim.ny[q] = ends.ny[z]!
          any |= ends.side[z]! | 4
          all &= ends.side[z]!
        }
        roadside(any ? (any & 1) > 0 : kerbed, any > 0 && (all & 2) > 0)
      }
      from = k + 1
    }
  }
  let ring = 0
  let v = 0
  for (let i = 0; i < c['poly.rings']!.length; i++) {
    const rings = c['poly.rings']![i]!
    const first = v
    begin.length = 0
    for (let k = 0; k < rings; k++) {
      begin.push(v - first)
      v += c['ring.n']![ring++]!
    }
    const flags = c['poly.flags']![i]!
    if (far && flags & FLAG.minor) continue
    if (!inside(c['vertex.x']![first]! * step, c['vertex.y']![first]! * step)) continue
    const n = v - first
    flat.length = 0
    high.length = 0
    for (let k = first; k < v; k++) {
      flat.push(c['vertex.x']![k]! * step, c['vertex.y']![k]! * step)
      high.push(c['vertex.h']![k]! * stepH)
    }
    const tris = earcut(flat, rings > 1 ? begin.slice(1) : undefined, 2)
    const nx = new Float64Array(n)
    const ny = new Float64Array(n)
    const nh = new Float64Array(n)
    for (let k = 0; k < tris.length; k += 3) {
      const a = tris[k]!
      let b = tris[k + 1]!
      let d = tris[k + 2]!
      const ux = flat[b * 2]! - flat[a * 2]!
      const uy = flat[b * 2 + 1]! - flat[a * 2 + 1]!
      const uh = high[b]! - high[a]!
      const wx = flat[d * 2]! - flat[a * 2]!
      const wy = flat[d * 2 + 1]! - flat[a * 2 + 1]!
      const wh = high[d]! - high[a]!
      const area = ux * wy - uy * wx
      const f = area < 0 ? -1 : 1
      if (area < 0) {
        // Keep every triangle counter-clockwise seen from above.
        tris[k + 1] = d
        tris[k + 2] = b
        ;[b, d] = [d, b]
      }
      for (const q of [a, b, d]) {
        nx[q] = nx[q]! + (uy * wh - uh * wy) * f
        ny[q] = ny[q]! + (uh * wx - ux * wh) * f
        nh[q] = nh[q]! + area * f
      }
    }
    const kind = c['poly.surface']![i]!
    const base = pen.n
    pen.tint(c['poly.r']![i]!, c['poly.g']![i]!, c['poly.b']![i]!, kind < 2 ? 0 : c['poly.angle']![i]!)
    for (let k = 0; k < n; k++) {
      const l = nh[k]! > 0 ? Math.hypot(nx[k]!, ny[k]!, nh[k]!) : 0
      pen.corner(flat[k * 2]!, flat[k * 2 + 1]!, high[k]!, kind, l ? nx[k]! / l : 0, l ? ny[k]! / l : 0, l ? nh[k]! / l : 1, 0, 0)
    }
    for (let k = 0; k < tris.length; k += 3) pen.tri(base + tris[k]!, base + tris[k + 1]!, base + tris[k + 2]!)
    if (deck) {
      pen.tint(140, 137, 130, 0)
      const under = pen.n
      for (let k = 0; k < n; k++) pen.corner(flat[k * 2]!, flat[k * 2 + 1]!, high[k]! - DEPTH, S.structure, 0, 0, -1, 0, 5)
      for (let k = 0; k < tris.length; k += 3) pen.tri(under + tris[k]!, under + tris[k + 2]!, under + tris[k + 1]!)
    }
    if (bare && !(flags & FLAG.minor)) for (let k = 0; k < rings; k++) border(begin[k]!, k + 1 < rings ? begin[k + 1]! : n, flags)
  }

  let edge = pen.n
  if (!far) {
    aprons(t, pen, inside)
    edge = pen.n
    kerbs(t, pen, inside)
    piers(t, pen)
    poles(t, pen)
  }
  tracks(t, pen, set, inside, false, lift)

  const paint = pen.k
  const painted = pen.n
  // Lane lines
  const work = new Line()
  const at: number[] = []
  for (let i = 0; i < pieces; i++) {
    if (lines[i + 1] === lines[i] || !use(i)) continue
    open(i)
    const n = road.n
    const s0 = road.s[0]!
    const length = road.s[n - 1]! - s0
    const taper = Math.min(28, length * 0.4)
    // Extra stations where the taper ends, so that a line turns there and not at the next survey point.
    at.length = 0
    for (let k = 0; k < n; k++) at.push(road.s[k]! - s0)
    for (const q of [taper, length - taper]) if (length > 6 && !at.some((z) => Math.abs(z - q) < 0.5)) at.push(q)
    at.sort((a, b) => a - b)
    for (let l = lines[i]!; l < lines[i + 1]!; l++) {
      const kind = c['line.kind']![l]!
      const a = (c['line.a']![l]! - 32768) * 0.01
      const m = (c['line.m']![l]! - 32768) * 0.01
      const b = (c['line.b']![l]! - 32768) * 0.01
      let j = 0
      work.clear()
      for (let k = 0; k < at.length; k++) {
        const s = at[k]!
        while (j < n - 2 && road.s[j + 1]! - s0 < s) j++
        const f = Math.min(1, Math.max(0, (s + s0 - road.s[j]!) / Math.max(road.s[j + 1]! - road.s[j]!, 1e-6)))
        const mix = (q: ArrayLike<number>): number => q[j]! * (1 - f) + q[j + 1]! * f
        const o = s < taper ? a + ((m - a) * s) / taper : s > length - taper ? b + ((m - b) * (length - s)) / taper : m
        const nx = mix(road.nx)
        const ny = mix(road.ny)
        work.add(mix(road.x) + nx * o, mix(road.y) + ny * o, mix(road.h) + (o < 0 ? (mix(dl) * -o) / Math.max(mix(left), 0.5) : (mix(dr) * o) / Math.max(mix(right), 0.5)))
        work.nx[k] = nx
        work.ny[k] = ny
        work.s[k] = s + s0
      }
      strip(pen, work, HALF[kind] ?? 0.06, kind, 0, lift)
    }
  }
  tracks(t, pen, set, inside, true, lift)
  marks(t, pen, far, inside, lift)
  if (!far) pen.drape(bare ? 0 : edge, painted, paint)
  const mesh = pen.done(t, paint)
  if (options.square) sortSquares(mesh, options.square)
  return mesh
}

/** Ground beside the paving, sloping under the terrain so that no gap shows between the two. */
function aprons(t: StreetTile, pen: Pen, inside: Inside): void {
  const count = t.col['apron.n']!
  const drop = t.col['apron.drop']!
  const l = new Line()
  let at = 0
  pen.tint(0, 0, 0, 0)
  for (let i = 0; i < count.length; i++) {
    const n = count[i]!
    const first = at
    at += n
    if (!inside(t.col['apron.x']![first]! * t.step, t.col['apron.y']![first]! * t.step)) continue
    read(l, t, 'apron', first, n)
    let a = -1
    let b = -1
    for (let k = 0; k < n; k++) {
      const p = pen.corner(l.x[k]!, l.y[k]!, l.h[k]!, S.apron, 0, 0, 1, 0, 0)
      const q = pen.corner(l.x[k]! + l.nx[k]! * 0.8, l.y[k]! + l.ny[k]! * 0.8, l.h[k]! - (drop[first + k]! * 0.02 - 1), S.apron, 0, 0, 1, 0, 1)
      if (k) pen.quad(a, b, q, p)
      a = p
      b = q
    }
  }
}

/** Kerbs, lowered at driveways and ramps, and on bridges the barriers. */
function kerbs(t: StreetTile, pen: Pen, inside: Inside): void {
  const count = t.col['kerb.n']!
  const l = new Line()
  const rise: number[] = []
  let at = 0
  for (let i = 0; i < count.length; i++) {
    const n = count[i]!
    const first = at
    at += n
    if (!inside(t.col['kerb.x']![first]! * t.step, t.col['kerb.y']![first]! * t.step)) continue
    read(l, t, 'kerb', first, n)
    const flags = t.col['kerb.flags']![i]!
    if (flags & 6) {
      pen.tint(148, 145, 138, 0)
      sweep(pen, l, flags & 2 ? BARRIER : MEDIAN)
      continue
    }
    for (let k = 0; k < n; k++) rise[k] = t.col['kerb.rise']![first + k]! * (flags & 8 ? 0.04 : 0.01)
    if (!(flags & 8)) dense(l, 6, rise)
    pen.tint(0, 0, 0, 0)
    // Outside downtown the ground is only known every four metres, and the bank begins further back.
    sweep(pen, l, flags & 8 ? abutment(t.step > 0.02 ? 9 : 2.6) : flags & 16 ? SLIM : KERB, rise)
  }
}

/** Ring by ring: radius and height above the foot. The base is a cast iron skirt, the shaft tapers to a cap. */
const POLE = [
  [0.31, 0],
  [0.31, 0.12],
  [0.25, 0.16],
  [0.21, 0.78],
  [0.24, 0.84],
  [0.24, 0.94],
  [0.115, 1.0],
] as const

/** Poles of the trolley line, and the roofs on posts at its stops. */
function poles(t: StreetTile, pen: Pen): void {
  const c = t.col
  for (let i = 0; i < c['pole.x']!.length; i++) {
    const x = c['pole.x']![i]! * t.step
    const y = c['pole.y']![i]! * t.step
    const h = c['pole.h']![i]! * t.stepH
    const turn = (c['pole.angle']![i]! / 127) * Math.PI
    pen.tint(74, 104, 96, 0)
    if (c['pole.kind']![i] === 1) {
      shelter(pen, x, y, h, turn)
      continue
    }
    const top = c['pole.tall']![i]! * 0.05
    const rings = [...POLE, [0.07, top - 0.06], [0.1, top - 0.03], [0.02, top + 0.06]] as const
    for (let k = 1; k < rings.length; k++) {
      const [r0, z0] = rings[k - 1]!
      const [r1, z1] = rings[k]!
      const l = Math.hypot(r0 - r1, z1 - z0)
      for (let a = 0; a < 8; a++) {
        const at = (u: number, r: number, z: number): number => {
          const cos = Math.cos(turn + (u * Math.PI) / 4)
          const sin = Math.sin(turn + (u * Math.PI) / 4)
          const f = (z1 - z0) / l
          return pen.corner(x + cos * r, y + sin * r, h + z, S.steel, cos * f, sin * f, (r0 - r1) / l, z, u)
        }
        pen.quad(at(a, r0, z0), at(a + 1, r0, z0), at(a + 1, r1, z1), at(a, r1, z1))
      }
    }
  }
}

/** Waiting place: six posts and a hipped roof of dark sheet metal, 7.2 by 2.6 m. */
function shelter(pen: Pen, x: number, y: number, h: number, turn: number): void {
  const cos = Math.cos(turn)
  const sin = Math.sin(turn)
  const put = (u: number, v: number, z: number, nu: number, nv: number, nz: number, s = 0, q = 0): number => pen.corner(x + u * cos - v * sin, y + u * sin + v * cos, h + z, S.steel, nu * cos - nv * sin, nu * sin + nv * cos, nz, s, q)
  const wall = (u0: number, v0: number, u1: number, v1: number, z0: number, z1: number): void => {
    const l = Math.hypot(u1 - u0, v1 - v0)
    const nu = (v1 - v0) / l
    const nv = -(u1 - u0) / l
    pen.quad(put(u0, v0, z0, nu, nv, 0), put(u1, v1, z0, nu, nv, 0), put(u1, v1, z1, nu, nv, 0), put(u0, v0, z1, nu, nv, 0))
  }
  const box = (u0: number, v0: number, u1: number, v1: number, z0: number, z1: number): void => {
    wall(u0, v0, u1, v0, z0, z1)
    wall(u1, v0, u1, v1, z0, z1)
    wall(u1, v1, u0, v1, z0, z1)
    wall(u0, v1, u0, v0, z0, z1)
  }
  for (const u of [-3.1, 0, 3.1]) for (const v of [-0.95, 0.95]) box(u - 0.06, v - 0.06, u + 0.06, v + 0.06, -0.1, 2.75)
  box(-1.5, 0.45, 1.5, 0.85, 0.4, 0.46) // a bench
  pen.quad(put(-1.5, 0.45, 0.46, 0, 0, 1), put(1.5, 0.45, 0.46, 0, 0, 1), put(1.5, 0.85, 0.46, 0, 0, 1), put(-1.5, 0.85, 0.46, 0, 0, 1))
  pen.tint(46, 54, 55, 0)
  const U = 3.7
  const V = 1.55
  const eave = 2.75
  const ridge = 3.75
  const f = 1 / Math.hypot(ridge - eave - 0.12, V)
  const up = V * f
  const out = (ridge - eave - 0.12) * f
  box(-U, -V, U, V, eave, eave + 0.12)
  pen.quad(put(-U, V, eave, 0, 0, -1), put(U, V, eave, 0, 0, -1), put(U, -V, eave, 0, 0, -1), put(-U, -V, eave, 0, 0, -1))
  const e = eave + 0.12
  pen.quad(put(-U, -V, e, 0, -out, up), put(U, -V, e, 0, -out, up), put(U - V, 0, ridge, 0, -out, up), put(-U + V, 0, ridge, 0, -out, up))
  pen.quad(put(U, V, e, 0, out, up), put(-U, V, e, 0, out, up), put(-U + V, 0, ridge, 0, out, up), put(U - V, 0, ridge, 0, out, up))
  pen.tri(put(U, -V, e, out, 0, up), put(U, V, e, out, 0, up), put(U - V, 0, ridge, out, 0, up))
  pen.tri(put(-U, V, e, -out, 0, up), put(-U, -V, e, -out, 0, up), put(-U + V, 0, ridge, -out, 0, up))
}

/** Rows of columns under a cap beam. */
function piers(t: StreetTile, pen: Pen): void {
  const c = t.col
  pen.tint(142, 139, 132, 0)
  for (let i = 0; i < c['pier.x']!.length; i++) {
    const x = c['pier.x']![i]! * t.step
    const y = c['pier.y']![i]! * t.step
    const h = c['pier.h']![i]! * t.stepH
    const top = c['pier.top']![i]! * t.stepH
    const half = c['pier.size']![i]! * 0.1
    const turn = (c['pier.angle']![i]! / 254) * Math.PI
    const ux = Math.cos(turn)
    const uy = Math.sin(turn)
    // Cap beam: four sides and the underside
    for (const [nx, ny, out, wide] of [
      [ux, uy, half, 0.6],
      [-uy, ux, 0.6, half],
      [-ux, -uy, half, 0.6],
      [uy, -ux, 0.6, half],
    ] as const) {
      const a = pen.corner(x + nx * out + ny * wide, y + ny * out - nx * wide, top - 1.1, S.structure, nx, ny, 0, 0, 1.1)
      pen.corner(x + nx * out - ny * wide, y + ny * out + nx * wide, top - 1.1, S.structure, nx, ny, 0, 2 * wide, 1.1)
      pen.corner(x + nx * out - ny * wide, y + ny * out + nx * wide, top, S.structure, nx, ny, 0, 2 * wide, 0)
      pen.corner(x + nx * out + ny * wide, y + ny * out - nx * wide, top, S.structure, nx, ny, 0, 0, 0)
      pen.quad(a, a + 1, a + 2, a + 3)
    }
    const d = pen.corner(x + ux * half - uy * 0.6, y + uy * half + ux * 0.6, top - 1.1, S.structure, 0, 0, -1, 0, 5)
    pen.corner(x + ux * half + uy * 0.6, y + uy * half - ux * 0.6, top - 1.1, S.structure, 0, 0, -1, 0, 5)
    pen.corner(x - ux * half + uy * 0.6, y - uy * half - ux * 0.6, top - 1.1, S.structure, 0, 0, -1, 0, 5)
    pen.corner(x - ux * half - uy * 0.6, y - uy * half + ux * 0.6, top - 1.1, S.structure, 0, 0, -1, 0, 5)
    pen.quad(d, d + 1, d + 2, d + 3)
    const count = half > 5.5 ? 3 : half > 2.6 ? 2 : 1
    for (let k = 0; k < count; k++) {
      const o = count === 1 ? 0 : ((2 * k) / (count - 1) - 1) * (half - 1.1)
      const first = pen.n
      for (let j = 0; j <= 10; j++) {
        const nx = Math.cos((j / 10) * Math.PI * 2)
        const ny = Math.sin((j / 10) * Math.PI * 2)
        pen.corner(x + ux * o + nx * 0.5, y + uy * o + ny * 0.5, h, S.structure, nx, ny, 0, j * 0.31, top - h)
        pen.corner(x + ux * o + nx * 0.5, y + uy * o + ny * 0.5, top - 1.05, S.structure, nx, ny, 0, j * 0.31, 1.05)
        if (j) pen.quad(first + 2 * j - 2, first + 2 * j, first + 2 * j + 1, first + 2 * j - 1)
      }
    }
  }
}

/** Ballast and rails, or on the second call the ties and the rails set into streets. */
function tracks(t: StreetTile, pen: Pen, set: MeshOptions['set'], inside: Inside, paint: boolean, lift: number): void {
  const count = t.col['track.n']!
  const l = new Line()
  const tilt: number[] = []
  let at = 0
  for (let i = 0; i < count.length; i++) {
    const n = count[i]!
    const first = at
    at += n
    if (!inside(t.col['track.x']![first]! * t.step, t.col['track.y']![first]! * t.step)) continue
    const kind = t.col['track.kind']![i]!
    const street = kind === TRACK.street || kind === TRACK.crossing
    if (!paint && street) continue
    read(l, t, 'track', first, n)
    if (paint) {
      if (set === 'far') strip(pen, l, 0.84, MARK.rails, 0, lift)
      else if (street) {
        for (let k = 0; k < n; k++) tilt[k] = (t.col['track.tilt']![first + k]! - 128) * 0.005
        dense(l, 6, tilt)
        strip(pen, l, 1.35, MARK.inlaid, kind === TRACK.crossing ? 1 : 0, lift, tilt)
      }
      else strip(pen, l, 1.36, MARK.ties, 0, 0.004)
      continue
    }
    const faces = kind === TRACK.bridge ? GIRDER : (BED[kind] ?? BED[TRACK.yard]!)
    // Limestone on the main lines, oil and cinders in the yards
    if (kind === TRACK.yard) pen.tint(106, 100, 91, 0)
    else pen.tint(126, 121, 112, 0)
    sweep(pen, l, set === 'far' ? faces.slice(0, 1) : faces)
    if (set !== 'far') sweep(pen, l, RAILS)
  }
}

/** Crosswalks, stop bars, arrows, stalls: short strips that carry their own pattern. */
function marks(t: StreetTile, pen: Pen, far: boolean, inside: Inside, lift: number): void {
  const count = t.col['mark.n']!
  const l = new Line()
  let at = 0
  for (let i = 0; i < count.length; i++) {
    const n = count[i]!
    const first = at
    at += n
    const kind = t.col['mark.kind']![i]!
    if (far && kind >= MARK.stalls) continue
    if (!inside(t.col['mark.x']![first]! * t.step, t.col['mark.y']![first]! * t.step)) continue
    if (kind === MARK.stalls) {
      stalls(t, pen, first, n, t.col['mark.param']![i]!, lift)
      continue
    }
    read(l, t, 'mark', first, n)
    if (!far) dense(l, 3)
    strip(pen, l, t.col['mark.width']![i]! * 0.025, kind, t.col['mark.param']![i]!, lift + 0.004)
  }
}

/** A row of parking stalls. The last point tells how far and which way the lines reach from the middle of the row. */
function stalls(t: StreetTile, pen: Pen, first: number, n: number, param: number, lift: number): void {
  const x = (k: number): number => t.col['mark.x']![first + k]! * t.step
  const y = (k: number): number => t.col['mark.y']![first + k]! * t.step
  const h = (k: number): number => t.col['mark.h']![first + k]! * t.stepH
  const zx = x(n - 1) - x(0)
  const zy = y(n - 1) - y(0)
  const zh = h(n - 1) - h(0)
  const length = Math.hypot(x(n - 2) - x(0), y(n - 2) - y(0)) || 1
  const ux = (x(n - 2) - x(0)) / length
  const uy = (y(n - 2) - y(0)) / length
  const half = Math.abs(ux * zy - uy * zx)
  // Metres along are given in stalls of 2.75 m, so that the first and last line fall on the ends.
  const scale = ((param & 63) * 2.75) / length
  pen.tint(Math.round(Math.sqrt(half / 8) * 255), param, 255, 255)
  let a = -1
  let b = -1
  for (let k = 0; k < n - 1; k++) {
    const s = Math.hypot(x(k) - x(0), y(k) - y(0)) * scale + 0.05
    const c = pen.corner(x(k) - zx, y(k) - zy, h(k) - zh + lift, PAINT + MARK.stalls, ux, uy, 0, s, -half)
    const d = pen.corner(x(k) + zx, y(k) + zy, h(k) + zh + lift, PAINT + MARK.stalls, ux, uy, 0, s, half)
    if (k) {
      if (ux * zy - uy * zx < 0) pen.quad(a, b, d, c)
      else pen.quad(b, a, c, d)
    }
    a = c
    b = d
  }
}
