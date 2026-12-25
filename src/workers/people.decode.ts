/**
 * Unpacks the figures and their movement (pipeline/people.py) into what the graphics card reads: corners of triangles in
 * chunks of 64, and a table of bones with one row per frame of every loop. Nothing here touches the page or WebGL.
 */

export const CHUNK = 64
export const MESH_WIDTH = 2048
/** Rows of the table of bones in one column, bones in a half, and texels in a row. */
export const ROWS = 2048
export const BONES = 12
export const ROW = BONES * 2
/** Skeletons in the order of the files. */
export const FRAMES = ['man', 'woman', 'child', 'dog'] as const
export type FrameName = (typeof FRAMES)[number]
/** Near, middle, far. */
export const LEVELS = 3

export interface Packed<T> {
  head: T
  arrays: Record<string, Int8Array | Uint8Array | Int16Array | Uint16Array>
}

/** The length of the head, the head as JSON, then plain arrays. */
export function unpack<T>(raw: ArrayBuffer): Packed<T> {
  const size = new DataView(raw).getUint32(0, true)
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, size))) as T & { arrays: Record<string, [type: string, at: number, n: number]> }
  const arrays: Packed<T>['arrays'] = {}
  for (const [name, [type, at, n]] of Object.entries(head.arrays)) {
    const from = 4 + size + at
    arrays[name] = type === 'i2' ? new Int16Array(raw, from, n) : type === 'u2' ? new Uint16Array(raw, from, n) : type === 'i1' ? new Int8Array(raw, from, n) : new Uint8Array(raw, from, n)
  }
  return { head, arrays }
}

export interface FiguresHead {
  /** Name, level, points and triangles. Names read `man/body/suit`, `woman/hair/afro`, `thing/cup`, `dog`. */
  pieces: [name: string, level: number, points: number, triangles: number][]
  frames: Record<string, { eye: number[]; mouth: number[]; chin: number; top: number }>
}

export interface ClipHead {
  name: string
  frames: number
  seconds: number
  beats: number
  /** Metres walked in one round, for each skeleton; 0 where time drives the loop. */
  stride?: number[] | 0
  low?: number
  high?: number
}
export interface MotionHead {
  low: string[]
  high: string[]
  parents: Record<string, string | null>
  clips: ClipHead[]
  joints: Record<string, Record<string, [number, number, number]>>
}

export interface Clip {
  name: string
  frames: number
  seconds: number
  beats: number
  stride: number[]
  /** First row for each skeleton, -1 where the loop has no such half. */
  low: number[]
  high: number[]
}

export interface Piece {
  /** First chunk and number of chunks of each level. */
  first: [number, number, number]
  count: [number, number, number]
}

export interface PeopleData {
  /** Four numbers a corner, `MESH_WIDTH` corners a row. */
  corners: Uint32Array<ArrayBuffer>
  height: number
  /** Everything that has levels of its own, by name. */
  pieces: Record<string, Piece>
  /** Whole figures for far away: first chunk, then outfits times hair, by skeleton. */
  far: { first: number; outfits: string[]; hairs: string[] }[]
  clips: Clip[]
  /** Half floats, four a texel. */
  bones: Uint16Array<ArrayBuffer>
  bonesWidth: number
  /** Eye, mouth, chin and top of the head for each skeleton: 8 numbers. */
  faces: Float32Array<ArrayBuffer>
}

const half = new Float32Array(1)
const bits = new Uint32Array(half.buffer)
/** A number as the bits of a 16 bit float. */
export function toHalf(v: number): number {
  half[0] = v
  const x = bits[0]!
  const sign = (x >>> 16) & 0x8000
  const e = ((x >>> 23) & 0xff) - 112
  if (e <= 0) return sign | (e < -10 ? 0 : ((x & 0x7fffff) | 0x800000) >> (14 - e))
  if (e >= 31) return sign | 0x7bff
  const r = sign | (e << 10) | ((x & 0x7fffff) >> 13)
  return x & 0x1000 ? r + 1 : r
}

