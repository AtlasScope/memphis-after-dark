/** Saves the picture on the screen as a PNG, up to twice as fine, with a small caption when asked. */
import type { Engine } from '../render/Engine'

export interface PhotoOptions {
  /** 1 or 2: multiples of the picture on screen. */
  scale: number
  /** Two short lines set in the lower left corner. */
  caption?: { title: string; line: string } | undefined
  /** Draws one finished frame at the engine's current size. */
  render: () => void
  /** Puts size and scale back to what the frame loop wants. */
  restore: () => void
}

/** Longest side that common graphics hardware and browsers still accept without trouble. */
const LONGEST = 7680

export async function takePhoto(engine: Engine, o: PhotoOptions): Promise<Blob> {
  const canvas = engine.renderer.domElement
  const cssW = canvas.clientWidth || window.innerWidth
  const cssH = canvas.clientHeight || window.innerHeight
  const wanted = window.devicePixelRatio * o.scale
  const dpr = Math.min(wanted, LONGEST / Math.max(cssW, cssH))
  const { quality, resolutionScale } = engine
  const { pixelRatio } = quality
  let copy: HTMLCanvasElement
  try {
    engine.resolutionScale = 1
    // The tier's limit on pixels protects the frame rate; a single still may exceed it.
    quality.pixelRatio = dpr
    engine.resize(cssW, cssH, dpr)
    o.render()
    // The drawing buffer is only valid until this task ends: copy it at once.
    copy = document.createElement('canvas')
    copy.width = canvas.width
    copy.height = canvas.height
    const c = copy.getContext('2d')
    if (!c) throw new Error('No 2D canvas')
    c.drawImage(canvas, 0, 0)
    if (o.caption) letter(c, copy.width, copy.height, o.caption)
  } finally {
    quality.pixelRatio = pixelRatio
    engine.resolutionScale = resolutionScale
    o.restore()
  }
  return new Promise((ok, no) => {
    copy.toBlob((b) => (b ? ok(b) : no(new Error('The picture could not be encoded'))), 'image/png')
  })
}

function letter(c: CanvasRenderingContext2D, w: number, hgt: number, caption: { title: string; line: string }): void {
  const u = Math.max(11, Math.min(w, hgt) / 46)
  const pad = u * 1.7
  const shade = c.createLinearGradient(0, hgt - u * 8, 0, hgt)
  shade.addColorStop(0, 'rgba(7,11,20,0)')
  shade.addColorStop(1, 'rgba(7,11,20,.72)')
  c.fillStyle = shade
  c.fillRect(0, hgt - u * 8, w, u * 8)
  c.fillStyle = '#f1eadb'
  c.textBaseline = 'alphabetic'
  c.font = `640 ${u * 1.15}px "Archivo Variable", sans-serif`
  c.fillText(caption.title, pad, hgt - pad - u * 1.35, w - pad * 2)
  c.font = `420 ${u * 0.82}px "Archivo Variable", sans-serif`
  c.fillStyle = 'rgba(241,234,219,.86)'
  c.fillText(caption.line, pad, hgt - pad, w - pad * 2)
}

/** Hands a file to the visitor. */
export function saveFile(blob: Blob, name: string): void {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = name
  document.body.append(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 20000)
}
