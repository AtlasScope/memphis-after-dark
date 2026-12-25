/**
 * The country beyond the map. Heights and colours end 41 km out, which from the air shows as a straight edge short of the
 * horizon. This ring carries on with the mirror image of the map: through that much haze it is simply more of the same country.
 */
import { BufferAttribute, BufferGeometry, Mesh, type Material } from 'three'
import { ROOT_MIN } from './quadtree'

const EDGE = -ROOT_MIN
/** Distances of the rings from the middle, metres. The first follows the square edge of the map, the last is a circle. */
const RINGS = [1, 1.09, 1.2, 1.34, 1.52, 1.74, 2.02, 2.36, 2.8, 3.4].map((k) => k * EDGE)
const SPOKES = 128

/** A place beyond the edge folded back onto the map. */
export function folded(v: number): number {
  const t = (((v + EDGE) % (4 * EDGE)) + 4 * EDGE) % (4 * EDGE)
  return EDGE - Math.abs(t - 2 * EDGE)
}

export function farLand(heightAt: (east: number, north: number) => number, material: Material): Mesh {
  const at = new Float32Array(RINGS.length * SPOKES * 3)
  const up = new Float32Array(RINGS.length * SPOKES * 4)
  const index: number[] = []
  RINGS.forEach((r, k) => {
    const round = k / (RINGS.length - 1)
    for (let i = 0; i < SPOKES; i++) {
      const a = ((i + 0.5) / SPOKES) * 2 * Math.PI
      const s = Math.sin(a)
      const c = Math.cos(a)
      const square = r / Math.max(Math.abs(s), Math.abs(c))
      const d = square + (r - square) * round
      const e = s * d
      const n = c * d
      const v = k * SPOKES + i
      const inside = EDGE - 200
      at.set([e, heightAt(Math.max(-inside, Math.min(inside, folded(e))), Math.max(-inside, Math.min(inside, folded(n)))) - (k ? 0 : 3), n], v * 3)
      up.set([0, 0, 0, 0], v * 4)
      if (!k) continue
      const j = k * SPOKES + ((i + 1) % SPOKES)
      index.push(v, v - SPOKES, j, j, v - SPOKES, j - SPOKES)
    }
  })
  const g = new BufferGeometry()
  g.setAttribute('position', new BufferAttribute(at, 3))
  g.setAttribute('aNormal', new BufferAttribute(up, 4))
  g.setIndex(index)
  const m = new Mesh(g, material)
  m.name = 'far land'
  m.matrixAutoUpdate = false
  m.frustumCulled = false
  m.renderOrder = 301
  m.visible = false
  return m
}
