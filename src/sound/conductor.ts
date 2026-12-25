/**
 * Decides which bar comes next and when. At normal speed the bars belong to the clock of the city; paused, sped up or
 * scrubbed, the band simply plays on in real time and rejoins the city's own bars once the clock runs normally again.
 */
import { barAfter, barAt, barOnward, type Bar } from './tempo'

export interface Cue {
  bar: Bar
  /** Audio time of the downbeat and length, seconds. */
  at: number
  length: number
  /** True when the bar is where the city's clock says it should be. */
  tied: boolean
}

/** Drift that is only the jitter of two clocks, seconds. */
const JITTER = 0.06

export class Conductor {
  private last: Cue | null = null
  private before: Cue | null = null

  /** Forgets where it was, so that the next bar comes straight from the clock. */
  reset(): void {
    this.last = this.before = null
  }

  /** Takes back the bar handed out last, so that it is handed out again. */
  undo(): void {
    if (this.before) this.last = this.before
    this.before = null
  }

  /** Hands out the next bar if its downbeat falls before `horizon`; call until it returns null. `ms` is scene time at audio time `now`. */
  next(now: number, horizon: number, ms: number, tied: boolean): Cue | null {
    // Nobody looked for a while: the bars in between are gone. A band that follows the clock looks at it again; one that
    // plays for itself goes on with the next bar of its song.
    if (tied && this.last && this.last.at + this.last.length < now - 1) this.last = null
    const { last } = this
    let cue: Cue
    if (!last) {
      const bar = barAt(ms)
      cue = { bar, at: tied ? now + (bar.start - ms) / 1000 : now + 0.08, length: bar.length / 1000, tied }
    } else {
      const end = last.at + last.length
      if (end > horizon) return null
      cue = tied ? this.onTheClock(last, end, now, ms) : this.onward(last, Math.max(end, now), ms)
    }
    this.before = this.last
    this.last = cue
    return cue
  }

  private onward(last: Cue, at: number, ms: number): Cue {
    const bar = barOnward(last.bar, ms)
    return { bar, at, length: bar.length / 1000, tied: false }
  }

  private onTheClock(last: Cue, end: number, now: number, ms: number): Cue {
    const when = (b: Bar): number => now + (b.start - ms) / 1000
    // The downbeat of the city's bars that lies nearest to where our own bar ends.
    let bar = barAt(ms + (end - now) * 1000)
    if (end - when(bar) > bar.length / 2000) bar = barAfter(bar)
    if (last.tied && bar.id === last.bar.id) bar = barAfter(bar)
    let error = when(bar) - end
    // Too early to be reached without cutting a bar short: let the last one ring and come in on the next.
    if (error < -0.7) {
      bar = barAfter(bar)
      error = when(bar) - end
    }
    const length = bar.length / 1000
    if (error > 0.7) return { bar, at: end + error, length, tied: true }
    const ease = Math.abs(error) < JITTER ? 0 : Math.max(-0.05, Math.min(0.05, error * 0.5))
    return { bar, at: end + ease, length, tied: true }
  }
}
