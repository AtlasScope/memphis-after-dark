/** Puts boats, tows and moored rafts together from the parts the fleet can draw. */
import { hash01 } from '../../core/random'
import { G } from '../../render/globals'
import { seedOf, type BargeKind, type Boat, type Fix, type RawVessel, type RiverIndex } from '../../sim/river'
import { buildTow, DEPTH, PITCH, type Barge, type Cargo, type Tow } from '../../sim/tow'
import type { FleetHead } from '../../workers/fleet.decode'
import type { Fleet, Placed } from './Fleet'
import type { Names } from './names'

/** A boat with everything that stays the same about it. */
export interface Hull {
  raw: RawVessel
  seed: number
  model: number
  length: number
  width: number
  /** The antenna whose position was recorded stands this far ahead of the middle of the boat. */
  antenna: number
  paint: number
  name: string
  tow: Tow | null
  /** She carries guests who can be seen on deck. */
  riders: boolean
  /** From the middle of the boat: farthest point ahead, astern, and half the greatest width. */
  ahead: number
  astern: number
  half: number
}

/** Middle of a boat in the world, with the sine and cosine of its heading. */
export interface Spot {
  x: number
  z: number
  y: number
  h: number
  sin: number
  cos: number
}

/** A boat of the present moment with the parts it is made of. */
export interface Afloat {
  boat: Boat
  hull: Hull
  spot: Spot
  /** Metres from the camera to the nearest part of boat or tow. */
  away: number
}

/** Radius of the paddle wheel's model, metres. */
const WHEEL = 2.35
const CARGO_ROW: Partial<Record<Cargo, string>> = { stone: 'd0', sand: 'd1' }
const LETTERS: Record<string, string> = { w: 'h1', r: 'h7', g: 'h6', b: 'h8', k: 'h5' }

export class Yard {
  private hulls = new WeakMap<RawVessel, Map<number, Hull>>()
  private m: Record<string, number> = {}
  private p: Placed = { model: 0, x: 0, y: 0, z: 0, heading: 0 }
  private draw: Record<string, number[]>

  constructor(
    private fleet: Fleet,
    private names: Names,
    private index: RiverIndex,
    head: FleetHead,
  ) {
    fleet.models.forEach((name, k) => (this.m[name] = k))
    this.draw = Object.fromEntries(Object.entries(head.draw).map(([k, rows]) => [k, rows.map((r) => fleet.paint(r))]))
  }

  private pick(kind: string, u: number): number {
    const rows = this.draw[kind]!
    return rows[Math.min(rows.length - 1, Math.floor(u * rows.length))]!
  }

  /** What a recorded vessel is made of at a river stage (tows shrink in very low water). */
  hull(boat: Pick<Boat, 'raw'>, k: number, stage: number): Hull {
    const { raw } = boat
    const level = stage < -3 ? 0 : stage > 25 ? 2 : 1
    let known = this.hulls.get(raw)
    if (!known) this.hulls.set(raw, (known = new Map()))
    let hull = known.get(level)
    if (hull) return hull
    const shape = this.index.models[raw.model]!
    const seed = seedOf(raw, k)
    const length = shape.length * raw.scale
    const tow = buildTow(raw, k, length, stage)
    const rows: Record<string, string> = {
      island: 'island',
      queen: raw.name?.startsWith('Memphis Queen') ? 'queen' : 'belle',
      viking: 'viking',
      dredge: 'plain',
      pontoon: 'plain',
      tender: 'plain',
      cruiser: hash01(seed, 3) < 0.5 ? 'craft' : 'craft2',
    }
    hull = {
      raw,
      seed,
      model: this.m[raw.model]!,
      length,
      width: shape.width * raw.scale,
      antenna: length / 2 - shape.antenna * raw.scale,
      paint: rows[raw.model] ? this.fleet.paint(rows[raw.model]!) : this.pick(raw.kind === 'harbour' ? 'tug' : 'line', hash01(seed, 3)),
      name: raw.name ?? '',
      tow,
      riders: raw.model === 'island',
      ahead: tow ? tow.reach : length / 2,
      astern: length / 2,
      half: Math.max(shape.width * raw.scale, tow?.width ?? 0) / 2,
    }
    known.set(level, hull)
    return hull
  }

  /** From the recorded antenna to the middle of the boat. */
  spot(hull: Hull, at: Fix, y: number): Spot {
    const sin = Math.sin(at.h)
    const cos = Math.cos(at.h)
    return { x: at.e - sin * hull.antenna, z: -(at.n - cos * hull.antenna), y, h: at.h, sin, cos }
  }

