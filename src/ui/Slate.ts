/**
 * Top left: the name of the piece while it opens, and afterwards only what is out of the ordinary, each with the
 * one key that undoes it.
 */
import type { ChannelId } from '../city/types'
import { TONIGHT } from '../app/Session'
import { fill, h, setAttr, setText } from './dom'
import { longDate, timeText } from './format'
import type { Host } from './host'
import { slateLine } from './Scenarios'

export class Slate {
  readonly root: HTMLElement
  crediting = false
  private name = h('h1', {}, 'Memphis After Dark')
  private when = h('p', { class: 'slate-when' })
  private wait = h('p', { class: 'slate-wait' }, 'The first visit takes a little longer.')
  private scene = h('div', { class: 'slate-line slate-scene', hidden: true })
  private sceneText = h('p')
  private sceneWhen = h('span', { class: 'quiet' })
  private solo = h('div', { class: 'slate-line slate-solo', hidden: true })
  private soloText = h('p')
  private soloed: ChannelId | null = null
  /** The picture shows more than the eye would see, and says so. */
  private lifted = h('div', { class: 'slate-line slate-solo', hidden: true, style: '--c:#b9c6dc' })
  private liftedText = h('p', {}, 'Satellites made visible')
  private key = ''

  constructor(private host: Host) {
    const { session } = host
    this.scene.append(this.sceneText, h('div', { class: 'slate-foot' }, this.sceneWhen, h('button', { class: 'link', onclick: () => session.backToTonight() }, 'Back to tonight')))
    this.solo.append(this.soloText, h('button', { class: 'link', onclick: () => session.city.setSolo(null) }, 'Full mix'))
    this.lifted.append(this.liftedText, h('button', { class: 'link', onclick: () => session.showSatellites(false) }, 'As the eye sees it'))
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
  }

  refresh(): void {
    const { session } = this.host
    const { clock, city, scenario } = session
    setText(this.when, `${timeText(clock.ms)}, ${longDate(clock.ms)}`)
    const changed = Object.keys(session.byHand).length > 0
    const key = `${session.away}|${scenario.id}|${changed}`
    if (key !== this.key) {
      this.key = key
      this.scene.hidden = !session.away
      if (scenario !== TONIGHT) slateLine(scenario, this.sceneText)
      else fill(this.sceneText, h('b', {}, changed ? 'Levers changed' : 'Another day'))
    }
    if (session.away) setText(this.sceneWhen, longDate(clock.ms) + (scenario !== TONIGHT && changed ? ', levers changed' : ''))
    this.lifted.hidden = !session.satellites
    if (session.satellites) setText(this.liftedText, session.skyClosed ? 'Satellites made visible, but clouds hide them' : 'Satellites made visible')
    if (city.solo !== this.soloed) {
      this.soloed = city.solo
      this.solo.hidden = !city.solo
      const channel = city.solo ? city.channels.get(city.solo) : undefined
      if (city.solo) {
        setText(this.soloText, `${channel?.name ?? city.solo} alone`)
        setAttr(this.solo, 'style', `--c:${channel?.color ?? '#c4bdae'}`)
      }
    }
  }
}
