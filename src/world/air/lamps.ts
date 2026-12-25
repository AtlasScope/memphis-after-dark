/** The lights an aircraft carries: position lights, strobes, beacons and landing lamps, as the camera sees them. */
import type { Vector3 } from 'three'
import { smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import { TINT, type LightField, type LightSpec } from '../../render/Lights'
import { bendOf, shapeOf, type Shape } from './shapes'
import type { Craft } from './traffic'
import type { CraftInfo } from '../../workers/craft.decode'
import type { Shades, Veils } from './Veils'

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

/** Candela of the runway turn-off lamps, by class of aircraft. */
const FAN: Partial<Record<string, number>> = { heavy: 75000, narrow: 50000, regional: 20000 }

/** Share of a turn-off lamp's light seen `out` degrees to its own side and `up` degrees above the nose: a wide, flat fan. */
export const fanShare = (out: number, up: number): number => Math.exp(-(((out - 40) / 24) ** 2)) * (Math.exp(-(((up + 3) / 9) ** 2)) + 0.03)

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
  /** Beams in the air near the camera, and how dark it is: by day nobody sees them. */
  veils: Veils | null
  dark: number
}

/** Adds one aircraft. Beams are worked out here because they are narrower than the sprite shader can draw. */
export function addLamps(field: LightField, c: Craft, a: Axes, cam: Vector3, o: LampOptions): void {
  const s = shapeOf(c.flight.type.model)
  const seed = hash01(c.flight.index, 77)
  const heli = s.disc !== undefined
  const lit = o.fade
  const steady = (candela: number, share: number, period: number, duty: number, phase: number, color: LightSpec['color'], size: number) =>
    o.steady ? put(field, color, candela * share, size) : put(field, color, candela, size, period, duty, phase)

  if (c.nav) {
    const tipUp = s.tip[1] - (1 - c.lift) * s.halfSpan * bendOf(c.flight.type.model, c.flight.type.cls)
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
  const fan = (FAN[c.flight.type.cls] ?? 0) * bright * lit
  if (fan > 1) turnOff(field, a, s, cam, fan)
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
        if (o.veils && L.d < 6000) {
          const [ca, sa] = [Math.cos(aim), Math.sin(aim)]
          o.veils.beam(L.x, L.y, L.z, a.fx * ca + a.ux * sa, a.fy * ca + a.uy * sa, a.fz * ca + a.uz * sa, (candela * o.dark) / 1000, 0.095, 420)
        }
      }
    })
  }
}

/** The pair of lamps at the wing roots that light the turn off the runway. A town beside the approach sees these, not the landing beams. */
function turnOff(field: LightField, a: Axes, s: Shape, cam: Vector3, candela: number): void {
  const [aside, aft, up] = s.lamps[0]!
  for (const way of [-1, 1] as const) {
    look(a, s, way * Math.max(aside, s.body[1]), aft, up, cam)
    const out = Math.atan2(L.right * way, L.ahead) / DEG
    const rise = Math.atan2(L.above, Math.max(Math.hypot(L.ahead, L.right), 1e-3)) / DEG
    put(field, TINT.halogen, candela * fanShare(out, rise), 0.09)
  }
}

/** Propellers and rotors that turn too fast to see, as discs. `spin` is the angle of the glint. */
export function addDiscs(veils: Veils, c: Craft, a: Axes, info: CraftInfo, spin: number): void {
  const k = c.flight.type.scale
  const place = (right: number, up: number, aft: number, out: (x: number, y: number, z: number) => void) =>
    out(a.x + (a.rx * right + a.ux * up - a.fx * aft) * k, a.y + (a.ry * right + a.uy * up - a.fy * aft) * k, a.z + (a.rz * right + a.uz * up - a.fz * aft) * k)
  for (const [aside, up, aft, radius] of (info.props ?? []) as [number, number, number, number][])
    for (const way of aside > 0.1 ? [-1, 1] : [1]) place(way * aside, up, aft, (x, y, z) => veils.disc(x, y, z, a.fx, a.fy, a.fz, radius * k, spin))
  if (info.rotor) place(info.rotor[0]!, info.rotor[1]!, info.rotor[2]!, (x, y, z) => veils.disc(x, y, z, a.ux, a.uy, a.uz, info.rotor![3]! * k, spin))
}

/** An aircraft that stands on the ground, as far as its shade is concerned. */
export interface Stood {
  model: string
  scale: number
  /** East, north and height of the main wheels. */
  x: number
  y: number
  z: number
  heading: number
}

/** Up to four floodlights around it: how far east and south of it they stand. */
export type Floods = Float64Array<ArrayBuffer>
/** Height of the lamps on the masts of the ramps. */
export const MAST = 25.2

/**
 * The shade under an aircraft on the ground. Body, wings, gear and engines each keep some of the sky away; at night every
 * floodlight throws a shadow of its own, so that several of them cross under a freighter. `high`: how high the floodlights hang.
 */
