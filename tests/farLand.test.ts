import { MeshBasicMaterial, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { farLand, folded } from '../src/world/farLand'

describe('the country beyond the map', () => {
  it('folds places back onto the map without a break at its edge', () => {
    expect(folded(1234)).toBeCloseTo(1234)
    expect(folded(40960)).toBeCloseTo(40960)
    expect(folded(41960)).toBeCloseTo(39960)
    expect(folded(-41960)).toBeCloseTo(-39960)
    for (let v = -140000; v < 140000; v += 777) expect(Math.abs(folded(v))).toBeLessThanOrEqual(40960)
  })

  it('surrounds the map on all sides, facing up', () => {
    const m = farLand(() => 20, new MeshBasicMaterial())
    const p = m.geometry.getAttribute('position')
    const index = m.geometry.getIndex()!
    const v = [new Vector3(), new Vector3(), new Vector3()] as const
    // The shader turns north into -Z, so in world space a triangle has to run anticlockwise seen from above.
    const world = (i: number, o: Vector3): Vector3 => o.set(p.getX(i), p.getY(i), -p.getZ(i))
    for (let t = 0; t < index.count; t += 3) {
      v.forEach((o, k) => world(index.getX(t + k), o))
      const n = v[1].clone().sub(v[0]).cross(v[2].clone().sub(v[0]))
      expect(n.y).toBeGreaterThan(0)
    }
    for (let i = 0; i < p.count; i++) expect(Math.max(Math.abs(p.getX(i)), Math.abs(p.getZ(i)))).toBeGreaterThan(40959)
  })
})
