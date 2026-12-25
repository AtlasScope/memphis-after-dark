/** The date and the hour: any day since 2 January 1885, with the river as it was measured that morning. */
import { clamp } from '../core/math'
import { fromLocal, localParts } from '../core/time'
import { knownAs, type Moment } from '../city/calendar'
import { RIVER_MARKS, goldenHour } from '../city/scenarios'
import { recordedStage } from '../city/stage'
import { FIRST_MOMENT, LAST_MOMENT } from '../app/share'
import { fill, h, setAttr, setText } from './dom'
import type { Panel } from './Dock'
import { feet, figure, longDate, monthName, plainDate, speedLong, SPEEDS, timeText } from './format'
import type { Host } from './host'
import { icon } from './icons'
import { sign } from './Desk'
import { radios, sharp, strip, timetable, type Strip } from './controls'
import { eveningOf } from './tapeModel'

const LOW = -13
const HIGH = 50
const FIRST_YEAR = 1885
const two = (n: number) => String(n).padStart(2, '0')
/** The hour of the reading: 8 am standard time. */
const eight = (year: number, day: number) => Date.UTC(year, 0, day, 14)

/** What passes in the city in one second, figure over unit. */
const DETENTS: Record<(typeof SPEEDS)[number], string> = {
  [-600]: '\u221210\nmin',
  [-60]: '\u22121\nmin',
  1: 'Real\ntime',
  10: '10\ns',
  60: '1\nmin',
  600: '10\nmin',
  3600: '1\nh',
}

/** Lowest and highest reading of each year, null where the record has none. */
interface Year {
  low: number
  high: number
}

export class Time implements Panel {
  readonly id = 'time'
  readonly title = 'Date and time'
  readonly root: HTMLElement
  /** To an event of the evening: its hour and, when it has one, its place. */
  onMoment: (m: Moment) => void = () => {}
  private date: HTMLInputElement
  private clockIn: HTMLInputElement
  private evening = h('p', { class: 'time-date' })
  private level = h('p', { class: 'time-level' })
  private century: Strip
  private year: Strip
  private yearName = h('b')
  private marks = h('div')
  private speed
  private years: Year[] | null = null
  private lastYear = FIRST_YEAR
  private lastName = h('span')
  private drawn = ''
  private listed = ''
  private entries: readonly Moment[] = []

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
    this.century = strip('Year', {
      at: (share) => this.toYear(this.yearAt(share)),
      step: (by) => this.toYear(localParts(eveningOf(session.clock.ms)).year + by),
      page: 10,
    })
    this.year = strip('Day of the year', { at: (share) => this.toDay(share), step: (by) => this.shiftDays(by), page: 30 })
    this.speed = radios(
      'Speed',
      SPEEDS.map((s) => [String(s), DETENTS[s], speedLong(s)] as const),
      (v) => session.clock.run(Number(v)),
    )
    this.speed.root.classList.add('shuttle')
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
      h('section', {}, h('h3', {}, 'Speed', h('span', { class: 'quiet' }, 'What passes in one second')), this.speed.root),
      h('section', {}, h('h3', {}, 'This evening and the morning after'), this.marks),
      h(
        'section',
        { class: 'time-river' },
        h('h3', {}, 'The river, day by day'),
        this.level,
        this.century.root,
        h('div', { class: 'chart-legend', 'aria-hidden': 'true' }, h('span', {}, String(FIRST_YEAR)), h('span', {}, 'lowest and highest of each year'), this.lastName),
        this.year.root,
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
    }).observe(this.century.root)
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
    setText(this.lastName, String(this.lastYear))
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
      fill(this.level, h('b', {}, feet(note.ft, note.basis === 'simulated' ? 1 : 2)), ` ${text}`, sign(note.basis))
    }
    this.list()
    const last = Math.max(evening.year, this.lastYear)
    this.century.point((Math.min(evening.year, this.lastYear) + 0.5 - FIRST_YEAR) / (this.lastYear - FIRST_YEAR + 1))
    const day = Math.round((Date.UTC(evening.year, evening.month - 1, evening.day) - Date.UTC(evening.year, 0, 1)) / 86400000)
    this.year.point(day / 365)
    const years = this.century.root
    setAttr(years, 'aria-valuemin', String(FIRST_YEAR))
    setAttr(years, 'aria-valuemax', String(last))
    setAttr(years, 'aria-valuenow', String(evening.year))
    const days = this.year.root
    setAttr(days, 'aria-valuemin', '1')
    setAttr(days, 'aria-valuemax', '365')
    setAttr(days, 'aria-valuenow', String(day + 1))
    setAttr(days, 'aria-valuetext', `${plainDate(eveningOf(ms))}, ${feet(note.ft, 1)}`)
    setText(this.yearName, String(evening.year))
    this.draw(evening.year)
  }

  private list(): void {
    const { session } = this.host
    const { ms } = session.clock
    const marks = session.marks(ms)
    const key = marks.map((m) => m.ms).join()
    if (key !== this.listed) {
      this.listed = key
      this.entries = marks
      const go = (m: Moment) => (m.place || m.view ? `See it at ${timeText(knownAs(m))}` : `Go to ${timeText(knownAs(m))}`)
      fill(this.marks, timetable(marks.map((m) => ({ when: timeText(knownAs(m), true), label: m.label, title: go(m), notch: m.kind, run: () => this.onMoment(m) }))))
    }
    // The playhead lies between what has been and what is still to come.
    const next = this.entries.findIndex((m) => m.ms > ms)
    this.marks.querySelectorAll('li').forEach((row, i) => {
      row.classList.toggle('past', next < 0 || i < next)
      row.classList.toggle('next', i === next)
    })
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
    const w = this.century.root.clientWidth
    if (!w) return
    const key = `${year}|${w}|${recordedStage(eight(year, 100)) ?? ''}`
    if (key === this.drawn) return
    this.drawn = key
    if (!this.years || this.years.every((v) => v.low === Infinity)) this.years = this.survey()
    const river = this.host.session.city.channels.get('river')?.color ?? '#6fb7c9'
    const a = this.staff(this.century, w)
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
    const b = this.staff(this.year, w)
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

  /** A strip ready to draw on, and where a level in feet lies on it. */
  private staff(on: Strip, w: number): { c: CanvasRenderingContext2D; y: (ft: number) => number } | null {
    const tall = on.root.clientHeight
    const c = sharp(on.canvas, w, tall)
    return c && { c, y: (ft) => tall * (1 - (ft - LOW) / (HIGH - LOW)) }
  }

  private zero(c: CanvasRenderingContext2D, w: number, at: number): void {
    c.globalAlpha = 1
    c.fillStyle = 'rgba(214,190,140,.3)'
    c.fillRect(0, Math.round(at), w, 1)
  }
}
