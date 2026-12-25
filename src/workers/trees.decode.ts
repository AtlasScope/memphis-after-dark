/** Unpacks the trees: where they stand, and the skeletons of the models that are drawn branch by branch. */
import { hash32 } from '../core/random'

export interface TreeTiles {
  /** Five numbers a tile: level, x, y, first tree, how many. */
  tiles: Int32Array
  /** Four words a tree, as `treeAt` in tree.common.glsl reads them. Within a tile the most important come first. */
  records: Uint32Array
}

export const TREE_WORDS = 4
const BYTES = 9
const mix = (a: number, b: number, c: number) => hash32(Math.imul(a, 73856093) ^ Math.imul(b, 19349663) ^ Math.imul(c, 83492791))

/**
 * How closely the trees of a tile stand, 0 to 3. In a closed wood the crowns hide each other, so it may thin out much
 * sooner than a street: at `CROWDED` to this power of the usual distance.
 */
export function crowdOf(count: number, side: number): number {
  const hectare = (count / (side * side)) * 1e4
  return hectare > 90 ? 3 : hectare > 48 ? 2 : hectare > 24 ? 1 : 0
}
export const CROWDED = 0.6

/**
 * File, all little endian: int32 magic, tiles, trees, 0; for each tile int32 level, x, y, trees; then one byte plane
 * after another over all trees: differences along the tile, zigzag coded, of east and north in 1/8 m from its south-west
 * corner and of ground height in 5 cm (low and high bytes apart), height and crown radius in 0.2 m, and a code: model in
 * five bits, brightness in two, mistletoe in the last.
 */
export function decodeTrees(data: ArrayBuffer, rootMin: number, rootSize: number): TreeTiles {
  const head = new Int32Array(data, 0, 4)
  if (head[0] !== 0x54524545) throw new Error('not a tree file')
  const nt = head[1]!
  const n = head[2]!
  const dir = new Int32Array(data, 16, nt * 4)
  const b = new Uint8Array(data, 16 + nt * 16, n * BYTES)
  const tiles = new Int32Array(nt * 5)
  const records = new Uint32Array(n * TREE_WORDS)
  const asFloat = new Float32Array(records.buffer)
  const zig = (lo: number, hi: number) => {
    const v = lo | (hi << 8)
    return (v >>> 1) ^ -(v & 1)
  }
  let first = 0
  for (let k = 0; k < nt; k++) {
    const [level, tx, ty, count] = [dir[k * 4]!, dir[k * 4 + 1]!, dir[k * 4 + 2]!, dir[k * 4 + 3]!]
    tiles.set([level, tx, ty, first, count], k * 5)
    const s = rootSize / (1 << level)
    const e0 = rootMin + tx * s
    const n0 = rootMin + ty * s
    const crowd = crowdOf(count, s)
    let e = 0
    let nn = 0
    let g = 0
    const weight = new Float32Array(count)
    const raw = new Uint32Array(count * TREE_WORDS)
    const rawF = new Float32Array(raw.buffer)
    for (let i = 0; i < count; i++) {
      const j = first + i
      e += zig(b[j]!, b[n + j]!)
      nn += zig(b[2 * n + j]!, b[3 * n + j]!)
      g += zig(b[4 * n + j]!, b[5 * n + j]!)
      const height = b[6 * n + j]!
      const radius = b[7 * n + j]!
      const code = b[8 * n + j]!
      const h = mix(e + tx * 8192, nn + ty * 8192, 5)
      const east = e0 + e / 8
      const north = n0 + nn / 8
      rawF[i * 4] = east
      rawF[i * 4 + 1] = -north
      raw[i * 4 + 2] = (Math.min(65535, Math.max(0, Math.round((g * 0.05 + 60) / 0.005))) | (height << 16) | (radius << 24)) >>> 0
      // Model in the low five bits, then mistletoe and the crowd; rank; turn; brightness; how late in the year.
      const tint = Math.min(15, 4 + ((code >> 5) & 3) * 2 + (h & 3))
      raw[i * 4 + 3] = ((code & 31) | ((code >> 7) << 5) | (crowd << 6) | (((h >>> 8) & 255) << 16) | (tint << 24) | (((h >>> 20) & 15) << 28)) >>> 0
      weight[i] = height * radius * (0.35 + 1.3 * ((h >>> 12) & 255) / 255)
    }
    const order = Array.from(weight.keys()).sort((p, q) => weight[q]! - weight[p]!)
    order.forEach((from, to) => {
      const at = (first + to) * 4
      asFloat[at] = rawF[from * 4]!
      asFloat[at + 1] = rawF[from * 4 + 1]!
      records[at + 2] = raw[from * 4 + 2]!
      records[at + 3] = (raw[from * 4 + 3]! | (Math.min(255, Math.floor((to / Math.max(1, count)) * 256)) << 8)) >>> 0
    })
    first += count
  }
  return { tiles, records }
}

