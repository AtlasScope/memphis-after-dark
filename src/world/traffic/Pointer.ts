/** Tells who is under the pointer, and offers some of them to ride along with. */
import { Vector3, type Ray } from 'three'
import { TRIP, WINDOW } from '../../workers/traffic.core'
import { hash32 } from '../../core/random'
import type { Followable, Pick } from '../World'
import { STILL_TEXELS, TEXELS, type Bodies } from './Bodies'
import { BUS, type Buses, type Ride } from './Buses'
import type { Core } from './Core'
import { MODEL } from './fleet'
import { colorName } from './paint'
import type { Parked } from './Parked'
import { called, errand, owner, ride, story } from './stories'
import type { Wide } from './Wide'

export interface Known {
  bodies: Bodies
  core: Core
  wide: Wide | null
  parked: Parked | null
  buses: Buses | null
  /** Names of streets, and the name of every piece of the streets downtown. */
  names: readonly string[]
  name: Int32Array
}

/** Metres above the road at which somebody who rides along looks. */
const EYE = 1.2

export class Pointer {
  constructor(readonly k: Known) {}

  pick(ray: Ray, pixel: number, ms: number, game: boolean): Pick | null {
    const { bodies, parked, buses } = this.k
    const { origin, direction } = ray
    const { data, parked: still, models } = bodies
    let best = Infinity
    let slot = -1
    let stands = false
    const test = (d: Float32Array, o: number, i: number, rest: boolean): void => {
      const size = models[d[o + 9]! & 31]!.size
      const x = d[o]! - origin.x
      const y = d[o + 1]! + size[2] / 2 - origin.y
      const z = d[o + 2]! - origin.z
      const along = x * direction.x + y * direction.y + z * direction.z
      if (along < 0 || along > best + size[0]) return
      const wide = 5 * pixel * along
      const off = x * x + y * y + z * z - along * along
      if (off > (size[0] / 2 + size[2] + wide) ** 2) return
      const t = through(ray, d[o]!, d[o + 1]!, d[o + 2]!, d[o + 3]!, size[0] / 2 + wide, size[1] / 2 + wide, size[2] + wide, wide)
      if (t === null || t >= best) return
      best = t
      slot = i
      stands = rest
    }
    for (let i = 0; i < bodies.n; i++) if (data[i * TEXELS * 4 + 10]! > 0.3) test(data, i * TEXELS * 4, i, false)
    for (const c of bodies.cells) {
      const x = c.x - origin.x
      const y = c.y - origin.y
      const z = c.z - origin.z
      const along = x * direction.x + y * direction.y + z * direction.z
      if (along < -c.radius || along - c.radius > best || x * x + y * y + z * z - along * along > (c.radius + 6 + 5 * pixel * Math.abs(along)) ** 2) continue
      for (let i = c.first; i < c.first + c.count; i++) if (still[i * STILL_TEXELS * 4 + 10]! > 0.3) test(still, i * STILL_TEXELS * 4, i, true)
    }
    if (slot < 0) return null
    const hit = { basis: 'simulated' as const, channel: 'road' as const, at: ray.at(best, new Vector3()), distance: best }
    if (stands) {
      const o = slot * STILL_TEXELS * 4
      return { ...hit, title: called(still[o + 9]! & 31, 0, colorName(still[o + 8]!)), detail: `Simulated: parked, ${owner(parked!.use(slot), still[o + 11]!)}.` }
    }
    const who = bodies.who[slot]!
    const follow = who >= BUS ? this.bus(buses!.on(ms / 1000)[who - BUS]!, ms) : who >= 0 ? this.trip(who, ms, game) : this.row(-1 - who, ms, game)
    return follow && { ...hit, title: follow.title, detail: follow.detail, follow }
  }

  private bus(r: Ride, ms: number): Followable | null {
    const { buses, core } = this.k
    if (!buses || !r) return null
    const p = buses.find(r, ms / 1000, core)
    if (!p) return null
    const { title, to, next } = buses.tell(r, p.metres)
    return {
      id: `road-bus-${r.day}-${r.trip}`,
      channel: 'road',
      title,
      detail: next === to ? `To ${to}, the last stop. The timetable is real, the place simulated.` : `To ${to}, next stop ${next}. The timetable is real, the place simulated.`,
      basis: 'simulated',
      length: buses.length,
      pose: (at) => {
        const q = buses.find(r, at / 1000, core)
        return q && { x: q.x, y: q.y + EYE, z: q.z, heading: q.heading, speed: q.speed }
      },
    }
  }

