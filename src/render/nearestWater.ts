import type { PerspectiveCamera } from 'three'

/** Slopes of the lines of sight that look for water. */
const DIPS = Array.from({ length: 52 }, (_, k) => 0.004 * 1.15 ** k)
/** What lies farther away is not looked at, metres. */
const FAR = 14_000

/**
 * How far in front of the camera the nearest water in the picture begins, or Infinity when there is none that needs a mirror:
 * a river that is only a line at the horizon, thinner than two pixels, does not. Looks along a fan of lines of sight, most of
 * them close to the horizon. Buildings in between do not count.
 *
 * `up` is the height of the camera above the water, `pixel` the angle of a pixel; `wet` answers for metres east and north.
 */
export function nearestWater(camera: PerspectiveCamera, up: number, pixel: number, wet: (east: number, north: number) => boolean): number {
  const { x: east, z: south } = camera.position
  if (up < 30 && wet(east, -south)) return 0
  const e = camera.matrixWorld.elements
  const tall = Math.tan((camera.fov * Math.PI) / 360) * 1.15
  const wide = tall * camera.aspect
  const ahead = Math.atan2(-e[8]!, e[10]!) // clockwise from north
  const span = Math.min(Math.PI, Math.atan(wide / Math.max(0.05, Math.hypot(e[8]!, e[10]!) - tall * Math.abs(e[9]!))))
  let nearest = Infinity
  for (let i = -8; i <= 8; i++) {
    const a = ahead + (span * i) / 8
    const x = Math.sin(a)
    const z = -Math.cos(a)
    // In the camera's own axes, looking along -z.
    const front = (dip: number) => -(e[8]! * x - e[9]! * dip + e[10]! * z)
    /** Does the line of sight that falls by `dip` metres for each metre meet water within the picture? */
    const water = (dip: number): boolean => {
      const far = up / dip
      const f = front(dip)
      if (far > FAR || f <= 0) return false
      if (Math.abs(e[0]! * x - e[1]! * dip + e[2]! * z) > f * wide || Math.abs(e[4]! * x - e[5]! * dip + e[6]! * z) > f * tall) return false
      return wet(east + x * far, -(south + z * far))
    }
    /** The last slope that meets water on the way to one that does not. */
    const bank = (inside: number, outside: number): number => {
      for (let k = 0; k < 4; k++) {
        const mid = Math.sqrt(inside * outside)
        if (water(mid)) inside = mid
        else outside = mid
      }
      return inside
    }
    // From the steepest line up, one stretch of water after the other, until one is wide enough to be seen.
    for (let d = DIPS.length - 1; d >= 0; d--) {
      if (!water(DIPS[d]!)) continue
      const near = bank(DIPS[d]!, DIPS[d + 1] ?? DIPS[d]! * 2)
      while (d > 0 && water(DIPS[d - 1]!)) d--
      const end = bank(DIPS[d]!, DIPS[d - 1] ?? DIPS[d]! / 2)
      if (near - end < 2 * pixel) continue
      nearest = Math.min(nearest, (up / near) * front(near))
      break
    }
  }
  return nearest
}
