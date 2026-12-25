/** Reads public/data/models/birds.bin, written by pipeline/models/birds/build.py: the shapes and the plumage of every kind. */
import { DataTexture, FloatType, NearestFilter, RGBAFormat } from 'three'
import type { Species } from '../../city/nature'

interface Far {
  half: number
  at: number
  wrist: number
  joint: number
  chord: [number, number, number]
  lead: [number, number, number]
  blunt: number
  nose: number
  end: number
  wide: number
  tall: number
  tail: [number, number]
  trail: number
  /** sRGB: back, belly, head, wing from above (arm, hand), wing from below (arm, hand), tail. */
  colors: [number, number, number][]
}
export interface Form {
  name: Species
  /** Meters from the origin to its farthest corner, the unit the corners are stored in. */
  reach: number
  span: number
  poses: number
  stand: number
  floats: number
  far: Far
  /** Height of the head of one that stands. */
  head: number
}

/** How a kind moves its wings: beats a second, half the arc (radians), share of the time it glides, the same in rising air; how
 * arm and hand are held while it glides (radians up), how far the hand is swept back; flying speed, meters a second. */
export const MOVES: Record<Species, readonly [beat: number, stroke: number, glide: number, soaring: number, arm: number, hand: number, sweep: number, cruise: number]> = {
  gull: [3.1, 0.62, 0.42, 0.85, 0.16, -0.26, 0.22, 10.5],
  cormorant: [4.9, 0.55, 0.04, 0.2, 0.05, -0.08, 0.12, 17],
  pelican: [2.3, 0.6, 0.55, 1, 0.07, -0.12, 0.06, 12.5],
  snowGoose: [4.2, 0.58, 0, 0.3, 0.08, -0.1, 0.1, 18],
  canadaGoose: [3.9, 0.58, 0, 0.3, 0.08, -0.1, 0.1, 16],
  crane: [2.7, 0.52, 0.12, 0.95, 0.06, -0.02, 0.05, 16],
  heron: [2.3, 0.62, 0.1, 0.7, 0.14, -0.34, 0.12, 10],
  egret: [2.8, 0.62, 0.1, 0.7, 0.14, -0.34, 0.12, 10],
  eagle: [2.7, 0.55, 0.72, 0.97, 0.03, 0.01, 0.05, 12],
  vulture: [2.6, 0.55, 0.86, 0.98, 0.24, 0.06, 0.08, 11],
  kite: [3.4, 0.55, 0.72, 0.95, 0.06, -0.1, 0.22, 9],
  peregrine: [4.6, 0.52, 0.4, 0.95, 0.05, -0.06, 0.24, 14],
  tern: [4.4, 0.68, 0.08, 0.3, 0.12, -0.16, 0.26, 9],
  swift: [9, 0.62, 0.45, 0.5, 0.02, -0.12, 0.16, 15],
  martin: [5.4, 0.62, 0.5, 0.7, 0.04, -0.12, 0.2, 11],
  nighthawk: [3.6, 0.72, 0.38, 0.6, 0.2, -0.08, 0.26, 9],
  pigeon: [6.4, 0.78, 0.16, 0.3, 0.2, -0.06, 0.16, 14],
  crow: [4.1, 0.58, 0.14, 0.7, 0.1, -0.08, 0.1, 10],
  starling: [10.5, 0.66, 0.22, 0.3, 0.05, -0.08, 0.16, 16],
  bat: [11, 0.85, 0.02, 0.1, 0.1, 0.05, 0.1, 6],
  carp: [0, 0, 1, 1, -0.5, -0.2, 0.7, 4],
}

/** How far the shades of single birds lie apart. Pigeons of a town come in every gray there is. */
const VARIED: Partial<Record<Species, number>> = { pigeon: 0.8 }

/** Columns of tKinds. */
export const COLUMNS = 16
const MAGIC = 0x4d414442
const linear = (c: number): number => {
  const v = c / 255
  return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4
}

const picture = (data: Float32Array<ArrayBuffer>, width: number, height: number): DataTexture => {
  const t = new DataTexture(data, width, height, RGBAFormat, FloatType)
  t.minFilter = t.magFilter = NearestFilter
  t.needsUpdate = true
  return t
}

