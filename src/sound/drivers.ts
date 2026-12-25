/**
 * Vehicles near enough to be heard. At six in the evening two thousand are on the road downtown, so the city does not
 * list them among the things that can be followed. Here those around the listener are picked out of the simulation and given
 * a name and a way.
 */
import { TRIP, WINDOW, type CoreWindow } from '../workers/traffic.core'
import type { Course } from '../workers/traffic.streets'
import { MODELS, lengthOf, type Model } from '../world/traffic/fleet'
import { Track as Lane } from '../world/traffic/track'
import type { Followable } from '../world/World'

/** Five minutes of the simulation, as far as they matter here. */
export type Minutes = Pick<CoreWindow, 'from' | 'count' | 'id' | 'route' | 'model' | 'trailer' | 'begin' | 'first' | 'metres' | 'flags'>

/** What the traffic system knows about downtown. */
export interface Roads {
  readonly track: { readonly course: Course }
  window(index: number): Minutes | undefined
}

/** What sounds alike has the same name. */
const NAMES: Partial<Record<Model, string>> = {
  tractor: 'Truck',
  boxtruck: 'Truck',
  dump: 'Truck',
  parcel: 'Truck',
  ambulance: 'Truck',
  citybus: 'Bus',
  schoolbus: 'Bus',
  motorcycle: 'Motorcycle',
  carriage: 'Horse-drawn carriage',
  pedicab: 'Pedicab',
}
/** The engine sits a little behind the front bumper and above the road, metres. */
export const ENGINE = { back: 1.5, up: 0.7 }

/** A vehicle by its model and trailer, both numbers as the simulation has them. */
export function vehicle(id: string, model: number, trailer: number, pose: Followable['pose']): Followable {
  const name = MODELS[model]!
  // A rig is as long as its trailer says.
  return { id, channel: 'road', title: NAMES[name] ?? 'Car', detail: '', basis: 'simulated', length: lengthOf(trailer ? MODELS[trailer]! : name), pose }
}
/** Of cars only the rolling ones can be heard; everything bigger rumbles while it waits. */
export const silent = (v: Followable, speed: number): boolean => v.title === 'Car' && speed < 1

/** Nobody downtown drives faster, metres a second. And how far the listener may walk before everybody is looked at again, metres. */
const FASTEST = 40
const STROLL = 60

interface Sheet {
  w: Minutes
  /** On which segment of its route every trip was found last. */
  seg: Int32Array
  /** Milliseconds before which a trip cannot come near a listener who stays around `x`, `z`. */
  until: Float64Array
  x: number
  z: number
  /** When somebody last asked. */
  ms: number
}

export class Drivers {
  private readonly sheets = new Map<number, Sheet>()
  private lane: Lane | null = null
  /** Metres a second of whoever was looked at last. */
  private speed = 0

  constructor(private readonly roads: () => Roads | null) {}

  /** Whoever can be heard within `reach` metres of a place: engines also while they idle, cars only when they roll. */
  near(ms: number, x: number, z: number, reach: number): Followable[] {
    const sheet = this.sheet(ms)
    if (!sheet) return []
    const { w, until } = sheet
    if (ms < sheet.ms || Math.hypot(x - sheet.x, z - sheet.z) > STROLL) {
      until.fill(0)
      Object.assign(sheet, { x, z })
    }
    sheet.ms = ms
    const out: Followable[] = []
    for (let k = 0; k < w.count; k++) {
      // Buses are known by their rides, see buses.ts.
      if (ms < until[k]! || w.flags[k]! & TRIP.bus) continue
      const p = this.at(sheet, k, ms)
      if (!p) continue
      if (Math.hypot(p.x - x, p.z - z) > reach) {
        until[k] = ms + (Math.max(0, Math.hypot(p.x - sheet.x, p.z - sheet.z) - reach - STROLL) / FASTEST) * 1000
        continue
      }
      const { speed } = this
      const driver = this.driver(w, k)
      if (!silent(driver, speed)) out.push(driver)
    }
    return out
  }

  private driver(w: Minutes, k: number): Followable {
    const route = w.route[k]!
    const trip = w.id[k]!
    let known = w
    return vehicle(`road-${route}-${trip}`, w.model[k]!, w.trailer[k]!, (ms) => {
      const sheet = this.sheet(ms)
      if (!sheet) return null
      // Every window counts its trips anew.
      if (sheet.w !== known) {
        known = sheet.w
        k = known.route.findIndex((r, i) => r === route && known.id[i] === trip)
      }
      const p = k < 0 ? null : this.at(sheet, k, ms)
      return p && { x: p.x, y: p.y + ENGINE.up, z: p.z, heading: Math.atan2(p.dx, -p.dz), speed: this.speed }
    })
  }

  private sheet(ms: number): Sheet | null {
    const index = Math.floor(ms / 1000 / WINDOW)
    const roads = this.roads()
    const w = roads?.window(index)
    if (!roads || !w) return null
    if (this.lane?.course !== roads.track.course) this.lane = new Lane(roads.track.course)
    let s = this.sheets.get(index)
    // The same five minutes are simulated again when a bridge is closed or the weather turns.
    if (s?.w !== w) {
      for (const i of this.sheets.keys()) if (Math.abs(i - index) > 1) this.sheets.delete(i)
      s = { w, seg: new Int32Array(w.count).fill(-1), until: new Float64Array(w.count), x: Infinity, z: 0, ms }
      this.sheets.set(index, s)
    }
    return s
  }

  /** Goes to where trip `k` is, along a smooth curve through its places of every second, which never runs backwards. */
  private at({ w, seg }: Sheet, k: number, ms: number): Lane | null {
    const { lane } = this
    const a = w.first[k]!
    const last = w.first[k + 1]! - a - 1
    const u = ms / 1000 - w.from - w.begin[k]!
    if (!lane || u < 0 || u >= last) return null
    const m = w.metres
    const i = Math.floor(u)
    const f = u - i
    const here = m[a + i]!
    const step = m[a + i + 1]! - here
    const before = i > 0 ? here - m[a + i - 1]! : step
    const after = i + 2 <= last ? m[a + i + 2]! - m[a + i + 1]! : step
    const v0 = Math.min(0.5 * (before + step), 3 * Math.min(before, step))
    const v1 = Math.min(0.5 * (step + after), 3 * Math.min(step, after))
    const c = 3 * step - 2 * v0 - v1
    const d = v0 + v1 - 2 * step
    this.speed = v0 + f * (2 * c + f * 3 * d)
    lane.at(w.route[k]!, here + f * (v0 + f * (c + f * d)) - ENGINE.back, seg[k]!)
    seg[k] = lane.seg
    return lane
  }
}
