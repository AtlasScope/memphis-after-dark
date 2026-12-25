/** Lights that trains and level crossings carry, as points that shine at their real strength. */
import { TINT, type LightField } from '../../render/Lights'
import type { StockLamp } from './Stock'
import { spot, type Pose } from './ride'

type Triple = [number, number, number]
const at: Triple = [0, 0, 0]

/** Which lamps of an engine burn: numbers known to stock.frag.glsl. `roof`: the pair above the windshield instead of the one in the nose. */
export const LAMPS = { front: 1, ditch: 2, rear: 4, rearDitch: 8, roof: 16, red: 32 } as const

/** The seven-lamp alternation of ditch lights while the horn blows, and of the lamps beside a street, in seconds. */
export const BLINK = 1.25

/** World direction of something that shines along the car: `ahead` -1 to the front, 1 to the rear, turned out sideways and up. */
export function aim(p: Pose, facing: number, side: number, up: number): Triple {
  const s = Math.sin(p.heading)
  const c = Math.cos(p.heading)
  const f = -facing
  const l = Math.hypot(1, side, up)
  return [(f * s + side * c) / l, (up + f * Math.sin(p.pitch)) / l, (-f * c + side * s) / l]
}

/**
 * Sealed beams as the federal rules want them: 200,000 candela for each lamp of the headlight and of the ditch lights. By
 * rule the headlight can be seen from 800 feet at the least; in clear air it is miles.
 */
export function engineLamps(field: LightField, lamps: readonly StockLamp[], p: Pose, bits: number, fade: number, blink: boolean, dim = 1): void {
  for (const [kind, x, y, z, facing] of lamps) {
    const front = facing < 0
    if (kind === 'marker') {
      if (bits & LAMPS.red) {
        spot(p, x, y, z, at)
        field.add({ x: at[0], y: at[1], z: at[2], size: 0.07, color: TINT.red, candela: 60 * fade, dir: aim(p, facing, 0, 0), cone: 0.4, spill: 0.02 })
      }
      continue
    }
    if (kind === 'ditch') {
      if (!(bits & (front ? LAMPS.ditch : LAMPS.rearDitch))) continue
    } else if (!(bits & (front ? LAMPS.front : LAMPS.rear)) || (front && (kind === 'head') !== (bits & LAMPS.roof) > 0)) continue
    const ditch = kind === 'ditch'
    spot(p, x, y, z + facing * 0.05, at)
    field.add({
      x: at[0],
      y: at[1],
      z: at[2],
      size: 0.09,
      color: TINT.halogen,
      candela: (ditch ? 1.2e5 : 2e5) * fade * dim,
      // Ditch lights cross in front of the engine and reach out over both edges of the track.
      dir: aim(p, facing, ditch ? -Math.sign(x) * 0.09 : 0, ditch ? -0.03 : -0.012),
      cone: ditch ? 0.985 : 0.992,
      spill: 0.0025,
      ...(ditch && blink ? { period: BLINK / 2, duty: 0.5, phase: x < 0 ? 0 : 0.5 } : {}),
    })
  }
}

/** The red flasher on the last coupler, which has taken the place of the caboose: it burns only in the dark. */
export function tailLamp(field: LightField, p: Pose, half: number, dark: number, phase: number): void {
  if (dark <= 0) return
  spot(p, 0, 1.55, half + 0.17, at)
  field.add({ x: at[0], y: at[1], z: at[2], size: 0.06, color: TINT.red, candela: 160 * dark, dir: aim(p, 1, 0, 0), cone: 0.5, spill: 0.1, period: 1, duty: 0.22, phase })
}
