/** Where the listener stands and what the evening is like there. */
import { crowd } from '../city/beale'
import { temperatureC } from '../city/power'
import { clamp, damp, smoothstep } from '../core/math'
import { dayOfYear, localHour, localParts } from '../core/time'
import type { Ground } from '../world/ground'
import type { Weather } from '../world/Weather'
import type { Followable, Frame, World } from '../world/World'
import type { Ears } from './ears'
import { M_BRIDGE, M_DECK, OLD_BRIDGES, OLD_DECK, canyon, green, toSegment } from './places'
import { Shore, roughEdge, type Edge } from './shore'

export interface Here {
  /** Audio time and scene time. */
  now: number
  ms: number
  hour: number
  /** Day of the year. */
  day: number
  x: number
  y: number
  z: number
  east: number
  north: number
  /** Unit vectors to the right and ahead, level with the ground. */
  rightX: number
  rightZ: number
  aheadX: number
  aheadZ: number
  /** Metres above the ground or the water. */
  up: number
  /** Height of the river surface. */
  water: number
  shore: Edge
  /** 0..1: between tall walls, and near enough to the ground for them to matter. */
  canyon: number
  /** 0..1: under the deck of a big bridge. */
  under: number
  /** 0..1: trees and gardens. */
  green: number
  /** Sun above the horizon, degrees. */
  sun: number
  /** Degrees of the air, as the city's own power model has them. */
  celsius: number
  /** Metres a second. */
  wind: number
  rain: number
  snow: number
  fog: number
  lightning: number
  outage: number
  /** Seconds since the new year began, below zero before it, when people have come out to see it in; otherwise endless. */
  newYear: number
  /** 0..1: traffic on the streets, and people on Beale Street. */
  busy: { road: number; beale: number }
  /** 0..1: how far the cars around are heard one by one, so that the hum of the city stands only for those farther away. */
  singly: number
  /** How fast the listener is being carried along, metres a second. */
  flight: number
  /** 0..1: how much of the sound of moving things is left. Nothing moves while time stands still, and nobody can hear it when time flies. */
  motion: number
  /** Whether single sounds, a bird or a joint, still make sense. */
  events: boolean
  /** Scene seconds a real second. */
  rate: number
}

/** Seconds between looks at the ground and the shore. */
const LOOK = 0.4

export type Place = NonNullable<ReturnType<Followable['pose']>>

/** Where a thing is at a moment. Copied, because a system may use one object for all its answers. */
export function placeOf(f: Followable, ms: number): Place | null {
  const p = f.pose(ms)
  return p && { ...p }
}

export class Listener {
  readonly shore = new Shore()
  readonly here: Here
  private looked = -1
  private ground = 15
  private last: { x: number; y: number; z: number; now: number } | null = null

  constructor(
    private readonly world: World,
    private readonly ears: Ears,
  ) {
    this.here = {
      now: 0,
      ms: 0,
      hour: 0,
      day: 0,
      x: 0,
      y: 0,
      z: 0,
      east: 0,
      north: 0,
      rightX: 1,
      rightZ: 0,
      aheadX: 0,
      aheadZ: -1,
      up: 10,
      water: 2,
      shore: { distance: 1000, east: 0, north: 0 },
      canyon: 0,
      under: 0,
      green: 0,
      sun: 0,
      celsius: 10,
      wind: 3,
      rain: 0,
      snow: 0,
      fog: 0,
      lightning: 0,
      outage: 0,
      newYear: Infinity,
      busy: { road: 0, beale: 0 },
      singly: 0,
      flight: 0,
      motion: 1,
      events: true,
      rate: 1,
    }
  }

  async load(): Promise<void> {
    try {
      await this.shore.load(this.world.ctx.loader.base)
    } catch (e) {
      console.warn('The sound engine works without the shore maps', e)
    }
  }

