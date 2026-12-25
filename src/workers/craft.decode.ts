/**
 * Aircraft and ramp vehicles travel in the same file format as the vessels, but an aircraft is stored as its right half
 * and, apart, what differs between the sides. This puts the left half beside it and joins the pieces of each level, so
 * that one range of the index draws a whole aircraft.
 */
import { BASE, STEP, decodeFleet } from './fleet.decode'

export interface CraftInfo {
  /** Half width of the body, wing tip, and where the tail begins: the wing bends between the first two. */
  root: number
  span: number
  tail: number
  /** Part, kind of motion, what drives it, pivot, axis times angle or path. Right side only. */
  joints: number[][]
  /** Half height of the body and height of its axis. */
  body?: [number, number]
  /** Fin: height, leading and trailing edge at its foot and at its top. */
  fin?: number[]
  /** Propellers: sideways, height, aft, radius. */
  props?: number[][]
  /** Main rotor: place and radius. */
  rotor?: number[]
  /** Middle of the lower edge of the cargo door, left front door. */
  sill?: number[]
  door?: number[] | null
}

export interface Words {
  size: [number, number]
  reach: number
  /** Distance field, differences along each row, base64. */
  field: string
  /** Left, baseline, width, capitals, change of colour. */
  at: number[][]
  order: string[]
}

export interface CraftHead {
  meshes: [string, number, number][]
  models: Record<string, CraftInfo>
  words: Words
}

export interface CraftData {
  head: CraftHead
  names: string[]
  position: Uint16Array<ArrayBuffer>
  normal: Int8Array<ArrayBuffer>
  color: Uint8Array<ArrayBuffer>
  glow: Uint8Array<ArrayBuffer>
  uv: Uint16Array<ArrayBuffer>
  index: Uint32Array<ArrayBuffer>
  /** For each model and each of three levels: first index, count. */
  ranges: Uint32Array<ArrayBuffer>
  /** Centre and radius of each model. */
  spheres: Float32Array<ArrayBuffer>
  field: Uint8Array<ArrayBuffer>
}

const LEVELS = ['fine', 'mid', 'far']

export function decodeCraft(data: ArrayBuffer): CraftData {
  const f = decodeFleet(data)
  const head = f.head as unknown as CraftHead
  const names = Object.keys(head.models)
  const first = new Map<string, [number, number, number, number]>()
  let v = 0
  let i = 0
  for (const [name, nv, ni] of head.meshes) {
    first.set(name, [v, nv, i, ni])
    v += nv
    i += ni
  }
  // What each model draws at each level: stored meshes, and whether they need their mirror image.
  const plan: { base: [number, number, number, number]; twin: boolean }[][] = []
  let vertices = 0
  let indices = 0
  for (const name of names)
    for (const level of LEVELS) {
      const list: { base: [number, number, number, number]; twin: boolean }[] = []
      const half = first.get(`${name}.${level}`)
      const odd = first.get(`${name}.${level}.odd`)
      const whole = first.get(`${name}@0`)
      const plain = first.get(`${name}@1`)
      if (half) list.push({ base: half, twin: false }, { base: half, twin: true })
      if (odd) list.push({ base: odd, twin: false })
      if (whole && level === 'fine') list.push({ base: whole, twin: false })
      if (plain && level === 'far') list.push({ base: plain, twin: false })
      for (const { base } of list) {
        vertices += base[1]
        indices += base[3]
      }
      plan.push(list)
    }
  const position = new Uint16Array(vertices * 4)
  const normal = new Int8Array(vertices * 4)
  const color = new Uint8Array(vertices * 4)
  const glow = new Uint8Array(vertices * 4)
  const uv = new Uint16Array(vertices * 2)
  const index = new Uint32Array(indices)
  const ranges = new Uint32Array(names.length * 6)
  const spheres = new Float32Array(names.length * 4)
  v = 0
  i = 0
  plan.forEach((list, k) => {
    const from = i
    const lo = [65535, 65535, 65535]
    const hi = [0, 0, 0]
    for (const { base, twin } of list) {
      const [v0, nv, i0, ni] = base
      position.set(f.position.subarray(v0 * 4, (v0 + nv) * 4), v * 4)
      normal.set(f.normal.subarray(v0 * 4, (v0 + nv) * 4), v * 4)
      color.set(f.color.subarray(v0 * 4, (v0 + nv) * 4), v * 4)
      glow.set(f.glow.subarray(v0 * 4, (v0 + nv) * 4), v * 4)
      uv.set(f.uv.subarray(v0 * 2, (v0 + nv) * 2), v * 2)
      if (twin)
        for (let q = v; q < v + nv; q++) {
          position[q * 4] = 2 * BASE - position[q * 4]!
          normal[q * 4] = -normal[q * 4]!
          normal[q * 4 + 2] = 127 // tells the shader which side this is
        }
      for (let q = v; q < v + nv; q++)
        for (let a = 0; a < 3; a++) {
          const p = position[q * 4 + a]!
          if (p < lo[a]!) lo[a] = p
          if (p > hi[a]!) hi[a] = p
        }
      const shift = v - v0
      const back = twin ? 1 : 0
      for (let q = 0; q < ni; q += 3) {
        index[i + q] = f.index[i0 + q]! + shift
        index[i + q + 1] = f.index[i0 + q + 1 + back]! + shift
        index[i + q + 2] = f.index[i0 + q + 2 - back]! + shift
      }
      v += nv
      i += ni
    }
    const m = Math.floor(k / 3)
    const level = k % 3
    if (list.length) {
      ranges[k * 2] = from
      ranges[k * 2 + 1] = i - from
      if (level === 0) {
        const c = lo.map((q, a) => ((q + hi[a]!) / 2 - BASE) * STEP)
        spheres.set([c[0]!, c[1]!, c[2]!, (Math.hypot(hi[0]! - lo[0]!, hi[1]! - lo[1]!, hi[2]! - lo[2]!) / 2) * STEP], m * 4)
      }
    } else ranges.copyWithin(k * 2, k * 2 - 2, k * 2)
  })
  const [w, h] = head.words.size
  const text = atob(head.words.field)
  const field = new Uint8Array(w * h)
  for (let y = 0, k = 0; y < h; y++)
    for (let x = 0, sum = 0; x < w; x++, k++) {
      sum = (sum + text.charCodeAt(k)) & 255
      field[k] = sum
    }
  head.words.field = ''
  return { head, names, position, normal, color, glow, uv, index, ranges, spheres, field }
}

export const craftBuffers = (d: CraftData): ArrayBuffer[] => [d.position, d.normal, d.color, d.glow, d.uv, d.index, d.ranges, d.spheres, d.field].map((a) => a.buffer)
