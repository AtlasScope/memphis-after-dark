/** Colossus, day by day: a strip of dates that lets the site grow in the picture, what people disagree about, and what is known. */
import { clamp } from '../core/math'
import { fromLocal, localParts } from '../core/time'
import { PLACES, type Place } from '../city/places'
import { noonOf, reached, STANDING, valueAt, type ColossusFile, type Dispute, type Fact, type Milestone, type Standing } from './colossusFile'
import { fold, sharp, strip } from './controls'
import { sign } from './Desk'
import type { Panel } from './Dock'
import { fill, h, setAttr, setText } from './dom'
import { curly, figure, monthName, plainDate, tied } from './format'
import type { Host } from './host'
import { icon } from './icons'

/** The strip starts with the announcement of June 2024. */
const START = '2024-06-01'
const DAY = 86400000
const two = (n: number) => String(n).padStart(2, '0')
const dayOf = (ms: number): string => {
  const p = localParts(ms)
  return `${p.year}-${two(p.month)}-${two(p.day)}`
}
const monthOf = (ms: number): string => {
  const p = localParts(ms)
  return `${monthName(p.month)} ${p.year}`
}

export class Dossier implements Panel {
  readonly id = 'dossier'
  readonly title = 'Colossus'
  readonly root = h('div', { class: 'dossier' })
  /** To one of the sites, leaving the panel open: the strip is only half the fun without the picture. */
  onFly: (p: Place) => void = () => {}
  private file: ColossusFile | null = null
  private asked = false
  private from = noonOf(START)
  private to = this.from + DAY
  private day = h('p', { class: 'time-date' })
  private power = h('p', { class: 'time-level' })
  private event = h('p', { class: 'dossier-event' })
  private until = h('span')
  private before = h('button', { class: 'key icon-key', 'aria-label': 'Event before', title: 'Event before', onclick: () => this.leaf(-1) }, icon('back'))
  private after = h('button', { class: 'key icon-key', 'aria-label': 'Event after', title: 'Event after', onclick: () => this.leaf(1) }, icon('forth'))
  private strip = strip('Date', { at: (share) => this.go(this.from + share * (this.to - this.from)), step: (by) => this.go(this.host.session.clock.ms + by * DAY), page: 30 })
  private shown = ''
  private drawn = ''

  constructor(private host: Host) {
    new ResizeObserver(() => {
      this.drawn = ''
      if (this.root.isConnected) this.refresh()
    }).observe(this.strip.root)
  }

  enter(): void {
    this.drawn = ''
    if (this.file) this.refresh()
    else if (!this.asked) void this.load()
  }

  private async load(): Promise<void> {
    this.asked = true
    fill(this.root, h('p', { class: 'quiet' }, 'Opening the file.'))
    try {
      const r = await fetch(`${this.host.data}colossus/facts.json`)
      if (!r.ok) throw new Error(`${r.status} ${r.url}`)
      this.file = JSON.parse(await r.text(), (key, v: unknown) => (typeof v === 'string' && key !== 'url' ? curly(v) : v)) as ColossusFile
      this.build(this.file)
      this.refresh()
    } catch (e) {
      console.error('dossier', e)
      this.asked = false
      fill(this.root, h('p', { class: 'quiet' }, 'The file could not be loaded.'), h('button', { class: 'link', onclick: () => void this.load() }, 'Try again'))
    }
  }

  private build(f: ColossusFile): void {
    this.to = Math.max(noonOf(f.asOf), this.host.session.now)
    setText(this.until, monthOf(this.to))
    const sites = PLACES.filter((p) => p.dossier)
    fill(
      this.root,
      h('div', { class: 'dossier-head' }, this.day, this.before, this.after),
      this.power,
      this.strip.root,
      h('div', { class: 'chart-legend', 'aria-hidden': 'true' }, h('span', {}, monthOf(this.from)), this.until, h('span', { class: 'source' }, 'Estimated power, Epoch AI')),
      this.event,
      h('p', { class: 'dossier-ways' }, ...sites.map((p) => h('button', { class: 'link', onclick: () => this.onFly(p) }, `Fly to ${p.name}`))),
      h('section', {}, h('h3', {}, 'Where people disagree'), ...f.debate.map((d) => this.dispute(d))),
      h(
        'section',
        {},
        h('h3', {}, 'What is known, and who says so'),
        ...Object.entries(f.topics).map(([id, name]) =>
          this.topic(
            name,
            f.facts.filter((x) => x.topic === id),
          ),
        ),
      ),
      h('p', { class: 'quiet' }, `${f.names} ${f.note}`),
      fold('How to read the labels', undefined, () =>
        h(
          'dl',
          { class: 'dossier-labels' },
          ...Object.entries(f.status).map(([k, meaning]) =>
            h('div', {}, h('dt', {}, STANDING[k as Standing]), h('dd', {}, `${meaning.charAt(0).toUpperCase()}${meaning.slice(1)}.`)),
          ),
        ),
      ),
    )
  }

  private dispute(d: Dispute): HTMLElement {
    return h('article', { class: 'dispute' }, h('h4', {}, d.title), h('dl', {}, ...d.sides.map((s) => h('div', {}, h('dt', {}, s.who), h('dd', {}, tied(s.text))))), h('p', {}, d.open))
  }

