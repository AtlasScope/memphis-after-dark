/** Keeping a moment: a link that opens exactly this view, or a picture of it. */
import { recall, remember } from '../app/prefs'
import { h, setText } from './dom'
import type { Panel } from './Dock'
import { toggle, type Switch } from './controls'
import type { Host } from './host'
import { icon } from './icons'

export class Share implements Panel {
  readonly id = 'share'
  readonly title = 'Keep this moment'
  readonly small = true
  readonly root: HTMLElement
  /** Shows a short note to the visitor. */
  onNote: (text: string) => void = () => {}
  private field = h('input', { type: 'text', readonly: true, 'aria-label': 'Link to this view', class: 'link-field', onfocus: () => this.field.select() })
  private copyText = h('span', {}, 'Copy link')
  private caption: Switch
  private withCaption = recall('caption') !== '0'
  private busy = false
  private save: HTMLButtonElement

  constructor(private host: Host) {
    this.caption = toggle('Caption on the picture', 'On', 'Off', (on) => {
      this.withCaption = on
      remember('caption', on ? null : '0')
      this.caption.show(on)
    })
    this.save = h('button', { class: 'key wide', onclick: () => void this.photo() }, icon('photo'), h('span', {}, 'Save picture'))
    this.root = h(
      'div',
      { class: 'share' },
      h('p', { class: 'quiet' }, 'The link holds the view, the time, the speed and everything changed on the desk.'),
      h('div', { class: 'share-link' }, this.field, h('button', { class: 'key wide', onclick: () => void this.copy() }, icon('share'), this.copyText)),
      this.caption.root,
      this.save,
    )
  }

  enter(): void {
    this.field.value = this.host.link()
    setText(this.copyText, 'Copy link')
    this.caption.show(this.withCaption)
  }

  /** Copies the link; also used by the keyboard shortcut. */
  async copy(): Promise<void> {
    const url = this.host.link()
    this.field.value = url
    try {
      await navigator.clipboard.writeText(url)
      setText(this.copyText, 'Copied')
      this.onNote('Link copied. It opens this view at this moment.')
    } catch {
      // Without permission the text is at least selected, ready for the visitor's own copy command.
      this.field.focus()
      this.field.select()
      this.onNote('Copy the selected link with your keyboard or a long press.')
    }
  }

  async photo(): Promise<void> {
    if (this.busy) return
    this.busy = true
    this.save.disabled = true
    try {
      await this.host.photo({ scale: 2, caption: this.withCaption })
      this.onNote('Picture saved.')
    } catch (e) {
      console.error('photo', e)
      this.onNote('The picture could not be saved. Try again with a smaller window.')
    }
    this.busy = false
    this.save.disabled = false
  }
}
