/**
 * Moving light beyond downtown: the motorways and main streets of the whole city.
 *
 * Lanes that follow each other straight on are strung together to strands, some of them twenty kilometres long. Every strand
 * has its own timetable of vehicles, a function of the time alone, and each vehicle is told in turn when it passes every
 * stop line: not before it arrives, not before the light is green, and not closer than two seconds behind the one ahead.
 * So queues build up at red and dissolve from their head, and the answer for a moment is always the same. A vehicle comes
 * out as a short list of times and places; the graphics card finds out from it where the vehicle is.
 *
 * How many there are follows the counts lane by lane: a vehicle has a number between 0 and 1 and is only there where the
 * share of the busiest place of the strand is above it, so it turns off, and others come in, where the counts change.
 */
import { CONTROL, LIGHT, STREETS, TURN, type Columns, type Network, type Path } from '../city/network'
import { DEFAULT_LEVERS, type Levers } from '../city/levers'
import { bprSpeed, bridgeFlow, inwardShare, rate, school, weatherOnRoads } from '../city/road'
import { hash32 } from '../core/random'
import { bell, KIND, make } from '../world/traffic/fleet'
import { glide, HOLD, NODE, PULL } from '../world/traffic/glide'

/** Seconds a window lasts, the same as those of the core. */
const WINDOW = 300

/** The strands as the page draws them. */
export interface Strands {
  count: number
  /** First texel of the path of each strand, metres between two texels, length. */
  first: Int32Array
  step: Float32Array
  length: Float32Array
  /** East, up, minus north and the share of its busiest place, evenly spaced. */
  points: Float32Array
  /** Middle and radius of each strand. */
  sphere: Float32Array
  /** What passes square k of the map (`CELL` metres wide, `CELLS` in a row): strand and the metres from which to which it does. */
  cellFirst: Int32Array
  cellStrand: Uint16Array
  cellFrom: Float32Array
  cellTo: Float32Array
  /** Vehicles a day at the busiest place, metres a second with all the waiting, 1 on motorways, -1 to 1 towards the middle. */
  day: Float32Array
  pace: Float32Array
  fast: Uint8Array
  inward: Float32Array
  /** Street of the network at the beginning, and its name as an index into `names`. */
  street: Int32Array
  name: Uint16Array
  names: string[]
}

/** The map in squares, to find the strands near the camera. */
export const CELL = 512
export const CELLS = 160

/** Texels in a row of the textures that hold a window. */
export const WIDTH = 1024

export interface WideWindow {
  index: number
  /** Rows of strand a: first[a] to first[a + 1]. */
  first: Int32Array
  /**
   * Four numbers for each vehicle: strand (16 bits), nodes (5), model (5) and trailer (5); first node; the share it needs
   * (16) and a random number (16); kind (8) and its number in the timetable of the strand (24). Whole rows of a texture.
   */
  rows: Uint32Array
  /** Time (13 bits), place of its front end (17) and whether it stands still there (1), see `NODE`. */
  nodes: Uint32Array
  /**
   * When each row begins, and the time after which it and all rows of the strand before it are gone, in the unit of the
   * nodes. Both only grow along a strand from the present moment on, so that a search by halves finds who is under way.
   */
  starts: Uint16Array
  ends: Uint16Array
  took: number
}

export interface Wide {
  strands: Strands
  compute(index: number, levers: Readonly<Levers>): Generator<void, WideWindow>
  power: Float32Array | null
}

const enum What {
  pass,
  signal,
  stop,
}

export interface WideOptions {
  /** Classes of streets up to this one, as numbers of `STREETS`. */
  classes: number
  /** 1 for all vehicles, less where the page can draw fewer (they shine brighter instead). */
  keep: number
  /** Nobody simulates downtown: its streets belong to the wide city too. */
  whole?: boolean
}

/** The area that src/workers/traffic.core.ts looks after: a street belongs to it when its middle lies inside. */
const CORE = [-3300, -4350, 2650, 3200] as const
const MIDDLE = [350, -300] as const

