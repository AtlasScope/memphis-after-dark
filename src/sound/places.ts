/** Where the sounds of the city live: east and north in metres, heights above the gauge zero. */
import { clamp, smoothstep } from '../core/math'

export type Point = readonly [east: number, north: number]

/** The Hernando de Soto Bridge from Arkansas to downtown, and the bundle of three old bridges. */
export const M_BRIDGE: readonly [Point, Point] = [
  [-1160, 897],
  [820, 897],
]
export const OLD_BRIDGES: readonly [Point, Point] = [
  [-1230, -2040],
  [-1850, -1560],
]
/** Undersides of the decks. */
export const M_DECK = 31
export const OLD_DECK = 32

export const BEALE: readonly [Point, Point] = [
  [470, -520],
  [1000, -636],
]
export const AIRPORT: Point = [7000, -11500]
/** Fountains with running water, and the height of their bowls. */
export const FOUNTAINS: readonly { at: Point; height: number; name: string }[] = [
  { name: 'Hebe Fountain, Court Square', at: [750, 113.7], height: 29 },
  { name: 'South Bluffs green', at: [-388, -1532], height: 30 },
  { name: 'Meditation Garden, Graceland', at: [3390.6, -11062.9], height: 30 },
]

export function toSegment(e: number, n: number, [a, b]: readonly [Point, Point]): { distance: number; along: number } {
  const dx = b[0] - a[0]
  const dy = b[1] - a[1]
  const t = clamp(((e - a[0]) * dx + (n - a[1]) * dy) / (dx * dx + dy * dy))
  return { distance: Math.hypot(e - a[0] - dx * t, n - a[1] - dy * t), along: t }
}

/** 0..1: how much a place is a street between tall walls. Downtown lies between the bluff and Danny Thomas Boulevard. */
export function canyon(e: number, n: number): number {
  const across = smoothstep(330, 470, e) * (1 - smoothstep(1150, 1500, e))
  const along = smoothstep(-1500, -1000, n) * (1 - smoothstep(950, 1300, n))
  return across * along
}

/** 0..1: how green and quiet a place is, for insects, frogs and birds. */
export function green(e: number, n: number): number {
  const disc = (x: number, y: number, r: number): number => 1 - smoothstep(r * 0.55, r, Math.hypot(e - x, n - y))
  // Arkansas is floodplain and field; the city east of the river is trees and gardens except for its paved middle.
  const west = 1 - smoothstep(-1500, -900, e)
  const island = disc(330, 2700, 1700) * (1 - smoothstep(620, 900, e - 100))
  const parks = Math.max(disc(-267, -910, 420), disc(-640, -1620, 330), disc(5900, 100, 1300), disc(-1377, -2361, 420), disc(118, 330, 330))
  const suburbs = 0.75 * smoothstep(1700, 3200, Math.hypot(e - 700, n - 100)) * smoothstep(300, 900, e)
  return clamp(Math.max(west, island, parks, suburbs))
}

/** 0..1: flooded fields and sloughs, where frogs gather. That is the Arkansas side; in the city there are only ponds and ditches. */
export const marsh = (e: number): number => 1 - 0.78 * smoothstep(-1500, -900, e)

export interface Highway {
  line: readonly [Point, Point]
  /** Height of the road above the gauge zero. */
  height: number
  /** Traffic compared with the busiest stretch. */
  share: number
  bridge?: 'i40' | 'i55'
}

const along = (share: number, height: number, ...points: Point[]): Highway[] => points.slice(1).map((p, i) => ({ line: [points[i]!, p] as const, height, share }))

/** The interstates as straight pieces between the points where they bend, read off the road network. */
export const HIGHWAYS: readonly Highway[] = [
  { line: M_BRIDGE, height: M_DECK + 4, share: 0.7, bridge: 'i40' },
  {
    line: [
      [-1120, -2210],
      [-2250, -1190],
    ],
    height: OLD_DECK + 4,
    share: 0.6,
    bridge: 'i55',
  },
  // Interstate 40 through Arkansas and past the north of downtown.
  ...along(0.65, 13, [-9000, 1500], [-6000, 1330], [-3900, 900], [-1160, 897]),
  ...along(0.75, 24, [820, 897], [1700, 740], [3400, 560]),
  // The north-south stretch through midtown.
  ...along(1, 26, [3850, 4900], [3700, 2500], [3450, 600], [3200, -1800], [2800, -4300], [3100, -6200], [3100, -8000]),
  // Interstate 55 on both sides of its bridge, and the southern loop past the airport.
  ...along(0.6, 13, [-8000, 1200], [-3300, -850], [-2250, -1190]),
  ...along(0.6, 22, [-1120, -2210], [-700, -2350], [-1400, -3900], [-1550, -6300], [-700, -7250], [1000, -7450], [3500, -8150]),
  ...along(1, 28, [3500, -8150], [6000, -7650], [9000, -7450], [10000, -6950], [13000, -7400]),
  ...along(0.6, 28, [3500, -9200], [5200, -11900], [5200, -14000]),
  ...along(0.9, 28, [3900, 5150], [10500, 5000], [13000, 5200]),
]
