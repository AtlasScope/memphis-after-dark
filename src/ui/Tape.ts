/**
 * The tape: one evening from noon to noon. A strip of sky along the top, six tracks of activity under it, and an
 * amber playhead that can be dragged, thrown, stepped and wound.
 */
import { clamp } from '../core/math'
import { CHANNELS, type ChannelId } from '../city/types'
import type { Mark } from '../app/moments'
import { fill, h, setAttr, setText } from './dom'
import { momentText, preciseTime, timeText } from './format'
import type { Host } from './host'
import { COUNT, Samples } from './samples'
import { edgePush, fineness, Flick, hourLabel, hourMarks, momentAt, shareOf, skyStops, tapeDay, type TapeDay } from './tapeModel'

const MINUTE = 60000

export class Tape {
  readonly root: HTMLElement
  /** Called when a hand takes or leaves the tape. */
  onHold: (held: boolean) => void = () => {}
  private strip = h('div', { class: 'tape-sky' })
  private dim = h('canvas', { class: 'tape-tracks', 'aria-hidden': 'true' })
  private bright = h('canvas', { class: 'tape-tracks played', 'aria-hidden': 'true' })
  private hours = h('div', { class: 'tape-hours', 'aria-hidden': 'true' })
  private notches = h('div', { class: 'tape-marks', 'aria-hidden': 'true' })
  private head = h('div', { class: 'tape-head', 'aria-hidden': 'true' })
  private ghost = h('div', { class: 'tape-ghost', 'aria-hidden': 'true' })
  private bubbleTime = h('b')
  private bubbleMore = h('span')
  private bubble = h('div', { class: 'tape-bubble', 'aria-hidden': 'true' }, this.bubbleTime, this.bubbleMore)
  private samples: Samples
  private day: TapeDay = { from: 0, to: 1 }
  private marks: Mark[] = []
  private width = 0
  private height = 0
  private stale = true
  private drawnFor = ''
  private shown = { x: NaN, text: '' }
  /** Where the hand wants the clock to be; null when nobody moves it. */
  private target: number | null = null
  private held = false
  private last = { x: 0, y: 0 }
  private above = 0
  private flick = new Flick()
  private hover: number | null = null
  /** The track under the pointer. */
  private track: ChannelId | null = null

  constructor(private host: Host) {
    this.samples = new Samples(host.session)
    this.root = h(
      'div',
      {
        class: 'tape',
        role: 'slider',
        tabindex: 0,
        'aria-label': 'Time, one evening from noon to noon',
        'aria-valuemin': 0,
        'aria-valuemax': 1440,
        onpointerdown: (e: PointerEvent) => this.down(e),
        onpointermove: (e: PointerEvent) => this.move(e),
        onpointerup: (e: PointerEvent) => this.up(e),
        onpointercancel: (e: PointerEvent) => this.up(e),
        onpointerleave: () => this.point(null),
        onwheel: (e: WheelEvent) => this.wheel(e),
        onkeydown: (e: KeyboardEvent) => this.key(e),
        onfocus: () => this.speak(),
      },
      this.hours,
      this.notches,
      this.strip,
      this.dim,
      this.bright,
      this.ghost,
      this.head,
      this.bubble,
    )
    new ResizeObserver(() => this.measure()).observe(this.root)
    host.session.onChange(() => (this.stale = true))
    host.session.city.onChange(() => (this.stale = true))
  }

  private get clock() {
    return this.host.session.clock
  }

  private measure(): void {
    this.width = this.root.clientWidth
    this.height = this.dim.clientHeight
    this.stale = true
    this.drawnFor = ''
  }

  /** Every frame: moves the clock under a hand, then puts the playhead where the clock is. */
  frame(dt: number, visible: boolean): void {
    this.drive(dt)
    const ms = this.clock.ms
    if (ms < this.day.from || ms >= this.day.to) {
      this.day = tapeDay(ms)
      this.stale = true
      this.drawnFor = ''
    }
    if (!this.width) this.measure()
    const x = shareOf(this.day, ms) * this.width
    // A quarter of a pixel is finer than the eye; in between nothing needs painting.
    if (Math.abs(x - this.shown.x) > 0.24 || Number.isNaN(this.shown.x)) {
      this.shown.x = x
      this.root.style.setProperty('--x', `${x.toFixed(2)}px`)
    }
    if (!visible) return
    if (this.samples.work(this.held ? 1 : 3)) this.stale = true
    if (this.stale) this.draw()
    if (this.held || this.hover !== null) this.label()
  }

  private drive(dt: number): void {
    const { session, calm } = this.host
    if (this.target === null) return
    if (this.held) this.target += edgePush(this.last.x, this.width) * dt
    else this.target += this.flick.step(dt)
    const gap = this.target - this.clock.ms
    // The playhead catches up with the hand within a few frames, so a jump reads as a wind and not as a cut.
    const k = calm ? 1 : 1 - Math.exp(-dt * 26)
    this.clock.ms = Math.abs(gap) < 400 ? this.target : this.clock.ms + gap * k
    if (this.held || this.flick.speed || this.clock.ms !== this.target) return
    this.target = null
    session.held = false
    session.goTo(this.clock.ms)
    this.speak()
  }

