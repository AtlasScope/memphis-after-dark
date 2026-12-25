/**
 * People on the ice of AutoZone Park at the holidays. Everybody keeps a lane and a pace, so that nobody runs into anybody,
 * and where somebody is follows from the scene's clock alone. The legs are shapes of their own that swing from the hip.
 */
import { hash01 } from '../core/random'
import { smoothstep } from '../core/math'
import type { MeshData } from '../workers/meshes.decode'
import { SolidInstances } from './Solid'
import type { Context, Frame } from './World'

export interface Rink {
  /** Middle of the ice: east, up, north. */
  at: [number, number, number]
  /** Direction of its long side, radians anticlockwise from east. */
  turn: number
  /** Length and width of the ice in metres, with round ends as far as skaters are concerned. */
  size: [number, number]
  count: number
  /** Metres within which they are drawn. */
  near: number
  /** First hour of the evening and the one it closes. */
  hours: [number, number]
  /** Metres from the ice to the hip. */
  hip: number
  /** Names of the shapes in the fine bundle: people without legs, and single legs with a skate, whose zero is the hip. */
  bodies: string[]
  legs: string[]
}

/** Metres from the boards and metres per second. Beginners stay where they can hold on. */
const LANES = [
  [0.9, 0.8],
  [2, 1.9],
  [3.1, 2.6],
  [4.3, 3.3],
  [5.6, 2.2],
] as const
const STRIDES = 0.55 // pairs of steps a second
const TAU = 2 * Math.PI

export interface Skater {
  /** Metres from the middle of the ice, along its long side and across it. */
  x: number
  y: number
  /** Radians anticlockwise from the long side. */
  heading: number
  /** Radians to the left, towards the middle of the bend. */
  lean: number
  /** How far a leg pushes off to the side and back: up to 1 for the right one, down to -1 for the left one. */
  push: number
}

export function skater(i: number, count: number, seconds: number, [long, wide]: readonly [number, number]): Skater {
  const lane = i % LANES.length
  const [off, pace] = LANES[lane]!
  const r = wide / 2 - off
  const side = long - wide
  const bend = Math.PI * r
  const round = 2 * (side + bend)
  const others = Math.ceil((count - lane) / LANES.length)
  const start = (Math.floor(i / LANES.length) + 0.6 * hash01(i, 7)) / others
  const s = (((start * round + pace * seconds) % round) + round) % round
  const half = s < side + bend ? 0 : 1 // the way back is the way there turned round
  const d = s - half * (side + bend)
  const a = Math.max(0, d - side) / r
  // Every stroke pushes to the other side.
  const step = TAU * (seconds * STRIDES + hash01(i, 11))
  const vigour = Math.min(1, pace / 2.4)
  const bow = r + 0.1 * vigour * Math.cos(step)
  const x = Math.min(d, side) - side / 2 + bow * Math.sin(a)
  const y = -bow * Math.cos(a)
  const veer = Math.atan((0.1 * vigour * TAU * STRIDES * Math.sin(step)) / pace)
  const into = Math.max(0, d - side)
  const curve = smoothstep(0, 1.5, into) * (1 - smoothstep(bend - 1.5, bend, into))
  const sign = half ? -1 : 1
  return { x: sign * x, y: sign * y, heading: a + half * Math.PI + veer, lean: (curve * pace * pace) / (9.81 * r) + 0.05 * vigour * Math.sin(step), push: (0.3 + 0.7 * vigour) * Math.sin(step) }
}

export class Skaters {
  private bodies: SolidInstances[]
  private legs: SolidInstances[]
  private seconds = 0

  constructor(
    data: ReadonlyMap<string, MeshData>,
    private rink: Rink,
    ctx: Context,
  ) {
    const make = (names: string[], each: number) => names.map((n) => new SolidInstances(data.get(n)!, each * rink.count, ctx, { shadow: false }))
    this.bodies = make(rink.bodies, 1)
    this.legs = make(rink.legs, 2)
    for (const s of [...this.bodies, ...this.legs]) ctx.engine.scene.add(s.mesh)
  }

  /** out: whether anybody is on the ice at this hour. */
  update(frame: Frame, detail: number, out: boolean): void {
    const { at, turn, size, count, near, hip } = this.rink
    const { bodies, legs } = this
    const p = frame.camera.position
    if (!out || Math.hypot(p.x - at[0], p.y - at[1], p.z + at[2]) > near * detail) {
      for (const s of [...bodies, ...legs]) s.mesh.visible = false
      return
    }
    // While the hours fly past they would only flicker: then they hold their places.
    if (frame.rate <= 8 || !this.seconds) this.seconds = frame.ms / 1000
    const c = Math.cos(turn)
    const s = Math.sin(turn)
    for (const q of [...bodies, ...legs]) q.begin()
    for (let i = 0; i < count; i++) {
      const k = skater(i, count, this.seconds, size)
      const x = at[0] + k.x * c - k.y * s
      const z = -(at[2] + k.x * s + k.y * c)
      const heading = Math.PI / 2 - turn - k.heading
      const scale = 0.88 + 0.17 * hash01(i, 3)
      const roll = -k.lean
      bodies[Math.floor(hash01(i, 5) * bodies.length)]!.add({ x, y: at[1], z, heading, roll, scale })
      const leg = legs[Math.floor(hash01(i, 9) * legs.length)]!
      for (const e of [1, -1]) {
        const push = Math.max(0, e * k.push)
        // The hips tilt with the body, about the point where the skates meet the ice.
        const out = (0.09 * e * Math.cos(roll) + hip * Math.sin(roll)) * scale
        const up = (hip * Math.cos(roll) - 0.09 * e * Math.sin(roll)) * scale
        leg.add({ x: x + out * Math.cos(heading), y: at[1] + up, z: z + out * Math.sin(heading), heading, roll: roll - 0.42 * e * push, pitch: 0.12 * Math.max(0, -e * k.push) - 0.5 * push, scale })
      }
    }
    for (const q of [...bodies, ...legs]) q.end()
  }
}
