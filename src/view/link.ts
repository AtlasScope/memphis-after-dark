/** A camera pose as a short piece of text for the address bar: to 0.1 m and 0.01 degrees. */
import { clamp } from '../core/math'
import type { CameraPose } from './types'

const RAD = Math.PI / 180

/** Shortest text for a number with at most `digits` decimals. */
const short = (n: number, digits: number): string => String(Number(n.toFixed(digits)))
const round = (degrees: number): number => ((degrees % 360) + 360) % 360

/** East, north, height, compass bearing, tilt and field of view: "412.5,-530.1,64,98.25,-12.3,42". */
export function viewToHash(p: Readonly<CameraPose>): string {
  // Rounded before it is wrapped, so that 359.999 reads 0 and not 360.
  const bearing = round(Number((p.yaw / RAD).toFixed(2)))
  return [short(p.east, 1), short(p.north, 1), short(p.up, 1), short(bearing, 2), short(p.pitch / RAD, 2), short(p.fov, 1)].join(',')
}

/** Reads what `viewToHash` wrote, or a hand-made variation of it. Null when it does not describe a view. */
export function hashToView(text: string): CameraPose | null {
  const n = text.split(',').map((s) => (s.trim() === '' ? NaN : Number(s)))
  if (n.length < 5 || !n.slice(0, 5).every(Number.isFinite)) return null
  const [east, north, up, bearing, tilt, fov] = n as [number, number, number, number, number, number | undefined]
  return {
    east: clamp(east, -40000, 40000),
    north: clamp(north, -40000, 40000),
    up: clamp(up, -30, 30000),
    yaw: round(bearing) * RAD,
    pitch: clamp(tilt, -89.9, 89.9) * RAD,
    fov: fov !== undefined && Number.isFinite(fov) ? clamp(fov, 8, 90) : 46,
  }
}