  listen(f: Frame, now: number): Here {
    const h = this.here
    const { city } = this.world.ctx
    const { levers } = city
    const p = f.camera.position
    const m = f.camera.matrixWorld.elements
    h.now = now
    h.ms = f.ms
    h.hour = localHour(f.ms)
    h.day = dayOfYear(f.ms)
    h.x = p.x
    h.y = p.y
    h.z = p.z
    h.east = p.x
    h.north = -p.z
    const right = Math.hypot(m[0]!, m[2]!) || 1
    h.rightX = m[0]! / right
    h.rightZ = m[2]! / right
    // Right turned a quarter to the left is ahead, whichever way the camera is tilted.
    h.aheadX = h.rightZ
    h.aheadZ = -h.rightX
    h.water = city.stageFt(f.ms) * 0.3048
    this.look(h, now)
    h.up = Math.max(0.5, p.y - this.ground)
    h.singly = this.ears.singly(h.up)
    const low = 1 - smoothstep(30, 110, h.up)
    h.canyon = canyon(h.east, h.north) * low
    h.green = green(h.east, h.north) * (1 - smoothstep(120, 420, h.up))
    const m1 = toSegment(h.east, h.north, M_BRIDGE).distance
    const m2 = toSegment(h.east, h.north, OLD_BRIDGES).distance
    h.under = Math.max((1 - smoothstep(22, 85, m1)) * (1 - smoothstep(M_DECK - 6, M_DECK, h.y)), (1 - smoothstep(30, 95, m2)) * (1 - smoothstep(OLD_DECK - 6, OLD_DECK, h.y)))
    h.sun = f.light?.sun?.altitude ?? (h.hour > 6.5 && h.hour < 18.5 ? 30 : -30)
    h.wind = levers.windSpeed
    const air = this.world.get<Weather>('weather')?.air
    h.rain = air?.rain ?? (levers.weather === 'storm' ? 1 : levers.weather === 'rain' ? 0.6 : 0)
    h.snow = air?.snow ?? (levers.weather === 'snow' ? 0.8 : 0)
    h.lightning = air?.lightning ?? (levers.weather === 'storm' ? 1 : 0)
    h.fog = levers.weather === 'fog' ? 1 : 0
    h.outage = levers.outage
    h.newYear = levers.event === 'newyear' ? sinceMidnight(f.ms) : Infinity
    this.fly(h, now)
    const speed = Math.abs(f.rate)
    h.rate = f.rate
    h.motion = smoothstep(0.05, 0.4, speed) * (1 - smoothstep(4, 14, speed))
    h.events = speed > 0.4 && speed < 2.6 && f.rate > 0
    return h
  }

  /** The ground, the shore and the streets are looked up a few times a second: nobody walks faster than that. */
  private look(h: Here, now: number): void {
    if (this.looked >= 0 && now - this.looked < LOOK) return
    this.looked = now
    // Only what is needed: a channel may have to count a whole day to say how busy it is.
    h.busy.road = this.ears.activity('road', h.ms)
    h.busy.beale = crowd(h.ms, this.world.ctx.city.levers)
    h.celsius = temperatureC(h.ms, this.world.ctx.city.levers)
    h.shore = this.shore.ready ? this.shore.edge(h.east, h.north, h.water) : roughEdge(h.east, h.north)
    const over = h.shore.distance < 0
    // High up the exact height of the ground makes no difference, and finding it costs time.
    const known = !over && h.y < 500 ? this.world.get<Ground>('ground')?.terrain?.heightAt(h.east, h.north) : undefined
    this.ground = over ? h.water : Math.max(h.water, known ?? (h.east > -200 ? 16 : 9))
  }

  private fly(h: Here, now: number): void {
    const l = this.last
    if (l && now > l.now) {
      const dt = now - l.now
      const v = Math.hypot(h.x - l.x, h.y - l.y, h.z - l.z) / dt
      // A cut is not a flight.
      h.flight = v > 2500 ? h.flight : damp(h.flight, Math.min(v, 400), 3, dt)
      l.x = h.x
      l.y = h.y
      l.z = h.z
      l.now = now
    } else if (!l) this.last = { x: h.x, y: h.y, z: h.z, now }
  }
}

/** Seconds from the midnight that begins a year, within an hour of it. */
function sinceMidnight(ms: number): number {
  const p = localParts(ms)
  const s = p.minute * 60 + p.second + (ms % 1000) / 1000
  return p.month === 1 && p.day === 1 && p.hour === 0 ? s : p.month === 12 && p.day === 31 && p.hour === 23 ? s - 3600 : Infinity
}

/** How a point in the city lies to the listener. */
export interface Bearing {
  distance: number
  /** -1 left .. 1 right. */
  pan: number
  /** 0 ahead or beside, 1 straight behind. */
  behind: number
}

export function bearing(h: Here, x: number, y: number, z: number, out: Bearing = { distance: 0, pan: 0, behind: 0 }): Bearing {
  const dx = x - h.x
  const dy = y - h.y
  const dz = z - h.z
  out.distance = Math.hypot(dx, dy, dz)
  const flat = Math.hypot(dx, dz)
  const side = flat > 1e-3 ? (dx * h.rightX + dz * h.rightZ) / flat : 0
  const front = flat > 1e-3 ? (dx * h.aheadX + dz * h.aheadZ) / flat : 1
  // Overhead and right at one's feet there is no left or right.
  const level = flat / (out.distance + 12)
  out.pan = clamp(side * level * 0.86, -0.9, 0.9)
  out.behind = clamp(-front) * level
  return out
}
