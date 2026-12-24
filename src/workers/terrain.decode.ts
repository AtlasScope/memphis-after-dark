/** Unpacks terrain bundles written by pipeline/terrain.py and adds skirts that hide cracks between levels. */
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

function planes(bytes: Uint8Array, at: number, n: number, out: Uint16Array): void {
  let v = 0
  for (let i = 0; i < n; i++) {
    const u = bytes[at + i]! | (bytes[at + n + i]! << 8)
    v = (v + ((u >>> 1) ^ -(u & 1))) & 0xffff
    out[i] = v
  }
}

export function decodeTerrain(buffer: ArrayBuffer): TerrainTileData[] {
  const view = new DataView(buffer)
  const bytes = new Uint8Array(buffer)
  if (view.getUint32(0, true) !== 0x5444414d) throw new Error('Not a terrain bundle')
  const count = view.getUint32(4, true)
  let at = 8 + count * 16
  const out: TerrainTileData[] = []
  for (let k = 0; k < count; k++) {
    const h = 8 + k * 16
    const level = view.getUint16(h, true)
    const x = view.getUint16(h + 2, true)
    const y = view.getUint16(h + 4, true)
    const minZ = view.getUint16(h + 6, true) * 0.02 - 40
    const maxZ = view.getUint16(h + 8, true) * 0.02 - 40
    const nv = view.getUint16(h + 10, true)
    const ni = view.getUint32(h + 12, true)
    const col = new Uint16Array(nv)
    const row = new Uint16Array(nv)
    const z = new Uint16Array(nv)
    planes(bytes, at, nv, col)
    planes(bytes, at + 2 * nv, nv, row)
    planes(bytes, at + 4 * nv, nv, z)
    const nx = new Int8Array(buffer, at + 6 * nv, nv)
    const nz = new Int8Array(buffer, at + 7 * nv, nv)
    const tri = new Uint16Array(ni)
    planes(bytes, at + 8 * nv, ni, tri)
    at += 8 * nv + 2 * ni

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
