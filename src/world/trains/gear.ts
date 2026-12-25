/** Crossbucks, red lamps and arms where streets cross the rails. When they work follows from src/city/rail.ts alone. */
import type { Vector3 } from 'three'
import { arms, closing, CROSSINGS } from '../../city/rail'
import type { Mast, RailWays } from '../../city/railWays'
import { TINT, type LightField } from '../../render/Lights'
import { BLINK } from './lamps'
import { spot, type Pose } from './ride'
import { blank, type Stock } from './Stock'

/** Beyond this a mast is smaller than a pixel. */
const REACH = 3200
/** How far the arms stand up, radians. */
const UP = 1.48
/** Axle of the arm in the axes of the mast. */
const AXLE = [0, 1.12, -0.24] as const

interface Stand extends Mast {
  pose: Pose
  arm: number
}

export class Gear {
  private readonly stands: Stand[]
  private readonly copy = blank()
  private readonly mast: number
  private readonly machine: number
  private readonly at: [number, number, number] = [0, 0, 0]

  constructor(
    private stock: Stock,
    ways: RailWays,
  ) {
    this.mast = stock.model('mast')
    this.machine = stock.model('machine')
    const lengths = [4, 5, 6, 7, 8, 9, 10, 12]
    this.stands = ways.masts.map((m) => ({
      ...m,
      pose: { x: m.east, y: m.up, z: -m.north, heading: m.heading, pitch: 0 },
      arm: stock.model(`arm${lengths.find((l) => l >= m.reach - 0.4) ?? 12}`),
    }))
  }

  update(ms: number, eye: Vector3, lamps: LightField): void {
    const { stock, copy: c } = this
    for (const s of this.stands) {
      const away = Math.hypot(s.pose.x - eye.x, s.pose.y - eye.y, s.pose.z - eye.z)
      if (away > REACH) continue
      const shut = s.lamps && s.crossing >= 0 && closing(s.crossing, ms) !== null
      Object.assign(c, { model: this.mast, x: s.pose.x, y: s.pose.y, z: s.pose.z, heading: s.heading, roll: 0, paint: stock.paint('signal'), lit: shut ? 1 : 0 })
      stock.add(c)
      if (shut) for (const [, x, y, z, facing, turn] of stock.about(this.mast).lamps) this.red(lamps, s, x, y, z, facing, turn ?? 2, false)
      if (!s.arms) continue
      const lift = (1 - (s.crossing >= 0 ? arms(s.crossing, ms) : 0)) * UP
      if (away < 700) {
        c.model = this.machine
        stock.add(c)
      }
      spot(s.pose, ...AXLE, this.at)
      Object.assign(c, { model: s.arm, x: this.at[0], y: this.at[1], z: this.at[2], roll: lift })
      stock.add(c)
      if (!shut) continue
      const cr = Math.cos(lift)
      const sr = Math.sin(lift)
      for (const [, x, y, z, facing, turn] of stock.about(s.arm).lamps) this.red(lamps, s, x * cr + y * sr, AXLE[1] - x * sr + y * cr, AXLE[2] + z, facing, turn ?? 2, true)
    }
  }

  /** A red lamp: the pair on the mast and the two inner ones on the arm take turns, the one at the tip burns steadily. */
  private red(field: LightField, s: Stand, x: number, y: number, z: number, facing: number, turn: number, small: boolean): void {
    const [px, py, pz] = spot(s.pose, x, y, z, this.at)
    const f = -facing
    field.add({
      x: px,
      y: py,
      z: pz,
      size: small ? 0.05 : 0.14,
      color: TINT.red,
      candela: small ? 60 : 420,
      dir: [f * Math.sin(s.heading), 0, -f * Math.cos(s.heading)],
      cone: 0.92,
      spill: 0.04,
      ...(turn < 2 ? { period: BLINK, duty: 0.5, phase: 0.5 + turn / 2 } : {}),
    })
  }

  /** The mast nearest to a ray, for a caption. */
  nearest(origin: Vector3, dir: Vector3, slack: number): { stand: Mast; along: number } | null {
    let best: { stand: Mast; along: number } | null = null
    for (const s of this.stands) {
      if (s.crossing < 0) continue
      const x = s.pose.x - origin.x
      const y = s.pose.y + 2.6 - origin.y
      const z = s.pose.z - origin.z
      const along = x * dir.x + y * dir.y + z * dir.z
      if (along < 0 || along > 900 || (best && along > best.along)) continue
      const off2 = x * x + y * y + z * z - along * along
      const reach = 1.8 + along * slack
      if (off2 < reach * reach) best = { stand: s, along }
    }
    return best
  }
}

export const streetOf = (m: Mast): string => CROSSINGS[m.crossing]?.street ?? 'a street'
