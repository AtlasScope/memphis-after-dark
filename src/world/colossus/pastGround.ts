/**
 * The ground of the Colossus sites at earlier dates. The picture of the city shows the pads, roads and yards of today; before
 * they were built other tiles take its place, cut by pipeline/models/colossus/epochs.py from older aerial photographs.
 */
import { tileKey } from '../quadtree'

interface Epoch {
  name: string
  /** The first day on which the next picture, or today's, holds. */
  until: string
  /** East and north numbers of the tiles that differ from the epoch after it, in one flat list per level. */
  tiles: Record<string, number[]>
}

/** public/data/colossus/ground/index.json: for every site its epochs, the oldest first. */
export interface PastIndex {
  finest: number
  sites: Record<string, Epoch[]>
}

export class PastGround {
  private sites: { until: number[]; files: Map<number, string>[]; now: number }[]

  constructor(private index: PastIndex) {
    this.sites = Object.values(index.sites).map((epochs) => {
      const files: Map<number, string>[] = []
      // From the latest back: a tile that an epoch does not list looked the same in the one after it.
      for (let k = epochs.length - 1; k >= 0; k--) {
        const known = new Map(files[0])
        for (const [level, list] of Object.entries(epochs[k]!.tiles))
          for (let i = 0; i < list.length; i += 2) known.set(tileKey(Number(level), list[i]!, list[i + 1]!), `colossus/ground/${epochs[k]!.name}/${level}/${list[i]}_${list[i + 1]}.webp`)
        files.unshift(known)
      }
      return { until: epochs.map((e) => Date.parse(e.until)), files, now: epochs.length }
    })
  }

  /** Sets the date. True when another picture holds than before. */
  date(ms: number): boolean {
    let other = false
    for (const s of this.sites) {
      const next = s.until.findIndex((t) => ms < t)
      const k = next < 0 ? s.until.length : next
      other ||= k !== s.now
      s.now = k
    }
    return other
  }

  /** File of a tile at the date set: null where the older picture has nothing so fine, undefined where the present one is right. */
  readonly file = (level: number, x: number, y: number): string | null | undefined => {
    const up = Math.max(0, level - this.index.finest)
    for (const s of this.sites) {
      const file = s.files[s.now]?.get(tileKey(level - up, x >> up, y >> up))
      if (file) return up ? null : file
    }
    return undefined
  }
}
