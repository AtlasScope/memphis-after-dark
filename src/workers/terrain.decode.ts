/** Unpacks terrain bundles written by pipeline/terrain.py and adds skirts that hide cracks between levels. */
import Delaunator from 'delaunator'

export interface TerrainTileData {
  level: number
  x: number
  y: number
  minZ: number
  maxZ: number
  /** col, quantised height, row, unused */
  position: Uint16Array
  normal: Int8Array
  index: Uint16Array
}

const ERROR = [30, 14, 8, 4.5, 2.4, 1.2, 0.55, 0.26, 0.13, 0.07]
const GRID = 257
const Z_SCALE = 0.02
/** How far to the side a point of an earlier row helps to guess a height, as in pipeline/terrain.py. */
const REACH = 8

/** Heights are stored in steps of about a sixth of the level's tolerance. */
const quantum = (level: number) => Math.max(1, 1 << Math.floor(Math.log2(ERROR[level]! / 6 / Z_SCALE)))

/** Heights are stored as the difference from the nearest point of the last row that had one near by. */
function heights(bytes: Uint8Array, low: number, high: number, nv: number, step: number, col: Uint16Array, row: Uint16Array): Uint16Array {
  const z = new Uint16Array(nv)
  const above = new Int32Array(GRID).fill(-1)
  let last = 0
  for (let a = 0; a < nv; ) {
    let b = a
    while (b < nv && row[b] === row[a]) b++
    for (let i = a; i < b; i++) {
      const u = bytes[low + i]! | (bytes[high + i]! << 8)
      const up = above[col[i]!]!
      z[i] = (up >= 0 ? up : last) + ((u >>> 1) ^ -(u & 1))
      last = z[i]!
    }
    for (let i = a; i < b; i++) {
      const c = col[i]!
      const from = i > a ? Math.max(c - REACH, Math.floor((col[i - 1]! + c) / 2) + 1) : c - REACH
      const to = i + 1 < b ? Math.min(c + REACH, Math.floor((c + col[i + 1]!) / 2)) : c + REACH
      for (let k = Math.max(0, from); k <= Math.min(GRID - 1, to); k++) above[k] = z[i]!
    }
    a = b
  }
  if (step > 1) for (let i = 0; i < nv; i++) z[i] = z[i]! * step
  return z
}

/** The Delaunay triangles of the points, counter-clockwise seen from above. */
function triangles(col: Uint16Array, row: Uint16Array): Uint16Array {
  const xy = new Float64Array(col.length * 2)
  for (let i = 0; i < col.length; i++) {
    xy[i * 2] = col[i]!
    xy[i * 2 + 1] = row[i]!
  }
  const t = new Delaunator(xy).triangles
  const out = new Uint16Array(t.length)
  let n = 0
  for (let i = 0; i < t.length; i += 3) {
    const a = t[i]!
    const b = t[i + 1]!
    const c = t[i + 2]!
    const area = (col[b]! - col[a]!) * (row[c]! - row[a]!) - (col[c]! - col[a]!) * (row[b]! - row[a]!)
    if (area === 0) continue
    out[n++] = a
    out[n++] = area > 0 ? b : c
    out[n++] = area > 0 ? c : b
  }
  return out.subarray(0, n)
}

export function decodeTerrain(buffer: ArrayBuffer): TerrainTileData[] {
  const view = new DataView(buffer)
  const bytes = new Uint8Array(buffer)
  if (view.getUint32(0, true) !== 0x32444d54) throw new Error('Not a terrain bundle')
  const count = view.getUint32(4, true)
  const total = Array.from({ length: count }, (_, k) => view.getUint16(8 + k * 12 + 10, true)).reduce((a, b) => a + b, 0)
  // Where the points lie takes a varying number of bytes; the four arrays behind it one per point each.
  let gap = 8 + count * 12
  let at = bytes.length - total * 4
  const out: TerrainTileData[] = []
  for (let k = 0; k < count; k++) {
    const h = 8 + k * 12
    const level = view.getUint16(h, true)
    const x = view.getUint16(h + 2, true)
    const y = view.getUint16(h + 4, true)
    const minZ = view.getUint16(h + 6, true) * Z_SCALE - 40
    const maxZ = view.getUint16(h + 8, true) * Z_SCALE - 40
    const nv = view.getUint16(h + 10, true)
    const col = new Uint16Array(nv)
    const row = new Uint16Array(nv)
    let post = 0
    for (let i = 0; i < nv; i++) {
      while (bytes[gap] === 255) {
        post += 255
        gap++
      }
      post += bytes[gap++]!
      row[i] = Math.floor(post / GRID)
      col[i] = post % GRID
    }
    const z = heights(bytes, at, at + total, nv, quantum(level), col, row)
    const nx = new Int8Array(buffer, at + total * 2, nv)
    const nz = new Int8Array(buffer, at + total * 3, nv)
    at += nv
    const tri = triangles(col, row)
    const ni = tri.length

    // Border loops, each sorted along its edge.
    const edges: number[][] = [[], [], [], []]
    for (let i = 0; i < nv; i++) {
      if (row[i] === 0) edges[0]!.push(i)
      if (col[i] === 256) edges[1]!.push(i)
      if (row[i] === 256) edges[2]!.push(i)
      if (col[i] === 0) edges[3]!.push(i)
    }
    edges[0]!.sort((a, b) => col[a]! - col[b]!)
    edges[1]!.sort((a, b) => row[a]! - row[b]!)
    edges[2]!.sort((a, b) => col[b]! - col[a]!)
    edges[3]!.sort((a, b) => row[b]! - row[a]!)
    const extra = edges.reduce((n, e) => n + e.length, 0)
    const quads = edges.reduce((n, e) => n + Math.max(0, e.length - 1), 0)
    const position = new Uint16Array((nv + extra) * 4)
    const normal = new Int8Array((nv + extra) * 4)
    const index = new Uint16Array(ni + quads * 6)
    for (let i = 0; i < nv; i++) {
      position[i * 4] = col[i]!
      position[i * 4 + 1] = z[i]!
      position[i * 4 + 2] = row[i]!
      normal[i * 4] = nx[i]!
      normal[i * 4 + 1] = nz[i]!
    }
    index.set(tri)
    const drop = Math.round((ERROR[level]! * 3 + 0.6) / 0.02)
    let v = nv
    let q = ni
    for (const e of edges) {
      for (let j = 0; j < e.length; j++) {
        const i = e[j]!
        position[v * 4] = col[i]!
        position[v * 4 + 1] = Math.max(0, z[i]! - drop)
        position[v * 4 + 2] = row[i]!
        normal[v * 4] = nx[i]!
        normal[v * 4 + 1] = nz[i]!
        if (j > 0) {
          const a = e[j - 1]!
          index[q++] = a
          index[q++] = v - 1
          index[q++] = i
          index[q++] = i
          index[q++] = v - 1
          index[q++] = v
        }
        v++
      }
    }
    out.push({ level, x, y, minZ, maxZ, position, normal, index })
  }
  return out
}
