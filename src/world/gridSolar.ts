/**
 * Solar fields: rows of modules on fixed frames, which lean south, and on trackers, which turn with the sun from east to
 * west. The rows come from pipeline/models/grid/plants.py, the table they are made of from pipeline/models/grid/units.py.
 */
import { clamp } from '../core/math'
import type { SolidInstances } from './Solid'

/** East, north of both ends of a row, height of both ends, size of its tables, and how far it leans to its right in degrees; null when it follows the sun. */
export type SolarRow = [number, number, number, number, number, number, number, number | null]

/** Length of one table, metres. */
const TABLE = 6.6
/** Trackers go no further than this, and their modules cover this share of the ground. */
const MOST = (52 * Math.PI) / 180
const COVER = 0.33
/** Colour of the cells, linear. */
const CELLS = [0.01, 0.0155, 0.034] as const

/** How many tables stand in a row. */
export const tablesIn = (r: SolarRow): number => Math.max(1, Math.round(Math.hypot(r[2] - r[0], r[3] - r[1]) / (TABLE * r[6])))

/**
 * How far a tracked row leans to its right, radians. It faces the sun, but while the sun is low it lies flatter again, so
 * that no row shades the next one. `side`, `up`: direction to the sun, across the row and upwards.
 */
export function leanToSun(side: number, up: number): number {
  if (up <= 0) return 0
  const to = Math.atan2(side, up)
  const open = Math.cos(to) / COVER
  return clamp(open < 1 ? to - Math.sign(to) * Math.acos(open) : to, -MOST, MOST)
}

export class SolarFields {
  /** x, y, z, heading, size and fixed lean of every table; NaN for those that follow the sun. */
  private tables: number[][] = []
  private near: number[][] = []
  private sun = { x: 0, y: -1, z: 0 }

  constructor(
    rows: readonly SolarRow[],
    readonly field: SolidInstances,
  ) {
    for (const r of rows) {
      const [e0, n0, e1, n1, y0, y1, size, lean] = r
      const n = tablesIn(r)
      for (let k = 0; k < n; k++) {
        const t = (k + 0.5) / n
        this.tables.push([e0 + (e1 - e0) * t, y0 + (y1 - y0) * t, -(n0 + (n1 - n0) * t), Math.atan2(e1 - e0, n1 - n0), size, lean === null ? NaN : (lean * Math.PI) / 180])
      }
    }
  }

  /** Takes the tables near the eye. */
  choose(eye: { x: number; y: number; z: number }, reach: number): void {
    this.near = this.tables.filter((t) => Math.hypot(t[0]! - eye.x, t[1]! - eye.y, t[2]! - eye.z) < reach)
    this.place()
  }

  /** Lets the trackers follow. The sun moves a quarter of a degree in a minute, which is as fine as anyone sees. */
  turn(sun: { x: number; y: number; z: number }): void {
    const was = this.sun
    if (Math.abs(sun.x - was.x) + Math.abs(sun.y - was.y) + Math.abs(sun.z - was.z) < 0.004) return
    this.sun = { x: sun.x, y: sun.y, z: sun.z }
    if (this.near.length) this.place()
  }

  private place(): void {
    const { x, y, z } = this.sun
    this.field.begin()
    this.near.forEach(([tx, ty, tz, heading, scale, lean], i) => {
      const roll = Number.isNaN(lean!) ? leanToSun(x * Math.cos(heading!) + z * Math.sin(heading!), y) : lean!
      this.field.add({ x: tx!, y: ty!, z: tz!, heading: heading!, roll, scale: scale!, tint: CELLS, seed: (i * 0.618) % 1 })
    })
    this.field.end()
  }
}