export function buildWide(net: Network, flows: Columns, o: WideOptions): Wide {
  const n = net.lane.count
  const S = net.street
  // Which streets are ours, and what a lane of them carries
  const ours = new Uint8Array(S.count)
  for (let s = 0; s < S.count; s++) {
    if (S.class[s]! > o.classes) continue
    const p = net.streetPath(s)
    const half = p[p.length - 1]! / 2
    let i = 0
    while (i + 8 < p.length && p[i + 7]! < half) i += 4
    const f = (half - p[i + 3]!) / Math.max(p[i + 7]! - p[i + 3]!, 0.01)
    const e = p[i]! + (p[i + 4]! - p[i]!) * f
    const q = p[i + 1]! + (p[i + 5]! - p[i + 1]!) * f
    if (o.whole || !(e > CORE[0] && e < CORE[2] && q > CORE[1] && q < CORE[3])) ours[s] = 1
  }
  const abreast = new Uint8Array(S.count * 2)
  for (let l = 0; l < n; l++) if (net.lane.kind[l] === 0) abreast[net.lane.street[l]! * 2 + net.lane.back[l]!]!++
  const day = flows.get('day')
  const single = flows.get('single')
  const rigs = flows.get('rigs')
  const flow = new Float32Array(n)
  for (let l = 0; l < n; l++) {
    const s = net.lane.street[l]!
    if (net.lane.kind[l] !== 0 || !ours[s]) continue
    flow[l] = 2 ** (day[s]! / 14) / Math.max(1, abreast[s * 2 + net.lane.back[l]!]!)
  }

  // Pairs of lanes that follow each other, the busiest first
  const pairs: number[] = []
  const worth = (k: number): number => {
    const a = net.link.from[k]!
    const b = net.link.to[k]!
    const same = S.name[net.lane.street[a]!] === S.name[net.lane.street[b]!] ? 2 : 1
    return Math.min(flow[a]!, flow[b]!) * same * (net.link.turn[k] === TURN.on ? 1.5 : 1)
  }
  for (let k = 0; k < net.link.count; k++) {
    const t = net.link.turn[k]!
    if ((t === TURN.through || t === TURN.on) && flow[net.link.from[k]!]! > 0 && flow[net.link.to[k]!]! > 0) pairs.push(k)
  }
  const value = new Map(pairs.map((k) => [k, worth(k)]))
  pairs.sort((a, b) => value.get(b)! - value.get(a)! || a - b)
  const next = new Int32Array(n).fill(-1)
  const before = new Int32Array(n).fill(-1)
  for (const k of pairs) {
    const a = net.link.from[k]!
    const b = net.link.to[k]!
    if (next[a] !== -1 || before[b] !== -1) continue
    next[a] = k
    before[b] = k
  }

  const chains: number[][] = []
  const used = new Uint8Array(n)
  const collect = (l: number): void => {
    const chain: number[] = []
    let metres = 0
    for (let at = l; at >= 0 && !used[at]; ) {
      used[at] = 1
      chain.push(at)
      const p = net.lanePath(at)
      metres += p[p.length - 1]!
      if (metres > 58000) break
      const k = next[at]!
      at = k >= 0 ? net.link.to[k]! : -1
    }
    if (metres > 90) chains.push(chain)
  }
  for (let l = 0; l < n; l++) if (flow[l]! > 0 && before[l] === -1) collect(l)
  for (let l = 0; l < n; l++) if (flow[l]! > 0 && !used[l]) collect(l) // rings

  // What stands at the end of each lane: green times are the same for all lanes of a street at a signal
  const greens: { cycle: number; spans: number[] }[] = []
  const greenOf = new Map<number, number>()
  const green = (signal: number, axis: number): number => {
    const key = signal * 16 + axis
    let k = greenOf.get(key)
    if (k !== undefined) return k
    const cycle = Math.max(1, Math.round(net.signals[signal]!.cycle))
    const spans: number[] = []
    let open = -1
    const go = (t: number): boolean => {
      const c = net.light(signal, axis, false, t * 1000)
      return c === LIGHT.green || c === LIGHT.clear
    }
    // Two rounds, so that a green that begins late in one round is found whole
    for (let t = 0; t <= 2 * cycle; t++) {
      const g = t < 2 * cycle && go(t)
      if (g && open < 0) open = t
      if (!g && open >= 0) {
        spans.push(open, t)
        open = -1
      }
    }
    k = greens.length
    greens.push({ cycle, spans })
    greenOf.set(key, k)
    return k
  }

  const count = chains.length
  const first = new Int32Array(count + 1)
  const step = new Float32Array(count)
  const length = new Float32Array(count)
  const sphere = new Float32Array(count * 4)
  const street = new Int32Array(count)
  const pieces: Float32Array[] = []
  // Legs: place of the line, speed on the way there, what waits, signal, share of the vehicles that come by
  const legFirst = new Int32Array(count + 1)
  const legAt: number[] = []
  const legSpeed: number[] = []
  const legWhat: number[] = []
  const legGreen: number[] = []
  const legShare: number[] = []
  const legSignal: number[] = []
  const busiest = new Float32Array(count)
  const inward = new Float32Array(count)
  const fast = new Uint8Array(count)
  /** Motorways on the far side of the river: which bridge and direction they lead to, one more than in `OVER`, 0 for none. */
  const river = new Uint8Array(count)
  const su = new Float32Array(count)
  const comb = new Float32Array(count)
  const travel = new Float32Array(count)
  chains.forEach((chain, a) => {
    const parts: Path[] = []
    const at: number[] = [] // metres at the end of each lane
    let total = 0
    let toward = 0
    chain.forEach((l, i) => {
      if (i) {
        const link = net.linkPath(before[l]!)
        parts.push(link)
        total += link[link.length - 1]!
      }
      const p = net.lanePath(l)
      const len = p[p.length - 1]!
      parts.push(p)
      total += len
      at.push(total)
      const m = p.length - 4
      const de = p[m]! - p[0]!
      const dn = p[m + 1]! - p[1]!
      const ce = MIDDLE[0] - (p[0]! + p[m]!) / 2
      const cn = MIDDLE[1] - (p[1]! + p[m + 1]!) / 2
      toward += (len * (de * ce + dn * cn)) / Math.max(Math.hypot(de, dn) * Math.hypot(ce, cn), 1)
    })
    length[a] = total
    inward[a] = Math.max(-1, Math.min(1, (toward / total) * 1.4))
    street[a] = net.lane.street[chain[0]!]!
    fast[a] = STREETS[S.class[street[a]!]!]!.startsWith('motorway') ? 1 : 0
    const p = parts[0]!
    const q = parts[parts.length - 1]!
    const from = Math.abs(p[0]! - BANK)
    const to = Math.abs(q[q.length - 4]! - BANK)
    if (fast[a] && Math.min(from, to) < 400) river[a] = ((from < to ? p[1]! : q[q.length - 3]!) > 0 ? 1 : 3) + (from < to ? 1 : 0)

    // How much each lane may carry: what was counted, but not more than its light lets through
    const carry = chain.map((l) => {
      const c = net.lane.control[l]!
      let most = Infinity
      if (c === CONTROL.signal && net.lane.signal[l]! >= 0) {
        const g = greens[green(net.lane.signal[l]!, net.lane.axis[l]!)]!
        let open = 0
        for (let i = 0; i < g.spans.length; i += 2) open += g.spans[i + 1]! - g.spans[i]!
        most = ((open / 2 / g.cycle) * 1750 * FULL) / PEAK_HOUR
      } else if (c === CONTROL.stop) most = 520 / PEAK_HOUR
      else if (fast[a]) most = 1950 / PEAK_HOUR
      return Math.min(flow[l]!, most)
    })
    const top = Math.max(...carry)
    busiest[a] = top
    let trucks = 0
    let heavy = 0
    let sum = 0
    chain.forEach((l, i) => {
      const s = net.lane.street[l]!
      // Lanes differ a little, but each keeps to its speed: a course may only bend where a node is
      const v = net.speed(l) * (fast[a] ? 1.04 : 0.98) * (0.94 + 0.12 * (hash32(a) / 4294967296))
      const c = net.lane.control[l]!
      const signal = c === CONTROL.signal ? net.lane.signal[l]! : -1
      legAt.push(at[i]!)
      legSpeed.push(v)
      legWhat.push(signal >= 0 ? What.signal : c === CONTROL.stop ? What.stop : What.pass)
      legGreen.push(signal >= 0 ? green(signal, net.lane.axis[l]!) : -1)
      legSignal.push(signal)
      legShare.push(carry[i]! / top)
      travel[a]! += (at[i]! - (i ? at[i - 1]! : 0)) / v + (signal >= 0 ? 0.42 * greens[legGreen.at(-1)!]!.cycle : c === CONTROL.stop ? 9 : 0)
      const w = carry[i]! * (at[i]! - (i ? at[i - 1]! : 0))
      trucks += (single[s]! / 250) * w
      heavy += (rigs[s]! / 250) * w
      sum += w
    })
    su[a] = trucks / Math.max(sum, 1)
    comb[a] = heavy / Math.max(sum, 1)
    legFirst[a + 1] = legAt.length

    // Evenly spaced points, closer together where the way bends
    const all = joined(parts, total)
    const wide = spacing(all)
    const m = Math.max(2, Math.ceil(total / wide) + 1)
    const d = total / (m - 1)
    step[a] = d
    const out = new Float32Array(m * 4)
    let j = 0
    let leg = 0
    let lo = [Infinity, Infinity, Infinity]
    let hi = [-Infinity, -Infinity, -Infinity]
    for (let i = 0; i < m; i++) {
      const s = i * d
      while (j < all.length / 4 - 2 && all[j * 4 + 7]! < s) j++
      const f = Math.min(1, Math.max(0, (s - all[j * 4 + 3]!) / Math.max(all[j * 4 + 7]! - all[j * 4 + 3]!, 1e-4)))
      const mix = (c: number): number => all[j * 4 + c]! + (all[j * 4 + 4 + c]! - all[j * 4 + c]!) * f
      while (leg < at.length - 1 && at[leg]! < s) leg++
      const q = [mix(0), mix(2), -mix(1)]
      lo = lo.map((v, c) => Math.min(v, q[c]!))
      hi = hi.map((v, c) => Math.max(v, q[c]!))
      // At its ends a strand thins out: nobody appears out of nothing
      const ends = Math.min(1, s / 60, (total - s) / 60)
      out.set([q[0]!, q[1]!, q[2]!, (carry[leg]! / top) * Math.max(0, ends)], i * 4)
    }
    sphere.set([(lo[0]! + hi[0]!) / 2, (lo[1]! + hi[1]!) / 2, (lo[2]! + hi[2]!) / 2, Math.hypot(hi[0]! - lo[0]!, hi[1]! - lo[1]!, hi[2]! - lo[2]!) / 2], a * 4)
    first[a + 1] = first[a]! + m
    pieces.push(out)
  })
  const points = new Float32Array(first[count]! * 4)
  pieces.forEach((p, a) => points.set(p, first[a]! * 4))
  const cells = squares(count, first, step, points)
  const lines = legAt.length
  const at = Float64Array.from(legAt)
  const speed = Float32Array.from(legSpeed)
  const what = Uint8Array.from(legWhat)
  const share = Float32Array.from(legShare)
  const wait = Int32Array.from(legGreen)
  const signals = Int32Array.from(legSignal)

  /** The next moment from t on at which the light is green for long enough to pass. */
  const opens = (g: number, t: number): number => {
    const { cycle, spans } = greens[g]!
    const m = t - Math.floor(t / cycle) * cycle
    for (let i = 0; i < spans.length; i += 2) if (spans[i + 1]! > m + 0.5) return spans[i]! > m ? t + spans[i]! - m : t
    return t
  }

  // Of the last vehicles at each line: when they passed and how long they are
  const RING = 24
  const passed = new Float64Array(lines * RING)
  const size = new Float32Array(lines * RING)
  const head = new Int32Array(lines)
  const nodeT = new Float64Array(64)
  const nodeS = new Float64Array(64)
  const nodeR = new Uint8Array(64)

  const wide: Wide = {
    strands: { count, first, step, length, points, sphere, day: busiest, pace: length.map((l, a) => l / Math.max(travel[a]!, 1)), fast, inward, street, ...called(net, street), ...cells },
    power: null,
    *compute(index, levers) {
      const clock = performance.now()
      const T0 = index * WINDOW
      const T1 = T0 + WINDOW
      const w = weatherOnRoads(levers.weather)
      let rows = new Uint32Array(1 << 17)
      let nodes = new Uint32Array(1 << 18)
      let nr = 0
      let nn = 0
      const from = new Int32Array(count + 1)
      const longest = Math.max(...travel)
      // Vehicles an hour for one of the average day, every two minutes back to the first departure that still matters
      const since = Math.floor((T0 - longest * 1.4 - 600) / 120) * 120
      const m = Math.ceil((T1 + 120 - since) / 120) + 1
      const curves = (['street', 'motorway'] as const).map((kind) => {
        const all = new Float32Array(m)
        const swing = new Float32Array(m)
        const pace = new Float32Array(m)
        for (let i = 0; i < m; i++) {
          const ms = (since + i * 120) * 1000
          all[i] = rate(kind, ms) * w.volume * (1 - 0.35 * levers.outage)
          swing[i] = 2 * inwardShare(kind, ms) - 1
          // Traffic slows down as roads fill: BPR, with the usual lane at 85 % of its capacity in the busiest hour
          pace[i] = (w.speed * bprSpeed(1, (all[i]! / 0.085) * 0.85, 1)) as number
        }
        return { all, swing, pace }
      })
      const bells = Float32Array.from({ length: m }, (_, i) => school((since + i * 120) * 1000))
      // Who would have come over a bridge that is closed comes over the other one
      const over = OVER.map(([bridge, toward]) => {
        const all = new Float32Array(m).fill(1)
        if (levers.i40 && levers.i55) return all
        for (let i = 0; i < m; i++) {
          const ms = (since + i * 120) * 1000
          all[i] = bridgeFlow(bridge, toward, ms, levers).all / Math.max(1, bridgeFlow(bridge, toward, ms, { ...levers, i40: DEFAULT_LEVERS.i40, i55: DEFAULT_LEVERS.i55 }).all)
        }
        return all
      })
      passed.fill(-1e12)
      head.fill(0)
      let work = 0
      for (let a = 0; a < count; a++) {
        from[a] = nr / 4
        const c = curves[fast[a]!]!
        const by = river[a] ? over[river[a]! - 1]! : null
        const most = busiest[a]! * PEAK * o.keep
        const every = 3600 / most
        // The first who can still be under way
        const begin = T0 - travel[a]! * 1.25 - 300
        const l0 = legFirst[a]!
        const l1 = legFirst[a + 1]!
        const seedOf = Math.imul(a + 1, 73856093)
        let ahead = -1e12
        for (let i = Math.floor(begin / every); ; i++) {
          const h = hash32(seedOf ^ Math.imul(i, 19349663))
          let t = (i + 0.08 + (0.84 * (h & 0xffff)) / 65536) * every
          if (t >= T1) break
          const x = (t - since) / 120
          const k = Math.max(0, Math.min(m - 2, Math.floor(x)))
          const f = Math.min(1, Math.max(0, x - k))
          const demand = (c.all[k]! + (c.all[k + 1]! - c.all[k]!) * f) * (1 + inward[a]! * (c.swing[k]! + (c.swing[k + 1]! - c.swing[k]!) * f)) * (by ? by[k]! : 1)
          const h2 = hash32(h ^ 0x9e3779b9)
          if ((h2 & 0xfffff) / 1048576 >= demand / PEAK) continue
          const u = (h2 >>> 16) / 65536
          const h3 = hash32(h2 ^ 0x2545f491)
          const y = (h3 >>> 12) / 1048576
          const kind = y < comb[a]! ? KIND.rig : y < comb[a]! + su[a]! ? KIND.single : KIND.car
          const v = make(kind, kind === KIND.single ? bell((h3 & 0xfff) / 4096, bells[k]!) : (h3 & 0xfff) / 4096)
          const gap = kind === KIND.rig ? 3.1 : kind === KIND.single ? 2.6 : 1.9
          t = Math.max(t, ahead + gap * 0.75)
          ahead = t
          const pace = c.pace[k]!

          let nc = 0
          let s = 0
          let rest = false
          let seen = false
          nodeT[0] = t
          nodeS[0] = 0
          nodeR[0] = 0
          nc = 1
          for (let j = l0; j < l1; j++) {
            const S1 = at[j]!
            const vj = speed[j]! * pace
            let arr = t + (S1 - s) / vj + (rest ? vj / (2 * PULL) : 0)
            const there = u < share[j]!
            if (there && arr >= T0) seen = true
            let kindOf = what[j]!
            if (kindOf === What.signal && levers.outage > 0 && wide.power && wide.power[signals[j]!]! < levers.outage) kindOf = What.stop
            if (kindOf === What.pass || !there) {
              // On to the next line; a new speed makes a corner in the course
              if (nc < 60 && j + 1 < l1 && Math.abs(speed[j + 1]! - speed[j]!) > 0.01) {
                nodeT[nc] = arr
                nodeS[nc] = S1
                nodeR[nc++] = 0
              }
              if (!rest || nodeS[nc - 1] === S1) {
                t = arr
                s = S1
                rest = false
              } else if (S1 - s > 60) {
                t = arr
                s = S1
                rest = false
              }
              if (arr > T1 + 20) {
                if (nodeT[nc - 1]! < arr) {
                  nodeT[nc] = arr
                  nodeS[nc] = S1
                  nodeR[nc++] = 0
                }
                break
              }
              continue
            }
            const r0 = j * RING
            const last = passed[r0 + ((head[j]! + RING - 1) % RING)]!
            let go: number
            if (kindOf === What.stop) go = Math.max(arr + vj / (2 * HOLD) + 2.6, last + 3.6 + (gap - 1.9))
            else {
              const e = Math.max(arr, last + gap)
              go = opens(wait[j]!, e)
              if (go > e) go = opens(wait[j]!, Math.max(go + 1.6, last + gap))
            }
            // Who still stands there when this one comes
            let ahead2 = 0
            for (let q = 1; q <= RING; q++) {
              const p = r0 + ((head[j]! + RING - q) % RING)
              if (passed[p]! < arr - ahead2 / vj + 1) break
              ahead2 += size[p]! + 2.4
            }
            passed[r0 + head[j]!] = go
            size[r0 + head[j]!] = v.length
            head[j] = (head[j]! + 1) % RING
            const place = Math.max(S1 - 1.5 - ahead2, s + 0.5)
            const stops = arr - (S1 - place) / vj + vj / (2 * HOLD)
            const starts = go - Math.sqrt((2 * Math.max(S1 - place, 0.5)) / PULL)
            if (starts > stops + 0.8 && nc < 57) {
              nodeT[nc] = stops
              nodeS[nc] = place
              nodeR[nc++] = 1
              nodeT[nc] = starts
              nodeS[nc] = place
              nodeR[nc++] = 1
              t = starts
              s = place
              rest = true
            } else {
              if (go > arr + 0.2) {
                // Whoever has to slow down does so on the last metres, and drives as usual until there
                const lead = Math.min(45, (S1 - s) * 0.5)
                const on = arr - lead / vj
                if (on > nodeT[nc - 1]! + 0.2 && (!rest || S1 - lead - s > (vj * vj) / PULL)) {
                  nodeT[nc] = on
                  nodeS[nc] = S1 - lead
                  nodeR[nc++] = 0
                }
                arr = go
              }
              nodeT[nc] = arr
              nodeS[nc] = S1
              nodeR[nc++] = 0
              t = arr
              s = S1
              rest = false
            }
            if (t > T1 + 20) break
          }
          work += l1 - l0
          if (!seen || nc >= 60) continue
          if (!rest && nodeT[nc - 1]! < t) {
            nodeT[nc] = t
            nodeS[nc] = s
            nodeR[nc++] = 0
          }
          // The way out
          if (s < length[a]! && t <= T1 + 20) {
            const vj = speed[l1 - 1]! * pace
            nodeT[nc] = t + (length[a]! - s) / vj + (rest ? vj / (2 * PULL) : 0)
            nodeS[nc] = length[a]!
            nodeR[nc++] = 0
          }
          if (nodeT[nc - 1]! < T0 || nodeT[0]! > T1) continue
          // Only what falls into the window, with one node before it and one after
          let p = 0
          while (p + 2 < nc && nodeT[p + 1]! <= T0) p++
          let q = p + 1
          while (q + 1 < nc && nodeT[q]! < T1) q++
          if (q - p > 30) q = p + 30
          if (nr + 4 > rows.length) rows = grown(rows)
          if (nn + 40 > nodes.length) nodes = grown(nodes)
          rows[nr] = a | ((q - p) << 16) | (v.model << 21) | (v.trailer << 26)
          rows[nr + 1] = nn
          rows[nr + 2] = (h2 >>> 16) | ((h3 & 0xffff) << 16)
          rows[nr + 3] = ((kind << 24) | (i & 0xffffff)) >>> 0
          nr += 4
          for (let g = p; g <= q; g++) {
            let tt = nodeT[g]!
            let ss = nodeS[g]!
            let rr = nodeR[g]!
            if (g === p && tt < T0 - NODE.before + 1) {
              // Long since on the way: cut the course where the numbers begin
              ss += glide(T0 - tt, nodeT[g + 1]! - tt, nodeS[g + 1]! - ss, rr > 0, nodeR[g + 1]! > 0)
              tt = T0
              rr = 0
            }
            if (g === q && tt > T1 + 700) {
              ss = nodeS[g - 1]! + glide(T1 - nodeT[g - 1]!, tt - nodeT[g - 1]!, ss - nodeS[g - 1]!, nodeR[g - 1]! > 0, rr > 0)
              tt = T1
              rr = 0
            }
            nodes[nn++] = (Math.round((tt - T0 + NODE.before) * NODE.ticks) | (Math.round(ss * NODE.metre) << 13) | (rr << 30)) >>> 0
          }
        }
        if (work > 250000) {
          work = 0
          yield
        }
      }
      from[count] = nr / 4
      const starts = new Uint16Array(nr / 4)
      const ends = new Uint16Array(nr / 4)
      for (let a = 0; a < count; a++) {
        let gone = 0
        for (let r = from[a]!; r < from[a + 1]!; r++) {
          const f = rows[r * 4 + 1]!
          starts[r] = nodes[f]! & 8191
          ends[r] = gone = Math.max(gone, nodes[f + ((rows[r * 4]! >>> 16) & 31)]! & 8191)
        }
      }
      return { index, first: from, rows: rows.slice(0, whole(nr)), nodes: nodes.slice(0, whole(nn)), starts, ends, took: performance.now() - clock }
    },
  }
  return wide
}

