import { PerspectiveCamera, Vector3 } from 'three'
import { describe, expect, it } from 'vitest'
import { nearestWater } from '../src/render/nearestWater'

const HEIGHT = 700
const pixel = (fov: number) => (2 * Math.tan((fov * Math.PI) / 360)) / HEIGHT

/** Stands at metres east and north, `up` above the water, and looks at another place. */
function look(from: [number, number, number], at: [number, number, number], fov = 40) {
  const c = new PerspectiveCamera(fov, 16 / 9, 0.1, 1e5)
  c.position.set(from[0], from[2], -from[1])
  c.lookAt(new Vector3(at[0], at[2], -at[1]))
  c.updateMatrixWorld()
  return c
}
/** A river 800 m wide that runs north, its near bank `east` metres away. */
const river = (east: number) => (x: number) => x > east && x < east + 800

describe('the nearest water in the picture', () => {
  it('lies under a camera that hovers low over the river', () => {
    expect(nearestWater(look([300, 0, 3], [300, 1000, 3]), 3, pixel(40), river(0))).toBe(0)
  })

  it('begins at the bank', () => {
    const d = nearestWater(look([0, 0, 20], [1000, 0, 0]), 20, pixel(40), river(500))
    expect(d).toBeGreaterThan(480)
    expect(d).toBeLessThan(560)
  })

  it('is not there when the camera looks the other way', () => {
    expect(nearestWater(look([0, 0, 20], [-1000, 0, 0]), 20, pixel(40), river(500))).toBe(Infinity)
  })

  it('does not count as a line at the horizon', () => {
    // From the ramp at the airport, 45 m above the river that flows 9 km away.
    expect(nearestWater(look([0, 0, 45], [9000, 0, 40]), 45, pixel(40), river(9000))).toBe(Infinity)
    // From the air it is a river again, and so it is through a long lens.
    expect(nearestWater(look([0, 0, 900], [9000, 0, 0]), 900, pixel(40), river(9000))).toBeLessThan(9800)
    expect(nearestWater(look([0, 0, 45], [9000, 0, 0], 4), 45, pixel(4), river(9000))).toBeLessThan(9800)
  })

  it('is found behind a pond too small to be seen', () => {
    const wet = (x: number) => (x > 3000 && x < 3040) || (x > 4200 && x < 6000)
    const d = nearestWater(look([0, 0, 60], [4000, 0, 0]), 60, pixel(40), wet)
    expect(d).toBeGreaterThan(4000)
    expect(d).toBeLessThan(5000)
  })
})
