/** Noise that looks like piled-up steam: round heads with creases between them. Repeats in every direction. */
import { hash01 } from '../../core/random'

export class Billows {
  readonly data: Uint8Array<ArrayBuffer>
  private layer = 0
  private octaves: { cells: number; points: Float32Array }[]

  constructor(readonly size = 48) {
    this.data = new Uint8Array(size ** 3)
    this.octaves = [4, 8, 15].map((cells, k) => {
      const points = new Float32Array(cells ** 3 * 3)
      for (let i = 0; i < points.length; i++) points[i] = hash01(i + 1, k + 1, 77)
      return { cells, points }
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
      for (let y = 0; y < n; y++)
        for (let x = 0; x < n; x++) {
          const v = 0.6 * this.head(0, (x + 0.5) / n, (y + 0.5) / n, z) + 0.27 * this.head(1, (x + 0.5) / n, (y + 0.5) / n, z) + 0.13 * this.head(2, (x + 0.5) / n, (y + 0.5) / n, z)
          // Stretched so that the mean lies at a half
          this.data[(this.layer * n + y) * n + x] = 255 * Math.min(1, Math.max(0, (v - 0.12) / 0.78))
        }
    }
  }

  /** One minus the distance to the nearest point, in cells. */
  private head(k: number, x: number, y: number, z: number): number {
    const { cells: c, points } = this.octaves[k]!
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
