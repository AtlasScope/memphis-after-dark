/**
 * Unpacks public/data/models/vehicles.bin (pipeline/models/vehicles/pack.py says how it is packed).
 *
 * Every vehicle of a picture is drawn by one single call, whatever its model and level of detail. For that the triangles lie
 * in a texture, cut into chunks of 64, and the vertex shader looks its corner up: so each corner is written out in full.
 */

/** Triangles in a chunk, and texels in a row of the texture. */
export const CHUNK = 64
export const MESH_WIDTH = 2048
/** The three levels of the file and a box made here, for vehicles that are a few pixels tall. */
export const LEVELS = 4
/** Triangles of that box. */
export const BOX = 20

export interface ModelInfo {
  name: string
  /** Length, width, height. */
  size: [number, number, number]
  /** Places of the axles along the vehicle, backwards positive. */
  axles: number[]
  /** Wheel radius, and that of the rear wheels where it differs. */
  r: number
  r2?: number
  /** Distance between the middles of left and right tyres. */
  track: number
  /** 1 when the front wheels turn. */
  steer: number
  /** Place of the coupling, on trucks and trailers. */
  hitch?: number
  /** Room behind the windows: front, back, height of the sill, ceiling, half the width. */
  cabin: [number, number, number, number, number] | null
  /** Right lamps at the front and at the rear: x, y, z. */
  lamps: [[number, number, number] | null, [number, number, number]]
  /** Hips and knees of a horse: height and place along it. */
  legs?: [number, number, number, number][]
}

export interface VehicleData {
  models: ModelInfo[]
  /**
   * RGBA32UI, one texel for each corner of each triangle: x and y (16 bits each), then z (16), part (8), program (4),
   * then the normal (8 + 8), luminance and occlusion (8 + 8), then the colour (24) and the material (8).
   */
  corners: Uint32Array<ArrayBuffer>
  height: number
  /** Metres for one step of a position. */
  step: number
  /** First chunk and number of chunks for model x LEVELS + level, and triangles there. */
  first: Int32Array<ArrayBuffer>
  count: Int32Array<ArrayBuffer>
  triangles: Int32Array<ArrayBuffer>
}

interface Head {
  step: number
  meshes: [number, number][]
  palette: [number, number, number, number, number, number, number, number][]
  models: (ModelInfo & { triangles: number[] })[]
}

const MATERIAL = { matte: 0, glass: 3, paint: 5, rubber: 6 } as const