  /** `legible` says that the camera is close enough to read the name, `made` how many metres she has made through the water. */
  boat(hull: Hull, s: Spot, fade: number, lit: number, seconds: number, moving: number, legible: boolean, made: number): void {
    const p = this.p
    const small = hull.length < 12
    p.model = hull.model
    p.x = s.x
    p.y = s.y + (small ? 0.03 * Math.sin(seconds * 1.7 + hull.seed) : 0)
    p.z = s.z
    p.heading = s.h
    // The stern squats when the engines work; small boats rock.
    p.pitch = small ? 0.012 * Math.sin(seconds * 1.3 + hull.seed) + moving * 0.01 : Math.min(moving, 5) * 0.0011
    p.roll = small ? 0.02 * Math.sin(seconds * 1.1 + hull.seed * 0.7) : 0.0016 * Math.sin(seconds * 0.42 + (hull.seed % 7))
    p.scale = hull.raw.scale
    p.spin = 0
    p.paint = hull.paint
    p.name = legible && hull.name ? this.names.cell(hull.name.toUpperCase()) : -1
    p.seed = hash01(hull.seed, 1)
    p.water = 0
    p.fade = fade
    p.lit = lit
    this.fleet.add(p)
    const wheel = this.fleet.about(hull.model).marks.wheel
    // A quarter of a wheel's work goes into slip.
    if (wheel) this.wheel(s, hull.raw.scale, wheel, made / (0.75 * WHEEL * (wheel[3] ?? 1) * hull.raw.scale), fade)
  }

  /** People on the open deck, drawn just after their boat. */
  riders(hull: Hull, s: Spot, fade: number, lit: number): void {
    if (fade <= 0) return
    this.fixed('riders', s.x, s.y, s.z, s.h, { scale: hull.raw.scale, fade, lit })
  }

  /** The paddle wheel, turned by an angle. `at` is where its axle lies in the boat, and its size. */
  wheel(s: Spot, scale: number, at: number[], turn: number, fade: number): void {
    const p = this.p
    const ahead = at[1]! * scale
    p.model = this.m['wheel']!
    p.scale = (at[3] ?? 1) * scale
    p.x = s.x + s.sin * ahead
    p.z = s.z - s.cos * ahead
    p.y = s.y + at[2]! * scale
    p.pitch = p.roll = 0
    p.spin = -(turn % (Math.PI * 2))
    p.name = -1
    p.fade = fade
    this.fleet.add(p)
    p.spin = 0
  }

  /** The national flag, spread by the wind that is felt on board of a boat going east and north at this speed. */
  flag(model: number, s: Spot, scale: number, seed: number, ve: number, vn: number, seconds: number, fade: number, lit: number): void {
    const mark = this.fleet.about(model).marks.flag
    if (!mark) return
    const right = mark[0]! * scale
    const ahead = mark[1]! * scale
    const east = G.uWind.value.x - ve
    const south = G.uWind.value.y + vn
    const phase = seed % 97
    const up = mark[2]! * scale
    this.fleet.add({
      model: this.m['flag']!,
      x: s.x + s.sin * ahead + s.cos * right,
      y: s.y + up,
      z: s.z - s.cos * ahead + s.sin * right,
      heading: Math.atan2(east, -south) + 0.13 * Math.sin(seconds * 0.83 + phase) + 0.07 * Math.sin(seconds * 2.1 + phase * 1.7),
      pitch: Math.min(0.95, Math.atan(9 / (east * east + south * south + 0.1))),
      roll: 0,
      scale: mark[3]! * scale,
      // Ten rounds of the slower wave are seventeen of the faster one.
      spin: (seconds * 11 + phase) % (Math.PI * 20),
      paint: 0,
      name: -1,
      seed: 0.5,
      water: -up,
      fade,
      lit,
    })
  }

  /** All barges of a tow. `near` adds the wires at the crossings. */
  tow(hull: Hull, s: Spot, fade: number, lit: number, near: boolean): void {
    const { tow } = hull
    if (!tow) return
    for (const b of tow.barges) this.barge(b, s, fade, lit)
    if (near) this.wires(tow, s, fade)
  }

  private barge(b: Barge, s: Spot, fade: number, lit: number, row = -1): void {
    const p = this.p
    const x = s.x + s.sin * b.ahead + s.cos * b.right
    const z = s.z - s.cos * b.ahead + s.sin * b.right
    const back = b.rake === 'stern'
    const square = b.rake === 'none'
    p.x = x
    p.z = z
    p.y = s.y - b.draft
    p.heading = s.h + (back ? Math.PI : 0)
    p.pitch = b.pitch
    p.roll = b.roll
    p.scale = 1
    p.spin = 0
    p.seed = b.seed
    p.water = b.draft
    p.fade = fade
    p.lit = lit
    p.paint = row >= 0 ? row : this.pick(b.kind, b.paint)
    p.name = this.number(b.seed)
    p.model = this.m[b.kind === 'tank' ? 'tank' : b.kind === 'deck' ? 'deck' : square ? 'hopper_box' : 'hopper_rake']!
    this.fleet.add(p)
    p.name = -1
    const put = (model: string, paint = p.paint, up = 0) => {
      p.model = this.m[model]!
      const keep = [p.paint, p.y] as const
      p.paint = paint
      p.y += up
      this.fleet.add(p)
      ;[p.paint, p.y] = keep
    }
    if (b.cargo === 'covered') put(square ? 'lids_box' : 'lids_rake')
    else if (b.cargo === 'coal') {
      put('coal')
      put('stacked')
    } else if (b.cargo === 'stone' || b.cargo === 'sand') put(b.kind === 'deck' ? 'stone' : 'coal', this.fleet.paint(CARGO_ROW[b.cargo]!))
    else if (b.cargo === 'crane') put('crane')
  }

