/** Reads mesh bundles written by pipeline/mesh_format.py. */
export interface MeshData {
  name: string
  origin: [number, number, number]
  scale: number
  /** x, y, z quantised, window pattern (0 none) */
  position: Uint16Array
  /** octahedral normal, 2 spare */
  normal: Int8Array
  /** sRGB colour, material id */
  color: Uint8Array
  /** luminance code, switch program, occlusion, ground height code (0 none) */
  glow: Uint8Array
  /** metres x 32 */
  uv: Uint16Array
  index: Uint16Array | Uint32Array
  /** How much of the index to draw to see every part down to a size, see `orderParts`. */
  steps?: Uint32Array
  /** The same model for great distances, see `gather`. */
  far?: Far
  /** window patterns, 24 numbers each, in the order of MeshBuilder.glazing() */
  glazing: Float32Array
  /** centre and radius in model space */
  sphere: [number, number, number, number]
}

/** `far`: with coarser versions for great distances. */
export function decodeMeshes(buffer: ArrayBuffer, far = false): MeshData[] {
  const v = new DataView(buffer)
  if (v.getUint32(0, true) !== 0x4d44414e) throw new Error('Not a mesh bundle')
  const count = v.getUint32(4, true)
  const text = new TextDecoder()
  let at = 8
  const take = (n: number) => {
    const a = buffer.slice(at, at + n)
    at += n
    return a
  }
  const out: MeshData[] = []
  for (let k = 0; k < count; k++) {
    const len = v.getUint8(at)
    const name = text.decode(new Uint8Array(buffer, at + 1, len))
    at += 1 + len
    const nv = v.getUint32(at, true)
    const ni = v.getUint32(at + 4, true)
    const form = v.getUint8(at + 8)
    const origin: [number, number, number] = [v.getFloat32(at + 9, true), v.getFloat32(at + 13, true), v.getFloat32(at + 17, true)]
    const scale = v.getFloat32(at + 21, true)
    at += 25
    const presets = v.getUint8(at)
    at += 1
    const glazing = new Float32Array(take(presets * 96))
    const packed = form === 2 ? unpack(new Uint8Array(buffer, at, nv * 24 + ni * 4), nv, ni) : null
    if (packed) at += nv * 24 + ni * 4
    const position = packed?.position ?? new Uint16Array(take(nv * 8))
    const top = [0, 0, 0]
    for (let i = 0; i < position.length; i += 4) for (let a = 0; a < 3; a++) if (position[i + a]! > top[a]!) top[a] = position[i + a]!
    const half = top.map((t) => (t * scale) / 2) as [number, number, number]
    const normal = packed?.normal ?? new Int8Array(take(nv * 4))
    const color = packed?.color ?? new Uint8Array(take(nv * 4))
    const glow = packed?.glow ?? new Uint8Array(take(nv * 4))
    const uv = packed?.uv ?? new Uint16Array(take(nv * 4))
    const index = packed?.index ?? (form === 1 ? new Uint32Array(take(ni * 4)) : new Uint16Array(take(ni * 2)))
    const steps = orderParts(position, index, scale)
    out.push({
      name,
      origin,
      scale,
      position,
      sphere: [origin[0] + half[0], origin[1] + half[1], origin[2] + half[2], Math.hypot(...half)],
      normal,
      color,
      glow,
      uv,
      glazing,
      index,
      steps,
      far: far ? gather(position, glow, index, scale, steps) : undefined,
    })
  }
  return out
}

/** Metres that divide the parts of a model into classes, largest first. */
export const PART_SIZES = [32, 16, 8, 4, 2, 1, 0.5, 0.25] as const
/** Share of a model's surface that may be missing when its small parts are left out. */
const SPARE = 0.1

/**
 * Puts the triangles of large parts first, in place, so that a model can be drawn without what is smaller than a pixel.
 *
 * A part is whatever hangs together, by shared corners or by corners at the same spot. Its size is the geometric mean of its two
 * longer sides, so a long thin rail counts as small. Entry k of the result says how many indices hold the parts of the classes
 * 0 to k, where class 0 is everything above the first of PART_SIZES and the last class what is below the last. A model that
 * consists of small parts keeps as many as it takes to hold nine tenths of its surface.
 */
