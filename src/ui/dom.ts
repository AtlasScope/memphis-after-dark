/** Small typed helpers for building the interface without a framework. */
export type Child = Node | string | number | null | undefined | false
type Value = string | number | boolean | null | undefined | ((e: never) => void)

function apply(node: Element, props: Record<string, Value>): void {
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === null) continue
    if (typeof value === 'function') node.addEventListener(key.replace(/^on/u, ''), value as unknown as EventListener)
    else if (value === false && !key.startsWith('aria-')) continue
    else node.setAttribute(key, value === true && !key.startsWith('aria-') ? '' : String(value))
  }
}

/** Creates an element: `h('button', { class: 'key', onclick: f }, 'Solo')`. */
export function h<K extends keyof HTMLElementTagNameMap>(tag: K, props: Record<string, Value> = {}, ...children: Child[]): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag)
  if (tag === 'button' && !('type' in props)) node.setAttribute('type', 'button')
  apply(node, props)
  append(node, children)
  return node
}

/** A name on a length of paper tape, edged in the color of its system. */
export const tag = (text: string, color?: string): HTMLElement => h('span', { class: 'tag', style: color ? `--c:${color}` : undefined }, text)

const SVG = 'http://www.w3.org/2000/svg'
export function s<K extends keyof SVGElementTagNameMap>(tag: K, props: Record<string, Value> = {}, ...children: Child[]): SVGElementTagNameMap[K] {
  const node = document.createElementNS(SVG, tag)
  apply(node, props)
  append(node, children)
  return node
}

/** "I-40" stays in one piece at the end of a line: word joiners go round its hyphen. */
const glue = (text: string) => text.replace(/\b([IU])-(?=\d)/gu, '$1\u2060-\u2060')

function append(node: Node, children: readonly Child[]): void {
  for (const c of children) if (c !== null && c !== undefined && c !== false) node.appendChild(typeof c === 'object' ? c : document.createTextNode(glue(String(c))))
}

/** Replaces everything inside a node. */
export function fill(node: Element, ...children: Child[]): void {
  node.replaceChildren()
  append(node, children)
}

/** Sets text only when it differs, so nothing is laid out or announced twice. */
export function setText(node: Node, text: string): void {
  if (node.textContent !== text) node.textContent = text
}

export function setAttr(node: Element, name: string, value: string | null): void {
  if (value === null) {
    if (node.hasAttribute(name)) node.removeAttribute(name)
  } else if (node.getAttribute(name) !== value) node.setAttribute(name, value)
}

let serial = 0
export const uid = (prefix: string): string => `${prefix}-${++serial}`

/** Whether an event comes from a place where keys mean typing. */
export function isTyping(target: EventTarget | null): boolean {
  const t = target as HTMLElement | null
  return (
    !!t &&
    (t.isContentEditable || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || (t.tagName === 'INPUT' && !/^(checkbox|radio|button|range)$/u.test((t as HTMLInputElement).type)))
  )
}

/** Calls `f` at most once every `wait` milliseconds, and once more at the end. */
export function throttle(f: () => void, wait: number): () => void {
  let timer = 0
  let last = -Infinity
  return () => {
    const now = performance.now()
    if (timer) return
    const due = last + wait - now
    if (due <= 0) {
      last = now
      f()
    } else
      timer = window.setTimeout(() => {
        timer = 0
        last = performance.now()
        f()
      }, due)
  }
}