  private number(seed: number): number {
    const k = Math.floor(seed * 24)
    return this.names.cell(`${1000 + Math.floor(hash01(k, 71) * 8999)}${hash01(k, 72) < 0.4 ? 'B' : ''}`)
  }

  private wires(tow: Tow, s: Spot, fade: number): void {
    const kind = tow.barges[0]!.kind
    const [long, wide] = PITCH[kind]
    const start = tow.reach - tow.rows * long
    const p = this.p
    const at = (row: number, column: number) => tow.barges.find((b) => b.row === row && b.column === column)
    for (let row = 1; row < tow.rows; row++)
      for (let column = 1; column < tow.abreast; column++) {
        const four = [at(row, column), at(row - 1, column), at(row, column - 1), at(row - 1, column - 1)]
        if (four.some((b) => !b)) continue
        const draft = Math.min(...four.map((b) => b!.draft))
        if (Math.max(...four.map((b) => b!.draft)) - draft > 0.8) continue // wires do not lie flat between a load and an empty
        const ahead = start + row * long
        const right = (column - tow.abreast / 2) * wide
        p.model = this.m['lashing']!
        p.x = s.x + s.sin * ahead + s.cos * right
        p.z = s.z - s.cos * ahead + s.sin * right
        p.y = s.y - draft + DEPTH[kind]
        p.heading = s.h
        p.pitch = p.roll = 0
        p.water = draft - DEPTH[kind]
        p.paint = 0
        p.fade = fade
        this.fleet.add(p)
      }
  }

  /** A raft of moored barges measured in an aerial photograph; the letters give each deck its colour. */
  raft(k: number, level: number, lit: number, sway: number): { x: number; z: number; long: number; wide: number; h: number } {
    const [, e, n, heading, rows, abreast, kind, letters] = this.index.fleets[k]!
    const [long, wide] = PITCH[kind]
    const h = (heading * Math.PI) / 180 + sway * 0.004
    const s: Spot = { x: e + Math.cos(h) * sway * 0.25, z: -n + Math.sin(h) * sway * 0.25, y: level, h, sin: Math.sin(h), cos: Math.cos(h) }
    for (let i = 0; i < rows * abreast; i++) {
      const row = Math.floor(i / abreast)
      const column = i % abreast
      const c = letters[i] ?? 'w'
      const u = (salt: number) => hash01(900 + k, salt, i)
      const loaded = c === 'c' || c === 's' || (c !== 'o' && u(1) < 0.55)
      const cargo: Cargo =
        kind === 'tank' ? 'tank' : kind === 'deck' ? (c === 's' ? 'stone' : c === 'x' ? 'crane' : 'deck') : c === 'c' ? 'coal' : c === 's' ? 'sand' : c === 'o' ? 'open' : 'covered'
      const draft = loaded ? (kind === 'deck' ? 1.5 : 2.9) + u(2) * 0.2 : 0.58 + u(2) * 0.14
      this.barge(
        {
          kind,
          cargo,
          ahead: (row - (rows - 1) / 2) * long,
          right: (column - (abreast - 1) / 2) * wide + (u(3) - 0.5) * 0.5,
          rake: u(4) < 0.45 ? 'bow' : u(4) < 0.8 ? 'stern' : 'none',
          loaded,
          draft,
          roll: (u(5) - 0.5) * 0.01,
          pitch: 0,
          paint: u(6),
          seed: u(7),
          row,
          column,
        },
        s,
        1,
        lit,
        kind === 'hopper' && LETTERS[c] ? this.fleet.paint(LETTERS[c]) : kind === 'tank' ? this.fleet.paint(c === 'w' ? 't2' : u(6) < 0.5 ? 't0' : 't1') : -1,
      )
    }
    return { x: s.x, z: s.z, long: rows * long, wide: abreast * wide, h }
  }

  /** One of the things that never leave their place. */
  fixed(model: string, x: number, y: number, z: number, h: number, o: Partial<Placed> = {}): void {
    const p = this.p
    Object.assign(p, { model: this.m[model]!, x, y, z, heading: h, pitch: 0, roll: 0, scale: 1, spin: 0, paint: 0, name: -1, seed: 0.5, water: 0, fade: 1, lit: 0 }, o)
    this.fleet.add(p)
  }
}
export type { BargeKind }
