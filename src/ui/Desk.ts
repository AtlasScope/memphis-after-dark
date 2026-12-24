/** The desk: six channel strips, the readings of the one that is picked, and the sends between them. */
import { clamp } from '../core/math'
import { CHANNELS, type Basis, type ChannelId, type Happening } from '../city/types'
import { PARTS } from '../sound/types'
import { fill, h, setAttr, setText } from './dom'
import type { Panel } from './Dock'
import { BASIS, fromNow, splitValue, timeText } from './format'
import type { Host } from './host'
import { Slider } from './Slider'

/** Faders run from silence to a little over unity, printed the way consoles print them. */
const MAX = 1.5
const SCALE: readonly (readonly [value: number, text: string])[] = [
  [1.5, '+3'],
  [1, '0'],
  [0.5, '6'],
  [0.25, '12'],
  [0, '\u221e'],
]
const decibels = (v: number): string => {
  if (v < 0.004) return 'Silent'
  const db = 20 * Math.log10(v)
  return Math.abs(db) < 0.25 ? 'Unity' : `${db > 0 ? 'Plus' : 'Minus'} ${Math.abs(db).toFixed(0)} decibels`
}

/** Four small signs, so that nobody takes a computed number for a measured one. */
export const sign = (basis: Basis): HTMLElement =>
  h('i', { class: `basis ${basis}`, title: `${BASIS[basis].word}. ${BASIS[basis].meaning}` }, h('span', { class: 'sr' }, BASIS[basis].word))

interface Strip {
  root: HTMLElement
  figure: HTMLElement
  unit: HTMLElement
  mark: HTMLElement
  solo: HTMLButtonElement
  mute: HTMLButtonElement
  fader: Slider
  meter: HTMLElement
  name: HTMLButtonElement
  level: number
  basis: Basis | null
}

export class Desk implements Panel {
  readonly id = 'desk'
  readonly title = 'Desk'
  readonly root = h('div', { class: 'desk' })
  /** Flies to where a send can be seen. */
  onShow: (h: Happening) => void = () => {}
  private strips = new Map<ChannelId, Strip>()
  private picked: ChannelId = 'river'
  private detail = h('section', { class: 'detail', 'aria-live': 'off' })
  private sends = h('ol', { class: 'sends' })
  private sendsNote = h('p', { class: 'quiet' })
  private place: Slider
  private volume: Slider
  private master: HTMLElement
  private soundKey: HTMLButtonElement
  private sendsAt = NaN
  private sendsFor = ''
  private detailFor = ''

  constructor(private host: Host) {
    const { sound } = host
    const bank = h(
      'div',
      { class: 'bank', role: 'group', 'aria-label': 'Channels' },
      h('div', { class: 'bank-scale', 'aria-hidden': 'true' }, ...SCALE.map(([v, t]) => h('span', { style: `--at:${v / MAX}` }, t))),
    )
    for (const id of CHANNELS) {
      const s = this.strip(id)
      this.strips.set(id, s)
      bank.append(s.root)
    }
    this.volume = new Slider({
      label: 'Sound level',
      min: 0,
      max: 1,
      step: 0.05,
      page: 0.2,
      value: sound.volume,
      class: 'line',
      text: (v) => `${Math.round(v * 100)} percent`,
      onInput: (v) => sound.setVolume(v),
    })
    this.place = new Slider({
      label: 'Balance between the place and the band',
      min: 0,
      max: 1,
      step: 0.05,
      page: 0.25,
      value: sound.balance,
      class: 'line center',
      text: (v) => (Math.abs(v - 0.5) < 0.03 ? 'Even' : v < 0.5 ? `${Math.round((1 - v) * 100)} percent place` : `${Math.round(v * 100)} percent band`),
      snap: (v) => (Math.abs(v - 0.5) < 0.04 ? 0.5 : v),
      onInput: (v) => sound.setBalance(v),
      reset: () => this.balance(0.5),
    })
    this.soundKey = h('button', { class: 'key lamp', 'aria-pressed': 'false', onclick: () => this.toggleSound() }, 'Sound')
    this.master = h(
      'section',
      { class: 'master', 'aria-label': 'Sound' },
      this.soundKey,
      h('div', { class: 'master-line' }, h('span', { class: 'cap', 'aria-hidden': 'true' }, 'Level'), this.volume.root),
      h('div', { class: 'master-line' }, h('span', { class: 'cap', 'aria-hidden': 'true' }, 'Place'), this.place.root, h('span', { class: 'cap', 'aria-hidden': 'true' }, 'Band')),
    )
    this.root.append(
      bank,
      this.detail,
      this.master,
      h('section', { class: 'sends-box' }, h('h3', {}, 'Sends'), h('p', { class: 'quiet' }, 'What one system does to another.'), this.sends, this.sendsNote),
    )
  }

