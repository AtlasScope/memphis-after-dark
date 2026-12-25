/**
 * Reads air/airfield.bin (pipeline/models/air/airfield.py) and lays out one mesh with the pavement of the airport and
 * everything painted on it, following the ground.
 */
import { opened, type Reader } from '../world/air/night'

/** Metres the slabs lie above the measured ground, which is a little rough. */
const LIFT = 0.06
/** Longest piece of a line, so that it follows the pavement. */
const PIECE = 15
export const STAIN = 40
export const LINES = 48

interface Head {
  box: [number, number, number, number]
  cell: number
  grid: [number, number]
  surfaces: [kind: number, points: number, triangles: number][]
  lines: number
  points: number
  shapes: [number, number, number]
  lights: [name: string, count: number][]
  runways: [names: [string, string], ends: [number, number, number, number]][]
  hub: number
  stands: [east: number, north: number, heading: number, length: number, span: number][]
  cones: [number, number][]
  beacon: [number, number]
  /** Points in all ways of the container trains. */
  ways: number
  masts: number
  residents: [model: string, paint: string, east: number, north: number, heading: number, scale: number][]
}

export interface HeightGrid {
  west: number
  south: number
  cell: number
  columns: number
  rows: number
  z: Float32Array
}

export interface AirfieldData {
  ground: HeightGrid
  position: Float32Array
  way: Float32Array
  index: Uint32Array
  /** East, up, south of every light, group after group. */
  lights: Float32Array
  groups: Head['lights']
  runways: Head['runways']
  hub: number
  cones: Head['cones']
  beacon: Head['beacon']
  /** East, north, heading, length and span of every freight stand, in the order of `loops`. */
  stands: Head['stands']
  /** The way of the container trains past each stand: where its points begin, and how far along it the stand is. */
  loops: { from: Uint32Array; middle: Float32Array; east: Float32Array; north: Float32Array }
  /** East, north and height of the floodlight masts on the ramps. */
  masts: Float32Array
  /** Aircraft that stood here when the region was photographed: middle of the main gear, degrees, size against the model. */
  residents: Head['residents']
}

/** Height of the pavement at a place, or null beyond the airport. */
export function heightOn(g: HeightGrid, east: number, north: number): number | null {
  const x = (east - g.west) / g.cell
  const y = (north - g.south) / g.cell
  if (x < 0 || y < 0 || x > g.columns - 1 || y > g.rows - 1) return null
  const i = Math.min(Math.floor(x), g.columns - 2)
  const k = Math.min(Math.floor(y), g.rows - 2)
  const fx = x - i
  const fy = y - k
  const o = k * g.columns + i
  const low = g.z[o]! * (1 - fx) + g.z[o + 1]! * fx
  return low * (1 - fy) + (g.z[o + g.columns]! * (1 - fx) + g.z[o + g.columns + 1]! * fx) * fy
}

function running(read: Reader, n: number): Float64Array {
  const out = new Float64Array(n)
  let v = 0
  for (let i = 0; i < n; i++) out[i] = v += read.next()
  return out
}

/** Grows by doubling; the number of corners is only known at the end. */
class Growing {
  data = new Float32Array(1 << 18)
  n = 0

  put(a: number, b: number, c: number, d: number): void {
    if (this.n + 4 > this.data.length) {
      const more = new Float32Array(this.data.length * 2)
      more.set(this.data)
      this.data = more
    }
    this.data[this.n++] = a
    this.data[this.n++] = b
    this.data[this.n++] = c
    this.data[this.n++] = d
  }
}

