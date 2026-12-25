/** Where the river is, read from the same maps the picture is drawn from: for every spot, how high the water must stand to get there. */
import { clamp } from '../core/math'

interface Sheet {
  /** Pixels along a side, metres a pixel, and the south-west corner. */
  size: number
  cell: number
  east: number
  north: number
  arrival: Uint8Array
}

export interface Edge {
  /** Metres to the edge of the water, below zero when standing over it. */
  distance: number
  /** Where that edge is. */
  east: number
  north: number
}

/** Areas of the two maps used here, from the pipeline that made them. */
const SHEETS = [
  { file: 'shore_core', size: 1024, east: -4346, north: -4596, width: 8192 },
  { file: 'shore_near', size: 1024, east: -20480, north: -20480, width: 40960 },
] as const
const RAYS = 24
const STEPS = [6, 12, 20, 32, 50, 75, 110, 160, 240, 360, 540, 800, 1200, 1800, 2700, 4000, 6000] as const

export class Shore {
  private sheets: Sheet[] = []

  async load(base: string): Promise<void> {
    this.sheets = await Promise.all(
      SHEETS.map(async ({ file, size, east, north, width }) => {
        const r = await fetch(`${base}water/${file}.webp`)
        if (!r.ok) throw new Error(`${r.status} ${file}`)
        const picture = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none', resizeWidth: size, resizeHeight: size, resizeQuality: 'medium' })
        const canvas = document.createElement('canvas')
        canvas.width = canvas.height = size
        const c = canvas.getContext('2d', { willReadFrequently: true })!
        c.drawImage(picture, 0, 0)
        picture.close()
        const rgba = c.getImageData(0, 0, size, size).data
        const arrival = new Uint8Array(size * size)
        for (let i = 0; i < arrival.length; i++) arrival[i] = rgba[i * 4]!
        return { size, cell: width / size, east, north, arrival }
      }),
    )
  }

  get ready(): boolean {
    return this.sheets.length > 0
  }

  /** Whether the river covers a spot when its surface stands `level` metres above the gauge zero. */
  wet(east: number, north: number, level: number): boolean {
    for (const s of this.sheets) {
      const i = Math.floor((east - s.east) / s.cell)
      const j = Math.floor((north - s.north) / s.cell)
      // Row 0 is the south; the codes are tenths of a metre from eight below the gauge zero.
      if (i >= 0 && j >= 0 && i < s.size && j < s.size) return s.arrival[j * s.size + i]! / 10.2 - 8 <= level
    }
    return false
  }

  /** Looks outward in every direction for the nearest place where land and water meet. */
  edge(east: number, north: number, level: number): Edge {
    const here = this.wet(east, north, level)
    let best: number = STEPS[STEPS.length - 1]!
    let angle = 0
    for (let k = 0; k < RAYS; k++) {
      const a = (k / RAYS) * Math.PI * 2
      const de = Math.sin(a)
      const dn = Math.cos(a)
      let last = 0
      for (const step of STEPS) {
        if (last >= best) break
        if (this.wet(east + de * step, north + dn * step, level) !== here) {
          let lo = last
          let hi: number = step
          for (let i = 0; i < 4; i++) {
            const mid = (lo + hi) / 2
            if (this.wet(east + de * mid, north + dn * mid, level) !== here) hi = mid
            else lo = mid
          }
          if (hi < best) {
            best = hi
            angle = a
          }
          break
        }
        last = step
      }
    }
    return { distance: here ? -best : best, east: east + Math.sin(angle) * best, north: north + Math.cos(angle) * best }
  }
}

/** Without the maps: the river past downtown as a straight reach, good enough to know wet from dry. */
export function roughEdge(east: number, north: number): Edge {
  const bank = clamp(-20 + (north + 400) * 0.28, -1100, 60)
  const middle = bank - 450
  const distance = Math.abs(east - middle) - 450
  return { distance, east: east > middle ? bank : bank - 900, north }
}
