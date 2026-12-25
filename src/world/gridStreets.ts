/**
 * Poles and wires along the streets: those of the map, and those that the lamps of the older city stand for.
 *
 * OpenStreetMap has the wooden poles of the suburbs and of the south side, but hardly any in Midtown, Binghampton or North
 * Memphis. There the street lamps hang on wooden poles as well (pipeline/lights.py), and such a pole always stands in a
 * line of wires. So where two of them follow each other on the same side of a street, wires are strung from one to the
 * next. Which of these streets really has them is not surveyed.
 */
import { hash01 } from '../core/random'
import { decodeGrid, poleHeight, type GridFile } from './grid.decode'
import { decodeLamps, type Lamps } from './lights.decode'

/** The farthest two poles of a line may stand apart, and how far a line may jump over a lamp on a steel post, metres. */
const SPAN = 96
const JUMP = 138

export interface LampLines {
  /** East, north and height of the foot of each pole, and whether a lamp hangs there. */
  e: number[]
  n: number[]
  y: number[]
  lamp: number[]
  /** Pairs of neighbours, and for each pole the first pole of its line. */
  pairs: [number, number][]
  root: number[]
}

/** Points sorted into squares, so that the ones around a place are found without looking at all of them. */
class Near {
  private west: number
  private south: number
  private wide: number
  private high: number
  private start: Int32Array
  private list: Int32Array

  constructor(
    private size: number,
    private e: ArrayLike<number>,
    private n: ArrayLike<number>,
    use: Uint8Array | null,
  ) {
    let [w, x, q, m] = [Infinity, -Infinity, Infinity, -Infinity]
    for (let i = 0; i < e.length; i++) {
      w = Math.min(w, e[i]!)
      x = Math.max(x, e[i]!)
      q = Math.min(q, n[i]!)
      m = Math.max(m, n[i]!)
    }
    this.west = w
    this.south = q
    this.wide = e.length ? Math.floor((x - w) / size) + 1 : 0
    this.high = e.length ? Math.floor((m - q) / size) + 1 : 0
    const count = new Int32Array(this.wide * this.high + 1)
    const cell = (i: number) => Math.floor((n[i]! - q) / size) * this.wide + Math.floor((e[i]! - w) / size)
    for (let i = 0; i < e.length; i++) if (!use || use[i]) count[cell(i) + 1]!++
    for (let i = 1; i < count.length; i++) count[i]! += count[i - 1]!
    this.start = count
    const free = count.slice()
    this.list = new Int32Array(count[count.length - 1]!)
    for (let i = 0; i < e.length; i++) if (!use || use[i]) this.list[free[cell(i)]!++] = i
  }

  /** The nearest point that `fits`, closer than `within` (at most the size of a square); -1 if there is none. */
  find(e: number, n: number, within: number, fits: (i: number, de: number, dn: number, l: number) => boolean): number {
    const { size, wide, high, start, list } = this
    const [x, y] = [Math.floor((e - this.west) / size), Math.floor((n - this.south) / size)]
    let best = -1
    let near = within * within
    for (let j = Math.max(y - 1, 0); j <= Math.min(y + 1, high - 1); j++) {
      const to = start[j * wide + Math.min(x + 1, wide - 1) + 1]!
      for (let k = start[j * wide + Math.max(x - 1, 0)]!; k < to; k++) {
        const i = list[k]!
        const de = this.e[i]! - e
        const dn = this.n[i]! - n
        const l = de * de + dn * dn
        if (l >= near || !fits(i, de, dn, l)) continue
        near = l
        best = i
      }
    }
    return best
  }
}

