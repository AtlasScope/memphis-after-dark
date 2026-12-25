/** The name of what the mouse rests on, beside the pointer: it says that things here can be asked about. */
import type { Touchpoint } from '../view/types'
import { h, setText } from './dom'
import { curly } from './format'
import type { Host } from './host'

export class Hover {
  readonly root = h('div', { class: 'hover tag', 'aria-hidden': 'true', hidden: true })
  /** Milliseconds the last looks at the city took. */
  private cost = 0
  private last = -Infinity
  private x = 0
  private y = 0
  private size = { w: 0, h: 0 }
  private seen: { east: number; north: number; up: number; yaw: number; pitch: number; distance: number } | null = null

  constructor(private host: Host) {
    host.canvas.addEventListener(
      'pointermove',
      (e) => {
        this.x = e.clientX
        this.y = e.clientY
        if (!this.root.hidden) this.place()
      },
      { passive: true },
    )
  }

  /** The rig reports where the mouse is, or null once it has left or pressed. */
  move(t: Touchpoint | null): void {
    if (!t || t.pointerType !== 'mouse') {
      this.clear()
      return
    }
    const now = performance.now()
    // On a slow machine asking the whole city takes time: it gets a small share of it, never more.
    if (now - this.last < this.cost * 15) return
    const hit = this.host.pick(t.ray, false)
    this.last = performance.now()
    this.cost += (this.last - now - this.cost) * 0.3
    if (!hit) {
      this.clear()
      return
    }
    const { rig, city } = this.host.session
    this.seen = { ...rig.pose, distance: hit.distance }
    const title = curly(hit.title)
    if (this.root.hidden || this.root.textContent !== title) {
      setText(this.root, title)
      this.root.style.setProperty('--c', (hit.channel && city.channels.get(hit.channel)?.color) || '#cdaa66')
      this.root.hidden = false
      this.size = { w: this.root.offsetWidth, h: this.root.offsetHeight }
      this.host.canvas.style.cursor = 'pointer'
    }
    this.place()
  }

  clear(): void {
    if (this.root.hidden) return
    this.root.hidden = true
    this.host.canvas.style.cursor = ''
  }

  /** A name must not stay behind when the picture moves on under a resting mouse. */
  refresh(): void {
    const { seen } = this
    if (this.root.hidden || !seen) return
    const { pose } = this.host.session.rig
    const moved = Math.hypot(pose.east - seen.east, pose.north - seen.north, pose.up - seen.up) / Math.max(10, seen.distance)
    if (moved + Math.abs(pose.yaw - seen.yaw) + Math.abs(pose.pitch - seen.pitch) > 0.03) this.clear()
  }

  private place(): void {
    const left = this.x + 16 + this.size.w + 8 > window.innerWidth
    const x = left ? this.x - 12 - this.size.w : this.x + 16
    const y = Math.min(this.y + 18, window.innerHeight - this.size.h - 8)
    this.root.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px)`
  }
}
