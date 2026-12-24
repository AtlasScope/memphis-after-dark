/** The date and the hour: any day since 2 January 1885, with the river as it was measured that morning. */
import { clamp } from '../core/math'
import { fromLocal, localParts } from '../core/time'
import { RIVER_MARKS, goldenHour } from '../city/scenarios'
import { recordedStage } from '../city/stage'
import { FIRST_MOMENT, LAST_MOMENT } from '../app/share'
import { fill, h, setAttr, setText } from './dom'
import type { Panel } from './Dock'
import { feet, figure, longDate, monthName, plainDate, speedLong, speedShort, SPEEDS, timeText } from './format'
import type { Host } from './host'
import { icon } from './icons'
import { sign } from './Desk'
import { radios, timetable } from './controls'
import { eveningOf } from './tapeModel'

const LOW = -13
const HIGH = 50
const FIRST_YEAR = 1885
const two = (n: number) => String(n).padStart(2, '0')
/** The hour of the reading: 8 am standard time. */
const eight = (year: number, day: number) => Date.UTC(year, 0, day, 14)

/** Lowest and highest reading of each year, null where the record has none. */
interface Year {
  low: number
  high: number
}

export class Time implements Panel {
  readonly id = 'time'
  readonly title = 'Date and time'
  readonly root: HTMLElement
  private date: HTMLInputElement
  private clockIn: HTMLInputElement
  private evening = h('p', { class: 'time-date' })
  private level = h('p', { class: 'time-level' })
  private centuryBox: HTMLElement
  private century = h('canvas', { 'aria-hidden': 'true' })
  private centuryHead = h('i', { class: 'chart-head', 'aria-hidden': 'true' })
  private yearBox: HTMLElement
  private yearChart = h('canvas', { 'aria-hidden': 'true' })
  private yearHead = h('i', { class: 'chart-head', 'aria-hidden': 'true' })
  private yearName = h('b')
  private marks = h('div')
  private speed
  private years: Year[] | null = null
  private lastYear = FIRST_YEAR
  private drawn = ''
  private listed = ''

  constructor(private host: Host) {
    const { session } = host
    const first = localParts(FIRST_MOMENT)
    const last = localParts(LAST_MOMENT)
    this.date = h('input', {
      type: 'date',
      min: `${first.year}-${two(first.month)}-${two(first.day)}`,
      max: `${last.year}-${two(last.month)}-${two(last.day)}`,
      'aria-label': 'Date',
      onchange: () => this.typed(),
    })
    this.clockIn = h('input', { type: 'time', 'aria-label': 'Time', onchange: () => this.typed() })
    this.centuryBox = this.chart(
      'Year',
      this.century,
      this.centuryHead,
      (share) => this.toYear(this.yearAt(share)),
      (by) => this.toYear(localParts(eveningOf(session.clock.ms)).year + by),
      10,
    )
    this.yearBox = this.chart(
      'Day of the year',
      this.yearChart,
      this.yearHead,
      (share) => this.toDay(share),
      (by) => this.shiftDays(by),
      30,
    )
    this.speed = radios(
      'Speed',
      SPEEDS.map((s) => [String(s), speedShort(s), speedLong(s)] as const),
      (v) => session.clock.run(Number(v)),
    )
    const days = RIVER_MARKS.filter((m) => m.date).toSorted((a, b) => b.ft - a.ft)
    this.root = h(
      'div',
      { class: 'time' },
      this.evening,
      h(
        'div',
        { class: 'time-set' },
        h('button', { class: 'key icon-key', 'aria-label': 'Day before', onclick: () => this.shiftDays(-1) }, icon('back')),
        this.date,
        h('button', { class: 'key icon-key', 'aria-label': 'Day after', onclick: () => this.shiftDays(1) }, icon('forth')),
        this.clockIn,
      ),
      h('section', {}, h('h3', {}, 'Speed'), this.speed.root),
      h('section', {}, h('h3', {}, 'This evening'), this.marks),
      h(
        'section',
        { class: 'time-river' },
        h('h3', {}, 'The river, day by day'),
        this.level,
        this.centuryBox,
        h(
          'div',
          { class: 'chart-legend', 'aria-hidden': 'true' },
          h('span', {}, String(FIRST_YEAR)),
          h('span', {}, 'lowest and highest of each year'),
          h('span', { class: 'end' }),
        ),
        this.yearBox,
        h('div', { class: 'chart-legend', 'aria-hidden': 'true' }, h('span', {}, 'Jan'), this.yearName, h('span', {}, 'Dec')),
      ),
      h(
        'section',
        {},
        h('h3', {}, 'Days the river remembers'),
        timetable(
          days.map((m) => {
            const [y, mo, d] = m.date!
            return { when: feet(m.ft, 2), label: `${monthName(mo)} ${d}, ${y}`, note: m.label, run: () => session.goTo(goldenHour(fromLocal(y, mo, d, 12))) }
          }),
          false,
        ),
        h('p', { class: 'quiet' }, 'The river stands where it was measured that morning. The city around it is today\u2019s.'),
      ),
    )
    new ResizeObserver(() => {
      this.drawn = ''
      if (this.root.isConnected) this.refresh()
    }).observe(this.centuryBox)
  }

