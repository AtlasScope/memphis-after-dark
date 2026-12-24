/** Single keys for the desk. They stay out of the way of typing, of browser shortcuts and of the camera's keys. */
import { isTyping } from './dom'

export type KeyMap = Readonly<Record<string, (e: KeyboardEvent) => void>>

/** Keys that press the control they are on and must not also reach the desk. */
const PRESSES = new Set([' ', 'Enter'])

export function listen(map: KeyMap, enabled: () => boolean): void {
  window.addEventListener('keydown', (e) => {
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || !enabled() || isTyping(e.target)) return
    const target = e.target as HTMLElement | null
    if (PRESSES.has(e.key) && target?.closest('button, a, summary, [role=slider], [role=switch]')) return
    const f = map[e.key] ?? map[e.key.toLowerCase()]
    if (!f) return
    f(e)
    e.preventDefault()
  })
}
