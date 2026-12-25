/**
 * Unpacks data/grid/grid.bin (pipeline/grid.py): a JSON head, then plain arrays whose numbers are split into bytes of
 * equal weight; some hold the difference to the number before, with the sign in the lowest bit.
 */
import type { Net, NetNode } from '../city/gridFlow'
import { BAR, type Bars } from '../render/bars'
import type { Kind, Supports } from '../render/Wires'
import { hash01 } from '../core/random'
import type { SolarRow } from './gridSolar'

export interface GridLine {
  name: string
  /** Kilovolts, 0 when the map does not say. */
  kv: number
  circuits: number
  /** OpenStreetMap way. */
  id: number
}

export interface GridFile {
  kinds: Kind[]
  bars: Bars
  /** All supports: high voltage first, then the campus lines, the yards, and from `street` on the poles along the streets. */
  supports: Supports
  /** Number of supports of the high voltage lines on the map. */
  towers: number
  /** Number of the first yard and of the first street pole. */
  yard: number
  street: number
  /** 1 where the kind and height of a high voltage support were measured. */
  seen: Uint8Array
  /** `r`: radius of a circle as large as the yard. */
  yards: { name: string; owner: string; kv: number; seen: boolean; r: number }[]
  lines: GridLine[]
  /** Rows of a, b, hold a, hold b, kind, line. */
  wires: Uint32Array
  /** Rows of a, middle, b, hold a, hold middle, hold b, kind, line. */
  loops: Uint32Array
  /** Lamps on the steel of the two gas plants: east, north, up. */
  lamps: [number, number, number][]
  /** Rows of solar modules beside the plant in Allen and at the Agricenter. */
  panels: SolarRow[]
  /** The new lines round Colossus 2: name, and their supports in order. */
  campus: [string, number[]][]
  /** Spans along the streets: supports at both ends, number of phase wires, and a share of luck that a run has as a whole. */
  spans: { count: number; a: Uint32Array; b: Uint32Array; wires: Uint8Array; luck: Float32Array }
  /** 1 on street poles whose shaft is already there as a high voltage pole. */
  bare: Uint8Array
  /** Power transformers: x, y, z, heading and kilovolts of each. */
  units: Float32Array
  /** The high voltage lines as an electrical network. */
  net: Net
  /** For every branch of the network its line (or -1 inside a station), and the supports along it from a to b. */
  branches: { line: number; path: Uint32Array }[]
}

interface Head {
  arrays: Record<string, [kind: string, delta: number, count: number, at: number]>
  kinds: Kind[]
  towers: number
  lamps?: [number, number, number][]
  panels?: SolarRow[]
  campus: [string, number[]][]
  yards: GridFile['yards']
  ways: GridLine[]
  net: { nodes: [e: number, n: number, kv: number, yard: number, weight: number, ours: number, dark: number[]][]; x: number[]; mw: number[] }
}

/** Street poles come in lengths five feet apart. A pole with a lamp is tall enough for the timber that is drawn with the lamp. */
export function poleHeight(i: number, usual: number, lamp: boolean): number {
  const step = [-1.4, 0, 0, 0, 1.4][Math.floor(hash01(i, 21) * 5)]!
  return Math.max(usual + step + (hash01(i, 22) - 0.5) * 0.5, lamp ? 11.3 : 0)
}

