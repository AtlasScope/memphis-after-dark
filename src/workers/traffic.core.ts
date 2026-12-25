/**
 * Every car downtown, second by second, for a window of five minutes.
 *
 * The page must show the same moment again whenever somebody turns the clock back, so nothing may depend on what was shown
 * before. A window is therefore always computed from the same beginning, some minutes before it: everybody who set off
 * earlier, by a timetable that is a function of the time alone, stands where a usual trip would have brought him. By the
 * time the window begins the queues at the lights are what they would be, and neighbouring windows agree on nearly
 * everything they share.
 *
 * Drivers follow Stefan Krauss (Microscopic modeling of traffic flow, 1998): as fast as allowed, but never faster than the
 * speed from which they could still stop behind whoever is in front if that one braked. Junctions follow the usual rules:
 * red and green, right on red after a stop, left turns wait for a gap, all-way stops go in order of arrival, ramps mesh.
 */
import { LIGHT, type Network } from '../city/network'
import { hash32 } from '../core/random'
import { KIND, make } from '../world/traffic/fleet'
import { SEG, TRAIT, type Streets } from './traffic.streets'

/** Seconds a window lasts, how much is computed before it, and how much beyond its end, for a smooth change to the next. */
export const WINDOW = 300
export const WARM = 240
export const OVERLAP = 8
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
  /** First second of the trip within the window, counted from `from`. */
  begin: Int16Array
  /** Samples of trip k: first[k] to first[k + 1], one a second. */
  first: Int32Array
  /** Metres driven along the route, front bumper. */
  metres: Float32Array
  /** Bit 0: the trip starts within the window, bit 1: it ends there, bit 2: a bus. */
  flags: Uint8Array
  /** Milliseconds the computation took. */
  took: number
}