export interface FormInfo {
  height: number
  radius: number
  nodes: number
  sprays: number
  at: number
  gauge: number
  mist: number[][]
}

export interface Skeletons {
  /** Eight words a piece of wood, thickest first within each model. */
  wood: Uint32Array
  /** Four words a spray. */
  spray: Uint32Array
  /** For each model: first piece, pieces, first spray, sprays. */
  parts: Int32Array
  /** Radius at the thinner end of every piece, in metres. */
  thin: Float32Array
}

/** Cell of the spray sheet that holds the mistletoe. */
const MISTLETOE = 28

export function decodeForms(data: ArrayBuffer, infos: FormInfo[]): Skeletons {
  const all = new Uint8Array(data)
  let pieces = 0
  let sprays = 0
  for (const f of infos) {
    pieces += f.nodes
    sprays += f.sprays + f.mist.length
  }
  const wood = new Uint32Array(pieces * 8)
  const spray = new Uint32Array(sprays * 4)
  const thin = new Float32Array(pieces)
  const parts = new Int32Array(infos.length * 4)
  let w = 0
  let s = 0
  infos.forEach((f, model) => {
    const n = f.nodes
    const m = f.sprays
    parts[model * 4] = w
    parts[model * 4 + 2] = s
    if (n) {
      const nodes = unzig(all, f.at, n)
      const cards = unzig(all, f.at + 6 * n, m)
      let at = f.at + 6 * n + 6 * m
      const take = (k: number) => all.subarray(at, (at += k))
      const start = take(n)
      const rad = take(n)
      const open = take(n)
      const p = new Float32Array(n * 3)
      const along = new Float32Array(n)
      const r = new Float32Array(n)
      for (let i = 0; i < n; i++) {
        for (let c = 0; c < 3; c++) p[i * 3 + c] = nodes[i * 3 + c]! * 0.001 + (start[i] ? 0 : p[i * 3 - 3 + c]!)
        r[i] = 2 ** (rad[i]! / 25 - 9)
        along[i] = start[i] ? 0 : along[i - 1]! + Math.hypot(p[i * 3]! - p[i * 3 - 3]!, p[i * 3 + 1]! - p[i * 3 - 2]!, p[i * 3 + 2]! - p[i * 3 - 1]!)
      }
      const words = new Uint32Array(n * 4)
      for (let i = 0; i < n; i++) {
        const a = start[i] ? i : i - 1
        const b = i + 1 < n && !start[i + 1] ? i + 1 : i
        const t = [p[b * 3]! - p[a * 3]!, p[b * 3 + 1]! - p[a * 3 + 1]!, p[b * 3 + 2]! - p[a * 3 + 2]!] as const
        words[i * 4] = place(p[i * 3]!) | (up(p[i * 3 + 1]!) << 16)
        words[i * 4 + 1] = place(p[i * 3 + 2]!) | (Math.min(65535, Math.round(r[i]! * 40000)) << 16)
        words[i * 4 + 2] = (octa(t[0], t[1], t[2]) | (open[i]! << 24)) >>> 0
        words[i * 4 + 3] = Math.min(65535, Math.round(along[i]! / 0.002))
      }
      const list: number[] = []
      for (let i = 0; i + 1 < n; i++) if (!start[i + 1]) list.push(i)
      list.sort((i, j) => r[j + 1]! - r[i + 1]! || i - j)
      for (const i of list) {
        wood.set(words.subarray(i * 4, i * 4 + 8), w * 8)
        thin[w++] = r[i + 1]!
      }
      parts[model * 4 + 1] = list.length

      const dir = take(2 * m)
      const normal = take(2 * m)
      const sky = take(m)
      const len = take(m)
      const kind = take(m)
      const total = m + f.mist.length
      const put = (x: number, y: number, z: number, length: number, k: number, d: number, o: number, sk: number, hue: number) => {
        spray[s * 4] = place(x) | (up(y) << 16)
        spray[s * 4 + 1] = place(z) | (Math.min(255, Math.round(length * 100)) << 16) | (k << 24)
        spray[s * 4 + 2] = d | (o << 16)
        spray[s * 4 + 3] = sk | (hue << 8) | (total << 16)
        s++
      }
      for (const [x, y, z, size] of f.mist as [number, number, number, number][]) put(x, y - size, z, size * 2, MISTLETOE, octa(0, 1, 0), octa(x, 1, z), 200, 128)
      // Any first part of the list has to look like the whole tree, so the order is a shuffle.
      const c = new Float32Array(m * 3)
      for (let i = 0; i < m; i++) for (let a = 0; a < 3; a++) c[i * 3 + a] = cards[i * 3 + a]! * 0.002 + (i ? c[i * 3 - 3 + a]! : 0)
      const shuffled = Array.from({ length: m }, (_, i) => i).sort((i, j) => mix(i, model, 9) - mix(j, model, 9))
      for (const i of shuffled) {
        put(c[i * 3]!, c[i * 3 + 1]!, c[i * 3 + 2]!, len[i]! / 100, kind[i]!, dir[i]! | (dir[m + i]! << 8), normal[i]! | (normal[m + i]! << 8), sky[i]!, patch(c[i * 3]!, c[i * 3 + 1]!, c[i * 3 + 2]!, model))
      }
      parts[model * 4 + 3] = total
    }
  })
  return { wood: wood.slice(0, w * 8), spray: spray.slice(0, s * 4), parts, thin: thin.slice(0, w) }
}

