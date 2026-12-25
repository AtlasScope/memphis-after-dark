/**
 * What the shop windows of Beale Street mirror: the signs across the street and farther along it.
 *
 * A window is a plane, so a sign seen in it is that sign's small picture (made by pipeline/models/beale/neon.py for the
 * distance and for wet asphalt), found by one ray in neon.sheet.frag.glsl. Which of the 164 pictures a window shows changes
 * with every step the visitor takes, but it is never many: the best four for each pane are looked up here.
 */
import { DataTexture, FloatType, NearestFilter, RGBAFormat } from 'three'
import { BYTES_A_VERTEX, type NeonFile } from './neon.decode'

/** Kinds of sheets, see neon.sheet.vert.glsl. */
const ROOM = 3
const PICTURE = 5
/** How far from the camera windows still mirror anything, metres. */
export const PANE_REACH = 75
const SIGNS_A_PANE = 4
/** Numbers of one pane or picture in the plain arrays below. */
const PANE = 11
const SIGN = 9

const table = (data: Float32Array, width: number, height: number): DataTexture => {
  const t = new DataTexture(data, width, height, RGBAFormat, FloatType)
  t.minFilter = t.magFilter = NearestFilter
  t.needsUpdate = true
  return t
}

export class Panes {
  /** One row a picture: corner and switch; edge along it and brightness; edge up and circuit; its place in the atlas. */
  readonly pictures: DataTexture
  /** One texel a pane: the numbers of up to four pictures, -1 where there is none. */
  readonly seen: DataTexture
  /** Number of the pane for each vertex, 0 for everything else. */
  readonly pane: Uint16Array
  /** Normal of each vertex, 32767 for one. That of a pane is worked out anew: bytes are too coarse for a mirror. */
  readonly normal: Int16Array
  readonly count: number
  /** Lower left corner, level unit vector to the right, width, height, outward normal, 1 for glass and 0 for an open door. */
  private panes: Float32Array
  /** Middle, half its diagonal, normal, brightness times area, switch. */
  private signs: Float32Array
  private best = new Float32Array(SIGNS_A_PANE)
  private fresh = new Float32Array(SIGNS_A_PANE)

  constructor({ head, vertices }: Pick<NeonFile, 'head' | 'vertices'>) {
    const f = new Float32Array(vertices)
    const b = new Uint8Array(vertices)
    const n = new Int8Array(vertices)
    const step = BYTES_A_VERTEX / 4
    const at = (i: number, k: number) => f[i * step + k]! + head.origin[k]!
    const rooms: number[] = []
    const pictures: number[] = []
    // The pipeline writes both as four vertices in a row.
    for (let i = 0; i < head.vertices; i++) {
      const kind = b[i * BYTES_A_VERTEX + 52]
      if (kind !== ROOM && kind !== PICTURE) continue
      ;(kind === ROOM ? rooms : pictures).push(i)
      i += 3
    }
    this.count = rooms.length
    this.pane = new Uint16Array(head.vertices)
    this.normal = new Int16Array(head.vertices * 4)
    for (let i = 0; i < head.vertices; i++) for (let k = 0; k < 3; k++) this.normal[i * 4 + k] = n[i * BYTES_A_VERTEX + 48 + k]! * 258
    this.panes = new Float32Array(rooms.length * PANE)
    rooms.forEach((v, i) => {
      this.pane.fill(i, v, v + 4)
      const dx = at(v + 1, 0) - at(v, 0)
      const dz = at(v + 1, 2) - at(v, 2)
      const w = Math.hypot(dx, dz)
      const m = v * BYTES_A_VERTEX + 48
      const out = dx * n[m + 2]! - dz * n[m]! < 0 ? 1 / w : -1 / w
      const [nx, nz] = [dz * out, -dx * out]
      for (let k = 0; k < 4; k++) this.normal.set([nx * 32767, 0, nz * 32767], (v + k) * 4)
      this.panes.set([at(v, 0), at(v, 1), at(v, 2), dx / w, dz / w, w, at(v + 3, 1) - at(v, 1), nx, 0, nz, f[v * step + 8]! < 0.5 ? 1 : 0], i * PANE)
    })
    this.signs = new Float32Array(pictures.length * SIGN)
    const rows = new Float32Array(Math.max(pictures.length, 1) * 16)
    pictures.forEach((v, i) => {
      const u = [0, 1, 2, 3].map((k) => f[(v + k) * step + 3]!)
      const w = [0, 1, 2, 3].map((k) => f[(v + k) * step + 4]!)
      const [u0, u1, w0, w1] = [Math.min(...u), Math.max(...u), Math.min(...w), Math.max(...w)]
      const corner = (x: number, y: number) => v + [0, 1, 2, 3].reduce((a, k) => (Math.abs(u[k]! - x) + Math.abs(w[k]! - y) < Math.abs(u[a]! - x) + Math.abs(w[a]! - y) ? k : a), 0)
      const [o, r, t] = [corner(u0, w0), corner(u1, w0), corner(u0, w1)]
      const side = (to: number) => [0, 1, 2].map((k) => at(to, k) - at(o, k)) as [number, number, number]
      const [along, up] = [side(r), side(t)]
      const m = v * BYTES_A_VERTEX + 48
      const [row, prog, phase] = [b[m + 5]!, b[m + 6]!, b[m + 7]!]
      const light = f[v * step + 5]!
      rows.set([at(o, 0), at(o, 1), at(o, 2), row, ...along, light, ...up, prog * 256 + phase, u0, w0, u1, w1], i * 16)
      const [a, h] = [Math.hypot(...along), Math.hypot(...up)]
      this.signs.set([at(o, 0) + (along[0] + up[0]) / 2, at(o, 1) + (along[1] + up[1]) / 2, at(o, 2) + (along[2] + up[2]) / 2, Math.hypot(a, h) / 2, n[m]! / 127, n[m + 1]! / 127, n[m + 2]! / 127, light * a * h, row], i * SIGN)
    })
    this.pictures = table(rows, 4, Math.max(pictures.length, 1))
    this.seen = table(new Float32Array(Math.max(rooms.length, 1) * 4).fill(-1), Math.max(rooms.length, 1), 1)
  }