export function orderParts(position: Uint16Array, index: Uint16Array | Uint32Array, scale: number): Uint32Array {
  const nv = position.length >> 2
  const ni = index.length
  const parent = new Uint32Array(nv)
  for (let i = 0; i < nv; i++) parent[i] = i
  const find = (i: number) => {
    while (parent[i] !== i) i = parent[i] = parent[parent[i]!]!
    return i
  }
  const join = (a: number, b: number) => {
    a = find(a)
    b = find(b)
    if (a < b) parent[b] = a
    else parent[a] = b
  }
  let bits = 4
  while (1 << bits < nv * 2) bits++
  const mask = (1 << bits) - 1
  const slots = new Int32Array(mask + 1).fill(-1)
  for (let i = 0; i < nv; i++) {
    const x = position[i * 4]!
    const y = position[i * 4 + 1]!
    const z = position[i * 4 + 2]!
    let h = Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791)
    for (h = (h ^ (h >>> 15)) & mask; ; h = (h + 1) & mask) {
      const o = slots[h]!
      if (o < 0) {
        slots[h] = i
        break
      }
      if (position[o * 4] !== x || position[o * 4 + 1] !== y || position[o * 4 + 2] !== z) continue
      join(o, i)
      break
    }
  }
  for (let i = 0; i < ni; i += 3) {
    join(index[i]!, index[i + 1]!)
    join(index[i]!, index[i + 2]!)
  }

  const low = new Uint16Array(nv * 3).fill(65535)
  const high = new Uint16Array(nv * 3)
  for (let i = 0; i < nv; i++) {
    const r = find(i) * 3
    for (let a = 0; a < 3; a++) {
      const v = position[i * 4 + a]!
      if (v < low[r + a]!) low[r + a] = v
      if (v > high[r + a]!) high[r + a] = v
    }
  }
  const last = PART_SIZES.length
  const kind = new Uint8Array(nv)
  for (let i = 0; i < nv; i++) {
    if (parent[i] !== i) continue
    const x = (high[i * 3]! - low[i * 3]!) * scale
    const y = (high[i * 3 + 1]! - low[i * 3 + 1]!) * scale
    const z = (high[i * 3 + 2]! - low[i * 3 + 2]!) * scale
    const long = Math.max(x, y, z)
    const size = Math.sqrt(long * Math.max(0.01, x + y + z - long - Math.min(x, y, z)))
    let k = 0
    while (k < last && size < PART_SIZES[k]!) k++
    kind[i] = k
  }

  const count = new Uint32Array(last + 1)
  const surface = new Float64Array(last + 1)
  for (let i = 0; i < ni; i += 3) {
    const a = index[i]! * 4
    const b = index[i + 1]! * 4
    const c = index[i + 2]! * 4
    const k = kind[find(index[i]!)]!
    const ux = position[b]! - position[a]!
    const uy = position[b + 1]! - position[a + 1]!
    const uz = position[b + 2]! - position[a + 2]!
    const vx = position[c]! - position[a]!
    const vy = position[c + 1]! - position[a + 1]!
    const vz = position[c + 2]! - position[a + 2]!
    count[k]! += 3
    surface[k]! += Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
  }
  const at = new Uint32Array(last + 1)
  for (let k = 1; k <= last; k++) at[k] = at[k - 1]! + count[k - 1]!
  const steps = at.map((x, k) => x + count[k]!)
  const from = index.slice()
  for (let i = 0; i < ni; i += 3) {
    const k = kind[find(from[i]!)]!
    index.set(from.subarray(i, i + 3), at[k]!)
    at[k]! += 3
  }
  const all = surface.reduce((s, x) => s + x, 0)
  let need = last
  for (let left = 0; need > 0 && left + surface[need]! <= SPARE * all; need--) left += surface[need]!
  steps.fill(steps[need]!, 0, need)
  return steps
}

/** How many indices to draw when nothing smaller than `tiny` metres can be seen. */
export function partsAbove(steps: Uint32Array, tiny: number): number {
  let k = 0
  while (k < PART_SIZES.length && PART_SIZES[k]! > tiny) k++
  return steps[k]!
}

/** Edges, in metres, of the cells in which the corners of a model are gathered when it is far away. Each is twice the one before. */
export const CELLS = [1, 2, 4, 8, 16] as const

/** Code of the luminance from which a thing is seen although it is thinner than a pixel: 33 cd/m2. The shader knows it too. */
const BRIGHT = 150

export interface Far {
  /** The index of the model, and after it the triangles that are left for each size of cell. */
  index: Uint16Array | Uint32Array
  /** Where the triangles for each size begin, and where the last ones end. */
  starts: Uint32Array
  /** Edge of the smallest cell in steps of the quantised positions. */
  unit: number
}

/**
 * Thins a model out for great distances. All corners in one cell of a grid count as one, so most triangles shrink to a line or
 * lie on top of another one, and these are left out. What is left is drawn with the same corners, which solid.vert.glsl moves
 * to the middle of their cells: no hole opens, and nothing moves by more than a cell. Parts smaller than a cell go as they do
 * in `orderParts`. Bright things stay whole, since a thread of light is seen however thin it is.
 */
