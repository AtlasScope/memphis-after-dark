/** What a camera can see, told by the four sides of its picture: enough to leave out what stands behind it or beside the picture. */
import { Frustum, Matrix4, type Camera } from 'three'

const frustum = new Frustum()
const matrix = new Matrix4()

export class View {
  /** Four planes, three numbers for the normal and one for the distance. Near and far are left out: they depend on how depth is counted. */
  private sides = new Float64Array(16)

  constructor(camera?: Camera) {
    if (camera) this.from(camera)
  }

  /** Its matrices have to be up to date. */
  from(camera: Camera): this {
    frustum.setFromProjectionMatrix(matrix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse))
    for (let i = 0; i < 4; i++) {
      const { normal, constant } = frustum.planes[i]!
      this.sides.set([normal.x, normal.y, normal.z, constant], i * 4)
    }
    return this
  }

  /** Whether any of a box may be in sight, given by its middle and half its size. */
  box(x: number, y: number, z: number, hx: number, hy: number, hz: number): boolean {
    const s = this.sides
    for (let i = 0; i < 16; i += 4) {
      const out = s[i]! * x + s[i + 1]! * y + s[i + 2]! * z + s[i + 3]!
      if (out < -(Math.abs(s[i]!) * hx + Math.abs(s[i + 1]!) * hy + Math.abs(s[i + 2]!) * hz)) return false
    }
    return true
  }

  /** Whether any of a ball may be in sight. */
  ball(x: number, y: number, z: number, r: number): boolean {
    const s = this.sides
    for (let i = 0; i < 16; i += 4) if (s[i]! * x + s[i + 1]! * y + s[i + 2]! * z + s[i + 3]! < -r) return false
    return true
  }
}
