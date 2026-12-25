/** Lower left, above the tape: one short text about where the camera is, what it rides with, or what was just found. */
import type { Moment } from '../city/calendar'
import type { Discovery } from '../city/discoveries'
import type { Place } from '../city/places'
import type { Followable } from '../world/World'
import { fill, h, setText, tag } from './dom'
import { signed } from './Desk'
import { curly, figure, house, mph, tied, unpaced, unsigned } from './format'
import type { Host } from './host'
import { icon } from './icons'

type Card = 'place' | 'ride' | 'find' | 'stand' | 'hint'

export class Caption {
  readonly root = h('section', { class: 'caption', 'aria-label': 'Caption', hidden: true })
  onStand: (p: Place) => void = () => {}
  onList: () => void = () => {}
  onRead: () => void = () => {}
  private showing: Card | null = null
  private until = Infinity
  private since = -Infinity
  private pace = h('span')
  /** Behind it or beside it: a double click does the same, but nobody would guess. */
  private seat = h('button', { class: 'link', onclick: () => this.change() })
  /** Text to return to once a passing note is over. */
  private under: (() => void) | null = null

  constructor(private host: Host) {}

  get card(): Card | null {
    return this.showing
  }

  /** Somebody is probably still reading: the next find can wait. */
  get busy(): boolean {
    return !!this.showing && this.showing !== 'ride' && performance.now() - this.since < 9000
  }

  private put(card: Card, seconds: number, ...nodes: (Node | null)[]): void {
    this.showing = card
    this.since = performance.now()
    this.until = this.since + seconds * 1000
    this.root.dataset['card'] = card
    fill(this.root, ...nodes, h('button', { class: 'key icon-key caption-close', 'aria-label': 'Close caption', onclick: () => this.dismiss() }, icon('close')))
    this.root.hidden = false
  }

  /** The visitor waved it away. A ride goes on; only its caption leaves. */
  private dismiss(): void {
    this.under = null
    this.clear()
  }

  clear(card?: Card): void {
    if (card && this.showing !== card) {
      if (card === 'ride' || card === 'place') this.under = null
      return
    }
    this.showing = null
    this.root.hidden = true
    this.root.replaceChildren()
    const back = this.under
    this.under = null
    back?.()
  }

  /** Where the camera went, or what is on there. */
  place(p: Place, event?: Moment): void {
    this.under = null
    this.put(
      'place',
      26,
      ...(event?.text ? [h('h2', {}, tag(event.label)), h('p', {}, tied(house(event.text)))] : [h('h2', {}, tag(p.name)), h('p', {}, tied(p.line))]),
      p.stand ? h('button', { class: 'link', onclick: () => this.onStand(p) }, 'Stand here') : null,
      p.dossier ? h('button', { class: 'link', onclick: () => this.onRead() }, 'How it grew, and what is known') : null,
    )
  }

  ride(f: Followable): void {
    this.under = null
    const about = unpaced(unsigned(house(f.detail), f.basis))
    this.put(
      'ride',
      Infinity,
      h('h2', {}, tag(curly(f.title), this.host.session.city.channels.get(f.channel)?.color)),
      about ? h('p', {}, tied(about)) : null,
      h('p', { class: 'caption-foot' }, this.pace, signed(f.basis)),
      h('p', { class: 'caption-foot' }, this.seat, h('button', { class: 'link', onclick: () => this.host.session.rig.follow(null) }, 'Stop following')),
    )
    this.refresh()
  }

  private change(): void {
    const { rig } = this.host.session
    rig.sit(!rig.beside)
    this.refresh()
  }

  /** `count` reads "3 of 12 found" and leads to the list. */
  find(d: Discovery, count: string): void {
    const before = this.host.session.rig.following
    const under = before ? () => this.ride(before) : null
    this.put(
      'find',
      24,
      h('h2', {}, tag(d.title)),
      h('p', {}, tied(d.text)),
      h(
        'p',
        { class: 'caption-foot' },
        h('a', { href: d.source.url, target: '_blank', rel: 'noopener' }, d.source.name),
        h('button', { class: 'link', onclick: () => this.onList() }, count),
      ),
    )
    this.under = under
  }

  stand(): void {
    this.under = null
    this.put(
      'stand',
      9,
      h(
        'p',
        {},
        matchMedia('(pointer: coarse)').matches
          ? 'On foot. Drag to look around, rest a finger to walk, pinch to take off again.'
          : 'On foot. Drag to look around, arrow keys to walk, scroll back to take off again.',
      ),
    )
  }

  hint(text: string, seconds = 9): void {
    if (this.showing) return
    this.put('hint', seconds, h('p', {}, text))
  }

  /** Something the desk suggests, with the one button that does it. */
  offer(text: string, label: string, run: () => void, seconds = 30): void {
    this.under = null
    this.put('hint', seconds, h('p', {}, tied(text)), h('button', { class: 'link', onclick: run }, label))
  }

  refresh(): void {
    if (!this.showing) return
    if (performance.now() > this.until && !this.root.contains(document.activeElement)) this.clear()
    const f = this.host.session.rig.following
    if (this.showing === 'ride' && f) {
      const p = f.pose(this.host.session.clock.ms)
      const v = p ? Math.round(mph(Math.abs(p.speed))) : 0
      setText(this.pace, !p ? 'Out of sight for now' : v ? `${figure(v)} miles an hour` : 'Not moving')
      const { beside } = this.host.session.rig
      this.seat.hidden = beside === null
      // Nobody sits beside people who are out for a walk.
      const [behind, along] = f.channel === 'rhythm' ? ['Walk behind them', 'Walk beside them'] : ['Go behind it', 'Sit beside it']
      setText(this.seat, beside ? behind : along)
    }
  }
}
