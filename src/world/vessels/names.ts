/** Lettering for name boards and barge numbers, drawn once on a canvas: one cell for each text. */
import { CanvasTexture, LinearFilter, LinearMipmapLinearFilter, type Texture } from 'three'

/** The shader counts on these. */
const COLS = 2
const ROWS = 48
const CELL = 12

export class Names {
  readonly texture: Texture
  private canvas = document.createElement('canvas')
  private pen: CanvasRenderingContext2D
  private cells = new Map<string, number>()
  private size: number
  private crowded = false

  constructor(small: boolean) {
    this.size = small ? 28 : 42
    this.canvas.width = this.size * CELL * COLS
    this.canvas.height = this.size * ROWS
    this.pen = this.canvas.getContext('2d')!
    this.clear()
    const t = new CanvasTexture(this.canvas)
    t.minFilter = LinearMipmapLinearFilter
    t.magFilter = LinearFilter
    t.anisotropy = 8
    t.flipY = false
    this.texture = t
    // The page's own typeface may arrive later than the first boats.
    void document.fonts.load(this.font()).then(() => {
      const known = [...this.cells.keys()]
      this.clear()
      for (const name of known) this.cell(name)
    })
  }

  private font(): string {
    return `700 ${Math.round(this.size * 1.02)}px 'Archivo Variable', 'Arial Narrow', Arial, sans-serif`
  }
  private clear(): void {
    this.cells.clear()
    this.pen.fillStyle = '#000'
    this.pen.fillRect(0, 0, this.canvas.width, this.canvas.height)
  }

  /** Number of the cell, with the width of the text (in cell heights, over 64) behind the point; -1 when there is no room. */
  cell(text: string): number {
    const known = this.cells.get(text)
    if (known !== undefined) return known
    const k = this.cells.size
    if (k >= COLS * ROWS) {
      this.crowded = true
      return -1
    }
    const s = this.size
    const g = this.pen
    g.font = this.font()
    g.textAlign = 'center'
    g.textBaseline = 'alphabetic'
    g.fillStyle = '#fff'
    const wide = g.measureText(text).width
    const fit = Math.min(1, (s * CELL * 0.97) / wide)
    g.setTransform(fit, 0, 0, 1, ((k % COLS) + 0.5) * s * CELL, (Math.floor(k / COLS) + 0.85) * s)
    g.fillText(text, 0, 0)
    g.setTransform(1, 0, 0, 1, 0, 0)
    const value = k + Math.min(0.99, (wide * fit) / s / 64)
    this.cells.set(text, value)
    if (this.texture) this.texture.needsUpdate = true
    return value
  }

  /** Call before a frame asks for its texts: an overfull board is wiped, and what is still in sight is written again. */
  tidy(): void {
    if (!this.crowded) return
    this.crowded = false
    this.clear()
  }
}
