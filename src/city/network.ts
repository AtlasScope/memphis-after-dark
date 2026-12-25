/**
 * The network that everything on wheels, on rails and on foot moves along. Written by pipeline/roads/network.py.
 *
 * Coordinates are metres: east, north, and height above the zero of the Memphis gauge. Headings are radians clockwise
 * from north. Heights are those of the paving (streets, walks) or of the top of the rail.
 *
 * Streets run from junction to junction and carry lanes. A lane begins behind one junction and ends at the stop line
 * of the next; its number counts from 0 in the order of the streets. Links lead from the end of a lane to the
 * beginning of the next ones, along a smooth curve. Across the river a long link of the kind `on` joins the banks;
 * the lanes on the bridge itself are those of crossings.ts, see `Network.bridges`.
 *
 * `roads/network.bin` holds every drivable street downtown and the main roads of the whole city, all tracks, level
 * crossings and trolley stops; `roads/parking.bin` the places for parked cars; `roads/walks.bin` the sidewalks, paths
 * and crossings for people.
 *
 * What is known and what is not: courses, lane counts, turn lanes, signs, signals and speed limits are
 * OpenStreetMap's; lane counts that it lacks are read from the aerial picture downtown and guessed from the class
 * elsewhere; widths and stop lines downtown are measured in the lidar and the pictures; signal timing is simulated with
 * usual American values and depends on the time alone, so that it is the same for everybody.
 *
 * File format (all three, gzip, little endian): 'MNT1', length of the directory, directory as JSON, then the columns
 * one after the other. The directory lists [name, bytes, count, scale] per column. Columns of 0 bytes hold plain
 * 8-bit numbers. The others hold differences from the number before, zig-zag coded in 1 to 4 bytes, all lowest bytes
 * first. A value is the integer times its scale.
 */
import type { Place } from './crossings'

export type Column = Uint8Array | Int32Array | Float32Array
export interface Columns {
  info: Record<string, unknown>
  /** A column by its name; throws when the file has none. */
  get(name: string): Column
}

const NOWHERE = (): Place => ({ east: 0, north: 0, up: 0, heading: 0, slope: 0 })
const TAU = Math.PI * 2

/** Unpacks the columns of a file that has already been gunzipped. */
export function readColumns(data: ArrayBuffer): Columns {
  const v = new DataView(data)
  if (v.getUint32(0, true) !== 0x31544e4d) throw new Error('not a network file')
  const size = v.getUint32(4, true)
  const info = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 8, size))) as Record<string, unknown>
  const all = new Map<string, Column>()
  let at = 8 + size
  for (const [name, bytes, n, scale] of info.columns as [string, number, number, number][]) {
    const raw = new Uint8Array(data, at, n * (bytes || 1))
    at += raw.length
    if (bytes === 0 && scale === 1) {
      all.set(name, raw)
      continue
    }
    const out = scale === 1 ? new Int32Array(n) : new Float32Array(n)
    let x = 0
    for (let i = 0; i < n; i++) {
      if (bytes === 0) x = raw[i]!
      else {
        let z = 0
        for (let k = bytes - 1; k >= 0; k--) z = z * 256 + raw[i + k * n]!
        x += z & 1 ? -Math.floor(z / 2) - 1 : z / 2
      }
      out[i] = x * scale
    }
    all.set(name, out)
  }
  delete info.columns
  return {
    info,
    get(name) {
      const c = all.get(name)
      if (!c) throw new Error(`no column ${name}`)
      return c
    },
  }
}

/** Beginnings of the groups whose sizes are given, with the total at the end. */
function starts(count: ArrayLike<number>): Int32Array {
  const out = new Int32Array(count.length + 1)
  for (let i = 0; i < count.length; i++) out[i + 1] = out[i]! + count[i]!
  return out
}

/** Points on a line: east, north, up and the metres from its beginning, four numbers each. */
export type Path = Float32Array

