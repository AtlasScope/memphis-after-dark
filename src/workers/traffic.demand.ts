/** Turns the numbers of src/city/road.ts into what the simulation asks for: how many set off, by kind of trip. */
import type { Levers } from '../city/levers'
import { arena, bridgeFlow, inwardShare, newYear, rate, shut, weatherOnRoads } from '../city/road'
import type { Demand } from './traffic.core'
import type { Streets } from './traffic.streets'

const BRIDGES = [null, ['i40', 'east'], ['i40', 'west'], ['i55', 'east'], ['i55', 'west']] as const
/** Bits of `route.closed` in public/data/traffic/routes.bin. */
const CLOSED = { riverside: 1, beale: 2, southMain: 4 } as const

/** Everything that decides how many vehicles set off between two moments, seconds since 1970. */
export function demandFor(streets: Streets, since: number, to: number, levers: Readonly<Levers>, flooded: boolean): Demand {
  const step = 60
  // Whole minutes, so that two calls that share a minute agree about it
  const from = Math.floor(since / step) * step
  const n = Math.ceil((to - from) / step) + 2
  const make = (): Float32Array => new Float32Array(n)
  const d: Demand = { from, step, rate: Array.from({ length: 6 }, make), bridge: Array.from({ length: 5 }, make), single: Array.from({ length: 5 }, make), rig: Array.from({ length: 5 }, make), trucks: make(), come: make(), go: make(), shut: new Uint8Array(n) }
  // What the routes over each bridge add up to on an average day
  const day = [0, 0, 0, 0, 0]
  const { routes } = streets
  for (let r = 0; r < routes.count; r++) day[routes.bridge[r]!]! += routes.weight[r]!
  const thin = weatherOnRoads(levers.weather).volume * (1 - 0.35 * levers.outage)
  for (let i = 0; i < n; i++) {
    const ms = (from + i * step) * 1000
    for (const [k, name] of [
      [0, 'street'],
      [1, 'motorway'],
    ] as const) {
      const all = rate(name, ms) * thin
      const inward = inwardShare(name, ms)
      d.rate[k * 3]![i] = all
      d.rate[k * 3 + 1]![i] = all * 2 * inward
      d.rate[k * 3 + 2]![i] = all * 2 * (1 - inward)
    }
    for (let b = 1; b < 5; b++) {
      const [bridge, toward] = BRIDGES[b]!
      const f = bridgeFlow(bridge, toward, ms, levers)
      d.bridge[b]![i] = f.all / Math.max(day[b]!, 1)
      d.single[b]![i] = f.trucks / Math.max(f.all, 1)
      d.rig[b]![i] = f.rigs / Math.max(f.all, 1)
    }
    d.trucks[i] = Math.min(3, Math.max(0.2, rate('trucks', ms) / Math.max(rate('street', ms), 1e-4)))
    const a = arena(ms, levers)
    const y = newYear(ms, levers)
    d.come[i] = a.coming + y.coming
    d.go[i] = a.leaving + y.leaving
    d.shut[i] = (flooded || shut('riverside', ms, levers) ? CLOSED.riverside : 0) | (shut('beale', ms, levers) ? CLOSED.beale : 0) | (shut('southMain', ms, levers) ? CLOSED.southMain : 0)
  }
  return d
}