/** Trips with a timetable: buses. */
export interface Scripted {
  id: number
  route: number
  /** Seconds since 1970. */
  starts: number
  /** Metres along the route and the time before which it does not leave, in pairs, with the seconds it stands at least. */
  stops: readonly { at: number; leaves: number; stands: number }[]
}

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
export function departures(streets: Streets, d: Demand, from: number, to: number): Departure[] {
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
      const rig = b ? at(d.rig[b]!, t) : routes.comb[r]! * f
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

export interface Options {
  warm?: number
  window?: number
  /** Filled with the reason why each trip waits at the end of the last step, for tests. */
  why?: Map<number, string>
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

/** Computes the window that begins at `from` (seconds since 1970, a whole number). */
export function simulate(net: Network, streets: Streets, demand: Demand, obstacles: Obstacles, from: number, scripted: readonly Scripted[] = [], o: Options = {}): CoreWindow {
  const clock = performance.now()
  const warm = o.warm ?? WARM
  const span = (o.window ?? WINDOW) + OVERLAP
  const begin = from - warm
  const steps = warm + span
  const list = departures(streets, demand, begin - EARLIER, from + span)
  for (const s of scripted) if (s.starts >= begin - 3 * EARLIER && s.starts < from + span) list.push({ at: s.starts, route: s.route, id: s.id, kind: KIND.bus, dice: 0.5, script: s })
  if (scripted.length) list.sort((a, b) => a.at - b.at || a.id - b.id)
  const n = list.length
  const { rules, routes } = streets
  const { blocks: lanes, length: pieceLength, limit, first: segFirst, segs, traits, to, foes, foe, mine, theirs, zip, zips, gate, gateAt, signal, wait } = rules
  const pieces = pieceLength.length
  const links = pieces - lanes
  const { base, clock: clockOf, cycles, state: lit, red } = lamps(net, streets)

  // Vehicles
  const seg = new Int32Array(n)
  const last = new Int32Array(n)
  const piece = new Int32Array(n)
  const pos = new Float32Array(n) // on the piece
  const d = new Float64Array(n) // along the route
  const v = new Float32Array(n)
  const next = new Float32Array(n)
  const len = new Float32Array(n)
  const pull = new Float32Array(n)
  const pace = new Float32Array(n)
  const room = new Float32Array(n)
  const halted = new Uint16Array(n)
  const refused = new Uint16Array(n) // seconds at a junction although no light was red
  const wake = new Int32Array(n) // nothing changes for him before this step
  const ahead = new Int32Array(n).fill(-1)
  const behind = new Int32Array(n).fill(-1)
  const state = new Uint8Array(n) // 0 not yet, 1 on the road, 2 gone
  const model = new Uint8Array(n)
  const trailer = new Uint8Array(n)
  const stop = new Int16Array(n) // next stop of a bus
  const bus = new Uint8Array(n)
  const stood = new Uint16Array(n)

  // Streets: who is last on each piece, who left it last and where he was then on his way
  const back = new Int32Array(pieces).fill(-1)
  const left = new Int32Array(pieces).fill(-1)
  const leftAt = new Float64Array(pieces)
  // Room promised to those who are on their way through a junction, by the lane they go to
  const booked = new Float32Array(lanes)
  // Links: how soon somebody comes, written in one step and read in the next; since when somebody waits at a stop sign
  const eta = [new Float32Array(links), new Float32Array(links)] as const
  const etaAt = [new Int32Array(links).fill(-9), new Int32Array(links).fill(-9)] as const
  const waits = new Int32Array(links)
  const waitsAt = new Int32Array(links).fill(-9)
  // Ramps: who comes, how far away, how soon
  const zipCount = [new Uint8Array(zips), new Uint8Array(zips)] as const
  const zipWho = [new Int32Array(zips * Z), new Int32Array(zips * Z)] as const
  const zipEta = [new Float32Array(zips * Z), new Float32Array(zips * Z)] as const
  const zipLink = [new Int32Array(zips * Z), new Int32Array(zips * Z)] as const

  const tau = TAU * obstacles.headway
  const bt = BRAKE * tau
  const soft = SOFT * tau
  const phase = new Int32Array(cycles.length)
  let now = begin

  // Without power every junction is an all-way stop
  let trait = traits
  if (obstacles.dark) {
    trait = Uint8Array.from(traits)
    for (let k = 0; k < links; k++) if (trait[k]! & TRAIT.signal && obstacles.dark.has(signal[k]!)) trait[k] = (trait[k]! & ~TRAIT.signal) | TRAIT.stop
  }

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
  const clear = (i: number, k: number, mineRank: number, distance: number, step: number): boolean => {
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
        if (tail >= 0 && pos[tail]! - len[tail]! < theirs[f]! + 0.4) return false
        const gone = left[p]!
        if (gone >= 0 && state[gone] === 1 && pieceLength[p]! + d[gone]! - leftAt[p]! - len[gone]! < theirs[f]! + 0.4) return false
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
      if (b >= 0) return space + pos[b]! - len[b]! - segs[h * SIZE + FROM]! + (v[b]! * v[b]!) / 5 - (p < lanes ? booked[p]! : 0) >= need
      space += segs[h * SIZE + TO]! - segs[h * SIZE + FROM]!
      if (space - (p < lanes ? booked[p]! : 0) >= need) return true
    }
    return true
  }

  /** Who stands in the way there, for tests. */
  const blocker = (i: number, g: number): number => {
    for (let h = g + 1; h <= last[i]!; h++) if (back[segs[h * SIZE]!]! >= 0) return back[segs[h * SIZE]!]!
    return -1
  }

  /** Speed at which one can still stop before the rails, if a train is near. */
  const rails = (at: number, here: number, speed: number): number => {
    const until = obstacles.gates.get(at)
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

  const active: number[] = []
  const waiting: number[] = []
  let upTo = 0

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
    // Whoever comes from behind must be able to stop
    if (a >= 0 && pos[i]! - len[i]! - pos[a]! < room[a]! + v[a]! * tau + Math.max(0, (v[a]! * v[a]! - speed * speed) / (2 * BRAKE))) return false
    v[i] = Math.min(speed, Math.max(0, -bt + Math.sqrt(bt * bt + there * there + 2 * BRAKE * gap)))
    state[i] = 1
    enqueue(i, p)
    active.push(i)
    return true
  }

  for (let i = 0; i < n; i++) {
    const p = list[i]!
    const m = make(p.kind, p.dice)
    if (p.script) bus[i] = 1
    model[i] = m.model
    trailer[i] = m.trailer
    len[i] = m.length
    pull[i] = m.pull
    pace[i] = m.pace * obstacles.speed
    room[i] = 2 + 1.4 * ((p.id & 255) / 255)
    last[i] = segFirst[p.route + 1]! - 1
    let g = segFirst[p.route]!
    pos[i] = segs[g * SIZE + FROM]!
    if (p.at < begin) {
      // Has been on the way for a while: as far as a usual trip gets in that time
      let t = begin - p.at
      upTo = i + 1
      for (; g <= last[i]!; g++) {
        const q = segs[g * SIZE]! | 0
        const need = (segs[g * SIZE + TO]! - segs[g * SIZE + FROM]!) / (limit[q]! * Math.min(pace[i]!, 1.1)) + (g < last[i]! && segs[(g + 1) * SIZE]! >= lanes ? wait[segs[(g + 1) * SIZE]! - lanes]! : 0)
        if (t < need) {
          pos[i] = segs[g * SIZE + FROM]! + ((segs[g * SIZE + TO]! - segs[g * SIZE + FROM]!) * t) / need
          break
        }
        t -= need
      }
      if (g > last[i]!) {
        state[i] = 2
        continue
      }
      // Buses have served the stops behind them
      const script = p.script
      if (script) while (stop[i]! < script.stops.length && script.stops[stop[i]!]!.at < segs[g * SIZE + AT]! + pos[i]! - segs[g * SIZE + FROM]!) stop[i] = stop[i]! + 1
    }
    seg[i] = g
    d[i] = segs[g * SIZE + AT]! + pos[i]! - segs[g * SIZE + FROM]!
    if (p.at < begin && !enter(i, limit[segs[g * SIZE]!]! * 0.85, 1)) waiting.push(i)
  }

  // Samples as they come: who, and how far
  let cap = 1 << 18
  let who = new Int32Array(cap)
  let far = new Float32Array(cap)
  let samples = 0
  /** Number of samples before each second of the window. */
  const rounds: number[] = []

  /** What everybody does next, from what all see now. */
  const decide = (step: number): void => {
    const is = step & 1
    const was = is ^ 1
    const etas = eta[is]
    const stamps = etaAt[is]
    const count = zipCount[is]
    const comers = zipWho[is]
    const soon = zipEta[is]
    const ways = zipLink[is]
    const lastStep = step === steps - 1 ? o.why : undefined
    count.fill(0)
    for (let a = 0, all = active.length; a < all; a++) {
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
      // Bends, the end of the way
      if (rem < look) {
        const e = segs[j + END]!
        want = Math.min(want, -soft + Math.sqrt(soft * soft + e * e + 2 * SOFT * Math.max(rem, 0)))
      }
      // Whoever is in front
      let gap = FAR
      let front = -1
      if (lead >= 0) {
        gap = pos[lead]! - len[lead]! - x
        front = lead
      } else {
        const l = left[p0]!
        if (l >= 0 && state[l] === 1) {
          const tail = d[l]! - leftAt[p0]! - len[l]!
          if (tail < 4) {
            gap = rem + tail
            front = l
          }
        }
      }
      if (p0 < lanes && gate[p0]! >= 0 && x < gateAt[p0]! + 0.5) {
        want = Math.min(want, rails(gate[p0]!, gateAt[p0]! - x, speed))
        coast = false
      }
      const final = last[i]!
      while (rem < look && g < final) {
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
            if (r === 0) {
              // Right on red after a stop, where nothing comes
              go = (t & TRAIT.right) > 0 && halted[i]! > 1 && line < 2.5 && clear(i, k, 1, Math.max(line, 0), step)
              if (!go && speed === 0 && line < 2.5 && !(t & TRAIT.right)) wake[i] = step + red[base[k]! + phase[clockOf[k]!]!]!
            } else if (r === 11) go = line < (speed * speed) / 6 + speed * 0.4 || ((t & TRAIT.left) > 0 && line < 1.5 && clear(i, k, 2, 0, step))
            else if (r === 1) {
              if (line < 2.5 && speed < 0.5) {
                if (fits(i, g)) {
                  if (waitsAt[k]! < step - 1) waits[k] = step
                  waitsAt[k] = step
                  go = halted[i]! > 0 && clear(i, k, 1, Math.max(line, 0), step)
                } else go = false
              } else go = false
            } else if (t & TRAIT.foes && line < speed * (r === 3 ? 2.5 : 4) + 8) go = clear(i, k, r, Math.max(line, 0), step)
            if (go && r !== 1 && t & 15 && line < speed * 2 + 5) go = fits(i, g)
            if (!go) {
              if (lastStep) reason = `line ${k} rank ${r}${fits(i, g) ? '' : ` full behind ${blocker(i, g)}`}`
              if (r !== 0 && line < 3 && speed < 1) refused[i] = Math.min(refused[i]! + 1, 60000)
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
            if (t & TRAIT.zip) {
              const z = zip[k]!
              const my = (rem + size) / Math.max(speed, 1.5)
              // Those of the other stream who are there first
              const o = z * Z
              for (let q = o, e = o + zipCount[was][z]!; q < e; q++) {
                const w = zipWho[was][q]!
                if (zipLink[was][q] === k || state[w] !== 1) continue
                const their = zipEta[was][q]! - 1
                if (their > my || (their === my && w > i)) continue
                const after = their + (len[w]! + room[i]!) / Math.max(v[w]!, 1.5) + 0.7
                if (my < after) want = Math.min(want, Math.max((rem + size) / after, speed - 2.4, 1))
              }
              const c = count[z]!
              if (c < Z) {
                comers[o + c] = i
                soon[o + c] = my
                ways[o + c] = k
                count[z] = c + 1
              }
            }
          }
        } else if (gate[p]! >= 0 && gateAt[p]! > begins) {
          want = Math.min(want, rails(gate[p]!, rem + gateAt[p]! - begins, speed))
          coast = false
        }
        if (front < 0) {
          let b = back[p]!
          while (b >= 0 && pos[b]! < begins) b = ahead[b]!
          if (b >= 0) {
            gap = rem + pos[b]! - begins - len[b]!
            front = b
          } else {
            const l = left[p]!
            if (l >= 0 && state[l] === 1) {
              const tail = d[l]! - leftAt[p]! - len[l]!
              if (tail < 4) {
                gap = rem + size + tail
                front = l
              }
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
          if (lastStep) reason = `behind ${front}`
        }
      }
      // Bus stops
      if (bus[i] && stop[i]! < list[i]!.script!.stops.length) {
        const h = list[i]!.script!.stops[stop[i]!]!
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
      next[i] = to_ < 0.08 ? 0 : to_
      if (lastStep && to_ >= 0.3) lastStep.set(i, `moves ${to_.toFixed(1)} on ${p0}`)
      else if (lastStep) lastStep.set(i, `${reason || 'end'}, for ${halted[i]!} s, refused ${refused[i]!}`)
    }
  }

  /** Everybody moves at once. */
  const move = (keep: boolean): void => {
    let kept = 0
    for (let a = 0, all = active.length; a < all; a++) {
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
          leftAt[p] = segs[(g + 1) * SIZE + AT]!
          refused[i] = 0
          pos[i] = segs[(g + 1) * SIZE + FROM]! + pos[i]! - segs[g * SIZE + TO]!
          seg[i] = ++g
          enqueue(i, segs[g * SIZE]! | 0)
        }
      }
      if (keep) {
        if (samples === cap) grow()
        who[samples] = i
        far[samples++] = d[i]!
      }
      if (g === last[i] && pos[i]! >= segs[g * SIZE + TO]! - 0.8 && (speed < 0.5 || routes.ends[list[i]!.route]! & 2)) {
        dequeue(i)
        state[i] = 2
        continue
      }
      active[kept++] = i
    }
    active.length = kept
  }
  const grow = (): void => {
    cap *= 2
    const w = new Int32Array(cap)
    w.set(who)
    who = w
    const f = new Float32Array(cap)
    f.set(far)
    far = f
  }

  for (let step = 0; step < steps; step++) {
    now = begin + step
    for (let c = 0; c < cycles.length; c++) phase[c] = now % cycles[c]!
    while (upTo < n && list[upTo]!.at < now + 1) waiting.push(upTo++)
    for (let w = 0; w < waiting.length; w++) {
      const i = waiting[w]!
      // Those who come from outside arrive at speed, the others pull out of a parking place
      const gateway = (routes.ends[list[i]!.route]! & 1) > 0 || seg[i]! > segFirst[list[i]!.route]!
      if (enter(i, gateway ? limit[segs[seg[i]! * SIZE]!]! * pace[i]! : 0, gateway ? 6 : 1)) waiting.splice(w--, 1)
    }
    decide(step)
    if (step >= warm - 1) rounds.push(samples)
    move(step >= warm - 1)
  }

  // Samples in the order of the trips
  const per = new Int32Array(n)
  for (let s = 0; s < samples; s++) per[who[s]!]!++
  const number = new Int32Array(n).fill(-1)
  let count = 0
  for (let i = 0; i < n; i++) if (per[i]! > 1) number[i] = count++
  const out: CoreWindow = {
    from,
    count,
    id: new Uint32Array(count),
    route: new Int32Array(count),
    model: new Uint8Array(count),
    trailer: new Uint8Array(count),
    begin: new Int16Array(count),
    first: new Int32Array(count + 1),
    metres: new Float32Array(samples),
    flags: new Uint8Array(count),
    took: 0,
  }
  for (let i = 0; i < n; i++) {
    const k = number[i]!
    if (k < 0) continue
    out.first[k + 1] = per[i]!
    out.id[k] = list[i]!.id
    out.route[k] = list[i]!.route
    out.model[k] = model[i]!
    out.trailer[k] = trailer[i]!
    out.flags[k] = (state[i] === 2 ? 2 : 0) | (list[i]!.script ? 4 : 0)
  }
  for (let k = 0; k < count; k++) out.first[k + 1]! += out.first[k]!
  const filled = new Int32Array(count)
  for (let q = 0; q < rounds.length; q++) {
    const end = q + 1 < rounds.length ? rounds[q + 1]! : samples
    for (let j = rounds[q]!; j < end; j++) {
      const k = number[who[j]!]!
      if (k < 0) continue
      const c = filled[k]!
      if (c === 0) {
        out.begin[k] = q
        if (q > 0) out.flags[k]! |= 1
      }
      out.metres[out.first[k]! + c] = far[j]!
      filled[k] = c + 1
    }
  }
  out.took = performance.now() - clock
  return out
}
