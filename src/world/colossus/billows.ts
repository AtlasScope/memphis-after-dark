/** Noise for steam: soft swells with a few round heads among them. Repeats in every direction. */
import { hash01 } from '../../core/random'

export class Billows {
  readonly data: Uint8Array<ArrayBuffer>
  private layer = 0
  private heads: { cells: number; points: Float32Array }[]
  private swells: { cells: number; slopes: Float32Array }[]

  constructor(readonly size = 48) {
    this.data = new Uint8Array(size ** 3)
    this.heads = [4, 8, 15].map((cells, k) => {
      const points = new Float32Array(cells ** 3 * 3)
      for (let i = 0; i < points.length; i++) points[i] = hash01(i + 1, k + 1, 77)
      return { cells, points }
    })
    this.swells = [4, 8, 16].map((cells, k) => {
      const slopes = new Float32Array(cells ** 3 * 3)
      for (let i = 0; i < slopes.length; i += 3) {
        const turn = 2 * Math.PI * hash01(i / 3 + 1, k + 11, 5)
        const z = 2 * hash01(i / 3 + 1, k + 11, 9) - 1
        const r = Math.sqrt(1 - z * z)
        slopes.set([r * Math.cos(turn), r * Math.sin(turn), z], i)
      }
      return { cells, slopes }
    })
  }

  get ready(): boolean {
    return this.layer >= this.size
  }

  /** Works out some more layers; the whole of it takes a slow phone too long for one frame. */
  step(layers: number): void {
    const n = this.size
    for (; layers > 0 && this.layer < n; layers--, this.layer++) {
      const z = (this.layer + 0.5) / n
      for (let j = 0; j < n; j++)
        for (let i = 0; i < n; i++) {
          const x = (i + 0.5) / n
          const y = (j + 0.5) / n
          const swell = 0.62 * this.swell(0, x, y, z) + 0.33 * this.swell(1, x, y, z) + 0.18 * this.swell(2, x, y, z)
          const head = 0.6 * this.head(0, x, y, z) + 0.27 * this.head(1, x, y, z) + 0.13 * this.head(2, x, y, z)
          // Heads alone look like cotton wool, swells alone like marble. Stretched so that the mean lies at a half.
          this.data[(this.layer * n + j) * n + i] = 255 * Math.min(1, Math.max(0, 0.288 + 1.015 * swell + 0.44 * head))
        }
    }
  }

  /** Gradient noise, between about -0.7 and 0.7. */
  private swell(k: number, x: number, y: number, z: number): number {
    const { cells: c, slopes } = this.swells[k]!
    x *= c
    y *= c
    z *= c
    const i = Math.floor(x)
    const j = Math.floor(y)
    const l = Math.floor(z)
    const u = x - i
    const v = y - j
    const w = z - l
    const fu = ease(u)
    const fv = ease(v)
    const fw = ease(w)
    let sum = 0
    for (let d = 0; d < 2; d++)
      for (let b = 0; b < 2; b++)
        for (let a = 0; a < 2; a++) {
          const at = ((((l + d) % c) * c + ((j + b) % c)) * c + ((i + a) % c)) * 3
          const g = (u - a) * slopes[at]! + (v - b) * slopes[at + 1]! + (w - d) * slopes[at + 2]!
          sum += g * (a ? fu : 1 - fu) * (b ? fv : 1 - fv) * (d ? fw : 1 - fw)
        }
    return sum
  }

  /** One minus the distance to the nearest point, in cells. */
  private head(k: number, x: number, y: number, z: number): number {
    const { cells: c, points } = this.heads[k]!
    x *= c
    y *= c
    z *= c
    const i = Math.floor(x)
    const j = Math.floor(y)
    const l = Math.floor(z)
    let best = 1
    for (let dz = -1; dz <= 1; dz++)
      for (let dy = -1; dy <= 1; dy++)
        for (let dx = -1; dx <= 1; dx++) {
          const at = ((((l + dz + c) % c) * c + ((j + dy + c) % c)) * c + ((i + dx + c) % c)) * 3
          const a = i + dx + points[at]! - x
          const b = j + dy + points[at + 1]! - y
          const d = l + dz + points[at + 2]! - z
          best = Math.min(best, a * a + b * b + d * d)
        }
    return 1 - Math.sqrt(best)
  }
}

const ease = (t: number) => t * t * t * (t * (t * 6 - 15) + 10)
