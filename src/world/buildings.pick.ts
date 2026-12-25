/** Finds the building under a ray from the records of a tile, without touching its triangles. */
import { BlockRole, Form, HEIGHT_OFFSET, STEP, type BuildingTile } from '../workers/buildings.decode'
import { blocksOf, partHeight, roofAt, siteOf } from '../workers/buildings.mesh'

export interface Hit {
  building: number
  /** Metres along the ray. */
  distance: number
}

/** Radius that holds each building around the origin of its frame, and its highest point. */
export function reaches(t: BuildingTile): { radius: Float32Array; top: Float32Array } {
  const radius = new Float32Array(t.count)
  const top = new Float32Array(t.count)
  for (let b = 0; b < t.count; b++) {
    let r = 0
    let h = 0
    for (let k = t.firstBlock[b]!; k < t.firstBlock[b + 1]!; k++) {
      const hu = t.hu[k]!, hv = t.hv[k]!
      r = Math.max(r, Math.hypot(Math.abs(t.bu[k]!) + hu, Math.abs(t.bv[k]!) + hv))
      h = Math.max(h, t.eave[k]! + (t.slope[k]! / 150) * Math.min(hu, hv) * ((t.bForm[k]! & 7) > 1 ? 2 : 1))
    }
    for (let p = t.firstPart[b]!; p < t.firstPart[b + 1]!; p++) {
      const ring = t.firstRing[p]!
      for (let c = t.firstCorner[ring]!; c < t.firstCorner[ring + 1]!; c++) {
        r = Math.max(r, Math.hypot(t.u[c]!, t.v[c]!))
        h = Math.max(h, partHeight(t, p, t.u[c]! * STEP, t.v[c]! * STEP) / STEP + t.lip[p]!)
      }
    }
    radius[b] = r * STEP + 0.3
    top[b] = h * STEP
  }
  return { radius, top }
}

/**
 * @param o  start of the ray: east, height above gauge zero, north, in metres from the corner of the tile's grid
 * @param d  unit direction in the same axes
 */
export function pickBuilding(t: BuildingTile, size: { radius: Float32Array; top: Float32Array }, unit: number, o: readonly [number, number, number], d: readonly [number, number, number], limit = Infinity): Hit | null {
  let best: Hit | null = null
  const flat = Math.hypot(d[0], d[2])
  for (let b = 0; b < t.count; b++) {
    const cx = t.cx[b]! * unit - o[0]
    const cy = t.cy[b]! * unit - o[2]
    const r = size.radius[b]!
    const base = t.base[b]! * STEP + HEIGHT_OFFSET
    // Nearest approach on the map, then the height of the ray over the building.
    const along = flat > 1e-6 ? (cx * d[0] + cy * d[2]) / flat : 0
    const off = flat > 1e-6 ? Math.abs(cx * d[2] - cy * d[0]) / flat : Math.hypot(cx, cy)
    if (off > r || along + r < 0) continue
    const s0 = flat > 1e-6 ? Math.max(0, along - r) / flat : 0
    const s1 = flat > 1e-6 ? (along + r) / flat : Infinity
    if (s0 > limit || (best && s0 > best.distance)) continue
    const h0 = o[1] + d[1] * s0
    const h1 = Number.isFinite(s1) ? o[1] + d[1] * s1 : d[1] < 0 ? -1e9 : 1e9
    if (Math.min(h0, h1) > base + size.top[b]! + 1 || Math.max(h0, h1) < base - 2) continue
    const s = inside(t, b, -cx, -cy, o[1] - base, d, Math.min(limit, best?.distance ?? Infinity))
    if (s !== null) best = { building: b, distance: s }
  }
  return best
}

function inside(t: BuildingTile, b: number, e: number, n: number, h: number, d: readonly [number, number, number], limit: number): number | null {
  const a = (t.angle[b]! / 65535) * (Math.PI / 2)
  const ca = Math.cos(a), sa = Math.sin(a)
  const u = e * ca + n * sa
  const v = -e * sa + n * ca
  const du = d[0] * ca + d[2] * sa
  const dv = -d[0] * sa + d[2] * ca
  const dh = d[1]
  let best = limit
  const form = t.form[b]! & 3
  if (form === Form.Parts) {
    for (let p = t.firstPart[b]!; p < t.firstPart[b + 1]!; p++) {
      const cross: number[] = []
      let odd = false
      for (let r = t.firstRing[p]!; r < t.firstRing[p + 1]!; r++) {
        const c0 = t.firstCorner[r]!, c1 = t.firstCorner[r + 1]!
        for (let c = c0; c < c1; c++) {
          const q = c + 1 < c1 ? c + 1 : c0
          const ua = t.u[c]! * STEP - u, va = t.v[c]! * STEP - v, ub = t.u[q]! * STEP - u, vb = t.v[q]! * STEP - v
          if (va > 0 !== vb > 0 && ua + ((ub - ua) * -va) / (vb - va) > 0) odd = !odd
          const eu = ub - ua, ev = vb - va
          const det = du * ev - dv * eu
          if (Math.abs(det) < 1e-9) continue
          const s = (ua * ev - va * eu) / det
          const w = (ua * dv - va * du) / det
          if (s > 0 && w >= 0 && w <= 1) cross.push(s)
        }
      }
      cross.sort((x, y) => x - y)
      if (odd) cross.unshift(0)
      for (let i = 0; i + 1 < cross.length + (cross.length & 1); i += 2) {
        const s0 = cross[i]!
        const s1 = Math.min(cross[i + 1] ?? 1e5, 1e5)
        const over = (s: number) => h + dh * s - partHeight(t, p, u + du * s, v + dv * s) - t.lip[p]! * STEP
        const f0 = over(s0)
        const f1 = over(s1)
        let s = -1
        if (f0 <= 0) s = h + dh * s0 > -1.5 ? s0 : -1
        else if (f1 < 0) s = s0 + ((s1 - s0) * f0) / (f0 - f1)
        if (s >= 0 && s < best) best = s
      }
    }
  } else {
    const blocks = blocksOf(siteOf(t, b, -1))
    for (const k of blocks) {
      const s0u = du !== 0 ? (k.u0 - u) / du : k.u0 < u ? -1e9 : 1e9
      const s1u = du !== 0 ? (k.u1 - u) / du : k.u1 > u ? 1e9 : -1e9
      const s0v = dv !== 0 ? (k.v0 - v) / dv : k.v0 < v ? -1e9 : 1e9
      const s1v = dv !== 0 ? (k.v1 - v) / dv : k.v1 > v ? 1e9 : -1e9
      const lo = Math.max(0, Math.min(s0u, s1u), Math.min(s0v, s1v))
      const hi = Math.min(Math.max(s0u, s1u), Math.max(s0v, s1v), 1e5)
      if (hi <= lo) continue
      const round = form === Form.Tank
      const over = (s: number) => h + dh * s - (round ? k.eave : roofAt(k, Math.max(k.u0, Math.min(k.u1, u + du * s)), Math.max(k.v0, Math.min(k.v1, v + dv * s))))
      let s = lo
      let f = over(lo)
      if (f <= 0) {
        if (h + dh * lo > -1.5 && k.role !== BlockRole.Porch && lo < best) best = lo
        continue
      }
      for (let i = 1; i <= 10; i++) {
        const q = lo + ((hi - lo) * i) / 10
        const g = over(q)
        if (g <= 0) {
          const x = s + ((q - s) * f) / (f - g)
          if (x < best) best = x
          break
        }
        s = q
        f = g
      }
    }
  }
  return best < limit ? best : null
}
