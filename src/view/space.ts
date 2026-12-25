/** Directions and screen points for a camera that never rolls. Vectors are east, north, up. */
import type { CameraPose } from './types'

export type Vec = [east: number, north: number, up: number]

const TURN = Math.PI * 2
export const RAD = Math.PI / 180

export const AXES = ['east', 'north', 'up', 'yaw', 'pitch', 'fov'] as const
export type Axis = (typeof AXES)[number]
export type Rates = Record<Axis, number>
export const NONE: Readonly<Rates> = { east: 0, north: 0, up: 0, yaw: 0, pitch: 0, fov: 0 }

/** One of something for each number of a pose. */
export const each = <T>(make: (axis: Axis) => T): Record<Axis, T> =>
  ({ east: make('east'), north: make('north'), up: make('up'), yaw: make('yaw'), pitch: make('pitch'), fov: make('fov') }) satisfies Record<Axis, T>

/** The same angle, half a turn at most either way. */
export const wrap = (a: number): number => a - TURN * Math.round(a / TURN)

export const poseOf = (p: Readonly<CameraPose>): CameraPose => ({ east: p.east, north: p.north, up: p.up, yaw: p.yaw, pitch: p.pitch, fov: p.fov })

/** Unit vector for a compass bearing and a tilt. */
export function towards(yaw: number, pitch: number): Vec {
  const c = Math.cos(pitch)
  return [Math.sin(yaw) * c, Math.cos(yaw) * c, Math.sin(pitch)]
}

/** A point on the screen as slopes from the centre: right and up, per unit of depth. */
export function slopes(x: number, y: number, width: number, height: number, fov: number): [number, number] {
  const t = Math.tan((fov * RAD) / 2)
  return [((2 * x) / width - 1) * t * (width / height), (1 - (2 * y) / height) * t]
}

/** The direction in which a screen point looks. */
export function lineOf(p: Readonly<CameraPose>, right: number, up: number): Vec {
  const s = Math.sin(p.pitch)
  const c = Math.cos(p.pitch)
  const ahead = c - up * s
  const n = 1 / Math.hypot(right, up, 1)
  return [(Math.sin(p.yaw) * ahead + Math.cos(p.yaw) * right) * n, (Math.cos(p.yaw) * ahead - Math.sin(p.yaw) * right) * n, (up * c + s) * n]
}

/** From the camera to a point: direction and distance. */
export function lineTo(p: Readonly<CameraPose>, at: Readonly<Vec>): [Vec, number] {
  const e = at[0] - p.east
  const n = at[1] - p.north
  const u = at[2] - p.up
  const reach = Math.max(1e-6, Math.hypot(e, n, u))
  return [[e / reach, n / reach, u / reach], reach]
}

/** How far the camera may look down and up, radians. */
export const LOWEST = -1.553
export const HIGHEST = 1.3

/** Turns the camera on the spot until the direction `d` appears at a screen point. */
export function aimAt(p: CameraPose, d: Readonly<Vec>, right: number, up: number, low = LOWEST, high = HIGHEST): void {
  const reach = Math.hypot(up, 1) / Math.hypot(right, up, 1)
  const rise = Math.asin(Math.max(-1, Math.min(1, d[2] / reach)))
  // Two tilts put the direction at that height of the screen: this side of straight down and beyond it.
  const near = rise - Math.atan2(up, 1)
  const past = near + (rise < 0 ? -Math.PI : Math.PI) - 2 * rise
  p.pitch = Math.max(low, Math.min(high, Math.abs(past - p.pitch) < Math.abs(near - p.pitch) ? past : near))
  const ahead = Math.cos(p.pitch) - up * Math.sin(p.pitch)
  p.yaw += wrap(Math.atan2(d[0], d[1]) - Math.atan2(right, ahead) - p.yaw)
}

/** Swings the camera round a point that keeps its place on the screen: `turn` clockwise from above, `tilt` upwards. */
export function swingRound(p: CameraPose, at: Readonly<Vec>, turn: number, tilt: number): void {
  const de = p.east - at[0]
  const dn = p.north - at[1]
  const du = p.up - at[2]
  // Tilt first, about the camera's own right hand axis.
  const s = Math.sin(p.yaw)
  const c = Math.cos(p.yaw)
  const along = de * s + dn * c
  const aside = de * c - dn * s
  const ct = Math.cos(tilt)
  const st = Math.sin(tilt)
  const a = along * ct - du * st
  const u = along * st + du * ct
  p.pitch += tilt
  p.yaw += turn
  const s2 = Math.sin(p.yaw)
  const c2 = Math.cos(p.yaw)
  p.east = at[0] + a * s2 + aside * c2
  p.north = at[1] + a * c2 - aside * s2
  p.up = at[2] + u
}
