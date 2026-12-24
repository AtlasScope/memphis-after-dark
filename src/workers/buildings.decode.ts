/**
 * Building tiles: decoding and meshing. The file layout is documented in docs/DATA.md and written
 * by pipeline/buildings.py. Everything here also runs in Node for tests.
 */
import earcut from 'earcut'

/** Texels of per-building data the facade shader reads. */
export const BUILDING_TEXELS = 4
export const BUILDING_TEX_WIDTH = 1024

export interface BuildingTile {
  count: number
  /** Per building: base height and top height, quantised like terrain. */
  base: Uint16Array
  top: Uint16Array
  style: Uint8Array
  use: Uint8Array
  color: Uint8Array // rgb
  trim: Uint8Array // rgb
  floorH: Uint8Array // decimetres
  bay: Uint8Array // decimetres between window centres
  winW: Uint8Array // window share of a bay, 0..255
  winH: Uint8Array // window share of a storey, 0..255
  ground: Uint8Array // ground floor treatment
  flags: Uint8Array
  polyCount: Uint8Array
  roofCount: Uint8Array
  /** In far tiles, the near tile that owns the building: x | y << 2. */
  cell: Uint8Array
  polyZ0: Uint16Array
  polyZ1: Uint16Array
  polyFlags: Uint8Array
  polyRings: Uint8Array
  ringSize: Uint16Array
  px: Uint16Array
  py: Uint16Array
  roof: Uint16Array // cx cy halfLength halfWidth angle eave ridge type|hip<<8
}

export interface BuildingMesh {
  /** x, y (up, quantised), z, building id */
  position: Uint16Array
  /** distance along the wall and wall length, 1/32 m */
  wall: Uint16Array
  /** octahedral normal x, z; surface kind; owning near tile */
  info: Int8Array
  index: Uint32Array
  data: Uint8Array
  dataHeight: number
  minZ: number
  maxZ: number
  count: number
}

export const POLY_ROOF = 1 // draw a flat roof on top
export const POLY_PARAPET = 2
export const KIND_WALL = 0
export const KIND_FLAT = 1
export const KIND_PITCHED = 2
export const KIND_INNER = 3 // inside of a parapet

class Reader {
  at = 0
  constructor(
    private bytes: Uint8Array,
    private view: DataView,
  ) {}
  u32(): number {
    const v = this.view.getUint32(this.at, true)
    this.at += 4
    return v
  }
  u8(n: number): Uint8Array {
    const a = this.bytes.slice(this.at, this.at + n)
    this.at += n
    return a
  }
  /** Delta coded, zig-zag, byte planes. */
  delta(n: number): Uint16Array {
    const out = new Uint16Array(n)
    let v = 0
    for (let i = 0; i < n; i++) {
      const u = this.bytes[this.at + i]! | (this.bytes[this.at + n + i]! << 8)
      v = (v + ((u >>> 1) ^ -(u & 1))) & 0xffff
      out[i] = v
    }
    this.at += 2 * n
    return out
  }
  /** Plain values in byte planes. */
  u16(n: number): Uint16Array {
    const out = new Uint16Array(n)
    for (let i = 0; i < n; i++) out[i] = this.bytes[this.at + i]! | (this.bytes[this.at + n + i]! << 8)
    this.at += 2 * n
    return out
  }
}

export function decodeBuildings(buffer: ArrayBuffer): BuildingTile {
  const r = new Reader(new Uint8Array(buffer), new DataView(buffer))
  if (r.u32() !== 0x4244414d) throw new Error('Not a building tile')
  const count = r.u32()
  const polys = r.u32()
  const rings = r.u32()
  const verts = r.u32()
  const roofs = r.u32()
  return {
    count,
    base: r.u16(count),
    top: r.u16(count),
    style: r.u8(count),
    use: r.u8(count),
    color: r.u8(count * 3),
    trim: r.u8(count * 3),
    floorH: r.u8(count),
    bay: r.u8(count),
    winW: r.u8(count),
    winH: r.u8(count),
    ground: r.u8(count),
    flags: r.u8(count),
    polyCount: r.u8(count),
    roofCount: r.u8(count),
    cell: r.u8(count),
    polyZ0: r.u16(polys),
    polyZ1: r.u16(polys),
    polyFlags: r.u8(polys),
    polyRings: r.u8(polys),
    ringSize: r.u16(rings),
    px: r.delta(verts),
    py: r.delta(verts),
    roof: r.u16(roofs * 8),
  }
}

