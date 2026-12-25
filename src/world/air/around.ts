/**
 * The fixed lights of the sky over the whole region: red lamps on masts, chimneys and towers, green rims of hospital
 * pads, the small airfields and the turning beacons of all of them. Written by pipeline/models/air/around.py.
 */
import type { Vector3 } from 'three'
import { hash01 } from '../../core/random'
import { TINT, type LightField, type LightSpec } from '../../render/Lights'

/** East, north, height of the ground, height above it, how it is lit, what it is. */
export type Lit = [number, number, number, number, string, string]

export interface Around {
  masts: Lit[]
  pads: { y: number; at: [number, number][] }[]
  /** Place, height, kind (w white, y yellow towards the far end, e end, p slope, f flash), level, course. */
  fields: { id: string; lights: [number, number, number, string, number, number][]; beacon: [number, number, number] | null }[]
}

/** Two flashes of the turning beacon, white and green, in every turn of ten seconds twice over. */
const TURN = 5
const RAD = Math.PI / 180
const YELLOW = [1.75, 0.86, 0.06] as const
/** Light that nobody sees any more on a phone or a screen, in lux at the eye, through a lens of 46 degrees. */
const FAINT = 1.6e-7
const LENS46 = Math.tan(23 * RAD)

export interface AroundState {
  /** Red lamps come on when the northern sky falls below about 650 lux, a little before sunset. */
  dusk: boolean
  /** Runway lights and beacons, from sunset to sunrise and in fog. */
  dark: boolean
}

/** All lamps that burn in this state of the day. The list only changes when the state does. */
export function lampsAround(a: Around, s: AroundState, beacons: readonly (readonly [number, number, number])[]): LightSpec[] {
  const out: LightSpec[] = []
  const put = (x: number, y: number, z: number, color: LightSpec['color'], candela: number, size: number, more?: Partial<LightSpec>) => {
    out.push({ x, y, z, color, candela, size, spill: 0.03, ...more })
  }
  a.masts.forEach(([e, n, ground, tall, code, kind], i) => {
    const white = code === 'M' || code === 'S' || (!s.dusk && (code === 'D' || code === 'H'))
    if (!white && !s.dusk) return
    const top = ground + tall
    if (kind === 'navaid') return put(e, top, -n, TINT.red, 33, 0.09)
    // Lamps of one structure flash together, those of its neighbours do not.
    const phase = hash01(i, 83)
    if (white) {
      const day = code === 'S' || code === 'H' ? 270000 : 20000
      for (let h = top; h > ground + 60; h -= 105) put(e, h, -n, TINT.xenon, s.dusk ? 2000 : day, 0.25, { period: 1.5, duty: 0.07, phase })
      return
    }
    const tiers = tall > 107 ? Math.ceil(tall / 107) : 1
    for (let k = 0; k < tiers; k++) {
      const h = ground + tall * (1 - k / tiers)
      put(e, h, -n, TINT.red, 2000, 0.25, { period: 2, duty: 0.4, phase })
      // Steady lamps half way between the flashing ones, on opposite sides.
      if (tall > 46) for (const way of [-1, 1]) put(e + way * 0.7, h - (tall / tiers) * 0.5, -n, TINT.red, 33, 0.1)
    }
  })
  if (s.dark) {
    for (const p of a.pads) for (const [e, n] of p.at) put(e, p.y, -n, TINT.green, 14, 0.06)
    for (const f of a.fields) {
      f.lights.forEach(([e, n, y, kind, level, course], i) => {
        const dx = Math.sin(course * RAD)
        const dz = -Math.cos(course * RAD)
        const bright = [0, 18, 40, 70][level] ?? 18
        if (kind === 'w') put(e, y, -n, TINT.halogen, bright, 0.08)
        else if (kind === 'y') put(e, y, -n, TINT.halogen, bright, 0.08, { color: i % 2 ? YELLOW : TINT.halogen })
        else if (kind === 'e') {
          // Green towards those who land, red towards those who run out of runway.
          put(e, y, -n, TINT.green, bright, 0.08, { dir: [-dx, 0.05, -dz], cone: 0.05, spill: 0 })
          put(e, y, -n, TINT.red, bright * 0.7, 0.08, { dir: [dx, 0.05, dz], cone: 0.05, spill: 0 })
        } else if (kind === 'p') put(e, y, -n, level ? TINT.halogen : TINT.red, 2400, 0.1, { dir: [-dx, 0.05, -dz], cone: 0.97, spill: 0 })
        else if (kind === 'f') put(e, y, -n, TINT.xenon, 1200, 0.1, { dir: [-dx, 0.09, -dz], cone: 0.9, spill: 0.02, period: 0.5, duty: 0.05 })
      })
    }
    const all = [...beacons, ...a.fields.map((f) => f.beacon).filter((b) => b !== null).map(([e, n, y]) => [e, y, n] as const)]
    all.forEach(([e, y, n], i) => {
      const phase = hash01(i, 29)
      put(e, y, -n, TINT.led, 42000, 0.25, { period: TURN, duty: 0.035, phase })
      put(e, y, -n, TINT.green, 12000, 0.25, { period: TURN, duty: 0.035, phase: phase + 0.5 })
    })
  }
  return out
}

/** Puts those lamps into a field that can be seen from `cam`; `tan` is that of half the angle of view. */
export function addAround(out: LightField, lamps: readonly LightSpec[], cam: Vector3, tan: number): void {
  const least = FAINT * (tan / LENS46) ** 2
  for (const l of lamps) {
    const d2 = (l.x - cam.x) ** 2 + (l.y - cam.y) ** 2 + (l.z - cam.z) ** 2
    if (l.candela > least * d2) out.add(l)
  }
}
