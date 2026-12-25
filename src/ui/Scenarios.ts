/** Scenarios and levers: evenings to put on, and the single switches behind them. */
import type { Moment } from '../city/calendar'
import type { WeatherKind, Levers } from '../city/levers'
import type { Basis } from '../city/types'
import { SCENARIOS, type Scenario, type ScenarioKind } from '../city/scenarios'
import { fill, h, setAttr, setText } from './dom'
import { tabs, type Panel } from './Dock'
import { compass, dayText, mph, tied, timeText } from './format'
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

/** The evenings as one would look for them. Whatever has no place here yet is kept at the end. */
export const SHELVES: readonly { title: string; ids: readonly string[] }[] = [
  { title: 'Today', ids: ['tonight'] },
  { title: 'December 2026', ids: ['night-launch', 'station', 'grizzlies', 'new-year'] },
  { title: 'Days the city remembers', ids: ['crack', 'high-water', 'low-water', 'hurricane-elvis', 'string-of-lights'] },
  { title: 'The power grid', ids: ['heat', 'colossus-growth'] },
]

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

interface Card {
  root: HTMLElement
  button: HTMLButtonElement
  when: HTMLElement
  text: HTMLElement
  more: HTMLElement
}

export class Scenarios implements Panel {
  readonly id = 'scenarios'
  readonly title = 'Scenarios'
  readonly root: HTMLElement
  /** After a scenario was opened, for the sheet to make room. */
  onOpen: () => void = () => {}
  /** To one of the moments a scenario tells of. */
  onMoment: (m: Moment) => void = () => {}
  /** Something to say and to show for a few seconds. */
  onNote: (text: string) => void = () => {}
  private cards = new Map<string, Card>()
  /** The answer to an older question no longer counts once something else was put on. */
  private question = 0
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
    const listed = new Set(SHELVES.flatMap((s) => s.ids))
    const shelves = [...SHELVES, { title: 'More evenings', ids: SCENARIOS.filter((s) => !listed.has(s.id)).map((s) => s.id) }]
    const list = shelves
      .filter((s) => s.ids.length)
      .map((shelf, i) =>
        h(
          'section',
          { class: 'shelf' },
          h('h3', {}, shelf.title),
          h('ul', { class: 'scenarios' }, ...shelf.ids.flatMap((id) => SCENARIOS.find((s) => s.id === id) ?? []).map((s) => this.card(s).root), i ? null : this.live().root),
        ),
      )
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
      { id: 'list', name: 'Evenings', pane: h('div', { class: 'shelves' }, ...list) },
      { id: 'levers', name: 'Levers', pane: levers },
    ])
    this.root = this.view.root
    this.view.show('list')
  }

  private clear(): void {
    for (const k of Object.keys(this.host.session.byHand) as (keyof Levers)[]) this.host.session.setLever(k, undefined)
  }

  private card(s: Pick<Scenario, 'id' | 'title' | 'kind' | 'when' | 'text' | 'moments' | 'sources'>, run?: () => void): Card {
    const when = h('span', { class: 'quiet' }, s.when)
    const text = h('span', { class: 'text' }, tied(s.text))
    const more = h('div', { class: 'scenario-more', hidden: true })
    const button = h(
      'button',
      {
        class: 'scenario',
        onclick:
          run ??
          (() => {
            this.question++
            this.host.session.open(s.id)
            this.onOpen()
          }),
      },
      h('span', { class: 'scenario-head' }, h('b', {}, s.title), kindSign(s.kind)),
      when,
      text,
    )
    const card = { root: h('li', {}, button, more), button, when, text, more }
    this.cards.set(s.id, card)
    this.tell(card, s)
    return card
  }

  /** What is under a card once it is open: its moments, and where it is known from. */
  private tell(card: Card, s: Pick<Scenario, 'moments' | 'sources'>): void {
    const moments = s.moments?.(this.host.session.now) ?? []
    fill(
      card.more,
      moments.length ? timetable(moments.map((m) => ({ when: `${dayText(m.ms)}, ${timeText(m.ms, true)}`, label: m.label, run: () => this.onMoment(m) }))) : null,
      s.sources.length
        ? h('p', { class: 'sources' }, 'Sources: ', ...s.sources.flatMap((q, i) => [i ? ', ' : null, h('a', { href: q.url, target: '_blank', rel: 'noopener' }, q.name)]))
        : null,
    )
  }

  /** The one card that has to ask somebody first, and says so before it does. */
  private live(): Card {
    return this.card(
      {
        id: 'now',
        title: 'Right now',
        kind: 'live',
        when: 'The river and the sky at this minute',
        text: 'Asks the National Weather Service and the U.S. Geological Survey for the last reading of the gauge and the report from the airport. Your browser asks when you press this, and at no other time.',
        sources: [],
      },
      () => void this.askNow(),
    )
  }

  private async askNow(): Promise<void> {
    const { host } = this
    const card = this.cards.get('now')!
    if (card.button.getAttribute('aria-busy') === 'true') return
    const question = ++this.question
    setAttr(card.button, 'aria-busy', 'true')
    setText(card.when, 'Asking the gauge and the airport')
    const live = await host.ask()
    setAttr(card.button, 'aria-busy', null)
    const answered = live.river !== null || live.air !== null
    if (!answered) {
      setText(card.when, 'No answer')
      setText(card.text, 'Neither service answered, so nothing was changed. The page may be offline, or the services are at rest for a while. Press again to ask once more.')
      this.onNote('Nobody answered. The city stays as it was.')
      return
    }
    // Meanwhile something else may have been put on, which is then what counts.
    if (question !== this.question) {
      setText(card.when, `Asked at ${timeText(live.asked)}`)
      return
    }
    host.session.openLive(live)
    const { scenario } = host.session
    setText(card.when, scenario.when)
    setText(card.text, tied(scenario.text))
    this.tell(card, scenario)
    this.sync()
    this.onOpen()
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