/** The place `metres` along a path. */
export function placeOnPath(p: Path, metres: number, out: Place = NOWHERE()): Place {
  let lo = 0
  let hi = p.length / 4 - 1
  while (hi - lo > 1) {
    const m = (lo + hi) >> 1
    if (p[m * 4 + 3]! <= metres) lo = m
    else hi = m
  }
  const a = lo * 4
  const b = hi * 4
  const d = p[b + 3]! - p[a + 3]! || 1e-6
  const k = Math.min(1, Math.max(0, (metres - p[a + 3]!) / d))
  const e = p[b]! - p[a]!
  const n = p[b + 1]! - p[a + 1]!
  out.east = p[a]! + e * k
  out.north = p[a + 1]! + n * k
  out.up = p[a + 2]! + (p[b + 2]! - p[a + 2]!) * k
  out.heading = Math.atan2(e, n)
  out.slope = (p[b + 2]! - p[a + 2]!) / d
  return out
}

export const lengthOfPath = (p: Path): number => p[p.length - 1]!

/** Fills in the metres along a path. */
function measure(p: Path): Path {
  p[3] = 0
  for (let i = 4; i < p.length; i += 4) p[i + 3] = p[i - 1]! + Math.hypot(p[i]! - p[i - 4]!, p[i + 1]! - p[i - 3]!, p[i + 2]! - p[i - 2]!)
  return p
}

/** The points a to b of the columns `name`.x, .y and .h as a path. */
function line(c: Columns, name: string, a: number, b: number): Path {
  const x = c.get(name + '.x')
  const y = c.get(name + '.y')
  const h = c.get(name + '.h')
  const out = new Float32Array((b - a) * 4)
  for (let i = 0; i < b - a; i++) {
    out[i * 4] = x[a + i]!
    out[i * 4 + 1] = y[a + i]!
    out[i * 4 + 2] = h[a + i]!
  }
  return measure(out)
}

function keep(store: Map<number, Path>, key: number, make: () => Path): Path {
  let p = store.get(key)
  if (!p) store.set(key, (p = make()))
  return p
}

/** Street classes in the order of their codes. */
export const STREETS = ['motorway', 'motorway_link', 'trunk', 'trunk_link', 'primary', 'primary_link', 'secondary', 'secondary_link', 'tertiary', 'tertiary_link', 'unclassified', 'residential', 'living_street', 'service', 'alley', 'driveway', 'parking_aisle', 'busway', 'pedestrian'] as const
export const STREET = { oneway: 1, bridge: 2, private: 4, downtown: 8 } as const
export const LANE = { drive: 0, bike: 1 } as const
/** What a driver meets at the end of a lane. */
export const CONTROL = { free: 0, signal: 1, stop: 2, yield: 3 } as const
/** `on`: the same street simply goes on. */
export const TURN = { through: 0, left: 1, right: 2, back: 3, on: 4 } as const
/** `clear`: green, but turning traffic gives way. */
export const LIGHT = { red: 0, yellow: 1, green: 2, clear: 3 } as const
export type Light = (typeof LIGHT)[keyof typeof LIGHT]
export const TRACK = { main: 0, yard: 1, tram: 4 } as const

/** One side of a level crossing. */
export interface Gate {
  street: number
  /** For traffic against the direction of the street. */
  back: boolean
  /** Metres along the street where that traffic waits. */
  at: number
  /** Foot of the mast, right of the road. */
  mast: readonly [east: number, north: number, up: number]
  /** Direction of the traffic that waits here. */
  heading: number
  /** Length of the arm, metres. */
  reach: number
  /** Whether it has arms and flashing lamps; without either it is a plain crossbuck. */
  arms: boolean
  lamps: boolean
  /** The crossing is closed while a train is near one of these places. */
  guards: { track: number; at: number }[]
}

/** Where one track runs into another: leaving `track` at `at` in the direction `forward`, entering `to` at `enter`. */
export interface Switch {
  track: number
  at: number
  forward: boolean
  to: number
  enter: number
  onward: boolean
}

interface Phase {
  /** Twice the axis, plus one for protected left turns. */
  group: number
  begin: number
  green: number
  yellow: number
}
export interface Signal {
  east: number
  north: number
  /** Seconds of one round, and how far the round is shifted. */
  cycle: number
  offset: number
  phases: Phase[]
}

