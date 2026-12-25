/**
 * The tables of the traffic call streets and lanes by their numbers, and those change whenever the network is built anew.
 * Whoever forgets to build the tables again (pipeline/traffic.py says how) shall still see a living city: then streets get
 * the traffic that is usual for their class, and downtown is part of the wide city instead of being simulated car by car.
 */
import { STREETS, type Column, type Columns, type Network } from '../city/network'

/** The same sum as `Net.fingerprint` in pipeline/traffic_net.py, or null where a browser offers none (plain http). */
export async function fingerprint(net: Network): Promise<string | null> {
  if (!globalThis.crypto?.subtle) return null
  const parts = [net.lane.street, net.link.first, net.link.to]
  const all = new Int32Array(parts.reduce((n, p) => n + p.length, 0))
  let at = 0
  for (const p of parts) {
    all.set(p, at)
    at += p.length
  }
  const sum = new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256', all))
  return Array.from(sum.subarray(0, 6), (b) => b.toString(16).padStart(2, '0')).join('')
}

/** Vehicles a day in one direction of a street of each class, rounded from the counted streets of the city. */
const USUAL: Partial<Record<(typeof STREETS)[number], number>> = { motorway: 42000, trunk: 15000, primary: 9500, secondary: 5200, tertiary: 1900, motorway_link: 5200, unclassified: 500, residential: 260 }

export function usualFlows(net: Network): Columns {
  const n = net.street.count
  const day = new Uint8Array(n)
  const single = new Uint8Array(n).fill(9)
  const rigs = new Uint8Array(n)
  for (let s = 0; s < n; s++) {
    const kind = STREETS[net.street.class[s]!]!
    day[s] = Math.round(Math.log2(USUAL[kind] ?? 60) * 14)
    rigs[s] = kind === 'motorway' ? 22 : kind === 'primary' || kind === 'trunk' ? 5 : 1
  }
  const columns: Record<string, Column> = { day, single, rigs }
  return { info: {}, get: (name) => columns[name]! }
}

/** A file of routes without any route. */
export const noRoutes = (): Columns => ({ info: {}, get: () => new Uint8Array(0) })
