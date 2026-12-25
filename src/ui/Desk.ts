/** The desk: six channel strips, the readings of the one that is picked, and the sends between them. */
import { clamp } from '../core/math'
import { CHANNELS, type Basis, type ChannelId, type Happening, type Reading } from '../city/types'
import { PARTS } from '../sound/types'
import { fill, h, setAttr, setText, tag } from './dom'
import type { Panel } from './Dock'
import { BASIS, fromNow, grounds, house, splitValue, tied, timeText } from './format'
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
/** Starlight, for what belongs to no channel. */
export const SKY = '#b9c6dc'

const decibels = (v: number): string => {
  if (v < 0.004) return 'Silent'
  const db = 20 * Math.log10(v)
  return Math.abs(db) < 0.25 ? 'Unity' : `${db > 0 ? 'Plus' : 'Minus'} ${Math.abs(db).toFixed(0)} decibels`
}

/** Four small signs, so that nobody takes a computed number for a measured one. */
export const sign = (basis: Basis): HTMLElement => {
  // Data files are not checked by the compiler; whatever they say, nothing here may pass for a measurement by mistake.
  const known = basis in BASIS ? basis : 'reconstructed'
  const { word, meaning } = BASIS[known]
  return h('i', { class: `basis ${known}`, title: `${word}. ${meaning}` }, h('span', { class: 'sr' }, word))
}

/** The same sign with its word beside it, for where nobody would think of waiting for a tooltip. */
export const signed = (basis: Basis): HTMLElement => {
  const known = basis in BASIS ? basis : 'reconstructed'
  const { word, meaning } = BASIS[known]
  return h('span', { class: 'kind', title: meaning }, h('i', { class: `basis ${known}`, 'aria-hidden': 'true' }), word)
}

