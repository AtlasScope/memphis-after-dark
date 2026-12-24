/** One slider for faders, the river gauge, wind and power: pointer, touch and keyboard, with a spoken value. */
import { clamp } from '../core/math'
import { h, setAttr } from './dom'

export interface SliderOptions {
  label: string
  min: number
  max: number
  /** Arrow keys move by this much, Page Up and Page Down by `page`. */
  step: number
  page: number
  value: number
  vertical?: boolean
  class?: string
  /** The value as it is read out. */
  text: (v: number) => string
  /** Pulls the value to a detent; applied to pointer moves only. */
  snap?: (v: number) => number
  onInput: (v: number) => void
  /** Double click and Delete go back here. */
  reset?: () => void
}

export class Slider {
  readonly root: HTMLElement
  value: number
  /** True while a hand is on it. */
  held = false
  private grab = 0

  constructor(private o: SliderOptions) {
    this.value = o.value
    this.root = h('div', {
      class: `slider ${o.vertical ? 'vertical' : 'horizontal'} ${o.class ?? ''}`,
      role: 'slider',
      tabindex: 0,
      'aria-label': o.label,
      'aria-orientation': o.vertical ? 'vertical' : 'horizontal',
      'aria-valuemin': o.min,
      'aria-valuemax': o.max,
      onpointerdown: (e: PointerEvent) => this.down(e),
      onpointermove: (e: PointerEvent) => this.move(e),
      onpointerup: (e: PointerEvent) => this.up(e),
      onpointercancel: (e: PointerEvent) => this.up(e),
      onkeydown: (e: KeyboardEvent) => this.key(e),
      ondblclick: () => o.reset?.(),
    })
    this.show(o.value)
  }

  /** Shows a value that was changed elsewhere. */
  show(v: number): void {
    const { min, max, text } = this.o
    this.value = clamp(v, min, max)
    const share = ((this.value - min) / (max - min)).toFixed(4)
    if (this.root.style.getPropertyValue('--v') !== share) this.root.style.setProperty('--v', share)
    setAttr(this.root, 'aria-valuenow', String(Number(this.value.toFixed(2))))
    setAttr(this.root, 'aria-valuetext', text(this.value))
  }

  label(text: string): void {
    setAttr(this.root, 'aria-label', text)
  }

  private input(v: number): void {
    const { min, max } = this.o
    const next = clamp(v, min, max)
    if (next === this.value) return
    this.show(next)
    this.o.onInput(next)
  }

  /** Value under the pointer, 0..1 along the slider. */
  private share(e: PointerEvent): number {
    const r = this.root.getBoundingClientRect()
    return this.o.vertical ? (r.bottom - e.clientY) / r.height : (e.clientX - r.left) / r.width
  }

  private toValue(share: number): number {
    const { min, max } = this.o
    const v = min + share * (max - min)
    return this.o.snap ? this.o.snap(v) : v
  }

  private down(e: PointerEvent): void {
    if (e.button !== 0) return
    this.held = true
    this.root.setPointerCapture(e.pointerId)
    this.root.classList.add('held')
    const at = this.share(e)
    const now = (this.value - this.o.min) / (this.o.max - this.o.min)
    // A press on the cap keeps its offset, so the value does not jump; a press elsewhere goes there.
    const r = this.root.getBoundingClientRect()
    const near = 16 / (this.o.vertical ? r.height : r.width)
    this.grab = Math.abs(at - now) < near ? now - at : 0
    if (!this.grab) this.input(this.toValue(at))
    this.root.focus({ preventScroll: true })
    e.preventDefault()
  }

  private move(e: PointerEvent): void {
    if (this.held) this.input(this.toValue(this.share(e) + this.grab))
  }

  private up(e: PointerEvent): void {
    if (!this.held) return
    this.held = false
    this.root.classList.remove('held')
    if (this.root.hasPointerCapture(e.pointerId)) this.root.releasePointerCapture(e.pointerId)
  }

  private key(e: KeyboardEvent): void {
    const { min, max, step, page } = this.o
    const by: Record<string, number> = { ArrowUp: step, ArrowRight: step, ArrowDown: -step, ArrowLeft: -step, PageUp: page, PageDown: -page }
    if (e.ctrlKey || e.metaKey || e.altKey) return
    if (e.key in by) {
      const fine = e.shiftKey ? 0.2 : 1
      this.input(Number((this.value + by[e.key]! * fine).toFixed(4)))
    } else if (e.key === 'Home') this.input(min)
    else if (e.key === 'End') this.input(max)
    else if ((e.key === 'Delete' || e.key === 'Backspace') && this.o.reset) this.o.reset()
    else return
    e.preventDefault()
    e.stopPropagation()
  }
}