/** Vehicles in the busiest hour that the timetable has room for, as a share of the day; and in a usual busiest hour. */
const PEAK = 0.135
/** Where the part of the motorways west of the bridges begins that belongs to the wide city, metres east. */
const BANK = -3400
/** Ways over the river, as in src/workers/traffic.windows.ts. */
const OVER = [
  ['i40', 'east'],
  ['i40', 'west'],
  ['i55', 'east'],
  ['i55', 'west'],
] as const
const PEAK_HOUR = 0.088
/** Share of what a green light lets through that the counts may use, so that queues dissolve in every round. */
const FULL = 0.62

/** Whole rows of a texture with four numbers in a texel. */
const whole = (n: number): number => Math.max(1, Math.ceil(n / (WIDTH * 4))) * WIDTH * 4

/** Which strands pass each square of the map, and where. */
function squares(count: number, first: Int32Array, step: Float32Array, points: Float32Array): Pick<Strands, 'cellFirst' | 'cellStrand' | 'cellFrom' | 'cellTo'> {
  const parts: number[] = [] // square, strand, from, to
  for (let a = 0; a < count; a++) {
    let last = -1
    for (let i = first[a]!; i < first[a + 1]!; i++) {
      const x = Math.min(CELLS - 1, Math.max(0, Math.floor(points[i * 4]! / CELL + CELLS / 2)))
      const z = Math.min(CELLS - 1, Math.max(0, Math.floor(points[i * 4 + 2]! / CELL + CELLS / 2)))
      const k = z * CELLS + x
      const s = (i - first[a]!) * step[a]!
      if (k !== last) parts.push(k, a, Math.max(0, s - step[a]!), s)
      last = k
      parts[parts.length - 1] = s
    }
  }
  const n = parts.length / 4
  const cellFirst = new Int32Array(CELLS * CELLS + 1)
  for (let i = 0; i < n; i++) cellFirst[parts[i * 4]! + 1]!++
  for (let k = 0; k < CELLS * CELLS; k++) cellFirst[k + 1]! += cellFirst[k]!
  const at = cellFirst.slice()
  const cellStrand = new Uint16Array(n)
  const cellFrom = new Float32Array(n)
  const cellTo = new Float32Array(n)
  for (let i = 0; i < n; i++) {
    const o = at[parts[i * 4]!]!++
    cellStrand[o] = parts[i * 4 + 1]!
    cellFrom[o] = parts[i * 4 + 2]!
    cellTo[o] = parts[i * 4 + 3]!
  }
  return { cellFirst, cellStrand, cellFrom, cellTo }
}

