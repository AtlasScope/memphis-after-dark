// What stands in the way of somebody on foot, and the surfaces of places with seats, read from the models as the browser
// draws them, for people_places.py:
//   node solids.mts <public/data/models> < squares and zones > answer
// In: int32 number of squares, int32 number of zones; for each square of 32 m two int32 (east and north in squares) and
// 33 x 33 float32 heights of the ground; for each zone four int32, west and south in metres, columns and rows of 10 cm.
// Out: int32 length, then so many bytes of gzip, twice. First 128 x 128 bytes a square, 1 where a model has something
// between knee and head. Then int16 for every cell of every zone: the highest thing up to a metre and a half above the
// ground there, centimetres above it, or -32768 where the models have nothing.
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { gunzipSync, gzipSync } from 'node:zlib'
import { decodeMeshes } from '../../../src/workers/meshes.decode.ts'

const folder = process.argv[2]!
const raw = readFileSync(0)
const v = new DataView(raw.buffer, raw.byteOffset, raw.byteLength)
const SIDE = 33
const SQUARE = 32
const count = v.getInt32(0, true)
interface Square {
  at: number
  h: Float32Array
  low: number
  high: number
}
const ground = new Map<number, Square>()
const name = (x: number, y: number): number => (x + 4096) * 8192 + y + 4096
for (let k = 0, p = 8; k < count; k++, p += 8 + SIDE * SIDE * 4) {
  const h = new Float32Array(SIDE * SIDE)
  for (let i = 0; i < h.length; i++) h[i] = v.getFloat32(p + 8 + i * 4, true)
  ground.set(name(v.getInt32(p, true), v.getInt32(p + 4, true)), { at: k * 16384, h, low: h.reduce((a, b) => Math.min(a, b), 1e9), high: h.reduce((a, b) => Math.max(a, b), -1e9) })
}
const full = new Uint8Array(count * 16384)
const LOW = 0.35
const HIGH = 1.75
const STEP = 0.16

interface Zone {
  west: number
  south: number
  cols: number
  rows: number
  top: Float32Array
}
const places: Zone[] = []
for (let i = 0, p = 8 + count * (8 + SIDE * SIDE * 4); i < v.getInt32(4, true); i++, p += 16) {
  const [west, south, cols, rows] = [v.getInt32(p, true), v.getInt32(p + 4, true), v.getInt32(p + 8, true), v.getInt32(p + 12, true)]
  places.push({ west, south, cols, rows, top: new Float32Array(cols * rows).fill(NaN) })
}
const CELL = 0.1

type P = [number, number, number]
/** Marks the squares of 25 cm that a triangle touches between knee and head; large ones are cut into four first. */
function mark(a: P, b: P, c: P, depth: number): void {
  const e0 = Math.min(a[0], b[0], c[0])
  const e1 = Math.max(a[0], b[0], c[0])
  const n0 = Math.min(a[2], b[2], c[2])
  const n1 = Math.max(a[2], b[2], c[2])
  const y0 = Math.min(a[1], b[1], c[1])
  const y1 = Math.max(a[1], b[1], c[1])
  let any = false
  for (let x = Math.floor(e0 / SQUARE); x <= Math.floor(e1 / SQUARE) && !any; x++) {
    for (let y = Math.floor(n0 / SQUARE); y <= Math.floor(n1 / SQUARE) && !any; y++) {
      const g = ground.get(name(x, y))
      any = !!g && y1 > g.low + LOW && y0 < g.high + HIGH
    }
  }
  if (!any) return
  const size = Math.max(e1 - e0, n1 - n0, y1 - y0)
  if (size > 2.5 && depth < 10) {
    const m = (p: P, q: P): P => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2]
    const [ab, bc, ca] = [m(a, b), m(b, c), m(c, a)]
    mark(a, ab, ca, depth + 1)
    mark(ab, b, bc, depth + 1)
    mark(ca, bc, c, depth + 1)
    mark(ab, bc, ca, depth + 1)
    return
  }
  const n = Math.max(1, Math.ceil((size * 1.42) / STEP))
  for (let s = 0; s <= n; s++) {
    for (let t = 0; t <= n - s; t++) {
      const p = s / n
      const q = t / n
      const r = 1 - p - q
      const e = a[0] * r + b[0] * p + c[0] * q
      const no = a[2] * r + b[2] * p + c[2] * q
      const x = Math.floor(e / SQUARE)
      const y = Math.floor(no / SQUARE)
      const g = ground.get(name(x, y))
      if (!g) continue
      const u = e - x * SQUARE
      const w = no - y * SQUARE
      const above = a[1] * r + b[1] * p + c[1] * q - g.h[Math.round(w) * SIDE + Math.round(u)]!
      if (above > LOW && above < HIGH) full[g.at + Math.floor(w * 4) * 128 + Math.floor(u * 4)] = 1
    }
  }
}

