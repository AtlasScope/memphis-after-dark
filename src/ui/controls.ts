/** The desk's smaller controls: a row of keys where one is down, a switch, a drawn strip to drag along, and labels that make room for each other. */
import { clamp } from '../core/math'
import { h, setAttr } from './dom'

export interface Radios<T extends string> {
  root: HTMLElement
  show(value: T): void
}

/**
 * Keys of which exactly one is down. The arrow keys press as they go, except where a choice costs something: with `wait`
 * they only move, and Space or Enter presses.
 */
export function radios<T extends string>(
  label: string,
  options: readonly (readonly [value: T, text: string, title?: string])[],
  onPick: (value: T) => void,
  wait = false,
): Radios<T> {
  const keys = options.map(([value, text, title]) =>
    h('button', { class: 'key lamp', role: 'radio', 'aria-checked': 'false', tabindex: -1, title, onclick: () => pick(value) }, text),
  )
  const root = h('div', { class: 'radios', role: 'radiogroup', 'aria-label': label, onkeydown: (e: KeyboardEvent) => key(e) }, ...keys)
  let now: T | null = null
  function show(value: T): void {
    if (value === now) return
    now = value
    const any = options.some(([v]) => v === value)
    options.forEach(([v], i) => {
      setAttr(keys[i]!, 'aria-checked', String(v === value))
      keys[i]!.tabIndex = v === value || (!any && i === 0) ? 0 : -1
    })
  }
  function pick(value: T): void {
    show(value)
    onPick(value)
  }
  function key(e: KeyboardEvent): void {
    const by = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0
    const i = keys.indexOf(document.activeElement as HTMLButtonElement)
    if (!by || i < 0) return
    const next = (i + by + keys.length) % keys.length
    keys[next]!.focus()
    if (!wait) pick(options[next]![0])
    e.preventDefault()
    e.stopPropagation()
  }
  return { root, show }
}

export interface Switch {
  root: HTMLElement
  show(on: boolean): void
}

/** A two-position switch with both positions written out, so its state never depends on color. */
export function toggle(label: string, on: string, off: string, onFlip: (on: boolean) => void, note?: string): Switch {
  const state = h('span', { class: 'switch-state' })
  const button = h(
    'button',
    { class: 'switch', role: 'switch', 'aria-checked': 'false', onclick: () => onFlip(button.getAttribute('aria-checked') !== 'true') },
    // The space is for whoever hears it: "bridge I-40", not "bridgeI-40".
    h('span', { class: 'switch-name' }, label, note && ' ', note ? h('small', {}, note) : null),
    state,
    h('i', { class: 'switch-body', 'aria-hidden': 'true' }),
  )
  return {
    root: button,
    show(value) {
      setAttr(button, 'aria-checked', String(value))
      const text = value ? on : off
      if (state.textContent !== text) state.textContent = text
    },
  }
}

/** A heading that opens; what is under it is made when it is first asked for. */
export function fold(name: string, count: string | undefined, make: () => HTMLElement, open = false): HTMLDetailsElement {
  const box = h('details', { class: 'fold' }, h('summary', {}, name, count ? h('span', { class: 'quiet' }, count) : null))
  const show = () => {
    if (box.open && box.childElementCount < 2) box.append(make())
  }
  box.addEventListener('toggle', show)
  box.open = open
  show()
  return box
}

export interface Strip {
  root: HTMLElement
  canvas: HTMLCanvasElement
  /** Puts the amber line at a share of the width. */
  point(share: number): void
}

