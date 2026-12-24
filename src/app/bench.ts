/**
 * `?bench`: plays a fixed 60 second path through one evening and reports how the picture held up, on screen and in
 * the console as one line of JSON. The path and the time are the same everywhere, so results can be compared.
 */
import { clamp } from '../core/math'
import { fromLocal } from '../core/time'
import type { ViewSpec } from '../city/types'
import type { Engine } from '../render/Engine'
import type { DeviceHints } from './tier'
import { h } from '../ui/dom'

const SECONDS = 60

interface Key extends ViewSpec {
  at: number
}

/** On the water, over the bridge, along the skyline, down to the street, out over the river again. */
const PATH: readonly Key[] = [
  { at: 0, from: [-520, 330, 9], to: [60, 1010, 42], fov: 50 },
  { at: 10, from: [-300, 900, 95], to: [740, 1150, 50], fov: 50 },
  { at: 20, from: [180, 760, 130], to: [760, 100, 60], fov: 44 },
  { at: 30, from: [120, -250, 80], to: [820, -500, 24], fov: 46 },
  { at: 38, from: [440, -548, 27], to: [900, -628, 24], fov: 52 },
  { at: 46, from: [900, -820, 190], to: [640, -60, 60], fov: 46 },
  { at: 54, from: [-300, -900, 60], to: [-1300, -1800, 30], fov: 48 },
  { at: 60, from: [-900, -900, 14], to: [-1480, -1840, 40], fov: 50 },
]

const START = fromLocal(2026, 12, 24, 17, 12)
/** Scene seconds per real second: blue hour turns to night during the run. */
const RATE = 60

export const benchTime = (t: number): number => START + t * RATE * 1000

/** Camera on the path at `t` seconds, eased between keys. */
export function benchView(t: number): ViewSpec {
  let i = 1
  while (i < PATH.length - 1 && t > PATH[i]!.at) i++
  const a = PATH[i - 1]!
  const b = PATH[i]!
  const u = clamp((t - a.at) / (b.at - a.at))
  const k = u * u * (3 - 2 * u)
  const mix = (p: readonly [number, number, number], q: readonly [number, number, number]) =>
    [p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k, p[2] + (q[2] - p[2]) * k] as const
  return { from: mix(a.from, b.from), to: mix(a.to, b.to), fov: (a.fov ?? 46) + ((b.fov ?? 46) - (a.fov ?? 46)) * k }
}

export interface BenchResult {
  seconds: number
  frames: number
  fps: number
  /** Milliseconds between frames. */
  frame: { p50: number; p90: number; p95: number; p99: number; worst: number }
  /** Share of frames later than 20 ms and 40 ms. */
  late: { over20: number; over40: number }
  calls: { median: number; max: number }
  triangles: { median: number; max: number }
  memory: { geometries: number; textures: number; heapMB: number | null }
  picture: { width: number; height: number; scale: number; tier: string }
  device: { renderer: string; cores: number; memoryGB: number; pixelRatio: number; screen: string; agent: string }
}

const at = (sorted: number[], q: number) => sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * q))] ?? 0
const round = (n: number, d = 1) => Number(n.toFixed(d))

export class Bench {
  private times: number[] = []
  private calls: number[] = []
  private triangles: number[] = []
  private t = 0
  private node: HTMLElement
  done = false

  constructor(
    private engine: Engine,
    private hints: DeviceHints,
  ) {
    this.node = h('pre', { id: 'bench', tabindex: 0, 'aria-label': 'Measurement' }, 'Measuring, 60 seconds')
    document.body.append(this.node)
  }

  /** Seconds into the path. */
  get time(): number {
    return Math.min(this.t, SECONDS)
  }

  /** Called once per frame, after it was drawn. `dt` is the real time since the frame before, in seconds. */
  frame(dt: number): void {
    if (this.done) return
    this.t += dt
    this.times.push(dt * 1000)
    const { render } = this.engine.renderer.info
    this.calls.push(render.calls)
    this.triangles.push(render.triangles)
    if (this.t >= SECONDS) this.finish()
  }

  private finish(): void {
    this.done = true
    const r = this.result()
    const { frame: f } = r
    this.node.textContent = [
      `${r.fps} frames a second over ${r.seconds} s`,
      `Frame time  p50 ${f.p50}  p90 ${f.p90}  p95 ${f.p95}  p99 ${f.p99}  worst ${f.worst} ms`,
      `Late frames  over 20 ms ${r.late.over20} %   over 40 ms ${r.late.over40} %`,
      `Draw calls  median ${r.calls.median}  most ${r.calls.max}`,
      `Triangles  median ${r.triangles.median.toLocaleString('en-US')}  most ${r.triangles.max.toLocaleString('en-US')}`,
      `Memory  ${r.memory.geometries} geometries, ${r.memory.textures} textures${r.memory.heapMB === null ? '' : `, heap ${r.memory.heapMB} MB`}`,
      `Picture  ${r.picture.width} x ${r.picture.height}, ${r.picture.tier}, scale ${r.picture.scale}`,
      `Device  ${r.device.renderer}, ${r.device.cores} cores, screen ${r.device.screen} at ${r.device.pixelRatio}x`,
    ].join('\n')
    console.info(JSON.stringify(r))
  }

  result(): BenchResult {
    const times = this.times.slice(1).sort((a, b) => a - b)
    const calls = this.calls.toSorted((a, b) => a - b)
    const triangles = this.triangles.toSorted((a, b) => a - b)
    const { info } = this.engine.renderer
    const heap = (performance as Performance & { memory?: { usedJSHeapSize: number } }).memory?.usedJSHeapSize
    const late = (ms: number) => round((times.filter((t) => t > ms).length / Math.max(1, times.length)) * 100)
    const { x: width, y: height } = this.engine.drawingSize
    return {
      seconds: round(this.t),
      frames: times.length,
      fps: round(times.length / Math.max(0.001, this.t)),
      frame: { p50: round(at(times, 0.5)), p90: round(at(times, 0.9)), p95: round(at(times, 0.95)), p99: round(at(times, 0.99)), worst: round(times.at(-1) ?? 0) },
      late: { over20: late(20), over40: late(40) },
      calls: { median: at(calls, 0.5), max: calls.at(-1) ?? 0 },
      triangles: { median: at(triangles, 0.5), max: triangles.at(-1) ?? 0 },
      memory: { geometries: info.memory.geometries, textures: info.memory.textures, heapMB: heap ? Math.round(heap / 1048576) : null },
      picture: { width, height, scale: round(this.engine.resolutionScale, 2), tier: this.engine.quality.tier },
      device: {
        renderer: this.hints.renderer || 'unknown',
        cores: this.hints.cores,
        memoryGB: this.hints.memory,
        pixelRatio: window.devicePixelRatio,
        screen: `${screen.width} x ${screen.height}`,
        agent: navigator.userAgent,
      },
    }
  }
}
