/** TEMPORARY: rows of people for looking at them. */
import { Cast, dress, type Errand, type Thing } from './people.cast'
import type { PeopleData } from './people.decode'
import { ACT, ACTS, blankWindow, POINT, POINTS, WINDOW, type PeopleWindow } from './people.window'

export function parade(index: number, d: Pick<PeopleData, 'pieces' | 'far' | 'clips'>): PeopleWindow {
  const w = blankWindow(index, 512)
  const cast = new Cast(d)
  const clip = (n: string): number => d.clips.findIndex((c) => c.name === n)
  const add = (seed: number, e: number, n: number, up: number, heading: number, low: string, high: string, errand: Errand, felt: number, speed = 0, things: Thing[] = [], lift = 0, kind?: 'man' | 'woman' | 'child' | 'old'): void => {
    const i = w.n++
    dress(w, i, cast.person(seed, errand, { felt, wet: false, dark: true, sun: 0 }, things, kind), (i % 16) / 16, seed)
    w.span[i * 2] = -1e6
    w.span[i * 2 + 1] = 1e6
    for (let k = 0; k < ACTS; k++) {
      const a = (i * ACTS + k) * ACT
      w.acts[a] = k ? 1e9 : -1e6
      w.acts[a + 1] = clip(low)
      w.acts[a + 2] = clip(high)
      w.acts[a + 3] = lift
      w.acts[a + 4] = (seed * 7.31) % 80
    }
    for (let k = 0; k < POINTS; k++) {
      const p = (i * POINTS + k) * POINT
      const s = (index * WINDOW + k - 1) * speed
      const m = speed ? ((s + seed * 3.7) % 30) - 15 : 0
      w.points[p] = e + Math.sin(heading) * m
      w.points[p + 1] = up || 19.69 - (w.points[p]! - 640) * 0.0312
      w.points[p + 2] = -(n + Math.cos(heading) * m)
      w.points[p + 3] = s
      w.points[p + 4] = heading
    }
  }
  // Along Beale Street
  const [e0, n0, up] = [640, -571, 0]
  const lows = ['stand', 'stand easy', 'stand wide']
  const highs = ['hang', 'look', 'pockets', 'crossed', 'talk', 'laugh', 'phone', 'call', 'drink', 'photo', 'point']
  for (let k = 0; k < 40; k++) {
    const r = Math.floor(k / 10)
    const c = k % 10
    const e = e0 + c * 1.3 + r * 0.55
    const n = n0 - (c * 1.3 + r * 0.55) * 0.315 - r * 1.6
    add(k + 100, e, n, up, -0.3 + Math.sin(k) * 0.3, lows[k % 3]!, highs[k % 11]!, r === 3 ? 'night' : 'walk', r === 0 ? 28 : r === 1 ? 16 : r === 2 ? 3 : 18, 0, highs[k % 11] === 'phone' ? ['phone'] : highs[k % 11] === 'drink' ? ['cup'] : highs[k % 11] === 'photo' ? ['camera'] : k % 7 === 3 ? ['backpack'] : [])
  }
  // Props and poses in a row of their own
  const poses: [string, string, Thing[], number, ('man' | 'woman' | 'child' | 'old')?][] = [
    ['stand', 'umbrella', ['umbrella'], 0],
    ['walk with cane', 'walk with cane', ['cane'], 0, 'old'],
    ['wheel', 'wheel', ['wheelchair'], 0],
    ['stand', 'push', ['stroller'], 0, 'woman'],
    ['ride', 'ride', ['bicycle'], 0],
    ['stand', 'guitar', ['guitar'], 0, 'man'],
    ['bounce', 'horn', ['saxophone'], 0, 'man'],
    ['fish', 'fish', ['rod'], 0, 'man'],
    ['sit', 'lap', [], 0, 'woman'],
    ['sit crossed', 'talk', [], 0, 'woman'],
    ['sit low', 'phone', ['phone'], 0],
    ['stand easy', 'cold', [], 0],
    ['stand', 'greet', ['bag'], 0, 'woman'],
    ['stand', 'lead', [], 0],
    ['stand', 'strap', ['bag'], 0, 'woman'],
    ['bounce', 'clap', [], 0],
    ['lean', 'lean', [], 0],
    ['crouch', 'photo', ['camera'], 0],
    ['stand', 'point', [], 0, 'child'],
    ['two-step', 'groove', [], 0, 'child'],
  ]
  poses.forEach(([low, high, things, lift, kind], k) => add(k + 500, 655 + k * 1.45, -572 - k * 0.45, up, -0.2, low, high, 'walk', 14, 0, things, lift, kind))
  for (let k = 0; k < 3; k++) {
    const i = w.n
    add(k + 900, 676 + k * 1.1, -577.5, up, -1.2 + k, 'stand', 'hang', 'walk', 14)
    dress(w, i, cast.hound(k + 40), 0, k)
    for (let q = 0; q < ACTS; q++) {
      w.acts[(i * ACTS + q) * ACT + 1] = clip(['dog stand', 'dog sit', 'dog walk'][k]!)
      w.acts[(i * ACTS + q) * ACT + 2] = clip(['dog stand', 'dog sit', 'dog walk'][k]!)
    }
  }
  for (let k = 0; k < 24; k++) add(k + 300, 655 + k * 1.1, -585.5 - k * 0.35 + (k % 4) * 0.8, up, 1.87 + (k % 2) * Math.PI, 'walk', 'walk', 'walk', 12, 1.3)
  return w
}
