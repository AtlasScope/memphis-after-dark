/**
 * Unpacks street tiles (pipeline/roads/pack.py) and builds their meshes.
 *
 * One tile becomes one mesh: surfaces first, painted lines last, so that a single draw call lays
 * the paint over the asphalt. The shader tells the parts apart by the kind stored with each corner.
 */
import earcut from 'earcut'

/** What a surface is made of. The same numbers are used in road.frag.glsl and pipeline/roads/tiles.py. */
export const SURFACE = { asphalt: 0, concrete: 1, sidewalk: 2, brick: 3, pavers: 4, cobble: 5, gravel: 6, verge: 7, apron: 8, kerb: 9, gutter: 10, structure: 11, steel: 12, ballast: 13, rail: 14, dirt: 15, planks: 16 } as const
/** Painted marks start here; the mark type is added. */
export const PAINT = 32
export const FLAG = { kerbLeft: 1, kerbRight: 2, deck: 4, minor: 8, walkLeft: 16, walkRight: 32, major: 64 } as const

const COLUMNS =
  'piece.n piece.surface piece.flags piece.r piece.g piece.b piece.lane0 piece.laneWidth piece.laneCount piece.lines piece.from piece.to station.x station.y station.h station.left station.right station.dl station.dr line.kind line.a line.m line.b poly.rings poly.surface poly.r poly.g poly.b poly.angle poly.flags ring.n vertex.x vertex.y vertex.h kerb.n kerb.flags kerb.x kerb.y kerb.h kerb.rise apron.n apron.x apron.y apron.h apron.drop mark.n mark.kind mark.width mark.param mark.x mark.y mark.h pier.x pier.y pier.h pier.top pier.size pier.angle track.n track.kind track.x track.y track.h track.tilt'.split(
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
  if (count !== COLUMNS.length) throw new Error('street tile of another version')
  let at = 28 + count * 8
  const col: StreetTile['col'] = {}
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
  /** East, height, north in steps, and the kind. */
  position: Uint16Array
  /** Surfaces: normal. Paint: the direction across the line, along the ground. */
  dir: Int8Array
  /** Metres along (2 cm steps) and lanes or metres across (2 mm steps around 32768). */
  uv: Uint16Array
  tone: Uint8Array
  index: Uint32Array
  /** Triangles before this index are surfaces, the rest is paint. */
  paint: number
  min: [number, number, number]
  max: [number, number, number]
}

/** Height steps of the meshes: a quarter of a centimetre, enough for a coat of paint. */
export const MESH_H = 0.0025

/** Collects corners and triangles in growing arrays. */
class Pen {
  n = 0
  k = 0
  position = new Uint16Array(4 * 4096)
  dir = new Int8Array(4 * 4096)
  uv = new Uint16Array(2 * 4096)
  tone = new Uint8Array(4 * 4096)
  index = new Uint32Array(3 * 8192)
  min = [1e9, 1e9, 1e9]
  max = [-1e9, -1e9, -1e9]
  constructor(private step: number) {}