/** Lines along the lamps on wooden poles. `e`, `n`: poles that are on the map already. */
export function linesOfLamps(lamps: Lamps, e: ArrayLike<number>, n: ArrayLike<number>): LampLines {
  const post = new Uint8Array(lamps.count)
  const wood = new Uint8Array(lamps.count)
  const mapped = new Near(SPAN, e, n, null)
  const any = () => true
  for (let i = 0; i < lamps.count; i++) {
    if (lamps.kind[i]! > 1 || lamps.flags[i]! & 1) continue
    post[i] = 1
    if (lamps.flags[i]! & 2 && mapped.find(lamps.e[i]!, lamps.n[i]!, 1.6, any) < 0) wood[i] = 1
  }
  const all = new Near(SPAN, lamps.e, lamps.n, post)
  const [cos, sin] = [Math.cos, Math.sin].map((f) => Float32Array.from({ length: 256 }, (_, k) => f((k / 128) * Math.PI))) as [Float32Array, Float32Array]
  /** The next lamp along the street, to the left or right of the arm: same side, straight on. */
  const next = (i: number, way: number, from = i): number => {
    const [ae, an] = [cos[lamps.az[i]!]!, sin[lamps.az[i]!]!]
    return all.find(lamps.e[from]!, lamps.n[from]!, SPAN, (j, de, dn, l) => {
      if (l < 144) return false
      const straight = (dn * ae - de * an) * way
      if (straight <= 0) return false
      const same = cos[lamps.az[j]!]! * ae + sin[lamps.az[j]!]! * an
      return same > -0.5 && straight * straight > (same > 0.85 ? 0.9216 : 0.976) * l
    })
  }
  const out: LampLines = { e: [], n: [], y: [], lamp: [], pairs: [], root: [] }
  const at = new Map<number, number>()
  const pole = (i: number): number => {
    let k = at.get(i)
    if (k === undefined) {
      at.set(i, (k = out.e.length))
      out.e.push(lamps.e[i]!)
      out.n.push(lamps.n[i]!)
      out.y.push(lamps.y[i]!)
      out.lamp.push(1)
      out.root.push(k)
    }
    return k
  }
  const top = (k: number): number => {
    while (out.root[k] !== k) k = out.root[k] = out.root[out.root[k]!]!
    return k
  }
  const join = (a: number, b: number): void => {
    out.pairs.push([a, b])
    const [p, q] = [top(a), top(b)]
    out.root[Math.max(p, q)] = Math.min(p, q)
  }
  for (let i = 0; i < lamps.count; i++) {
    if (!wood[i]) continue
    for (const way of [1, -1]) {
      const j = next(i, way)
      if (j < 0) continue
      if (wood[j]) {
        // Both must see each other as the next one, and each pair counts once
        if (i < j && (next(j, 1) === i || next(j, -1) === i)) join(pole(i), pole(j))
        continue
      }
      // A lamp on a post of its own: the line goes past it, held by a pole a few steps further on
      const k = next(i, way, j)
      if (k < 0 || !wood[k] || k < i) continue
      const l = Math.hypot(lamps.e[k]! - lamps.e[i]!, lamps.n[k]! - lamps.n[i]!)
      if (l > JUMP) continue
      let t = 0.5
      if (Math.abs(l * t - Math.hypot(lamps.e[j]! - lamps.e[i]!, lamps.n[j]! - lamps.n[i]!)) < 4) t = Math.min(0.62, 0.5 + 5 / l)
      const m = out.e.length
      out.e.push(lamps.e[i]! + (lamps.e[k]! - lamps.e[i]!) * t)
      out.n.push(lamps.n[i]! + (lamps.n[k]! - lamps.n[i]!) * t)
      out.y.push(lamps.y[i]! + (lamps.y[k]! - lamps.y[i]!) * t)
      out.lamp.push(0)
      out.root.push(m)
      join(pole(i), m)
      join(m, pole(k))
    }
  }
  for (let k = 0; k < out.root.length; k++) out.root[k] = top(k)
  return out
}

