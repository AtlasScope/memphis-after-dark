/** Where to go, what to ride along with, and what has been found on the way. */
import { DISCOVERIES } from '../city/discoveries'
import { PLACES, PLACE_KINDS, type Place, type PlaceKind } from '../city/places'
import type { Followable } from '../world/World'
import { fill, h, setAttr, setText } from './dom'
import { tabs, type Panel } from './Dock'
import type { Finds } from './Finds'
import type { Host } from './host'
import { icon } from './icons'
import { sign } from './Desk'
import { mph } from './format'

const KINDS = Object.keys(PLACE_KINDS) as PlaceKind[]

export class Places implements Panel {
  readonly id = 'places'
  readonly title = 'Places'
  readonly root: HTMLElement
  onPlace: (p: Place) => void = () => {}
  onStand: (p: Place) => void = () => {}
  onFollow: (f: Followable) => void = () => {}
  private rides = h('ul', { class: 'rides' })
  private ridesNote = h('p', { class: 'quiet' })
  private found = h('ul', { class: 'finds' })
  private foundNote = h('p', { class: 'quiet' })
  private ridesFor = ''
  private speeds: { f: Followable; node: HTMLElement }[] = []
  private view: { root: HTMLElement; show: (id: string) => void }
  private half = 'places'

  constructor(
    private host: Host,
    private finds: Finds,
  ) {
    const places = h('div', { class: 'places' })
    for (const kind of KINDS) places.append(h('h3', {}, PLACE_KINDS[kind]), h('ul', {}, ...PLACES.filter((p) => p.kind === kind).map((p) => this.place(p))))
    this.view = tabs(
      'Places, follow and found',
      [
        { id: 'places', name: 'Places', pane: places },
        { id: 'follow', name: 'Follow', pane: h('div', {}, this.ridesNote, this.rides) },
        { id: 'found', name: 'Found', pane: h('div', {}, this.foundNote, this.found) },
      ],
      (id) => {
        this.half = id
        this.refresh()
      },
    )
    this.root = this.view.root
    this.view.show('places')
  }

  show(half: 'places' | 'follow' | 'found'): void {
    this.view.show(half)
  }

  private place(p: Place): HTMLElement {
    return h(
      'li',
      { class: 'place' },
      h('button', { class: 'place-go', onclick: () => this.onPlace(p) }, h('b', {}, p.name), h('span', {}, p.line)),
      p.stand ? h('button', { class: 'key icon-key', 'aria-label': `Stand at ${p.name}`, title: 'Stand here', onclick: () => this.onStand(p) }, icon('stand')) : null,
    )
  }

  enter(): void {
    this.ridesFor = ''
    this.refresh()
  }

  refresh(): void {
    if (this.half === 'follow') this.ride()
    if (this.half === 'found') this.collect()
  }

  private ride(): void {
    const { session } = this.host
    const list = session.followables().slice(0, 40)
    const key = list.map((f) => f.id).join('|') + (session.rig.following?.id ?? '')
    setText(this.ridesNote, list.length ? 'Ride along with anything that moves. Drag to look around while you do.' : 'Nothing to ride with at this hour. Try another time of day.')
    if (key !== this.ridesFor) {
      this.ridesFor = key
      this.speeds = []
      fill(
        this.rides,
        ...list.map((f) => {
          const speed = h('span', { class: 'speed' })
          this.speeds.push({ f, node: speed })
          const channel = session.city.channels.get(f.channel)
          const on = session.rig.following?.id === f.id
          return h(
            'li',
            { style: `--c:${channel?.color ?? '#c4bdae'}` },
            h('button', { class: 'ride', 'aria-pressed': String(on), onclick: () => this.onFollow(f) }, h('b', {}, f.title, sign(f.basis)), h('span', {}, f.detail), speed),
          )
        }),
      )
    }
    for (const { f, node } of this.speeds) {
      const p = f.pose(session.clock.ms)
      setText(node, p ? `${Math.round(mph(Math.abs(p.speed)))} mph` : '')
    }
  }

  private collect(): void {
    const { found } = this.finds
    setText(
      this.foundNote,
      found.size
        ? `${found.size} of ${DISCOVERIES.length} found. The rest say roughly where to look.`
        : 'Small true things are waiting around the city, some only at the right hour or river level.',
    )
    fill(
      this.found,
      ...DISCOVERIES.toSorted((a, b) => Number(found.has(b.id)) - Number(found.has(a.id))).map((d) =>
        found.has(d.id)
          ? h(
              'li',
              { class: 'find' },
              h('h4', {}, d.title),
              h('p', {}, d.text),
              h('p', { class: 'sources' }, h('a', { href: d.source.url, target: '_blank', rel: 'noopener' }, d.source.name)),
            )
          : h('li', { class: 'find open' }, h('p', {}, `Look ${d.hint ?? 'around the city'}.`)),
      ),
    )
    setAttr(this.found, 'aria-label', 'Discoveries')
  }
}
