/** A small plate that names what was tapped, tied to it by a hairline and moving with it. */
import { Vector3, type Ray } from 'three'
import { inDossier } from '../city/places'
import { clamp } from '../core/math'
import type { Followable, Pick } from '../world/World'
import { fill, h, tag } from './dom'
import { signed } from './Desk'
import { house, named, tied, unsigned } from './format'
import type { Host } from './host'

export class PickLabel {
  readonly root = h('section', { class: 'pick', 'aria-label': 'Selected', hidden: true })
  onFollow: (f: Followable) => void = () => {}
  onStand: (east: number, north: number, facing?: readonly [east: number, north: number]) => void = () => {}
  onNamed: (text: string) => void = () => {}
  onRead: () => void = () => {}
  private plate = h('div', { class: 'pick-plate' })
  private line = h('i', { class: 'pick-line' })
  private dot = h('i', { class: 'pick-dot' })
  private at = new Vector3()
  private follow: Followable | null = null
  private size = { w: 0, h: 0 }
  private last = { right: 0, bottom: 0 }

  constructor(private host: Host) {
    this.root.append(this.line, this.dot, this.plate)
  }

  get open(): boolean {
    return !this.root.hidden
  }

  /** A tap on the picture. `ground` is whether bare ground may answer too, with an offer to stand there. */
  tap(ray: Ray, touch: boolean, ground = true): void {
    const hit = this.host.pick(ray, touch)
    if (hit) this.name(hit, ray)
    else {
      const spot = ground && !this.open ? this.host.ground(ray) : null
      if (spot) this.ground(ray, spot)
      else this.close()
    }
  }

  /** A dry spot in front of a thing, on the side it was looked at from. */
  private before(p: Pick, ray: Ray): readonly [east: number, north: number] | null {
    const flat = Math.hypot(ray.direction.x, ray.direction.z)
    if (flat < 0.05) return null
    const back = clamp(p.distance * 0.3, 14, 70)
    for (const d of [back, back * 0.5, back * 1.6, 6]) {
      const [e, n] = [p.at.x - (ray.direction.x / flat) * d, -(p.at.z - (ray.direction.z / flat) * d)]
      if (this.host.dry(e, n)) return [e, n]
    }
    return null
  }

  private name(p: Pick, ray: Ray): void {
    this.at.copy(p.at)
    this.follow = p.follow ?? null
    const color = p.channel ? this.host.session.city.channels.get(p.channel)?.color : undefined
    const follow = p.follow
    const spot = follow ? null : this.before(p, ray)
    const facing = [p.at.x, -p.at.z] as const
    const about = unsigned(house(p.detail), p.basis)
    this.put(
      color,
      h('h2', {}, tag(named(p.title), color)),
      about ? h('p', {}, tied(about)) : null,
      // Some models say in a sentence how much of them is measured. That is worth more than a sign.
      p.basis ? h('p', { class: 'pick-why' }, p.basis.includes(' ') ? `${p.basis}.` : signed(p.basis)) : null,
      h(
        'div',
        { class: 'pick-keys' },
        follow ? h('button', { class: 'link', onclick: () => this.go(() => this.onFollow(follow)) }, 'Follow') : null,
        spot ? h('button', { class: 'link', onclick: () => this.go(() => this.onStand(...spot, facing)) }, 'Stand in front of it') : null,
        inDossier(...facing) ? h('button', { class: 'link', onclick: () => this.go(() => this.onRead()) }, 'Read on') : null,
      ),
    )
    this.onNamed(house([named(p.title), p.detail].filter(Boolean).join('. ')))
  }

  private ground(ray: Ray, spot: { east: number; north: number }): void {
    // Where on the ray the spot lies: enough to hang the plate on.
    const t = Math.hypot(spot.east - ray.origin.x, -spot.north - ray.origin.z) / Math.max(1e-6, Math.hypot(ray.direction.x, ray.direction.z))
    ray.at(t, this.at)
    this.follow = null
    this.put(undefined, h('div', { class: 'pick-keys' }, h('button', { class: 'link', onclick: () => this.go(() => this.onStand(spot.east, spot.north)) }, 'Stand here')))
  }

  private put(color: string | undefined, ...nodes: (Node | null)[]): void {
    fill(this.plate, ...nodes)
    this.root.style.setProperty('--c', color ?? '#cdaa66')
    this.plate.classList.toggle('bare', nodes.length < 2)
    this.root.hidden = false
    this.size = { w: this.plate.offsetWidth, h: this.plate.offsetHeight }
    this.frame()
  }

  private go(f: () => void): void {
    this.close()
    f()
  }

  close(): void {
    this.root.hidden = true
    this.follow = null
  }

  /**
   * Keeps the plate next to its thing and inside what is left of the window: beside it where there is room, above
   * it on a phone, never on top of it.
   */
  frame(cover: { right: number; bottom: number } = this.last): void {
    this.last = cover
    if (this.root.hidden) return
    const pose = this.follow?.pose(this.host.session.clock.ms)
    if (pose) this.at.set(pose.x, pose.y, pose.z)
    const p = this.host.project(this.at)
    const w = window.innerWidth - cover.right
    const hgt = window.innerHeight - cover.bottom
    if (!p || p.x < -40 || p.x > w + 40 || p.y < -40 || p.y > hgt + 40) {
      this.close()
      return
    }
    const { w: pw, h: ph } = this.size
    let x: number
    let y: number
    let ax: number
    let ay: number
    if (w < 700) {
      const above = p.y - 42 - ph > 10
      x = clamp(p.x - pw * 0.4, 10, Math.max(10, w - pw - 10))
      y = above ? p.y - 42 - ph : p.y + 42
      ax = clamp(p.x + 26, x, x + pw)
      ay = above ? y + ph : y
    } else {
      const right = p.x + 44 + pw + 12 < w
      x = clamp(right ? p.x + 44 : p.x - 44 - pw, 10, Math.max(10, w - pw - 10))
      y = clamp(p.y - 38 - ph / 2, 10, Math.max(10, hgt - ph - 150))
      ax = right ? x : x + pw
      ay = y + Math.min(22, ph / 2)
    }
    const dx = ax - p.x
    const dy = ay - p.y
    this.plate.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`
    this.dot.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px)`
    this.line.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px) rotate(${Math.atan2(dy, dx).toFixed(4)}rad) scaleX(${Math.hypot(dx, dy).toFixed(1)})`
  }
}
