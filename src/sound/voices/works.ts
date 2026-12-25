/**
 * The computer halls south of the city, and the gas turbines beside them. How many turbines run at a moment comes from the
 * city's power model. How loud one of them is, is an estimate from the ratings of such machines, not a measurement made here.
 */
import { clamp } from '../../core/math'
import type { City } from '../../city/City'
import { colossus1, colossus2, type SitePower } from '../../city/power'
import { bearing, type Here } from '../listener'
import { airCutoff, heard } from '../loudness'
import type { Booth } from './booth'
import { Loop } from './loop'
import type { Point } from '../places'

interface Site {
  power: typeof colossus1
  /** Middle of the turbine yard and of the coolers, from the published site plan, and their height above the gauge zero. */
  yard: Point
  coolers: Point
  up: number
}

const SITES: readonly Site[] = [
  { power: colossus1, yard: [-8790, -9740], coolers: [-8800, -9500], up: 11 },
  { power: colossus2, yard: [1920, -18110], coolers: [2200, -16430], up: 35 },
]
/** One turbine in its housing, and the fans for a hundred megawatts, dB(A) at thirty metres. */
const TURBINE = 74
const COOLING = 70

/** What a site gives off at thirty metres, dB(A). Twice as many machines are three decibels more; none are silent. */
export function din(p: Pick<SitePower, 'turbinesRunning' | 'demand'> | null): { turbines: number; fans: number } {
  return {
    turbines: p && p.turbinesRunning > 0 ? TURBINE + 10 * Math.log10(p.turbinesRunning) : 0,
    fans: p && p.demand > 1 ? COOLING + 10 * Math.log10(p.demand / 100) : 0,
  }
}

/** Beyond this nobody hears them, metres. */
const REACH = 6500
/** Half the width of a yard: inside it nothing gets louder. */
const YARD = 110

export class Works {
  private readonly turbines: Loop
  private readonly fans: Loop
  private asked = -1e9
  private site: Site | null = null
  private power: SitePower | null = null

  constructor(
    booth: Booth,
    private readonly city: City,
  ) {
    const strip = booth.graph.field.power
    this.turbines = new Loop(booth, () => booth.bakery.get('loop', { name: 'turbines' }), strip, { glide: 0.6 })
    this.fans = new Loop(booth, () => booth.bakery.get('loop', { name: 'fans' }), strip, { glide: 0.6 })
  }

  update(h: Here, still: number): void {
    const away = (p: Point): number => Math.hypot(h.east - p[0], h.north - p[1])
    const near = SITES.find((s) => Math.min(away(s.yard), away(s.coolers)) < REACH) ?? null
    // Turbines take minutes to start and stop.
    if (near !== this.site || (near && h.now - this.asked > 2)) {
      this.site = near
      this.asked = h.now
      this.power = near && near.power(h.ms, this.city.levers)
    }
    const { site, power } = this
    const place = (loop: Loop, at: Point | undefined, level: number): void => {
      if (!site || !at || level <= 0) return loop.set({ level: 0 }, h.now)
      const p = bearing(h, at[0], site.up, -at[1])
      const d = Math.hypot(p.distance, YARD)
      const loud = level - 20 * Math.log10(d / 30) - d / 260
      loop.set({ level: heard(loud) * still, pan: p.pan * 0.8, cutoff: airCutoff(d), wet: 0.08 + 0.2 * clamp(d / 3000) }, h.now)
    }
    const { turbines, fans } = din(power)
    place(this.turbines, site?.yard, turbines)
    place(this.fans, site?.coolers, fans)
  }
}
