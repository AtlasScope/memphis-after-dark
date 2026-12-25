/**
 * Every car downtown, second by second.
 *
 * The page must show the same moment again whenever somebody turns the clock back, so nothing may depend on what was shown
 * before. Time is therefore cut into blocks of half an hour, and each block is always computed from the same beginning:
 * everybody who set off earlier, by a timetable that is a function of the time alone, stands where a usual trip would have
 * brought him, and some minutes of practice form the queues at the lights. Within a block the windows of five minutes
 * continue each other exactly. Where two blocks meet, one takes over from the other car by car (traffic.seam.ts).
 *
 * Drivers follow Stefan Krauss (Microscopic modeling of traffic flow, 1998): as fast as allowed, but never faster than the
 * speed from which they could still stop behind whoever is in front if that one braked. Junctions follow the usual rules:
 * red and green, right on red after a stop, left turns wait for a gap, all-way stops go in order of arrival, ramps mesh.
 */
import { LIGHT, type Network } from '../city/network'
import { hash32 } from '../core/random'
import { school } from '../city/road'
import { bell, KIND, make, MODEL } from '../world/traffic/fleet'
import { SEG, TRAIT } from './traffic.rules'
import type { Streets } from './traffic.streets'

/** Seconds a window lasts, seconds of practice before a block, and how many windows make a block. */
export const WINDOW = 300
export const WARM = 240
export const BLOCK = 6
/** Every window has one sample before its beginning and three from its end on, so that curves can be drawn through them. */
export const BEFORE = 1
export const SAMPLES = BEFORE + WINDOW + 3
/** Trips that set off earlier than this before the beginning have arrived. */
export const EARLIER = 1500

/** How many vehicles set off, as numbers every `step` seconds from `from` (seconds since 1970). */
export interface Demand {
  from: number
  step: number
  /** Vehicles an hour for each vehicle of the average day, for kind (street, motorway) x 3 + toward (both, in, out). */
  rate: Float32Array[]
  /** The same for the routes over the bridges, by the code of the bridge. */
  bridge: Float32Array[]
  /** Share of single trucks and rigs there. */
  single: Float32Array[]
  rig: Float32Array[]
  /** Trucks among all vehicles, compared with the average day. */
  trucks: Float32Array
  /** Extra cars an hour to and from the arena and Beale Street. */
  come: Float32Array
  go: Float32Array
  /** Closed roads, bits as in the file of routes. */
  shut: Uint8Array
}

/** What is closed at railroad crossings and dark at junctions during the window. */
export interface Obstacles {
  /** For each gate of the network the seconds (since 1970) between which it is closed, in pairs. */
  gates: ReadonlyMap<number, readonly number[]>
  /** Signals without power. */
  dark: ReadonlySet<number> | null
  /** Weather: factor on speeds, and on how close drivers follow. */
  speed: number
  headway: number
  /** Blocks on which everybody has to crawl, and at how many metres a second. */
  slow: readonly (readonly [number, number])[]
}

/** Trips that are on the road during a window. */
export interface CoreWindow {
  /** Seconds since 1970 that sample 0 belongs to. */
  from: number
  count: number
  id: Uint32Array
  route: Int32Array
  model: Uint8Array
  trailer: Uint8Array
  /** Second of the first sample of each trip, counted from `from`. */
  begin: Int16Array
  /** Samples of trip k: first[k] to first[k + 1], one a second. */
  first: Int32Array
  /** Metres driven along the route, front bumper. */
  metres: Float32Array
  /** See `TRIP`. */
  flags: Uint8Array
  /** Buses that have left lately: trip, and the moment of it as the last and as this block know it, three numbers each. */
  gone: Float64Array
  /** Milliseconds the computation took. */
  took: number
}

/** The trip begins or ends within the window; it is a bus; it only takes over from, or hands over to, another block. */
export const TRIP = { begins: 1, ends: 2, bus: 4, fadesIn: 8, fadesOut: 16 } as const

/** Trips with a timetable: buses, and the rounds of carriages and pedicabs. */
export interface Scripted {
  id: number
  /** See `KIND`. */
  kind: number
  route: number
  /** Seconds since 1970. */
  starts: number
  /** Metres along the route and the time before which it does not leave, in pairs, with the seconds it stands at least. */
  stops: readonly { at: number; leaves: number; stands: number }[]
  /** Metres along the route and seconds after the start at which the timetable expects it there, in pairs. */
  plan: ArrayLike<number>
  /** An earlier part of the same trip that has to be over, and how many seconds before this one. */
  after: { id: number; seconds: number } | null
}

/** Seconds for which a bus that has left downtown is remembered: until then it has made up for its delay. */
export const REMEMBER = 1500

interface Departure {
  at: number
  route: number
  id: number
  kind: number
  dice: number
  script: Scripted | null
}

/** One of four thousand million, from three whole numbers. */
const dice = (a: number, b: number, c: number): number => hash32(Math.imul(a, 73856093) ^ Math.imul(b, 19349663) ^ Math.imul(c, 83492791))

/** The busiest hour the timetable has room for, as a share of the average day. */
const PEAK = 0.15
const PEAK_BRIDGE = 0.3

