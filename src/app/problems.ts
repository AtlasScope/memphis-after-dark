/** Plain messages for the moments when no picture can be shown. Everything else goes to the console only. */
import { fill, h } from '../ui/dom'

export interface Problem {
  title: string
  text: string
  /** Label and action of the one button that may help. */
  action?: { label: string; run: () => void }
}

export const NO_WEBGL: Problem = {
  title: 'This browser cannot draw the city',
  text: 'Memphis After Dark needs WebGL 2. It is part of every current browser, but it may be switched off: look for \u201chardware acceleration\u201d or \u201cgraphics acceleration\u201d in the settings, turn it on and open this page again.',
  action: { label: 'Try again', run: () => location.reload() },
}

export const LOST: Problem = {
  title: 'The graphics hardware stopped answering',
  text: 'That happens after sleep, or when other programs need the memory. Your place and time are kept in the address.',
  action: { label: 'Load again', run: () => location.reload() },
}

export const NOT_LOADED: Problem = {
  title: 'The city did not load',
  text: 'Some of its files could not be fetched. Check the connection and try again.',
  action: { label: 'Try again', run: () => location.reload() },
}

export const STOPPED: Problem = {
  title: 'The picture stopped',
  text: 'Something went wrong while drawing. Loading the page again usually helps.',
  action: { label: 'Load again', run: () => location.reload() },
}

/** Shows a message over the page and moves the focus to it. */
export function showProblem(p: Problem): void {
  let box = document.getElementById('problem')
  if (!box) {
    box = h('div', { id: 'problem', role: 'alertdialog', 'aria-labelledby': 'problem-title', 'aria-describedby': 'problem-text' })
    document.body.append(box)
  }
  const button = p.action ? h('button', { class: 'key', onclick: p.action.run }, p.action.label) : null
  fill(box, h('div', { class: 'problem-plate' }, h('h1', { id: 'problem-title' }, p.title), h('p', { id: 'problem-text' }, p.text), button))
  button?.focus()
}

export function hideProblem(): void {
  document.getElementById('problem')?.remove()
}
