/** Wind, rain and thunder. */
import { clamp, smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import { seasonOf } from '../../core/season'
import type { Strike, Weather as Sky } from '../../world/Weather'
import type { World } from '../../world/World'
import type { Here } from '../listener'
import { SPEED_OF_SOUND, heard } from '../loudness'
import type { Booth } from './booth'
import { Loop } from './loop'

/** Metres above which there is no rain, because it starts there. */
const CLOUD = 700
/** The longest thunder is still on its way, seconds. */
const LATE = 52

/** The sky counts from downtown, thunder from the listener: kilometres to a stroke, and -1..1 how far to the right it is. */
export function fromHere(s: Pick<Strike, 'azimuth' | 'distance'>, h: Pick<Here, 'x' | 'z' | 'rightX' | 'rightZ'>): { km: number; side: number } {
  const a = (s.azimuth * Math.PI) / 180
  const dx = Math.sin(a) * s.distance * 1000 - h.x
  const dz = -Math.cos(a) * s.distance * 1000 - h.z
  const metres = Math.max(300, Math.hypot(dx, dz))
  return { km: metres / 1000, side: (dx * h.rightX + dz * h.rightZ) / metres }
}

export class WeatherSounds {
  private readonly wind: Loop
  private readonly leaves: Loop
  private readonly rain: Loop
  private readonly water: Loop
  private readonly rolls = new Set<number>()
  private asked = -1

  constructor(
    private readonly booth: Booth,
    private readonly world: World,
  ) {
    const strip = booth.graph.field.nature
    const loop = (name: 'wind' | 'leaves' | 'rain' | 'rainOnWater', glide: number): Loop => new Loop(booth, () => booth.bakery.get('loop', { name }), strip, { twin: true, glide })
    this.wind = loop('wind', 0.5)
    this.leaves = loop('leaves', 0.6)
    this.rain = loop('rain', 0.8)
    this.water = loop('rainOnWater', 0.8)
  }

  update(h: Here, still: number): void {
    // Wind grows with height; between buildings it is broken up. Being carried quickly through the air is wind as well.
    const aloft = h.wind * (0.55 + 0.45 * clamp(Math.log10(1 + h.up / 8) / 1.6, 0, 1.5)) * (1 - 0.45 * h.canyon)
    const speed = Math.hypot(aloft, 0.16 * h.flight)
    const level = 21 + 27 * Math.log10(1 + speed / 1.6) - 9 * h.under
    this.wind.set({ level: heard(Math.min(level, 60)) * still, cutoff: 260 + 95 * speed, wet: 0.02 }, h.now)

    const leaf = 1 - seasonOf(h.ms).bare
    const trees = 27 + 25 * Math.log10(1 + h.wind / 2) - 14 * Math.log10(1 + h.up / 25)
    this.leaves.set({ level: heard(trees) * leaf * h.green * still, cutoff: 9000, wet: 0.05 }, h.now)

    const falling = h.rain * (1 - smoothstep(CLOUD * 0.7, CLOUD, h.y)) * still
    const over = 1 - smoothstep(-25, 15, h.shore.distance)
    const thick = 49 + 18 * h.rain - 7 * Math.log10(1 + h.up / 14)
    const roof = 1 - 0.85 * h.under
    const cutoff = 12000 / (1 + h.up / 90)
    this.rain.set({ level: falling > 0.01 ? heard(thick) * Math.sqrt((1 - over) * roof) * Math.min(1, falling * 3) : 0, cutoff, wet: 0.06 }, h.now)
    this.water.set({ level: falling > 0.01 ? heard(thick - 2) * Math.sqrt(over * roof) * Math.min(1, falling * 3) : 0, cutoff, wet: 0.05 }, h.now)

    if (h.lightning > 0.5 && h.events) this.thunder(h)
    else this.rolls.clear()
  }

  /** Light arrives at once; thunder takes three seconds for every kilometre, so the sky of the last minute is searched for strokes still on their way. */
  private thunder(h: Here): void {
    if (h.now - this.asked < 0.45) return
    this.asked = h.now
    const sky = this.world.get<Sky>('weather')
    if (!sky?.strikes) return
    for (let back = 0; back <= LATE; back += 3) {
      for (const s of sky.strikes(h.ms - back * 1000)) {
        const key = Math.round(s.ms)
        if (this.rolls.has(key)) continue
        const far = fromHere(s, h)
        const wait = (s.ms - h.ms) / 1000 + (far.km * 1000) / SPEED_OF_SOUND
        if (wait < -0.2) continue
        // Six shapes near and far are enough: the ear does not keep thunder. Only a bolt that comes down nearby cracks.
        const km = far.km < 6 && s.ground ? 4 : far.km < 11 ? 8 : 13
        const b = this.booth.bakery.get('thunder', { seed: Math.floor(hash01(key) * 2) + km, km }, 2)
        if (wait > 1 || !b) continue
        this.rolls.add(key)
        if (this.rolls.size > 40) this.rolls.delete(this.rolls.values().next().value!)
        this.roll(b, far, s.strength * (s.ground ? 1 : 0.7), h, h.now + Math.max(0, wait))
      }
    }
  }

  private roll(b: AudioBuffer, { km, side }: ReturnType<typeof fromHere>, strength: number, h: Here, at: number): void {
    const { booth } = this
    const level = heard(94 - 30 * Math.log10(km / 2) + 6 * Math.log2(strength + 0.3) - 5 * h.canyon)
    const { nature } = booth.graph.field
    const tone = booth.filter('lowpass', 3800 / (1 + km / 5), 0.6)
    const pan = booth.pan(side * 0.55, nature.dry)
    tone.connect(pan)
    tone.connect(booth.gain(0.25, nature.wet))
    booth.shot(b, at, level * 1.6, tone, { rate: 0.94 + 0.12 * hash01(Math.round(km * 100), 5), steady: true, own: true })
  }
}