export function decodeVehicles(data: ArrayBuffer): VehicleData {
  const view = new DataView(data)
  if (view.getUint32(0, false) !== 0x4d414454) throw new Error('Not a file of vehicles')
  const n = view.getUint32(4, true)
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 8, n))) as Head
  const bytes = new Uint8Array(data, 8 + n)
  let vertices = 0
  let indices = 0
  for (const [v, i] of head.meshes) {
    vertices += v
    indices += i
  }
  let at = 0
  const wide = (count: number): Uint16Array => {
    const out = new Uint16Array(count)
    for (let i = 0; i < count; i++) out[i] = bytes[at + i]! | (bytes[at + count + i]! << 8)
    at += count * 2
    return out
  }
  /** Undoes the steps from one number to the next. */
  const summed = (a: Uint16Array): Uint16Array => {
    let sum = 0
    for (let i = 0; i < a.length; i++) {
      const z = a[i]!
      sum = (sum + ((z >>> 1) ^ -(z & 1))) & 0xffff
      a[i] = sum
    }
    return a
  }
  const thin = (count: number): Uint8Array => {
    const out = new Uint8Array(count)
    let sum = 0
    for (let i = 0; i < count; i++) out[i] = sum = (sum + bytes[at + i]!) & 255
    at += count
    return out
  }
  const x = summed(wide(vertices))
  const y = summed(wide(vertices))
  const z = summed(wide(vertices))
  const nx = thin(vertices)
  const nz = thin(vertices)
  const look = summed(wide(vertices))
  const corner = wide(indices)

  const levels = head.models.length * LEVELS
  const first = new Int32Array(levels)
  const count = new Int32Array(levels)
  const triangles = new Int32Array(levels)
  let chunks = 0
  for (let m = 0; m < head.models.length; m++)
    for (let l = 0; l < LEVELS; l++) {
      const k = m * LEVELS + l
      const t = l < 3 ? head.meshes[m * 3 + l]![1] / 3 : BOX
      triangles[k] = t
      first[k] = chunks
      count[k] = Math.ceil(t / CHUNK)
      chunks += count[k]!
    }
  const height = Math.ceil((chunks * CHUNK * 3) / MESH_WIDTH)
  const corners = new Uint32Array(MESH_WIDTH * height * 4)

  const rows = head.palette.map(([r, g, b, material, lum, program, ao, part]) => ({
    y: (part << 16) | (program << 24),
    z: (lum << 16) | (ao << 24),
    w: (r | (g << 8) | (b << 16) | (material << 24)) >>> 0,
  }))
  let v0 = 0
  let i0 = 0
  for (let m = 0; m < head.models.length; m++)
    for (let l = 0; l < 3; l++) {
      const [nv, ni] = head.meshes[m * 3 + l]!
      let o = first[m * LEVELS + l]! * CHUNK * 3 * 4
      let fresh = 0
      for (let i = 0; i < ni; i++) {
        const k = fresh - corner[i0 + i]!
        if (k === fresh) fresh++
        const v = v0 + k
        const p = rows[look[v]!]!
        corners[o++] = x[v]! | (y[v]! << 16)
        corners[o++] = z[v]! | p.y
        corners[o++] = nx[v]! | (nz[v]! << 8) | p.z
        corners[o++] = p.w
      }
      v0 += nv
      i0 += ni
    }

  // A box with a smaller one of glass on top, in the measures of the model. Its colours are those of the finer levels.
  head.models.forEach((info, m) => {
    let o = first[m * LEVELS + 3]! * CHUNK * 3 * 4
    const quad = (points: number[][], normal: [number, number], up: boolean, rgb: number, material: number, ao: number): void => {
      for (const k of [0, 1, 2, 0, 2, 3]) {
        const q = points[k]!.map((c) => Math.round(c / head.step) + 32768)
        corners[o++] = q[0]! | (q[1]! << 16)
        corners[o++] = q[2]!
        corners[o++] = (Math.round((up ? 0 : normal[0]) * 127) + 128) | ((Math.round((up ? 0 : normal[1]) * 127) + 128) << 8) | (ao << 24)
        corners[o++] = (rgb | (material << 24)) >>> 0
      }
    }
    const box = (w: number, y0: number, y1: number, z0: number, z1: number, lean: number, side: [number, number], top: [number, number], ao: number): void => {
      const a = w * (1 - lean)
      const zf = z0 + lean * (y1 - y0) * 4
      const zb = z1 - lean * (y1 - y0) * 3
      quad([[a, y1, zf], [-a, y1, zf], [-a, y1, zb], [a, y1, zb]], [0, 0], true, top[0], top[1], 0)
      quad([[-w, y0, z0], [-a, y1, zf], [a, y1, zf], [w, y0, z0]], [0, -1], false, side[0], side[1], ao)
      quad([[w, y0, z1], [a, y1, zb], [-a, y1, zb], [-w, y0, z1]], [0, 1], false, side[0], side[1], ao)
      quad([[w, y0, z0], [a, y1, zf], [a, y1, zb], [w, y0, z1]], [1, 0], false, side[0], side[1], ao)
      quad([[-w, y0, z1], [-a, y1, zb], [-a, y1, zf], [-w, y0, z0]], [-1, 0], false, side[0], side[1], ao)
    }
    const [L, W, H] = info.size
    const common = colorsOf(head, m, x, y, z, look)
    const c = info.cabin
    const split = c && H < 2.3
    const body = split ? c[2] : H
    box(W / 2, 0.34, body, -L / 2, L / 2, 0.04, common.side, common.top, 40)
    if (split) box(c[4] + 0.06, body, H, c[0] - 0.35, c[1] + 0.1, 0.16, [0x141210, MATERIAL.glass], common.top, 0)
  })
  return { models: head.models.map(({ triangles: _, ...info }) => info), corners, height, step: head.step, first, count, triangles }

  /** The most common colour and material of the sides and of the top, measured on the middle level. */
  function colorsOf(h: Head, m: number, px: Uint16Array, py: Uint16Array, pz: Uint16Array, lk: Uint16Array): { side: [number, number]; top: [number, number] } {
    let v = 0
    let c = 0
    for (let k = 0; k < m * 3 + 1; k++) {
      v += h.meshes[k]![0]
      c += h.meshes[k]![1]
    }
    const side = new Map<number, number>()
    const top = new Map<number, number>()
    let fresh = 0
    const tri: number[] = []
    for (let i = 0; i < h.meshes[m * 3 + 1]![1]; i++) {
      const k = fresh - corner[c + i]!
      if (k === fresh) fresh++
      tri.push(v + k)
      if (tri.length < 3) continue
      const [a, b, d] = tri as [number, number, number]
      tri.length = 0
      const e = [px[b]! - px[a]!, py[b]! - py[a]!, pz[b]! - pz[a]!]
      const f = [px[d]! - px[a]!, py[d]! - py[a]!, pz[d]! - pz[a]!]
      const nn = [e[1]! * f[2]! - e[2]! * f[1]!, e[2]! * f[0]! - e[0]! * f[2]!, e[0]! * f[1]! - e[1]! * f[0]!]
      const area = Math.hypot(...nn)
      const row = h.palette[lk[a]!]!
      // Glass and wheels are not what a vehicle looks like from far away
      if (!area || row[3] === MATERIAL.glass || row[3] === MATERIAL.rubber || row[7]) continue
      const to = Math.abs(nn[1]!) > 0.7 * area ? (nn[1]! > 0 ? top : null) : side
      to?.set(lk[a]!, (to.get(lk[a]!) ?? 0) + area)
    }
    const best = (s: Map<number, number>): [number, number] => {
      const k = [...s.entries()].sort((p, q) => q[1] - p[1])[0]?.[0]
      const row = k === undefined ? [90, 90, 90, MATERIAL.matte] : h.palette[k]!
      return [row[0]! | (row[1]! << 8) | (row[2]! << 16), row[3]!]
    }
    return { side: best(side), top: best(top) }
  }
}
