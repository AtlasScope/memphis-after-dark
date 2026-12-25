import { Scene, Vector3 } from 'three'
import type { WebGLRenderer, WebGLRenderTarget } from 'three'
import { describe, expect, it } from 'vitest'
import { G } from '../src/render/globals'
import { RADII, Shadows } from '../src/render/Shadows'

/** Runs the shadow maps over a number of frames and notes which of them were drawn in each. */
function run(frames: number, place: (frame: number) => Vector3, sun: (frame: number) => Vector3, still = false): number[][] {
  const shadows = new Shadows(16, false)
  const targets: WebGLRenderTarget[] = []
  let current = -1
  let drawn: number[] = []
  const renderer = {
    setRenderTarget(t: WebGLRenderTarget) {
      if (!targets.includes(t)) targets.push(t)
      current = targets.indexOf(t)
    },
    clear() {},
    render() {
      drawn.push(current)
    },
  } as unknown as WebGLRenderer
  G.uKeyColor.value.set(100, 100, 100)
  G.uCloudShadow.value = 1
  G.uExposure.value = 0.1
  const scene = new Scene()
  return Array.from({ length: frames }, (_, i) => {
    G.uKeyDir.value.copy(sun(i))
    drawn = []
    shadows.update(renderer, scene, place(i), 100, still)
    return drawn
  })
}

/** The most frames a map had to wait between two drawings. */
const longest = (frames: number[][], map: number): number => {
  const at = frames.flatMap((drawn, i) => (drawn.includes(map) ? [i] : []))
  return Math.max(...at.map((f, i) => f - (at[i - 1] ?? -1)), frames.length - at.at(-1)!)
}

const HERE = new Vector3(0, 20, 0)
const NOON = new Vector3(0.3, 0.8, -0.5).normalize()

describe('shadow maps', () => {
  it('draw one map a frame at most while nothing but the traffic moves, and forget none', () => {
    const frames = run(
      400,
      () => HERE,
      () => NOON,
    )
    // The first frame finds all of them empty.
    expect(Math.max(...frames.slice(1).map((f) => f.length))).toBe(1)
    expect(longest(frames, 0)).toBeLessThanOrEqual(3)
    expect(longest(frames, 1)).toBeLessThanOrEqual(10)
    expect(longest(frames, 2)).toBeLessThanOrEqual(64)
  })

  it('keep up with a camera in flight and a sun in a hurry', () => {
    const flight = (i: number) => new Vector3(i * 1.2, 20, -i * 0.8)
    const day = (i: number) => new Vector3(Math.cos(i * 0.002 + 0.4), Math.sin(i * 0.002 + 0.4), -0.3).normalize()
    const frames = run(400, flight, day)
    const twice = frames.slice(1).filter((f) => f.length > 1).length
    expect(twice / frames.length).toBeLessThan(0.25)
    expect(Math.max(...frames.slice(1).map((f) => f.length))).toBeLessThanOrEqual(2)
    expect(longest(frames, 0)).toBe(1)
    expect(longest(frames, 1)).toBeLessThanOrEqual(6)
    expect(longest(frames, 2)).toBeLessThanOrEqual(24)
  })

  it('are all drawn for a still', () => {
    for (const drawn of run(
      3,
      () => HERE,
      () => NOON,
      true,
    ))
      expect(drawn.toSorted()).toEqual(RADII.map((_, i) => i))
  })
})