  /** Winds to a moment the way a hand would. */
  wind(ms: number): void {
    const near = Math.abs(ms - this.clock.ms) < 36 * 3600000
    if (!near || this.host.calm) {
      this.host.session.goTo(ms)
      return
    }
    this.flick.speed = 0
    this.target = ms
    this.host.session.hold()
  }

  private down(e: PointerEvent): void {
    if (e.button !== 0) return
    const r = this.root.getBoundingClientRect()
    const x = e.clientX - r.left
    this.root.setPointerCapture(e.pointerId)
    this.held = true
    this.above = 0
    this.last = { x, y: e.clientY }
    this.host.session.hold()
    this.root.classList.add('held')
    const headAt = shareOf(this.day, this.clock.ms) * this.width
    this.target = Math.abs(x - headAt) < 12 ? this.clock.ms : this.snapped(x)
    this.flick.begin(e.timeStamp, this.target)
    this.onHold(true)
    this.root.focus({ preventScroll: true })
    e.preventDefault()
  }

  /** The moment under a point, or the mark next to it: marks are worth hitting exactly. */
  private snapped(x: number): number {
    const mark = this.markAt(x)
    return mark ? mark.ms : momentAt(this.day, x / this.width)
  }

  private markAt(x: number): Mark | null {
    let best: Mark | null = null
    let d = 7
    for (const m of this.marks) {
      const k = Math.abs(shareOf(this.day, m.ms) * this.width - x)
      if (k < d) {
        d = k
        best = m
      }
    }
    return best
  }

  private move(e: PointerEvent): void {
    const r = this.root.getBoundingClientRect()
    const x = e.clientX - r.left
    if (!this.held || this.target === null) {
      if (e.pointerType === 'mouse') this.point(x, e.clientY - this.dim.getBoundingClientRect().top)
      return
    }
    this.above = Math.max(0, r.top - e.clientY)
    const scale = ((this.day.to - this.day.from) / this.width) * fineness(this.above)
    this.target += (x - this.last.x) * scale
    this.last = { x, y: e.clientY }
    this.flick.move(e.timeStamp, this.target)
  }

  private up(e: PointerEvent): void {
    if (!this.held) return
    this.held = false
    this.root.classList.remove('held')
    if (this.root.hasPointerCapture(e.pointerId)) this.root.releasePointerCapture(e.pointerId)
    if (fineness(this.above) === 1 && !this.host.calm) this.flick.release(e.timeStamp)
    this.point(null)
    this.onHold(false)
  }

  private wheel(e: WheelEvent): void {
    e.preventDefault()
    const by = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY
    const px = e.deltaMode === 1 ? by * 16 : by
    this.host.session.hold()
    this.target = (this.target ?? this.clock.ms) + (px * (this.day.to - this.day.from)) / this.width / (e.shiftKey ? 12 : 3)
  }

  private key(e: KeyboardEvent): void {
    if (e.ctrlKey || e.metaKey || e.altKey) return
    const fine = e.shiftKey ? MINUTE : 5 * MINUTE
    const by: Record<string, number> = { ArrowRight: fine, ArrowUp: fine, ArrowLeft: -fine, ArrowDown: -fine, PageUp: 60 * MINUTE, PageDown: -60 * MINUTE }
    const from = this.target ?? this.clock.ms
    if (e.key in by) this.host.session.goTo(from + by[e.key]!)
    else if (e.key === 'Home') this.host.session.goTo(this.day.from)
    else if (e.key === 'End') this.host.session.goTo(this.day.to - MINUTE)
    else return
    this.target = null
    this.host.session.held = false
    e.preventDefault()
    e.stopPropagation()
    this.speak()
  }

  /** Keeps the spoken value right without reading out a running clock. */
  speak(): void {
    const ms = this.clock.ms
    setAttr(this.root, 'aria-valuenow', String(Math.round((ms - this.day.from) / MINUTE)))
    setAttr(this.root, 'aria-valuetext', momentText(ms))
  }

  private point(x: number | null, y = -1): void {
    this.track = x === null || y < 0 || y > this.height ? null : (CHANNELS[Math.floor((y / this.height) * CHANNELS.length)] ?? null)
    if (x === this.hover) return
    this.hover = x
    this.root.classList.toggle('pointed', x !== null)
    if (x !== null) this.root.style.setProperty('--g', `${x.toFixed(1)}px`)
  }

  /** The small plate over the hand: exact time, and what is special there. */
  private label(): void {
    const at = this.held || this.hover === null ? shareOf(this.day, this.clock.ms) * this.width : this.hover
    const mark = this.markAt(at)
    const ms = this.held ? this.clock.ms : (mark?.ms ?? momentAt(this.day, at / this.width))
    const fine = this.held && fineness(this.above) < 1
    const text = fine ? preciseTime(ms) : timeText(ms)
    const more = fine ? 'Fine winding' : this.track && !this.held ? this.loudness(this.track, ms) : (mark?.label ?? this.busiest(ms))
    if (this.shown.text !== text + more) {
      this.shown.text = text + more
      setText(this.bubbleTime, text)
      setText(this.bubbleMore, more)
    }
    const half = this.bubble.offsetWidth / 2 + 8
    this.root.style.setProperty('--b', `${clamp(at, half, Math.max(half, this.width - half)).toFixed(1)}px`)
  }

