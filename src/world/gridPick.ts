/** What the pointer finds in the power network: towers, stations, and with the lens on the lines themselves. */
import { Vector3, type Ray } from 'three'
import type { GridState } from '../city/gridFlow'
import type { GridFile } from './grid.decode'
import type { Pond } from './gridRoutes'
import type { Pick } from './World'

const count = (n: number): string => Math.round(n).toLocaleString('en-US')
const feet = (m: number): string => count(m * 3.28084)

/** "Allen - Southgate #2 161kV" as people say it. */
export function lineName(raw: string): string {
  const s = raw
    .replace(/\btransmission line\b|\b\d+ ?kv\b|#\d+|\bTVA\b|\bsub(station)?\b/giu, ' ')
    .replace(/\s+-\s+/gu, ' to ')
    .replace(/\s+/gu, ' ')
    .trim()
  return /[a-z]/iu.test(s) ? s : ''
}

/** What people see, by the beginning of the kind's name in pipeline/models/grid/structures.py: longer names first. */
const KINDS: readonly [start: string, words: string][] = [
  ['hframe230', 'Two tall poles with one long arm'],
  ['h', 'Two wooden poles with a crossarm'],
  ['three', 'Three wooden poles side by side, one for each wire'],
  ['singleend', 'A strong steel pole that takes the pull of the wires'],
  ['single', 'A steel pole with all its arms on one side'],
  ['post', 'A steel pole whose insulators reach out to the wires'],
  ['tripost', 'A slender pole with its three wires in a triangle'],
  ['tee', 'A pole with two level arms'],
  ['davit', 'A steel pole with arms on both sides'],
  ['comb', 'A steel pole with many short arms'],
  ['doubletall', 'A lattice tower that lifts the wires over the lake'],
  ['double', 'A steel lattice tower with room for two lines'],
  ['strain', 'A heavy lattice tower that takes the pull of the wires'],
  ['angle', 'A heavy lattice tower that takes the pull of the wires'],
  ['waist', 'A lattice tower for one line, narrow at the waist'],
  ['umbrella', 'A small lattice tower with drooping arms'],
  ['corner', 'A heavy lattice tower where the line bends'],
  ['deltatall', 'A lattice tower that lifts the wires over the water'],
  ['delta', 'A steel lattice tower with its three wires side by side'],
  ['portal', 'The gantry where the line ends'],
  ['gantry', 'The gantry where the line ends'],
]

/** Stations that serve one place only: where, within how many metres, and what they are for. */
const PLACES: readonly [e: number, n: number, r: number, text: string][] = [
  [-8610, -9140, 260, 'It serves Colossus 1, the data center beside it.'],
  [-7976, -8662, 160, 'Here the power from the TVA plant beside it goes onto the lines.'],
  [1820, -16785, 200, 'Here the power from the TVA plant beside it goes onto the lines.'],
]
/** Owners that sell power; every other owner runs a station for itself. */
const UTILITY = /MLGW|Memphis Light|Entergy|Tennessee Valley|West Memphis/u

const SCALE = ' The circle of light covers three acres for every megawatt.'

const [p0, p1, at, q] = [new Vector3(), new Vector3(), new Vector3(), new Vector3()]

/** Lines of the map that a support carries; made once for each file. */
const carried = new WeakMap<GridFile, Int32Array>()
function lineOf(file: GridFile): Int32Array {
  let l = carried.get(file)
  if (!l) {
    l = new Int32Array(file.street).fill(-1)
    const w = file.wires
    for (let i = 0; i < w.length; i += 6) for (const s of [w[i]!, w[i + 1]!]) if (s < l.length) l[s] = w[i + 5]!
    carried.set(file, l)
  }
  return l
}

/** `ponds`: the circles of light round the stations while the lens is on, otherwise none. */
export function pickGrid(file: GridFile, state: GridState, ray: Ray, pixel: number, ponds: readonly Pond[] | null, campus: boolean): Pick | null {
  const s = file.supports
  const lines = lineOf(file)
  const { origin: o, direction: d } = ray
  let best: Pick | null = null
  let near = Infinity
  const flat = Math.hypot(d.x, d.z)

  const mwOf = (line: number): number => {
    let most = 0
    file.branches.forEach((b, i) => {
      if (b.line === line) most = Math.max(most, Math.abs(state.mw[i]!))
    })
    return most
  }
  const flows = (line: number): string => {
    const mw = mwOf(line)
    return mw >= 1 ? ` By calculation about ${count(mw)} MW run through the line at this moment.` : ''
  }
  const voltage = (kv: number): string => (kv ? `${count(kv * 1000)}-volt line` : 'High voltage line')
  const titleOf = (line: number): string => voltage(file.lines[line]?.kv ?? 0)
  /** Some towers carry two lines of different voltage; the map gives the higher one, the network knows both. */
  const titleOfBranch = (i: number): string => {
    const { nodes, a, b } = file.net
    const own = Math.max(nodes[a[i]!]!.kv, nodes[b[i]!]!.kv)
    const mapped = file.lines[file.branches[i]!.line]?.kv ?? 0
    return voltage(own && own < mapped - 30 ? own : mapped)
  }

  // Towers and poles of the high voltage lines: upright strips
  for (let i = 0; i < file.yard; i++) {
    if (i >= file.towers && !campus) break
    const dx = s.x[i]! - o.x
    const dz = s.z[i]! - o.z
    const along = flat > 1e-6 ? (dx * d.x + dz * d.z) / flat : 0
    if (along < 0 || along > 6000) continue
    const off = Math.abs(dx * d.z - dz * d.x) / Math.max(flat, 1e-6)
    const h = s.height[i]!
    const kind = file.kinds[s.kind[i]!]!
    const foot = Math.max(kind.size[2] * 0.8, 0.5)
    const slack = 2.5 * pixel * along
    if (off > foot + slack) continue
    const t = along / Math.max(flat, 1e-6)
    const y = o.y + d.y * t - s.y[i]!
    if (y < -slack || y > h + slack || off > foot * (1 - (0.75 * y) / h) + slack + 0.4 || t >= near) continue
    near = t
    const line = lines[i]!
    const words = KINDS.find(([k]) => kind.name.startsWith(k))?.[1] ?? 'A steel tower'
    const name = line >= 0 ? lineName(file.lines[line]!.name) : ''
    const measured = file.seen[i] === 1
    best = {
      title: i >= file.towers ? 'Line to Colossus 2' : line >= 0 ? titleOf(line) : 'High voltage line',
      detail:
        i >= file.towers
          ? `${words}, about ${feet(h)} feet high, seen from above in October 2026. It carries power from the gas turbines in Southaven to the data center.`
          : `${name ? `${name}. ` : ''}${words}. ${measured ? `It is ${feet(h)} feet high, measured from the air.` : `It is about ${feet(h)} feet high, like others of its kind.`}${line >= 0 ? flows(line) : ''}`,
      basis: i >= file.towers || !measured ? 'reconstructed' : 'observed',
      channel: 'power',
      at: new Vector3(o.x + d.x * t, o.y + d.y * t, o.z + d.z * t),
      distance: t,
    }
  }

  /** What a station is there for. */
  const purpose = (yard: number, e: number, n: number, feeds: boolean): string => {
    const place = PLACES.find((p) => Math.hypot(e - p[0], n - p[1]) < p[2])
    if (place) return place[3]
    const { kv, owner } = file.yards[yard]!
    if (owner && !UTILITY.test(owner)) return 'It serves this one customer.'
    const volts = (v: number): string => count(Math.round(v) * 1000)
    // Where lines of two voltages end, transformers join them
    const levels = [...new Set(file.net.nodes.filter((q) => q.yard === yard).map((q) => q.kv))].sort((a, b) => b - a)
    if (levels.length > 1) return `Transformers join lines of ${levels.slice(0, -1).map(volts).join(', ')} and ${volts(levels.at(-1)!)} volts here.`
    if (!kv) return 'Transformers change the voltage of the lines here.'
    if (kv < 50) return `A small station on the ${volts(kv)}-volt network that also feeds the streets.`
    return `The lines arrive at ${volts(kv)} volts${feeds ? ' and leave at a few thousand' : ''}.`
  }

  const station = (yard: number, node: number, at: Vector3, distance: number): Pick => {
    const y = file.yards[yard]
    const k = file.yard + yard
    const out = state.taken[node] ?? 0
    const feeds = (file.net.nodes[node]?.weight ?? 0) > 0.002
    const units = feeds ? (out >= 1 ? ` About ${count(out)} MW leave here for the streets around, judged by the size of the buildings nearest to it.` : ' The streets around it are dark.') : ''
    return {
      title: y?.name || 'Substation',
      detail: `${y?.owner ? `${y.owner}. ` : ''}${purpose(yard, s.x[k]!, -s.z[k]!, feeds)}${units}${ponds && units ? SCALE : ''}`,
      basis: units ? 'simulated' : 'observed',
      channel: 'power',
      at,
      distance,
    }
  }

  // Stations: what lies inside their fence
  if (d.y < -0.01)
    file.yards.forEach((y, i) => {
      const k = file.yard + i
      const t = (s.y[k]! + 4 - o.y) / d.y
      if (t <= 0 || t >= near || t > 9000) return
      if (Math.hypot(o.x + d.x * t - s.x[k]!, o.z + d.z * t - s.z[k]!) > y.r) return
      near = t
      const node = file.net.nodes.findIndex((n) => n.yard === i && n.weight > 0)
      best = station(i, node, new Vector3(o.x + d.x * t, o.y + d.y * t, o.z + d.z * t), t)
    })

  // With the lens on, the glowing lines between the towers
  if (ponds)
    file.branches.forEach((b, i) => {
      if (b.line < 0) return
      for (let k = 1; k < b.path.length; k++) {
        const [a, c] = [b.path[k - 1]!, b.path[k]!]
        p0.set(s.x[a]!, s.y[a]! + s.height[a]! * 0.84, s.z[a]!)
        p1.set(s.x[c]!, s.y[c]! + s.height[c]! * 0.84, s.z[c]!)
        // Cheap test first: the middle of the span against the ray
        q.addVectors(p0, p1).multiplyScalar(0.5)
        const reach = p0.distanceTo(p1) * 0.5
        const m = q.sub(o)
        const along = m.dot(d)
        if (along < 0 || along - reach > near) continue
        const miss = Math.sqrt(Math.max(0, m.lengthSq() - along * along))
        const slack = 5 * pixel * along
        if (miss > reach + slack + 6) continue
        const gap = Math.sqrt(ray.distanceSqToSegment(p0, p1, at))
        const t = at.distanceTo(o)
        if (gap > slack + 1.5 || t >= near) continue
        near = t
        const l = file.lines[b.line]!
        const mw = Math.abs(state.mw[i]!)
        const name = lineName(l.name)
        best = {
          title: titleOfBranch(i),
          detail: `${name ? `${name}. ` : ''}About ${count(mw)} MW, ${count((100 * mw) / file.net.mw[i]!)} percent of what it can carry. Utilities do not publish the flows; this one follows from demand, supply and the length of the lines.`,
          basis: 'simulated',
          channel: 'power',
          at: at.clone(),
          distance: t,
        }
      }
    })

  // What is left over: the circles of light on the ground, which show from above the roofs
  if (!best && d.y < -0.01)
    for (const p of ponds ?? []) {
      const t = (p.y - o.y) / d.y
      if (p.r < 5 || o.y - p.y < 120 || t <= 0 || t >= near) continue
      const e = o.x + d.x * t
      const n = -(o.z + d.z * t)
      if (Math.hypot(e - p.e, n - p.n) > p.r) continue
      near = t
      const spot = new Vector3(e, p.y, -n)
      best =
        p.node >= 0
          ? station(file.net.nodes[p.node]!.yard, p.node, spot, t)
          : {
              title: `Colossus ${-p.node}`,
              detail: `The site draws about ${count(p.mw)} MW at this moment, from the lines and from its own turbines together. The whole city draws about ${count(state.city)} MW, spread over the circles of its substations.${SCALE}`,
              basis: 'simulated',
              channel: 'power',
              at: spot,
              distance: t,
            }
    }
  return best
}
