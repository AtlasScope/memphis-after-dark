/**
 * Floors that people walk on above the ground: the lawn roof and ramp of Beale Street Landing, its dock, bridges, stairs and
 * platforms of the river parks. The table comes with models/parks.moving.json (pipeline/models/parks/decks.py).
 */
import { clamp } from '../core/math'

/** A way with a middle line of east, north and height, or a level floor with its outline. Metres, heights of the scene. */
export interface Deck {
  line?: [number, number, number][]
  /** Half the width of the way, one for all or one for every point. */
  half?: number | number[]
  ring?: [number, number][]
  y?: number
  /** Its heights count from the water. */
  rides?: boolean
}

function inside(ring: readonly (readonly [number, number])[], e: number, n: number): boolean {
  let hit = false
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [ae, an] = ring[i]!
    const [be, bn] = ring[j]!
    if (an > n !== bn > n && e < ((be - ae) * (n - an)) / (bn - an) + ae) hit = !hit
  }
  return hit
}

export class Decks {
  private rows: { deck: Deck; box: [number, number, number, number] }[]

  constructor(decks: readonly Deck[]) {
    this.rows = decks.map((deck) => {
      const p = deck.ring ?? deck.line ?? []
      const r = Math.max(0, ...[deck.half ?? 0].flat())
      const e = p.map((q) => q[0])
      const n = p.map((q) => q[1])
      return { deck, box: [Math.min(...e) - r, Math.min(...n) - r, Math.max(...e) + r, Math.max(...n) + r] }
    })
  }

  /** The highest floor at a place that is not above `most`, or -Infinity where there is none. water: height of the river there. */
  at(east: number, north: number, most: number, water: () => number): number {
    let best = -Infinity
    for (const { deck, box } of this.rows) {
      if (east < box[0] || north < box[1] || east > box[2] || north > box[3]) continue
      const lift = deck.rides ? water() : 0
      const keep = (y: number) => {
        if (y + lift <= most && y + lift > best) best = y + lift
      }
      if (deck.ring) {
        if (inside(deck.ring, east, north)) keep(deck.y ?? 0)
        continue
      }
      // The nearest stretch of the way counts, so that a slope keeps its height across its whole width.
      const l = deck.line ?? []
      let near = Infinity
      let height = 0
      let half = 0
      for (let i = 1; i < l.length; i++) {
        const [ae, an, ay] = l[i - 1]!
        const [be, bn, by] = l[i]!
        const de = be - ae
        const dn = bn - an
        const t = clamp(((east - ae) * de + (north - an) * dn) / Math.max(1e-6, de * de + dn * dn))
        const d = Math.hypot(east - ae - de * t, north - an - dn * t)
        if (d >= near) continue
        near = d
        height = ay + (by - ay) * t
        half = Array.isArray(deck.half) ? deck.half[i - 1]! + (deck.half[i]! - deck.half[i - 1]!) * t : (deck.half ?? 0)
      }
      if (near <= half) keep(height)
    }
    return best
  }
}
