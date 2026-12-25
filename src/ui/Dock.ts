/**
 * The one place where panels open: beside the picture on wide screens, as a sheet that can be pulled up and down
 * on narrow ones. Panels do not block the picture, so they are not modal; Escape closes and focus goes back.
 */
import { clamp } from '../core/math'
import { h, setAttr, setText, uid } from './dom'
import { icon } from './icons'

export type PanelId = 'desk' | 'scenarios' | 'places' | 'time' | 'share' | 'more' | 'dossier'

export interface Panel {
  readonly id: PanelId
  readonly title: string
  readonly root: HTMLElement
  /** Small panels take only the height they need. */
  readonly small?: boolean
  /** Brings the contents up to date before they are shown. */
  enter(): void
  /** Called a few times a second while open. */
  refresh?(): void
  /** Called every frame while open, for meters. */
  frame?(dt: number): void
  leave?(): void
}

const NOTHING = { right: 0, bottom: 0 }

export class Dock {
  readonly root: HTMLElement
  open: Panel | null = null
  onChange: (open: PanelId | null) => void = () => {}
  private title = h('h2', { id: uid('dock'), tabindex: -1 })
  private body = h('div', { class: 'dock-body' })
  private grip: HTMLElement
  private panels = new Map<PanelId, Panel>()
  private opener: HTMLElement | null = null
  private pull: { y: number; height: number; t: number; speed: number } | null = null

  constructor(panels: readonly Panel[]) {
    for (const p of panels) this.panels.set(p.id, p)
    this.grip = h('div', { class: 'dock-grip', 'aria-hidden': 'true' }, h('i'))
    const head = h(
      'div',
      {
        class: 'dock-head',
        onpointerdown: (e: PointerEvent) => this.down(e),
        onpointermove: (e: PointerEvent) => this.drag(e),
        onpointerup: () => this.up(),
        onpointercancel: () => this.up(),
      },
      this.grip,
      this.title,
      h('button', { class: 'key icon-key', 'aria-label': 'Close', title: 'Close (Esc)', onclick: () => this.close() }, icon('close')),
    )
    this.root = h(
      'section',
      { class: 'dock', role: 'dialog', 'aria-modal': 'false', 'aria-labelledby': this.title.id, hidden: true, onkeydown: (e: KeyboardEvent) => this.key(e) },
      head,
      this.body,
    )
  }

  get(id: PanelId): Panel | undefined {
    return this.panels.get(id)
  }

  toggle(id: PanelId, opener?: HTMLElement | null): void {
    if (this.open?.id === id) this.close()
    else this.show(id, opener)
  }

  show(id: PanelId, opener: HTMLElement | null = document.activeElement as HTMLElement | null): void {
    const panel = this.panels.get(id)
    if (!panel) return
    this.open?.leave?.()
    if (!this.open || !this.root.contains(opener)) this.opener = opener === document.body ? null : opener
    this.open = panel
    setText(this.title, panel.title)
    panel.enter()
    this.body.replaceChildren(panel.root)
    this.body.scrollTop = 0
    this.root.hidden = false
    this.root.style.removeProperty('--sheet')
    setAttr(this.root, 'data-panel', id)
    this.root.classList.toggle('small', !!panel.small)
    this.onChange(id)
    // The next Tab leads into the panel and a screen reader starts at its name, however it was opened. The title shows no ring.
    this.title.focus({ preventScroll: true })
  }

  close(): void {
    if (!this.open) return
    const inside = this.root.contains(document.activeElement)
    this.open.leave?.()
    this.open = null
    this.root.hidden = true
    this.onChange(null)
    // Back to where the focus came from. A single key pressed over the picture came from nowhere.
    if (inside && this.opener?.isConnected) this.opener.focus({ preventScroll: true })
    else if (inside) (document.activeElement as HTMLElement | null)?.blur()
    this.opener = null
  }

  /** On a phone the sheet covers the place one asked to see, so it gets out of the way. */
  makeRoom(): void {
    if (this.isSheet) this.close()
  }

  /** What the open panel takes from the picture. Small panels float over it and take nothing. */
  cover(strip: HTMLElement): { right: number; bottom: number } {
    if (!this.open || this.open.small) return NOTHING
    if (this.isSheet) return { right: 0, bottom: this.root.offsetHeight + strip.offsetHeight }
    return { right: this.root.offsetWidth, bottom: 0 }
  }

  private get isSheet(): boolean {
    return !this.root.hidden && getComputedStyle(this.grip).display !== 'none'
  }

  private key(e: KeyboardEvent): void {
    if (e.key !== 'Escape' || e.defaultPrevented) return
    e.preventDefault()
    e.stopPropagation()
    this.close()
  }

  private down(e: PointerEvent): void {
    if (!this.isSheet || (e.target as HTMLElement).closest('button')) return
    this.pull = { y: e.clientY, height: this.root.offsetHeight, t: e.timeStamp, speed: 0 }
    ;(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId)
    this.root.classList.add('pulled')
  }

  private drag(e: PointerEvent): void {
    const p = this.pull
    if (!p) return
    const dt = Math.max(1, e.timeStamp - p.t)
    p.speed = p.speed * 0.6 + ((e.clientY - p.y) / dt) * 0.4
    p.height = clamp(p.height + p.y - e.clientY, 60, window.innerHeight * 0.9)
    p.y = e.clientY
    p.t = e.timeStamp
    this.root.style.setProperty('--sheet', `${p.height}px`)
  }

  private up(): void {
    const p = this.pull
    if (!p) return
    this.pull = null
    this.root.classList.remove('pulled')
    const share = (p.height - p.speed * 160) / window.innerHeight
    if (share < 0.28) this.close()
    else this.root.style.setProperty('--sheet', share > 0.62 ? '84dvh' : '52dvh')
  }
}

/** A row of tabs over panes; arrow keys move between them. */
export function tabs(
  label: string,
  entries: readonly { id: string; name: string; pane: HTMLElement }[],
  onShow?: (id: string) => void,
): { root: HTMLElement; show: (id: string) => void } {
  const buttons = entries.map((t) => h('button', { class: 'key tab', role: 'tab', id: uid('tab'), 'aria-selected': 'false', tabindex: -1, onclick: () => show(t.id) }, t.name))
  const list = h('div', { class: 'tabs', role: 'tablist', 'aria-label': label, onkeydown: (e: KeyboardEvent) => key(e) }, ...buttons)
  entries.forEach((t, i) => {
    t.pane.id ||= uid('pane')
    setAttr(t.pane, 'role', 'tabpanel')
    setAttr(t.pane, 'aria-labelledby', buttons[i]!.id)
    setAttr(buttons[i]!, 'aria-controls', t.pane.id)
  })
  function show(id: string): void {
    entries.forEach((t, i) => {
      const on = t.id === id
      t.pane.hidden = !on
      setAttr(buttons[i]!, 'aria-selected', String(on))
      buttons[i]!.tabIndex = on ? 0 : -1
    })
    onShow?.(id)
  }
  function key(e: KeyboardEvent): void {
    const i = buttons.indexOf(document.activeElement as HTMLButtonElement)
    const by = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0
    if (i < 0 || !by) return
    const next = (i + by + entries.length) % entries.length
    show(entries[next]!.id)
    buttons[next]!.focus()
    e.preventDefault()
    e.stopPropagation()
  }
  return { root: h('div', { class: 'tabbed' }, list, ...entries.map((t) => t.pane)), show }
}