interface Strip {
  root: HTMLElement
  figure: HTMLElement
  /** What is counted, and the rest of the unit on a line of its own: "vehicles", "an hour". Low screens have room for the rest only. */
  thing: HTMLElement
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
  private picked: ChannelId | 'sky' = 'river'
  /** What comes in from outside the six systems: one line under the strips, with a switch instead of a fader. */
  private aux = {
    root: h('div', { class: 'aux', hidden: true }),
    name: h('button', { class: 'scribble', 'aria-pressed': 'false' }, 'Sky'),
    figure: h('b'),
    text: h('span'),
    /** The last word keeps the sign of the basis at its side. */
    last: h('span', { class: 'last' }),
    key: h('button', { class: 'key lamp' }, h('span', {}, 'Make ', h('span', { class: 'sr' }, 'the satellites '), 'visible')),
  }
  private sky: Reading[] = []
  private skyAt = NaN
  private detail = h('section', { class: 'detail', 'aria-live': 'off' })
  private sends = h('ol', { class: 'sends' })
  private sendsNote = h('p', { class: 'quiet' }, 'Nothing is being passed on right now. Close a bridge or raise the river and see what follows.')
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
    const { aux } = this
    aux.root.style.setProperty('--c', SKY)
    aux.name.setAttribute('aria-label', 'Sky, readings')
    aux.name.addEventListener('click', () => this.pick('sky'))
    aux.key.addEventListener('click', () => host.session.showSatellites(!host.session.satellites))
    aux.root.append(
      aux.name,
      h('button', { class: 'aux-value', tabindex: -1, 'aria-hidden': 'true', onclick: () => this.pick('sky') }, aux.figure, ' ', aux.text, ' ', aux.last),
      aux.key,
    )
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
      aux.root,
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
    const thing = h('i')
    const unit = h('span')
    const mark = h('span', { class: 'mark' })
    const solo = h('button', { class: 'square solo', 'aria-pressed': 'false', onclick: () => this.alone(id) }, 'Solo')
    const mute = h('button', { class: 'square mute', 'aria-pressed': 'false', onclick: () => city.setMuted(id, !city.muted.has(id)) }, 'Mute')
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
      h('button', { class: 'strip-value', tabindex: -1, 'aria-hidden': 'true', onclick: () => this.pick(id) }, figure, h('span', { class: 'unit' }, thing, unit), mark),
      h('div', { class: 'strip-keys' }, solo, mute),
      h('div', { class: 'strip-fader' }, fader.root, meter),
      name,
    )
    return { root, figure, thing, unit, mark, solo, mute, fader, meter, name, level: 0, basis: null }
  }

  /** Only this channel, with its readings; pressed again, the full mix. */
  private alone(id: ChannelId): void {
    const { city } = this.host.session
    const on = city.solo !== id
    city.setSolo(on ? id : null)
    if (on) this.pick(id)
  }

  pick(id: ChannelId | 'sky'): void {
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
      setAttr(s.solo, 'aria-label', `Solo ${name}`)
      setAttr(s.solo, 'title', city.solo === id ? 'Back to the full mix' : `Show only ${name.toLowerCase()}`)
      setAttr(s.mute, 'aria-pressed', String(city.muted.has(id)))
      setAttr(s.mute, 'aria-label', `Mute ${name}`)
      setAttr(s.mute, 'title', city.muted.has(id) ? `Bring ${name.toLowerCase()} back` : `Take ${name.toLowerCase()} out`)
      s.fader.label(`${name} level`)
      if (!s.fader.held) s.fader.show(city.faders[id])
      s.root.classList.toggle('out', !!city.solo && city.solo !== id)
      s.root.classList.toggle('silent', city.muted.has(id) && city.solo !== id)
    }
    const { satellites } = this.host.session
    const { aux } = this
    aux.root.hidden = satellites === null
    if (satellites === null && this.picked === 'sky') this.picked = 'river'
    setAttr(aux.name, 'aria-pressed', String(this.picked === 'sky'))
    setAttr(aux.key, 'aria-pressed', String(!!satellites))
    setAttr(aux.key, 'title', satellites ? 'Back to what the eye sees' : 'Lift the satellites out of the glow of the city')
    const { sound } = this.host
    setAttr(this.soundKey, 'aria-pressed', String(sound.on))
    this.master.classList.toggle('off', !sound.on)
    if (!this.volume.held) this.volume.show(sound.volume)
    if (!this.place.held) this.place.show(sound.balance)
    this.detailFor = ''
  }

  refresh(): void {
    const { session } = this.host
    for (const [id, s] of this.strips) {
      const first = session.readings(id)[0]
      const v = first ? splitValue(first.value) : { figure: '\u2013', unit: 'no signal' }
      setText(s.figure, v.figure)
      const [, thing = '', unit = v.unit] = /^(\S+) (an? \S+)$/u.exec(v.unit) ?? []
      setText(s.thing, thing)
      setText(s.unit, unit)
      s.figure.classList.toggle('long', v.figure.length > 5)
      const basis = first?.basis ?? null
      if (basis !== s.basis) {
        s.basis = basis
        fill(s.mark, basis && sign(basis))
      }
    }
    this.lookUp()
    this.read()
    // Happenings are looked up again when the clock has moved on, not on every tick.
    if (!(Math.abs(session.clock.ms - this.sendsAt) < 45000)) this.feed()
  }

  /** The sky is asked once a second: it counts some hundred satellites for the answer. */
  private lookUp(): void {
    const { session } = this.host
    const now = performance.now()
    if (session.satellites === null || now - this.skyAt < 1000) return
    this.skyAt = now
    this.sky = session.skyReadings()
    const first = this.sky[0]
    if (!first) return
    // A number with its words, or for a year without satellites the words alone.
    const counted = /^[\d,]+$/u.test(first.value)
    setText(this.aux.figure, counted ? first.value : '')
    const words = (counted ? first.label : `${first.label}: ${first.value}`).split(' ')
    const last = words.pop()
    setText(this.aux.text, words.join(' '))
    fill(this.aux.last, last, sign(first.basis))
  }

  /** Name and color of what is picked, and what it plays or how to read it. */
  private get heading(): { name: string; color: string; closing?: string; part?: { instrument: string; plays: string } } | null {
    const { picked } = this
    if (picked === 'sky')
      return {
        name: 'Sky',
        color: SKY,
        closing:
          'From December 21 to 27, 2026 every satellite stands where its orbit puts it; at other times the pattern is typical. Few are bright enough for the eye. Made visible, those in sunlight are white and those in the shadow of the Earth blue.',
      }
    const channel = this.host.session.city.channels.get(picked)
    return channel ? { name: channel.name, color: channel.color, part: PARTS[picked] } : null
  }

  private read(): void {
    const { picked, heading } = this
    if (!heading) {
      if (this.detailFor !== 'none') fill(this.detail, h('p', { class: 'quiet' }, 'Nothing reports on this channel yet.'))
      this.detailFor = 'none'
      return
    }
    const list = picked === 'sky' ? this.sky : this.host.session.readings(picked)
    const key = `${this.picked}|${list.map((r) => r.label + r.basis + (r.note ?? '')).join('|')}`
    if (key !== this.detailFor) {
      this.detailFor = key
      this.detail.style.setProperty('--c', heading.color)
      fill(
        this.detail,
        h('h3', {}, heading.name),
        h(
          'dl',
          {},
          ...list.map((r) =>
            h('div', {}, h('dt', {}, r.label), h('dd', {}, h('span', { class: 'value' }, house(r.value)), sign(r.basis)), h('dd', { class: 'why' }, tied(grounds(r.basis, r.note)))),
          ),
          heading.part ? h('div', {}, h('dt', {}, 'Instrument'), h('dd', {}, heading.part.instrument), h('dd', { class: 'why' }, heading.part.plays)) : null,
        ),
        heading.closing ? h('p', { class: 'quiet' }, heading.closing) : null,
      )
    } else {
      const values = this.detail.querySelectorAll('.value')
      list.forEach((r, i) => values[i] && setText(values[i], house(r.value)))
    }
  }

  private feed(): void {
    const { session } = this.host
    const now = session.clock.ms
    this.sendsAt = now
    const all = session.happenings(now - 3 * 3600000, now + 8 * 3600000)
    const on = all.filter((e) => e.ms <= now && (e.until ?? e.ms + 600000) > now)
    const next = all.filter((e) => e.ms > now).slice(0, 5)
    const past = all.filter((e) => e.ms <= now && !on.includes(e)).slice(-2)
    const shown = [...past, ...on, ...next].slice(0, 9)
    this.sendsNote.hidden = !!shown.length
    const key = shown.map((e) => `${e.id}${on.includes(e) ? '*' : ''}${e.title}${e.detail}`).join('|')
    if (key !== this.sendsFor) {
      this.sendsFor = key
      fill(this.sends, ...shown.map((e) => this.send(e, on.includes(e), e.ms <= now && !on.includes(e))))
    }
    this.sends.querySelectorAll('.ago').forEach((n, i) => {
      const e = shown[i]
      if (e) setText(n, on.includes(e) ? 'now' : fromNow(e.ms, now))
    })
  }

  private send(e: Happening, on: boolean, past: boolean): HTMLElement {
    const { city } = this.host.session
    const to = city.channels.get(e.channel)
    const from = e.from ? city.channels.get(e.from) : undefined
    const color = e.label === 'Sky' ? SKY : (to?.color ?? '#c4bdae')
    return h(
      'li',
      { class: `send ${on ? 'on' : ''} ${past ? 'past' : ''}` },
      h(
        'div',
        { class: 'send-route' },
        from && from !== to ? h('span', { class: 'from' }, tag(from.name, from.color), h('span', { class: 'sr' }, ' to ')) : null,
        tag(e.label ?? to?.name ?? e.channel, color),
        h(
          'button',
          { class: 'when', title: `Go to ${timeText(e.ms)}`, onclick: () => this.host.session.goTo(e.ms) },
          h('span', { class: 'ago' }),
          h('span', { class: 'sr' }, `, go to ${timeText(e.ms)}`),
        ),
      ),
      h('h4', {}, house(e.title), sign(e.basis)),
      h('p', {}, tied(house(e.detail))),
      e.view ? h('button', { class: 'link', onclick: () => this.onShow(e) }, 'Show me') : null,
    )
  }

  /** Meters follow the city, or the sound itself when it is on. */
  frame(dt: number): void {
    const { session, sound } = this.host
    for (const [id, s] of this.strips) {
      const busy = session.activity(id) * session.city.gain(id)
      const want = sound.on ? Math.max(sound.level(id), 0.6 * busy) : busy
      // Up at once, down slowly: the way a needle reads.
      s.level = want > s.level ? s.level + (want - s.level) * Math.min(1, dt * 18) : s.level + (want - s.level) * Math.min(1, dt * 4)
      const v = clamp(s.level).toFixed(3)
      if (s.meter.style.getPropertyValue('--l') !== v) s.meter.style.setProperty('--l', v)
    }
  }
}
