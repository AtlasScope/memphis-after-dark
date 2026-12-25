/** Single events tied to scene time: every slot is visited once, a moment before it comes up. */
import type { Here } from '../listener'

export class Slots {
  private last: number | null = null

  constructor(
    /** Milliseconds of scene time. */
    private readonly length: number,
    /** Seconds in advance. */
    private readonly ahead = 0.15,
  ) {}

  /** Calls `visit` with the number of each new slot and the audio time at which it starts. */
  due(h: Here, visit: (slot: number, at: number) => void): void {
    if (!h.events) {
      this.last = null
      return
    }
    const first = Math.floor(h.ms / this.length)
    const until = Math.floor((h.ms + this.ahead * 1000 * h.rate) / this.length)
    // After a jump in time the past stays silent.
    if (this.last === null || this.last > until + 1 || this.last < first - 1) this.last = first
    while (this.last < until) {
      const slot = ++this.last
      visit(slot, h.now + Math.max(0, (slot * this.length - h.ms) / 1000 / h.rate))
    }
  }
}
