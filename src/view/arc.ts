/**
 * A journey between two views. The camera pulls back in proportion to the way ahead, crosses, and settles, so that the
 * ground passes at an even pace on the screen. After van Wijk and Nuij, "Smooth and efficient zooming and panning", 2003.
 */
import { clamp } from '../core/math'
import { swing } from './motion'
import { towards, wrap, type Vec } from './space'
import type { CameraPose } from './types'

/** A view and how far ahead its subject is, metres. */
export interface Sight {
  pose: CameraPose
  reach: number
  /** The clock has been set to another time: the same view of the thing, but in another place. */
  elsewhere?: boolean
}

/** How far to pull back: 1.4 is what people liked best on flat maps; less keeps the city close, as from a helicopter. */
const RHO = 1
/** How much steeper the camera looks at the widest point, radians. */
const DIVE = 0.55
/** The camera pulls back upwards at least at this angle, radians. */
const RISE = 0.15

/**
 * The line along which a camera pulls back from what it looks at. It leads up even when the view does: whoever looks at
 * the moon and sets out for Beale Street would otherwise be drawn down between the houses.
 */
const boom = (pitch: number): number => Math.min(pitch, -RISE)

/** The point a view is about. */
export function subject(s: Readonly<Sight>): Vec {
  const d = towards(s.pose.yaw, boom(s.pose.pitch))
  return [s.pose.east + d[0] * s.reach, s.pose.north + d[1] * s.reach, s.pose.up + d[2] * s.reach]
}

/** A bump that starts and ends without a kink. */
const hump = (s: number): number => 16 * s * s * (1 - s) * (1 - s)

export class Arc {
  /** A good duration, 2.5 to 7 seconds. */
  readonly seconds: number
  private from: Sight
  private start: Vec
  /** Way between the two subjects, and the end distance the journey was planned with. */
  private way: number
  private end: number
  private bend = 0
  private length: number
  private turn: number
  private raise = 0

  /** `below` tells how high ground and roofs stand under a point of the path. */
  constructor(from: Sight, to: Sight, below?: (p: CameraPose) => number) {
    this.from = { pose: { ...from.pose }, reach: Math.max(1, from.reach) }
    this.start = subject(this.from)
    const goal = subject(to)
    const a = this.from.reach
    const b = (this.end = Math.max(1, to.reach))
    this.way = Math.hypot(goal[0] - this.start[0], goal[1] - this.start[1], goal[2] - this.start[2])
    if (this.way < 0.02 * Math.min(a, b)) {
      this.way = 0
      this.length = Math.abs(Math.log(b / a)) / RHO
    } else {
      const k = RHO * RHO * this.way
      const r0 = -Math.asinh((b * b - a * a + k * k) / (2 * a * k))
      const r1 = -Math.asinh((b * b - a * a - k * k) / (2 * b * k))
      this.bend = r0
      this.length = (r1 - r0) / RHO
    }
    this.turn = wrap(to.pose.yaw - from.pose.yaw)
    this.seconds = clamp(Math.max(1.7 + 0.95 * this.length, Math.abs(this.turn) / 0.75), 2.5, 7)
    if (below) this.clear(to, below)
  }

  /** The view at a share of the time, 0..1. The end may have moved since the journey began. */
  at(x: number, to: Sight): CameraPose {
    const s = swing(x)
    const a = this.from.reach
    const reach = this.width(s) * (Math.max(1, to.reach) / this.end) ** s
    const p = this.from.pose
    const q = to.pose
    // Keeps to the way round it chose, even when the end swings past the opposite bearing.
    this.turn += wrap(q.yaw - p.yaw - this.turn)
    const yaw = p.yaw + this.turn * s
    const [first, last] = [boom(p.pitch), boom(q.pitch)]
    const level = first + (last - first) * s
    // Nothing at either end, close to 1 where the camera has pulled back far.
    const back = 1 - Math.min(1, (a ** (1 - s) * Math.max(1, to.reach) ** s) / reach)
    const slant = Math.max(Math.min(level, -1.5), level - DIVE * back * Math.max(0, Math.cos(level)))
    const goal = subject(to)
    const share = this.share(s)
    const d = towards(yaw, slant)
    return {
      east: this.start[0] + (goal[0] - this.start[0]) * share - d[0] * reach,
      north: this.start[1] + (goal[1] - this.start[1]) * share - d[1] * reach,
      up: this.start[2] + (goal[2] - this.start[2]) * share - d[2] * reach + this.raise * hump(s),
      yaw,
      pitch: slant + (p.pitch - first) * (1 - s) + (q.pitch - last) * s,
      fov: p.fov + (q.fov - p.fov) * s,
    }
  }

  private width(s: number): number {
    const a = this.from.reach
    if (!this.way) return a * (this.end / a) ** s
    return (a * Math.cosh(this.bend)) / Math.cosh(RHO * this.length * s + this.bend)
  }

  private share(s: number): number {
    if (!this.way) return s
    const { bend } = this
    return ((this.from.reach / (RHO * RHO)) * (Math.cosh(bend) * Math.tanh(RHO * this.length * s + bend) - Math.sinh(bend))) / this.way
  }

  /** Lifts the middle of the path over hills and roofs. The first and last moments keep to the plan. */
  private clear(to: Sight, below: (p: CameraPose) => number): void {
    let raise = 0
    for (let i = 5; i <= 50; i++) {
      const x = i / 55
      const shape = hump(swing(x))
      if (shape < 0.03) continue
      const p = this.at(x, to)
      raise = Math.max(raise, (below(p) + 20 * Math.min(1, shape * 2) - p.up) / shape)
    }
    this.raise = Math.min(raise, 900)
  }
}
