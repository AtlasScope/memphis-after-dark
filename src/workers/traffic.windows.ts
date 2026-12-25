/** Hands out windows of the simulation by their number, in whatever order they are asked for, always the same for the same number. */
import type { Levers } from '../city/levers'
import type { Network } from '../city/network'
import { closings, crossingAt } from '../city/rail'
import { crossing, weatherOnRoads } from '../city/road'
import { BLOCK, createCore, EARLIER, SAMPLES, WARM, WINDOW, type CoreWindow, type Scripted, type Snapshot, type Surroundings } from './traffic.core'
import { demandFor } from './traffic.demand'
import { seam } from './traffic.seam'
import type { Rides } from './traffic.rides'
import type { Streets } from './traffic.streets'

/** What the page knows and the simulation does not. */
export interface Setting {
  levers: Readonly<Levers>
  /** Riverside Drive is under water. */
  flooded: boolean
}

/** Blocks begin five minutes before the full and the half hour, so that the moments people like to choose come early in one. */
const SHIFT = 5
/** Ways over the river, in the order of `routes.bridge`. */
const OVER = [
  ['i40', 'east'],
  ['i40', 'west'],
  ['i55', 'east'],
  ['i55', 'west'],
] as const
/** Saved states: two blocks and a bit. */
const KEEP = 16

export interface Windows {
  /** Computes window `index` (its beginning is index x WINDOW seconds after 1970), with a pause after each longer part. */
  compute(index: number, setting: Setting): Generator<void, CoreWindow>
  /** Trips of the buses that set off between two moments, and outings of carriages and pedicabs that touch that time. */
  buses: (from: number, to: number) => readonly Scripted[]
  rides: Rides['scripted']
  /** How much of an outage every signal survives, 0 to 1. */
  power: Float32Array | null
}

export function createWindows(net: Network, streets: Streets): Windows {
  const core = createCore(net, streets)
  const states = new Map<number, Snapshot>()
  let last = ''
  // Gates that somebody has to wait at, with the crossing they belong to
  const gates: { gate: number; crossing: number }[] = []
  for (const g of new Set(streets.rules.gate)) {
    if (g < 0) continue
    const m = net.gates[g]!
    const p = net.streetPath(m.street)
    const near = crossingOf(p, m.at)
    if (near !== null) gates.push({ gate: g, crossing: near })
  }

  const ways = approaches(streets)

  const world = (from: number, to: number, setting: Setting): Surroundings => {
    const { levers } = setting
    // Before a bridge that cannot take everybody the queue crawls, as fast as the bridge lets it go
    const slow: [number, number][] = []
    for (const [k, [bridge, toward]] of OVER.entries()) {
      const c = crossing(bridge, toward, (from + to) * 500, levers)
      if (c.metres < 40) continue
      const crawl = Math.max(2.2, ((c.flow / 3600) * c.metres) / c.waiting)
      for (const a of ways[k]!) if (a.near < c.metres + 500) slow.push([a.block, crawl + Math.max(0, a.near - c.metres) * 0.045])
    }
    const w = weatherOnRoads(levers.weather)
    const shut = new Map<number, readonly number[]>()
    for (const g of gates) {
      const list = closings(g.crossing, (from - 5) * 1000, (to + 5) * 1000)
      if (list.length) shut.set(g.gate, list.flatMap((c) => [c.from / 1000 + 2, c.until / 1000]))
    }
    let dark: Set<number> | null = null
    if (levers.outage > 0 && all.power) {
      dark = new Set()
      for (let s = 0; s < all.power.length; s++) if (all.power[s]! < levers.outage) dark.add(s)
    }
    return {
      demand: demandFor(streets, from, to, levers, setting.flooded),
      obstacles: { gates: shut, dark, speed: w.speed, headway: 1 + (1 / w.capacity - 1) * 1.4, slow },
      scripted: [...all.buses(from - 3600, to), ...all.rides(from, to, levers, setting.flooded)],
    }
  }

  const id = (block: number, k: number): number => block * (BLOCK + 1) + k
  const remember = (key: number, s: Snapshot): void => {
    states.delete(key)
    states.set(key, s)
    for (const old of states.keys()) {
      if (states.size <= KEEP) break
      states.delete(old)
    }
  }

  /** Window k of a block as the block itself sees it; there is one more than belongs to it. */
  function* raw(block: number, k: number, setting: Setting): Generator<void, CoreWindow> {
    const start = (block * BLOCK + SHIFT) * WINDOW - 1
    // The latest state we have
    let at = k
    while (at > 0 && !states.has(id(block, at))) at--
    if (states.has(id(block, at))) core.load(states.get(id(block, at))!)
    else {
      core.fill(start, world(start - WARM - EARLIER, start, setting))
      remember(id(block, 0), core.save())
      yield
    }
    for (; ; at++) {
      const from = start + at * WINDOW
      const w = core.run(world(from, from + SAMPLES, setting))
      const following = core.save()
      if (at < BLOCK) remember(id(block, at + 1), following)
      if (at === k) return w
      yield
      // Somebody else may have used the streets in the meantime
      core.load(following)
    }
  }

  const all: Windows = {
    *compute(index, setting) {
      const now = JSON.stringify(setting)
      if (now !== last) {
        states.clear()
        last = now
      }
      const block = Math.floor((index - SHIFT) / BLOCK)
      const k = index - SHIFT - block * BLOCK
      const w = yield* raw(block, k, setting)
      if (k > 0) return w
      yield
      const before = yield* raw(block - 1, BLOCK, setting)
      yield
      return seam(before, w, WINDOW)
    },
    buses: () => [],
    rides: () => [],
    power: null,
  }
  return all
}

