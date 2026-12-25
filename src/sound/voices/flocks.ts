/**
 * Who calls in the air. The flocks are those of src/city/nature.ts, the very ones that are drawn: what is seen going over
 * is heard, and at night, or high up, it is heard without being seen.
 */
import { alongWay, flocksAt, gullsBehind, type Flock, type Species } from '../../city/nature'
import { clamp, smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import type { Ground } from '../../world/ground'
import type { Followable, World } from '../../world/World'
import { kindOf, type Ears } from '../ears'
import { bearing, type Here } from '../listener'
import { airCutoff, fall, heard } from '../loudness'
import type { LoopName } from '../recipes'
import type { Bird } from '../synth/creatures'
import type { Booth } from './booth'
import { Loop } from './loop'
import { farWet, trace } from './mover'
import { Slots } from './slots'
import { astern } from './tow'

/** Lines that talk all the way: the loop, dB(A) at thirty metres, and how many birds it takes to be so loud. A few decibels above nature, as attention lifts a voice out of the hum. */
const LINES: Partial<Record<Species, readonly [loop: LoopName, level: number, birds: number]>> = {
  snowGoose: ['snowGeese', 75, 60],
  canadaGoose: ['honkers', 72, 11],
  crane: ['cranes', 80, 24],
}
/** Those that call one by one: the song, dB(A) at thirty metres, and seconds between two calls of the same bird. */
const SINGLE: Partial<Record<Species, readonly [song: Bird, level: number, every: number]>> = {
  gull: ['gull', 62, 34],
  crow: ['crow', 65, 16],
  nighthawk: ['nighthawk', 57, 9],
  swift: ['swift', 53, 16],
}
/** Decibels that the air takes from such a voice on every metre, besides what distance does. */
const AIR = 1 / 210
const FAINT = 24
/** Seconds between looks at the sky, and those a line takes to come and go. */
const LOOK = 1.1
const FADE = 2.5
/** Milliseconds of scene time in which at most one of a kind calls. */
const TURN = 700

interface Few {
  species: Species
  count: number
  x: number
  y: number
  z: number
  wide: number
  high: number
}

/** The level at the ear of a line that flies `d` metres away. */
function loud(species: Species, count: number, d: number): number {
  const [, level, birds] = LINES[species]!
  return fall(level + clamp(10 * Math.log10(count / birds), -5, 5), d) - d * AIR
}

/** The lines that can be heard from a place, the loudest first. `under` gives the height of whatever lies below: they keep their distance from the ground. */
export function talking(flocks: readonly Flock[], ms: number, at: Pick<Here, 'x' | 'y' | 'z'>, under: (e: number, n: number) => number): { flock: Flock; base: number; level: number }[] {
  const out: { flock: Flock; base: number; level: number }[] = []
  for (const flock of flocks) {
    if (!LINES[flock.species]) continue
    const p = alongWay(flock.way, ms)
    const base = under(flock.way.e, flock.way.n)
    const level = loud(flock.species, flock.count, Math.hypot(p.e - at.x, p.up + base - at.y, -p.n - at.z))
    if (level > FAINT) out.push({ flock, base, level })
  }
  return out.sort((a, b) => b.level - a.level)
}

/** One line of geese or cranes on its way over. */
class Line {
  private readonly loop: Loop
  private readonly what: Followable
  share = 0
  wanted = true

  constructor(
    private readonly booth: Booth,
    private readonly flock: Flock,
    base: number,
  ) {
    const { way, from, until, id, basis } = flock
    const [name] = LINES[flock.species]!
    this.loop = new Loop(booth, () => booth.bakery.get('loop', { name }, 2), booth.graph.field.nature, { twin: true, glide: 0.2 })
    this.what = {
      id,
      channel: 'river',
      title: flock.species,
      detail: '',
      basis,
      length: 0,
      pose: (ms) => {
        if (ms < from || ms >= until) return null
        const p = alongWay(way, ms)
        return { x: p.e, y: p.up + base, z: -p.n, heading: p.heading, speed: way.speed }
      },
    }
  }

  update(h: Here): void {
    const p = trace(this.what, h)
    const d = p?.distance ?? 1e4
    const level = p ? heard(loud(this.flock.species, this.flock.count, d) - 4 * h.canyon) : 0
    this.loop.set({ level: level * this.share * h.motion, pan: p?.pan ?? 0, cutoff: airCutoff(d) * (this.booth.light ? 0.9 : 1), rate: p?.doppler ?? 1, wet: farWet(d) }, h.now)
  }

  stop(): void {
    this.loop.stop()
  }
}

export class Flocks {
  private readonly lines = new Map<string, Line>()
  private few: Few[] = []
  private readonly turns = new Slots(TURN)
  private looked = -LOOK
  private last = 0

  constructor(
    private readonly booth: Booth,
    private readonly world: World,
    private readonly ears: Ears,
  ) {}

  update(h: Here): void {
    if (h.now - this.looked >= LOOK) {
      this.looked = h.now
      this.look(h)
    }
    const step = clamp(h.now - this.last, 0, 0.2) / FADE
    this.last = h.now
    for (const [id, l] of this.lines) {
      l.share = clamp(l.share + (l.wanted ? step : -step))
      if (l.share === 0 && !l.wanted) {
        l.stop()
        this.lines.delete(id)
      } else l.update(h)
    }
    this.turns.due(h, (slot, at) => {
      for (const f of this.few) this.cry(h, f, slot, at)
    })
  }

  private look(h: Here): void {
    const { city } = this.world.ctx
    const flocks = h.motion > 0.02 ? flocksAt(h.ms, city.levers) : []
    const land = this.world.get<Ground>('ground')?.terrain
    const under = (e: number, n: number): number => Math.max(land?.heightAt(e, n) ?? 0, h.water)
    const most = this.booth.light ? 1 : 2
    const heardNow = talking(flocks, h.ms, h, under).slice(0, most)
    for (const l of this.lines.values()) l.wanted = false
    for (const { flock, base } of heardNow) {
      const l = this.lines.get(flock.id)
      if (l) l.wanted = true
      else this.lines.set(flock.id, new Line(this.booth, flock, base))
    }

    this.few = []
    for (const { species, way, count, gap, shape } of flocks) {
      if (!SINGLE[species]) continue
      const p = alongWay(way, h.ms)
      const across = shape === 'loose' ? gap[0] * 2 : gap[0]
      this.near(h, { species, count, x: p.e, y: p.up + under(way.e, way.n), z: -p.n, wide: across, high: gap[1] })
    }
    // Gulls that follow a tow for what her wheels turn up.
    const gulls = gullsBehind(h.ms, city.levers)
    if (gulls < 1) return
    for (const f of this.ears.travellers(h.ms)) {
      if (kindOf(f) !== 'tow') continue
      const p = f.pose(h.ms)
      if (!p || p.speed < 0.8) continue
      const back = astern(f.length) + 24
      this.near(h, { species: 'gull', count: gulls * 0.6 * smoothstep(0.8, 2.2, p.speed), x: p.x - Math.sin(p.heading) * back, y: p.y + 8, z: p.z + Math.cos(p.heading) * back, wide: 45, high: 9 })
    }
  }

  private near(h: Here, f: Few): void {
    const d = Math.hypot(f.x - h.x, f.y - h.y, f.z - h.z)
    if (fall(SINGLE[f.species]![1], d) - d * AIR > FAINT) this.few.push(f)
  }

  /** One of them calls, or none. */
  private cry(h: Here, f: Few, slot: number, at: number): void {
    const [name, level, every] = SINGLE[f.species]!
    const own = Math.round(f.wide * 7 + f.count * 13)
    if (hash01(slot, own, 471) > Math.min(0.55, (f.count * TURN) / 1000 / every)) return
    const seed = Math.floor(hash01(slot, own, 472) * 4)
    const b = this.booth.bakery.get('bird', { name, seed }, 2)
    if (!b) return
    const aside = (n: number): number => (hash01(slot, own, n) * 2 - 1) * f.wide
    const p = bearing(h, f.x + aside(473), f.y + (hash01(slot, own, 474) - 0.5) * f.high, f.z + aside(475))
    this.booth.event(b, at + 0.5 * hash01(slot, own, 476), this.booth.graph.field.nature, {
      level: heard(fall(level, p.distance) - p.distance * AIR - 6 * hash01(slot, own, 477) - 4 * h.canyon) * h.motion,
      pan: p.pan,
      cutoff: airCutoff(p.distance),
      rate: 0.96 + 0.08 * hash01(slot, own, 478),
      wet: farWet(p.distance),
    })
  }
}
