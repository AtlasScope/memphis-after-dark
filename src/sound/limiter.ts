/**
 * A look-ahead limiter: it sees a peak coming a few milliseconds early, eases the level down in time and lets it back up
 * slowly, so nothing ever leaves louder than the ceiling. Peaks between samples count too, because a converter plays them.
 */
const TAPS = 12
/** Between its samples a wave can rise to nearly twice their height at the very worst. Below this share of the ceiling it stays within full scale even then and needs no closer look. */
const EASY = 0.6

export class Limiter {
  private readonly look: number
  private readonly delay: Float32Array[]
  private readonly history: Float32Array[]
  private readonly phases: Float32Array[]
  private readonly wanted: Float32Array
  private readonly averaged: Float32Array
  private readonly queue: Int32Array
  private head = 0
  private tail = 0
  private sum: number
  private held = 1
  /** Whether the block before this one held nothing that needs a closer look. */
  private easy = true
  private n = 0
  private readonly release: number

  constructor(
    rate: number,
    private readonly channels = 2,
    private readonly ceiling = 0.87,
    lookSeconds = 0.005,
    releaseSeconds = 0.14,
  ) {
    this.look = Math.max(16, Math.round(lookSeconds * rate))
    const span = this.look + TAPS
    this.delay = Array.from({ length: channels }, () => new Float32Array(span))
    this.history = Array.from({ length: channels }, () => new Float32Array(TAPS * 2))
    this.wanted = new Float32Array(this.look).fill(1)
    this.averaged = new Float32Array(this.look).fill(1)
    this.queue = new Int32Array(this.look + 1)
    this.sum = this.look
    this.release = 1 - Math.exp(-1 / (releaseSeconds * rate))
    // Three points between every pair of samples, by a short windowed sinc each.
    this.phases = [0.25, 0.5, 0.75].map((shift) => {
      const h = new Float32Array(TAPS)
      let total = 0
      for (let i = 0; i < TAPS; i++) {
        const x = i - (TAPS / 2 - 1) - shift
        const w = 0.5 + 0.5 * Math.cos((Math.PI * x) / (TAPS / 2))
        h[i] = (Math.sin(Math.PI * x) / (Math.PI * x)) * w
        total += h[i]!
      }
      return h.map((v) => v / total)
    })
  }

  /** Samples between a sound going in and coming out. */
  get latency(): number {
    return this.look + TAPS / 2 - 1
  }

  /** True for a block that stays so far below the ceiling that not even the wave between its samples can touch it. */
  private quiet(input: readonly Float32Array[]): boolean {
    const far = this.ceiling * EASY
    for (let c = 0; c < this.channels; c++) {
      const x = input[c]
      if (!x) continue
      for (let i = 0; i < x.length; i++) if (!(Math.abs(x[i]!) < far)) return false
    }
    return true
  }

  /** The greatest level at or just after the sample six behind the newest one. */
  private peak(x: Float32Array, at: number): number {
    let p = 0
    let loud = 0
    for (let i = 0; i < TAPS; i++) loud = Math.max(loud, Math.abs(x[at + i]!))
    p = Math.abs(x[at + TAPS / 2 - 1]!)
    if (loud < this.ceiling * EASY) return Math.max(p, loud)
    for (const h of this.phases) {
      let s = 0
      for (let i = 0; i < TAPS; i++) s += h[i]! * x[at + i]!
      p = Math.max(p, Math.abs(s))
    }
    return p
  }

  process(input: readonly Float32Array[], output: readonly Float32Array[]): void {
    const frames = output[0]!.length
    const { look, wanted, averaged, queue } = this
    const span = look + TAPS
    const room = queue.length
    const easy = this.quiet(input)
    // The first samples of a block are judged together with the last ones of the block before.
    const skip = easy && this.easy
    this.easy = easy
    for (let i = 0; i < frames; i++) {
      const n = this.n++
      let p = 0
      const h = n % TAPS
      for (let c = 0; c < this.channels; c++) {
        const v = input[c]?.[i] ?? 0
        const clean = Number.isFinite(v) ? v : 0
        this.delay[c]![n % span] = clean
        // Written twice, so that the last few samples always lie in one piece.
        const past = this.history[c]!
        past[h] = clean
        past[h + TAPS] = clean
        if (!skip) p = Math.max(p, this.peak(past, h + 1 === TAPS ? 0 : h + 1))
      }
      const want = p > this.ceiling ? this.ceiling / p : 1
      // The least gain wanted over the window, kept as a queue of candidates in rising order.
      const slot = n % look
      wanted[slot] = want
      while (this.tail !== this.head && wanted[queue[(this.tail + room - 1) % room]! % look]! >= want) this.tail = (this.tail + room - 1) % room
      queue[this.tail] = n
      this.tail = (this.tail + 1) % room
      if (queue[this.head]! <= n - look) this.head = (this.head + 1) % room
      const least = wanted[queue[this.head]! % look]!
      this.held = least < this.held ? least : Math.min(least, this.held + (1 - this.held) * this.release)
      // Averaging over the same window turns the step into a ramp that arrives exactly with the peak.
      this.sum += this.held - averaged[slot]!
      averaged[slot] = this.held
      const g = Math.min(1, this.sum / look)
      const from = (((n - this.latency) % span) + span) % span
      for (let c = 0; c < this.channels; c++) output[c]![i] = n < this.latency ? 0 : this.delay[c]![from]! * g
    }
    // Long sums in floating point drift; this one is rebuilt now and then.
    if (this.n % 48000 < frames) {
      let s = 0
      for (let i = 0; i < look; i++) s += averaged[i]!
      this.sum = s
    }
  }
}
