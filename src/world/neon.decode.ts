/**
 * Reads beale.neon.bin, written by pipeline/models/beale/neon.py (see `publish` there): a JSON header, the pieces of glass
 * as steps from one end to the next, then vertices and corners of the sheets of light. Bytes of equal rank stand together
 * and hold differences, which makes the file a quarter of its plain size.
 */
export interface NeonSign {
  id: string
  /** Key of HOUSES in src/city/beale.ts. */
  place: string
  mode: 'open' | 'dusk' | 'night' | 'room' | 'dark' | 'always'
  at: [number, number, number]
  radius: number
  /** Lumens as linear red, green and blue. */
  flux: [number, number, number]
  lift: number
  floor: number
}

export interface NeonHead {
  origin: [number, number, number]
  signs: NeonSign[]
  gas: [number, number, number][]
  looks: string[]
  /** Pieces of glass, the simplified ones first. */
  pieces: number
  coarse: number
  vertices: number
  indices: number
  /** Indices at the end that belong to the small pictures. */
  pictures: number
}

export interface NeonFile {
  head: NeonHead
  /** Millimetres from the middle of the sign; centimetres along the tube. */
  from: Int16Array
  /** The same for the other end; radius in hundredths of a millimetre. */
  to: Int16Array
  /** Sign, gas, program, phase. */
  kind: Uint8Array
  /** Records of 56 bytes: position, uv, tint and extra as floats, normal as signed and kind as plain bytes. */
  vertices: ArrayBuffer
  index: Uint32Array
}

export const BYTES_A_VERTEX = 56

export function decodeNeon(data: ArrayBuffer): NeonFile {
  const bytes = new Uint8Array(data)
  const size = new DataView(data).getUint32(0, true)
  const head = JSON.parse(new TextDecoder().decode(bytes.subarray(4, 4 + size))) as NeonHead
  let at = 4 + size
  /** Records of `width` bytes. */
  const records = (n: number, width: number): Uint8Array<ArrayBuffer> => {
    const out = new Uint8Array(n * width)
    for (let k = 0; k < width; k++) {
      let v = 0
      for (let i = 0, o = k; i < n; i++, o += width) out[o] = v = (v + bytes[at++]!) & 255
    }
    return out
  }
  const steps = (n: number): Int16Array => {
    const out = new Int16Array(n * 3)
    for (let k = 0; k < 3; k++, at += n * 2)
      for (let i = 0; i < n; i++) {
        const z = bytes[at + i]! | (bytes[at + n + i]! << 8)
        out[i * 3 + k] = (z >> 1) ^ -(z & 1)
      }
    return out
  }
  const n = head.pieces
  const start = steps(n)
  const run = steps(n)
  const along = new Int16Array(records(n, 2).buffer)
  const radius = new Int16Array(records(n, 2).buffer)
  const kind = records(n, 4)
  const from = new Int16Array(n * 4)
  const to = new Int16Array(n * 4)
  for (let i = 0; i < n; i++) {
    // Most pieces go on where the last one ended.
    const on = i > 0 && kind[i * 4] === kind[i * 4 - 4]
    for (let k = 0; k < 3; k++) {
      from[i * 4 + k] = (on ? to[i * 4 - 4 + k]! : 0) + start[i * 3 + k]!
      to[i * 4 + k] = from[i * 4 + k]! + run[i * 3 + k]!
    }
    from[i * 4 + 3] = along[i]!
    to[i * 4 + 3] = radius[i]!
  }
  const vertices = records(head.vertices, BYTES_A_VERTEX).buffer
  const m = head.indices
  const index = new Uint32Array(m)
  for (let i = 0, v = 0; i < m; i++) {
    v += bytes[at + i]! | (bytes[at + m + i]! << 8) | (bytes[at + 2 * m + i]! << 16) | (bytes[at + 3 * m + i]! << 24)
    index[i] = v
  }
  at += m * 4
  if (at !== data.byteLength) throw new Error(`beale.neon.bin: ${data.byteLength} bytes, ${at} expected`)
  return { head, from, to, kind, vertices, index }
}