class Grow {
  position = new Uint16Array(4 * 4096)
  wall = new Uint16Array(2 * 4096)
  info = new Int8Array(4 * 4096)
  index = new Uint32Array(3 * 8192)
  v = 0
  i = 0
  cell = 0
  vertex(x: number, y: number, z: number, id: number, u: number, len: number, nx: number, nz: number, kind: number): number {
    if ((this.v + 1) * 4 > this.position.length) {
      const grow = <T extends Uint16Array | Int8Array>(a: T, make: (n: number) => T): T => {
        const b = make(a.length * 2)
        b.set(a)
        return b
      }
      this.position = grow(this.position, (n) => new Uint16Array(n))
      this.wall = grow(this.wall, (n) => new Uint16Array(n))
      this.info = grow(this.info, (n) => new Int8Array(n))
    }
    const v = this.v++
    this.position[v * 4] = x
    this.position[v * 4 + 1] = y
    this.position[v * 4 + 2] = z
    this.position[v * 4 + 3] = id
    this.wall[v * 2] = Math.min(65535, Math.round(u * 32))
    this.wall[v * 2 + 1] = Math.min(65535, Math.round(len * 32))
    this.info[v * 4] = nx
    this.info[v * 4 + 1] = nz
    this.info[v * 4 + 2] = kind
    this.info[v * 4 + 3] = this.cell
    return v
  }
  tri(a: number, b: number, c: number): void {
    if (this.i + 3 > this.index.length) {
      const b2 = new Uint32Array(this.index.length * 2)
      b2.set(this.index)
      this.index = b2
    }
    this.index[this.i++] = a
    this.index[this.i++] = b
    this.index[this.i++] = c
  }
}

/** Octahedral code for a unit normal with y up. */
function oct(x: number, y: number, z: number): [number, number] {
  const s = Math.abs(x) + Math.abs(y) + Math.abs(z)
  return [Math.round((x / s) * 127), Math.round((z / s) * 127)]
}

/**
 * Turns a decoded tile into one mesh. `unit` is metres per quantised horizontal step.
 * With `limit`, only the first buildings are meshed; files are sorted by prominence.
 */