/** Height of the ground, between the metres of a square. */
function land(e: number, n: number): number {
  const x = Math.floor(e / SQUARE)
  const y = Math.floor(n / SQUARE)
  const g = ground.get(name(x, y))
  if (!g) return NaN
  const u = e - x * SQUARE
  const w = n - y * SQUARE
  const i = Math.min(SIDE - 2, Math.floor(u))
  const j = Math.min(SIDE - 2, Math.floor(w))
  const k = j * SIDE + i
  const [p, q] = [u - i, w - j]
  return (g.h[k]! * (1 - p) + g.h[k + 1]! * p) * (1 - q) + (g.h[k + SIDE]! * (1 - p) + g.h[k + SIDE + 1]! * p) * q
}

/** Draws a triangle into the heights of a zone. */
function lay(z: Zone, a: P, b: P, c: P, depth: number): void {
  const e0 = Math.min(a[0], b[0], c[0])
  const e1 = Math.max(a[0], b[0], c[0])
  const n0 = Math.min(a[2], b[2], c[2])
  const n1 = Math.max(a[2], b[2], c[2])
  if (e1 < z.west || n1 < z.south || e0 > z.west + z.cols * CELL || n0 > z.south + z.rows * CELL) return
  const y0 = Math.min(a[1], b[1], c[1])
  const y1 = Math.max(a[1], b[1], c[1])
  const size = Math.max(e1 - e0, n1 - n0, y1 - y0)
  if (size < 8) {
    const g = land((e0 + e1) / 2, (n0 + n1) / 2)
    if (y0 > g + 3 || y1 < g - 2) return
  }
  if (size > 2.5 && depth < 10) {
    const m = (p: P, q: P): P => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2]
    const [ab, bc, ca] = [m(a, b), m(b, c), m(c, a)]
    lay(z, a, ab, ca, depth + 1)
    lay(z, ab, b, bc, depth + 1)
    lay(z, ca, bc, c, depth + 1)
    lay(z, ab, bc, ca, depth + 1)
    return
  }
  const n = Math.max(1, Math.ceil((size * 1.42) / 0.07))
  for (let s = 0; s <= n; s++) {
    for (let t = 0; t <= n - s; t++) {
      const p = s / n
      const q = t / n
      const r = 1 - p - q
      const e = a[0] * r + b[0] * p + c[0] * q
      const no = a[2] * r + b[2] * p + c[2] * q
      const u = Math.floor((e - z.west) / CELL)
      const w = Math.floor((no - z.south) / CELL)
      if (u < 0 || w < 0 || u >= z.cols || w >= z.rows) continue
      const h = a[1] * r + b[1] * p + c[1] * q
      const g = land(e, no)
      const k = w * z.cols + u
      if (h > g - 0.7 && h < g + 1.5 && !(z.top[k]! > h)) z.top[k] = h
    }
  }
}

interface Area {
  meshes: { name: string; at: P }[]
}
const areas = readdirSync(folder).filter((f) => /^(beale|civic|core|music|north|parks|peabody|riverfront|southmain|towers)[.a-z]*[.]area[.]json$/.test(f) && !/moving|december|xmas|crowd/.test(f))
for (const file of areas) {
  const stem = file.slice(0, -'.area.json'.length)
  const placed = new Map((JSON.parse(readFileSync(`${folder}/${file}`, 'utf8')) as Area).meshes.map((m) => [m.name, m.at]))
  let done = 0
  for (const part of [`${folder}/${stem}.bin`, `${folder}/${stem}.fine.bin`]) {
    if (!existsSync(part)) continue
    const data = readFileSync(part)
    for (const m of decodeMeshes(new Uint8Array(data[0] === 0x1f ? gunzipSync(data) : data).buffer)) {
      const o = placed.get(m.name)
      if (!o) continue
      done++
      // A place is written as east, up, north; the corners of a model count south
      const [x, y, z] = [o[0] + m.origin[0], o[1] + m.origin[1], m.origin[2] - o[2]]
      const at = (i: number): P => {
        const k = m.index[i]! * 4
        return [x + m.position[k]! * m.scale, y + m.position[k + 1]! * m.scale, -(z + m.position[k + 2]! * m.scale)]
      }
      for (let i = 0; i < m.index.length; i += 3) {
        const [a, b, c] = [at(i), at(i + 1), at(i + 2)]
        mark(a, b, c, 0)
        for (const z of places) lay(z, a, b, c, 0)
      }
    }
  }
  console.error(stem, done, 'of', placed.size)
}
const cells = places.reduce((n, z) => n + z.top.length, 0)
const tops = new Int16Array(cells).fill(-32768)
let to = 0
for (const z of places) {
  for (let r = 0; r < z.rows; r++) {
    for (let c = 0; c < z.cols; c++, to++) {
      const h = z.top[r * z.cols + c]!
      if (h === h) tops[to] = Math.round((h - land(z.west + (c + 0.5) * CELL, z.south + (r + 0.5) * CELL)) * 100)
    }
  }
}
for (const part of [full, new Uint8Array(tops.buffer)]) {
  const packed = gzipSync(part, { level: 3 })
  process.stdout.write(new Uint8Array(new Int32Array([packed.length]).buffer))
  process.stdout.write(packed)
}