/** Where things that a hand or a back holds move when another body holds them, and how much smaller they are. */
interface Lent {
  shift: Float32Array
  scale: number
}

export function decodeFigures(raw: ArrayBuffer, joints: MotionHead['joints'], slots: readonly string[]): Pick<PeopleData, 'corners' | 'height' | 'pieces' | 'far' | 'faces'> {
  const { head, arrays } = unpack<FiguresHead>(raw)
  const { points, heavy, normals, bones, weight, paint, open, zones, faces } = arrays as Record<string, Int16Array>
  const total = weight!.length
  // Points and corners of every piece
  const at: { name: string; level: number; p: number; n: number; f: number; m: number }[] = []
  let p = 0
  let f = 0
  for (const [name, level, n, m] of head.pieces) {
    at.push({ name, level, p, n, f, m })
    p += n
    f += m
  }
  const xyz = new Int32Array(total * 3)
  for (const a of at) {
    for (let k = 0; k < 3; k++) {
      let v = 0
      for (let i = a.p; i < a.p + a.n; i++) xyz[i * 3 + k] = v = (v + points![k * total + i]!) << 16 >> 16
    }
  }
  // A thing is held by three bodies
  const lent = FRAMES.slice(0, 3).map((who): Lent => {
    const shift = new Float32Array(slots.length * 3)
    slots.forEach((b, i) => {
      const own = joints[who]![b]
      const his = joints.man![b]
      if (own && his) for (let k = 0; k < 3; k++) shift[i * 3 + k] = own[k]! - his[k]!
    })
    return { shift, scale: joints[who]!.neck![1] / joints.man!.neck![1] }
  })
  const root = slots.indexOf('root')
  const prop = slots.indexOf('prop')

  interface Job {
    from: (typeof at)[number]
    lent?: Lent
  }
  const jobs: Job[][] = []
  const pieces: Record<string, Piece> = {}
  let chunks = 0
  const place = (parts: Job[]): [number, number] => {
    const first = chunks
    jobs.push(parts)
    const count = Math.ceil(parts.reduce((s, j) => s + j.from.m, 0) / CHUNK)
    chunks += count
    return [first, count]
  }
  const blank = (): Piece => ({ first: [0, 0, 0], count: [0, 0, 0] })
  const farOf = new Map<string, (typeof at)[number]>()
  for (const a of at) {
    const [who, what] = a.name.split('/')
    if (who === 'thing') {
      for (let k = 0; k < 3; k++) {
        const piece = (pieces[`${FRAMES[k]!}/${a.name}`] ??= blank())
        ;[piece.first[a.level], piece.count[a.level]] = place([{ from: a, lent: lent[k]! }])
      }
    } else if ((what === 'body' && a.level === 2) || (what === 'hair' && (a.level === 2 || a.name.endsWith('/none')))) farOf.set(a.name, a)
    else {
      const piece = (pieces[a.name] ??= blank())
      ;[piece.first[a.level], piece.count[a.level]] = place([{ from: a }])
    }
  }
  const far = FRAMES.slice(0, 3).map((who) => {
    const names = [...farOf.keys()]
    const outfits = names.filter((n) => n.startsWith(`${who}/body/`))
    const hairs = names.filter((n) => n.startsWith(`${who}/hair/`))
    const first = chunks
    for (const o of outfits) for (const h of hairs) place([{ from: farOf.get(o)! }, { from: farOf.get(h)! }])
    return { first, outfits: outfits.map((n) => n.slice(who.length + 6)), hairs: hairs.map((n) => n.slice(who.length + 6)) }
  })

  const height = Math.ceil((chunks * CHUNK * 3) / MESH_WIDTH)
  const corners = new Uint32Array(MESH_WIDTH * height * 4)
  let to = 0
  let chunk = 0
  const v = [0, 0, 0]
  for (const parts of jobs) {
    to = chunk * CHUNK * 3 * 4
    let sum = 0
    for (const { from: a, lent: l } of parts) {
      let high = 0
      for (let i = 0; i < a.m * 3; i++) {
        // Written as the distance from the highest number so far
        const d = faces![a.f * 3 + i]! & 0xffff
        const q = a.p + (high - d)
        if (d === 0) high++
        const [bone, other] = [bones![q]!, bones![total + q]!]
        const part = weight![q]! / 63
        for (let k = 0; k < 3; k++) {
          let x = xyz[q * 3 + k]!
          if (l) {
            const move = (b: number): number => (b === root || b === prop ? x * (l.scale - 1) : l.shift[b * 3 + k]! * 1e4)
            x += part * move(bone) + (1 - part) * move(other)
          }
          v[k] = Math.max(-32768, Math.min(32767, Math.round(x))) & 0xffff
        }
        corners[to++] = (v[0]! | (v[1]! << 16)) >>> 0
        corners[to++] = (v[2]! | ((normals![q]! & 0xff) << 16) | ((normals![total + q]! & 0xff) << 24)) >>> 0
        corners[to++] = ((heavy![q]! & 0xff) | ((heavy![total + q]! & 0xff) << 8) | ((heavy![2 * total + q]! & 0xff) << 16) | (weight![q]! << 24)) >>> 0
        corners[to++] = (bone | (other << 5) | (zones![a.f + ((i / 3) | 0)]! << 10) | (paint![q]! << 14) | (open![q]! << 20)) >>> 0
      }
      sum += a.m
    }
    chunk += Math.ceil(sum / CHUNK)
  }
  const look = new Float32Array(4 * 8)
  FRAMES.slice(0, 3).forEach((who, i) => {
    const h = head.frames[who]!
    look.set([...h.eye, h.chin, ...h.mouth, h.top], i * 8)
  })
  return { corners, height, pieces, far, faces: look }
}

