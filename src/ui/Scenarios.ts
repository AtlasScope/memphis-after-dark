/** Scenarios and levers: evenings to put on, and the single switches behind them. */
import type { Moment } from '../city/calendar'
import type { WeatherKind, Levers } from '../city/levers'
import type { Basis } from '../city/types'
import { SCENARIOS, type Scenario, type ScenarioKind } from '../city/scenarios'
import { fill, h, setAttr, setText } from './dom'
import { tabs, type Panel } from './Dock'
import { compass, dayText, mph, timeText } from './format'
import type { Host } from './host'
import { Gauge } from './Gauge'
import { radios, timetable, toggle } from './controls'
import { Slider } from './Slider'

export const KIND: Record<ScenarioKind, { word: string; meaning: string; sign: Basis }> = {
  simulation: { word: 'Simulation', sign: 'simulated', meaning: 'Computed from typical patterns.' },
  reconstruction: { word: 'Reconstruction', sign: 'reconstructed', meaning: 'A dated event rebuilt from sources.' },
  observation: { word: 'Observation', sign: 'observed', meaning: 'A dated record, shown as it was measured.' },
  live: { word: 'Live', sign: 'live', meaning: 'Read from public services a moment ago.' },
}

const WEATHER: readonly (readonly [WeatherKind, string])[] = [
  ['clear', 'Clear'],
  ['fair', 'Fair'],
  ['overcast', 'Overcast'],
  ['rain', 'Rain'],
  ['storm', 'Storm'],
  ['fog', 'Fog'],
  ['snow', 'Snow'],
]
const EVENTS: readonly (readonly [Levers['event'], string])[] = [
  ['none', 'Nothing special'],
  ['grizzlies', 'Grizzlies game'],
  ['newyear', 'New Year\u2019s Eve'],
]

export class Scenarios implements Panel {
  readonly id = 'scenarios'
  readonly title = 'Scenarios'
  readonly root: HTMLElement
  /** After a scenario was opened, for the sheet to make room. */
  onOpen: () => void = () => {}
  /** To one of the moments a scenario tells of. */
  onMoment: (m: Moment) => void = () => {}
  private cards = new Map<string, { root: HTMLElement; button: HTMLButtonElement; more: HTMLElement }>()
  private gauge: Gauge
  private weather
  private event
  private i40
  private i55
  private river
  private wind: { from: Slider; speed: Slider }
  private outage: Slider
  private windText = h('p', { class: 'quiet' })
  private outageText = h('p', { class: 'quiet' })
  private back: HTMLButtonElement
  private view: { root: HTMLElement; show: (id: string) => void }

  constructor(private host: Host) {
    const { session } = host
    const list = h('ul', { class: 'scenarios' })
    for (const s of SCENARIOS) {
      const card = this.card(s)
      this.cards.set(s.id, card)
      list.append(card.root)
    }
    this.gauge = new Gauge(host)
    this.weather = radios('Weather', WEATHER, (v) => session.setLever('weather', v))
    this.weather.root.classList.add('close')
    this.event = radios('Tonight\u2019s event', EVENTS, (v) => session.setLever('event', v))
    this.i40 = toggle('Hernando de Soto Bridge', 'Open', 'Closed', (on) => session.setLever('i40', on), 'I-40')
    this.i55 = toggle('Memphis-Arkansas Bridge', 'Open', 'Closed', (on) => session.setLever('i55', on), 'I-55')
    this.river = toggle('River at the bridges', 'Open', 'Closed', (on) => session.setLever('riverClosed', !on), 'to boats')
    const from = new Slider({
      label: 'Wind direction',
      min: 0,
      max: 355,
      step: 5,
      page: 45,
      value: 200,
      class: 'line',
      text: (v) => `From the ${compass(v)}`,
      onInput: (v) => session.setLever('windFrom', Math.round(v / 5) * 5),
    })
    const speed = new Slider({
      label: 'Wind speed',
      min: 0,
      max: 40,
      step: 0.5,
      page: 5,
      value: 3,
      class: 'line',
      text: (v) => `${Math.round(mph(v))} miles an hour`,
      onInput: (v) => session.setLever('windSpeed', Math.round(v * 2) / 2),
    })
    this.wind = { from, speed }
    this.outage = new Slider({
      label: 'Customers without power',
      min: 0,
      max: 1,
      step: 0.05,
      page: 0.2,
      value: 0,
      class: 'line',
      text: (v) => `${Math.round(v * 100)} percent`,
      onInput: (v) => session.setLever('outage', Math.round(v * 100) / 100),
    })
    this.back = h('button', { class: 'key wide', onclick: () => this.clear() }, 'Put every lever back')
    const line = (name: string, slider: Slider) => h('div', { class: 'lever-line' }, h('span', { class: 'cap', 'aria-hidden': 'true' }, name), slider.root)
    const levers = h(
      'div',
      { class: 'levers' },
      h('section', {}, h('h3', {}, 'River stage'), this.gauge.root),
      h('section', {}, h('h3', {}, 'Bridges and river'), this.i40.root, this.i55.root, this.river.root),
      h('section', {}, h('h3', {}, 'Weather'), this.weather.root, this.windText, line('From', from), line('Speed', speed)),
      h('section', {}, h('h3', {}, 'Power'), this.outageText, line('Outage', this.outage)),
      h('section', {}, h('h3', {}, 'Event'), this.event.root),
      this.back,
    )
    this.view = tabs('Scenarios and levers', [
      { id: 'list', name: 'Evenings', pane: h('div', {}, list) },
      { id: 'levers', name: 'Levers', pane: levers },
    ])
    this.root = this.view.root
    this.view.show('list')
  }

