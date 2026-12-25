/** Listens to the city: turns its channels, levers and moving things into the few numbers the score is written from. */
import { clamp, curve, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { localHour, localParts } from '../core/time'
import type { ChannelId } from '../city/types'
import type { Industry } from '../world/Industry'
import type { SitesFile } from '../world/industry/sites'
import type { People } from '../world/People'
import type { Traffic } from '../world/Traffic'
import type { Followable, World } from '../world/World'
import { busesNear } from './buses'
import { Commuters } from './commuters'
import { Drivers } from './drivers'
import { placeOf, type Here } from './listener'
import { AIRPORT, M_BRIDGE, OLD_BRIDGES, toSegment } from './places'
import type { Flight, Moment } from './score'
import type { Bar } from './tempo'
import { Track } from './track'
import type { Walkers } from './walkers'

export type Kind = 'tow' | 'riverboat' | 'launch' | 'dredge' | 'train' | 'trolley' | 'tram' | 'jet' | 'propeller' | 'helicopter' | 'truck' | 'motorcycle' | 'car' | 'carriage'

/** What a moving thing sounds like, judged from its channel, its name and its length. */
export function kindOf(f: Followable): Kind | null {
  if (f.gaze) return null // in the sky, far above all sound
  if (/^(flock|people)-/.test(f.id)) return null // neither has an engine: voices/flocks.ts and voices/steps.ts let them be heard
  const words = `${f.title} ${f.detail}`
  // Cars that are kept in the barn stand there with everything switched off.
  if (f.id.startsWith('trolley-barn')) return null
  if (f.id.startsWith('trolley-') || /trolley|streetcar/i.test(f.title)) return 'trolley'
  if (/\btram\b/i.test(f.title)) return 'tram'
  if (/\bcarriage\b|\bhorse/i.test(f.title)) return 'carriage'
  if (/pedicab|bicycle/i.test(f.title)) return null
  switch (f.channel) {
    case 'river':
      if (/\bdredge\b(?! (at rest|waiting))/i.test(f.detail)) return 'dredge'
      // Names mislead: a Viking Queen may push thirty-five barges.
      if (/\bbarges?\b|\btug\b|\btowboat\b/i.test(words)) return 'tow'
      if (/riverboat|steamboat|paddle|sternwheel|excursion|\bqueen\b/i.test(words)) return 'riverboat'
      return f.length < 18 || /pleasure|patrol|police|fishing|rescue|yacht/i.test(words) ? 'launch' : 'tow'
    case 'rail':
      return f.length < 30 ? 'trolley' : 'train'
    case 'runway':
      if (/helicopter/i.test(words)) return 'helicopter'
      return /turboprop|propeller|light aircraft|cessna|piper|king air|\bATR\b/i.test(f.title) ? 'propeller' : 'jet'
    case 'road':
      if (/motorcycle/i.test(f.title)) return 'motorcycle'
      if (/pickup/i.test(f.title)) return 'car'
      return /truck|semi|tractor|trailer|bus|rig\b/i.test(f.title) || f.length > 8.5 ? 'truck' : 'car'
    default:
      return null
  }
}

/** The runways lie between 20 and 48 metres above the gauge zero. */
const FIELD_HEIGHT = 34
const LOW = 60
/** Every so many metres of height is a note on the vibraphone. */
const RUNG = 200
const CEILING = 3100
/** Traffic farther from the airport than this belongs to other fields, metres. */
const FAR = 48000
const DAY = 86400000
/** Metres from which a single car is lost in the hum of all the others, along the street and from above. */
const STREET = 170
const ABOVE = 90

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

/** Rolling on a runway: low down, and neither climbing nor sinking. */
function rolls(f: Followable, ms: number): boolean {
  const y = f.pose(ms)?.y ?? Infinity
  return y < LOW && Math.abs((f.pose(ms + 500)?.y ?? y) - y) < 0.27
}

export class Ears {
  /** Boats and trains by name, with what is known of their way. */
  private tracks = new Map<string, Track>()
  private readonly drivers: Drivers
  private readonly commuters: Commuters

  constructor(readonly world: World) {
    // Asked for each time, because the streets arrive long after the rest. The brackets reach past `private`: nobody else on the page needs the simulation itself.
    this.drivers = new Drivers(() => world.get<Traffic>('traffic')?.['core'] ?? null)
    this.commuters = new Commuters(() => world.get<Traffic>('traffic')?.['wide'] ?? null)
  }

  activity(id: ChannelId, ms: number): number {
    const c = this.world.ctx.city.channels.get(id)
    if (c) {
      const v = c.activity(ms)
      return Number.isFinite(v) ? clamp(v, 0, 1.1) : 0
    }
    const usual = USUAL[id]
    return usual ? curve(usual, localHour(ms)) : 0.45
  }

  /** 0..1: how full the streets feel. The channel counts heads against a festival night, and a street feels half full long before it is. */
  crowd(ms: number): number {
    return Math.pow(this.activity('rhythm', ms), 0.7)
  }

  /** Everything that moves, or nothing if some system cannot say. */
  travellers(ms: number): Followable[] {
    let all: Followable[]
    try {
      all = this.world.followables(ms)
    } catch {
      return []
    }
    const known = new Map<string, Track>()
    // Cars come by the hundred and are looked at once: a memory would not pay.
    const out = all.map((f) => {
      const t = f.channel === 'road' ? f : (this.tracks.get(f.id)?.renew(f) ?? Track.of(f))
      if (t instanceof Track) known.set(t.id, t)
      return t
    })
    this.tracks = known
    return out
  }

  /** 0..1: how far somebody so many metres above the street hears the cars around one by one. */
  singly(up: number): number {
    const traffic = this.world.get<Traffic>('traffic')
    return traffic?.['core'] || traffic?.['wide'] ? 1 - smoothstep(ABOVE / 4, ABOVE, up) : 0
  }

  /** Everything that moves and could be heard by somebody who stands here: also whoever drives past in the street. */
  around(h: Here): Followable[] {
    // The traffic offers a few of its vehicles for a ride. Here everybody counts who is near, and nobody who is not.
    const rest = this.travellers(h.ms).filter((f) => !f.id.startsWith('road-'))
    if (h.up > ABOVE) return rest
    const traffic = this.world.get<Traffic>('traffic')
    const [core, buses] = [traffic?.['core'], traffic?.['buses']]
    const riding = core && buses ? busesNear(buses, core, h.ms, h.x, h.z, STREET) : []
    return [...this.drivers.near(h.ms, h.x, h.z, STREET), ...this.commuters.near(h.ms, h.x, h.z, STREET), ...riding, ...rest]
  }

  /** Where the port and the mill burn, melt and pour, once the city has that list. */
  sites(): SitesFile | null {
    return this.world.get<Industry>('industry')?.['f'] ?? null
  }

  /** Everybody who is drawn on foot during half a minute, by the parts of the city that are in sight. */
  walkers(index: number): Walkers[] {
    const stage = this.world.get<People>('people')?.['stage']
    if (!stage) return []
    // Parts overlap, so the nearest one alone would miss some of those who walk right here.
    return stage['order'].flatMap((area) => {
      const window = stage['parts'].get(area)?.windows.get(index)
      return window?.n ? [{ window, clips: stage['clips'] }] : []
    })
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
      tow: this.tow(all, ms),
      train: this.train(all, ms + span / 2),
      rails: this.activity('rail', ms),
      traffic: this.activity('road', ms),
      flights: this.flights(all, bar, ms, span),
      outage: city.levers.outage,
      crowd: this.crowd(ms),
      newYear: city.levers.event === 'newyear' && date.month === 1 && date.day === 1 && date.hour === 0 && date.minute < 2,
      lead: city.solo === 'rhythm',
    }
  }

  /** How close a tow is to one of the bridges. A tug that only waits there does not count. */
  private tow(all: readonly Followable[], ms: number): number {
    let best = 0
    for (const f of all) {
      if (kindOf(f) !== 'tow') continue
      const p = f.pose(ms)
      if (!p) continue
      const d = Math.min(toSegment(p.x, -p.z, M_BRIDGE).distance, toSegment(p.x, -p.z, OLD_BRIDGES).distance)
      best = Math.max(best, (1 - smoothstep(260, 1150, d)) * smoothstep(0.4, 1.2, p.speed))
    }
    return best
  }

  /** How much of a train is at the old bridges, swelling as it comes and thinning as it goes. */
  private train(all: readonly Followable[], ms: number): number {
    let best = 0
    for (const f of all) {
      if (kindOf(f) !== 'train') continue
      const head = placeOf(f, ms)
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
    const planes = all.filter((f) => ['jet', 'propeller'].includes(kindOf(f) ?? ''))
    // An empty sky is only made up where nothing can fly yet.
    if (!planes.length) return this.world.get('air') ? [] : this.guessedFlights(bar, ms)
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
      const a = placeOf(f, ms)
      const b = placeOf(f, ms + span)
      if (!a || !b || Math.hypot(a.x - AIRPORT[0], a.z + AIRPORT[1]) > FAR) continue
      const h0 = a.y - FIELD_HEIGHT
      const h1 = b.y - FIELD_HEIGHT
      if (Math.min(h0, h1) > CEILING * 1.1) continue
      if (Math.min(a.y, b.y) < LOW) {
        const before = rolls(f, ms)
        if (before === rolls(f, ms + span)) continue
        // The wheels touch or leave the ground in this bar: find the moment.
        let [t0, t1] = [0, 1]
        for (let i = 0; i < 7; i++) {
          const t = (t0 + t1) / 2
          if (rolls(f, ms + span * t) === before) t0 = t
          else t1 = t
        }
        out.push({ beat: t1 * 4, height: 0, pan: pan(b.x, b.z), descending: !before, ground: true })
        continue
      }
      const r0 = Math.floor(h0 / RUNG)
      const r1 = Math.floor(h1 / RUNG)
      if (r0 === r1) continue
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
