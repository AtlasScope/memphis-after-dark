/**
 * A closed line through timed keys, softened so that neither speed nor acceleration ever jumps.
 *
 * Between keys a value moves evenly. Around each key the change of pace is spread over `soft` seconds before and
 * after, like a heavy camera head that cannot turn on the spot. Because the result is a moving average it never
 * overshoots: it cuts the corner at a key instead of swinging past it, so keys are places to pass near, not through.
 */

/** The moving average's weight integrated twice: 0 before a key, 1:1 after it, smooth to the fourth derivative. */
export function ease(u: number): number {
  if (u <= -1) return 0
  if (u >= 1) return u
  const q = u * u
  return u / 2 + 35 / 256 + (35 / 32) * q * (1 / 2 - q * (1 / 4 - q * (1 / 10 - q / 56)))
}

export class Track {
  private times: number[] = []
  private values: number[][] = []
  private slopes: number[][] = []
  readonly size: number

  /**
   * Keys are [seconds, ...values], in order. The line returns to the first key after `period`, moved on by `lap`:
   * a bearing that has gone once round to the left comes back 360 degrees lower.
   */
  constructor(
    keys: readonly (readonly number[])[],
    readonly period: number,
    readonly soft: number,
    lap: readonly number[] = [],
  ) {
    this.size = keys[0]!.length - 1
    // Enough copies before and after that the average always finds its neighbours.
    const laps = Math.ceil(soft / period) + 1
    for (let i = -laps; i <= laps; i++) {
      for (const [t, ...v] of keys) {
        this.times.push(t! + i * period)
        this.values.push(v.map((x, k) => x + i * (lap[k] ?? 0)))
      }
    }
    for (let i = 0; i + 1 < this.times.length; i++) {
      const dt = this.times[i + 1]! - this.times[i]!
      if (!(dt > 0)) throw new Error(`film keys out of order near ${this.times[i]} s`)
      this.slopes.push(this.values[i]!.map((v, k) => (this.values[i + 1]![k]! - v) / dt))
    }
  }

  /** Writes the values at a time into `out`. Any time will do: the line repeats, without counting laps. */
  at(time: number, out: number[] = []): number[] {
    const { times, values, slopes, soft, period } = this
    const t = time - Math.floor(time / period) * period
    let i = 0
    while (times[i + 1]! <= t - soft) i++
    for (let k = 0; k < this.size; k++) out[k] = values[i]![k]! + slopes[i]![k]! * (t - times[i]!)
    for (let j = i + 1; times[j]! < t + soft; j++) {
      const w = soft * ease((t - times[j]!) / soft)
      for (let k = 0; k < this.size; k++) out[k]! += (slopes[j]![k]! - slopes[j - 1]![k]!) * w
    }
    return out
  }
}
