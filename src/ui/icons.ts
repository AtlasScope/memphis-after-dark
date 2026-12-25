/** Icons drawn for this desk on a 20 unit grid: hairline strokes, square ends, nothing filled that is not a lamp. */
import { s } from './dom'

const PATHS = {
  play: '<path class="solid" d="M6 3.6v12.8L16.4 10z"/>',
  pause: '<path class="solid" d="M5.5 4h3v12h-3zM11.5 4h3v12h-3z"/>',
  back: '<path d="M12.5 4.5 7 10l5.5 5.5"/>',
  forth: '<path d="M7.5 4.5 13 10l-5.5 5.5"/>',
  close: '<path d="m5 5 10 10M15 5 5 15"/>',
  soundOn: '<path d="M3 7.8h2.9L10 4.4v11.2l-4.1-3.4H3z"/><path d="M12.6 7.3a4 4 0 0 1 0 5.4M14.9 5a7.2 7.2 0 0 1 0 10"/>',
  soundOff: '<path d="M3 7.8h2.9L10 4.4v11.2l-4.1-3.4H3z"/><path d="m13 7.8 4.4 4.4M17.4 7.8 13 12.2"/>',
  share: '<path d="M10 12.5v-9M6.6 6.6 10 3.2l3.4 3.4"/><path d="M6 9H4v7.5h12V9h-2"/>',
  photo: '<path d="M2.5 6h3.4l1.3-2h5.6l1.3 2h3.4v10h-15z"/><circle cx="10" cy="10.8" r="3"/>',
  about: '<circle cx="10" cy="10" r="7.2"/><path d="M10 9.2v4.6"/><path class="dot" d="M10 6.2v.9"/>',
  more: '<path class="dot" d="M4.5 10h.01M10 10h.01M15.5 10h.01"/>',
  film: '<path d="M3 4.5h14v11H3zM6.2 4.5v11M13.8 4.5v11"/><path d="M3 8.2h3.2M3 11.8h3.2M13.8 8.2H17M13.8 11.8H17"/>',
  desk: '<path d="M5 3v14M10 3v14M15 3v14"/><path class="solid" d="M3.2 11h3.6v2.6H3.2zM8.2 5.4h3.6V8H8.2zM13.2 8.8h3.6v2.6h-3.6z"/>',
  scenario: '<path d="M4 3.5h12v13H4zM4 7.5h12"/><path d="M6.8 10.5h6.4M6.8 13.2h4.2"/>',
  place: '<path d="M10 17s-5-4.7-5-8.8a5 5 0 0 1 10 0C15 12.300 10 17 10 17z"/><circle cx="10" cy="8.1" r="1.7"/>',
  stand: '<circle cx="10" cy="4.4" r="1.7"/><path d="M10 7v5.200M7 8.600h6M10 12.200 7.600 17M10 12.200 12.400 17"/>',
  follow: '<path d="M3 13.500h9.500M9.500 10.200l3.300 3.300-3.300 3.300"/><path d="M8.500 6.500H17M14 3.200l3.300 3.300L14 9.800"/>',
  read: '<path d="M4.500 3.500h11v13h-11zM7.500 7.200h5M7.500 10h5M7.500 12.800h3"/>',
  check: '<path d="m4.500 10.500 3.600 3.600 7.400-8.200"/>',
  grip: '<path d="M4 7.500h12M4 12.500h12"/>',
} as const

export type IconName = keyof typeof PATHS

export function icon(name: IconName): SVGSVGElement {
  const node = s('svg', { viewBox: '0 0 20 20', class: 'icon', 'aria-hidden': 'true', focusable: 'false' })
  node.innerHTML = PATHS[name]
  return node
}

/** Swaps the picture inside an icon that stays in place. */
export function setIcon(node: SVGSVGElement, name: IconName): void {
  if (node.dataset['name'] === name) return
  node.dataset['name'] = name
  node.innerHTML = PATHS[name]
}
