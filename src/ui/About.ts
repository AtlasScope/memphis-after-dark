/** The sheet behind the desk: what is measured and what is computed, where it comes from, keys, and comfort settings. */
import { SOURCES } from '../app/sources'
import { TIERS } from '../app/tier'
import type { Tier } from '../render/quality'
import type { Basis } from '../city/types'
import { h } from './dom'
import { radios, toggle, type Radios, type Switch } from './controls'
import { sign } from './Desk'
import { BASIS } from './format'
import type { Host } from './host'
import { icon } from './icons'
import { setSingleKeys, singleKeys } from './keys'

const TIER_TEXT: Record<Tier, string> = { low: 'Light', medium: 'Medium', high: 'High', ultra: 'Highest' }

const KEYS: readonly (readonly [keys: string, does: string])[] = [
  ['Space', 'Play or pause'],
  ['J  K  L', 'Slower or backwards, pause, faster'],
  ['[  ]', 'Moment before, moment after'],
  [',  .', 'Five minutes back, five minutes on'],
  ['1 to 6', 'One system alone; the same key again brings the mix back'],
  ['0', 'The full mix'],
  ['B', 'Desk'],
  ['V', 'Scenarios and levers'],
  ['P', 'Places'],
  ['T', 'Date and time'],
  ['O', 'Opening film on or off'],
  ['H', 'Hide or show the controls'],
  ['M', 'Sound'],
  ['C', 'Copy link'],
  ['?', 'This sheet'],
  ['Esc', 'Close, or let go of what you follow'],
]

const BASES: readonly Basis[] = ['observed', 'live', 'reconstructed', 'simulated']

export class About {
  readonly root: HTMLDialogElement
  private tier: Radios<Tier | 'auto'>
  private calm: Switch
  private single: Switch
  onClose: () => void = () => {}

  constructor(
    private host: Host,
    /** Keys and gestures of the camera, as the rig describes them. */
    camera: readonly (readonly [string, string])[],
  ) {
    this.tier = radios('Picture quality', [['auto', 'Automatic'], ...TIERS.map((t) => [t, TIER_TEXT[t]] as const)], (v) => host.quality.choose(v === 'auto' ? null : v), true)
    this.calm = toggle('Reduced motion', 'On', 'Off', (on) => {
      host.calm = on
      this.calm.show(on)
    })
    this.single = toggle('Single keys', 'On', 'Off', (on) => {
      setSingleKeys(on)
      this.single.show(on)
    })
    const keys = (list: readonly (readonly [string, string])[]) =>
      h('dl', { class: 'keys' }, ...list.map(([k, does]) => h('div', {}, h('dt', {}, ...k.split('  ').map((x) => h('kbd', {}, x))), h('dd', {}, does))))
    this.root = h(
      'dialog',
      { class: 'about', 'aria-labelledby': 'about-title', onclose: () => this.onClose(), onclick: (e: MouseEvent) => e.target === this.root && this.close() },
      h(
        'div',
        { class: 'about-sheet' },
        h(
          'header',
          {},
          h('h2', { id: 'about-title', tabindex: -1 }, 'About this city'),
          h('button', { class: 'key icon-key', 'aria-label': 'Close', onclick: () => this.close() }, icon('close')),
        ),
        h(
          'div',
          { class: 'about-body', tabindex: 0 },
          h(
            'div',
            { class: 'about-columns' },
            h(
              'section',
              { class: 'lead' },
              h(
                'p',
                {},
                'Memphis made its name in two trades, music and moving things. Here the whole city runs on a mixing desk: river, rail, road, runway, power and rhythm, each a real system you can turn up, hear alone or take out, and watch what it does to the others.',
              ),
              h('p', {}, 'Every moment follows from its date, its hour and the levers on the desk. Wind back and you see the same boat at the same place.'),
            ),
            h(
              'section',
              {},
              h('h3', {}, 'What is real'),
              h('dl', { class: 'bases' }, ...BASES.map((b) => h('div', {}, h('dt', {}, sign(b), BASIS[b].word), h('dd', {}, BASIS[b].meaning)))),
              h(
                'p',
                {},
                'Ground, river bed and building heights are measured. The sun, the moon and the stars stand where they stood. The river is at its recorded level on any day that has a reading. Boats and aircraft follow real ones, recorded on a few chosen days, and pass at the same minute on every other date. Trains, cars and people are worked out from counts and timetables; no one you see is a real person being tracked.',
              ),
              h(
                'p',
                {},
                'The page talks to its own server only. The one exception is the scenario Right now: when you press it, your browser asks the National Weather Service and the U.S. Geological Survey how river and weather stand.',
              ),
            ),
            h('section', {}, h('h3', {}, 'Picture'), this.tier.root, h('p', { class: 'quiet' }, 'Another quality loads the city again, at the same place and moment.'), this.calm.root),
            h('section', {}, h('h3', {}, 'Camera'), keys(camera)),
            h(
              'section',
              {},
              h('h3', {}, 'Keys'),
              keys(KEYS),
              this.single.root,
              h('p', { class: 'quiet' }, 'Letters, digits and signs act at once. Switch them off if you speak to your computer or often hit a key by accident.'),
            ),
            ...SOURCES.map((g) =>
              h(
                'section',
                { class: 'credits' },
                h('h3', {}, g.title),
                h(
                  'ul',
                  {},
                  ...g.entries.map((s) => h('li', {}, h('a', { href: s.url, target: '_blank', rel: 'noopener' }, s.name), h('span', {}, `${s.gives}.`), h('small', {}, s.licence))),
                ),
              ),
            ),
            h(
              'section',
              {},
              h('h3', {}, 'Independence'),
              h(
                'p',
                {},
                'This is an independent portrait. It is not made by, for or with the places, teams and companies that appear in it; their names belong to them. The code can be read by anyone; the data keep the licenses named here.',
              ),
            ),
          ),
        ),
      ),
    )
  }

  show(): void {
    this.tier.show(this.host.quality.chosen ? this.host.quality.tier : 'auto')
    this.calm.show(this.host.calm)
    this.single.show(singleKeys())
    if (!this.root.open) this.root.showModal()
    this.root.querySelector<HTMLElement>('.about-body')!.scrollTop = 0
  }

  close(): void {
    if (this.root.open) this.root.close()
  }
}