const grown = (a: Uint32Array<ArrayBuffer>): Uint32Array<ArrayBuffer> => {
  const b = new Uint32Array(a.length * 2)
  b.set(a)
  return b
}

/** Lanes and links in one line, with the metres added up. */
function joined(parts: readonly Path[], total: number): Float32Array {
  let n = 0
  for (const p of parts) n += p.length
  const out = new Float32Array(n)
  let at = 0
  let o = 0
  for (const p of parts) {
    out.set(p, o)
    for (let i = 3; i < p.length; i += 4) out[o + i] = Math.min(total, p[i]! + at)
    at += p[p.length - 1]!
    o += p.length
  }
  return out
}

/** Metres between points so that chords stay within 20 cm of the bends, between 8 and 32. */
function spacing(p: Float32Array): number {
  let bend = 0
  let last = NaN
  let away = 0
  for (let i = 4; i < p.length; i += 4) {
    const d = p[i + 3]! - p[i - 1]!
    away += d
    if (d < 0.5) continue
    const h = Math.atan2(p[i]! - p[i - 4]!, p[i + 1]! - p[i - 3]!)
    if (!Number.isNaN(last)) {
      let t = Math.abs(h - last)
      if (t > Math.PI) t = 2 * Math.PI - t
      bend = Math.max(bend, t / Math.max(away, 25))
    }
    away = 0
    last = h
  }
  return Math.min(32, Math.max(8, Math.sqrt(1.6 / Math.max(bend, 1e-4))))
}

/** The names of the streets on which strands begin. */
function called(net: Network, street: Int32Array): Pick<Strands, 'name' | 'names'> {
  const names: string[] = []
  const known = new Map<string, number>()
  const name = Uint16Array.from(street, (s) => {
    const n = net.streetName(s)
    let k = known.get(n)
    if (k === undefined) {
      known.set(n, (k = names.length))
      names.push(n)
    }
    return k
  })
  return { name, names }
}
