/** The lanes of the night for the lens: the last forty minutes of airline and cargo flights as fading lines. */
import { PathField, type PathSpec } from '../../render/Paths'
import { LANDS, LEAVES, sample, type Night, type Sample } from './night'
import type { Vector2 } from 'three'

const STEP = 15
/** Lines are laid out again when this many seconds have passed. */
const SLOT = 600
const TRAIL = 420
const S: Sample = { x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0 }

/** Tracks that glow at some moment between two archive seconds. Private and medical flights are left out. */
export function lanes(n: Night, from: number, to: number): PathSpec[] {
  const out: PathSpec[] = []
  for (const f of n.flights) {
    if (!f.op || f.medical !== null || f.t0 > to || f.t1 < from) continue
    const a = Math.max(f.t0, from)
    const b = Math.min(f.t1, to)
    const points: number[] = []
    for (let t = a; t < b + STEP; t += STEP) {
      const u = Math.min(t, b)
      sample(n, f, u, S)
      points.push(S.x, S.z + 3, S.y, u)
    }
    out.push({ points, weight: (f.kind === LANDS || f.kind === LEAVES ? 0.55 : 0.2) + (f.op === 'FDX' ? 0.35 : 0) })
  }
  return out
}

export class Lanes {
  readonly field = new PathField({ channel: 'runway', color: '#A78BFA', width: 1.7, timed: true, span: TRAIL, steady: 0.05 })
  private laid = ''

  update(n: Night | null, t: number, visible: boolean, size: Vector2): void {
    if (n && visible) {
      const slot = Math.floor(t / SLOT)
      const key = `${n.date} ${slot}`
      if (key !== this.laid) {
        this.laid = key
        this.field.set(lanes(n, slot * SLOT - TRAIL * 6, (slot + 1) * SLOT))
      }
    }
    this.field.update(t, size)
  }
}