/** The signals of a file that has their columns: network.bin, and signs.bin with what hangs over the streets. */
export function readSignals(c: Columns): Signal[] {
  const out: Signal[] = []
  const phases = starts(c.get('signal.phases'))
  for (let i = 0; i < phases.length - 1; i++) {
    const list: Phase[] = []
    let t = 0
    for (let k = phases[i]!; k < phases[i + 1]!; k++) {
      const green = c.get('phase.green')[k]!
      const yellow = c.get('phase.yellow')[k]!
      list.push({ group: c.get('phase.group')[k]!, begin: t, green, yellow })
      t += green + yellow + c.get('phase.red')[k]!
    }
    // The file knows each phase to a fifth of a second, but neighbours must keep exactly the same round or their green wave drifts apart
    out.push({ east: c.get('signal.x')[i]!, north: c.get('signal.y')[i]!, cycle: Math.round(t), offset: c.get('signal.offset')[i]!, phases: list })
  }
  return out
}

/** Seconds since the round of a signal began. */
function clock(s: Signal, ms: number): number {
  const t = (ms / 1000 - s.offset) % s.cycle
  return t < 0 ? t + s.cycle : t
}

/** The light for one of the streets (`axis`) that meet at a signal; `left` is the lane that turns against the traffic. */
export function lightOf(s: Signal, axis: number, left: boolean, ms: number): Light {
  const t = clock(s, ms)
  let seen: Light = LIGHT.red
  for (const p of s.phases) {
    const u = t - p.begin
    if (u < 0 || u >= p.green + p.yellow) continue
    const go = u < p.green
    if (p.group === axis * 2) seen = go ? (left ? LIGHT.clear : LIGHT.green) : LIGHT.yellow
    else if (left && p.group === axis * 2 + 1) return go ? LIGHT.green : LIGHT.yellow
  }
  return seen
}

/** What people see who cross beside the traffic of a street: 0 walk, -1 wait, else the seconds left to reach the other side. */
export function crossingOf(s: Signal, axis: number, ms: number): number {
  const t = clock(s, ms)
  for (const p of s.phases) {
    const u = t - p.begin
    if (p.group === axis * 2 && u >= 0 && u < p.green) return u < Math.max(7, p.green - 9) ? 0 : p.green - u
  }
  return -1
}

export class Network {
  readonly names: readonly string[]
  /** Streets: first point, class, speed limit in mph, flags, name and the junctions at both ends. */
  readonly street: { count: number; class: Column; mph: Column; flags: Column; name: Column; from: Column; to: Column; left: Column; right: Column }
  /** Lanes: street, against its direction or not, kind, width, what waits at the end, and the signal there or -1. */
  readonly lane: { count: number; street: Column; back: Column; kind: Column; width: Column; control: Column; signal: Int32Array; axis: Column }
  /** Links of lane i are numbered first[i] to first[i + 1]. */
  readonly link: { count: number; first: Int32Array; from: Int32Array; to: Column; turn: Column }
  readonly signals: Signal[]
  readonly gates: Gate[] = []
  readonly switches: Switch[] = []
  readonly track: { count: number; kind: Column; mph: Column; operator: Column; line: Column }
  /** Stops of the trolley: the track, the metres along it and a name. */
  readonly stops: { track: number; at: number; name: string }[] = []
  /** Where lanes of src/city/crossings.ts meet ours: traffic leaves the bridge into `ours`, or `ours` leads onto it. */
  readonly bridges: readonly { lane: string; ours: number; leaves: boolean }[]
  private readonly points: Int32Array
  private readonly rails: Int32Array
  private readonly lanePaths = new Map<number, Path>()
  private readonly linkPaths = new Map<number, Path>()
  private readonly trackPaths = new Map<number, Path>()
  private grid: Map<number, number[]> | null = null

