/**
 * The ways of trains and trolleys as places on the rails. `public/data/rail/ways.bin` holds pieces of track, east, north
 * and the top of the rail, and for each way the chain of pieces it runs over (pipeline/rail_paths.py).
 */
import { readColumns, placeOnPath, type Path } from './network'
import type { Place } from './crossings'
import { gunzip } from '../world/loader'

/** What stands beside a street that crosses rails: a crossbuck, most of them with lamps and an arm. */
export interface Mast {
  /** Foot of the mast, right of the road, as the traffic sees it that has to wait there. */
  east: number
  north: number
  up: number
  /** Direction of that traffic. */
  heading: number
  /** Metres its arm has to reach. */
  reach: number
  arms: boolean
  lamps: boolean
  /** Number in CROSSINGS of src/city/rail.ts, or -1 where only sidings cross that no train uses here. */
  crossing: number
}

export class RailWays {
  readonly names: readonly string[]
  readonly masts: readonly Mast[]
  private readonly first: Int32Array
  private readonly chains: Int32Array
  private readonly paths = new Map<string, Path>()

  constructor(private readonly c: ReturnType<typeof readColumns>) {
    this.names = c.info.ways as string[]
    this.first = starts(c.get('piece.points'))
    this.chains = starts(c.get('way.pieces'))
    const g = (k: string): ArrayLike<number> => c.get('gear.' + k)
    this.masts = Array.from(g('x'), (east, i) => ({
      east,
      north: g('y')[i]!,
      up: g('h')[i]!,
      heading: g('heading')[i]!,
      reach: g('reach')[i]!,
      arms: (g('flags')[i]! & 1) > 0,
      lamps: (g('flags')[i]! & 2) > 0,
      crossing: g('crossing')[i]! - 1,
    }))
  }

  /**
   * Every stretch of rail that one of these ways uses, each only once and laid in the direction of travel: its points, the
   * metres along the first way that uses it at which it begins, and all ways that run over it.
   */
  stretches(names: readonly string[]): { points: Path; from: number; ways: string[] }[] {
    const list = this.c.get('way.list')
    const out = new Map<number, { points: Path; from: number; ways: string[] }>()
    for (const name of names) {
      const way = this.names.indexOf(name)
      let from = 0
      for (let i = this.chains[way]!; i < this.chains[way + 1]!; i++) {
        let s = out.get(list[i]!)
        if (s) s.ways.push(name)
        else out.set(list[i]!, (s = { points: this.join([list[i]!]), from, ways: [name] }))
        from += s.points[s.points.length - 1]!
      }
    }
    return [...out.values()]
  }

  /** Points of a way with the metres along it: east, north, up, metres. The same array comes back every time. */
  path(name: string): Path {
    let p = this.paths.get(name)
    if (!p) this.paths.set(name, (p = this.lay(this.names.indexOf(name))))
    return p
  }

  /** The place so many metres along a way; `out` is reused when given. A ring goes on where it began. */
  place(name: string, metres: number, out?: Place): Place {
    const p = this.path(name)
    const long = p[p.length - 1]!
    if ((metres < 0 || metres > long) && Math.hypot(p[0]! - p[p.length - 4]!, p[1]! - p[p.length - 3]!) < 1) metres = ((metres % long) + long) % long
    return placeOnPath(p, metres, out)
  }

  private lay(way: number): Path {
    if (way < 0) throw new Error('no such way')
    return this.join(this.c.get('way.list').subarray(this.chains[way]!, this.chains[way + 1]!))
  }

  /** One line from pieces, given as twice their number, plus one when they are run backwards. */
  private join(list: ArrayLike<number>): Path {
    const x = this.c.get('rail.x')
    const y = this.c.get('rail.y')
    const h = this.c.get('rail.h')
    const out: number[] = []
    let s = 0
    for (let i = 0; i < list.length; i++) {
      const piece = list[i]! >> 1
      const back = list[i]! & 1
      const a = this.first[piece]!
      const b = this.first[piece + 1]!
      for (let j = 0; j < b - a; j++) {
        const k = back ? b - 1 - j : a + j
        const n = out.length
        if (n) {
          const d = [x[k]! - out[n - 4]!, y[k]! - out[n - 3]!, h[k]! - out[n - 2]!] as const
          const far = d[0] * d[0] + d[1] * d[1] + d[2] * d[2]
          // Where a switch lies a few centimetres back or beside, the line does not turn for it.
          if (far < 0.09) continue
          if (n > 4 && far < 36 && d[0] * (out[n - 4]! - out[n - 8]!) + d[1] * (out[n - 3]! - out[n - 7]!) + d[2] * (out[n - 2]! - out[n - 6]!) <= 0) continue
          s += Math.sqrt(far)
        }
        out.push(x[k]!, y[k]!, h[k]!, s)
      }
    }
    return Float32Array.from(out)
  }
}

function starts(count: ArrayLike<number>): Int32Array {
  const out = new Int32Array(count.length + 1)
  for (let i = 0; i < count.length; i++) out[i + 1] = out[i]! + count[i]!
  return out
}

export const readRailWays = (data: ArrayBuffer): RailWays => new RailWays(readColumns(data))

let shared: Promise<RailWays> | null = null
/** Loads the ways once for everybody who needs them; `base` is the address of the data folder. */
export const loadRailWays = (base: string): Promise<RailWays> =>
  (shared ??= fetch(base + 'rail/ways.bin')
    .then(gunzip)
    .then(readRailWays)
    .catch((e: unknown) => {
      shared = null
      throw e
    }))