  /** Set by the interface, which owns the browser's rules about sound. */
  toggleSound: () => void = () => {}

  private balance(v: number): void {
    this.host.sound.setBalance(v)
    this.place.show(v)
  }

  private strip(id: ChannelId): Strip {
    const { city } = this.host.session
    const figure = h('b')
    const unit = h('span')
    const mark = h('span', { class: 'mark' })
    const solo = h('button', { class: 'square solo', 'aria-pressed': 'false', onclick: () => city.setSolo(city.solo === id ? null : id) }, 'S')
    const mute = h('button', { class: 'square mute', 'aria-pressed': 'false', onclick: () => city.setMuted(id, !city.muted.has(id)) }, 'M')
    const fader = new Slider({
      label: `${id} level`,
      min: 0,
      max: MAX,
      step: 0.05,
      page: 0.25,
      value: city.faders[id],
      vertical: true,
      class: 'fader',
      text: decibels,
      snap: (v) => (Math.abs(v - 1) < 0.05 ? 1 : v),
      onInput: (v) => city.setFader(id, v),
      reset: () => city.setFader(id, 1),
    })
    const meter = h('i', { class: 'meter', 'aria-hidden': 'true' })
    fader.root.append(h('i', { class: 'slot' }), h('i', { class: 'cap-body' }))
    const name = h('button', { class: 'scribble', 'aria-pressed': 'false', onclick: () => this.pick(id) })
    const root = h(
      'div',
      { class: 'strip', role: 'group' },
      h('button', { class: 'strip-value', tabindex: -1, 'aria-hidden': 'true', onclick: () => this.pick(id) }, figure, unit, mark),
      h('div', { class: 'strip-keys' }, solo, mute),
      h('div', { class: 'strip-fader' }, fader.root, meter),
      name,
    )
    return { root, figure, unit, mark, solo, mute, fader, meter, name, level: 0, basis: null }
  }

  pick(id: ChannelId): void {
    this.picked = id
    this.sync()
    this.refresh()
  }

  enter(): void {
    if (this.host.session.city.solo) this.picked = this.host.session.city.solo
    this.sendsAt = NaN
    this.sync()
    this.refresh()
  }

  /** Buttons and faders, after anything on the desk changed. */
  sync(): void {
    const { city } = this.host.session
    for (const [id, s] of this.strips) {
      const channel = city.channels.get(id)
      const name = channel?.name ?? id
      s.root.style.setProperty('--c', channel?.color ?? '#c4bdae')
      setAttr(s.root, 'aria-label', name)
      setText(s.name, name)
      setAttr(s.name, 'aria-pressed', String(id === this.picked))
      setAttr(s.name, 'aria-label', `${name}, readings`)
      setAttr(s.solo, 'aria-pressed', String(city.solo === id))
      setAttr(s.solo, 'aria-label', `${name} alone`)
      setAttr(s.solo, 'title', city.solo === id ? 'Back to the full mix' : `Show only ${name.toLowerCase()}`)
      setAttr(s.mute, 'aria-pressed', String(city.muted.has(id)))
      setAttr(s.mute, 'aria-label', `Mute ${name}`)
      setAttr(s.mute, 'title', city.muted.has(id) ? `Bring ${name.toLowerCase()} back` : `Take ${name.toLowerCase()} out`)
      s.fader.label(`${name} level`)
      if (!s.fader.held) s.fader.show(city.faders[id])
      s.root.classList.toggle('out', !!city.solo && city.solo !== id)
      s.root.classList.toggle('silent', city.muted.has(id) && city.solo !== id)
    }
    const { sound } = this.host
    setAttr(this.soundKey, 'aria-pressed', String(sound.on))
    this.master.classList.toggle('off', !sound.on)
    if (!this.volume.held) this.volume.show(sound.volume)
    if (!this.place.held) this.place.show(sound.balance)
    this.detailFor = ''
  }

  refresh(): void {
    const { city, clock } = this.host.session
    for (const [id, s] of this.strips) {
      const first = city.channels.get(id)?.readings(clock.ms)[0]
      const v = first ? splitValue(first.value) : { figure: '\u2013', unit: 'no signal' }
      setText(s.figure, v.figure)
      setText(s.unit, v.unit)
      s.figure.classList.toggle('long', v.figure.length > 5)
      const basis = first?.basis ?? null
      if (basis !== s.basis) {
        s.basis = basis
        fill(s.mark, basis && sign(basis))
      }
    }
    this.read()
    // Happenings are looked up again when the clock has moved on, not on every tick.
    if (!(Math.abs(clock.ms - this.sendsAt) < 45000)) this.feed()
  }

