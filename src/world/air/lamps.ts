/** The lights an aircraft carries: position lights, strobes, beacons and landing lamps, as the camera sees them. */
import type { Vector3 } from 'three'
import { smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import { TINT, type LightField, type LightSpec } from '../../render/Lights'
import { shapeOf, type Shape } from './shapes'
import type { Craft } from './traffic'

const DEG = Math.PI / 180
/** Half widths of a landing lamp's beam where it has fallen to half, sideways and up and down. */
const WIDE = 5.5 * DEG
const HIGH = 3.75 * DEG

/** The aircraft's own axes in world space (x east, y up, z south), and its place. */
export interface Axes {
  x: number
  y: number
  z: number
  fx: number
  fy: number
  fz: number
  rx: number
  ry: number
  rz: number
  ux: number
  uy: number
  uz: number
}

export const axes = (): Axes => ({ x: 0, y: 0, z: 0, fx: 0, fy: 0, fz: -1, rx: 1, ry: 0, rz: 0, ux: 0, uy: 1, uz: 0 })

export function setAxes(c: Pick<Craft, 'x' | 'y' | 'z' | 'heading' | 'pitch' | 'bank'>, a: Axes): Axes {
  const sh = Math.sin(c.heading)
  const ch = Math.cos(c.heading)
  const sp = Math.sin(c.pitch)
  const cp = Math.cos(c.pitch)
  const sb = Math.sin(c.bank)
  const cb = Math.cos(c.bank)
  a.x = c.x
  a.y = c.z
  a.z = -c.y
  a.fx = sh * cp
  a.fy = sp
  a.fz = -ch * cp
  // Without bank: right is level, up is right x forward.
  const ux = -sh * sp
  const uy = cp
  const uz = ch * sp
  a.rx = ch * cb - ux * sb
  a.ry = -uy * sb
  a.rz = sh * cb - uz * sb
  a.ux = ux * cb + ch * sb
  a.uy = uy * cb
  a.uz = uz * cb + sh * sb
  return a
}

/** Share of a landing lamp's candela seen `side` and `up` radians off its axis: the beam, its skirt and stray light. */
export function beamShare(side: number, up: number): number {
  const q = (side / WIDE) ** 2 + (up / HIGH) ** 2
  const off = Math.hypot(side, up)
  return 2 ** -q + 0.035 * 2 ** -((off / (17 * DEG)) ** 2) + 0.0015 * Math.max(0, Math.cos(Math.min(off, Math.PI))) ** 2
}

/** Candela of a red or green position light by angle from straight ahead, after the airworthiness rules. */
const side = (deg: number) => (deg > 112 || deg < -3 ? 0 : (deg < 10 ? 110 : deg < 20 ? 110 - (deg - 10) * 5 : 60 - ((deg - 20) / 90) * 35) * (1 - smoothstep(107, 112, deg)) * smoothstep(-3, 1, deg))

const spec: LightSpec = { x: 0, y: 0, z: 0, color: TINT.white, candela: 0 }
const L = { x: 0, y: 0, z: 0, d: 0, ahead: 0, right: 0, above: 0 }

function look(a: Axes, s: Shape, right: number, aft: number, up: number, cam: Vector3): void {
  const f = s.gear - aft
  L.x = a.x + a.rx * right + a.ux * up + a.fx * f
  L.y = a.y + a.ry * right + a.uy * up + a.fy * f
  L.z = a.z + a.rz * right + a.uz * up + a.fz * f
  const dx = cam.x - L.x
  const dy = cam.y - L.y
  const dz = cam.z - L.z
  L.d = Math.max(Math.hypot(dx, dy, dz), 1)
  L.ahead = (dx * a.fx + dy * a.fy + dz * a.fz) / L.d
  L.right = (dx * a.rx + dy * a.ry + dz * a.rz) / L.d
  L.above = (dx * a.ux + dy * a.uy + dz * a.uz) / L.d
}

function put(field: LightField, color: LightSpec['color'], candela: number, size: number, period = 0, duty = 0, phase = 0): void {
  // Not worth a sprite: fainter than the faintest star from here.
  if (candela / (L.d * L.d) < 2e-8) return
  spec.x = L.x
  spec.y = L.y
  spec.z = L.z
  spec.color = color
  spec.candela = candela
  spec.size = size
  spec.period = period
  spec.duty = duty
  spec.phase = phase
  field.add(spec)
}

export interface LampOptions {
  /** 0..1, for fading in and out. */
  fade: number
  /** Flashing lights burn evenly, for when time runs fast. */
  steady: boolean
}

/** Adds one aircraft. Beams are worked out here because they are narrower than the sprite shader can draw. */
export function addLamps(field: LightField, c: Craft, a: Axes, cam: Vector3, o: LampOptions): void {
  const s = shapeOf(c.flight.type.model)
  const k = c.flight.type.scale
  const seed = hash01(c.flight.index, 77)
  const heli = s.disc !== undefined
  const lit = o.fade
  const steady = (candela: number, share: number, period: number, duty: number, phase: number, color: LightSpec['color'], size: number) =>
    o.steady ? put(field, color, candela * share, size) : put(field, color, candela, size, period, duty, phase)

  if (c.nav) {
    const tipUp = s.tip[1] - (c.lift < 1 ? (1 - c.lift) * s.halfSpan * 0.035 : 0)
    for (const way of [-1, 1] as const) {
      look(a, s, way * s.halfSpan, s.tip[0], tipUp, cam)
      const off = Math.atan2(L.right * way, L.ahead) / DEG
      const flat = 1 - 0.8 * Math.abs(L.above)
      put(field, way < 0 ? TINT.red : TINT.green, side(off) * flat * lit * (heli ? 0.6 : 1), 0.05)
      if (c.strobe && !heli) {
        // Two flashes in quick succession on some types, one on others.
        for (let i = 0; i < (o.steady ? 1 : s.burst); i++) steady(3600 * lit * flat, 0.07, s.beat, 0.045, seed - i * 0.16, TINT.xenon, 0.05)
      }
    }
    look(a, s, 0, s.tail[0], s.tail[1], cam)
    const behind = Math.acos(Math.max(-1, Math.min(1, -L.ahead))) / DEG
    put(field, TINT.led, 48 * (1 - smoothstep(66, 74, behind)) * lit, 0.05)
    if (c.strobe && !heli && L.ahead < 0.4) steady(2400 * lit, 0.07, s.beat, 0.045, seed, TINT.xenon, 0.05)
  }
  if (c.beacon) {
    look(a, s, 0, s.gear * 0.92, s.body[0] + s.body[1] + 0.15, cam)
    if (L.above > -0.2) steady(420 * lit * smoothstep(-0.2, 0.05, L.above), 0.12, 1.2, 0.08, seed + 0.5, TINT.red, 0.07)
    look(a, s, 0, s.gear * 0.86, s.body[0] - s.body[1] - 0.12, cam)
    if (L.above < 0.2) steady(420 * lit * smoothstep(0.2, -0.05, L.above), 0.12, 1.2, 0.08, seed + 0.5, TINT.red, 0.07)
  }
  const bright = Math.max(c.landing, 0)
  if (bright > 0.002 || c.taxi > 0.002) {
    // Lamps are aimed so that they follow the glide path when the nose is a little up.
    const aim = c.phase === 'air' ? -5.6 * DEG : -2.2 * DEG
    s.lamps.forEach(([aside, aft, up, power], i) => {
      const wing = i === 0 && aside > 0.2
      const candela = (wing ? power * bright : power * Math.max(bright, c.taxi * 0.22)) * lit
      if (candela < 1) return
      for (const way of wing ? ([-1, 1] as const) : ([1] as const)) {
        look(a, s, way * (wing ? aside : 0), aft, up, cam)
        const share = beamShare(Math.atan2(L.right, L.ahead), Math.atan2(L.above, Math.max(Math.hypot(L.ahead, L.right), 1e-3)) - aim)
        put(field, power > 300000 ? TINT.halogen : TINT.led, candela * share * (wing ? 1 : 1.4), 0.13)
      }
    })
  }
  void k
}
