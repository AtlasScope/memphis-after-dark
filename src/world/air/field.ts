/**
 * The lights of the airfield. Which of them burn, in which colour and towards whom follows the FAA's rules: the approach
 * lights of the runway ends in use, white edges that turn yellow and a middle that turns red towards the far end,
 * flashers that run towards the runway twice a second.
 */
import type { Vector3 } from 'three'
import { clamp, smoothstep } from '../../core/math'
import { TINT, WITH_LAMPS, type LightField, type LightSpec } from '../../render/Lights'
import type { AirfieldData } from '../../workers/airfield.decode'
import type { Floods } from './lamps'
import type { NightInfo } from './nights'

const BLUE = [0.02, 0.5, 8.5] as const
const YELLOW = [1.75, 0.86, 0.06] as const
const FT = 0.3048
const RAD = Math.PI / 180

/** Middle lines of the arms of Concourse B, east and south of both ends, and the height of the lamps on its roof edge. */
export const ARMS = [
  [7149, 11222, 7149, 11390],
  [7149, 11390, 7192, 11407],
  [7192, 11407, 7352, 11575],
] as const
export const ROOF = 45.4
/**
 * The road under runway 18C and its taxiways (pipeline/models/air/crossings.py): for each roadway where its traffic enters
 * and where it leaves (east, south), and a height just above its surface. `half`: metres from its middle to the kerbs.
 */
export const TUNNEL = {
  half: 7.6,
  ways: [
    { from: [7481.52, 10284.88], to: [7811.37, 10250.24], y: 19.84 },
    { from: [7809.51, 10233.27], to: [7479.66, 10267.85], y: 19.91 },
  ],
} as const
/** Metres from the middle line of the concourse to its roof edge, and between the floodlights on it. */
const EDGE = 14
const APART = 38

interface End {
  name: string
  x: number
  z: number
  /** Direction of a landing here, unit length. */
  dx: number
  dz: number
  long: number
}

export interface FieldState {
  /** Runway ends that aircraft land on in this half hour. */
  use: readonly string[]
  /** 0 off, 1 a clear night; the tower turns the lights up in bad weather. */
  level: number
  /** Fog or a storm: the full approach system with red side rows. */
  full: boolean
}

export function endsOf(d: Pick<AirfieldData, 'runways'>): Map<string, End> {
  const out = new Map<string, End>()
  for (const [names, [e0, n0, e1, n1]] of d.runways) {
    const long = Math.hypot(e1 - e0, n1 - n0)
    const dx = (e1 - e0) / long
    const dz = -(n1 - n0) / long
    out.set(names[0], { name: names[0], x: e0, z: -n0, dx, dz, long })
    out.set(names[1], { name: names[1], x: e1, z: -n1, dx: -dx, dz: -dz, long })
  }
  return out
}

/** Landing runways of the half hour, or of the last one in which somebody landed. */
export function inUse(info: Pick<NightInfo, 'landing'>, t: number): string[] {
  const now = Math.floor(t / 1800)
  for (let k = 0; k < 48; k++) {
    const names = info.landing[(((now - k) % 48) + 48) % 48]!
    if (names) return names.split(' ')
  }
  return []
}

const spec: LightSpec = { x: 0, y: 0, z: 0, color: TINT.white, candela: 0 }

