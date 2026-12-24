export const clamp = (x: number, a = 0, b = 1) => (x < a ? a : x > b ? b : x)
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t
export const saturate = (x: number) => clamp(x)
export function smoothstep(a: number, b: number, x: number): number {
  const t = clamp((x - a) / (b - a))
  return t * t * (3 - 2 * t)
}
export const remap = (x: number, a: number, b: number, c: number, d: number) => c + ((x - a) / (b - a)) * (d - c)
/** Piecewise-linear lookup in [x, y] pairs sorted by x. */
export function curve(points: readonly (readonly [number, number])[], x: number): number {
  const first = points[0]!
  if (x <= first[0]) return first[1]
  for (let i = 1; i < points.length; i++) {
    const p = points[i]!
    if (x <= p[0]) {
      const q = points[i - 1]!
      return lerp(q[1], p[1], (x - q[0]) / (p[0] - q[0]))
    }
  }
  return points[points.length - 1]![1]
}
/** Frame-rate independent exponential approach. */
export const damp = (a: number, b: number, lambda: number, dt: number) => lerp(a, b, 1 - Math.exp(-lambda * dt))