export function addShades(shades: Shades, c: Stood, info: CraftInfo, ground: (east: number, north: number) => number, strength: number, floods: Floods, high: number, lit: number): void {
  const s = shapeOf(c.model)
  const k = c.scale
  const above = c.z - ground(c.x, c.y)
  if (s.disc || above > 6) return
  const near = strength * (1 - smoothstep(0, 6, above))
  const sh = Math.sin(c.heading)
  const ch = Math.cos(c.heading)
  // An apron falls by a metre in a hundred, which is more than a foot under a long wing.
  const r = s.halfSpan * 0.6 * k
  const east = (ground(c.x + r, c.y) - ground(c.x - r, c.y)) / (2 * r)
  const south = (ground(c.x, c.y - r) - ground(c.x, c.y + r)) / (2 * r)
  const put = (x: number, z: number, turn: number, halfWide: number, halfLong: number, soft: number, dark: number, taper = 0) => {
    const [e, n, along] = [c.x + x, c.y - z, c.heading + turn]
    let y = ground(e, n)
    let [toEast, toSouth] = [east, south]
    if (halfLong > 5) {
      // The slabs are laid in folds, so a long shade follows the ground beneath its own two ends.
      const [dx, dn] = [Math.sin(along), Math.cos(along)]
      const l = halfLong * 0.75
      const [a, b] = [ground(e + dx * l, n + dn * l), ground(e - dx * l, n - dn * l)]
      const miss = (a - b) / (2 * l) - (east * dx - south * dn)
      toEast += miss * dx
      toSouth -= miss * dn
      y = Math.max(y, (a + b) / 2)
    }
    shades.add(e, y, -n, along, halfWide, halfLong, soft, dark * near, toEast, toSouth, taper)
  }
  const under = (right: number, aft: number, turn: number, halfWide: number, halfLong: number, soft: number, dark: number, taper = 0) =>
    put((ch * right - sh * aft) * k, (sh * right + ch * aft) * k, turn, halfWide * k, halfLong * k, soft * k, dark, taper)
  const [axis, radius] = s.body
  const gap = Math.max(axis - radius, 0.4)
  const middle = s.length * 0.5 - s.gear
  under(0, middle, 0, radius * 0.85, s.length * 0.42, radius * 0.5 + gap * 0.45, 0.72)
  // Wing from its root to the tip, swept back by what the shape says.
  const root = s.gear * 0.86
  const tip = s.tip[0]
  const out = s.halfSpan - radius
  const sweep = Math.atan2(tip - root, out)
  const chord = s.halfSpan * 0.17
  const aft = root + (tip - root) * 0.42 - s.gear
  for (const way of [-1, 1]) {
    under(way * (radius + out * 0.42), aft, way * (Math.PI / 2 + sweep), chord, out * 0.46, 1.6 + gap * 0.5, 0.36, 0.45)
    // Main gear.
    under(way * s.halfSpan * 0.19, 0, 0, s.halfSpan * 0.03, s.halfSpan * 0.055, 0.35, 0.85)
  }
  const engine = info.span * 0.33
  if (s.halfSpan > 11 && !['b712', 'crj9', 'c680'].includes(c.model)) for (const way of [-1, 1]) under(way * engine, s.gear * 0.7 - s.gear, 0, radius * 0.4, radius * 0.95, radius * 0.4, 0.55)
  if (!high || lit < 0.05) return

  // Some light always comes from further away.
  let sum = high > 20 ? 2.5e-4 : 8e-5
  for (let i = 0; i < 4; i++) sum += from(floods, i, high)
  const wing = Math.min(axis, s.tip[1]) * 0.9
  const plane = s.fin > axis + radius * 3 && ['b712', 'crj9', 'at72', 'c680', 'c17', 'b350'].includes(c.model) ? s.fin * 0.97 : axis + radius * 0.5
  for (let i = 0; i < 4; i++) {
    const share = (from(floods, i, high) / sum) * lit
    if (share < 0.12) continue
    const mx = floods[i * 2]!
    const mz = floods[i * 2 + 1]!
    // Seen from the lamp a flat thing is thrown on the ground in its own shape, only larger and further away.
    const thrown = (right: number, back: number, up: number, turn: number, halfWide: number, halfLong: number, dark: number, taper = 0) => {
      const f = high / (high - Math.min(up * k, high * 0.7))
      const x = (ch * right - sh * back) * k
      const z = (sh * right + ch * back) * k
      put(mx + (x - mx) * f, mz + (z - mz) * f, turn, halfWide * k * f, halfLong * k * f, 0.3 + 1.9 * (f - 1), dark * share, taper)
    }
    const across = ((ch * mx + sh * mz) / Math.max(high - axis * k, 3)) ** 2
    thrown(0, middle, axis, 0, radius * Math.sqrt(1 + across), s.length * 0.46, 0.92)
    for (const way of [-1, 1]) thrown(way * (radius + out * 0.45), root + (tip - root) * 0.45 - s.gear, wing, way * (Math.PI / 2 + sweep), chord * 0.72, out * 0.54, 0.88, 0.5)
    if (share > 0.2) thrown(0, s.length * 0.93 - s.gear, plane, Math.PI / 2, s.halfSpan * 0.085, s.halfSpan * 0.38, 0.8)
  }
}

/** Light on the ground at the aircraft from one lamp, for comparison with the others. */
function from(floods: Floods, i: number, high: number): number {
  const d2 = floods[i * 2]! ** 2 + floods[i * 2 + 1]! ** 2
  return high / (d2 + high * high) ** 1.5
}
