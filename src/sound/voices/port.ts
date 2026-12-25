/**
 * The port and the mills south of the city: the refinery and its flares, the arc furnace, and what runs into the barges.
 * Where they stand is what the city has loaded, who works when is decided in src/city/port.ts: both are the same as in the
 * picture. How loud each is, is an estimate.
 */
import { smoothstep } from '../../core/math'
import type { Levers } from '../../city/levers'
import { dockAt, flameAt, furnaceAt, type Trade } from '../../city/port'
import type { SitesFile } from '../../world/industry/sites'
import type { Ears } from '../ears'
import type { Strip } from '../graph'
import type { LoopName } from '../recipes'
import { bearing, type Here } from '../listener'
import { airCutoff, heard } from '../loudness'
import type { Booth } from './booth'
import { Loop } from './loop'
import { farWet } from './mover'

/** Metres east, above the gauge zero and north, and the share of the city that goes dark before this place does. */
interface Spot {
  at: readonly [east: number, up: number, north: number]
  feeder: number
}
/** Every place that is heard. A dock keeps its number in the city's list, by which the city knows when it works. */
export interface Sources {
  refinery: Spot
  flares: readonly Spot[]
  furnace: Spot
  docks: readonly (Spot & { kind: Trade; seed: number })[]
}
/** The units in the middle of the refinery. */
const REFINERY = [-2170, 24, -6560] as const

export function sources({ flares, furnace, docks }: SitesFile): Sources {
  const { feeder, openings } = furnace
  const middle = (k: 0 | 1 | 2): number => openings.reduce((sum, o) => sum + o[k], 0) / openings.length
  return {
    // It hangs on the same line as its first flare.
    refinery: { at: REFINERY, feeder: flares[0]!.feeder },
    flares,
    // What is heard of the arc comes out of the openings through which it is seen.
    furnace: { feeder, at: [middle(0), middle(1), middle(2)] },
    // Cement is blown through a pipe and oil through a hose: nothing falls there.
    docks: docks.flatMap(({ kind, spout, lamps, feeder }, seed) => {
      const [east, up, north] = spout ?? lamps[0]!
      return kind === 'cement' || kind === 'liquid' ? [] : [{ kind, seed, feeder, at: [east, up, north] as const }]
    }),
  }
}

/** dB(A) at thirty metres: all units of the refinery as if they stood in one place, a flame of four metres, the arc at full power, a full spout. */
const UNITS = 88
const FLAME = 64
const ARC = 85
const POUR = 77
/** Half the width of a place, inside which nothing gets louder, metres. */
const WIDE = { refinery: 260, hall: 45, dock: 8, flare: 6 }
/** Beyond this nobody hears any of it, metres. */
const REACH = 7000

/** dB(A) at thirty metres; 0 where nothing works. */
export interface Din {
  refinery: number
  flares: number[]
  arc: number
  docks: number[]
}

export function portDin(ms: number, levers: Readonly<Levers>, { refinery, flares, furnace, docks }: Sources): Din {
  const lit = (s: Spot): boolean => s.feeder >= levers.outage
  const { arc } = furnaceAt(ms, lit(furnace))
  return {
    refinery: lit(refinery) ? UNITS : 0,
    // A flame twice as long is nine decibels louder.
    flares: flares.map((f, i) => FLAME + 30 * Math.log10(flameAt(i, ms, lit(f)) / 4)),
    // Slag foams up round the arc and swallows more of it than the picture shows.
    arc: arc > 0.02 ? ARC + 26 * Math.log10(arc) : 0,
    docks: docks.map((d) => {
      const { flow } = dockAt(d.kind, d.seed, ms, levers, lit(d))
      return flow > 0.02 ? POUR + 10 * Math.log10(flow) + (d.kind === 'stone' ? 3 : 0) : 0
    }),
  }
}

export class Port {
  private readonly loops: Record<'refinery' | 'flare' | 'arc' | 'pour', Loop>
  private file: SitesFile | null = null
  private there: Sources | null = null
  private din: Din | null = null
  private asked = -1e9

  constructor(
    booth: Booth,
    private readonly ears: Ears,
  ) {
    const { power, river } = booth.graph.field
    const loop = (name: LoopName, strip: Strip, twin = false): Loop => new Loop(booth, () => booth.bakery.get('loop', { name }), strip, { glide: 0.6, twin })
    this.loops = { refinery: loop('refinery', power), flare: loop('flare', power, true), arc: loop('arc', power), pour: loop('pour', river, true) }
  }

  update(h: Here, still: number): void {
    if (h.now - this.asked > 0.5) {
      this.asked = h.now
      this.ask(h)
    }
    const { din, there, loops } = this
    /** The loudest of several places plays the loop. */
    const place = (loop: Loop, spots: readonly Spot[], levels: readonly number[], wide: number): void => {
      let [loud, pan, away] = [0, 0, 0]
      spots.forEach((s, i) => {
        if (!levels[i]) return
        const p = bearing(h, s.at[0], s.at[1], -s.at[2])
        const d = Math.hypot(p.distance, wide)
        const level = levels[i]! - 20 * Math.log10(d / 30) - d / 260
        if (level > loud) [loud, pan, away] = [level, p.pan, d]
      })
      // What the hum of the city covers need not run.
      loop.set({ level: heard(loud) * smoothstep(24, 33, loud) * still, pan: pan * 0.85, cutoff: airCutoff(away), wet: farWet(away) }, h.now)
    }
    place(loops.refinery, there ? [there.refinery] : [], [din?.refinery ?? 0], WIDE.refinery)
    place(loops.flare, there?.flares ?? [], din?.flares ?? [], WIDE.flare)
    place(loops.arc, there ? [there.furnace] : [], [din?.arc ?? 0], WIDE.hall)
    place(loops.pour, there?.docks ?? [], din?.docks ?? [], WIDE.dock)
  }

  private ask(h: Here): void {
    const file = this.ears.sites()
    if (file !== this.file) [this.file, this.there] = [file, file && sources(file)]
    const { there } = this
    const near = (s: Spot): boolean => Math.hypot(h.east - s.at[0], h.north - s.at[2]) < REACH
    this.din = there && (near(there.furnace) || near(there.refinery)) ? portDin(h.ms, this.ears.world.ctx.city.levers, there) : null
  }
}