export function meshBuildings(t: BuildingTile, unit: number, limit = Infinity, parapets = true): BuildingMesh {
  const g = new Grow()
  const n = Math.min(t.count, limit)
  const ZU = 0.02
  let poly = 0
  let ring = 0
  let vert = 0
  let roof = 0
  let minZ = Infinity
  let maxZ = -Infinity
  for (let b = 0; b < n; b++) {
    minZ = Math.min(minZ, t.base[b]!)
    maxZ = Math.max(maxZ, t.top[b]!)
    g.cell = t.cell[b]!
    for (let p = 0; p < t.polyCount[b]!; p++, poly++) {
      const z0 = t.polyZ0[poly]!
      const z1 = t.polyZ1[poly]!
      const flags = t.polyFlags[poly]!
      const flat: number[] = []
      const holes: number[] = []
      const lip = parapets && flags & POLY_PARAPET ? Math.round(0.9 / ZU) : 0
      const firstRoof = g.v
      const start = vert
      for (let r = 0; r < t.polyRings[poly]!; r++, ring++) {
        const m = t.ringSize[ring]!
        if (r > 0) holes.push(flat.length / 2)
        for (let i = 0; i < m; i++) flat.push(t.px[vert + i]!, t.py[vert + i]!)
        vert += m
      }
      // Roof first so its vertices are contiguous.
      if (flags & POLY_ROOF) {
        const k = lip ? KIND_FLAT : KIND_FLAT
        for (let i = 0; i < flat.length; i += 2) g.vertex(flat[i]!, z1, flat[i + 1]!, b, 0, 0, 0, 0, k)
        const tris = earcut(flat, holes.length ? holes : undefined)
        for (let i = 0; i < tris.length; i += 3) g.tri(firstRoof + tris[i]!, firstRoof + tris[i + 1]!, firstRoof + tris[i + 2]!)
      }
      let at = 0
      const sizes: number[] = []
      for (let r = 0, a = start; a < vert; r++) {
        const m = t.ringSize[ring - t.polyRings[poly]! + r]!
        sizes.push(m)
        a += m
      }
      for (const m of sizes) {
        for (let i = 0; i < m; i++) {
          const j = (i + 1) % m
          const x0 = flat[(at + i) * 2]!
          const y0 = flat[(at + i) * 2 + 1]!
          const x1 = flat[(at + j) * 2]!
          const y1 = flat[(at + j) * 2 + 1]!
          const dx = (x1 - x0) * unit
          const dy = (y1 - y0) * unit
          const len = Math.hypot(dx, dy)
          if (len < 0.05) continue
          // Outer rings run counter-clockwise in east/north, so outward is (dy, -dx).
          const [ox, oz] = oct(dy / len, 0, dx / len)
          const top = z1 + lip
          const a0 = g.vertex(x0, z0, y0, b, 0, len, ox, oz, KIND_WALL)
          g.vertex(x1, z0, y1, b, len, len, ox, oz, KIND_WALL)
          g.vertex(x1, top, y1, b, len, len, ox, oz, KIND_WALL)
          g.vertex(x0, top, y0, b, 0, len, ox, oz, KIND_WALL)
          g.tri(a0, a0 + 1, a0 + 2)
          g.tri(a0, a0 + 2, a0 + 3)
          if (lip) {
            // Inner face and coping, 30 cm in from the wall.
            const w = 0.3 / unit / len
            const ix = -dy * w
            const iy = dx * w
            const b0 = g.vertex(x0, top, y0, b, 0, len, 0, 0, KIND_INNER)
            g.vertex(x1, top, y1, b, len, len, 0, 0, KIND_INNER)
            g.vertex(x1 + ix, top, y1 + iy, b, len, len, 0, 0, KIND_INNER)
            g.vertex(x0 + ix, top, y0 + iy, b, 0, len, 0, 0, KIND_INNER)
            g.tri(b0, b0 + 1, b0 + 2)
            g.tri(b0, b0 + 2, b0 + 3)
            const c0 = g.vertex(x1 + ix, z1, y1 + iy, b, 0, len, -ox, -oz, KIND_INNER)
            g.vertex(x0 + ix, z1, y0 + iy, b, len, len, -ox, -oz, KIND_INNER)
            g.vertex(x0 + ix, top, y0 + iy, b, len, len, -ox, -oz, KIND_INNER)
            g.vertex(x1 + ix, top, y1 + iy, b, 0, len, -ox, -oz, KIND_INNER)
            g.tri(c0, c0 + 1, c0 + 2)
            g.tri(c0, c0 + 2, c0 + 3)
          }
        }
        at += m
      }
    }
    for (let k = 0; k < t.roofCount[b]!; k++, roof++) {
      const o = roof * 8
      pitchedRoof(g, t.roof, o, b, unit, ZU)
    }
  }
  const height = Math.max(1, Math.ceil((n * BUILDING_TEXELS) / BUILDING_TEX_WIDTH))
  const data = new Uint8Array(BUILDING_TEX_WIDTH * height * 4)
  for (let b = 0; b < n; b++) {
    const o = b * BUILDING_TEXELS * 4
    data.set(
      [
        t.base[b]! & 255,
        t.base[b]! >> 8,
        t.top[b]! & 255,
        t.top[b]! >> 8,
        t.color[b * 3]!,
        t.color[b * 3 + 1]!,
        t.color[b * 3 + 2]!,
        t.style[b]!,
        t.floorH[b]!,
        t.bay[b]!,
        t.winW[b]!,
        t.winH[b]!,
        t.use[b]!,
        t.ground[b]!,
        t.flags[b]!,
        Math.round((t.trim[b * 3]! * 2 + t.trim[b * 3 + 1]! * 5 + t.trim[b * 3 + 2]!) / 8),
      ],
      o,
    )
  }
  return {
    position: g.position.slice(0, g.v * 4),
    wall: g.wall.slice(0, g.v * 2),
    info: g.info.slice(0, g.v * 4),
    index: g.index.slice(0, g.i),
    data,
    dataHeight: height,
    minZ: minZ * ZU - 40,
    maxZ: maxZ * ZU - 40 + 1,
    count: n,
  }
}

