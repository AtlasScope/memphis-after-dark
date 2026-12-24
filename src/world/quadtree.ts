/** The square quadtree shared by imagery and terrain. x counts east, y counts north. */
export const ROOT_MIN = -40960
export const ROOT_SIZE = 81920

export const tileSize = (level: number) => ROOT_SIZE / (1 << level)
export const tileKey = (level: number, x: number, y: number) => level * 0x4000000 + y * 0x2000 + x

interface LevelIndex {
  x: number
  y: number
  w: number
  h: number
  bits: string
}

/** Which tiles were published, as bit masks per level. */
export class TileIndex {
  readonly maxLevel: number
  readonly minLevel: number
  private levels = new Map<number, { x: number; y: number; w: number; h: number; bits: Uint8Array }>()

  constructor(json: Record<string, LevelIndex>) {
    for (const [k, v] of Object.entries(json)) {
      const raw = atob(v.bits)
      const bits = new Uint8Array(raw.length)
      for (let i = 0; i < raw.length; i++) bits[i] = raw.charCodeAt(i)
      this.levels.set(Number(k), { ...v, bits })
    }
    const keys = [...this.levels.keys()]
    this.maxLevel = Math.max(...keys)
    this.minLevel = Math.min(...keys)
  }

  has(level: number, x: number, y: number): boolean {
    const l = this.levels.get(level)
    if (!l) return false
    const cx = x - l.x
    const cy = y - l.y
    if (cx < 0 || cy < 0 || cx >= l.w || cy >= l.h) return false
    const i = cy * l.w + cx
    return ((l.bits[i >> 3]! >> (i & 7)) & 1) === 1
  }
}