/** Everybody who sets off between two moments, in order. */
export function departures(streets: Streets, d: Demand, from: number, to: number, scripted: readonly Scripted[] = [], busesFrom = from, ridesFrom = from): Departure[] {
  const { routes } = streets
  const out: Departure[] = []
  const at = (list: ArrayLike<number>, t: number): number => {
    const x = Math.min(Math.max((t - d.from) / d.step, 0), list.length - 1.001)
    const k = Math.floor(x)
    return list[k]! + (list[k + 1]! - list[k]!) * (x - k)
  }
  const arena = Math.max(...d.come, ...d.go) > 0
  for (let r = 0; r < routes.count; r++) {
    const b = routes.bridge[r]!
    const w = routes.weight[r]!
    // A trip that nobody makes has no timetable
    if (!(w > 0)) continue
    const list = b ? d.bridge[b]! : d.rate[routes.kind[r]! * 3 + routes.toward[r]!]!
    const most = w * (b ? PEAK_BRIDGE : PEAK)
    const every = 3600 / most
    for (let i = Math.floor(from / every) - 1; ; i++) {
      const slot = i * every
      if (slot >= to) break
      const h = dice(r, i, 1)
      const t = slot + (h / 4294967296) * every
      if (t < from || t >= to) continue
      const h2 = dice(r, i, 2)
      if ((h2 >>> 8) / 16777216 >= (w * at(list, t)) / most) continue
      if (routes.closed[r]! & d.shut[Math.min(Math.floor((t - d.from) / d.step), d.shut.length - 1)]!) continue
      const h3 = dice(r, i, 3)
      const x = (h3 >>> 12) / 1048576
      const f = b ? 1 : at(d.trucks, t)
      const rig = b ? at(d.rig[b]!, t) * routes.rigs[r]! : routes.comb[r]! * f
      const single = b ? at(d.single[b]!, t) : routes.su[r]! * f
      out.push({ at: t, route: r, id: h, kind: x < rig ? KIND.rig : x < rig + single ? KIND.single : KIND.car, dice: (h2 & 255) / 256 + (h3 & 4095) / 1048576, script: null })
    }
    if (!arena) continue
    for (const [stream, share, pulse] of [
      [4, routes.come[r]!, d.come],
      [7, routes.go[r]!, d.go],
    ] as const) {
      if (!(share > 1e-5)) continue
      const top = share * 9000
      const gap = 3600 / top
      for (let i = Math.floor(from / gap) - 1; ; i++) {
        const slot = i * gap
        if (slot >= to) break
        const h = dice(r, i, stream)
        const t = slot + (h / 4294967296) * gap
        if (t < from || t >= to) continue
        const h2 = dice(r, i, stream + 1)
        if ((h2 >>> 8) / 16777216 >= (share * at(pulse, t)) / top) continue
        if (routes.closed[r]! & d.shut[Math.min(Math.floor((t - d.from) / d.step), d.shut.length - 1)]!) continue
        out.push({ at: t, route: r, id: h, kind: KIND.car, dice: dice(r, i, stream + 2) / 4294967296, script: null })
      }
    }
  }
  for (const s of scripted) if (s.starts >= (s.kind === KIND.bus ? busesFrom : ridesFrom) && s.starts < to) out.push({ at: s.starts, route: s.route, id: s.id, kind: s.kind, dice: 0.5, script: s })
  out.sort((a, b) => a.at - b.at || a.id - b.id)
  return out
}

const { size: SIZE, from: FROM, to: TO, end: END, at: AT } = SEG

/** Following: seconds of distance, hard and gentle braking, metres a second squared. */
const TAU = 1.2
const BRAKE = 2.6
const SOFT = 1.9
const FAR = 1e9
/** Seconds at a junction after which somebody no longer waits for a gap, and no longer for a car that blocks it. */
const IMPATIENT = 25
const FED_UP = 45
/** Vehicles that can mesh at one ramp. */
const Z = 16

/** Everything outside the streets themselves that decides what happens. */
export interface Surroundings {
  demand: Demand
  obstacles: Obstacles
  scripted: readonly Scripted[]
}

/** State of the streets at one moment. */
export interface Snapshot {
  at: number
  step: number
  count: number
  queue: number
  vehicles: readonly ArrayLike<number>[]
  scripts: (Scripted | null)[]
  streets: readonly ArrayLike<number>[]
  /** Those who mesh: lane, vehicle, link and metres, four numbers each, for the two last steps. */
  ramps: readonly number[][]
  /** Buses that have left, and when. */
  gone: ReadonlyMap<number, number>
}

/** The lights of every link for each second of its cycle, and how long red still lasts. */
interface Lamps {
  base: Int32Array
  clock: Uint8Array
  cycles: number[]
  state: Uint8Array
  red: Uint8Array
}

const lampsOf = new WeakMap<Streets, Lamps>()
function lamps(net: Network, streets: Streets): Lamps {
  const known = lampsOf.get(streets)
  if (known) return known
  const { traits, signal, axis } = streets.rules
  const cycles: number[] = []
  const at = new Map<number, number>()
  const base = new Int32Array(traits.length)
  const clock = new Uint8Array(traits.length)
  const state: number[] = []
  const red: number[] = []
  for (let k = 0; k < traits.length; k++) {
    if (!(traits[k]! & TRAIT.signal)) continue
    const left = (traits[k]! & TRAIT.left) > 0
    const T = Math.round(net.signals[signal[k]!]!.cycle)
    let c = cycles.indexOf(T)
    if (c < 0) c = cycles.push(T) - 1
    clock[k] = c
    const key = signal[k]! * 64 + axis[k]! * 2 + (left ? 1 : 0)
    let b = at.get(key)
    if (b === undefined) {
      at.set(key, (b = state.length))
      for (let t = 0; t < T; t++) state.push(net.light(signal[k]!, axis[k]!, left, t * 1000))
      for (let t = 0; t < T; t++) {
        let n = 0
        while (n < T && state[b + ((t + n) % T)] === LIGHT.red) n++
        red.push(n)
      }
    }
    base[k] = b
  }
  const l = { base, clock, cycles, state: Uint8Array.from(state), red: Uint8Array.from(red) }
  lampsOf.set(streets, l)
  return l
}

/** Computes windows one after the other. Keeps its memory and its compiled code from window to window. */
export interface Core {
  /** Fills the streets as they are at a moment, after some practice. */
  fill(at: number, world: Surroundings, warm?: number): void
  /** Goes on from there and writes down where everybody is. Afterwards the state is that of the next window's first sample. */
  run(world: Surroundings, samples?: number, next?: number): CoreWindow
  save(): Snapshot
  load(s: Snapshot): void
  /** Why each vehicle stands, for tests. */
  why(world: Surroundings): Map<number, string>
}

/** More trips than ever are on the way within one window. */
const MOST = 24576

