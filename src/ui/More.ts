/** Everything that does not fit on a narrow transport, as one short list. */
import { h, setAttr, setText } from './dom'
import type { Panel } from './Dock'
import type { Host } from './host'
import { icon, type IconName } from './icons'

export class More implements Panel {
  readonly id = 'more'
  readonly title = 'More'
  readonly small = true
  readonly root: HTMLElement
  private film: { button: HTMLButtonElement; text: HTMLElement }
  private sound: { button: HTMLButtonElement; text: HTMLElement }

  constructor(
    private host: Host,
    act: { scenarios(): void; film(): void; sound(): void; share(): void; about(): void },
  ) {
    const item = (name: IconName, text: string, run: () => void) => {
      const label = h('span', {}, text)
      return { button: h('button', { class: 'more-item', onclick: run }, icon(name), label), text: label }
    }
    this.film = item('film', 'Film', act.film)
    this.sound = item('soundOff', 'Sound', act.sound)
    this.root = h(
      'div',
      { class: 'more' },
      item('scenario', 'Scenarios and levers', act.scenarios).button,
      this.film.button,
      this.sound.button,
      item('share', 'Keep this moment', act.share).button,
      item('about', 'About this city', act.about).button,
    )
  }

  enter(): void {
    this.sync()
  }

  sync(): void {
    const { session, sound } = this.host
    const filming = session.rig.mode === 'flight'
    setAttr(this.film.button, 'aria-pressed', String(filming))
    setText(this.film.text, filming ? 'Leave the film' : session.rig.flight.resumable ? 'Resume the film' : 'Play the film')
    setAttr(this.sound.button, 'aria-pressed', String(sound.on))
    setText(this.sound.text, sound.on ? 'Sound is on' : 'Sound is off')
  }
}
