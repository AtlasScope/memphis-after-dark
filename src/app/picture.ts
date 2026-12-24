/** Between the city and the page: where a point is on the screen, and room for an open panel. */
import { Vector3, type PerspectiveCamera } from 'three'
import { damp } from '../core/math'

/** Drop of the horizon with distance, per square metre: the same figure the shaders bend the ground with. */
const BEND = 6.73e-8
const v = new Vector3()

/** CSS pixels of a point, or null when it is behind the camera. */
export function toPage(camera: PerspectiveCamera, width: number, height: number, p: Vector3): { x: number; y: number } | null {
  const dx = p.x - camera.position.x
  const dz = p.z - camera.position.z
  v.set(p.x, p.y - (dx * dx + dz * dz) * BEND, p.z).applyMatrix4(camera.matrixWorldInverse)
  if (v.z > -0.1) return null
  v.applyMatrix4(camera.projectionMatrix)
  return { x: (v.x * 0.5 + 0.5) * width, y: (0.5 - v.y * 0.5) * height }
}

/**
 * Moves the picture aside when a panel covers part of it, so that what one looks at stays in the middle of what is
 * left. Only the projection shifts; the camera stays where it is.
 */
export class Shift {
  private x = 0
  private y = 0

  constructor(private camera: PerspectiveCamera) {}

  update(cover: { right: number; bottom: number }, width: number, height: number, dt: number, cut: boolean): void {
    const goal = { x: cover.right / 2, y: cover.bottom / 2 }
    const near = Math.abs(goal.x - this.x) + Math.abs(goal.y - this.y) < 0.4
    this.x = cut || near ? goal.x : damp(this.x, goal.x, 7, dt)
    this.y = cut || near ? goal.y : damp(this.y, goal.y, 7, dt)
    if (this.x || this.y) this.camera.setViewOffset(width, height, this.x, this.y, width, height)
    else if (this.camera.view?.enabled) this.camera.clearViewOffset()
  }
}
