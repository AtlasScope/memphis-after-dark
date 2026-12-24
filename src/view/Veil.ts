/** Takes the picture through dark and back, for arrivals without a journey. */
import { clamp, smoothstep } from '../core/math'

/** Real seconds to dark and back to light. */
const CLOSE = 0.22
const OPEN = 0.4

export class Veil {
  private level = 1
  private goal = 1

  /** `fade` is the picture's brightness, 0 dark to 1 full. It may not be there yet. */
  constructor(private fade: () => { value: number } | undefined) {}

  get dark(): boolean {
    return this.level === 0
  }

  close(): void {
    this.goal = 0
  }

  open(): void {
    this.goal = 1
  }

  /** Light at once. */
  clear(): void {
    this.level = this.goal = 1
    this.write()
  }

  step(dt: number): void {
    if (this.level === this.goal) return
    this.level = clamp(this.level + (this.goal ? dt / OPEN : -dt / CLOSE))
    this.write()
  }

  private write(): void {
    const u = this.fade()
    if (u) u.value = smoothstep(0, 1, this.level)
  }
}