  /** Trip k of the present window downtown. */
  private trip(k: number, ms: number, game: boolean): Followable | null {
    const { core, bodies, buses, names, name } = this.k
    const index = Math.floor(ms / 1000 / WINDOW)
    const w = core.window(index)
    if (!w || k >= w.count) return null
    const [route, id, model, trailer] = [w.route[k]!, w.id[k]!, w.model[k]!, w.trailer[k]!]
    if (w.flags[k]! & TRIP.bus && buses) return this.bus(buses.byId(id, ms / 1000)!, ms)
    const p = core.where(route, id, ms / 1000)
    if (!p) return null
    const { segFirst, segPiece, toward } = core.track.course
    // The first and the last street of the way that has a name
    const street = (from: number, to: number, step: number): string => {
      for (let s = from; s !== to; s += step) {
        const n = names[name[segPiece[s]!]!]
        if (n) return n
      }
      return ''
    }
    const [a, b] = [segFirst[route]!, segFirst[route + 1]!]
    const { seed, paint } = core.look(index, k)!
    return {
      id: `road-${route}-${id}`,
      channel: 'road',
      title: called(model, trailer, colorName(paint)),
      detail: model >= MODEL.carriage ? ride(model, p.speed, ms) : story(errand(ms, model, trailer, toward[route]!, seed, game), street(a, b, 1), street(b - 1, a - 1, -1), p.speed),
      basis: 'simulated',
      length: bodies.models[model]!.size[0] + (trailer ? bodies.models[trailer]!.size[0] : 0),
      pose: (at) => {
        const q = core.where(route, id, at / 1000)
        return q && { x: q.x, y: q.y + EYE, z: q.z, heading: q.heading, speed: q.speed }
      },
    }
  }

  /** Row r of the present window of the wide city. */
  private row(r: number, ms: number, game: boolean): Followable | null {
    const { wide, bodies } = this.k
    const t = wide?.traveller(r, ms / 1000)
    if (!wide || !t) return null
    const p = wide.where(t.strand, t.number, ms / 1000)
    if (!p) return null
    return {
      id: `road-w${t.strand}-${t.number}`,
      channel: 'road',
      title: called(t.model, t.trailer, colorName(t.paint)),
      detail: story(errand(ms, t.model, t.trailer, 0, t.seed, game), '', wide.s.names[wide.s.name[t.strand]!] ?? '', p.speed),
      basis: 'simulated',
      length: bodies.models[t.model]!.size[0] + (t.trailer ? bodies.models[t.trailer]!.size[0] : 0),
      pose: (at) => {
        const q = wide.where(t.strand, t.number, at / 1000)
        return q && { x: q.x, y: q.y + EYE, z: q.z, heading: q.heading, speed: q.speed }
      },
    }
  }

  private last = { key: NaN, list: [] as Followable[] }
  /** The carriages and pedicabs, some buses near downtown, a truck and two cars: enough for a list, not everybody. */
  some(ms: number, game: boolean): Followable[] {
    // Asked again and again within the same moment by the list of rides and by the sound
    const { core, buses } = this.k
    const index = Math.floor(ms / 1000 / WINDOW)
    const w = core.window(index)
    const key = Math.floor(ms / 2000) * 4 + (w ? 1 : 0) + (buses ? 2 : 0)
    if (key === this.last.key) return this.last.list
    const out: Followable[] = []
    if (buses) {
      const near: [number, Ride][] = []
      for (const r of buses.on(ms / 1000)) {
        const p = buses.find(r, ms / 1000, core)
        if (p) near.push([Math.hypot(p.x - 500, p.z - 200) + (r.trip % 7) * 60, r])
      }
      near.sort((a, b) => a[0] - b[0])
      for (const [, r] of near.slice(0, 6)) {
        const f = this.bus(r, ms)
        if (f) out.push(f)
      }
    }
    if (w) {
      const now = ms / 1000 - w.from
      const { routeLength } = core.track.course
      const best = [Infinity, Infinity, Infinity]
      const who = [-1, -1, -1]
      for (let k = 0; k < w.count; k++) {
        const u = Math.floor(now - w.begin[k]!)
        const n = w.first[k + 1]! - w.first[k]!
        if (u < 5 || u > n - 2 || w.flags[k]! & TRIP.bus) continue
        if (w.model[k]! >= MODEL.carriage) {
          const f = this.trip(k, ms, game)
          if (f) out.unshift(f)
          continue
        }
        const left = routeLength[w.route[k]!]! - w.metres[w.first[k]! + u]!
        if (left < 500) continue
        // The same one for as long as he is on the way
        const x = hash32(w.id[k]! ^ (w.route[k]! << 8))
        const kind = w.trailer[k] ? 0 : w.model[k] === MODEL.police || w.model[k] === MODEL.motorcycle ? 1 : 2
        if (x < best[kind]!) {
          best[kind] = x
          who[kind] = k
        }
      }
      for (const k of who) {
        const f = k < 0 ? null : this.trip(k, ms, game)
        if (f) out.push(f)
      }
    }
    this.last = { key, list: out }
    return out
  }
}

/** Metres along a ray to a box that stands on the road, or null. */
function through({ origin, direction }: Ray, x: number, y: number, z: number, heading: number, half: number, side: number, high: number, low: number): number | null {
  const c = Math.cos(heading)
  const s = Math.sin(heading)
  const dx = origin.x - x
  const dz = origin.z - z
  let near = 0
  let far = Infinity
  const slab = (o: number, d: number, a: number, b: number): void => {
    if (Math.abs(d) < 1e-9) {
      if (o < a || o > b) far = -1
      return
    }
    const p = (a - o) / d
    const q = (b - o) / d
    near = Math.max(near, Math.min(p, q))
    far = Math.min(far, Math.max(p, q))
  }
  slab(dx * c + dz * s, direction.x * c + direction.z * s, -side, side)
  slab(origin.y - y, direction.y, -low, high)
  slab(-dx * s + dz * c, -direction.x * s + direction.z * c, -half, half)
  return near < far ? near : null
}
