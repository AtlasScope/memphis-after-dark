/** Single keys for the desk. They stay out of the way of typing, of browser shortcuts and of the camera's keys. */
import { recall, remember } from '../app/prefs'
import { isTyping } from './dom'

export type KeyMap = Readonly<Record<string, (e: KeyboardEvent) => void>>

/** Keys that press the control they are on and must not also reach the desk. */
const PRESSES = new Set([' ', 'Enter'])

/**
 * Whether letters, digits and signs act at once, without Control or Command. Speech input types whole words of them, and
 * an unsteady hand hits them by accident, so they can be switched off; Space, Escape and the arrows stay.
 */
let single = recall('keys') !== 'off'

export const singleKeys = (): boolean => single

export function setSingleKeys(on: boolean): void {
  single = on
  remember('keys', on ? null : 'off')
}

export function listen(map: KeyMap, enabled: () => boolean): void {
  // Caught on the way down, so that the camera does not hear them either.
  window.addEventListener(
    'keydown',
    (e) => {
      if (!single && e.key.length === 1 && e.key !== ' ' && !e.ctrlKey && !e.metaKey && !e.altKey && !isTyping(e.target)) e.stopImmediatePropagation()
    },
    { capture: true },
  )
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
