/**
 * Keeps the picture moving. Watches the time between frames and trades resolution for speed in small steps: down
 * quickly when frames come late, up again cautiously, waiting longer after every attempt that did not hold.
 */
import { clamp } from '../core/math'

export interface GovernorOptions {
  /** Milliseconds a frame may take before the picture gives way. */
  budget?: number
  /** Lowest resolution, as a share of full. */
  floor?: number
  /** Frames in one measurement. */
  window?: number
}

const STEP = 0.05
const snap = (s: number) => Math.round(s / STEP) * STEP

export class Governor {
  /** Share of full resolution in each direction. */
  scale = 1
  /** Median of the last full window, milliseconds. */
  median = 0
  private times: number[] = []
  private good = 0
  private poor = 0
  private patience = 4
  private probing = 0
  /** Where the picture stood before it began to give way, to tell a slow device from a slow screen. */
  private before = { scale: 1, median: 0 }
  private budget: number
  private readonly floor: number
  private readonly window: number

  /**
   * @param apply called with the new scale
   * @param struggling called whenever the lowest resolution has been far too slow for a while
   */
  constructor(
    private apply: (scale: number) => void,
    private struggling: () => void = () => {},
    o: GovernorOptions = {},
  ) {
    this.budget = o.budget ?? 20
    this.floor = o.floor ?? 0.5
    this.window = o.window ?? 40
  }

  /** Forget the current measurement, after a pause or a jump that says nothing about speed. */
  reset(): void {
    this.times.length = 0
  }

  frame(ms: number): void {
    this.times.push(ms)
    if (this.times.length < this.window) return
    const sorted = this.times.slice().sort((a, b) => a - b)
    this.times.length = 0
    this.median = sorted[sorted.length >> 1]!
    if (this.median > this.budget) this.late()
    else this.early()
  }

  private late(): void {
    this.good = 0
    if (this.probing) {
      // The last step up did not hold: go back and wait twice as long before trying again.
      this.patience = Math.min(64, this.patience * 2)
      const back = this.probing
      this.probing = 0
      this.set(back)
      return
    }
    if (!this.before.median) this.before = { scale: this.scale, median: this.median }
    else if (this.scale <= this.before.scale * 0.72 && this.median > this.before.median * 0.96 && Math.abs(this.median - 1000 / 30) < 1.5) {
      // Fewer pixels changed nothing and frames come at exactly 30 a second: a phone saving power, not a slow one.
      this.budget = 38
      this.set(this.before.scale)
      this.before = { scale: 1, median: 0 }
      return
    }
    // Cost follows the number of pixels, so the side length follows its square root.
    this.set(clamp(this.scale * clamp(Math.sqrt(this.budget / this.median), 0.7, 0.95), this.floor, 1))
    if (this.scale > this.floor + 1e-6 || this.median < this.budget * 2) this.poor = 0
    else if (++this.poor === 5) {
      this.poor = 0
      this.struggling()
    }
  }

  private early(): void {
    this.poor = 0
    this.probing = 0
    this.before.median = 0
    if (this.scale >= 1 || ++this.good < this.patience) return
    this.good = 0
    this.probing = this.scale
    this.set(Math.min(1, this.scale + 0.1))
  }

  private set(scale: number): void {
    const s = snap(scale)
    if (Math.abs(s - this.scale) < 1e-6) return
    this.scale = s
    this.apply(s)
  }
}