/** For each way over the river the blocks on which most are bound for it, and how many metres before it they end. */
function approaches({ routes, rules, segFirst, segPiece, segAt, street, lanes }: Streets): { block: number; near: number }[][] {
  const all = new Float32Array(rules.blocks)
  const some = OVER.map(() => new Map<number, { near: number; weight: number }>())
  for (let r = 0; r < routes.count; r++) {
    const w = routes.weight[r]!
    let until = -1
    if (routes.bridge[r]) for (let k = segFirst[r]!; k < segFirst[r + 1]! && until < 0; k++) if (street[segPiece[k]!]! < 0) until = segAt[k]!
    let last = -1
    for (let k = segFirst[r]!; k < segFirst[r + 1]!; k++) {
      const p = segPiece[k]!
      if (p >= lanes || rules.block[p] === last) continue
      last = rules.block[p]!
      all[last]! += w
    }
    if (until < 0) continue
    const to = some[routes.bridge[r]! - 1]!
    last = -1
    for (let k = segFirst[r]!; k < segFirst[r + 1]! && segAt[k]! < until; k++) {
      const p = segPiece[k]!
      if (p >= lanes) continue
      const block = rules.block[p]!
      const known = to.get(block) ?? { near: Infinity, weight: 0 }
      known.near = Math.min(known.near, until - (segAt[k + 1] ?? until))
      if (block !== last) known.weight += w
      last = block
      to.set(block, known)
    }
  }
  return some.map((m) => [...m].filter(([block, x]) => x.weight > 0.6 * all[block]!).map(([block, x]) => ({ block, near: x.near })))
}

/** The railroad crossing at a place along a street. */
function crossingOf(path: Float32Array, at: number): number | null {
  let i = 0
  while (i + 8 < path.length && path[i + 7]! < at) i += 4
  const f = Math.min(1, Math.max(0, (at - path[i + 3]!) / Math.max(path[i + 7]! - path[i + 3]!, 0.01)))
  const c = crossingAt(path[i]! + (path[i + 4]! - path[i]!) * f, path[i + 1]! + (path[i + 5]! - path[i + 1]!) * f, 45)
  return c ? c.id : null
}
