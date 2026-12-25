/** public/data/colossus/sites.json as pipeline/models/colossus/publish.py writes it. */
import type { Basis } from '../../city/types'

export type SiteName = 'one' | 'two' | 'south'

export interface ZoneEntry {
  name: string
  /** Metres from the edge of the zone within which its detail is drawn. */
  near: number
  /** Middle: east, height, north. */
  at: [number, number, number]
  radius: number
}

export interface SiteEntry {
  name: SiteName
  /** East and north of the origin of all meshes of the site. */
  origin: [number, number]
  /** Name of the mesh for any distance, in models/colossus.<site>.bin. */
  main: string
  zones: ZoneEntry[]
  /** Words for the phase numbers that the vertices carry, for `standing` in src/city/colossus.ts. */
  phases: string[]
}

export interface UnitEntry {
  /** Metres within which the fine model is drawn. */
  near: number
  /** Half width, height and half length. */
  size: [number, number, number]
  low: number
  /** x, y, z, radius, turns per second, blades. */
  fans?: number[][]
  /** x, y, z, diameter, degrees Celsius, metres per second. */
  exhaust?: number[][]
}

export interface GroupEntry {
  site: SiteName
  phase: string
  unit: string
  /** East and north from the origin in 5 cm, height in 1 cm, heading in 0.1 degree, four numbers for each machine. */
  at: number[]
  /** Thousandths of the growth of the phase at which each one appears; evenly spread when left out. */
  order?: number[]
  scale?: number
  /** Which of `paints` (linear light) each one wears. */
  tint?: number[]
  paints?: [number, number, number][]
  /** Parked vehicles: how busy the lot must be for this one to be there, 0..255. */
  rank?: number[]
  text?: number
}

/** A way inside the fences and those who are on it. */
export interface RouteEntry {
  site: SiteName
  phase: string
  unit: string
  /** East and north in 5 cm and height in 1 cm of the scene, three numbers for each point. */
  at: number[]
  /** Round and round, or to and fro. */
  closed: boolean
  /** Metres per second. */
  speed: number
  /** How many at the busiest hour, and which places they take among all who go round on the same way. */
  count: number
  first: number
  of: number
  paints: [number, number, number][]
  /** Length of the vehicle, for its lamps. */
  long?: number
}

export interface TextEntry {
  title: string
  detail: string
  basis: Basis
  /** Id of the statement in facts.json. */
  fact: string | null
  since?: string | null
  until?: string | null
}

export interface PlaceEntry {
  site: SiteName
  text: number
  ring: [number, number][]
  base: number
  top: number
}

export interface LampKind {
  name: string
  color: [number, number, number]
  candela: number
  size: number
  /** Share of the axis that points down; the rest follows the heading. */
  down: number
  cone: number
  spill: number
}

export interface Manifest {
  sites: SiteEntry[]
  units: Record<string, UnitEntry>
  groups: GroupEntry[]
  fences: { site: SiteName; phase: string; height: number; at: number[] }[]
  routes: RouteEntry[]
  /** Rows: site, phase, kind, east, height, north (scaled like groups), heading in degrees. */
  lamps: { kinds: LampKind[]; rows: [SiteName, string, number, number, number, number, number][] }
  texts: TextEntry[]
  places: PlaceEntry[]
}
