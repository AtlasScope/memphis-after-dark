/** How far steam rises and where it ends. The shaders draw the same shape: src/render/shaders/plume.shape.glsl. */

/** Openings of one bank, blowing upwards. */
export interface Bank {
  /** Radius of one opening, metres. */
  radius: number
  /** Openings along and across the bank, and metres between their middles. */
  count: readonly [number, number]
  gap: readonly [number, number]
  /** Speed of the air at the opening, m/s, and its temperature. */
  speed: number
}

export interface Rise {
  /** Metres of rise per second to the power of two thirds that the warmth gives. */
  lift: number
  /** Cubic metres per second that the push of the jet gives: height³ = push · time + lift³ · time². */
  push: number
  /** Height above the openings at which the last droplet is gone, and where the first one forms. */
  end: number
  start: number
  /** Parts of outside air in the mixture at `end`, and the power of the height with which they grow. */
  mixed: number
  power: number
}

const G = 9.81

/**
 * Rise of the warm air of a bank in wind of `wind` m/s, and the heights between which it can be seen, from the parts of
 * outside air it holds when droplets form and vanish. After Briggs: a bent plume climbs with the third root of time while the
 * jet of the opening pushes it, then with the two-thirds power by its warmth. The warmth of all openings adds up, the jets do not.
 */
export function rise(bank: Bank, warm: number, celsius: number, wind: number, first: number, last: number): Rise {
  const u = Math.max(wind, 0.5)
  const n = bank.count[0] * bank.count[1]
  const area = n * Math.PI * bank.radius ** 2
  const buoyancy = (G * bank.speed * n * bank.radius ** 2 * Math.max(warm - celsius, 0)) / (273 + warm)
  const lift = 1.6 * Math.cbrt(buoyancy / u)
  const push = (3 * ((bank.speed * bank.radius) / (0.333 + u / bank.speed)) ** 2) / u
  const mixed = (h: number) => {
    const r = radiusAt(bank.radius, h)
    const l = (bank.count[0] - 1) * bank.gap[0] + 2 * r
    const w = (bank.count[1] - 1) * bank.gap[1] + 2 * r
    const cut = Math.min(n * Math.PI * r * r, 0.85 * l * w)
    const slow = (3 * h * h) / drive(lift, push, h) // seconds the wind needs for one more metre of height
    const up = 1 / (1 / bank.speed + slow)
    return (cut * Math.hypot(up, u * slow * up)) / (area * bank.speed) - 1
  }
  let end = 0
  let start = 0
  for (let h = 1; h < 420; h += h < 40 ? 1 : 4) {
    const m = mixed(h)
    // Air that leaves a tower can hold no more water: it shows from the rim on
    if (first > 0.02 && m < first) start = h
    // Clumps outlast the average
    if (m > last * 1.7) break
    end = h
  }
  const all = Math.max(mixed(end), 0.05)
  const power = Math.min(3, Math.max(0.7, Math.log2(all / Math.max(mixed(end / 2), 0.02))))
  return { lift, push, end, start, mixed: all, power }
}

const drive = (lift: number, push: number, h: number) => Math.sqrt(push ** 2 + 4 * (lift * h) ** 3)

/** Radius of the plume of one opening at a height. */
export const radiusAt = (radius: number, h: number): number => radius * (0.92 + 0.08 * Math.min(h / radius, 1)) + 0.4 * Math.max(h - 0.6 * radius, 0)

/** Seconds the wind has carried air that is now at height `h`. */
export function ageAt(r: Pick<Rise, 'lift' | 'push'>, h: number): number {
  h = Math.max(h, 0)
  return (2 * h ** 3) / (r.push + drive(r.lift, r.push, h))
}