/** A drawn strip that is pressed, dragged or stepped like the tape. */
export function strip(label: string, o: { at: (share: number) => void; step: (by: number) => void; page: number }): Strip {
  const canvas = h('canvas', { 'aria-hidden': 'true' })
  const head = h('i', { class: 'chart-head', 'aria-hidden': 'true' })
  let held = false
  const go = (e: PointerEvent) => {
    const r = root.getBoundingClientRect()
    o.at(clamp((e.clientX - r.left) / r.width))
  }
  const root = h(
    'div',
    {
      class: 'chart',
      role: 'slider',
      tabindex: 0,
      'aria-label': label,
      onpointerdown: (e: PointerEvent) => {
        held = true
        root.setPointerCapture(e.pointerId)
        go(e)
      },
      onpointermove: (e: PointerEvent) => held && go(e),
      onpointerup: () => (held = false),
      onpointercancel: () => (held = false),
      onkeydown: (e: KeyboardEvent) => {
        const by: Record<string, number> = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -o.page, PageUp: o.page }
        if (e.ctrlKey || e.metaKey || e.altKey) return
        if (e.key in by) o.step(by[e.key]!)
        else if (e.key === 'Home') o.at(0)
        else if (e.key === 'End') o.at(1)
        else return
        e.preventDefault()
        e.stopPropagation()
      },
    },
    canvas,
    head,
  )
  return { root, canvas, point: (share) => (head.style.left = `${(share * 100).toFixed(2)}%`) }
}

/** Empties a canvas and makes it as fine as the screen; what is drawn on it is measured in CSS pixels. */
export function sharp(canvas: HTMLCanvasElement, width: number, height: number): CanvasRenderingContext2D | null {
  const dpr = Math.min(3, window.devicePixelRatio || 1)
  canvas.width = Math.round(width * dpr)
  canvas.height = Math.round(height * dpr)
  const c = canvas.getContext('2d')
  c?.scale(dpr, dpr)
  return c
}

/**
 * Moves labels apart along a line so that none are closer than `gap`, keeping their order and staying inside
 * [min, max]. Labels move as little as possible: crowded neighbours form a block centred on where they want to be.
 */
export function spread(wanted: readonly number[], gap: number, min: number, max: number): number[] {
  const order = wanted.map((_, i) => i).sort((a, b) => wanted[a]! - wanted[b]!)
  interface Block {
    items: number[]
    start: number
  }
  const blocks: Block[] = []
  const place = (items: number[]): number => {
    const mean = items.reduce((s, i, k) => s + wanted[i]! - k * gap, 0) / items.length
    return Math.max(min, Math.min(max - (items.length - 1) * gap, mean))
  }
  for (const i of order) {
    let block: Block = { items: [i], start: place([i]) }
    for (;;) {
      const before = blocks.at(-1)
      if (!before || before.start + before.items.length * gap <= block.start + 1e-9) break
      blocks.pop()
      const items = [...before.items, ...block.items]
      block = { items, start: place(items) }
    }
    blocks.push(block)
  }
  const out = Array.from<number>({ length: wanted.length })
  for (const b of blocks) b.items.forEach((i, k) => (out[i] = b.start + k * gap))
  return out
}

export interface Entry {
  /** What stands in the left column: a time, a level. */
  when: string
  label: string
  /** A few quiet words after the label. */
  note?: string
  /** What pressing it does, for a pointer that waits. */
  title?: string
  /** The notch it has on the tape: "sky", "city" or "event". */
  notch?: string
  run: () => void
}

/** A timetable: one row for each entry, figures in a column of their own, and the whole row to press. */
export function timetable(entries: readonly Entry[], ordered = true): HTMLElement {
  return h(
    ordered ? 'ol' : 'ul',
    { class: `timetable ${entries.some((e) => e.notch) ? 'notched' : ''} ${entries.some((e) => e.note) ? 'noted' : ''}` },
    ...entries.map((e) =>
      h(
        'li',
        {},
        h(
          'button',
          { class: 'entry', title: e.title, onclick: e.run },
          h('span', { class: 'when' }, e.when),
          e.notch ? h('i', { class: `notch ${e.notch}` }) : null,
          ' ',
          h('span', { class: 'what' }, e.label),
          ' ',
          e.note ? h('span', { class: 'quiet' }, e.note) : null,
        ),
      ),
    ),
  )
}
