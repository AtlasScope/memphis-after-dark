/** Where to go, what to ride along with, and what has been found on the way. */
import { PLACES, PLACE_KINDS, type Place, type PlaceKind } from '../city/places'
import { AREAS, hintFor, type Area, type Discovery } from '../city/discoveries'
import { fold } from './controls'
import { fill, h, setText } from './dom'
import { tabs, type Panel } from './Dock'
import type { Finds } from './Finds'
import { tied } from './format'
import type { Host } from './host'
import { icon } from './icons'
import { Rides } from './Rides'

const KINDS = Object.keys(PLACE_KINDS) as PlaceKind[]

export class Places implements Panel {
  readonly id = 'places'
  readonly title = 'Places'
  readonly root: HTMLElement
  onPlace: (p: Place) => void = () => {}
  onStand: (p: Place) => void = () => {}
  onRead: () => void = () => {}
  readonly rides: Rides
  private found = h('div', { class: 'finds' })
  private foundNote = h('p', { class: 'quiet' })
  private foundFor = ''
  /** Parts of the city that are open in the list; at first the one the camera is over. */
  private areas: Set<Area> | null = null
  private view: { root: HTMLElement; show: (id: string) => void }
  private half = 'places'
  private modelled: { place: Place; item: HTMLElement }[] = []

  constructor(
    private host: Host,
    private finds: Finds,
  ) {
    this.rides = new Rides(host)
    const places = h('div', { class: 'places' })
    for (const kind of KINDS) places.append(h('h3', {}, PLACE_KINDS[kind]), h('ul', {}, ...PLACES.filter((p) => p.kind === kind).map((p) => this.place(p))))
    this.view = tabs(
      'Places, follow and found',
      [
        { id: 'places', name: 'Places', pane: places },
        { id: 'follow', name: 'Follow', pane: this.rides.root },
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

  /** The list of finds, open at the last one. */
  latest(): void {
    const d = this.finds.latest
    if (d) (this.areas ??= new Set()).add(d.area)
    this.foundFor = ''
    this.show('found')
    if (d) requestAnimationFrame(() => this.found.querySelector(`#find-${d.id}`)?.scrollIntoView({ block: 'nearest' }))
  }

  private place(p: Place): HTMLElement {
    const item = h(
      'li',
      { class: 'place' },
      h('button', { class: 'place-go', onclick: () => this.onPlace(p) }, h('b', {}, p.name), h('span', {}, tied(p.line))),
      p.stand ? h('button', { class: 'key icon-key', 'aria-label': `Stand at ${p.name}`, title: 'Stand here', onclick: () => this.onStand(p) }, icon('stand')) : null,
      p.dossier ? h('button', { class: 'key icon-key', 'aria-label': `The file on ${p.name}`, title: 'Read on', onclick: () => this.onRead() }, icon('read')) : null,
    )
    if (p.modelled) this.modelled.push({ place: p, item })
    return item
  }

  enter(): void {
    for (const { place, item } of this.modelled) item.hidden = !this.host.modelled(place.view.to[0], place.view.to[1])
    this.rides.enter()
    this.refresh()
  }

  refresh(): void {
    if (this.half === 'follow') this.rides.refresh()
    if (this.half === 'found') this.collect()
  }

  private collect(): void {
    const { found, offered } = this.finds
    const key = `${found.size} ${offered.length}`
    if (key === this.foundFor) return
    this.foundFor = key
    setText(
      this.foundNote,
      found.size
        ? `${found.size} of ${offered.length} found. The rest say roughly where to look.`
        : 'Small true things are waiting around the city, some only at the right hour or river level. Go close and stay for a moment.',
    )
    const open = (this.areas ??= new Set([this.around(offered)]))
    fill(
      this.found,
      ...(Object.keys(AREAS) as Area[]).map((area) => {
        const all = offered.filter((d) => d.area === area)
        const have = all.filter((d) => found.has(d.id))
        if (!all.length) return null
        const box = fold(
          AREAS[area],
          have.length ? `${have.length} of ${all.length}` : String(all.length),
          () => h('ul', {}, ...have.map((d) => this.find(d)), ...all.filter((d) => !found.has(d.id)).map((d) => h('li', { class: 'find open' }, h('p', {}, hintFor(d))))),
          open.has(area),
        )
        box.addEventListener('toggle', () => (box.open ? open.add(area) : open.delete(area)))
        return box
      }),
    )
  }

  private find(d: Discovery): HTMLElement {
    const links = [d.source, ...(d.more ?? [])].flatMap((s, i) => [i ? ', ' : null, h('a', { href: s.url, target: '_blank', rel: 'noopener' }, s.name)])
    return h('li', { class: 'find', id: `find-${d.id}` }, h('h3', {}, d.title), h('p', {}, tied(d.text)), h('p', { class: 'sources' }, ...links))
  }

  /** The part of the city the camera is over, by the nearest thing in it. */
  private around(list: readonly Discovery[]): Area {
    const { east, north } = this.host.session.rig.pose
    const far = (d: Discovery) => Math.hypot(d.east - east, d.north - north)
    return list.reduce((a, b) => (far(b) < far(a) ? b : a)).area
  }
}