  private clear(): void {
    for (const k of Object.keys(this.host.session.byHand) as (keyof Levers)[]) this.host.session.setLever(k, undefined)
  }

  private card(s: Scenario): { root: HTMLElement; button: HTMLButtonElement; more: HTMLElement } {
    const { session } = this.host
    const moments = s.moments?.(session.now) ?? []
    const more = h(
      'div',
      { class: 'scenario-more', hidden: true },
      moments.length ? timetable(moments.map((m) => ({ when: `${dayText(m.ms)}, ${timeText(m.ms, true)}`, label: m.label, run: () => this.onMoment(m) }))) : null,
      s.sources.length
        ? h('p', { class: 'sources' }, 'Sources: ', ...s.sources.flatMap((q, i) => [i ? ', ' : null, h('a', { href: q.url, target: '_blank', rel: 'noopener' }, q.name)]))
        : null,
    )
    const button = h(
      'button',
      {
        class: 'scenario',
        onclick: () => {
          session.open(s.id)
          this.onOpen()
        },
      },
      h('span', { class: 'scenario-head' }, h('b', {}, s.title), kindSign(s.kind)),
      h('span', { class: 'quiet' }, s.when),
      h('span', { class: 'text' }, s.text),
    )
    return { root: h('li', {}, button, more), button, more }
  }

  enter(): void {
    this.sync()
    this.refresh()
  }

  /** Opens the panel on one of its halves. */
  show(half: 'list' | 'levers'): void {
    this.view.show(half)
  }

  sync(): void {
    const { session } = this.host
    for (const [id, c] of this.cards) {
      const on = id === session.scenario.id
      setAttr(c.button, 'aria-current', on ? 'true' : null)
      c.root.classList.toggle('on', on)
      c.more.hidden = !on || !c.more.childElementCount
    }
    const l = session.city.levers
    this.weather.show(l.weather)
    this.event.show(l.event)
    this.i40.show(l.i40)
    this.i55.show(l.i55)
    this.river.show(!l.riverClosed)
    if (!this.wind.from.held) this.wind.from.show(l.windFrom)
    if (!this.wind.speed.held) this.wind.speed.show(l.windSpeed)
    if (!this.outage.held) this.outage.show(l.outage)
    setText(this.windText, l.windSpeed < 0.3 ? 'No wind.' : `${Math.round(mph(l.windSpeed))} miles an hour from the ${compass(l.windFrom)}.`)
    setText(this.outageText, l.outage < 0.005 ? 'The whole county has power.' : `${Math.round(l.outage * 100)} percent of customers are without power.`)
    this.back.disabled = Object.keys(session.byHand).length === 0
    this.gauge.refresh()
  }

  refresh(): void {
    this.gauge.refresh()
  }
}

/** The same signs as on the desk: a solid square was measured, a half one rebuilt, an open one computed. */
export function kindSign(kind: ScenarioKind): HTMLElement {
  const { word, meaning, sign } = KIND[kind]
  return h('span', { class: 'kind', title: meaning }, h('i', { class: `basis ${sign}`, 'aria-hidden': 'true' }), word)
}

/** One line for the slate: what is on the desk. */
export function slateLine(s: Scenario, node: HTMLElement): void {
  fill(node, h('b', {}, s.title), kindSign(s.kind))
}