  constructor(private readonly c: Columns) {
    this.names = c.info.names as string[]
    this.bridges = c.info.bridges as { lane: string; ours: number; leaves: boolean }[]
    this.points = starts(c.get('street.points'))
    this.street = { count: this.points.length - 1, class: c.get('street.class'), mph: c.get('street.mph'), flags: c.get('street.flags'), name: c.get('street.name'), from: c.get('street.from'), to: c.get('street.to'), left: c.get('street.left'), right: c.get('street.right') }
    const lanes = c.get('lane.street').length
    this.lane = { count: lanes, street: c.get('lane.street'), back: c.get('lane.back'), kind: c.get('lane.kind'), width: c.get('lane.width'), control: c.get('lane.control'), signal: Int32Array.from(c.get('lane.signal'), (s) => s - 1), axis: c.get('lane.axis') }
    const first = starts(c.get('lane.links'))
    const from = new Int32Array(first[lanes]!)
    for (let i = 0; i < lanes; i++) from.fill(i, first[i], first[i + 1])
    this.link = { count: from.length, first, from, to: c.get('link.to'), turn: c.get('link.turn') }

    this.signals = readSignals(c)
    this.rails = starts(c.get('track.points'))
    this.track = { count: this.rails.length - 1, kind: c.get('track.kind'), mph: c.get('track.mph'), operator: c.get('track.name'), line: c.get('track.line') }
    const sw = (k: string): Column => c.get('switch.' + k)
    for (let i = 0; i < sw('track').length; i++) {
      this.switches.push({ track: sw('track')[i]!, at: sw('at')[i]!, forward: sw('forward')[i] === 1, to: sw('to')[i]!, enter: sw('enter')[i]!, onward: sw('onward')[i] === 1 })
    }
    const guards = starts(c.get('gate.tracks'))
    const g = (k: string): Column => c.get('gate.' + k)
    for (let i = 0; i < guards.length - 1; i++) {
      this.gates.push({
        street: g('street')[i]!,
        back: g('back')[i] === 1,
        at: g('s')[i]!,
        mast: [g('x')[i]!, g('y')[i]!, g('h')[i]!],
        heading: g('heading')[i]!,
        reach: g('reach')[i]!,
        arms: (g('flags')[i]! & 1) > 0,
        lamps: (g('flags')[i]! & 2) > 0,
        guards: Array.from({ length: guards[i + 1]! - guards[i]! }, (_, k) => ({ track: c.get('guard.track')[guards[i]! + k]!, at: c.get('guard.at')[guards[i]! + k]! })),
      })
    }
    const s = c.get('stop.track')
    for (let i = 0; i < s.length; i++) this.stops.push({ track: s[i]!, at: c.get('stop.at')[i]!, name: this.names[c.get('stop.name')[i]!]! })
  }

  /** Speed limit of a lane in metres a second. */
  speed(lane: number): number {
    return this.street.mph[this.lane.street[lane]!]! * 0.44704
  }

  streetName(street: number): string {
    return this.names[this.street.name[street]!]!
  }

  /** The middle of a street with its height, from its first junction to its second. */
  streetPath(street: number): Path {
    return line(this.c, 'point', this.points[street]!, this.points[street + 1]!)
  }

  /** The course of a lane in the direction of travel. Computed once; the same array comes back afterwards. */
  lanePath(lane: number): Path {
    return keep(this.lanePaths, lane, () => this.layLane(lane))
  }

  private layLane(lane: number): Path {
    const street = this.lane.street[lane]!
    const a = this.points[street]!
    const n = this.points[street + 1]! - a
    const X = this.c.get('point.x')
    const Y = this.c.get('point.y')
    const H = this.c.get('point.h')
    const L = this.c.get('point.left')
    const R = this.c.get('point.right')
    const s = new Float64Array(n)
    for (let i = 1; i < n; i++) s[i] = s[i - 1]! + Math.hypot(X[a + i]! - X[a + i - 1]!, Y[a + i]! - Y[a + i - 1]!)
    const total = s[n - 1]!
    const first = Math.min(this.c.get('lane.first')[lane]!, total)
    const last = Math.max(total - this.c.get('lane.last')[lane]!, first)
    const taper = Math.min(28, total * 0.4)
    const o0 = this.c.get('lane.start')[lane]!
    const o1 = this.c.get('lane.middle')[lane]!
    const o2 = this.c.get('lane.end')[lane]!
    // Stations: the bends of the street, the ends of the lane and the ends of its tapers
    const at = [first, last]
    for (const q of [taper, total - taper]) if (q > first + 0.5 && q < last - 0.5) at.push(q)
    for (let i = 0; i < n; i++) if (s[i]! > first + 0.05 && s[i]! < last - 0.05 && !at.some((z) => Math.abs(z - s[i]!) < 0.05)) at.push(s[i]!)
    at.sort((p, q) => p - q)
    const back = this.lane.back[lane] === 1
    if (back) at.reverse()
    const out = new Float32Array(at.length * 4)
    let j = 0
    at.forEach((q, i) => {
      if (back) for (j = n - 2; j > 0 && s[j]! > q; ) j--
      else while (j < n - 2 && s[j + 1]! < q) j++
      const f = Math.min(1, Math.max(0, (q - s[j]!) / Math.max(s[j + 1]! - s[j]!, 1e-6)))
      const o = q < taper ? o0 + ((o1 - o0) * q) / Math.max(taper, 1e-6) : q > total - taper ? o2 + ((o1 - o2) * (total - q)) / Math.max(taper, 1e-6) : o1
      const [nx, ny] = this.side(X, Y, a, n, j, f)
      const mix = (v: ArrayLike<number>): number => v[a + j]! * (1 - f) + v[a + j + 1]! * f
      out[i * 4] = mix(X) + nx * o
      out[i * 4 + 1] = mix(Y) + ny * o
      out[i * 4 + 2] = mix(H) + Math.abs(o) * ((mix(o < 0 ? L : R) - 128) / 200)
    })
    return measure(out)
  }

