/** What pipeline/models/industry/yards.py writes into industry.sites.json. Places are east, up, north in scene metres. */
import type { Crane, Trade } from '../../city/port'

type Spot = readonly [number, number, number]
type Rgb = readonly [number, number, number]

export interface YardEntry {
  name: 'lamar' | 'gateway'
  mid: readonly [east: number, north: number]
  radius: number
  /** Share of the city that is dark when the power fails here. */
  feeder: number
  /**
   * Seven numbers for each place of containers: decimetres east and north of the middle, centimetres of height, tenths of a
   * degree, 0 for 40 and 1 for 53 feet, paint, how many lie on top of each other or 0 for one on a chassis.
   */
  boxes: readonly number[]
  /** Six numbers for each empty chassis, the same without the last. */
  chassis: readonly number[]
}

export interface TowerEntry extends ReadonlyArray<number | string | Rgb> {
  0: number // east
  1: number // north
  2: number // ground
  3: number // which model
  4: number // scale
  5: string // l laser survey, f FAA, a assumed; with ? the kind is assumed as well
  6: Rgb // paint
  7: string // town
}

export interface SitesFile {
  paints: readonly Rgb[]
  frames: readonly Rgb[]
  yards: readonly YardEntry[]
  crane: {
    at: readonly [east: number, north: number]
    heading: number
    /** Lamps under the girders: across the tracks, up, along them. */
    lamps: Readonly<Record<Crane['kind'], readonly Spot[]>>
    all: readonly Crane[]
  }
  towers: readonly TowerEntry[]
  flares: readonly { name: string; at: Spot; feeder: number }[]
  /** Openings through which the arc is seen: place, metres wide and high, the way they face in degrees from north; and where the fume rises. */
  furnace: { feeder: number; openings: readonly (readonly [e: number, up: number, n: number, wide: number, high: number, facing: number])[]; vent: Spot }
  docks: readonly { name: string; kind: Trade; feeder: number; lamps: readonly Spot[]; spout: Spot | null }[]
}
