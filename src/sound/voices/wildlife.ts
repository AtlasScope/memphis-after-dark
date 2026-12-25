/** What sings in Memphis, by season and hour. In winter that is almost nothing, and the silence is part of it. */
import { clamp, curve, smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import type { Bird } from '../synth/creatures'
import type { Here } from '../listener'
import { heard } from '../loudness'
import type { Booth } from './booth'
import { Loop } from './loop'
import { Slots } from './slots'

type Year = readonly (readonly [day: number, level: number])[]

/** How many are calling through the year, 0..1. */
const CALENDAR: Record<'crickets' | 'katydids' | 'treefrogs' | 'peepers', Year> = {
  peepers: [
    [30, 0],
    [48, 0.7],
    [75, 1],
    [105, 0.5],
    [122, 0],
  ],
  treefrogs: [
    [105, 0],
    [130, 0.7],
    [170, 1],
    [215, 0.7],
    [250, 0],
  ],
  katydids: [
    [172, 0],
    [192, 0.9],
    [225, 1],
    [262, 0.6],
    [290, 0],
  ],
  crickets: [
    [118, 0],
    [160, 0.6],
    [215, 1],
    [280, 0.7],
    [312, 0],
  ],
}
/** dB(A) among them when all are calling. */
const CHORUS = { crickets: 52, katydids: 60, treefrogs: 55, peepers: 58 } as const

/** Singers before and after sunrise: how likely each is at the height of its season. */
const SINGERS: readonly { name: Bird; year: Year }[] = [
  {
    name: 'robin',
    year: [
      [45, 0],
      [75, 1],
      [180, 0.9],
      [215, 0],
    ],
  },
  {
    name: 'cardinal',
    year: [
      [20, 0.05],
      [50, 0.6],
      [150, 0.9],
      [230, 0.1],
      [366, 0.02],
    ],
  },
  {
    name: 'mockingbird',
    year: [
      [55, 0],
      [90, 0.8],
      [200, 0.6],
      [235, 0.05],
      [300, 0],
    ],
  },
  {
    name: 'wren',
    year: [
      [1, 0.3],
      [80, 0.5],
      [240, 0.3],
      [366, 0.3],
    ],
  },
  {
    name: 'sparrow',
    year: [
      [1, 0.34],
      [110, 0.3],
      [122, 0],
      [285, 0],
      [305, 0.34],
      [366, 0.34],
    ],
  },
]

export class Wildlife {
  private readonly choirs: Record<keyof typeof CHORUS, Loop>
  private readonly calls = new Slots(1300)
  private readonly nights = new Slots(9000, 0.4)

  constructor(private readonly booth: Booth) {
    const strip = booth.graph.field.nature
    const choir = (name: keyof typeof CHORUS): Loop => new Loop(booth, () => booth.bakery.get('loop', { name }), strip, { twin: true, glide: 1.2 })
    this.choirs = { crickets: choir('crickets'), katydids: choir('katydids'), treefrogs: choir('treefrogs'), peepers: choir('peepers') }
  }

  update(h: Here, still: number): void {
    const dark = 1 - smoothstep(-7, -1, h.sun)
    // Nothing lives on open water, and heavy rain sends the insects to bed but not the frogs.
    const land = smoothstep(4, 110, h.shore.distance)
    const calm = 1 - smoothstep(6, 12, h.wind)
    const near = land * h.green * calm * still
    for (const k of Object.keys(CHORUS) as (keyof typeof CHORUS)[]) {
      const frogs = k === 'treefrogs' || k === 'peepers'
      const wet = frogs ? 1 : 1 - 0.85 * h.rain
      const many = curve(CALENDAR[k], h.day) * dark * near * wet
      this.choirs[k].set({ level: many > 0.02 ? heard(CHORUS[k] - 11 * Math.log10(1 + h.up / 16)) * Math.sqrt(many) : 0, cutoff: 9000 / (1 + h.up / 240), wet: 0.12 }, h.now)
    }

    // Singing begins in the dark, about forty minutes before the sun, and thins out once it is up.
    const dawn = h.hour < 12 ? smoothstep(-10.5, -5, h.sun) * (1 - smoothstep(4, 24, h.sun)) : 0.16 * smoothstep(-4, 1, h.sun) * (1 - smoothstep(6, 16, h.sun))
    const alive = Math.max(0.25, h.green) * smoothstep(-450, 10, h.shore.distance) * (1 - 0.8 * h.rain) * (1 - smoothstep(8, 14, h.wind)) * (1 - smoothstep(60, 260, h.up)) * still
    this.calls.due(h, (slot, at) => this.sing(h, slot, at, dawn * alive, dark))
    this.nights.due(h, (slot, at) => {
      // Barred owls hold court in the flooded woods on the Arkansas side and call across the river on still nights.
      if (dark < 0.9 || h.wind > 5 || h.rain > 0.1 || h.up > 220 || h.east > 500 || hash01(slot, 402) > 0.13) return
      this.call('owl', Math.floor(hash01(slot, 403) * 3), at, h, -0.75, 47 * still, 0.7)
    })
  }

  private sing(h: Here, slot: number, at: number, chance: number, dark: number): void {
    for (let k = 0; k < SINGERS.length; k++) {
      const s = SINGERS[k]!
      let p = curve(s.year, h.day) * chance * 0.62
      // Unpaired mockingbirds sing through moonlit nights in spring.
      if (s.name === 'mockingbird') p = Math.max(p, 0.16 * curve(s.year, h.day) * dark * h.green * (h.up < 160 ? 1 : 0))
      if (hash01(slot, 410 + k) > p) continue
      // Each bird has its own perch and its own version of the song.
      const who = Math.floor(hash01(slot, 420 + k) * 3)
      const side = hash01(who, 430 + k, h.day) * 1.8 - 0.9
      this.call(s.name, who, at + hash01(slot, 440 + k) * 1.2, h, side, 61 - 13 * hash01(who, 450 + k), clamp(0.25 + 0.3 * hash01(who, 460)))
    }
  }

  private call(name: Bird, seed: number, at: number, h: Here, side: number, level: number, wet: number): void {
    const { booth } = this
    const b = booth.bakery.get('bird', { name, seed }, 3)
    if (!b) return
    const { nature } = booth.graph.field
    const pan = booth.pan(clamp(side, -0.9, 0.9), nature.dry)
    pan.connect(booth.gain(wet, nature.wet))
    // Out on the water the bank is farther off, but still air over water carries far.
    const out = 13 * Math.log10(1 + Math.max(0, -h.shore.distance) / 45)
    booth.shot(b, at, heard(level - out - 10 * Math.log10(1 + h.up / 25)), pan, { rate: 0.98 + 0.04 * hash01(Math.round(at * 10), 6), steady: true, own: true })
  }
}