  /** Direction to the right of a street between two of its points, turning evenly from one to the next. */
  private side(X: Column, Y: Column, a: number, n: number, j: number, f: number): [number, number] {
    const dir = (i: number): [number, number] => {
      const k = Math.min(Math.max(i, 0), n - 2)
      const x = X[a + k + 1]! - X[a + k]!
      const y = Y[a + k + 1]! - Y[a + k]!
      const l = Math.hypot(x, y) || 1
      return [x / l, y / l]
    }
    const [bx, by] = dir(j)
    const [px, py] = dir(j - 1)
    const [qx, qy] = dir(j + 1)
    const ux = (px + bx) * (1 - f) + (bx + qx) * f
    const uy = (py + by) * (1 - f) + (by + qy) * f
    const l = Math.hypot(ux, uy) || 1
    return [uy / l, -ux / l]
  }

  /** The curve from the end of one lane to the beginning of the next. */
  linkPath(link: number): Path {
    return keep(this.linkPaths, link, () => curve(this.lanePath(this.link.from[link]!), this.lanePath(this.link.to[link]!)))
  }

  /** The course of a track at the top of its rails. */
  trackPath(track: number): Path {
    return keep(this.trackPaths, track, () => line(this.c, 'rail', this.rails[track]!, this.rails[track + 1]!))
  }

  laneLength(lane: number): number {
    return lengthOfPath(this.lanePath(lane))
  }

  linkLength(link: number): number {
    return lengthOfPath(this.linkPath(link))
  }

  placeOnLane(lane: number, metres: number, out?: Place): Place {
    return placeOnPath(this.lanePath(lane), metres, out)
  }

  placeOnLink(link: number, metres: number, out?: Place): Place {
    return placeOnPath(this.linkPath(link), metres, out)
  }

  placeOnTrack(track: number, metres: number, out?: Place): Place {
    return placeOnPath(this.trackPath(track), metres, out)
  }

  /** What a driver sees who leaves a lane by this link: `LIGHT.green` where no signal stands. */
  lightFor(link: number, ms: number): Light {
    const lane = this.link.from[link]!
    const s = this.lane.signal[lane]!
    if (s < 0) return LIGHT.green
    return this.light(s, this.lane.axis[lane]!, this.link.turn[link] === TURN.left, ms)
  }

  /** The light for one of the streets (`axis`) that meet at a signal. */
  light(signal: number, axis: number, left: boolean, ms: number): Light {
    return lightOf(this.signals[signal]!, axis, left, ms)
  }

  /** Whether people may start to walk beside the traffic of this street. */
  walk(signal: number, axis: number, ms: number): boolean {
    return crossingOf(this.signals[signal]!, axis, ms) === 0
  }

