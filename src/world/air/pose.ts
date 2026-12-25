/** From a moment of the traffic to a copy in the fleet: which model, how the wings bend, what turns. */
import { smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import type { Fleet, Posed } from './Fleet'
import { liveryOf } from './liveries'
import type { Flight } from './night'
import { doorOf } from './ramp'
import type { Craft } from './traffic'

const TAU = Math.PI * 2
/** Turns a second of a wind-milling fan; far too slow for the real thing, but that is all an eye makes out. */
const FAN = 1.7

const rows = new WeakMap<Flight, number>()

/** `t` is the archive second, `seconds` running time for what turns. */
export function posed(fleet: Fleet, c: Craft, t: number, seconds: number, fade: number, out: Posed): Posed {
  const f = c.flight
  const cls = f.type.cls
  out.model = Math.max(fleet.model(f.type.model), 0)
  const info = fleet.infos[out.model]!
  let row = rows.get(f)
  if (row === undefined) rows.set(f, (row = liveryOf(f)))
  out.x = c.x
  out.y = c.z
  out.z = -c.y
  out.heading = c.heading
  out.pitch = c.pitch
  out.roll = c.bank
  out.scale = f.type.scale
  // Wings are drawn as they hang on the ground; the load of the air bends them up.
  out.flex = c.lift * info.span * (f.type.model === 'b77l' ? 0.075 : cls === 'ga' ? 0.012 : 0.05)
  out.gear = c.gear
  out.flaps = c.flaps
  out.spoilers = c.spoilers
  out.reverse = c.reverse
  out.door = c.visit && c.phase === 'stand' && info.sill ? doorOf(c.visit, t) : 0
  const turning = info.props || info.rotor
  out.blur = c.engines ? (turning ? 1 : 0.35 + 0.65 * smoothstep(12, 60, c.speed)) : 0
  const still = hash01(f.index, 77) * TAU
  out.spin = c.engines ? (still + seconds * FAN * TAU) % TAU : still
  out.paint = row
  out.seed = hash01(f.index, 13)
  out.cabin = c.nav || c.logo ? 1 : 0.12
  out.logo = c.logo && cls !== 'ga' && cls !== 'heli' ? 1 : 0
  out.fade = fade
  return out
}