/** Planes of zigzag numbers, low bytes first, axis after axis; back to x, y, z triples. */
function unzig(all: Uint8Array, at: number, n: number): Int32Array {
  const out = new Int32Array(n * 3)
  for (let c = 0; c < 3; c++) {
    for (let i = 0; i < n; i++) {
      const j = c * n + i
      const v = all[at + j]! | (all[at + 3 * n + j]! << 8)
      out[i * 3 + c] = (v >>> 1) ^ -(v & 1)
    }
  }
  return out
}

const place = (v: number) => Math.min(65535, Math.max(0, Math.round(v * 2000 + 32768)))
const up = (v: number) => Math.min(65535, Math.max(0, Math.round(v * 2000)))

/** A direction in two bytes; y is the axis of the fold, as in the shader. */
export function octa(x: number, y: number, z: number): number {
  const d = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1
  let a = x / d
  let b = z / d
  if (y < 0) [a, b] = [(1 - Math.abs(b)) * (a >= 0 ? 1 : -1), (1 - Math.abs(a)) * (b >= 0 ? 1 : -1)]
  return Math.round(a * 127 + 127) | (Math.round(b * 127 + 127) << 8)
}

/** Slow noise through the crown: neighbours turn colour and fall together. */
function patch(x: number, y: number, z: number, seed: number): number {
  const v = Math.sin(x * 0.9 + seed) + Math.sin(y * 0.8 - z * 0.5 + seed * 2.1) + Math.sin(z * 1.1 + x * 0.4 - seed)
  const noise = (mix(Math.round(x * 50), Math.round(y * 50), Math.round(z * 50)) & 255) / 255
  return Math.round(255 * Math.min(1, Math.max(0, 0.5 + v * 0.13 + (noise - 0.5) * 0.4)))
}