export function gather(position: Uint16Array, glow: Uint8Array, index: Uint16Array | Uint32Array, scale: number, steps: Uint32Array): Far {
  const nv = position.length >> 2
  const unit = Math.max(1, Math.round(CELLS[0] / scale))
  let bits = 4
  while (1 << bits < nv * 2) bits++
  const mask = (1 << bits) - 1
  const slots = new Int32Array(mask + 1)

  // The cells that hold corners: three numbers each, in the order in which they were met.
  let cells = 0
  let at = new Uint16Array(nv * 3)
  const add = (x: number, y: number, z: number): number => {
    let h = Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791)
    for (h = (h ^ (h >>> 15)) & mask; ; h = (h + 1) & mask) {
      const o = slots[h]!
      if (o < 0) {
        slots[h] = cells
        at[cells * 3] = x
        at[cells * 3 + 1] = y
        at[cells * 3 + 2] = z
        return cells++
      }
      if (at[o * 3] === x && at[o * 3 + 1] === y && at[o * 3 + 2] === z) return o
    }
  }
  slots.fill(-1)
  const cellOf = new Uint32Array(nv)
  for (let v = 0; v < nv; v++) cellOf[v] = add(Math.floor(position[v * 4]! / unit), Math.floor(position[v * 4 + 1]! / unit), Math.floor(position[v * 4 + 2]! / unit))

  let left = new Uint32Array(partsAbove(steps, CELLS[0]) / 3)
  for (let t = 0; t < left.length; t++) left[t] = t * 3
  const kept: Uint32Array[] = []
  CELLS.forEach((size, k) => {
    if (k > 0) {
      // Eight cells make one of the next size.
      const [before, count] = [at, cells]
      at = new Uint16Array(count * 3)
      cells = 0
      slots.fill(-1)
      const into = new Uint32Array(count)
      for (let c = 0; c < count; c++) into[c] = add(before[c * 3]! >> 1, before[c * 3 + 1]! >> 1, before[c * 3 + 2]! >> 1)
      for (let v = 0; v < nv; v++) cellOf[v] = into[cellOf[v]!]!
    }
    const end = partsAbove(steps, size)
    let room = 4
    while (1 << room < left.length * 2) room++
    const seen = new Int32Array(1 << room).fill(-1)
    const last = (1 << room) - 1
    const corners = new Uint32Array(left.length * 3)
    let n = 0
    for (const i of left) {
      if (i >= end) break // smaller parts come later
      if (glow[index[i]! * 4]! < BRIGHT) {
        let a = cellOf[index[i]!]!
        let b = cellOf[index[i + 1]!]!
        let c = cellOf[index[i + 2]!]!
        if (a === b || b === c || a === c) continue
        // The same triangle always begins with the same corner, and one seen from behind is another one.
        if (b < a && b < c) [a, b, c] = [b, c, a]
        else if (c < a && c < b) [a, b, c] = [c, a, b]
        let h = Math.imul(a, 73856093) ^ Math.imul(b, 19349663) ^ Math.imul(c, 83492791)
        let known = false
        for (h = (h ^ (h >>> 15)) & last; ; h = (h + 1) & last) {
          const o = seen[h]!
          if (o < 0) break
          if (corners[o * 3] === a && corners[o * 3 + 1] === b && corners[o * 3 + 2] === c) {
            known = true
            break
          }
        }
        if (known) continue
        seen[h] = n
        corners[n * 3] = a
        corners[n * 3 + 1] = b
        corners[n * 3 + 2] = c
      }
      left[n++] = i
    }
    kept.push(left.slice(0, n))
    left = left.slice(0, n)
  })

  const starts = new Uint32Array(CELLS.length + 1)
  starts[0] = index.length
  kept.forEach((k, i) => (starts[i + 1] = starts[i]! + k.length * 3))
  const all = index.length && nv > 65535 ? new Uint32Array(starts.at(-1)!) : new Uint16Array(starts.at(-1)!)
  all.set(index)
  let o = index.length
  for (const list of kept)
    for (const i of list) {
      all[o++] = index[i]!
      all[o++] = index[i + 1]!
      all[o++] = index[i + 2]!
    }
  return { index: all, starts, unit }
}

/** Undoes `pack` of mesh_format.py: every column holds differences to the vertex before, low bytes first, then high bytes. */
function unpack(bytes: Uint8Array, nv: number, ni: number) {
  let at = 0
  const words = (width: number) => {
    const out = new Uint16Array(nv * width)
    for (let k = 0; k < width; k++, at += nv * 2) {
      let x = 0
      for (let i = 0; i < nv; i++) {
        const z = bytes[at + i]! | (bytes[at + nv + i]! << 8)
        x = (x + ((z >>> 1) ^ -(z & 1))) & 0xffff
        out[i * width + k] = x
      }
    }
    return out
  }
  const small = <T extends Uint8Array | Int8Array>(out: T): T => {
    for (let k = 0; k < 4; k++, at += nv) {
      let x = 0
      for (let i = 0; i < nv; i++) {
        x = (x + bytes[at + i]!) & 0xff
        out[i * 4 + k] = x
      }
    }
    return out
  }
  const position = words(4)
  const normal = small(new Int8Array(nv * 4))
  const color = small(new Uint8Array(nv * 4))
  const glow = small(new Uint8Array(nv * 4))
  const uv = words(2)
  const index = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni)
  let fresh = 0
  for (let i = 0; i < ni; i++) {
    const back = bytes[at + i]! | (bytes[at + ni + i]! << 8) | (bytes[at + 2 * ni + i]! << 16)
    index[i] = fresh - back
    if (back === 0) fresh++
  }
  return { position, normal, color, glow, uv, index }
}
