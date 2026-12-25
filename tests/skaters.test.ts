import { expect, test } from 'vitest'
import { skater } from '../src/world/Skaters'

const ICE = [48.8, 18.3] as const
const COUNT = 46
const NOW = 1.7e9

test('skaters stay inside the boards and out of each other', () => {
  let edge = Infinity
  let gap = Infinity
  for (let t = NOW; t < NOW + 300; t += 4.7) {
    const all = Array.from({ length: COUNT }, (_, i) => skater(i, COUNT, t, ICE))
    all.forEach((a, i) => {
      edge = Math.min(edge, ICE[1] / 2 - Math.hypot(Math.max(0, Math.abs(a.x) - (ICE[0] - ICE[1]) / 2), a.y))
      for (let j = 0; j < i; j++) gap = Math.min(gap, Math.hypot(a.x - all[j]!.x, a.y - all[j]!.y))
    })
  }
  expect(edge).toBeGreaterThan(0.6)
  expect(gap).toBeGreaterThan(0.8)
})

test('skaters glide without jumps and look where they go', () => {
  let jump = 0
  let tip = 0
  let astray = 0
  let push = 0
  for (let i = 0; i < COUNT; i += 3)
    for (let t = NOW; t < NOW + 130; t += 0.1) {
      const a = skater(i, COUNT, t, ICE)
      const b = skater(i, COUNT, t + 0.1, ICE)
      jump = Math.max(jump, Math.hypot(b.x - a.x, b.y - a.y))
      tip = Math.max(tip, Math.abs(b.lean - a.lean))
      push = Math.max(push, Math.abs(b.push - a.push))
      astray = Math.max(astray, Math.abs(Math.sin((Math.atan2(b.y - a.y, b.x - a.x) - a.heading) / 2)))
    }
  expect(jump).toBeLessThan(0.45)
  expect(tip).toBeLessThan(0.12)
  expect(push).toBeLessThan(0.4)
  expect(astray).toBeLessThan(0.12)
})