/** Gable, hip, pyramid or shed roof over a rectangle, with a small overhang and a soffit edge. */
function pitchedRoof(g: Grow, a: Uint16Array, o: number, id: number, unit: number, ZU: number): void {
  const cx = a[o]!
  const cy = a[o + 1]!
  const over = 0.45 / unit
  const hl = a[o + 2]! + over
  const hw = a[o + 3]! + over
  const ang = (a[o + 4]! / 65535) * Math.PI
  const ridge = a[o + 6]!
  const type = a[o + 7]! & 255
  const hip = (a[o + 7]! >> 8) / 255
  const rise = Math.max(1, ridge - a[o + 5]!)
  const eave = a[o + 5]! - Math.round((rise * over) / Math.max(1, a[o + 3]!))
  const ux = Math.cos(ang)
  const uy = Math.sin(ang)
  const at = (l: number, w: number): [number, number] => [
    Math.max(0, Math.min(65535, Math.round(cx + ux * l - uy * w))),
    Math.max(0, Math.min(65535, Math.round(cy + uy * l + ux * w))),
  ]
  const kind = KIND_PITCHED
  const slope = (nl: number, nw: number, run: number, h: number) => {
    // Normal of a plane rising by h metres over run metres away from direction (nl, nw).
    const m = Math.hypot(run, h)
    const s = h / m
    const c = run / m
    const ex = (ux * nl - uy * nw) * s
    const en = (uy * nl + ux * nw) * s
    return oct(ex, c, -en)
  }
  const quad = (p: [number, number, number][], nrm: [number, number], u: number, k = kind) => {
    const s = g.v
    p.forEach((q, i) => {
      const [x, y] = at(q[0], q[1])
      g.vertex(x, q[2], y, id, i === 0 || i === 3 ? 0 : u, u, nrm[0], nrm[1], k)
    })
    g.tri(s, s + 1, s + 2)
    if (p.length === 4) g.tri(s, s + 2, s + 3)
  }
  const W = hw * unit
  const h = (ridge - eave) * ZU
  const len = 2 * hl * unit
  if (type === 3) {
    // Shed: one plane rising towards +w.
    quad(
      [
        [-hl, -hw, eave],
        [hl, -hw, eave],
        [hl, hw, ridge],
        [-hl, hw, ridge],
      ],
      slope(0, -1, 2 * W, h),
      len,
    )
    return
  }
  const inset = type === 1 ? hl * hip : 0
  const rl = Math.max(0, hl - inset)
  quad(
    [
      [-hl, -hw, eave],
      [hl, -hw, eave],
      [rl, 0, ridge],
      [-rl, 0, ridge],
    ],
    slope(0, -1, W, h),
    len,
  )
  quad(
    [
      [hl, hw, eave],
      [-hl, hw, eave],
      [-rl, 0, ridge],
      [rl, 0, ridge],
    ],
    slope(0, 1, W, h),
    len,
  )
  if (type === 1) {
    const run = Math.max(0.1, inset * unit)
    quad(
      [
        [hl, -hw, eave],
        [hl, hw, eave],
        [rl, 0, ridge],
      ],
      slope(1, 0, run, h),
      2 * W,
    )
    quad(
      [
        [-hl, hw, eave],
        [-hl, -hw, eave],
        [-rl, 0, ridge],
      ],
      slope(-1, 0, run, h),
      2 * W,
    )
  } else {
    // Gable ends are wall, set back under the overhang.
    const il = hl - over
    const iw = hw - over
    const e0 = a[o + 5]!
    const nx1 = oct(ux, 0, -uy)
    const nx0 = oct(-ux, 0, uy)
    quad(
      [
        [il, -iw, e0],
        [il, iw, e0],
        [il, 0, ridge - 3],
      ],
      nx1,
      2 * W,
      KIND_WALL,
    )
    quad(
      [
        [-il, iw, e0],
        [-il, -iw, e0],
        [-il, 0, ridge - 3],
      ],
      nx0,
      2 * W,
      KIND_WALL,
    )
  }
}
