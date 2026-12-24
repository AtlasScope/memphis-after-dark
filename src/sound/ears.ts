/** Listens to the city: turns its channels, levers and moving things into the few numbers the score is written from. */
import { clamp, curve, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { localHour, localParts } from '../core/time'
import type { ChannelId } from '../city/types'
import type { Followable, World } from '../world/World'
import { AIRPORT, M_BRIDGE, OLD_BRIDGES, toSegment } from './places'
import type { Flight, Moment } from './score'
import type { Bar } from './tempo'

export type Kind = 'tow' | 'riverboat' | 'train' | 'trolley' | 'aircraft' | 'helicopter' | 'truck' | 'car'

/** What a moving thing sounds like, judged from its channel, its name and its length. */
export function kindOf(f: Followable): Kind | null {
  const words = `${f.title} ${f.detail}`
  if (/trolley|streetcar/i.test(f.title)) return 'trolley'
  switch (f.channel) {
    case 'river':
      return /riverboat|steamboat|paddle|queen|excursion|cruise/i.test(f.title) ? 'riverboat' : 'tow'
    case 'rail':
      return f.length < 30 ? 'trolley' : 'train'
    case 'runway':
      return /helicopter/i.test(words) ? 'helicopter' : 'aircraft'
    case 'road':
      return /truck|semi|tractor|trailer|bus|rig\b/i.test(f.title) || f.length > 8.5 ? 'truck' : 'car'
    default:
      return null
  }
}

/** Ground at the airport above the gauge zero, metres. */
const FIELD_HEIGHT = 48
/** Every so many metres of height is a note on the vibraphone. */
const RUNG = 260
const CEILING = 3100
const DAY = 86400000

/** Stand-ins by local hour for a channel nobody has registered. */
const USUAL: Partial<Record<ChannelId, readonly (readonly [number, number])[]>> = {
  road: [
    [0, 0.12],
    [4, 0.07],
    [7.5, 0.85],
    [12, 0.6],
    [17.3, 1],
    [21, 0.35],
    [24, 0.12],
  ],
  runway: [
    [0, 0.9],
    [2, 0.25],
    [4, 0.85],
    [6, 0.1],
    [16, 0.35],
    [21.5, 0.15],
    [23, 0.85],
    [24, 0.9],
  ],
  rhythm: [
    [0, 0.6],
    [3, 0.08],
    [16, 0.15],
    [22, 0.8],
    [24, 0.6],
  ],
}

export class Ears {
  constructor(readonly world: World) {}

  activity(id: ChannelId, ms: number): number {
    const c = this.world.ctx.city.channels.get(id)
    if (c) {
      const v = c.activity(ms)
      return Number.isFinite(v) ? clamp(v, 0, 1.1) : 0
    }
    const usual = USUAL[id]
    return usual ? curve(usual, localHour(ms)) : 0.45
  }

  /** Everything that moves, or nothing if some system cannot say. */
  travellers(ms: number): Followable[] {
    try {
      return this.world.followables(ms)
    } catch {
      return []
    }
  }

  /**
   * What the city does during a bar. `ms` is scene time at the downbeat and `span` the scene time the bar covers:
   * its own length at normal speed, nothing while paused, an hour or more when time flies.
   */
  moment(bar: Bar, ms: number, span: number): Moment {
    const { city } = this.world.ctx
    const all = this.travellers(ms)
    const date = localParts(ms)
    return {
      hour: localHour(ms),
      stage: city.stageFt(ms),
      rising: city.stageFt(ms + DAY / 2) - city.stageFt(ms - DAY / 2),
      tow: this.nearest(all, 'tow', ms, (e, n) => 1 - smoothstep(260, 1150, Math.min(toSegment(e, n, M_BRIDGE).distance, toSegment(e, n, OLD_BRIDGES).distance))),
      train: this.train(all, ms + span / 2),
      rails: this.activity('rail', ms),
      traffic: this.activity('road', ms),
      flights: this.flights(all, bar, ms, span),
      outage: city.levers.outage,
      crowd: this.activity('rhythm', ms),
      newYear: city.levers.event === 'newyear' && date.month === 1 && date.day === 1 && date.hour === 0 && date.minute < 2,
    }
  }

  private nearest(all: readonly Followable[], kind: Kind, ms: number, near: (e: number, n: number) => number): number {
    let best = 0
    for (const f of all) {
      if (kindOf(f) !== kind) continue
      const p = f.pose(ms)
      if (p) best = Math.max(best, near(p.x, -p.z))
    }
    return best
  }

  /** How much of a train is at the old bridges, swelling as it comes and thinning as it goes. */
  private train(all: readonly Followable[], ms: number): number {
    let best = 0
    for (const f of all) {
      if (kindOf(f) !== 'train') continue
      const head = f.pose(ms)
      if (!head) continue
      // The cars follow where the engine has been: their places are its earlier ones.
      const steps = head.speed > 0.5 ? Math.min(12, Math.ceil(f.length / 150)) : 0
      for (let i = 0; i <= steps; i++) {
        const p = i ? f.pose(ms - (((f.length * i) / steps) * 1000) / head.speed) : head
        if (p) best = Math.max(best, 1 - smoothstep(420, 1500, toSegment(p.x, -p.z, OLD_BRIDGES).distance))
      }
    }
    return best
  }

  private flights(all: readonly Followable[], bar: Bar, ms: number, span: number): Flight[] {
    const planes = all.filter((f) => kindOf(f) === 'aircraft')
    if (!planes.length) return this.guessedFlights(bar, ms)
    const out: Flight[] = []
    const pan = (x: number, z: number): number => clamp((x - AIRPORT[0]) / 7000 + (-z - AIRPORT[1]) / 15000, -1, 1)
    if (span < 1) {
      // Time stands still: the aircraft hang where they are and are played one after another, like a chord spread out.
      for (let i = 0; i < 2; i++) {
        const f = planes[(bar.id * 2 + i) % planes.length]!
        const p = f.pose(ms)
        if (p && p.y - FIELD_HEIGHT > 20) out.push({ beat: i * 2 + Math.floor(hash01(bar.id, i, 5) * 4) / 3, height: (p.y - FIELD_HEIGHT) / CEILING, pan: pan(p.x, p.z), descending: true, ground: false })
      }
      return out
    }
    for (const f of planes) {
      const a = f.pose(ms)
      const b = f.pose(ms + span)
      if (!a || !b) continue
      const h0 = a.y - FIELD_HEIGHT
      const h1 = b.y - FIELD_HEIGHT
      if (Math.min(h0, h1) > CEILING * 1.1) continue
      const airborne = (h: number): boolean => h > 6
      if (airborne(h0) !== airborne(h1)) {
        const t = clamp((6 - h0) / (h1 - h0 || 1))
        out.push({ beat: t * 4, height: 0, pan: pan(b.x, b.z), descending: h1 < h0, ground: true })
        continue
      }
      const r0 = Math.floor(h0 / RUNG)
      const r1 = Math.floor(h1 / RUNG)
      if (r0 === r1 || h0 < 6) continue
      const edge = Math.max(r0, r1) * RUNG
      out.push({ beat: clamp((edge - h0) / (h1 - h0)) * 4, height: clamp(edge / CEILING), pan: pan(a.x, a.z), descending: h1 < h0, ground: false })
    }
    // When time flies whole waves fall into one bar; a handful of them stand for the rest.
    const most = 6
    if (out.length <= most) return out
    return out.sort((x, y) => hash01(bar.id, Math.round(x.height * 1e4), 3) - hash01(bar.id, Math.round(y.height * 1e4), 3)).slice(0, most)
  }

  /** Until aircraft fly, notes fall as often as the runway channel says they would. */
  private guessedFlights(bar: Bar, ms: number): Flight[] {
    const many = this.activity('runway', ms) * 1.7
    const count = Math.floor(many + hash01(bar.id, 61))
    return Array.from({ length: count }, (_, i) => ({
      beat: hash01(bar.id, 62, i) * 3.9,
      height: hash01(bar.chorus, 63, (bar.place + i * 5) % 7) * 0.4 + (1 - bar.place / 12) * 0.55,
      pan: hash01(bar.id, 64, i) * 1.6 - 0.8,
      descending: true,
      ground: false,
    }))
  }
}
