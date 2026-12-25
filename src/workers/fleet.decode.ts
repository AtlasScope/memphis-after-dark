/**
 * vessels.bin after gunzip: 'MADV', length of the JSON head, the head, then byte planes. Written by
 * pipeline/models/vessels/fleet_format.py. Positions and uv are differences to the vertex before, indices are distances
 * below the highest index seen so far.
 */

/** A lamp in model space: east, up, z, strength in hundreds of candela, tint (0 cool, 1 warm), size of the fixture, direction it faces. */
export type Lamp = readonly number[]

export interface ModelInfo {
  /** Which stored mesh serves the near, middle and far level. */
  levels: number[]
  lamps: Lamp[]
  /** Places that lights and wakes start from: east, north, height; for the flag also its size. */
  marks: { side?: number[]; stern?: number[]; mast?: number[]; search?: number[][]; wash?: number; wheel?: number[]; hold?: number[]; flag?: number[] }
}

export interface FleetHead {
  /** Name with level ("hopper_rake@1"), vertices, indices. */
  meshes: [string, number, number][]
  models: Record<string, ModelInfo>
  /** Fifteen colours per row, for the painted parts of the models. */
  paint: number[][][]
  rows: string[]
  /** Which rows each kind of vessel draws from. */
  draw: Record<string, string[]>
}

export interface FleetData {
  head: FleetHead
  /** Steps of 1/400 m around 32768, and the painted part in w. */
  position: Uint16Array<ArrayBuffer>
  normal: Int8Array<ArrayBuffer>
  color: Uint8Array<ArrayBuffer>
  glow: Uint8Array<ArrayBuffer>
  uv: Uint16Array<ArrayBuffer>
  index: Uint32Array<ArrayBuffer>
  /** First index, count, then centre and radius of each mesh. */
  spans: Float64Array<ArrayBuffer>
}

export const STEP = 1 / 400
export const BASE = 32768

export function decodeFleet(data: ArrayBuffer): FleetData {
  const bytes = new Uint8Array(data)
  const size = new DataView(data).getUint32(4, true)
  if (String.fromCharCode(...bytes.subarray(0, 4)) !== 'MADV') throw new Error('not a vessel file')
  const head = JSON.parse(new TextDecoder().decode(bytes.subarray(8, 8 + size))) as FleetHead
  let vertices = 0
  let indices = 0
  for (const [, v, i] of head.meshes) {
    vertices += v
    indices += i
  }
  let at = 8 + size
  const plane = (n: number) => bytes.subarray(at, (at += n))
  const position = new Uint16Array(vertices * 4)
  const normal = new Int8Array(vertices * 4)
  const color = new Uint8Array(vertices * 4)
  const glow = new Uint8Array(vertices * 4)
  const uv = new Uint16Array(vertices * 2)
  const running = (out: Uint16Array, stride: number, offset: number) => {
    const lo = plane(vertices)
    const hi = plane(vertices)
    let value = 0
    for (let k = 0, o = offset; k < vertices; k++, o += stride) {
      const z = lo[k]! | (hi[k]! << 8)
      value = (value + ((z >>> 1) ^ -(z & 1))) & 65535
      out[o] = value
    }
  }
  const plain = (out: { [k: number]: number }, stride: number, offset: number, less = 0) => {
    const p = plane(vertices)
    for (let k = 0, o = offset; k < vertices; k++, o += stride) out[o] = p[k]! - less
  }
  for (let k = 0; k < 3; k++) running(position, 4, k)
  plain(position, 4, 3)
  plain(normal, 4, 0, 128)
  plain(normal, 4, 1, 128)
  for (let k = 0; k < 4; k++) plain(color, 4, k)
  for (let k = 0; k < 4; k++) plain(glow, 4, k)
  for (let k = 0; k < 2; k++) running(uv, 2, k)
  const lo = plane(indices)
  const hi = plane(indices)
  const index = new Uint32Array(indices)
  const spans = new Float64Array(head.meshes.length * 6)
  let base = 0
  let first = 0
  head.meshes.forEach(([, nv, ni], m) => {
    let top = 0
    for (let k = first; k < first + ni; k++) {
      const i = top - (lo[k]! | (hi[k]! << 8))
      if (i + 1 > top) top = i + 1
      index[k] = base + i
    }
    const min = [65535, 65535, 65535]
    const max = [0, 0, 0]
    for (let v = base; v < base + nv; v++)
      for (let a = 0; a < 3; a++) {
        const q = position[v * 4 + a]!
        if (q < min[a]!) min[a] = q
        if (q > max[a]!) max[a] = q
      }
    const c = min.map((q, a) => ((q + max[a]!) / 2 - BASE) * STEP)
    spans.set([first, ni, c[0]!, c[1]!, c[2]!, (Math.hypot(max[0]! - min[0]!, max[1]! - min[1]!, max[2]! - min[2]!) / 2) * STEP], m * 6)
    base += nv
    first += ni
  })
  return { head, position, normal, color, glow, uv, index, spans }
}
