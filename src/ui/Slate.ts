/**
 * Top left: the name of the piece while it opens, and afterwards only what is out of the ordinary, each with the
 * one key that undoes it.
 */
import type { ChannelId } from '../city/types'
import { TONIGHT } from '../app/Session'
import { fill, h, setText, tag } from './dom'
import { SKY } from './Desk'
import { longDate, timeText } from './format'
import type { Host } from './host'
import { kindSign } from './Scenarios'
import { TRACKS } from './tapeModel'

export class Slate {
  readonly root: HTMLElement
  crediting = false
  private name = h('h1', {}, 'Memphis After Dark')
  private when = h('p', { class: 'slate-when' })
  private wait = h('p', { class: 'slate-wait' }, 'The first visit takes a little longer.')
  private scene = h('div', { class: 'slate-line slate-scene', hidden: true })
  private sceneText = h('p')
  private sceneWhen = h('span', { class: 'quiet' })
  private solo = h('div', { class: 'slate-line', hidden: true })
  private soloText = h('p')
  private soloed: ChannelId | null = null
  /** The picture shows more than the eye would see, and says so for as long as it does. */
  private lifted = h('div', { class: 'slate-line slate-sky', hidden: true })
  private liftedText = h('span', {}, 'Satellites made visible')
  private key = ''

  constructor(private host: Host) {
    const { session } = host
    this.scene.append(this.sceneText, this.sceneWhen, h('button', { class: 'link', onclick: () => session.backToTonight() }, 'Back to tonight'))
    this.solo.append(this.soloText, h('button', { class: 'link', onclick: () => session.city.setSolo(null) }, 'Full mix'))
    this.lifted.append(h('p', {}, tag('Sky', SKY), ' ', this.liftedText), h('button', { class: 'link', onclick: () => session.showSatellites(false) }, 'As the eye sees it'))
    this.root = h('header', { class: 'slate' }, h('div', { class: 'slate-title' }, this.name, this.when, this.wait), this.scene, this.solo, this.lifted)
  }

  /** The city is there: nothing left to wait for. */
  ready(): void {
    this.wait.remove()
  }

  /** The opening credit: on for the first seconds, then never in the way again. */
  credit(on: boolean): void {
    this.crediting = on
    this.root.classList.toggle('credit', on)
    this.refresh()
  }

  refresh(): void {
    const { session } = this.host
    const { clock, city, scenario } = session
    setText(this.when, `${timeText(clock.ms)}, ${longDate(clock.ms)}`)
    const changed = Object.keys(session.byHand).length > 0
    const date = longDate(clock.ms)
    // On paper stands what makes this evening another one: the event, the day, or only what was moved.
    const elsewhere = session.elsewhere
    const key = `${session.away}|${scenario.id}|${changed}|${elsewhere ? date : ''}|${this.crediting}`
    if (key !== this.key) {
      this.key = key
      // While the credit names the day, a plate with nothing but the day can wait.
      this.scene.hidden = !session.away || (this.crediting && scenario === TONIGHT && elsewhere && !changed)
      if (scenario !== TONIGHT) fill(this.sceneText, tag(scenario.title), ' ', kindSign(scenario.kind))
      else fill(this.sceneText, tag(elsewhere ? date : 'Levers changed'))
      const more = [scenario === TONIGHT ? '' : date, changed && (elsewhere || scenario !== TONIGHT) ? 'levers changed' : ''].filter(Boolean).join(', ')
      setText(this.sceneWhen, more)
      this.sceneWhen.hidden = !more
    }
    this.lifted.hidden = !session.satellites
    if (session.satellites) setText(this.liftedText, session.skyClosed ? 'Satellites made visible, but clouds hide them' : 'Satellites made visible')
    if (city.solo !== this.soloed) {
      this.soloed = city.solo
      this.solo.hidden = !city.solo
      const channel = city.solo ? city.channels.get(city.solo) : undefined
      if (city.solo) fill(this.soloText, tag(channel?.name ?? TRACKS[city.solo].name, channel?.color ?? TRACKS[city.solo].color), ' ', h('span', {}, 'alone'))
    }
  }
}