export function decodeAirfield(buffer: ArrayBuffer): AirfieldData {
  const { head, read } = opened<Head>(buffer)
  const [columns, rows] = head.grid
  const first = running(read, rows)
  const z = new Float32Array(columns * rows)
  for (let k = 0; k < rows; k++) {
    let v = first[k]!
    z[k * columns] = v / 20 + LIFT
    for (let i = 1; i < columns; i++) z[k * columns + i] = (v += read.next()) / 20 + LIFT
  }
  const [west, south] = head.box
  const ground: HeightGrid = { west, south, cell: head.cell, columns, rows, z }
  const up = (e: number, n: number) => heightOn(ground, e, n) ?? 0
  const pos = new Growing()
  const way = new Growing()
  const index: number[] = []
  const corner = (e: number, n: number, kind: number, a = 0, b = 0, c = 0, d = 0) => {
    pos.put(e, up(e, n), -n, kind)
    way.put(a, b, c, d)
    return pos.n / 4 - 1
  }

  for (const [kind, points, triangles] of head.surfaces) {
    const x = running(read, points)
    const y = running(read, points)
    const base = pos.n / 4
    for (let i = 0; i < points; i++) corner(west + x[i]! / 20, south + y[i]! / 20, kind)
    let top = 0
    for (let i = 0; i < triangles * 3; i++) {
      const v = top - read.next()
      if (v === top) top++
      index.push(base + v)
    }
  }

  for (const [e, n, heading, long, span] of head.stands) {
    // A flat patch that follows the ground well enough: ramps are nearly level.
    const s = Math.sin((heading * Math.PI) / 180)
    const c = Math.cos((heading * Math.PI) / 180)
    const at = [-1, 1].flatMap((r) =>
      [-long / 2 - 36, -long / 2, 0, long / 2].map((f) => {
        const right = r * span * 0.36
        return corner(e + c * right + s * f, n - s * right + c * f, STAIN, right, f, long, span)
      }),
    )
    for (let k = 0; k < 3; k++) index.push(at[k]!, at[k + 4]!, at[k + 1]!, at[k + 1]!, at[k + 4]!, at[k + 5]!)
  }

  const count = read.column(head.lines)
  const half = read.column(head.lines)
  const style = read.column(head.lines)
  const px = running(read, head.points)
  const py = running(read, head.points)
  let o = 0
  for (let l = 0; l < head.lines; l++) {
    const n = count[l]!
    const e: number[] = [west + px[o]! / 50]
    const q: number[] = [south + py[o]! / 50]
    for (let i = 1; i < n; i++) {
      const x1 = west + px[o + i]! / 50
      const y1 = south + py[o + i]! / 50
      const x0 = e[e.length - 1]!
      const y0 = q[q.length - 1]!
      const pieces = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / PIECE))
      for (let k = 1; k <= pieces; k++) {
        e.push(x0 + ((x1 - x0) * k) / pieces)
        q.push(y0 + ((y1 - y0) * k) / pieces)
      }
    }
    o += n
    const w = half[l]! / 100
    let run = 0
    let last = -1
    for (let i = 0; i < e.length; i++) {
      const a = Math.max(i - 1, 0)
      const b = Math.min(i + 1, e.length - 1)
      const inX = e[i]! - e[a]!
      const inY = q[i]! - q[a]!
      const outX = e[b]! - e[i]!
      const outY = q[b]! - q[i]!
      const li = Math.hypot(inX, inY)
      const lo = Math.hypot(outX, outY)
      run += li
      let tx = (li ? inX / li : 0) + (lo ? outX / lo : 0)
      let ty = (li ? inY / li : 0) + (lo ? outY / lo : 0)
      const t = Math.hypot(tx, ty) || 1
      tx /= t
      ty /= t
      // At a bend the edge lies further out than half the width.
      const k = li && lo ? Math.min(1 / Math.max((tx * inX + ty * inY) / li, 0.4), 2) : 1
      const left = corner(e[i]!, q[i]!, LINES + style[l]!, ty * k, tx * k, -w, run)
      corner(e[i]!, q[i]!, LINES + style[l]!, ty * k, tx * k, w, run)
      if (last >= 0) index.push(last, last + 1, left, left, last + 1, left + 1)
      last = left
    }
  }

  const [shapes, points, triangles] = head.shapes
  const sizes = read.column(shapes)
  const colors = read.column(shapes)
  const sx = running(read, points)
  const sy = running(read, points)
  const base = pos.n / 4
  let k = 0
  for (let s = 0; s < shapes; s++) for (let i = 0; i < sizes[s]!; i++, k++) corner(west + sx[k]! / 50, south + sy[k]! / 50, 32 + colors[s]!)
  const corners = running(read, triangles * 3)
  for (const v of corners) index.push(base + v)

  const total = head.lights.reduce((n, g) => n + g[1], 0)
  const lights = new Float32Array(total * 3)
  let g = 0
  for (const [, n] of head.lights) {
    const e = running(read, n)
    const q = running(read, n)
    const h = running(read, n)
    for (let i = 0; i < n; i++, g++) {
      lights[g * 3] = west + e[i]! / 10
      lights[g * 3 + 1] = h[i]! / 10
      lights[g * 3 + 2] = -(south + q[i]! / 10)
    }
  }
  const long = read.column(head.stands.length)
  const middle = Float32Array.from(read.column(head.stands.length), (v) => v / 10)
  const from = new Uint32Array(head.stands.length + 1)
  long.forEach((n, i) => (from[i + 1] = from[i]! + n))
  const loops = {
    from,
    middle,
    east: Float32Array.from(running(read, head.ways), (v) => west + v / 5),
    north: Float32Array.from(running(read, head.ways), (v) => south + v / 5),
  }
  const masts = new Float32Array(head.masts * 3)
  running(read, head.masts).forEach((v, i) => (masts[i * 3] = west + v / 5))
  running(read, head.masts).forEach((v, i) => (masts[i * 3 + 1] = south + v / 5))
  read.column(head.masts).forEach((v, i) => (masts[i * 3 + 2] = v))
  return {
    ground,
    position: pos.data.slice(0, pos.n),
    way: way.data.slice(0, way.n),
    index: Uint32Array.from(index),
    lights,
    groups: head.lights,
    runways: head.runways,
    hub: head.hub,
    cones: head.cones,
    beacon: head.beacon,
    stands: head.stands,
    loops,
    masts,
    residents: head.residents,
  }
}

export function airfieldBuffers(d: AirfieldData): Transferable[] {
  return [d.ground.z, d.position, d.way, d.index, d.lights, d.loops.from, d.loops.middle, d.loops.east, d.loops.north, d.masts].map((a) => a.buffer) as Transferable[]
}