type Quat = [number, number, number, number]
const turned = ([x, y, z, w]: Quat, v: readonly number[]): [number, number, number] => {
  const a = y * v[2]! - z * v[1]! + w * v[0]!
  const b = z * v[0]! - x * v[2]! + w * v[1]!
  const c = x * v[1]! - y * v[0]! + w * v[2]!
  return [v[0]! + 2 * (y * c - z * b), v[1]! + 2 * (z * a - x * c), v[2]! + 2 * (x * b - y * a)]
}

/**
 * The bones of every frame of every loop. A row holds twelve bones of one half, two texels each: a quaternion, and the
 * move after the turn, so that a point p of the rest pose ends at turn(p) + move. The upper half is told in the frame of
 * the trunk, whose turn and place are bone 9 of the lower half.
 */
export function decodeMotion(raw: ArrayBuffer): Pick<PeopleData, 'clips' | 'bones' | 'bonesWidth'> & { head: MotionHead } {
  const { head, arrays } = unpack<MotionHead>(raw)
  const data = arrays.turns as Int16Array
  const clips: Clip[] = []
  let row = 0
  const jobs: (() => void)[] = []
  const claim = (n: number): number => {
    // A loop never runs over the end of a column
    if ((row % ROWS) + n > ROWS) row = Math.ceil(row / ROWS) * ROWS
    row += n
    return row - n
  }
  let out = new Uint16Array(0)
  let wide = 0
  const put = (r: number, slot: number, q: Quat, t: readonly number[]): void => {
    const l = Math.hypot(...q) || 1
    let o = ((r % ROWS) * wide + Math.floor(r / ROWS) * ROW + slot * 2) * 4
    for (const x of q) out[o++] = toHalf(x / l)
    for (let k = 0; k < 3; k++) out[o++] = toHalf(t[k]!)
    out[o] = toHalf(1)
  }
  /** Undoes the differences along time. */
  const series = (from: number, count: number, n: number, dim: number, scale: number): Float32Array => {
    const v = new Float32Array(count * n * dim)
    let i = from
    for (let c = 0; c < count * dim; c++) {
      let x = 0
      for (let t = 0; t < n; t++) {
        x = (x + data[i++]!) << 16 >> 16
        v[t * count * dim + c] = x * scale
      }
    }
    return v
  }
  const { low, high, parents, joints } = head
  const minus = (a: readonly number[], b: readonly number[]): number[] => a.map((x, i) => x - b[i]!)
  const plus = (a: readonly number[], b: readonly number[]): number[] => a.map((x, i) => x + b[i]!)
  for (const c of head.clips) {
    const n = c.frames + 1
    const dog = c.name.startsWith('dog')
    const who: readonly FrameName[] = dog ? ['dog'] : ['man', 'woman', 'child']
    const clip: Clip = { name: c.name, frames: c.frames, seconds: c.seconds, beats: c.beats, stride: [0, 0, 0, 0], low: [-1, -1, -1, -1], high: [-1, -1, -1, -1] }
    who.forEach((w, i) => {
      const f = FRAMES.indexOf(w)
      const j = joints[w]!
      if (Array.isArray(c.stride)) clip.stride[f] = c.stride[i]!
      if (c.low !== undefined) {
        const r = (clip.low[f] = claim(n))
        // Eleven turns and two places a frame, one skeleton after the other
        const from = c.low + i * n * (11 * 4 + 2 * 3)
        jobs.push(() => {
          const q = series(from, 11, n, 4, 1)
          const p = series(from + n * 44, 2, n, 3, 1e-4)
          for (let t = 0; t < n; t++) {
            const turn = (k: number): Quat => [q[t * 44 + k * 4]!, q[t * 44 + k * 4 + 1]!, q[t * 44 + k * 4 + 2]!, q[t * 44 + k * 4 + 3]!].map((x) => x / 32767) as Quat
            const at: Record<string, number[]> = { hips: plus(j.hips!, [p[t * 6]!, p[t * 6 + 1]!, p[t * 6 + 2]!]) }
            low.forEach((b, k) => {
              if (b === 'root') return put(r + t, k, [0, 0, 0, 1], [0, 0, 0])
              if (b === 'prop' && !dog) return put(r + t, k, turn(k), [p[t * 6 + 3]!, p[t * 6 + 4]!, p[t * 6 + 5]!])
              // A dog borrows the slots for its own legs, neck and tail
              const own = b === 'trunk' && !dog ? 'waist' : b
              const parent = dog ? (({ 'shin.l': 'thigh.l', 'toe.l': 'foot.l', 'shin.r': 'thigh.r', 'toe.r': 'foot.r' }) as Record<string, string>)[b] ?? 'hips' : own === 'waist' ? 'hips' : parents[own]!
              if (b !== 'hips') at[own] = plus(at[parent]!, turned(turn(low.indexOf(parent)), minus(j[own]!, j[parent]!)))
              put(r + t, k, turn(k), b === 'trunk' && !dog ? at[own]! : minus(at[own]!, turned(turn(k), j[own]!)))
            })
          }
        })
      }
      if (c.high !== undefined) {
        const r = (clip.high[f] = claim(n))
        jobs.push(() => {
          const q = series(c.high!, 12, n, 4, 1 / 32767)
          for (let t = 0; t < n; t++) {
            const turn = (k: number): Quat => [q[t * 48 + k * 4]!, q[t * 48 + k * 4 + 1]!, q[t * 48 + k * 4 + 2]!, q[t * 48 + k * 4 + 3]!]
            const at: Record<string, number[]> = { waist: [0, 0, 0] }
            high.forEach((b, k) => {
              const parent = parents[b]!
              if (b !== 'waist') at[b] = plus(at[parent]!, turned(turn(high.indexOf(parent)), minus(j[b]!, j[parent]!)))
              put(r + t, k, turn(k), minus(at[b]!, turned(turn(k), j[b]!)))
            })
          }
        })
      }
    })
    clips.push(clip)
  }
  wide = Math.ceil(row / ROWS) * ROW
  out = new Uint16Array(wide * ROWS * 4)
  for (const job of jobs) job()
  return { clips, bones: out, bonesWidth: wide, head }
}

export function decodePeople(figures: ArrayBuffer, motion: ArrayBuffer): PeopleData {
  const { head, ...m } = decodeMotion(motion)
  return { ...m, ...decodeFigures(figures, head.joints, [...head.low, ...head.high]) }
}
