/** A vibraphone bar: aluminium cut so that its overtones fall two octaves and three octaves and a third up. */
import { Biquad, TAU, edges, gauss, midiHz, rng, type Clip } from './core'

/** `force` 0..1 is how hard the yarn mallet falls: harder is brighter as well as louder. */
export function vibes(midi: number, force: number, rate: number, seed: number): Clip {
  const r = rng(seed)
  const f = midiHz(midi)
  const ring = 9 * Math.pow(2, (60 - midi) / 20)
  const length = Math.min(7, ring * 0.9)
  const x = new Float32Array(Math.ceil(length * rate))
  // Partial, loudness and seconds to fall by 60 dB, from recordings of a real instrument played with soft mallets.
  const modes = [
    [1, 1, ring],
    [3.984, 0.03 + 0.09 * force * force, ring * 0.2],
    [9.93, 0.004 + 0.035 * force * force, ring * 0.05],
  ] as const
  for (const [ratio, gain, fall] of modes) {
    const hz = f * ratio
    if (hz > rate * 0.45) continue
    const w = (TAU * hz) / rate
    const k = Math.pow(10, -3 / (fall * rate))
    // The resonator tube under the bar takes a few cycles to speak.
    const speak = ratio === 1 ? 0.007 : 0.0012
    let g = gain
    const phase = r() * 0.6
    for (let i = 0; i < x.length; i++) {
      x[i]! += Math.sin(w * i + phase) * g * (1 - Math.exp(-i / (speak * rate)))
      g *= k
    }
  }
  const knock = Biquad.band(rate, 620, 0.8)
  const n = Math.round(0.03 * rate)
  for (let i = 0; i < n; i++) x[i]! += knock.step(gauss(r)) * 0.12 * force * Math.exp(-i / (0.004 * rate))
  const level = 0.5 * (0.3 + 0.7 * force)
  for (let i = 0; i < x.length; i++) x[i]! *= level
  return { rate, channels: [edges(x, rate, 0.0008, 0.6)] }
}
