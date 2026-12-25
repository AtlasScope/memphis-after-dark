/** Reads models/bridges.bin, written by pipeline/models/bridges: bars of steel as records, everything solid as triangles. */

export interface BridgeHead {
  bars: number
  /** Bars drawn or skipped together: base x y z, centre x y z, radius, direction across (x, z), bars per level of detail, zone. */
  blocks: number[][]
  step: number
  uv: number
  solids: Record<string, { vertices: number; indices: number; cells: number[][] }>
  /** Which bridge a zone belongs to, and its channel: 0 none, 1 road, 2 rail. */
  zones: [bridge: string, channel: number][]
  /** Frame of the three older bridges. */
  frame: { origin: number[]; along: number[]; across: number[] }
  /** sRGB red, green, blue, roughness, metal, rust, chalk, spare. */
  paints: number[][]
  /** Stretches of deck, entries of eight numbers. First the colour (linear red, green, blue), how worn it is, and the
   *  worn lanes: reference, offset, width, number. Then the painted lines: reference (centre line, right curb, left curb),
   *  offset, width, kind, from, to, and offset and width at the far end. */
  layouts: number[][][]
  lights: [kind: string, x: number, y: number, z: number, a: number, b: number][]
  signs: [name: string, corner: number[], along: number[], up: number[]][]
  atlas?: { width: number; height: number; at: Record<string, [number, number, number, number]> }
  at: Record<string, [offset: number, length: number]>
}

export interface BridgeSolid {
  name: string
  /** World metres. */
  position: Float32Array
  /** Octahedral normal, then the place in the light shows: 0 outside them, else 1 at the lower to 127 at the upper chord; how
   *  much of the sky gets there, 0 to 127. */
  normal: Int8Array
  /** Material and channel (upper half), paint or lane layout, lamp light, height above the ground in quarter metres. */
  look: Uint8Array
  /** Four texture numbers in 1/32 m, the meaning depends on the material. */
  uv: Int16Array
  /** Large shapes first, gusset plates after them. */
  index: Uint32Array
  /** How many indices the large shapes take. */
  coarse: number
  sphere: [x: number, y: number, z: number, radius: number]
  /** For picking: centre x y z, radius, first index, count. */
  cells: Float32Array
}

export interface BridgeFile {
  head: BridgeHead
  /** Twelve whole numbers a bar, three texels, padded to full rows of TABLE_WIDTH. */
  table: Uint32Array
  rows: number
  /** Middle x y z and half the length of every bar. */
  place: Float32Array
  /** Width and depth of its section. */
  girth: Float32Array
  /** Level of detail, shape in the upper half. */
  kind: Uint8Array
  /** What lies on what: 1 to 6 upwards through the deck of a railway bridge, 0 all else on the three old bridges, 7 the
   *  bridges north of them. */
  layer: Uint8Array
  solids: BridgeSolid[]
  atlas: Uint8Array | null
}

/** Texels in a row of the table: 512 bars. */
export const TABLE_WIDTH = 1536

const bits = new Float32Array(1)
const asBits = new Uint32Array(bits.buffer)

function readBars(raw: ArrayBuffer, at: number, head: BridgeHead): Pick<BridgeFile, 'table' | 'rows' | 'place' | 'girth' | 'kind' | 'layer'> {
  const n = head.bars
  let o = at
  const wide = (signed: boolean) => {
    const a = signed ? new Int16Array(raw, o, n) : new Uint16Array(raw, o, n)
    o += 2 * n
    return a
  }
  const px = wide(false)
  const py = wide(false)
  const pz = wide(false)
  const dx = wide(true)
  const dy = wide(true)
  const dz = wide(true)
  const nx = wide(true)
  const nz = wide(true)
  const w = wide(false)
  const d = wide(false)
  const u0 = wide(false)
  const u1 = wide(false)
  const bytes = Array.from({ length: 12 }, () => {
    const a = new Uint8Array(raw, o, n)
    o += n
    return a
  })
  const [shape, paint, cls, seed, p0, p1, p2, period, v0, v1, l0, l1] = bytes as [Uint8Array, Uint8Array, Uint8Array, Uint8Array, Uint8Array, Uint8Array, Uint8Array, Uint8Array, Uint8Array, Uint8Array, Uint8Array, Uint8Array]

  const rows = Math.ceil((n * 3) / TABLE_WIDTH)
  const table = new Uint32Array(rows * TABLE_WIDTH * 4)
  const place = new Float32Array(n * 4)
  const girth = new Float32Array(n * 2)
  const kind = new Uint8Array(n)
  const layer = new Uint8Array(n)
  const float = (v: number) => {
    bits[0] = v
    return asBits[0]!
  }
  let i = 0
  for (const b of head.blocks) {
    const count = b[9]! + b[10]! + b[11]! + b[12]! + b[13]! + b[14]!
    const channel = head.zones[b[15]!]![1]
    for (const end = i + count; i < end; i++) {
      const x = b[0]! + px[i]! * head.step
      const y = b[1]! + py[i]! * head.step
      const z = b[2]! + pz[i]! * head.step
      const ex = dx[i]! * head.step
      const ey = dy[i]! * head.step
      const ez = dz[i]! * head.step
      const t = i * 12
      table[t] = float(x)
      table[t + 1] = float(y)
      table[t + 2] = float(z)
      table[t + 3] = w[i]! | (d[i]! << 16)
      table[t + 4] = float(x + ex)
      table[t + 5] = float(y + ey)
      table[t + 6] = float(z + ez)
      table[t + 7] = (nx[i]! & 0xffff) | (nz[i]! << 16)
      table[t + 8] = (shape[i]! & 0x7f) | (paint[i]! << 8) | ((cls[i]! >> 3) << 16) | (channel << 21) | (seed[i]! << 24)
      table[t + 9] = (p0[i]! & 31) | (p1[i]! << 8) | (p2[i]! << 16) | (period[i]! << 24)
      table[t + 10] = u0[i]! | (u1[i]! << 16)
      table[t + 11] = v0[i]! | (v1[i]! << 8) | (l0[i]! << 16) | (l1[i]! << 24)
      place[i * 4] = x + ex / 2
      place[i * 4 + 1] = y + ey / 2
      place[i * 4 + 2] = z + ez / 2
      place[i * 4 + 3] = Math.hypot(ex, ey, ez) / 2
      girth[i * 2] = w[i]! / 1000
      girth[i * 2 + 1] = d[i]! / 1000
      kind[i] = (cls[i]! & 7) | ((shape[i]! & 7) << 4)
      layer[i] = p0[i]! >> 5
    }
  }
  return { table, rows, place, girth, kind, layer }
}

