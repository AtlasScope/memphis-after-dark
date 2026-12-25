/** The lines of light that the lens shows where trains and trolleys run. */
import type { RailWays } from '../../city/railWays'
import type { PathSpec } from '../../render/Paths'

/** Points closer than this to the straight line are left out, metres: curves must look like curves. */
const SLACK = 0.3
/** Of its height a line may be off by more than aside. */
const HEIGHT = 0.4
const LEAST = 10
const MOST = 700

/** Every stretch of rail once, brighter the more trains a day it carries. `daily`: trains a day on each way. */
export function routesOf(ways: RailWays, names: readonly string[], daily: readonly number[], up = 1.2): PathSpec[] {
  const share = new Map(names.map((n, i) => [n, daily[i]!]))
  return ways.stretches(names).map(({ points: p, from, ways: users }) => {
    const out: number[] = []
    let a = 0
    const put = (i: number) => out.push(p[i * 4]!, p[i * 4 + 2]! + up, p[i * 4 + 1]!, from + p[i * 4 + 3]!)
    const n = p.length / 4
    put(0)
    for (let i = 1; i < n - 1; i++) {
      const far = p[i * 4 + 3]! - p[a * 4 + 3]!
      if (far < LEAST) continue
      // Would a line to the point after this one leave any of those in between too far aside?
      const de = p[i * 4 + 4]! - p[a * 4]!
      const dn = p[i * 4 + 5]! - p[a * 4 + 1]!
      const long = Math.hypot(de, dn)
      let off = 0
      const rise = (p[i * 4 + 6]! - p[a * 4 + 2]!) / long
      for (let k = a + 1; k <= i; k++) {
        const e = p[k * 4]! - p[a * 4]!
        const m = p[k * 4 + 1]! - p[a * 4 + 1]!
        const high = p[k * 4 + 2]! - p[a * 4 + 2]! - rise * Math.hypot(e, m)
        off = Math.max(off, Math.abs(e * dn - m * de) / long, Math.abs(high) * HEIGHT)
      }
      if (off > SLACK || far > MOST) {
        put(i)
        a = i
      }
    }
    put(n - 1)
    const trains = users.reduce((s, w) => s + share.get(w)!, 0)
    return { points: out, weight: Math.min(1, 0.22 + trains / 22), phase: 0 }
  })
}