  private read(): void {
    const { city, clock } = this.host.session
    const channel = city.channels.get(this.picked)
    if (!channel) {
      if (this.detailFor !== 'none') fill(this.detail, h('p', { class: 'quiet' }, 'Nothing reports on this channel yet.'))
      this.detailFor = 'none'
      return
    }
    const list = channel.readings(clock.ms)
    const key = `${this.picked}|${list.map((r) => r.label + r.basis + (r.note ?? '')).join('|')}`
    if (key !== this.detailFor) {
      this.detailFor = key
      this.detail.style.setProperty('--c', channel.color)
      fill(
        this.detail,
        h('h3', {}, channel.name, h('span', { class: 'quiet' }, PARTS[this.picked].instrument)),
        h(
          'dl',
          {},
          ...list.map((r) =>
            h(
              'div',
              {},
              h('dt', {}, r.label),
              h('dd', {}, h('span', { class: 'value' }, r.value), sign(r.basis)),
              r.note ? h('dd', { class: 'note' }, `${BASIS[r.basis].word}. ${r.note}`) : h('dd', { class: 'note' }, `${BASIS[r.basis].word}.`),
            ),
          ),
        ),
        h('p', { class: 'quiet' }, PARTS[this.picked].plays),
      )
    } else {
      const values = this.detail.querySelectorAll('.value')
      list.forEach((r, i) => values[i] && setText(values[i], r.value))
    }
  }

  private feed(): void {
    const { city, clock } = this.host.session
    const now = clock.ms
    this.sendsAt = now
    const all = city.happenings(now - 3 * 3600000, now + 8 * 3600000)
    const on = all.filter((e) => e.ms <= now && (e.until ?? e.ms + 600000) > now)
    const next = all.filter((e) => e.ms > now).slice(0, 5)
    const past = all.filter((e) => e.ms <= now && !on.includes(e)).slice(-2)
    const shown = [...past, ...on, ...next].slice(0, 9)
    setText(this.sendsNote, shown.length ? '' : 'Nothing is being passed on right now. Close a bridge or raise the river and see what follows.')
    const key = shown.map((e) => `${e.id}${on.includes(e) ? '*' : ''}${e.title}${e.detail}`).join('|')
    if (key !== this.sendsFor) {
      this.sendsFor = key
      fill(this.sends, ...shown.map((e) => this.send(e, on.includes(e), e.ms <= now && !on.includes(e))))
    }
    this.sends.querySelectorAll('.when').forEach((n, i) => {
      const e = shown[i]
      if (e) setText(n, on.includes(e) ? 'now' : fromNow(e.ms, now))
    })
  }

  private send(e: Happening, on: boolean, past: boolean): HTMLElement {
    const { city } = this.host.session
    const to = city.channels.get(e.channel)
    const from = e.from ? city.channels.get(e.from) : undefined
    return h(
      'li',
      { class: `send ${on ? 'on' : ''} ${past ? 'past' : ''}`, style: `--c:${to?.color ?? '#c4bdae'};--f:${from?.color ?? to?.color ?? '#c4bdae'}` },
      h(
        'div',
        { class: 'send-route' },
        from && from !== to ? h('span', { class: 'from' }, from.name) : null,
        h('span', { class: 'to' }, to?.name ?? e.channel),
        h('button', { class: 'when', title: `Go to ${timeText(e.ms)}`, 'aria-label': `${timeText(e.ms)}. Go to this moment`, onclick: () => this.host.session.goTo(e.ms) }),
      ),
      h('h4', {}, e.title, sign(e.basis)),
      h('p', {}, e.detail),
      e.view ? h('button', { class: 'link', onclick: () => this.onShow(e) }, 'Show me') : null,
    )
  }

  /** Meters follow the city, or the sound itself when it is on. */
  frame(dt: number): void {
    const { session, sound } = this.host
    const { city, clock } = session
    for (const [id, s] of this.strips) {
      const channel = city.channels.get(id)
      const gain = city.gain(id)
      const want = !channel ? 0 : sound.on ? Math.max(sound.level(id), 0.6 * clamp(channel.activity(clock.ms)) * gain) : clamp(channel.activity(clock.ms)) * gain
      // Up at once, down slowly: the way a needle reads.
      s.level = want > s.level ? s.level + (want - s.level) * Math.min(1, dt * 18) : s.level + (want - s.level) * Math.min(1, dt * 4)
      const v = clamp(s.level).toFixed(3)
      if (s.meter.style.getPropertyValue('--l') !== v) s.meter.style.setProperty('--l', v)
    }
  }
}
