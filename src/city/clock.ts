/** Scene time. Runs forwards or backwards at any speed; everything in the city follows `ms`. */
export class Clock {
  /** Scene seconds per real second; negative runs the city backwards. */
  rate = 1
  playing = true
  private changed: (() => void)[] = []

  constructor(public ms: number) {}

  /** Advances by real seconds and returns the new time. */
  tick(dt: number): number {
    if (this.playing) this.ms += dt * this.rate * 1000
    return this.ms
  }

  /** Jumps to a moment. */
  seek(ms: number): void {
    this.ms = ms
    this.tell()
  }

  run(rate: number): void {
    this.rate = rate
    this.playing = rate !== 0
    this.tell()
  }

  pause(): void {
    this.playing = false
    this.tell()
  }

  play(): void {
    this.playing = true
    this.tell()
  }

  /** Called on jumps and changes of speed, not on every tick. */
  onChange(f: () => void): () => void {
    this.changed.push(f)
    return () => {
      this.changed = this.changed.filter((g) => g !== f)
    }
  }

  private tell(): void {
    for (const f of this.changed) f()
  }
}
