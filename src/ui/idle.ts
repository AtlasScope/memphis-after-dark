/** Lets the interface step back when nobody touches it, and brings it back at the first movement. */
export class Idle {
  awake = true
  /** When the interface last came back, on the clock of `performance.now`. */
  woke = -Infinity
  /** Reasons to stay: an open sheet, a hand on the tape, a long note. */
  private holds = new Set<string>()
  private timer = 0
  /** It stays at least until then. */
  private until = -Infinity
  private last = { x: NaN, y: NaN }

  constructor(
    private ui: HTMLElement,
    private onChange: (awake: boolean) => void,
    /** Milliseconds without input before it leaves. */
    public after = 4200,
  ) {
    const wake = () => this.wake()
    window.addEventListener('pointerdown', wake, { capture: true, passive: true })
    window.addEventListener('wheel', wake, { capture: true, passive: true })
    window.addEventListener('keydown', wake, { capture: true })
    window.addEventListener('focusin', wake)
    window.addEventListener(
      'pointermove',
      (e) => {
        // Browsers send moves without movement when the page scrolls or changes under the pointer.
        if (Math.abs(e.clientX - this.last.x) + Math.abs(e.clientY - this.last.y) < 3) return
        this.last = { x: e.clientX, y: e.clientY }
        this.wake()
      },
      { passive: true },
    )
    this.wake()
  }

  hold(reason: string, on: boolean): void {
    if (on) this.holds.add(reason)
    else this.holds.delete(reason)
    this.wake()
  }

  /** Keeps it for a while, and never for less than was promised before: a mouse that stirs must not cut an offer short. */
  wake(ms = this.after): void {
    const now = performance.now()
    this.until = Math.max(this.until, now + ms)
    window.clearTimeout(this.timer)
    this.timer = window.setTimeout(() => this.sleep(), this.until - now)
    if (this.awake) return
    this.awake = true
    this.woke = performance.now()
    this.onChange(true)
  }

  private sleep(): void {
    // Someone working from the keyboard must not lose sight of the control they are on.
    const focused = this.ui.querySelector(':focus-visible')
    if (this.holds.size || focused) {
      this.wake()
      return
    }
    this.awake = false
    const inside = document.activeElement
    if (inside instanceof HTMLElement && this.ui.contains(inside)) inside.blur()
    this.onChange(false)
  }
}
