/** Lights that vessels carry: the prescribed ones for the Western Rivers and the floods over the decks. */
import { saturate } from '../../core/math'
import { hash01 } from '../../core/random'
import { ALWAYS, TINT, WITH_LAMPS, type LightField } from '../../render/Lights'
import type { ModelInfo } from '../../workers/fleet.decode'
import type { Hull, Spot } from './Yard'

const YELLOW = [1.0, 0.62, 0.06] as const
const WARM = [1.0, 0.72, 0.42] as const
const COOL = [0.93, 1.0, 1.02] as const
const cosd = (d: number) => Math.cos((d * Math.PI) / 180)

/** Position in the world of a place given in the boat's axes. */
export function out(s: Spot, right: number, ahead: number, up: number): [number, number, number] {
  return [s.x + s.sin * ahead + s.cos * right, s.y + up, s.z - s.cos * ahead + s.sin * right]
}
/** World direction for one given in the boat's axes. */
function turn(s: Spot, right: number, ahead: number, up = 0): [number, number, number] {
  const l = Math.hypot(right, ahead, up) || 1
  return [(s.sin * ahead + s.cos * right) / l, up / l, (-s.cos * ahead + s.sin * right) / l]
}

const RED_WHITE_RED = [TINT.red, TINT.white, TINT.red] as const

/** What a boat is doing, as far as her lights tell it. */
export type Duty = 'pushing' | 'alone' | 'moored' | 'dredging'

/**
 * The lights the Inland Navigation Rules ask for. Pushing barges on the Western Rivers (rule 24): side lights, two yellow
 * lights one above the other astern and no white light at the masthead; the head of the tow has its own side lights and a
 * yellow flasher that shows forward only, 50 to 70 times a minute. Everybody else under way (rule 23): side lights, a white
 * light at the masthead that shows where the side lights do, and one white light astern. A dredge at work shows red over
 * white over red (rule 27). Whoever lies at a dock needs none.
 */
export function running(field: LightField, hull: Hull, s: Spot, info: ModelInfo, duty: Duty, on: number, load: number): void {
  if (duty === 'moored' || on <= 0) return
  const { marks } = info
  const k = hull.raw.scale
  const pair = (right: number, ahead: number, up: number, candela: number) => {
    for (const side of [1, -1] as const) {
      const [x, y, z] = out(s, side * right, ahead, up)
      field.add({
        x,
        y,
        z,
        size: 0.1,
        color: side > 0 ? TINT.green : TINT.red,
        candela: candela * on,
        dir: turn(s, side * Math.sin(0.982), Math.cos(0.982)),
        cone: cosd(56),
        spill: 0.0,
      })
    }
  }
  if (duty === 'dredging') {
    const [, ahead, up] = marks.mast ?? [0, 0, 12]
    RED_WHITE_RED.forEach((color, i) => {
      const [x, y, z] = out(s, 0, ahead! * k, up! * k - i * 1.1)
      field.add({ x, y, z, size: 0.12, color, candela: 50 * on })
    })
    return
  }
  if (marks.side) pair(marks.side[0]! * k, marks.side[1]! * k, marks.side[2]! * k, 45)
  if (duty === 'alone' && marks.mast) {
    const [x, y, z] = out(s, 0, marks.mast[1]! * k, marks.mast[2]! * k)
    if (hull.length < 12) {
      // The one white light of a small boat shows all round.
      field.add({ x, y, z, size: 0.1, color: TINT.white, candela: 12 * on })
      return
    }
    field.add({ x, y, z, size: 0.1, color: TINT.white, candela: 95 * on, dir: turn(s, 0, 1), cone: cosd(112), spill: 0 })
  }
  if (marks.stern)
    for (const up of duty === 'pushing' ? [0, 1.1] : [0]) {
      const [x, y, z] = out(s, 0, marks.stern[1]! * k, marks.stern[2]! * k + up)
      field.add({
        x,
        y,
        z,
        size: 0.1,
        color: duty === 'pushing' ? YELLOW : TINT.white,
        candela: (duty === 'pushing' ? 45 : 22) * on,
        dir: turn(s, 0, -1),
        cone: cosd(67),
        spill: 0,
      })
    }
  const { tow } = hull
  if (tow && load > 0) {
    pair(tow.width / 2 - 0.7, tow.reach - 2.0, 3.4, 40 * load)
    const [x, y, z] = out(s, 0, tow.reach - 1.4, 3.6)
    field.add({
      x,
      y,
      z,
      size: 0.12,
      color: YELLOW,
      candela: 130 * on * load,
      dir: turn(s, 0, 1),
      cone: cosd(100),
      spill: 0,
      period: 1.0 + hash01(hull.seed, 91) * 0.18,
      duty: 0.3,
      phase: hash01(hull.seed, 92),
    })
  }
}

/**
 * The fittings of a model as visible points of light; far away only the strong ones are worth a sprite. Boats make their own
 * electricity: `ashore` is for docks, which go dark with the city.
 */
export function floods(field: LightField, s: Spot, scale: number, info: ModelInfo, fade: number, least = 0, ashore = false): void {
  info.lamps.forEach(([x, y, z, power, tint, , fx, fz], i) => {
    if (power! < least) return
    const [wx, wy, wz] = out(s, x! * scale, -z! * scale, y! * scale - 0.06)
    const aimed = fx || fz
    field.add({
      x: wx,
      y: wy,
      z: wz,
      size: 0.09,
      color: tint === 0 ? COOL : WARM,
      // Somebody switches them on one after the other at dusk.
      candela: power! * 420 * saturate(fade * 1.6 - 0.6 * hash01(i, 61)),
      dir: aimed ? turn(s, fx!, -fz!, -0.42) : [0, -1, 0],
      cone: aimed ? 0.45 : 0.1,
      spill: 0.12,
      power: ashore ? WITH_LAMPS : ALWAYS,
    })
  })
}

/** Moored fleets more than two barges wide show steady white lights at the corners toward the river; tugs pass these on both sides, so all four carry one. */
export function moored(field: LightField, x: number, y: number, z: number, h: number, long: number, wide: number, lit: number): void {
  const [sin, cos] = [Math.sin(h), Math.cos(h)]
  for (const [a, r] of [
    [long / 2 - 1.5, wide / 2 - 1.5],
    [-long / 2 + 1.5, wide / 2 - 1.5],
    [long / 2 - 1.5, -wide / 2 + 1.5],
    [-long / 2 + 1.5, -wide / 2 + 1.5],
  ] as const)
    field.add({ x: x + sin * a + cos * r, y, z: z - cos * a + sin * r, size: 0.1, color: COOL, candela: 60 * lit })
}
