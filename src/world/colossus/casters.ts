/**
 * What throws shadows into which map. In the map around the viewer a texel is a hand wide and everything counts. In the wider ones
 * it covers up to several metres: there boxes do for the machines, and what is narrower than a metre would be drawn for nothing.
 */
import { BufferAttribute, BufferGeometry, type Camera, type Mesh, type OrthographicCamera } from 'three'

/** Metres a texel from which on boxes stand in for the machines, and the small parts of the sites throw no shadow. */
export const BOXES = 0.65
/** Metres a texel from which on only the broad faces of the sites throw one. */
export const BROAD = 1.1

/** Draws nothing of a geometry: with a start beyond its end three.js returns before the call. */
export const skip = (g: BufferGeometry): void => g.setDrawRange(Infinity, 0)
export const whole = (g: BufferGeometry): void => g.setDrawRange(0, Infinity)

/** Lets `shadow` take part only in maps whose texels are `from` to `to` metres wide. `size` is the number of texels across a map. */
export function between(shadow: Mesh, size: number, from: number, to: number, draw: (camera: Camera) => void = () => whole(shadow.geometry)): void {
  shadow.onBeforeRender = (_renderer, _scene, camera) => {
    const { left, right } = camera as OrthographicCamera
    const texel = (right - left) / size
    if (texel >= from && texel < to) draw(camera)
    else skip(shadow.geometry)
  }
}

/** The same vertices, but only the triangles that are at least `width` metres wide. `step` is one unit of the positions in metres. */
export function broad(g: BufferGeometry, step: number, width: number): BufferGeometry {
  const p = g.getAttribute('aPos').array
  const from = g.index!.array
  const to = from.slice()
  const least = (width / step) ** 2
  let n = 0
  for (let i = 0; i < from.length; i += 3) {
    const a = from[i]! * 4
    const b = from[i + 1]! * 4
    const c = from[i + 2]! * 4
    const ux = p[b]! - p[a]!
    const uy = p[b + 1]! - p[a + 1]!
    const uz = p[b + 2]! - p[a + 2]!
    const vx = p[c]! - p[a]!
    const vy = p[c + 1]! - p[a + 1]!
    const vz = p[c + 2]! - p[a + 2]!
    const x = uy * vz - uz * vy
    const y = uz * vx - ux * vz
    const z = ux * vy - uy * vx
    // Twice the area over the longest side is the width, here all of it squared
    const longest = Math.max(ux * ux + uy * uy + uz * uz, vx * vx + vy * vy + vz * vz, (ux - vx) ** 2 + (uy - vy) ** 2 + (uz - vz) ** 2)
    if (x * x + y * y + z * z < least * longest) continue
    to[n++] = from[i]!
    to[n++] = from[i + 1]!
    to[n++] = from[i + 2]!
  }
  const out = new BufferGeometry()
  for (const name of ['position', 'aPos', 'aNrm', 'aGlow']) out.setAttribute(name, g.getAttribute(name))
  out.setIndex(new BufferAttribute(to.slice(0, n), 1))
  out.boundingSphere = g.boundingSphere
  return out
}
