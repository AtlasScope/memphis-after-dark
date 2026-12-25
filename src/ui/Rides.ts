/**
 * What can be ridden with right now, by system. A line keeps its place for as long as the list is open: trains and boats
 * change their rank from one second to the next, and nothing may jump away under a finger.
 */
import { CHANNELS, type ChannelId } from '../city/types'
import type { Followable } from '../world/World'
import { sign, SKY } from './Desk'
import { h, setAttr, setText, tag } from './dom'
import { curly, figure, house, mph, unpaced, unsigned } from './format'
import type { Host } from './host'

/** Lines of each system before somebody asks for the rest. Every system names the most telling ones first. */
const FIRST = 5

type Section = ChannelId | 'sky'
const SECTIONS: readonly Section[] = [...CHANNELS, 'sky']

/** Satellites belong to no channel, whatever the system that moves them says. */
const sectionOf = (f: Followable): Section => (f.gaze ? 'sky' : f.channel)

interface Line {
  f: Followable
  item: HTMLElement
  button: HTMLElement
  title: HTMLElement
  detail: HTMLElement
  speed: HTMLElement
}

interface Group {
  root: HTMLElement
  name: HTMLElement
  list: HTMLElement
  rest: HTMLElement
  lines: Map<string, Line>
  /** Somebody asked for all of them. */
  open: boolean
}

export class Rides {
  readonly root = h('div', { class: 'rides' })
  onFollow: (f: Followable) => void = () => {}
  private note = h('p', { class: 'quiet' })
  private groups: ReadonlyMap<Section, Group>
  private asked = -Infinity

  constructor(private host: Host) {
    this.groups = new Map(SECTIONS.map((id) => [id, this.group()]))
    this.root.append(this.note, ...[...this.groups.values()].map((g) => g.root))
  }

  private group(): Group {
    const name = tag('')
    const list = h('ul')
    const rest = h('button', { class: 'link rest', onclick: () => this.open(g) })
    const g: Group = { root: h('section', { hidden: true }, h('h3', {}, name), list, rest), name, list, rest, lines: new Map(), open: false }
    return g
  }

  /** Starts over, with the most telling first. */
  enter(): void {
    for (const g of this.groups.values()) {
      g.lines.clear()
      g.list.replaceChildren()
      g.open = false
    }
    this.asked = -Infinity
  }

  refresh(): void {
    const { session } = this.host
    const now = performance.now()
    if (now - this.asked > 1000) {
      this.asked = now
      this.take(session.followables())
    }
    const riding = session.rig.following?.id
    for (const g of this.groups.values()) {
      for (const l of g.lines.values()) {
        if (l.item.hidden) continue
        const p = l.f.pose(session.clock.ms)
        const v = p ? Math.round(mph(Math.abs(p.speed))) : 0
        setText(l.speed, v ? `${figure(v)} mph` : '')
        setAttr(l.button, 'aria-pressed', String(l.f.id === riding))
      }
    }
  }

  private take(all: readonly Followable[]): void {
    setText(this.note, all.length ? 'Ride along with anything that moves. Drag to look around while you do.' : 'Nothing to ride with at this hour. Try another time of day.')
    const here = new Set(all.map((f) => f.id))
    for (const [id, g] of this.groups) {
      const channel = id === 'sky' ? { name: 'Sky', color: SKY } : this.host.session.city.channels.get(id)
      setText(g.name, channel?.name ?? id)
      g.root.style.setProperty('--c', channel?.color ?? '#c4bdae')
      for (const [key, l] of g.lines)
        if (!here.has(key)) {
          l.item.remove()
          g.lines.delete(key)
        }
      for (const f of all) {
        if (sectionOf(f) !== id) continue
        const l = g.lines.get(f.id) ?? this.line(g, f)
        l.f = f
        setText(l.title, curly(f.title))
        setText(l.detail, unpaced(unsigned(house(f.detail), f.basis)))
      }
      this.fold(g)
    }
  }

  private line(g: Group, f: Followable): Line {
    const title = h('span')
    const detail = h('span')
    const speed = h('span', { class: 'speed' })
    const button = h('button', { class: 'ride', 'aria-pressed': 'false', onclick: () => this.onFollow(l.f) }, h('b', {}, title, sign(f.basis)), detail, speed)
    const l: Line = { f, item: h('li', {}, button), button, title, detail, speed }
    g.list.append(l.item)
    g.lines.set(f.id, l)
    return l
  }

  /** The first few lines of a system, and the one being ridden with. */
  private fold(g: Group): void {
    const riding = this.host.session.rig.following?.id
    // One line alone is not worth a button.
    const all = g.open || g.lines.size <= FIRST + 1
    let i = 0
    let away = 0
    for (const l of g.lines.values()) {
      const out = !all && i++ >= FIRST && l.f.id !== riding
      l.item.hidden = out
      if (out) away++
    }
    g.rest.hidden = !away
    setText(g.rest, `${figure(away)} more`)
    // Heard on its own, a number says nothing.
    setAttr(g.rest, 'aria-label', `${figure(away)} more, ${g.name.textContent}`)
    g.root.hidden = !g.lines.size
  }

  private open(g: Group): void {
    const next = [...g.lines.values()].find((l) => l.item.hidden)
    g.open = true
    this.fold(g)
    this.refresh()
    // The button has gone; the keyboard goes on with the first line that it brought.
    next?.button.focus()
  }
}