export function decodeGrid(raw: ArrayBuffer): GridFile {
  const v = new DataView(raw)
  if (v.getUint32(0, true) !== 0x31445247) throw new Error('not a grid file')
  const size = v.getUint32(4, true)
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 8, size))) as Head

  const get = (name: string): Int32Array => {
    const [kind, delta, n, at] = head.arrays[name]!
    const bytes = new Uint8Array(raw, 8 + size + at)
    const width = Number(kind[1])
    const out = new Int32Array(n)
    for (let k = 0; k < width; k++) for (let i = 0, o = k * n; i < n; i++, o++) out[i]! |= bytes[o]! << (8 * k)
    if (delta) {
      let sum = 0
      for (let i = 0; i < n; i++) {
        const q = out[i]! >>> 0
        sum += q & 1 ? -((q + 1) / 2) : q / 2
        out[i] = sum
      }
    } else if (kind[0] === 'i' && width < 4) for (let i = 0; i < n; i++) out[i] = (out[i]! << (32 - 8 * width)) >> (32 - 8 * width)
    return out
  }

  const cols = ['ax', 'ay', 'az', 'ar', 'bx', 'by', 'bz', 'br'].map((c) => get('bar_' + c))
  const [kind, level, dense] = [get('bar_kind'), get('bar_level'), get('bar_dense')]
  const turn = 'bar_turn' in head.arrays ? get('bar_turn') : new Int32Array(kind.length)
  const bars = new Float32Array(kind.length * BAR)
  for (let i = 0; i < kind.length; i++) {
    const o = i * BAR
    for (let k = 0; k < 8; k++) bars[o + k] = cols[k]![i]! / (k % 4 === 3 ? 1000 : 100)
    bars[o + 8] = kind[i]!
    bars[o + 9] = level[i]!
    bars[o + 10] = dense[i]! / 255
    bars[o + 11] = (turn[i]! / 255) * (Math.PI / 2)
  }

  const te = get('tower_e')
  const pe = get('pole_e')
  const street = te.length
  const count = street + pe.length
  const s: Supports = {
    count,
    x: new Float32Array(count),
    y: new Float32Array(count),
    z: new Float32Array(count),
    turn: new Float32Array(count),
    height: new Float32Array(count),
    kind: new Uint8Array(count),
    pull: new Uint8Array(count),
    lamp: new Uint8Array(count),
  }
  const [tn, ty, tt, th, tk, tf] = [get('tower_n'), get('tower_y'), get('tower_turn'), get('tower_height'), get('tower_kind'), get('tower_flags')]
  const seen = new Uint8Array(street)
  for (let i = 0; i < street; i++) {
    s.x[i] = te[i]! / 100
    s.y[i] = ty[i]! / 100
    s.z[i] = -tn[i]! / 100
    s.turn[i] = (tt[i]! / 65536) * 2 * Math.PI
    s.height[i] = th[i]! / 100
    s.kind[i] = tk[i]!
    s.pull[i] = tf[i]! & 1
    seen[i] = (tf[i]! >> 1) & 1
  }
  const [pn, py, pk] = [get('pole_n'), get('pole_y'), get('pole_kind')]
  const bare = new Uint8Array(count)
  for (let i = 0, o = street; i < pe.length; i++, o++) {
    s.x[o] = pe[i]! / 10
    s.y[o] = py[i]! / 10
    s.z[o] = -pn[i]! / 10
    s.kind[o] = pk[i]! & 63
    bare[o] = pk[i]! >> 7
    s.lamp[o] = (pk[i]! >> 6) & 1
    s.height[o] = poleHeight(o, head.kinds[s.kind[o]!]!.size[0]!, s.lamp[o] === 1)
  }

  const lengths = get('run_length')
  const wiresOf = get('run_wires')
  const poles = get('run_pole')
  const spans = { count: 0, a: new Uint32Array(poles.length), b: new Uint32Array(poles.length), wires: new Uint8Array(poles.length), luck: new Float32Array(poles.length) }
  // A pole faces along the first run that passes it, halfway between the directions to its neighbours
  const turned = new Uint8Array(count)
  for (let r = 0, at = 0; r < lengths.length; at += lengths[r]!, r++) {
    const n = lengths[r]!
    for (let i = 0; i < n; i++) {
      const p = street + poles[at + i]!
      if (i > 0) {
        spans.a[spans.count] = street + poles[at + i - 1]!
        spans.b[spans.count] = p
        spans.wires[spans.count] = wiresOf[r]!
        spans.luck[spans.count++] = (r * 0.61803398875) % 1
      }
      if (turned[p]) continue
      turned[p] = 1
      let e = 0
      let q = 0
      for (const [j, k] of [
        [i - 1, i],
        [i, i + 1],
      ] as const) {
        if (j < 0 || k >= n) continue
        const a = street + poles[at + j]!
        const b = street + poles[at + k]!
        const dx = s.x[b]! - s.x[a]!
        const dn = s.z[a]! - s.z[b]!
        const l = Math.hypot(dx, dn) || 1
        e += dx / l
        q += dn / l
      }
      s.turn[p] = Math.atan2(e, q)
    }
  }

  const rows = (names: string[]) => {
    const columns = names.map(get)
    const out = new Uint32Array(columns[0]!.length * names.length)
    columns.forEach((c, k) => c.forEach((x, i) => (out[i * names.length + k] = x)))
    return out
  }
  const [ue, un, uy, ut, uv] = [get('unit_e'), get('unit_n'), get('unit_y'), get('unit_turn'), get('unit_kv')]
  const units = new Float32Array(ue.length * 5)
  for (let i = 0; i < ue.length; i++) units.set([ue[i]! / 10, uy[i]! / 10, -un[i]! / 10, (ut[i]! / 255) * 2 * Math.PI, uv[i]! * 5], i * 5)
  const nodes: NetNode[] = head.net.nodes.map(([e, n, kv, yard, weight, ours, dark]) => ({ e, n, kv, yard, weight, ours: ours === 1, dark }))
  const [branchLine, branchLength, branchPath] = [get('branch_line'), get('branch_length'), get('branch_path')]
  let from = 0
  const branches = Array.from(branchLine, (line, i) => ({ line: line === 65535 ? -1 : line, path: Uint32Array.from(branchPath.subarray(from, (from += branchLength[i]!))) }))
  return {
    kinds: head.kinds,
    bars,
    supports: s,
    towers: head.towers,
    yard: street - head.yards.length,
    street,
    seen,
    yards: head.yards,
    lines: head.ways,
    wires: rows(['wire_a', 'wire_b', 'wire_ha', 'wire_hb', 'wire_kind', 'wire_way']),
    loops: rows(['loop_a', 'loop_m', 'loop_b', 'loop_ha', 'loop_hm', 'loop_hb', 'loop_kind', 'loop_way']),
    campus: head.campus,
    lamps: head.lamps ?? [],
    panels: head.panels ?? [],
    spans,
    bare,
    units,
    net: { nodes, a: get('branch_a'), b: get('branch_b'), x: head.net.x, mw: head.net.mw },
    branches,
  }
}