export function createCore(net: Network, streets: Streets): Core {
  const { rules, routes } = streets
  const limit = rules.limit.slice()
  const { blocks: lanes, length: pieceLength, first: segFirst, segs, traits, from, to, foes, foe, mine, theirs, zip, zips, lag, gate, gateAt, signal, wait } = rules
  const pieces = pieceLength.length
  const links = pieces - lanes
  const { base, clock: clockOf, cycles, state: lit, red } = lamps(net, streets)
  // Links that end in each block
  const intoFirst = new Int32Array(lanes + 1)
  for (let k = 0; k < links; k++) intoFirst[to[k]! + 1]!++
  for (let p = 0; p < lanes; p++) intoFirst[p + 1]! += intoFirst[p]!
  const into = Int32Array.from({ length: links }, (_, k) => k).sort((a, b) => to[a]! - to[b]! || a - b)

  // Vehicles
  const seg = new Int32Array(MOST)
  const last = new Int32Array(MOST)
  const piece = new Int32Array(MOST)
  const pos = new Float32Array(MOST) // on the piece
  const d = new Float64Array(MOST) // along the route
  const v = new Float32Array(MOST)
  const next = new Float32Array(MOST)
  const len = new Float32Array(MOST)
  const pull = new Float32Array(MOST)
  const pace = new Float32Array(MOST)
  const room = new Float32Array(MOST)
  const halted = new Uint16Array(MOST)
  const refused = new Uint16Array(MOST) // seconds at a junction although no light was red
  const wake = new Int32Array(MOST) // nothing changes for him before this step
  const hold = new Int32Array(MOST) // whoever he waits for, -1 if it is a light or a gap
  const ahead = new Int32Array(MOST)
  const behind = new Int32Array(MOST)
  const state = new Uint8Array(MOST) // 0 not yet, 1 on the road, 2 gone
  const model = new Uint8Array(MOST)
  const trailer = new Uint8Array(MOST)
  const routeOf = new Int32Array(MOST)
  const identity = new Uint32Array(MOST)
  const starts = new Float64Array(MOST)
  const bus = new Uint8Array(MOST) // has a timetable
  const stop = new Int16Array(MOST) // next stop of a bus
  const stood = new Uint16Array(MOST)
  let scripts: (Scripted | null)[] = []
  let gone = new Map<number, number>()

  // Streets: who is last on each piece, who left it last and where on his way its end is, or would be if he left it earlier
  const back = new Int32Array(pieces)
  const left = new Int32Array(pieces)
  const leftAt = new Float64Array(pieces)
  // Room promised to those who are on their way through a junction, by the block they go to
  const booked = new Float32Array(lanes)
  // Links: how soon somebody comes, written in one step and read in the next; since when somebody waits at a stop sign
  const eta = [new Float32Array(links), new Float32Array(links)] as const
  const etaAt = [new Int32Array(links), new Int32Array(links)] as const
  const waits = new Int32Array(links)
  const waitsAt = new Int32Array(links)
  // Lanes that several links end in: who comes, over which of them, and how far he still has to go
  const zipCount = [new Uint8Array(zips), new Uint8Array(zips)] as const
  const zipWho = [new Int32Array(zips * Z), new Int32Array(zips * Z)] as const
  const zipFar = [new Float32Array(zips * Z), new Float32Array(zips * Z)] as const
  const zipLink = [new Int32Array(zips * Z), new Int32Array(zips * Z)] as const
  const phase = new Int32Array(cycles.length)
  const trait = new Uint8Array(links)

  // Who is on the road, who waits for a place on it
  const active = new Int32Array(MOST)
  let count = 0
  const waiting = new Int32Array(MOST)
  let queue = 0

  // Samples as they come: who, and how far
  let cap = 1 << 20
  let who = new Uint16Array(cap)
  let far = new Float32Array(cap)
  let samples = 0

  // The window at hand
  let now = 0
  let tau = TAU
  let bt = BRAKE * TAU
  let soft = SOFT * TAU
  let gates: Obstacles['gates'] = new Map()
  let reasons: Map<number, string> | null = null
  let leads = -1
  /** Who stood in the way when somebody last asked `clear` or `fits`. */
  let stander = -1
  /** Vehicles below this number are known, the first of them that has not set off yet. */
  let known = 0
  let upTo = 0
  let step = 0

  /** 0 red, 1 has to stop first, 2 gives way, 3 goes; plus 8 while the light is yellow. */
  const rankOf = (k: number): number => {
    const t = trait[k]!
    if (t & TRAIT.signal) {
      const light = lit[base[k]! + phase[clockOf[k]!]!]!
      return light === LIGHT.red ? 0 : light === LIGHT.yellow ? 11 : light === LIGHT.clear ? 2 : 3
    }
    if (t & TRAIT.stop) return 1
    if (t & TRAIT.yield) return 2
    return t & TRAIT.left ? 2 : 3
  }

  /** Whether the way through the junction is free for vehicle i on link k. */
  const clear = (i: number, k: number, mineRank: number, distance: number): boolean => {
    const patience = refused[i]!
    const speed = v[i]!
    const was = (step + 1) & 1
    const etas = eta[was]
    const stamps = etaAt[was]
    for (let f = foes[k]!, end = foes[k + 1]!; f < end; f++) {
      const other = foe[f]!
      const p = lanes + other
      // Somebody is on the other curve and has not cleared the shared place
      if (patience < FED_UP) {
        const tail = back[p]!
        if (tail >= 0 && pos[tail]! - len[tail]! < theirs[f]! + 0.4) {
          stander = tail
          return false
        }
        const gone = left[p]!
        if (gone >= 0 && state[gone] === 1 && pieceLength[p]! + d[gone]! - leftAt[p]! - len[gone]! < theirs[f]! + 0.4) {
          stander = gone
          return false
        }
      }
      if (patience > IMPATIENT) continue
      const r = rankOf(other) & 7
      if (r === 0 || r < mineRank) continue
      if (r === 1 && mineRank === 1) {
        // Stop signs all round: first come, first served
        if (waitsAt[other]! >= step - 1 && (waits[other]! < waits[k]! || (waits[other] === waits[k] && other < k))) return false
        continue
      }
      if (stamps[other] !== step - 1) continue
      const t = etas[other]!
      if (r === mineRank) {
        // Equal rights: whoever is nearer goes
        const me = distance / Math.max(speed, 1.5)
        if (t < me - 0.05 || (Math.abs(t - me) <= 0.05 && other < k)) return false
        continue
      }
      const through = distance + mine[f]! + len[i]! + 1
      const need = speed > 3 ? through / speed : Math.sqrt((2 * through) / pull[i]!)
      // The longer one waits, the smaller the gap one takes
      if (t < need * (patience > 12 ? 0.75 : 1) + 0.6) return false
    }
    return true
  }

  /** Whether vehicle i fits behind the junction, so that he does not stand in it. */
  const fits = (i: number, g: number): boolean => {
    const need = Math.min(len[i]!, 15) + 1.5
    let space = 0
    for (let h = g + 1; h <= last[i]!; h++) {
      const p = segs[h * SIZE]! | 0
      const b = back[p]!
      // Where the last one would stand if he braked now
      if (b >= 0) {
        const room = space + pos[b]! - len[b]! - segs[h * SIZE + FROM]! + (v[b]! * v[b]!) / 5 - (p < lanes ? booked[p]! : 0) >= need
        if (!room) stander = b
        return room
      }
      space += segs[h * SIZE + TO]! - segs[h * SIZE + FROM]!
      if (space - (p < lanes ? booked[p]! : 0) >= need) return true
    }
    return true
  }

  /** Where there is no room to wait between one crossing and the next, nobody starts before both are free. `far`: metres to the first. */
  const beyond = (i: number, g: number, far: number): boolean => {
    const need = Math.min(len[i]!, 15) + 1.5
    let space = 0
    let there = far + segs[g * SIZE + TO]! - segs[g * SIZE + FROM]!
    for (let h = g + 1; h <= last[i]!; h++) {
      const p = segs[h * SIZE]! | 0
      if (p >= lanes && trait[p - lanes]! & 15) {
        const r = rankOf(p - lanes)
        if (r === 0) return false
        if (trait[p - lanes]! & TRAIT.foes && !clear(i, p - lanes, Math.min(r & 7, 3), there)) return false
      }
      const size = segs[h * SIZE + TO]! - segs[h * SIZE + FROM]!
      space += size
      there += size
      if (space >= need) return true
    }
    return true
  }

  /** Whether somebody who stands waits for himself in the end, one behind the other all the way round, so that nobody would ever move again. */
  const ring = (i: number): boolean => {
    let j = stander
    for (let n = 0; n < 48 && j >= 0; n++) {
      if (j === i) return true
      if (state[j] !== 1 || v[j]! > 0.3) return false
      j = hold[j]!
    }
    return false
  }

  /** Who stands in the way there, for tests. */
  const blocker = (i: number, g: number): number => {
    for (let h = g + 1; h <= last[i]!; h++) if (back[segs[h * SIZE]!]! >= 0) return back[segs[h * SIZE]!]!
    return -1
  }

  /** Speed at which one can still stop before the rails, if a train is near. */
  const rails = (at: number, here: number, speed: number): number => {
    const until = gates.get(at)
    if (!until || here < (speed * speed) / 6.4 - 1) return FAR
    for (let q = 0; q < until.length; q += 2) if (now >= until[q]! && now < until[q + 1]!) return -soft + Math.sqrt(soft * soft + 2 * SOFT * Math.max(here, 0))
    return FAR
  }

  /** Puts a vehicle into the row of a piece, behind everybody who is farther along. */
  const enqueue = (i: number, p: number): void => {
    let b = back[p]!
    let a = -1
    while (b >= 0 && pos[b]! < pos[i]!) {
      a = b
      b = ahead[b]!
    }
    ahead[i] = b
    behind[i] = a
    if (b >= 0) behind[b] = i
    if (a >= 0) ahead[a] = i
    else back[p] = i
    piece[i] = p
    if (p >= lanes) booked[to[p - lanes]!]! += len[i]! + 2.5
  }
  const dequeue = (i: number): void => {
    const p = piece[i]!
    const a = ahead[i]!
    const b = behind[i]!
    if (a >= 0) behind[a] = b
    if (b >= 0) ahead[b] = a
    else back[p] = a
    if (p >= lanes) booked[to[p - lanes]!]! -= len[i]! + 2.5
  }

  /** Who is farthest along on a piece. */
  const foremost = (p: number): number => {
    let w = back[p]!
    while (w >= 0 && ahead[w]! >= 0) w = ahead[w]!
    return w
  }
  /** Distance that vehicle w needs to somebody in front of him who has this speed. */
  const reach = (w: number, speed: number): number => room[w]! + v[w]! * tau + Math.max(0, (v[w]! * v[w]! - speed * speed) / (2 * BRAKE))

  /** Lets vehicle i in where he belongs if nobody is in the way. */
  const enter = (i: number, speed: number, least: number): boolean => {
    const p = segs[seg[i]! * SIZE]! | 0
    let a = -1
    let b = back[p]!
    while (b >= 0 && pos[b]! < pos[i]!) {
      a = b
      b = ahead[b]!
    }
    let gap = 200
    let there = 0
    if (b >= 0) {
      gap = pos[b]! - len[b]! - pos[i]! - room[i]!
      there = v[b]!
    } else {
      const l = left[p]!
      if (l >= 0 && state[l] === 1) gap = pieceLength[p]! + d[l]! - leftAt[p]! - len[l]! - pos[i]! - room[i]!
    }
    if (gap < least) return false
    // Nor may anybody be about to come round the corner
    if (a < 0 && p < lanes && booked[p]! > 0.1 && pos[i]! - len[i]! < 3) return false
    // Whoever comes from behind must be able to stop
    const tail = pos[i]! - len[i]!
    if (a >= 0) {
      if (tail - pos[a]! < reach(a, speed)) return false
    } else if (p < lanes) {
      for (let q = intoFirst[p]!; q < intoFirst[p + 1]!; q++) {
        const k = into[q]!
        const on = foremost(lanes + k)
        const w = on >= 0 ? on : foremost(from[k]!)
        if (w < 0 || (on < 0 && (seg[w]! >= last[w]! || segs[(seg[w]! + 1) * SIZE]! !== lanes + k))) continue
        // Metres until he comes in, and how far down the lane that is
        const h = seg[w]! + (on >= 0 ? 1 : 2)
        const there = segs[h * SIZE + AT]! - segs[seg[w]! * SIZE + AT]! - (pos[w]! - segs[seg[w]! * SIZE + FROM]!) - segs[h * SIZE + FROM]!
        if (there + tail < reach(w, speed)) return false
      }
    }
    v[i] = Math.min(speed, Math.max(0, -bt + Math.sqrt(bt * bt + there * there + 2 * BRAKE * gap)))
    state[i] = 1
    enqueue(i, p)
    active[count++] = i
    return true
  }

  /**
   * Speed at which vehicle i finds his place where two streams become one, `far` metres ahead. Whoever can be there first
   * leads, and everybody else follows him as if he were already in the same lane, so that the gap is there in time.
   */
  const mesh = (i: number, k: number, rest: number): number => {
    const far = rest + lag[k]!
    const is = (step & 1) as 0 | 1
    const was = (is ^ 1) as 0 | 1
    const z = zip[k]!
    const o = z * Z
    const comers = zipWho[was]
    const speed = v[i]!
    const mine = Math.sqrt(speed * speed + 4 * far) - speed
    let best = FAR
    leads = -1
    for (let q = o, e = o + zipCount[was][z]!; q < e; q++) {
      const w = comers[q]!
      if (zipLink[was][q] === k || state[w] !== 1) continue
      const pace_ = v[w]!
      const there = zipFar[was][q]! - pace_
      if (there <= 0) continue
      const their = Math.sqrt(pace_ * pace_ + 4 * there) - pace_
      if (their > mine || (their === mine && w > i)) continue
      const gap = far - there - len[w]! - room[i]!
      const keep = -bt + Math.sqrt(bt * bt + pace_ * pace_ + 2 * BRAKE * Math.max(gap, 0))
      if (keep < best) {
        best = far > 12 ? Math.max(keep, speed - 2.5) : keep
        leads = w
      }
    }
    const c = zipCount[is][z]!
    if (c < Z) {
      zipWho[is][o + c] = i
      zipFar[is][o + c] = far
      zipLink[is][o + c] = k
      zipCount[is][z] = c + 1
    }
    return best
  }

  /** What everybody does next, from what all see now. */
  const decide = (): void => {
    const is = step & 1
    const etas = eta[is]
    const stamps = etaAt[is]
    const lastStep = reasons
    zipCount[is].fill(0)
    for (let a = 0; a < count; a++) {
      const i = active[a]!
      const speed = v[i]!
      const lead = ahead[i]!
      if (speed === 0) {
        if (wake[i]! > step) {
          next[i] = 0
          if (lastStep) lastStep.set(i, 'red')
          continue
        }
        // Standing behind somebody who stands
        if (lead >= 0 && v[lead] === 0 && pos[lead]! - len[lead]! - pos[i]! < room[i]! + 0.6) {
          next[i] = 0
          hold[i] = lead
          if (lastStep) lastStep.set(i, `behind ${lead}`)
          continue
        }
      }
      const cruise = limit[piece[i]!]! * pace[i]!
      // Nothing within reach when he last looked
      if (wake[i]! > step && speed >= cruise * 0.98 && (lead < 0 || pos[lead]! - len[lead]! - pos[i]! > speed * 4)) {
        next[i] = cruise
        continue
      }
      let g = seg[i]!
      let j = g * SIZE
      const p0 = piece[i]!
      const x = pos[i]!
      let rem = segs[j + TO]! - x
      let want = Math.min(cruise, speed + pull[i]! * (speed > 9 ? 9 / speed : 1))
      const look = 10 + speed * 1.8 + (speed * speed) / (2 * SOFT)
      let reason = ''
      let coast = true
      let holds = -1
      // Bends, the end of the way
      if (rem < look) {
        const e = segs[j + END]!
        want = Math.min(want, -soft + Math.sqrt(soft * soft + e * e + 2 * SOFT * Math.max(rem, 0)))
      }
      // Whoever is in front. The tail of the one who left this piece last may still be on it, but behind him somebody else may
      // have come out of another street, so that the search goes on until there is a vehicle on a piece.
      let gap = FAR
      let front = -1
      let found = lead >= 0
      if (found) {
        gap = pos[lead]! - len[lead]! - x
        front = lead
      }
      const past = left[p0]!
      if (past >= 0 && state[past] === 1) {
        const tail = d[past]! - leftAt[p0]! - len[past]!
        const there = pieceLength[p0]! - x + tail
        if (tail < 4 && there < gap) {
          gap = there
          front = past
        }
      }
      if (p0 < lanes && gate[p0]! >= 0 && x < gateAt[p0]! + 0.5) {
        want = Math.min(want, rails(gate[p0]!, gateAt[p0]! - x, speed))
        coast = false
      }
      if (p0 >= lanes && zip[p0 - lanes]! >= 0) {
        want = Math.min(want, mesh(i, p0 - lanes, rem))
        if (lastStep && leads >= 0) reason = `behind ${leads} who meshes`
        coast = false
      }
      const end = last[i]!
      while (rem < look && g < end) {
        g++
        j += SIZE
        const p = segs[j]! | 0
        const begins = segs[j + FROM]!
        const size = segs[j + TO]! - begins
        if (p >= lanes) {
          const k = p - lanes
          const t = trait[k]!
          if (t & 31) {
            coast = false
            const r = rankOf(k)
            const line = rem - 0.6
            let go = true
            stander = -1
            if (r === 0) {
              // Right on red after a stop, where nothing comes
              go = (t & TRAIT.right) > 0 && halted[i]! > 1 && line < 2.5 && clear(i, k, 1, Math.max(line, 0))
              if (!go && speed === 0 && line < 2.5 && !(t & TRAIT.right)) wake[i] = step + red[base[k]! + phase[clockOf[k]!]!]!
            } else if (r === 11) go = line < (speed * speed) / 6 + (speed > 6 ? speed * 0.4 : 0) || ((t & TRAIT.left) > 0 && line < 1.5 && clear(i, k, 2, 0))
            else if (r === 1) {
              if (line < 2.5 && speed < 0.5) {
                if (fits(i, g)) {
                  if (waitsAt[k]! < step - 1) waits[k] = step
                  waitsAt[k] = step
                  go = halted[i]! > 0 && clear(i, k, 1, Math.max(line, 0)) && beyond(i, g, Math.max(line, 0))
                } else go = false
              } else go = false
            } else if (t & TRAIT.foes && line < speed * (r === 3 ? 2.5 : 4) + 8) go = clear(i, k, r, Math.max(line, 0))
            if (go && r !== 1 && t & 15 && line < speed * 2 + 5) go = fits(i, g) && beyond(i, g, Math.max(line, 0))
            // One of a ring has to give in and to squeeze into the junction
            if (!go && r !== 0 && speed < 0.3 && refused[i]! > 20 && line < 3) go = ring(i)
            if (!go) {
              holds = stander
              if (lastStep) reason = `line ${k} rank ${r}${fits(i, g) ? '' : ` full behind ${blocker(i, g)}`}${r && !clear(i, k, r & 3 || 3, Math.max(line, 0)) ? ' crossed' : ''}${beyond(i, g, Math.max(line, 0)) ? '' : ' no room between'}`
              // Whoever stands in the middle of a junction squeezes through soon, or two such would wait for each other
              if (r !== 0 && line < 3 && speed < 1) refused[i] = Math.min(refused[i]! + (p0 < lanes && pieceLength[p0]! < len[i]! ? 7 + (i & 3) : 1), 60000)
              want = line < 0.3 ? 0 : Math.min(want, -soft + Math.sqrt(soft * soft + 2 * SOFT * line))
              break
            }
            // Announces himself to those who have to wait for him
            if (speed > 1 && r > 1 && t & TRAIT.foes) {
              const s = rem / speed
              if (stamps[k] !== step || s < etas[k]!) {
                stamps[k] = step
                etas[k] = s
              }
            }
            if (zip[k]! >= 0) {
              want = Math.min(want, mesh(i, k, rem + size))
              if (lastStep && leads >= 0) reason = `behind ${leads} who meshes`
            }
          }
        } else if (gate[p]! >= 0 && gateAt[p]! > begins) {
          want = Math.min(want, rails(gate[p]!, rem + gateAt[p]! - begins, speed))
          coast = false
        }
        if (!found) {
          let b = back[p]!
          while (b >= 0 && pos[b]! < begins) b = ahead[b]!
          const l = b >= 0 ? b : left[p]!
          if (l >= 0 && state[l] === 1) {
            const tail = b >= 0 ? pos[b]! - begins - len[b]! : pieceLength[p]! - begins + d[l]! - leftAt[p]! - len[l]!
            found = b >= 0
            if (rem + tail < gap && (found || tail < size + 4)) {
              gap = rem + tail
              front = l
            }
          }
        }
        rem += size
        if (coast && segs[j + END]! < speed) rem = Math.min(rem, look)
      }
      if (front >= 0) {
        const other = v[front]!
        const keep = -bt + Math.sqrt(bt * bt + other * other + 2 * BRAKE * Math.max(gap - room[i]!, 0))
        if (keep < want) {
          want = keep
          holds = front
          if (lastStep) reason = `behind ${front}`
        }
      }
      // Bus stops
      if (bus[i]) {
        // Where nobody waits it only stops if it is ahead of the timetable
        const { stops } = scripts[i]!
        while (stop[i]! < stops.length && stood[i] === 0 && stops[stop[i]!]!.stands === 0 && stops[stop[i]!]!.at - d[i]! < look && now >= stops[stop[i]!]!.leaves) stop[i] = stop[i]! + 1
      }
      if (bus[i] && stop[i]! < scripts[i]!.stops.length) {
        const h = scripts[i]!.stops[stop[i]!]!
        const at = h.at - d[i]!
        if (at < look) {
          if (at < 1.5 && speed < 0.6) {
            stood[i] = stood[i]! + 1
            want = 0
            if (stood[i]! >= h.stands && now >= h.leaves) {
              stop[i] = stop[i]! + 1
              stood[i] = 0
            }
          } else want = Math.min(want, -soft + Math.sqrt(soft * soft + 2 * SOFT * Math.max(at, 0)))
        }
      }
      // Far from everything he need not look again for some seconds
      if (coast && want >= cruise && !bus[i]) {
        const free = Math.min(rem, front >= 0 ? gap - room[i]! : rem) - look
        if (free > speed) wake[i] = step + 1 + Math.min(Math.floor(free / speed), 12)
      }
      // Nobody brakes harder than tyres do
      const to_ = Math.max(want, speed - 7.5)
      hold[i] = holds
      next[i] = to_ < 0.08 ? 0 : to_
      if (lastStep && to_ >= 0.3) lastStep.set(i, `moves ${to_.toFixed(1)} on ${p0}`)
      else if (lastStep) lastStep.set(i, `${reason || 'end'}, for ${halted[i]!} s, refused ${refused[i]!}`)
    }
  }

  /** Everybody moves at once. */
  const move = (): void => {
    let kept = 0
    for (let a = 0; a < count; a++) {
      const i = active[a]!
      const speed = next[i]!
      v[i] = speed
      if (speed < 0.3) halted[i] = Math.min(halted[i]! + 1, 60000)
      else if (speed > 2) halted[i] = 0
      let g = seg[i]!
      if (speed > 0) {
        d[i] = d[i]! + speed
        pos[i] = pos[i]! + speed
        while (pos[i]! >= segs[g * SIZE + TO]! && g < last[i]!) {
          const p = piece[i]!
          dequeue(i)
          left[p] = i
          leftAt[p] = segs[(g + 1) * SIZE + AT]! + pieceLength[p]! - segs[g * SIZE + TO]!
          refused[i] = 0
          pos[i] = segs[(g + 1) * SIZE + FROM]! + pos[i]! - segs[g * SIZE + TO]!
          seg[i] = ++g
          enqueue(i, segs[g * SIZE]! | 0)
        }
      }
      if (g === last[i] && pos[i]! >= segs[g * SIZE + TO]! - 0.8 && (speed < 0.5 || routes.ends[routeOf[i]!]! & 2)) {
        dequeue(i)
        state[i] = 2
        // The moment at which its front passed the end of the route
        if (bus[i]) gone.set(identity[i]!, now + 1 + (segs[g * SIZE + TO]! - pos[i]!) / Math.max(speed, 1))
        continue
      }
      active[kept++] = i
    }
    count = kept
    // Where two streams met side by side, whoever is ahead now leads
    for (let a = 0; a < count; a++) {
      const i = active[a]!
      const f = ahead[i]!
      if (f < 0 || pos[f]! >= pos[i]!) continue
      const next_ = ahead[f]!
      const b = behind[i]!
      ahead[i] = next_
      behind[i] = f
      ahead[f] = i
      behind[f] = b
      if (next_ >= 0) behind[next_] = i
      if (b >= 0) ahead[b] = f
      else back[piece[i]!] = f
    }
  }
  const grow = (): void => {
    cap *= 2
    const w = new Uint16Array(cap)
    w.set(who)
    who = w
    const f = new Float32Array(cap)
    f.set(far)
    far = f
  }

  /** One second. */
  const tick = (): void => {
    for (let c = 0; c < cycles.length; c++) phase[c] = now % cycles[c]!
    while (upTo < known && starts[upTo]! < now + 1) waiting[queue++] = upTo++
    let kept = 0
    for (let w = 0; w < queue; w++) {
      const i = waiting[w]!
      const before = scripts[i]?.after
      if (before && !(now >= (gone.get(before.id) ?? FAR * 4) + before.seconds)) {
        waiting[kept++] = i
        continue
      }
      // Those who come from outside arrive at speed, the others pull out of a parking place
      const rolling = (routes.ends[routeOf[i]!]! & 1) > 0 || seg[i]! > segFirst[routeOf[i]!]!
      if (!enter(i, rolling ? limit[segs[seg[i]! * SIZE]! | 0]! * pace[i]! : 0, rolling ? 6 : 1)) waiting[kept++] = i
    }
    queue = kept
    decide()
    move()
    now++
    step++
  }

  /** Prepares for the seconds from now on: the weather, the lights, the rails, and everybody who sets off until then. */
  const prepare = (world: Surroundings, seconds: number): void => {
    const { demand, obstacles, scripted } = world
    tau = TAU * obstacles.headway
    bt = BRAKE * tau
    soft = SOFT * tau
    gates = obstacles.gates
    limit.set(rules.limit)
    for (const [k, v] of obstacles.slow) limit[k] = Math.min(limit[k]!, v)
    trait.set(traits)
    // Without power every junction is an all-way stop
    if (obstacles.dark) for (let k = 0; k < links; k++) if (trait[k]! & TRAIT.signal && obstacles.dark.has(signal[k]!)) trait[k] = (trait[k]! & ~TRAIT.signal) | TRAIT.stop
    add(departures(streets, demand, now, now + seconds, scripted), obstacles)
  }

  /** Adds trips, wherever they are at this moment. */
  const add = (list: readonly Departure[], obstacles: Obstacles): void => {
    for (const p of list) {
      if (known === MOST - 1) break
      const i = known
      const m = make(p.kind, p.kind === KIND.single ? bell(p.dice, school(p.at * 1000)) : p.dice)
      const pacing = m.pace * obstacles.speed
      const end = segFirst[p.route + 1]! - 1
      let g = segFirst[p.route]!
      let x = segs[g * SIZE + FROM]!
      if (p.at < now && p.script) {
        // The timetable says where a bus is
        const { plan } = p.script
        let q = 0
        while (q + 3 < plan.length && plan[q + 3]! < now - p.at) q += 2
        if (q + 3 >= plan.length) {
          gone.set(p.id, p.at + plan[plan.length - 1]!)
          continue
        }
        const f = (now - p.at - plan[q + 1]!) / Math.max(plan[q + 3]! - plan[q + 1]!, 1)
        const metres = plan[q]! + (plan[q + 2]! - plan[q]!) * Math.max(0, f)
        while (g < end && segs[(g + 1) * SIZE + AT]! <= metres) g++
        x = segs[g * SIZE + FROM]! + metres - segs[g * SIZE + AT]!
      } else if (p.at < now) {
        // Has been on the way for a while: as far as a usual trip gets in that time
        let t = now - p.at
        for (; g <= end; g++) {
          const j = g * SIZE
          const size = segs[j + TO]! - segs[j + FROM]!
          const after = g < end ? segs[j + SIZE]! | 0 : 0
          const need = size / (limit[segs[j]! | 0]! * Math.min(pacing, 1.1)) + (after >= lanes ? wait[after - lanes]! : 0)
          if (t < need) {
            x = segs[j + FROM]! + (size * t) / need
            break
          }
          t -= need
        }
        if (g > end) continue
      }
      known++
      starts[i] = p.at
      identity[i] = p.id
      routeOf[i] = p.route
      model[i] = m.model
      trailer[i] = m.trailer
      len[i] = m.length
      pull[i] = m.pull
      pace[i] = pacing
      room[i] = 2 + 1.4 * ((p.id & 255) / 255)
      seg[i] = g
      last[i] = end
      pos[i] = x
      d[i] = segs[g * SIZE + AT]! + x - segs[g * SIZE + FROM]!
      v[i] = halted[i] = refused[i] = wake[i] = state[i] = stop[i] = stood[i] = 0
      ahead[i] = behind[i] = hold[i] = -1
      bus[i] = p.script ? 1 : 0
      scripts[i] = p.script
      // Buses have served the stops behind them, but not the one they stand at
      if (p.script) while (stop[i]! < p.script.stops.length && p.script.stops[stop[i]!]!.at < d[i]! - 1) stop[i] = stop[i]! + 1
      if (p.at < now) {
        upTo = known
        if (!enter(i, limit[segs[g * SIZE]! | 0]! * 0.85 * Math.min(pacing, 1.1), 1)) waiting[queue++] = i
      }
    }
  }

  const vehicles = [seg, last, piece, pos, d, v, len, pull, pace, room, halted, refused, wake, ahead, behind, state, model, trailer, routeOf, identity, starts, bus, stop, stood, hold]
  const street = [back, left, leftAt, booked, eta[0], eta[1], etaAt[0], etaAt[1], waits, waitsAt]

  /** Forgets those who have arrived, so that the list does not grow from window to window. */
  const tidy = (): void => {
    const number = new Int32Array(known + 1).fill(-1)
    let n = 0
    for (let i = 0; i < known; i++) if (state[i] !== 2) number[i] = n++
    const renumber = (a: Int32Array, upto: number): void => {
      for (let i = 0; i < upto; i++) if (a[i]! >= 0) a[i] = number[a[i]!]!
    }
    renumber(ahead, known)
    renumber(behind, known)
    renumber(hold, known)
    renumber(back, pieces)
    renumber(left, pieces)
    renumber(active, count)
    renumber(waiting, queue)
    // Whoever has arrived becomes somebody who never sets off
    for (const z of zipWho) for (let i = 0; i < z.length; i++) z[i] = z[i]! < known && number[z[i]!]! >= 0 ? number[z[i]!]! : MOST - 1
    for (let i = 0; i < known; i++) {
      const to = number[i]!
      if (to < 0 || to === i) continue
      for (const a of vehicles) a[to] = a[i]!
      scripts[to] = scripts[i]!
    }
    known = upTo = n
    scripts.length = n
    for (const [id, at] of gone) if (at < now - REMEMBER) gone.delete(id)
  }

  /** Samples in the order of the trips. */
  const collect = (from: number, rounds: readonly number[], clock: number): CoreWindow => {
    const n = known
    const per = new Int32Array(n)
    for (let s = 0; s < samples; s++) per[who[s]!]!++
    const number = new Int32Array(n).fill(-1)
    let trips = 0
    for (let i = 0; i < n; i++) if (per[i]! > 1) number[i] = trips++
    const out: CoreWindow = {
      from,
      count: trips,
      id: new Uint32Array(trips),
      route: new Int32Array(trips),
      model: new Uint8Array(trips),
      trailer: new Uint8Array(trips),
      begin: new Int16Array(trips),
      first: new Int32Array(trips + 1),
      metres: new Float32Array(samples),
      flags: new Uint8Array(trips),
      gone: Float64Array.from([...gone].flatMap(([id, at]) => [id, at, at])),
      took: 0,
    }
    for (let i = 0; i < n; i++) {
      const k = number[i]!
      if (k < 0) continue
      out.first[k + 1] = per[i]!
      out.id[k] = identity[i]!
      out.route[k] = routeOf[i]!
      out.model[k] = model[i]!
      out.trailer[k] = trailer[i]!
      out.flags[k] = (state[i] === 2 ? TRIP.ends : 0) | (model[i] === MODEL.citybus ? TRIP.bus : 0)
    }
    for (let k = 0; k < trips; k++) out.first[k + 1]! += out.first[k]!
    const filled = new Int32Array(trips)
    for (let q = 0; q < rounds.length; q++) {
      const end = q + 1 < rounds.length ? rounds[q + 1]! : samples
      for (let j = rounds[q]!; j < end; j++) {
        const k = number[who[j]!]!
        if (k < 0) continue
        const c = filled[k]!
        if (c === 0) {
          out.begin[k] = q
          if (q > 0) out.flags[k]! |= TRIP.begins
        }
        out.metres[out.first[k]! + c] = far[j]!
        filled[k] = c + 1
      }
    }
    out.took = performance.now() - clock
    return out
  }

  const save = (): Snapshot => ({
    at: now,
    step,
    count,
    queue,
    vehicles: [...vehicles.map((a) => a.slice(0, known)), active.slice(0, count), waiting.slice(0, queue)],
    scripts: scripts.slice(0, known),
    gone: new Map(gone),
    streets: street.map((a) => a.slice()),
    ramps: zipCount.map((c, s) => {
      const out: number[] = []
      for (let z = 0; z < zips; z++) for (let q = z * Z; q < z * Z + c[z]!; q++) out.push(z, zipWho[s as 0]![q]!, zipLink[s as 0]![q]!, zipFar[s as 0]![q]!)
      return out
    }),
  })

  return {
    fill(at, world, warm = WARM) {
      now = at - warm
      step = 0
      count = queue = known = upTo = 0
      scripts = []
      gone = new Map()
      back.fill(-1)
      left.fill(-1)
      booked.fill(0)
      waitsAt.fill(-9)
      for (const s of [0, 1] as const) {
        etaAt[s].fill(-9)
        zipCount[s].fill(0)
      }
      add(departures(streets, world.demand, now - EARLIER, now, world.scripted, now - 3600, now - 86400), world.obstacles)
      prepare(world, warm)
      while (now < at) tick()
    },
    run(world, amount = SAMPLES, next = WINDOW) {
      const clock = performance.now()
      tidy()
      const from = now
      prepare(world, next)
      samples = 0
      let after: Snapshot | null = null
      /** Number of samples before each second of the window. */
      const rounds: number[] = []
      for (let q = 0; q < amount; q++) {
        if (q === next) {
          after = save()
          prepare(world, amount - next)
        }
        rounds.push(samples)
        if (samples + count > cap) grow()
        for (let a = 0; a < count; a++) {
          who[samples] = active[a]!
          far[samples++] = d[active[a]!]!
        }
        if (q < amount - 1 || !after) tick()
      }
      const out = collect(from, rounds, clock)
      if (after) this.load(after)
      out.took = performance.now() - clock
      return out
    },
    save,
    load(s) {
      now = s.at
      step = s.step
      count = s.count
      queue = s.queue
      known = upTo = s.scripts.length
      scripts = s.scripts.slice()
      gone = new Map(s.gone)
      s.vehicles.forEach((a, i) => (vehicles[i] ?? (i === vehicles.length ? active : waiting)).set(a))
      s.streets.forEach((a, i) => street[i]!.set(a))
      s.ramps.forEach((list, i) => {
        const c = zipCount[i as 0]!
        c.fill(0)
        for (let j = 0; j < list.length; j += 4) {
          const z = list[j]!
          const q = z * Z + c[z]!++
          zipWho[i as 0]![q] = list[j + 1]!
          zipLink[i as 0]![q] = list[j + 2]!
          zipFar[i as 0]![q] = list[j + 3]!
        }
      })
    },
    why(world) {
      reasons = new Map()
      prepare(world, 1)
      tick()
      const found = reasons
      reasons = null
      return found
    },
  }
}
