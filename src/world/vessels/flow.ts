/** The river seen through the lens: threads of current running at their true speed, and the last forty minutes of every boat. */
import { Vector2, type Scene, type WebGLRenderer } from 'three'
import { clamp, lerp } from '../../core/math'
import { LENS } from '../../render/globals'
import { PathField, type PathSpec } from '../../render/Paths'
import { fix, type Traffic } from '../../sim/river'
import type { Afloat } from './Yard'

const COLOR = '#6FB7C9'
/** Seconds that a trail reaches back, between its points, and that it is laid ahead of the boat at least. */
const TRAIL = 2400
const STEP = 20
const AHEAD = 80

export class Flow {
  private current = new PathField({ channel: 'river', color: COLOR, width: 1.3, span: 620, speed: 1, steady: 0.2, even: true })
  /** Bright behind the boat and gone at the far end, so that a trail shows which way she runs. */
  private trails = new PathField({ channel: 'river', color: COLOR, width: 3, timed: true, span: TRAIL / 2.7, steady: 0, even: true })
  private size = new Vector2()
  private drawnStage = NaN
  private drawnAt = NaN
  private drawnFor = ''
  private ahead = AHEAD

  constructor(
    private traffic: Traffic,
    private levelAt: (e: number, n: number) => number,
    scene: Scene,
  ) {
    this.current.addTo(scene)
    this.trails.addTo(scene)
  }

  /** Threads between the banks, where the water is at least three metres deep. */
  private threads(stage: number): void {
    const { channel } = this.traffic
    const paths: PathSpec[] = []
    const top = (channel.count - 2) * 100
    // Inside the narrowest of the next few hundred metres, then smoothed: water does not turn corners at the head of every bar.
    const room = Array.from({ length: top / 100 + 1 }, (_, i) => this.traffic.room(stage, i * 100))
    const around = (i: number, reach: number) => room.slice(Math.max(0, i - reach), i + reach + 1)
    const tight = room.map((_, i) => [Math.max(...around(i, 4).map((r) => r[0])), Math.min(...around(i, 4).map((r) => r[1]))] as const)
    const eased = tight.map((_, i) => {
      let [lo, hi, sum] = [0, 0, 0]
      for (let k = -12; k <= 12; k++) {
        const r = tight[clamp(i + k, 0, tight.length - 1)]!
        const w = Math.exp(-((k / 6) ** 2))
        lo += r[0] * w
        hi += r[1] * w
        sum += w
      }
      return [lo / sum, hi / sum] as const
    })
    for (const share of [0.08, 0.22, 0.36, 0.5, 0.64, 0.78, 0.92]) {
      const points: number[] = []
      for (let i = eased.length - 1; i > 0; i--) {
        const s = i * 100
        const d = lerp(eased[i]![0], eased[i]![1], share)
        const [e, n] = channel.at(s)
        const [ue, un] = channel.along(s)
        const [x, y] = [e + un * d, n - ue * d]
        points.push(x, this.levelAt(x, y) + 1.2, y, top - s)
      }
      paths.push({ points, weight: share === 0.5 ? 0.5 : 0.32 })
    }
    this.current.set(paths)
  }

  /** `rate`: scene seconds in a second. */
  update(ms: number, rate: number, afloat: readonly Afloat[], stage: number, speed: number, renderer: WebGLRenderer): void {
    if (LENS.river.value <= 0) {
      this.current.mesh.visible = this.trails.mesh.visible = false
      return
    }
    renderer.getDrawingBufferSize(this.size)
    if (!(Math.abs(stage - this.drawnStage) < 1.5)) {
      this.drawnStage = stage
      this.threads(stage)
    }
    const moving = afloat.filter((a) => !a.boat.track.stays)
    const key = moving
      .map((a) => a.boat.id)
      .sort()
      .join()
    if (!(Math.abs(ms - this.drawnAt) / 1000 < this.ahead) || key !== this.drawnFor) {
      this.drawnAt = ms
      this.drawnFor = key
      // Only what is behind the boat is drawn. In fast time more is laid out ahead, so that a trail lasts about a second.
      this.ahead = clamp(Math.abs(rate), AHEAD, 900)
      const at = fix()
      this.trails.set(
        moving.map(({ boat, hull }) => {
          const points: number[] = []
          for (let ago = TRAIL; ago > -this.ahead - STEP; ago -= STEP) {
            this.traffic.place(boat, ago, stage, at, hull.seed)
            points.push(at.e, this.levelAt(at.e, at.n) + 3, at.n, -ago)
          }
          return { points, weight: 0.35 + Math.min(1, (hull.tow?.barges.length ?? 0) / 30) * 0.65 }
        }),
      )
    }
    this.trails.update((ms - this.drawnAt) / 1000, this.size)
    // Counted from noon in Memphis, when the recordings change too: the clock may start again there without being noticed.
    this.current.update(((((ms / 1000 + 21600) % 86400) + 86400) % 86400) * speed, this.size)
  }
}