  /** Lanes that pass within `radius` metres of a place. */
  lanesNear(east: number, north: number, radius: number): number[] {
    const cell = 200
    const key = (x: number, y: number): number => (x + 512) * 1024 + y + 512
    if (!this.grid) {
      this.grid = new Map()
      const X = this.c.get('point.x')
      const Y = this.c.get('point.y')
      const of = new Map<number, number[]>()
      for (let l = 0; l < this.lane.count; l++) {
        const s = this.lane.street[l]!
        const list = of.get(s)
        if (list) list.push(l)
        else of.set(s, [l])
      }
      for (const [s, lanes] of of) {
        const seen = new Set<number>()
        for (let i = this.points[s]!; i < this.points[s + 1]! - 1; i++) {
          const n = Math.ceil(Math.hypot(X[i + 1]! - X[i]!, Y[i + 1]! - Y[i]!) / (cell / 2)) || 1
          for (let k = 0; k <= n; k++) seen.add(key(Math.floor((X[i]! + ((X[i + 1]! - X[i]!) * k) / n) / cell), Math.floor((Y[i]! + ((Y[i + 1]! - Y[i]!) * k) / n) / cell)))
        }
        for (const k of seen) {
          const list = this.grid.get(k)
          if (list) list.push(...lanes)
          else this.grid.set(k, [...lanes])
        }
      }
    }
    const found = new Set<number>()
    for (let x = Math.floor((east - radius) / cell); x <= Math.floor((east + radius) / cell); x++) {
      for (let y = Math.floor((north - radius) / cell); y <= Math.floor((north + radius) / cell); y++) {
        for (const l of this.grid.get(key(x, y)) ?? []) if (!found.has(l) && nearPath(this.lanePath(l), east, north, radius)) found.add(l)
      }
    }
    return [...found].sort((a, b) => a - b)
  }
}

function nearPath(p: Path, e: number, n: number, r: number): boolean {
  for (let i = 0; i + 4 < p.length; i += 4) {
    const x = p[i + 4]! - p[i]!
    const y = p[i + 5]! - p[i + 1]!
    const k = Math.min(1, Math.max(0, ((e - p[i]!) * x + (n - p[i + 1]!) * y) / (x * x + y * y || 1)))
    if (Math.hypot(p[i]! + x * k - e, p[i + 1]! + y * k - n) <= r) return true
  }
  return false
}

/** A turning curve that leaves the first path in its direction and joins the second in its own. */
function curve(a: Path, b: Path): Path {
  const from = placeOnPath(a, lengthOfPath(a))
  const to = placeOnPath(b, 0)
  const ax = Math.sin(from.heading)
  const ay = Math.cos(from.heading)
  const bx = Math.sin(to.heading)
  const by = Math.cos(to.heading)
  const x = to.east - from.east
  const y = to.north - from.north
  const d = Math.hypot(x, y)
  let turn = to.heading - from.heading
  turn -= TAU * Math.round(turn / TAU)
  // Handles reach towards the point where both directions meet; a circle comes out where both are equally far away.
  let p = d * 0.36
  let q = p
  const cross = ax * by - ay * bx
  if (Math.abs(turn) > 0.25 && Math.abs(turn) < 2.7) {
    const u = (x * by - y * bx) / cross
    const v = (x * ay - y * ax) / cross
    if (u > 0 && v > 0) {
      const k = (4 / 3) * Math.tan(Math.abs(turn) / 4) / Math.tan(Math.abs(turn) / 2)
      p = Math.min(u * k, d)
      q = Math.min(v * k, d)
    }
  } else if (Math.abs(turn) >= 2.7) p = q = Math.max(d * 0.7, 4)
  const n = d < 0.05 ? 1 : Math.min(24, Math.max(2, Math.ceil(Math.abs(turn) / 0.12), Math.ceil(d / 12)))
  const out = new Float32Array((n + 1) * 4)
  for (let i = 0; i <= n; i++) {
    const t = i / n
    const s = 1 - t
    const w0 = s * s * s + 3 * s * s * t
    const w1 = 3 * s * t * t + t * t * t
    out[i * 4] = from.east * w0 + to.east * w1 + ax * p * 3 * s * s * t - bx * q * 3 * s * t * t
    out[i * 4 + 1] = from.north * w0 + to.north * w1 + ay * p * 3 * s * s * t - by * q * 3 * s * t * t
    out[i * 4 + 2] = from.up * w0 + to.up * w1
  }
  return measure(out)
}