/** Fills the field with every steady and flashing light that burns in this state. */
export function fillField(out: LightField, d: AirfieldData, s: FieldState): void {
  out.begin()
  if (s.level <= 0) return out.end()
  const ends = endsOf(d)
  const p = d.lights
  let o = 0
  const put = (i: number, candela: number, color: LightSpec['color'], dir?: readonly [number, number, number], cone = 0, spill = 0.03, more?: Partial<LightSpec>) => {
    Object.assign(spec, { x: p[i * 3]!, y: p[i * 3 + 1]!, z: p[i * 3 + 2]!, candela: candela * s.level, color, dir, cone, spill, size: 0.09, period: 0, phase: 0, duty: 0.5 }, more)
    out.add(spec)
  }
  for (const [name, n] of d.groups) {
    const [kind, ...rest] = name.split('_')
    const label = rest[rest.length - 1]!
    if (kind === 'taxi') for (let i = o; i < o + n; i++) put(i, label === 'blue' ? 7 : 16, label === 'blue' ? BLUE : TINT.green)
    else if (kind === 'edge' || kind === 'centre') {
      const a = ends.get(rest[0]!)!
      const ahead = [a.dx, 0.05, a.dz] as const
      const back = [-a.dx, 0.05, -a.dz] as const
      for (let i = o; i < o + n; i++) {
        const along = (p[i * 3]! - a.x) * a.dx + (p[i * 3 + 2]! - a.z) * a.dz
        const left = a.long - along
        if (kind === 'edge') {
          // Traffic from the first end looks at the side that faces back to it.
          const one = left < 2000 * FT ? YELLOW : TINT.halogen
          const other = along < 2000 * FT ? YELLOW : TINT.halogen
          if (one === other) put(i, 90, one)
          else {
            put(i, 90, one, back, 0, 0)
            put(i, 90, other, ahead, 0, 0)
          }
        } else {
          const red = (remaining: number) => remaining < 1000 * FT || (remaining < 3000 * FT && (i - o) % 2 === 1)
          put(i, 160, red(left) ? TINT.red : TINT.halogen, back, 0.86, 0.02)
          put(i, 160, red(along) ? TINT.red : TINT.halogen, ahead, 0.86, 0.02)
        }
      }
    } else {
      const e = ends.get(label)
      if (e) {
        const outward = [-e.dx * 0.998, 0.06, -e.dz * 0.998] as const
        const use = s.use.includes(label)
        const third = rest[0]
        for (let i = o; i < o + n; i++) {
          const beyond = -((p[i * 3]! - e.x) * e.dx + (p[i * 3 + 2]! - e.z) * e.dz)
          const aside = Math.abs((p[i * 3]! - e.x) * -e.dz + (p[i * 3 + 2]! - e.z) * e.dx)
          if (kind === 'green') put(i, 150, TINT.green, outward, 0.2, 0.04)
          else if (kind === 'end') put(i, 120, TINT.red, [e.dx, 0.05, e.dz], 0.2, 0.03)
          else if (!use) continue
          else if (kind === 'tdz') put(i, 170, TINT.halogen, outward, 0.86, 0.01)
          else if (kind === 'als' && third === 'red') {
            if (s.full) put(i, 300, TINT.red, outward, 0.9, 0.05)
          } else if (kind === 'als' && third === 'white') {
            // In good weather every second bar is enough, with the wide one a thousand feet out.
            const bar = Math.abs(beyond / (200 * FT) - Math.round(beyond / (200 * FT))) < 0.12 && aside < 3
            if (s.full || bar || Math.abs(beyond - 1000 * FT) < 12) put(i, 700, TINT.halogen, outward, 0.93, 0.08)
          } else if (kind === 'als' && third === 'flash') {
            const k = i - o
            if (s.full || n < 6 || (k >= n - 9 && (n - 1 - k) % 2 === 0)) put(i, 4000, TINT.xenon, outward, 0.9, 0.12, { period: 0.5, duty: 0.05, phase: (k + 1) / n, size: 0.15 })
          }
        }
      }
    }
    o += n
  }
  gateLamps(out)
  out.end()
}

/** Metres to the middle line of the two arms of the concourse that have gates. */
export function gateDistance(east: number, north: number): number {
  let least = Infinity
  for (const [x0, z0, x1, z1] of [ARMS[0], ARMS[2]]) {
    const [dx, dz] = [x1 - x0, z1 - z0]
    const s = clamp(((east - x0) * dx + (-north - z0) * dz) / (dx * dx + dz * dz), 0, 1)
    least = Math.min(least, Math.hypot(east - x0 - dx * s, -north - z0 - dz * s))
  }
  return least
}

/** Lux on the pavement from the ramp masts (east, north, ground height each) and from the lamps on the concourse, as gates.glsl has it. */
export function lampLux(masts: ArrayLike<number>, east: number, north: number): number {
  let sum = 0
  for (let i = 0; i < masts.length; i += 3) {
    const d2 = (masts[i]! - east) ** 2 + (masts[i + 1]! - north) ** 2
    if (d2 < 14400) sum += (42000 * 25) / (d2 + 625) ** 1.5
  }
  const d = gateDistance(east, north)
  const off = Math.max(d - 14, 0)
  return sum + 26 * Math.exp(-(((off - 9) / 33) ** 2)) * smoothstep(8, 13, d)
}