/** The same file with these lines added behind the poles of the map. */
export function withLines(file: GridFile, lines: LampLines): GridFile {
  const s = file.supports
  const more = lines.e.length
  const grown = <T extends Float32Array | Uint8Array | Uint32Array>(a: T, by: number): T => {
    const b = new (a.constructor as new (n: number) => T)(a.length + by)
    b.set(a as never)
    return b
  }
  const kind = (name: string) =>
    Math.max(
      0,
      file.kinds.findIndex((k) => k.name === name),
    )
  const KINDS = [kind('s1'), kind('s1c'), kind('s3'), kind('s3c')]
  const t = {
    count: s.count + more,
    x: grown(s.x, more),
    y: grown(s.y, more),
    z: grown(s.z, more),
    turn: grown(s.turn, more),
    height: grown(s.height, more),
    kind: grown(s.kind, more),
    pull: grown(s.pull, more),
    lamp: grown(s.lamp, more),
  }
  const [de, dn] = [new Float32Array(more), new Float32Array(more)]
  for (const [a, b] of lines.pairs) {
    const [e, n] = [lines.e[b]! - lines.e[a]!, lines.n[b]! - lines.n[a]!]
    const l = Math.hypot(e, n) || 1
    // Whichever end comes first, both poles must face the same way
    for (const k of [a, b]) {
      const way = de[k]! * e + dn[k]! * n < 0 ? -1 : 1
      de[k]! += (way * e) / l
      dn[k]! += (way * n) / l
    }
  }
  const three = (k: number) => hash01(lines.root[k]!, 331) < 0.6
  for (let k = 0, i = s.count; k < more; k++, i++) {
    t.x[i] = lines.e[k]!
    t.y[i] = lines.y[k]!
    t.z[i] = -lines.n[k]!
    t.turn[i] = Math.atan2(de[k]!, dn[k]!)
    t.kind[i] = KINDS[(three(k) ? 2 : 0) + (hash01(k, 332) < 0.34 ? 1 : 0)]!
    t.lamp[i] = lines.lamp[k]!
    t.height[i] = poleHeight(i, file.kinds[t.kind[i]!]!.size[0]!, lines.lamp[k] === 1)
  }
  const n = lines.pairs.length
  const spans = { count: file.spans.count + n, a: grown(file.spans.a, n), b: grown(file.spans.b, n), wires: grown(file.spans.wires, n), luck: grown(file.spans.luck, n) }
  lines.pairs.forEach(([a, b], k) => {
    const i = file.spans.count + k
    spans.a[i] = s.count + a
    spans.b[i] = s.count + b
    spans.wires[i] = three(a) ? 3 : 1
    spans.luck[i] = hash01(lines.root[a]!, 333)
  })
  return { ...file, supports: t, spans, bare: grown(file.bare, more) }
}

const CELL = 512

/** Poles and spans of the streets by squares of 512 m. */
export interface Streets {
  /** Numbers of poles and of spans, square after square. */
  poles: Uint32Array
  spans: Uint32Array
  /** Middle of each square, and where its share of the two lists begins and ends. */
  cells: { x: number; z: number; poles: [number, number]; spans: [number, number] }[]
}
export const STREET_CELL = CELL

function sorted(file: GridFile): Streets {
  const s = file.supports
  const map = new Map<number, { x: number; z: number; poles: number[]; spans: number[] }>()
  const at = (x: number, z: number) => {
    const [i, k] = [Math.floor(x / CELL), Math.floor(z / CELL)]
    const key = (i + 512) * 1024 + k + 512
    let c = map.get(key)
    if (!c) map.set(key, (c = { x: (i + 0.5) * CELL, z: (k + 0.5) * CELL, poles: [], spans: [] }))
    return c
  }
  for (let i = file.street; i < s.count; i++) if (!file.bare[i]) at(s.x[i]!, s.z[i]!).poles.push(i)
  for (let i = 0; i < file.spans.count; i++) {
    const [a, b] = [file.spans.a[i]!, file.spans.b[i]!]
    at((s.x[a]! + s.x[b]!) / 2, (s.z[a]! + s.z[b]!) / 2).spans.push(i)
  }
  const out: Streets = { poles: new Uint32Array(s.count - file.street), spans: new Uint32Array(file.spans.count), cells: [] }
  let [p, q] = [0, 0]
  for (const c of map.values()) {
    out.poles.set(c.poles, p)
    out.spans.set(c.spans, q)
    out.cells.push({ x: c.x, z: c.z, poles: [p, (p += c.poles.length)], spans: [q, (q += c.spans.length)] })
  }
  return out
}

/** All of the above in one go, for a worker: grid.bin and, if there is one, lamps.bin, both unpacked. */
export function openGrid(grid: ArrayBuffer, lamps: ArrayBuffer | null): { file: GridFile; streets: Streets } {
  let file = decodeGrid(grid)
  if (lamps) {
    const s = file.supports
    file = withLines(
      file,
      linesOfLamps(
        decodeLamps(lamps),
        s.x.subarray(file.street),
        s.z.subarray(file.street).map((z) => -z),
      ),
    )
  }
  return { file, streets: sorted(file) }
}

/** What can be handed from the worker to the page without a copy. */
export function gridBuffers({ file, streets }: { file: GridFile; streets: Streets }): Transferable[] {
  const s = file.supports
  const { spans } = file
  const list = [
    file.bars,
    s.x,
    s.y,
    s.z,
    s.turn,
    s.height,
    s.kind,
    s.pull,
    s.lamp,
    file.wires,
    file.loops,
    spans.a,
    spans.b,
    spans.wires,
    spans.luck,
    file.bare,
    file.units,
    streets.poles,
    streets.spans,
  ]
  return [...new Set(list.map((a) => a.buffer))] as Transferable[]
}