  /** A strip that is pressed, dragged or stepped like the tape. */
  private chart(label: string, canvas: HTMLCanvasElement, head: HTMLElement, at: (share: number) => void, step: (by: number) => void, page: number): HTMLElement {
    let held = false
    const go = (e: PointerEvent) => {
      const r = box.getBoundingClientRect()
      at(clamp((e.clientX - r.left) / r.width))
    }
    const box = h(
      'div',
      {
        class: 'chart',
        role: 'slider',
        tabindex: 0,
        'aria-label': label,
        onpointerdown: (e: PointerEvent) => {
          held = true
          box.setPointerCapture(e.pointerId)
          go(e)
        },
        onpointermove: (e: PointerEvent) => held && go(e),
        onpointerup: () => (held = false),
        onpointercancel: () => (held = false),
        onkeydown: (e: KeyboardEvent) => {
          const by: Record<string, number> = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -page, PageUp: page }
          if (!(e.key in by) || e.ctrlKey || e.metaKey || e.altKey) return
          step(by[e.key]!)
          e.preventDefault()
          e.stopPropagation()
        },
      },
      canvas,
      head,
    )
    return box
  }

  /** The visitor's hour of the evening, kept when the day changes. */
  private at(year: number, month: number, day: number): number {
    const p = localParts(this.host.session.clock.ms)
    // After midnight the evening still belongs to the day before.
    return fromLocal(year, month, day + (p.hour < 12 ? 1 : 0), p.hour, p.minute, p.second)
  }

  private go(ms: number): void {
    this.host.session.goTo(clamp(ms, FIRST_MOMENT, LAST_MOMENT))
    this.refresh()
  }

  private typed(): void {
    const d = /^(\d{4})-(\d\d)-(\d\d)$/u.exec(this.date.value)
    const t = /^(\d\d):(\d\d)/u.exec(this.clockIn.value)
    if (!d) return
    this.go(fromLocal(Number(d[1]), Number(d[2]), Number(d[3]), t ? Number(t[1]) : 18, t ? Number(t[2]) : 0))
  }

  private shiftDays(by: number): void {
    const p = localParts(eveningOf(this.host.session.clock.ms))
    this.go(this.at(p.year, p.month, p.day + by))
  }

  private yearAt(share: number): number {
    return Math.min(this.lastYear, FIRST_YEAR + Math.floor(share * (this.lastYear - FIRST_YEAR + 1)))
  }

  private toYear(year: number): void {
    const p = localParts(eveningOf(this.host.session.clock.ms))
    this.go(this.at(clamp(year, FIRST_YEAR, this.lastYear), p.month, Math.min(p.day, p.month === 2 ? 28 : p.day)))
  }

  private toDay(share: number): void {
    const { year } = localParts(eveningOf(this.host.session.clock.ms))
    const d = localParts(fromLocal(year, 1, 1 + Math.min(364, Math.floor(share * 365)), 12))
    this.go(this.at(d.year, d.month, d.day))
  }

  enter(): void {
    this.lastYear = localParts(this.host.session.now).year
    this.drawn = ''
    this.refresh()
  }

  refresh(): void {
    const { session } = this.host
    const ms = session.clock.ms
    const p = localParts(ms)
    const evening = localParts(eveningOf(ms))
    const date = `${p.year}-${two(p.month)}-${two(p.day)}`
    const active = document.activeElement
    if (active !== this.date && this.date.value !== date) this.date.value = date
    if (active !== this.clockIn && this.clockIn.value !== `${two(p.hour)}:${two(p.minute)}`) this.clockIn.value = `${two(p.hour)}:${two(p.minute)}`
    setText(this.evening, longDate(ms))
    this.speed.show(String(session.clock.rate))
    const note = session.stageNote(ms)
    const text = note.text === 'recorded' ? `recorded ${plainDate(ms)}` : note.text
    const key = `${note.ft.toFixed(2)}${text}`
    if (this.level.dataset['key'] !== key) {
      this.level.dataset['key'] = key
      fill(this.level, h('b', {}, feet(note.ft, note.basis === 'observed' ? 2 : 1)), ` ${text}`, sign(note.basis))
    }
    this.list()
    const last = Math.max(evening.year, this.lastYear)
    this.centuryHead.style.left = `${(((Math.min(evening.year, this.lastYear) + 0.5 - FIRST_YEAR) / (this.lastYear - FIRST_YEAR + 1)) * 100).toFixed(2)}%`
    this.yearHead.style.left = `${(((Date.UTC(evening.year, evening.month - 1, evening.day) - Date.UTC(evening.year, 0, 1)) / 86400000 / 365) * 100).toFixed(2)}%`
    setAttr(this.centuryBox, 'aria-valuemin', String(FIRST_YEAR))
    setAttr(this.centuryBox, 'aria-valuemax', String(last))
    setAttr(this.centuryBox, 'aria-valuenow', String(evening.year))
    setAttr(this.yearBox, 'aria-valuemin', '1')
    setAttr(this.yearBox, 'aria-valuemax', '365')
    setAttr(this.yearBox, 'aria-valuenow', String(Math.round((Date.UTC(evening.year, evening.month - 1, evening.day) - Date.UTC(evening.year, 0, 1)) / 86400000) + 1))
    setAttr(this.yearBox, 'aria-valuetext', `${plainDate(eveningOf(ms))}, ${feet(note.ft, 1)}`)
    setText(this.yearName, String(evening.year))
    this.draw(evening.year)
  }

  private list(): void {
    const { session } = this.host
    const marks = session.marks(session.clock.ms)
    const key = marks.map((m) => m.ms).join()
    if (key === this.listed) return
    this.listed = key
    fill(this.marks, timetable(marks.map((m) => ({ when: timeText(m.ms, true), label: m.label, run: () => session.goTo(m.ms) }))))
  }

  /** One pass over the record: 51,000 mornings, a few milliseconds. */
  private survey(): Year[] {
    const out: Year[] = []
    for (let y = FIRST_YEAR; y <= this.lastYear; y++) {
      let low = Infinity
      let high = -Infinity
      for (let d = 1; d <= 366; d += 1) {
        const v = recordedStage(eight(y, d))
        if (v === null) continue
        if (v < low) low = v
        if (v > high) high = v
      }
      out.push({ low, high })
    }
    return out
  }

  private draw(year: number): void {
    const w = this.centuryBox.clientWidth
    if (!w) return
    const key = `${year}|${w}|${recordedStage(eight(year, 100)) ?? ''}`
    if (key === this.drawn) return
    this.drawn = key
    if (!this.years || this.years.every((v) => v.low === Infinity)) this.years = this.survey()
    const river = this.host.session.city.channels.get('river')?.color ?? '#6fb7c9'
    const a = this.canvas(this.century, w, this.centuryBox.clientHeight)
    if (a) {
      const { c, y } = a
      const step = w / this.years.length
      this.years.forEach((v, i) => {
        if (v.low === Infinity) return
        c.fillStyle = river
        c.globalAlpha = FIRST_YEAR + i === year ? 1 : 0.5
        const top = y(v.high)
        c.fillRect(i * step + step * 0.12, top, Math.max(0.8, step * 0.66), Math.max(1, y(v.low) - top))
      })
      this.zero(c, w, y(0))
    }
    const b = this.canvas(this.yearChart, w, this.yearBox.clientHeight)
    if (!b) return
    const { c, y } = b
    c.beginPath()
    let pen = false
    for (let d = 1; d <= 365; d++) {
      const v = recordedStage(eight(year, d))
      if (v === null) {
        pen = false
        continue
      }
      const px = ((d - 0.5) / 365) * w
      if (pen) c.lineTo(px, y(v))
      else c.moveTo(px, y(v))
      pen = true
    }
    c.strokeStyle = river
    c.lineWidth = 1.5
    c.lineJoin = 'round'
    c.stroke()
    this.zero(c, w, y(0))
    c.fillStyle = 'rgba(196,189,174,.9)'
    c.font = `500 11px "Archivo Variable", sans-serif`
    c.fillText(`${figure(0)} ft`, 4, y(0) - 4)
  }

  private zero(c: CanvasRenderingContext2D, w: number, at: number): void {
    c.globalAlpha = 1
    c.fillStyle = 'rgba(214,190,140,.3)'
    c.fillRect(0, Math.round(at), w, 1)
  }

  private canvas(node: HTMLCanvasElement, w: number, hgt: number): { c: CanvasRenderingContext2D; y: (ft: number) => number } | null {
    const dpr = Math.min(3, window.devicePixelRatio || 1)
    node.width = Math.round(w * dpr)
    node.height = Math.round(hgt * dpr)
    const c = node.getContext('2d')
    if (!c) return null
    c.scale(dpr, dpr)
    return { c, y: (ft) => hgt * (1 - (ft - LOW) / (HIGH - LOW)) }
  }
}