function readSolid(raw: ArrayBuffer, base: number, head: BridgeHead, name: string): BridgeSolid {
  const { vertices: nv, indices: ni, cells } = head.solids[name]!
  let o = base + head.at[name + '_v']![0]
  const take = <T>(make: (at: number) => T, size: number): T => {
    const a = make(o)
    o += size * nv
    return a
  }
  const u16 = (at: number) => new Uint16Array(raw, at, nv)
  const i8 = (at: number) => new Int8Array(raw, at, nv)
  const u8 = (at: number) => new Uint8Array(raw, at, nv)
  const i16 = (at: number) => new Int16Array(raw, at, nv)
  const q = [take(u16, 2), take(u16, 2), take(u16, 2)] as const
  const ox = take(i8, 1)
  const oz = take(i8, 1)
  const material = take(u8, 1)
  const paint = take(u8, 1)
  const t = [take(i16, 2), take(i16, 2), take(i16, 2), take(i16, 2)] as const
  const lamp = take(u8, 1)
  const high = take(u8, 1)
  const lit = take(u8, 1)
  const open = take(u8, 1)

  const position = new Float32Array(nv * 3)
  const normal = new Int8Array(nv * 4)
  const look = new Uint8Array(nv * 4)
  const uv = new Int16Array(nv * 4)
  const steps = new Int32Array(raw, base + head.at[name + '_i']![0], ni)
  const index = new Uint32Array(ni)
  const coarse = cells.reduce((s, c) => s + c[10]!, 0)
  const table = new Float32Array(cells.length * 6)
  const lo = [Infinity, Infinity, Infinity]
  const hi = [-Infinity, -Infinity, -Infinity]
  let v = 0
  let i = 0
  let big = 0
  let small = coarse
  cells.forEach((c, k) => {
    const first = v
    for (const end = v + c[4]!; v < end; v++) {
      for (let a = 0; a < 3; a++) {
        const p = c[a]! + q[a]![v]! * c[3]!
        position[v * 3 + a] = p
        if (p < lo[a]!) lo[a] = p
        if (p > hi[a]!) hi[a] = p
      }
      normal[v * 4] = ox[v]!
      normal[v * 4 + 1] = oz[v]!
      normal[v * 4 + 2] = Math.min(127, Math.ceil(lit[v]! / 2))
      normal[v * 4 + 3] = open[v]! >> 1
      look[v * 4] = material[v]!
      look[v * 4 + 1] = paint[v]!
      look[v * 4 + 2] = lamp[v]!
      look[v * 4 + 3] = high[v]!
      for (let a = 0; a < 4; a++) uv[v * 4 + a] = t[a]![v]!
    }
    table.set([c[6]!, c[7]!, c[8]!, c[9]!, big, c[10]!], k * 6)
    let last = first
    for (let j = 0; j < c[5]!; j++, i++) {
      last += steps[i]!
      if (j < c[10]!) index[big++] = last
      else index[small++] = last
    }
  })
  const half = lo.map((a, k) => (hi[k]! - a) / 2)
  return {
    name,
    position,
    normal,
    look,
    uv,
    index,
    coarse,
    cells: table,
    sphere: [lo[0]! + half[0]!, lo[1]! + half[1]!, lo[2]! + half[2]!, Math.hypot(...half)],
  }
}

/** Expects the file already inflated. */
export function decodeBridges(raw: ArrayBuffer): BridgeFile {
  const size = new DataView(raw).getUint32(0, true)
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, size))) as BridgeHead
  const base = 4 + size
  const atlas = head.at['atlas']
  return {
    head,
    ...readBars(raw, base + head.at['steel']![0], head),
    solids: Object.keys(head.solids).map((name) => readSolid(raw, base, head, name)),
    atlas: atlas ? new Uint8Array(raw.slice(base + atlas[0], base + atlas[0] + atlas[1])) : null,
  }
}

/** What may be handed over to the main thread without copying. */
export function bridgeBuffers(f: BridgeFile): ArrayBufferLike[] {
  const all = [f.table, f.place, f.girth, f.kind, f.layer, ...f.solids.flatMap((s) => [s.position, s.normal, s.look, s.uv, s.index, s.cells])]
  if (f.atlas) all.push(f.atlas)
  return all.map((a) => a.buffer)
}