/** The four of those floodlights that light a gate most: how far east and south of it they hang. False away from the gates. */
export function gateFloods(east: number, north: number, out: Floods): boolean {
  out.fill(-204)
  let found = 0
  for (const [x0, z0, x1, z1] of [ARMS[0], ARMS[2]]) {
    const long = Math.hypot(x1 - x0, z1 - z0)
    const [ux, uz] = [(x1 - x0) / long, (z1 - z0) / long]
    const [px, pz] = [east - x0, -north - z0]
    const s = px * ux + pz * uz
    const off = pz * ux - px * uz
    if (Math.hypot(s - clamp(s, 0, long), off) > 100) continue
    const side = off > 0 ? EDGE : -EDGE
    const first = clamp(Math.floor(s / APART), 0, Math.floor(long / APART) - 1)
    for (let k = first; k < first + 2 && found < 4 && k * APART < long; k++) {
      out[found * 2] = ux * k * APART - uz * side - px
      out[found * 2 + 1] = uz * k * APART + ux * side - pz
      found++
    }
  }
  return found > 0
}

/** Floodlights on the roof edge beside the gates, one pair every 38 metres as in gates.glsl. */
function gateLamps(out: LightField): void {
  for (const [x0, z0, x1, z1] of [ARMS[0], ARMS[2]]) {
    const long = Math.hypot(x1 - x0, z1 - z0)
    const [ux, uz] = [(x1 - x0) / long, (z1 - z0) / long]
    for (let s = 0; s < long; s += APART)
      for (const side of [-1, 1]) {
        const [nx, nz] = [-uz * side, ux * side]
        Object.assign(spec, { x: x0 + ux * s + nx * EDGE, y: ROOF, z: z0 + uz * s + nz * EDGE, candela: 2600, color: TINT.led, dir: [nx * 0.87, -0.49, nz * 0.87], cone: 0.35, spill: 0.12, size: 0.3, period: 0, phase: 0, duty: 0.5, power: WITH_LAMPS })
        out.add(spec)
      }
  }
  spec.power = undefined
}

/** The four lamps beside a runway that tell a pilot how steep the way down is, as the camera would see them. */
export function addSlopeLights(out: LightField, d: AirfieldData, s: FieldState, cam: Vector3): void {
  if (s.level <= 0) return
  const ends = endsOf(d)
  let o = 0
  for (const [name, n] of d.groups) {
    const e = name.startsWith('papi_') ? ends.get(name.slice(5)) : undefined
    if (e && s.use.includes(e.name)) {
      const aside = (i: number) => Math.abs((d.lights[i * 3]! - e.x) * -e.dz + (d.lights[i * 3 + 2]! - e.z) * e.dx)
      const units = Array.from({ length: n }, (_, k) => o + k).sort((a, b) => aside(a) - aside(b))
      units.forEach((i, k) => {
        const [x, y, z] = [d.lights[i * 3]!, d.lights[i * 3 + 1]!, d.lights[i * 3 + 2]!]
        const back = -((cam.x - x) * e.dx + (cam.z - z) * e.dz)
        const side = (cam.x - x) * -e.dz + (cam.z - z) * e.dx
        const flat = Math.hypot(back, side)
        if (back <= 0 || flat > 25000) return
        const off = Math.atan2(Math.abs(side), back) / RAD
        const up = Math.atan2(cam.y - y - flat * flat * 6.73e-8, flat) / RAD
        const show = (1 - smoothstep(9, 16, off)) * smoothstep(-0.3, 0.2, up) * (1 - smoothstep(9, 14, up))
        if (show <= 0) return
        const white = smoothstep(-0.03, 0.03, up - [3.5, 3.17, 2.83, 2.5][k]!)
        const c = (j: number) => TINT.red[j]! * 0.45 * (1 - white) + TINT.halogen[j]! * white
        Object.assign(spec, { x, y, z, color: [c(0), c(1), c(2)], candela: 3200 * show * Math.min(s.level, 2), dir: undefined, size: 0.12, period: 0 })
        out.add(spec)
      })
    }
    o += n
  }
}