  /** East, north and height in metres from the origin of the tile. */
  corner(x: number, y: number, h: number, kind: number, nx: number, ny: number, nh: number, s: number, t: number, r: number, g: number, b: number, a: number): number {
    const i = this.n++
    if (i * 4 + 4 > this.position.length) this.grow()
    const p = i * 4
    this.position[p] = Math.max(0, Math.min(65535, Math.round(x / this.step)))
    this.position[p + 1] = Math.max(0, Math.min(65535, Math.round(h / MESH_H)))
    this.position[p + 2] = Math.max(0, Math.min(65535, Math.round(y / this.step)))
    this.position[p + 3] = kind
    this.dir[p] = Math.round(nx * 127)
    this.dir[p + 1] = Math.round(nh * 127)
    this.dir[p + 2] = Math.round(ny * 127)
    this.uv[i * 2] = Math.max(0, Math.min(65535, Math.round(s * 50)))
    this.uv[i * 2 + 1] = Math.max(0, Math.min(65535, Math.round(t * 500 + 32768)))
    this.tone[p] = r
    this.tone[p + 1] = g
    this.tone[p + 2] = b
    this.tone[p + 3] = a
    if (x < this.min[0]!) this.min[0] = x
    if (x > this.max[0]!) this.max[0] = x
    if (h < this.min[1]!) this.min[1] = h
    if (h > this.max[1]!) this.max[1] = h
    if (y < this.min[2]!) this.min[2] = y
    if (y > this.max[2]!) this.max[2] = y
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

  private grow(): void {
    const f = <T extends Uint16Array | Int8Array | Uint8Array>(o: T, make: new (n: number) => T): T => {
      const n = new make(o.length * 2)
      n.set(o)
      return n
    }
    this.position = f(this.position, Uint16Array)
    this.dir = f(this.dir, Int8Array)
    this.uv = f(this.uv, Uint16Array)
    this.tone = f(this.tone, Uint8Array)
  }

  done(paint: number): StreetMesh {
    return {
      position: this.position.slice(0, this.n * 4),
      dir: this.dir.slice(0, this.n * 4),
      uv: this.uv.slice(0, this.n * 2),
      tone: this.tone.slice(0, this.n * 4),
      index: this.index.slice(0, this.k),
      paint,
      min: this.min as [number, number, number],
      max: this.max as [number, number, number],
    }
  }
}

/** A polyline with heights and its right-hand normals, stretched at kinks so that offsets keep their distance. */
class Line {
  n = 0
  x: Float64Array
  y: Float64Array
  h: Float64Array
  s: Float64Array
  nx: Float64Array
  ny: Float64Array
  constructor(size: number) {
    this.x = new Float64Array(size)
    this.y = new Float64Array(size)
    this.h = new Float64Array(size)
    this.s = new Float64Array(size)
    this.nx = new Float64Array(size)
    this.ny = new Float64Array(size)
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

/** Widths from 4 cm to 8 m in one byte. */
const widthByte = (half: number): number => Math.round(Math.sqrt(half / 8) * 255)

/** A strip of paint along a line. Offsets move it sideways; `lift` keeps it above the asphalt. */
function paintStrip(pen: Pen, x: ArrayLike<number>, y: ArrayLike<number>, h: ArrayLike<number>, nx: ArrayLike<number>, ny: ArrayLike<number>, s: ArrayLike<number>, n: number, half: number, kind: number, param: number, lift: number): void {
  const w = widthByte(half)
  let a = -1
  let b = -1
  for (let i = 0; i < n; i++) {
    const l = Math.hypot(nx[i]!, ny[i]!) || 1
    const ux = nx[i]! / l
    const uy = ny[i]! / l
    const c = pen.corner(x[i]! - nx[i]! * half, y[i]! - ny[i]! * half, h[i]! + lift, PAINT + kind, ux, uy, 0, s[i]!, -half, w, param, 255, 255)
    const d = pen.corner(x[i]! + nx[i]! * half, y[i]! + ny[i]! * half, h[i]! + lift, PAINT + kind, ux, uy, 0, s[i]!, half, w, param, 255, 255)
    if (i) pen.quad(a, b, d, c)
    a = c
    b = d
  }
}

/** Half widths of the painted lines, metres (US practice: 4 and 6 inch lines). */
const HALF = [0, 0.06, 0.06, 0.18, 0.06, 0.18, 0.18, 0.09, 0.09, 0.06]

export interface MeshOptions {
  /** Close range: kerbs, crowned roads, all marks. Otherwise flat strips of the streets that matter. */
  near: boolean
  /** Only what lies in this part of the tile (metres from the origin): minimum and maximum east and north. */
  part?: [number, number, number, number]
}

export function meshStreets(t: StreetTile, options: MeshOptions): StreetMesh {
  const { col: c, step, stepH } = t
  const pen = new Pen(step)
  const near = options.near
  const lift = near ? 0.012 : 0.03
  const part = options.part
  const inside = (x: number, y: number): boolean => !part || (x >= part[0] && y >= part[1] && x < part[2] && y < part[3])

  // Streets
  const pieces = c['piece.n']!.length
  const starts = new Uint32Array(pieces + 1)
  const lines = new Uint32Array(pieces + 1)
  let most = 2
  for (let i = 0; i < pieces; i++) {
    starts[i + 1] = starts[i]! + c['piece.n']![i]!
    lines[i + 1] = lines[i]! + c['piece.lines']![i]!
    most = Math.max(most, c['piece.n']![i]!)
  }
  const road = new Line(most + 4)
  const left = new Float64Array(most + 4)
  const right = new Float64Array(most + 4)
  const dl = new Float64Array(most + 4)
  const dr = new Float64Array(most + 4)
  const use = (i: number): boolean => {
    const a = starts[i]!
    const m = a + (c['piece.n']![i]! >> 1)
    return (near || !(c['piece.flags']![i]! & FLAG.minor)) && inside(c['station.x']![m]! * step, c['station.y']![m]! * step)
  }
  const open = (i: number): void => {
    const a = starts[i]!
    const n = c['piece.n']![i]!
    road.n = n
    for (let k = 0; k < n; k++) {
      road.x[k] = c['station.x']![a + k]! * step
      road.y[k] = c['station.y']![a + k]! * step
      road.h[k] = c['station.h']![a + k]! * stepH
      left[k] = c['station.left']![a + k]! * 0.01
      right[k] = c['station.right']![a + k]! * 0.01
      dl[k] = (c['station.dl']![a + k]! - 128) * 0.01
      dr[k] = (c['station.dr']![a + k]! - 128) * 0.01
    }
    road.measure()
    // The ends meet a junction area that was cut with the direction of the unthinned street.
    for (const [k, name] of [
      [0, 'piece.from'],
      [n - 1, 'piece.to'],
    ] as const) {
      const g = (c[name]![i]! / 65536) * Math.PI * 2
      road.nx[k] = Math.cos(g)
      road.ny[k] = Math.sin(g)
    }
  }
  for (let i = 0; i < pieces; i++) {
    if (!use(i)) continue
    open(i)
    const kind = c['piece.surface']![i]!
    const r = c['piece.r']![i]!
    const g = c['piece.g']![i]!
    const b = c['piece.b']![i]!
    const lw = c['piece.laneWidth']![i]! * 0.02 || 3.3
    const lane0 = (c['piece.lane0']![i]! - 32768) * 0.01
    const count = c['piece.laneCount']![i]!
    let p0 = -1
    let p1 = -1
    let p2 = -1
    for (let k = 0; k < road.n; k++) {
      const x = road.x[k]!
      const y = road.y[k]!
      const h = road.h[k]!
      const nx = road.nx[k]!
      const ny = road.ny[k]!
      const s = road.s[k]!
      const L = left[k]!
      const R = right[k]!
      const j = k < road.n - 1 ? k : k - 1
      const grade = (road.h[j + 1]! - road.h[j]!) / Math.max(road.s[j + 1]! - road.s[j]!, 0.1)
      const up = (slope: number): [number, number, number] => {
        // slope: rise per metre to the right
        const tx = -ny
        const ty = nx
        const vx = -slope * nx - grade * tx
        const vy = -slope * ny - grade * ty
        const l = Math.hypot(vx, vy, 1)
        return [vx / l, vy / l, 1 / l]
      }
      const nl = up(-dl[k]! / Math.max(L, 0.5))
      const nr = up(dr[k]! / Math.max(R, 0.5))
      const a0 = pen.corner(x - nx * L, y - ny * L, h + dl[k]!, kind, nl[0], nl[1], nl[2], s, (-L - lane0) / lw, r, g, b, count)
      const a1 = near ? pen.corner(x, y, h, kind, (nl[0] + nr[0]) / 2, (nl[1] + nr[1]) / 2, (nl[2] + nr[2]) / 2, s, -lane0 / lw, r, g, b, count) : 0
      const a2 = pen.corner(x + nx * R, y + ny * R, h + dr[k]!, kind, nr[0], nr[1], nr[2], s, (R - lane0) / lw, r, g, b, count)
      if (k) {
        if (near) {
          pen.quad(p0, p1, a1, a0)
          pen.quad(p1, p2, a2, a1)
        } else pen.quad(p0, p2, a2, a0)
      }
      p0 = a0
      p1 = a1
      p2 = a2
    }
  }

  // Areas
  let ring = 0
  let v = 0
  const flat: number[] = []
  const holes: number[] = []
  for (let i = 0; i < c['poly.rings']!.length; i++) {
    const rings = c['poly.rings']![i]!
    const first = v
    holes.length = 0
    for (let k = 0; k < rings; k++) {
      if (k) holes.push(v - first)
      v += c['ring.n']![ring++]!
    }
    const flags = c['poly.flags']![i]!
    if (!near && flags & FLAG.minor) continue
    if (!inside(c['vertex.x']![first]! * step, c['vertex.y']![first]! * step)) continue
    flat.length = 0
    for (let k = first; k < v; k++) flat.push(c['vertex.x']![k]! * step, c['vertex.y']![k]! * step)
    const tris = earcut(flat, holes.length ? holes : undefined, 2)
    const n = v - first
    const nx = new Float64Array(n)
    const ny = new Float64Array(n)
    const nh = new Float64Array(n)
    for (let k = 0; k < tris.length; k += 3) {
      const [a, b, d] = [tris[k]!, tris[k + 1]!, tris[k + 2]!]
      const ha = c['vertex.h']![first + a]! * stepH
      const ux = flat[b * 2]! - flat[a * 2]!
      const uy = flat[b * 2 + 1]! - flat[a * 2 + 1]!
      const uh = c['vertex.h']![first + b]! * stepH - ha
      const wx = flat[d * 2]! - flat[a * 2]!
      const wy = flat[d * 2 + 1]! - flat[a * 2 + 1]!
      const wh = c['vertex.h']![first + d]! * stepH - ha
      let cx = uy * wh - uh * wy
      let cy = uh * wx - ux * wh
      let ch = ux * wy - uy * wx
      if (ch < 0) {
        cx = -cx
        cy = -cy
        ch = -ch
      }
      for (const q of [a, b, d]) {
        nx[q] = nx[q]! + cx
        ny[q] = ny[q]! + cy
        nh[q] = nh[q]! + ch
      }
    }
    const kind = c['poly.surface']![i]!
    const base = pen.n
    for (let k = 0; k < n; k++) {
      const l = Math.hypot(nx[k]!, ny[k]!, nh[k]!) || 1
      const flatEnough = nh[k]! > 0 ? 1 : 0
      pen.corner(flat[k * 2]!, flat[k * 2 + 1]!, c['vertex.h']![first + k]! * stepH, kind, (nx[k]! / l) * flatEnough, (ny[k]! / l) * flatEnough, flatEnough ? nh[k]! / l : 1, 0, 0, c['poly.r']![i]!, c['poly.g']![i]!, c['poly.b']![i]!, kind < 2 ? 0 : c['poly.angle']![i]!)
    }
    for (let k = 0; k < tris.length; k += 3) {
      const [a, b, d] = [tris[k]!, tris[k + 1]!, tris[k + 2]!]
      const area = (flat[b * 2]! - flat[a * 2]!) * (flat[d * 2 + 1]! - flat[a * 2 + 1]!) - (flat[b * 2 + 1]! - flat[a * 2 + 1]!) * (flat[d * 2]! - flat[a * 2]!)
      if (area > 0) pen.tri(base + a, base + b, base + d)
      else pen.tri(base + a, base + d, base + b)
    }
  }

  if (near) {
    aprons(t, pen, inside)
    kerbs(t, pen, inside)
  }

  const paint = pen.k
  // Lane lines
  const ox = new Float64Array(most + 4)
  const oy = new Float64Array(most + 4)
  const oh = new Float64Array(most + 4)
  const px = new Float64Array(most + 4)
  const py = new Float64Array(most + 4)
  const ps = new Float64Array(most + 4)
  for (let i = 0; i < pieces; i++) {
    if (lines[i + 1] === lines[i] || !use(i)) continue
    open(i)
    const n = road.n
    const S = road.s[n - 1]!
    const taper = Math.min(28, S * 0.4)
    // Extra stations where the taper ends, so that a line turns there and not at the next survey point.
    const at: number[] = []
    for (let k = 0; k < n; k++) at.push(road.s[k]!)
    for (const q of [taper, S - taper]) if (S > 6 && !at.some((z) => Math.abs(z - q) < 0.5)) at.push(q)
    at.sort((a, b) => a - b)
    for (let l = lines[i]!; l < lines[i + 1]!; l++) {
      const kind = c['line.kind']![l]!
      const a = (c['line.a']![l]! - 32768) * 0.01
      const m = (c['line.m']![l]! - 32768) * 0.01
      const b = (c['line.b']![l]! - 32768) * 0.01
      let j = 0
      for (let k = 0; k < at.length; k++) {
        const s = at[k]!
        while (j < n - 2 && road.s[j + 1]! < s) j++
        const f = Math.min(1, Math.max(0, (s - road.s[j]!) / Math.max(road.s[j + 1]! - road.s[j]!, 1e-6)))
        const mix = (q: Float64Array): number => q[j]! * (1 - f) + q[j + 1]! * f
        const o = s < taper ? a + ((m - a) * s) / taper : s > S - taper ? b + ((m - b) * (S - s)) / taper : m
        px[k] = mix(road.nx)
        py[k] = mix(road.ny)
        ox[k] = mix(road.x) + px[k]! * o
        oy[k] = mix(road.y) + py[k]! * o
        oh[k] = mix(road.h) + (o < 0 ? (mix(dl) * -o) / Math.max(mix(left), 0.5) : (mix(dr) * o) / Math.max(mix(right), 0.5))
        ps[k] = s
      }
      paintStrip(pen, ox, oy, oh, px, py, ps, at.length, HALF[kind] ?? 0.06, kind, 0, lift)
    }
  }
  marks(t, pen, inside, near, lift)
  return pen.done(paint)
}

/** Ground beside the paving, sloping under the terrain so that no gap shows between the two. */
function aprons(t: StreetTile, pen: Pen, inside: (x: number, y: number) => boolean): void {
  const { col: c, step, stepH } = t
  let at = 0
  for (let i = 0; i < c['apron.n']!.length; i++) {
    const n = c['apron.n']![i]!
    const first = at
    at += n
    if (!inside(c['apron.x']![first]! * step, c['apron.y']![first]! * step)) continue
    const l = new Line(n)
    l.n = n
    for (let k = 0; k < n; k++) {
      l.x[k] = c['apron.x']![first + k]! * step
      l.y[k] = c['apron.y']![first + k]! * step
      l.h[k] = c['apron.h']![first + k]! * stepH
    }
    l.measure(l.x[0] === l.x[n - 1] && l.y[0] === l.y[n - 1])
    let a = -1
    let b = -1
    for (let k = 0; k < n; k++) {
      const drop = c['apron.drop']![first + k]! * 0.02 - 1
      const p = pen.corner(l.x[k]!, l.y[k]!, l.h[k]!, SURFACE.apron, 0, 0, 1, 0, 0, 0, 0, 0, 0)
      const q = pen.corner(l.x[k]! + l.nx[k]! * 0.8, l.y[k]! + l.ny[k]! * 0.8, l.h[k]! - drop, SURFACE.apron, 0, 0, 1, 0, 1, 0, 0, 0, 255)
      if (k) pen.quad(a, b, q, p)
      a = p
      b = q
    }
  }
}

/** Gutter, face and top of the kerbs, 6 inches high and wide, lowered at driveways and ramps. */
function kerbs(t: StreetTile, pen: Pen, inside: (x: number, y: number) => boolean): void {
  const { col: c, step, stepH } = t
  let at = 0
  for (let i = 0; i < c['kerb.n']!.length; i++) {
    const n = c['kerb.n']![i]!
    const first = at
    at += n
    if (!inside(c['kerb.x']![first]! * step, c['kerb.y']![first]! * step)) continue
    const l = new Line(n)
    l.n = n
    for (let k = 0; k < n; k++) {
      l.x[k] = c['kerb.x']![first + k]! * step
      l.y[k] = c['kerb.y']![first + k]! * step
      l.h[k] = c['kerb.h']![first + k]! * stepH
    }
    l.measure(l.x[0] === l.x[n - 1] && l.y[0] === l.y[n - 1])
    const gutter = c['kerb.flags']![i]! & 1 ? 0.42 : 0.02
    let last = -1
    for (let k = 0; k < n; k++) {
      const x = l.x[k]!
      const y = l.y[k]!
      const h = l.h[k]!
      const nx = l.nx[k]!
      const ny = l.ny[k]!
      const s = l.s[k]!
      const rise = c['kerb.rise']![first + k]! * 0.01
      const m = Math.hypot(nx, ny) || 1
      const p = pen.corner(x - nx * gutter, y - ny * gutter, h + 0.008, SURFACE.gutter, 0, 0, 1, s, -gutter, 0, 0, 0, 0)
      pen.corner(x, y, h - 0.012, SURFACE.gutter, 0, 0, 1, s, 0, 0, 0, 0, 0)
      pen.corner(x, y, h - 0.012, SURFACE.kerb, -nx / m, -ny / m, 0.15, s, 0, 0, 0, 0, 0)
      pen.corner(x + nx * 0.025, y + ny * 0.025, h + rise, SURFACE.kerb, -nx / m, -ny / m, 0.15, s, 0.15, 0, 0, 0, 0)
      pen.corner(x + nx * 0.025, y + ny * 0.025, h + rise, SURFACE.kerb, 0, 0, 1, s, 0.15, 0, 0, 0, 0)
      pen.corner(x + nx * 0.17, y + ny * 0.17, h + rise + 0.006, SURFACE.kerb, 0, 0, 1, s, 0.3, 0, 0, 0, 0)
      if (last >= 0) {
        pen.quad(last, last + 1, p + 1, p)
        pen.quad(last + 2, last + 3, p + 3, p + 2)
        pen.quad(last + 4, last + 5, p + 5, p + 4)
      }
      last = p
    }
  }
}

/** Crosswalks, stop bars, arrows, stalls: short strips that carry their own pattern. */
function marks(t: StreetTile, pen: Pen, inside: (x: number, y: number) => boolean, near: boolean, lift: number): void {
  const { col: c, step, stepH } = t
  let at = 0
  for (let i = 0; i < c['mark.n']!.length; i++) {
    const n = c['mark.n']![i]!
    const first = at
    at += n
    const kind = c['mark.kind']![i]!
    if (!near && kind >= 24) continue
    if (!inside(c['mark.x']![first]! * step, c['mark.y']![first]! * step)) continue
    const l = new Line(n)
    l.n = n
    for (let k = 0; k < n; k++) {
      l.x[k] = c['mark.x']![first + k]! * step
      l.y[k] = c['mark.y']![first + k]! * step
      l.h[k] = c['mark.h']![first + k]! * stepH
    }
    l.measure()
    paintStrip(pen, l.x, l.y, l.h, l.nx, l.ny, l.s, n, c['mark.width']![i]! * 0.025, kind, c['mark.param']![i]!, lift + (kind >= 16 ? 0.004 : 0))
  }
}
