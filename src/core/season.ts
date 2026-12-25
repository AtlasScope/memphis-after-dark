import { smoothstep } from './math'
import { dayOfYear } from './time'

export interface Season {
  /** Warm-season lawns gone tan. */
  dormant: number
  /** Share of deciduous leaves on the ground. */
  bare: number
  /** Autumn colour in the leaves that remain. */
  autumn: number
  /** Pale new growth. */
  fresh: number
}

/** Typical Memphis year: leaves out by mid April, colour peaking in mid November, bare by mid December. */
export function seasonOf(ms: number): Season {
  const d = dayOfYear(ms)
  const spring = smoothstep(74, 108, d)
  const fall = smoothstep(305, 344, d)
  return {
    dormant: d < 180 ? 1 - smoothstep(88, 124, d) : smoothstep(306, 338, d),
    bare: d < 180 ? 1 - spring : fall,
    autumn: smoothstep(283, 316, d) * (1 - smoothstep(338, 352, d)),
    fresh: smoothstep(76, 96, d) * (1 - smoothstep(118, 150, d)),
  }
}
