/** Speaks changes to people who use a screen reader: politely, one thing at a time, and never a running clock. */
import { h, setText } from './dom'

export class Announcer {
  readonly root = h('div', { class: 'sr', role: 'status', 'aria-live': 'polite', 'aria-atomic': 'true' })
  private waiting = ''
  private timer = 0
  private last = -Infinity

  say(text: string, wait = 1200): void {
    this.waiting = text
    if (this.timer) return
    const due = Math.max(60, this.last + wait - performance.now())
    this.timer = window.setTimeout(() => {
      this.timer = 0
      this.last = performance.now()
      // The same words twice in a row would otherwise stay silent.
      setText(this.root, this.waiting === this.root.textContent ? `${this.waiting}\u00a0` : this.waiting)
    }, due)
  }
}