  /** "Runway, at its busiest": the six tracks have no lettering of their own. */
  private loudness(id: ChannelId, ms: number): string {
    const v = this.samples.get(this.day)[id]?.[clamp(Math.round(shareOf(this.day, ms) * (COUNT - 1)), 0, COUNT - 1)] ?? 0
    const name = this.host.session.city.channels.get(id)?.name ?? id
    return `${name}, ${v < 0.12 ? 'quiet' : v < 0.45 ? 'steady' : v < 0.8 ? 'busy' : 'at its busiest'}`
  }

  /** Which system owns this hour. */
  private busiest(ms: number): string {
    const all = this.samples.get(this.day)
    const i = clamp(Math.round(shareOf(this.day, ms) * (COUNT - 1)), 0, COUNT - 1)
    let best: ChannelId | null = null
    let v = 0.3
    for (const id of CHANNELS) {
      const k = all[id]?.[i] ?? 0
      if (k > v && this.host.session.city.visible(id)) {
        v = k
        best = id
      }
    }
    return best ? `${this.host.session.city.channels.get(best)?.name ?? best} is busiest` : 'A quiet hour'
  }

  private draw(): void {
    this.stale = false
    const { city } = this.host.session
    const w = this.width
    const hgt = this.height
    if (!w || !hgt) return
    const dayKey = `${this.day.from}|${w}|${this.host.session.scenario.id}`
    if (dayKey !== this.drawnFor) {
      this.drawnFor = dayKey
      this.dress()
    }
    const all = this.samples.get(this.day)
    const dpr = Math.min(3, window.devicePixelRatio || 1)
    const pw = Math.round(w * dpr)
    const ph = Math.round(hgt * dpr)
    for (const canvas of [this.dim, this.bright])
      if (canvas.width !== pw || canvas.height !== ph) {
        canvas.width = pw
        canvas.height = ph
      }
    const a = this.dim.getContext('2d')
    const b = this.bright.getContext('2d')
    if (!a || !b) return
    a.clearRect(0, 0, pw, ph)
    b.clearRect(0, 0, pw, ph)
    const row = ph / CHANNELS.length
    // Whole device pixels keep the bars sharp at any density.
    const pitch = Math.max(2, Math.round(2.5 * dpr))
    const bar = Math.max(1, Math.round(1.5 * dpr))
    CHANNELS.forEach((id, i) => {
      const line = all[id]
      const color = city.channels.get(id)?.color ?? '#c4bdae'
      const quiet = city.solo ? city.solo !== id : city.muted.has(id)
      const mid = Math.round(row * (i + 0.5))
      const tall = row / 2 - Math.max(0.5, dpr * 0.5)
      a.fillStyle = color
      b.fillStyle = color
      a.globalAlpha = quiet ? 0.12 : 0.42
      b.globalAlpha = quiet ? 0.2 : 1
      if (!line) {
        a.globalAlpha = 0.16
        a.fillRect(0, mid, pw, Math.max(1, Math.round(dpr / 2)))
        return
      }
      for (let x = 0; x < pw; x += pitch) {
        const s = ((x + bar / 2) / pw) * (COUNT - 1)
        const j = Math.min(COUNT - 2, Math.floor(s))
        const v = clamp(line[j]! + (line[j + 1]! - line[j]!) * (s - j))
        const half = Math.max(Math.round(dpr / 2), Math.round(v * tall))
        a.fillRect(x, mid - half, bar, half * 2)
        b.fillRect(x, mid - half, bar, half * 2)
      }
    })
  }

  /** What only changes with the date: sky, hours and marks. */
  private dress(): void {
    const stops = skyStops(this.day, 73)
    this.strip.style.backgroundImage = `linear-gradient(90deg, ${stops.map((c) => `rgb(${c.map(Math.round).join(' ')})`).join(', ')})`
    const every = this.width < 560 ? 6 : 3
    fill(
      this.hours,
      ...hourMarks(this.day)
        .filter((m, i, list) => m.hour % every === 0 && (i === 0 || i === list.length - 1 || list[i - 1]!.hour !== m.hour))
        .map((m) => {
          const at = shareOf(this.day, m.ms)
          return h('span', { style: `left:${(at * 100).toFixed(3)}%`, class: at <= 0.001 ? 'first' : at >= 0.999 ? 'last' : m.hour === 0 ? 'mid' : '' }, hourLabel(m.hour))
        }),
    )
    this.marks = this.host.session.marks(this.day.from)
    fill(this.notches, ...this.marks.map((m) => h('i', { class: m.kind, style: `left:${(shareOf(this.day, m.ms) * 100).toFixed(3)}%` })))
  }
}
