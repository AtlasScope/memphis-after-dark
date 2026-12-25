/**
 * How a vehicle gets from one node of its course to the next (src/workers/traffic.wide.ts). It sets off and stops with the
 * usual push where it stood or will stand still, and drives evenly in between. traffic.wide.glsl has the same in GLSL.
 */

/** Metres a second squared when setting off and when stopping. */
export const PULL = 1.7
export const HOLD = 2.0
/** Node of a course: times in eighths of a second from this long before the window, places in half metres, and a bit for rest. */
export const NODE = { before: 200, ticks: 8, metre: 2 } as const

/** Metres driven `t` seconds after a node, when the next one is `far` metres and `time` seconds away. */
export function glide(t: number, time: number, far: number, fromRest: boolean, toRest: boolean): number {
  if (time <= 0) return far
  const k = (fromRest ? 0.5 / PULL : 0) + (toRest ? 0.5 / HOLD : 0)
  if (k === 0) return (far * t) / time
  const root = time * time - 4 * k * far
  if (root < 0) {
    // Not enough time to do it gently
    const x = t / time
    if (fromRest && toRest) return far * x * x * (3 - 2 * x)
    return fromRest ? far * x * x : far * x * (2 - x)
  }
  const v = (time - Math.sqrt(root)) / (2 * k)
  const up = fromRest ? v / PULL : 0
  if (t < up) return 0.5 * PULL * t * t
  const left = time - t
  if (toRest && left < v / HOLD) return far - 0.5 * HOLD * left * left
  return 0.5 * v * up + v * (t - up)
}

export const nodeTime = (n: number): number => (n & 8191) / NODE.ticks - NODE.before
export const nodePlace = (n: number): number => ((n >>> 13) & 131071) / NODE.metre
export const nodeRest = (n: number): boolean => ((n >>> 30) & 1) === 1
