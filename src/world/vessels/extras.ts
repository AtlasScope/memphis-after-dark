/** What no transponder reports: people fishing, driftwood, the dredge's floating pipe, and the dredge herself at low water on days without a recording of her. */
import { clamp, smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import type { Traffic } from '../../sim/river'
import type { Fleet } from './Fleet'
import type { Names } from './names'
import type { Spot, Yard } from './Yard'

/** Metres along the channel line and side: slack water behind the point, off the harbour mouth, under the old bridges. */
const FISHING: readonly [along: number, side: 1 | -1][] = [
  [26150, 1],
  [24780, 1],
  [27700, -1],
  [30350, -1],
  [31900, 1],
]
/** The bar on which the dredge Hurley was recorded on 17 October 2023: metres along the channel, and toward Arkansas from it. */
const BAR = { along: 33725, off: -98 }
/** She hauls herself this far up the bar in about four hours, metres, then drops back to begin the next cut; a fifth of a day in all. */
const CUT = 330
const CYCLE = 17280
/** Stage at which the dredge comes out, feet. */
const DREDGING = -7
/** Length of one float with its pipe, metres. The recorded line reached 220 to 280 m from the stern. */
const FLOAT = 15.1
const FLOATS = 19

export interface Dredge {
  spot: Spot
  fade: number
}

export class Extras {
  constructor(
    private yard: Yard,
    private fleet: Fleet,
    private traffic: Traffic,
    private levelAt: (e: number, n: number) => number,
    private names: Names,
  ) {}

  /** Jon boats in daylight. `sun` is the share of daylight. */
  anglers(seconds: number, stage: number, sun: number): void {
    if (sun <= 0.02) return
    const { channel } = this.traffic
    FISHING.forEach(([s, side], k) => {
      const [e, n] = channel.at(s)
      const [be, bn] = this.traffic.bank(e, n, side, stage)
      const [ue, un] = channel.along(s)
      // Drifting on a trolling motor: a slow ramble of some metres, bow into the stream.
      const x = be - side * un * 34 + 9 * Math.sin(seconds / 210 + k * 2) * ue
      const y = bn + side * ue * 34 + 9 * Math.sin(seconds / 210 + k * 2) * un
      const h = Math.atan2(ue, un) + 0.35 * Math.sin(seconds / 95 + k)
      const p = { x, y: this.levelAt(x, y), z: -y, h }
      const spot: Spot = { ...p, sin: Math.sin(h), cos: Math.cos(h) }
      this.yard.fixed('jon', spot.x, spot.y + 0.02 * Math.sin(seconds * 1.6 + k), spot.z, h, {
        pitch: 0.012 * Math.sin(seconds * 1.2 + k),
        roll: 0.02 * Math.sin(seconds * 0.9 + k * 2),
        paint: this.fleet.paint(k % 2 ? 'craft' : 'craft2'),
        seed: hash01(k, 611),
        fade: smoothstep(0.02, 0.12, sun),
      })
    })
  }

  /**
   * Trees that a rising river has picked up: single trunks turning slowly in the stream, and rafts of them held against the
   * bank below Riverside Drive by the eddy there.
   */
  driftwood(seconds: number, stage: number, speed: number): void {
    const many = Math.round(150 * smoothstep(22, 42, stage))
    if (!many) return
    const { channel } = this.traffic
    const top = (channel.count - 2) * 100
    for (let k = 0; k < many; k++) {
      const u = (salt: number) => hash01(k, salt, 71)
      const s = top - ((u(1) * top + seconds * speed * (0.85 + 0.2 * u(2))) % top)
      const [lo, hi] = this.traffic.room(stage, s)
      // Drift keeps to the fast water, a little outside the middle.
      const d = lo + (hi - lo) * (0.5 + 0.34 * (u(3) - 0.5) + 0.16 * Math.sin(u(4) * 6.28 + s / 1700))
      const [e, n] = channel.at(s)
      const [ue, un] = channel.along(s)
      this.trunk(e + un * d, n - ue * d, u(5) * 6.28 + seconds / (500 + 900 * u(6)), seconds, k, 0.12)
    }
    for (let k = 0; k < many; k++) {
      const u = (salt: number) => hash01(k, salt, 73)
      const s = 26650 + 420 * Math.floor(u(1) * 3) + 34 * (u(2) + u(3) - 1) * 2
      const [e, n] = channel.at(s)
      const [be, bn] = this.traffic.bank(e, n, 1, stage)
      const [ue, un] = channel.along(s)
      const off = 4 + 13 * u(4) ** 1.6
      this.trunk(be - un * off, bn + ue * off, Math.atan2(ue, un) + (u(5) - 0.5) * 1.5, seconds, k + 500, 0.62)
    }
  }

  /** One log or raft of sticks. `rafts` is the share of rafts: out in the stream the current pulls them apart. */
  private trunk(x: number, y: number, heading: number, seconds: number, k: number, rafts: number): void {
    const size = 0.75 + 0.6 * hash01(k, 77)
    const kind = hash01(k, 78)
    this.yard.fixed(
      kind < rafts ? 'driftmat' : kind < rafts + (1 - rafts) * 0.4 ? 'drift' : 'driftlet',
      x,
      this.levelAt(x, y) - 0.05 * size + 0.02 * Math.sin(seconds * 0.9 + k),
      -y,
      heading,
      {
        scale: size,
        roll: 0.1 * Math.sin(seconds / 7 + k),
        pitch: 0.012 * Math.sin(seconds / 4 + k * 2),
        seed: hash01(k, 79),
      },
    )
  }

  /** How far the dredge is out working at a stage, 0..1. */
  digging(stage: number): number {
    return smoothstep(DREDGING + 1, DREDGING, stage)
  }

  /** The dredge at the recorded bar, working up and down it as she did then. */
  dredge(seconds: number, stage: number, lit: number): Dredge | null {
    const fade = this.digging(stage)
    if (fade <= 0) return null
    const { channel } = this.traffic
    const u = ((seconds + 5200) / CYCLE) % 1
    const s = BAR.along + CUT * (u < 0.86 ? u / 0.86 : 1 - smoothstep(0.86, 1, u))
    const [e, n] = channel.at(s)
    const [ue, un] = channel.along(s)
    const h = Math.atan2(ue, un)
    const swing = Math.sin((seconds / 9600) * Math.PI * 2)
    const at = (along: number, off: number, turn: number): Spot => {
      const [x, y] = [e + ue * along + un * off, n + un * along - ue * off]
      return { x, y: this.levelAt(x, y), z: -y, h: h + turn, sin: Math.sin(h + turn), cos: Math.cos(h + turn) }
    }
    const spot = at(0, BAR.off, 0)
    this.yard.fixed('dredge', spot.x, spot.y, spot.z, h, { paint: this.fleet.paint('plain'), name: this.names.cell('HURLEY'), seed: 0.37, fade, lit })
    this.pipe(spot, at(-300, BAR.off - 20 + 95 * swing, 0.35 * swing), seconds, lit, fade)
    return { spot, fade }
  }

  /** The floating pipe from the stern of the dredge to its far end: a chain that the current bends. */
  pipe(from: Spot, to: Spot, seconds: number, lit: number, fade: number): void {
    let [x, y] = [from.x - from.sin * 55, -from.z - from.cos * 55]
    const [dx, dy] = [to.x - x, -to.z - y]
    const chord = Math.hypot(dx, dy)
    const floats = clamp(Math.ceil(chord / FLOAT), FLOATS, 40)
    // An arc as long as the pipe over the way between its ends: half its angle is where sin(a) / a equals their ratio.
    const ratio = clamp(chord / (floats * FLOAT), 0.3, 0.9999)
    let half = Math.sqrt(6 * (1 - ratio))
    for (let k = 0; k < 4; k++) half -= ((Math.sin(half) / half - ratio) * half * half) / (half * Math.cos(half) - Math.sin(half))
    const course = Math.atan2(dx, dy)
    const side = Math.sin(from.h + Math.PI - course) >= 0 ? 1 : -1 // it leaves the stern with the current
    for (let k = 0; k < floats; k++) {
      const h = course + side * half * (1 - (2 * k + 1) / floats)
      const [sx, sy] = [Math.sin(h) * FLOAT, Math.cos(h) * FLOAT]
      this.yard.fixed('pontoon', x + sx / 2, from.y, -(y + sy / 2), h, { roll: 0.02 * Math.sin(seconds * 0.8 + k * 1.3), seed: hash01(k, 613), fade, lit })
      x += sx
      y += sy
    }
  }
}