  /** Looks up again what each pane shows to an eye at x, y, z. `on(row)` says how much current a switch gets. */
  update(x: number, y: number, z: number, on: (row: number) => number): void {
    const { panes, signs, best, fresh } = this
    const out = this.seen.image.data as Float32Array
    let changed = false
    for (let i = 0; i < this.count; i++) {
      const p = i * PANE
      const ax = panes[p]!
      const ay = panes[p + 1]!
      const az = panes[p + 2]!
      const nx = panes[p + 7]!
      const ny = panes[p + 8]!
      const nz = panes[p + 9]!
      const before = (x - ax) * nx + (y - ay) * ny + (z - az) * nz
      fresh.fill(-1)
      if (panes[p + 10]! > 0 && before > 0.05 && Math.hypot(x - ax, y - ay, z - az) < PANE_REACH) {
        const rx = panes[p + 3]!
        const rz = panes[p + 4]!
        const w = panes[p + 5]!
        const h = panes[p + 6]!
        // An eye behind the glass sees the street through it just as the real one sees it mirrored.
        const ex = x - 2 * before * nx
        const ey = y - 2 * before * ny
        const ez = z - 2 * before * nz
        best.fill(0)
        for (let k = 0, q = 0; q < signs.length; k++, q += SIGN) {
          const cx = signs[q]!
          const cy = signs[q + 1]!
          const cz = signs[q + 2]!
          const front = (cx - ax) * nx + (cy - ay) * ny + (cz - az) * nz
          if (front < 0.1 || (ex - cx) * signs[q + 4]! + (ey - cy) * signs[q + 5]! + (ez - cz) * signs[q + 6]! <= 0) continue
          // Where the line of sight passes the pane, and how large the sign is there.
          const t = before / (before + front)
          const s = (ex + (cx - ex) * t - ax) * rx + (ez + (cz - ez) * t - az) * rz
          const v = ey + (cy - ey) * t - ay
          const r = signs[q + 3]! * t
          const across = Math.min(s + r, w) - Math.max(s - r, 0)
          const high = Math.min(v + r, h) - Math.max(v - r, 0)
          if (across <= 0 || high <= 0) continue
          const weight = ((signs[q + 7]! * across * high) / (4 * r * r)) * t * t * on(signs[q + 8]!)
          let j = SIGNS_A_PANE - 1
          if (weight <= best[j]!) continue
          for (; j > 0 && weight > best[j - 1]!; j--) {
            best[j] = best[j - 1]!
            fresh[j] = fresh[j - 1]!
          }
          best[j] = weight
          fresh[j] = k
        }
      }
      for (let k = 0; k < SIGNS_A_PANE; k++)
        if (out[i * 4 + k] !== fresh[k]) {
          out[i * 4 + k] = fresh[k]!
          changed = true
        }
    }
    if (changed) this.seen.needsUpdate = true
  }
}