  private topic(name: string, facts: readonly Fact[]): HTMLElement | null {
    if (!facts.length) return null
    return fold(name, String(facts.length), () => h('ul', { class: 'facts' }, ...facts.map((x) => h('li', {}, h('p', {}, tied(x.text)), this.foot(x)))))
  }

  private foot(x: Fact): HTMLElement {
    return h('p', { class: 'sources' }, `${STANDING[x.status]}, ${plainDate(noonOf(x.date))}. `, h('a', { href: x.url, target: '_blank', rel: 'noopener' }, x.source))
  }

  /** The same hour on another day. */
  private go(ms: number): void {
    const d = localParts(clamp(ms, this.from, this.to))
    const p = localParts(this.host.session.clock.ms)
    this.host.session.goTo(fromLocal(d.year, d.month, d.day, p.hour, p.minute, p.second))
    this.refresh()
  }

  /** The event before or after the day that is shown. */
  private next(by: 1 | -1): Milestone | undefined {
    if (!this.file) return undefined
    const { timeline } = this.file
    const today = dayOf(this.host.session.clock.ms)
    const i = reached(timeline, today)
    return timeline[by > 0 ? i + 1 : timeline[i]?.date === today ? i - 1 : i]
  }

  private leaf(by: 1 | -1): void {
    const at = this.next(by)
    if (at) this.go(noonOf(at.date))
  }

  refresh(): void {
    const { file, host } = this
    if (!file) return
    const { ms } = host.session.clock
    const today = dayOf(ms)
    const share = clamp((ms - this.from) / (this.to - this.from))
    this.strip.point(share)
    if (today !== this.shown) {
      this.shown = today
      this.before.disabled = !this.next(-1)
      this.after.disabled = !this.next(1)
      const one = valueAt(file.series.colossus1_it_power_mw, ms)
      const two = valueAt(file.series.colossus2_it_power_mw, ms)
      const last = file.timeline[reached(file.timeline, today)]
      setText(this.day, plainDate(ms))
      const signed = (name: string) => h('span', { class: 'last' }, name, sign('reconstructed'))
      if (two) fill(this.power, h('b', {}, `${figure(one)} MW`), ' at Colossus 1 and ', h('b', {}, `${figure(two)} MW`), ' at ', signed('Colossus 2'))
      else if (one) fill(this.power, h('b', {}, `${figure(one)} MW`), ' at ', signed('Colossus 1'))
      else setText(this.power, 'No computers yet')
      fill(
        this.event,
        ...(last
          ? [h('b', {}, `${plainDate(noonOf(last.date))}. `), `${last.text} `, h('a', { href: last.url, target: '_blank', rel: 'noopener' }, STANDING[last.status])]
          : ['A kitchen range factory that closed, and a warehouse.']),
      )
      const slider = this.strip.root
      setAttr(slider, 'aria-valuemin', '0')
      setAttr(slider, 'aria-valuemax', String(Math.round((this.to - this.from) / DAY)))
      setAttr(slider, 'aria-valuenow', String(Math.round(share * ((this.to - this.from) / DAY))))
      setAttr(slider, 'aria-valuetext', `${plainDate(ms)}, ${one ? `${figure(one + two)} megawatts` : 'no computers yet'}`)
    }
    this.draw(file)
  }

  /** Two steps of power, one on the other, and a tick for every event. */
  private draw(file: ColossusFile): void {
    const w = this.strip.root.clientWidth
    const tall = this.strip.root.clientHeight
    if (!w || this.drawn === String(w)) return
    const c = sharp(this.strip.canvas, w, tall)
    if (!c) return
    this.drawn = String(w)
    const one = file.series.colossus1_it_power_mw
    const two = file.series.colossus2_it_power_mw
    const x = (ms: number) => ((ms - this.from) / (this.to - this.from)) * w
    const top = 1.18 * (valueAt(one, this.to) + valueAt(two, this.to))
    const y = (mw: number) => tall * (1 - mw / top)
    const dates = [...new Set([...one.data, ...two.data].map(([d]) => d))].toSorted()
    c.fillStyle = this.host.session.city.channels.get('power')?.color ?? '#f26b3a'
    dates.forEach((d, i) => {
      const at = noonOf(d)
      const next = dates[i + 1]
      // Whole pixels, or the steps would show seams.
      const left = Math.round(x(at))
      const wide = Math.max(0, Math.round(x(next ? noonOf(next) : this.to)) - left)
      const low = Math.round(y(valueAt(one, at)))
      const high = Math.round(y(valueAt(one, at) + valueAt(two, at)))
      c.globalAlpha = 0.5
      c.fillRect(left, low, wide, tall - low)
      c.globalAlpha = 0.85
      c.fillRect(left, high, wide, low - high)
    })
    c.globalAlpha = 1
    c.fillStyle = 'rgba(214,190,140,.55)'
    for (const e of file.timeline) c.fillRect(Math.round(x(noonOf(e.date))), 0, 1, 6)
    c.fillStyle = 'rgba(214,190,140,.3)'
    c.fillRect(0, Math.round(y(1000)), w, 1)
    c.fillStyle = 'rgba(196,189,174,.9)'
    c.font = '500 11px "Archivo Variable", sans-serif'
    c.fillText('1 gigawatt', 4, y(1000) - 4)
  }
}