export interface Flyers {
  forms: Form[]
  index: Uint16Array
  corners: DataTexture
  kinds: DataTexture
}

export function readFlyers(buffer: ArrayBuffer): Flyers {
  const v = new DataView(buffer)
  if (v.getUint32(0, true) !== MAGIC) throw new Error('Not the birds')
  const length = v.getUint32(4, true)
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 8, length))) as { corners: number; triangles: number; kinds: Omit<Form, 'head'>[] }
  const n = head.corners
  const bytes = new Uint8Array(buffer, 8 + length)
  let at = 0
  const shorts = (many: number): Int16Array => {
    // Low bytes first, then all high bytes: that way they pack best
    const out = new Int16Array(many)
    for (let i = 0; i < many; i++) out[i] = bytes[at + i]! | (bytes[at + many + i]! << 8)
    at += many * 2
    return out
  }
  const data = new Float32Array(n * head.kinds.length * 6 * 4)
  const forms: Form[] = head.kinds.map((k) => ({ ...k, head: 0 }))
  forms.forEach((form, k) => {
    for (let pose = 0; pose < 2; pose++) {
      const row = (k * 6 + pose * 2) * n * 4
      if (pose >= form.poses) {
        // One that never rests in the scene keeps flying
        data.copyWithin(row, k * 6 * n * 4, (k * 6 + 2) * n * 4)
        continue
      }
      for (let axis = 0; axis < 3; axis++) {
        const q = shorts(n)
        for (let i = 0; i < n; i++) {
          const p = (q[i]! / 32767) * form.reach
          data[row + i * 4 + axis] = p
          if (pose && axis === 1) form.head = Math.max(form.head, p)
        }
      }
      for (let i = 0; i < n; i++) {
        let x = ((bytes[at + i]! << 24) >> 24) / 127
        let z = ((bytes[at + n + i]! << 24) >> 24) / 127
        const y = 1 - Math.abs(x) - Math.abs(z)
        const t = Math.max(-y, 0)
        x += x >= 0 ? -t : t
        z += z >= 0 ? -t : t
        const l = Math.hypot(x, y, z) || 1
        data.set([x / l, y / l, z / l], row + (n + i) * 4)
      }
      at += n * 2
    }
    for (let c = 0; c < 6; c++) {
      const row = (k * 6 + (c < 3 ? 4 : 5)) * n * 4
      for (let i = 0; i < n; i++) data[row + i * 4 + (c % 3)] = linear(bytes[at + i]!)
      at += n
    }
  })
  const steps = shorts(head.triangles * 3)
  const index = new Uint16Array(steps.length)
  let last = 0
  for (let i = 0; i < steps.length; i++) {
    const s = steps[i]! & 0xffff
    last += (s >> 1) ^ -(s & 1)
    index[i] = last
  }
  for (let i = 0; i < n; i++)
    for (let k = 0; k < forms.length; k++)
      for (let pose = 0; pose < 2; pose++) {
        const row = (k * 6 + pose * 2) * n * 4
        data[row + i * 4 + 3] = bytes[at + i]!
        data[row + (n + i) * 4 + 3] = bytes[at + n + i]! / 255
      }

  const kinds = new Float32Array(COLUMNS * forms.length * 4)
  forms.forEach((form, k) => {
    const f = form.far
    const [beat, stroke, glide, soaring, arm, hand, sweep, cruise] = MOVES[form.name]
    const rows = [
      [f.half, f.at, f.wrist, f.joint],
      [...f.chord, f.blunt],
      [...f.lead, f.trail],
      [f.nose, f.end, f.wide, f.tall],
      [...f.tail, form.reach, form.stand],
      [beat, stroke, glide, arm],
      [hand, sweep, cruise, soaring],
      [form.head, form.floats, VARIED[form.name] ?? 0.12, 0],
      ...f.colors.map((c) => [...c.map(linear), 0]),
    ]
    rows.forEach((row, i) => kinds.set(row, (k * COLUMNS + i) * 4))
  })
  return { forms, index, corners: picture(data, n, forms.length * 6), kinds: picture(kinds, COLUMNS, forms.length) }
}