/** A place where a car may stand. */
export interface Parking {
  count: number
  east: Float32Array
  north: Float32Array
  up: Float32Array
  heading: Float32Array
  /** Length and width of the place, metres. */
  length: Float32Array
  width: Float32Array
  /** 1 for places along a kerb, 0 in car parks. */
  kerb: Uint8Array
}

/** Expands `roads/parking.bin`: places along kerbs and mapped stalls one by one, the others from their rows. */
export function readParking(data: ArrayBuffer): Parking {
  const c = readColumns(data)
  const kerbs = c.get('kerb.x').length
  const n = c.get('row.stalls')
  let count = kerbs + c.get('bay.x').length
  for (const k of n) count += k
  const out: Parking = { count, east: new Float32Array(count), north: new Float32Array(count), up: new Float32Array(count), heading: new Float32Array(count), length: new Float32Array(count), width: new Float32Array(count), kerb: new Uint8Array(count) }
  let i = 0
  for (const [name, length, width] of [
    ['kerb', 6.7, 2.3],
    ['bay', 5.5, 2.7],
  ] as const) {
    const x = c.get(name + '.x')
    for (let k = 0; k < x.length; k++, i++) {
      out.east[i] = x[k]!
      out.north[i] = c.get(name + '.y')[k]!
      out.up[i] = c.get(name + '.h')[k]!
      out.heading[i] = c.get(name + '.heading')[k]!
      out.length[i] = length
      out.width[i] = width
      out.kerb[i] = name === 'kerb' ? 1 : 0
    }
  }
  const r = (k: string): Column => c.get('row.' + k)
  for (let j = 0; j < n.length; j++) {
    // a to b: the middle of the row; z: from the middle to where its first line ends
    const zx = r('zx')[j]!
    const zy = r('zy')[j]!
    const ux = (r('bx')[j]! - r('ax')[j]!) / n[j]!
    const uy = (r('by')[j]! - r('ay')[j]!) / n[j]!
    const depth = 2 * Math.hypot(zx, zy)
    const heading = Math.atan2(zx, zy)
    const width = Math.abs(ux * zy - uy * zx) / (depth / 2)
    for (let k = 0; k < n[j]!; k++, i++) {
      const f = (k + 0.5) / n[j]!
      out.east[i] = r('ax')[j]! + ux * (k + 0.5)
      out.north[i] = r('ay')[j]! + uy * (k + 0.5)
      out.up[i] = r('ah')[j]! * (1 - f) + r('bh')[j]! * f
      out.heading[i] = heading
      out.length[i] = depth
      out.width[i] = width
    }
  }
  return out
}

export const WALK = { sidewalk: 0, path: 1, crossing: 2, steps: 3 } as const

/** Sidewalks, paths and crossings for people, as lines that are joined at given places. */
export class Walks {
  readonly count: number
  readonly kind: Column
  /** Usable width, metres. */
  readonly width: Column
  /** For crossings: the signal (or -1) and the street whose green lets people walk. */
  readonly signal: Int32Array
  readonly axis: Column
  /** joints[k]: line a at sa touches line b at sb. */
  readonly joints: { a: Column; sa: Column; b: Column; sb: Column; count: number }
  private readonly first: Int32Array
  private readonly paths = new Map<number, Path>()

  constructor(private readonly c: Columns) {
    this.first = starts(c.get('walk.points'))
    this.count = this.first.length - 1
    this.kind = c.get('walk.kind')
    this.width = c.get('walk.width')
    this.signal = Int32Array.from(c.get('walk.signal'), (s) => s - 1)
    this.axis = c.get('walk.axis')
    this.joints = { a: c.get('joint.a'), sa: c.get('joint.sa'), b: c.get('joint.b'), sb: c.get('joint.sb'), count: c.get('joint.a').length }
  }

  path(i: number): Path {
    return keep(this.paths, i, () => line(this.c, 'spot', this.first[i]!, this.first[i + 1]!))
  }
}

/** Reads a gunzipped `roads/network.bin`. */
export const readNetwork = (data: ArrayBuffer): Network => new Network(readColumns(data))
/** Reads a gunzipped `roads/walks.bin`. */
export const readWalks = (data: ArrayBuffer): Walks => new Walks(readColumns(data))
