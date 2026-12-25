/**
 * What the leaves of each kind of tree are doing on a given day in Memphis, from the date alone.
 * Dates follow the usual year in Shelby County: redbuds in late March, dogwood into April, most trees green by mid
 * April, colour from late October to a peak in the first half of November, bare by mid December, water and willow oaks
 * last.
 */
import { smoothstep } from '../core/math'
import { dayOfYear } from '../core/time'

type Rgb = readonly [number, number, number]

interface Kind {
  /** Linear reflectance of the bark, and how much paler the twigs are. */
  bark: Rgb
  twig: number
  gloss: number
  green: Rgb
  /** Leaves just out. */
  fresh?: Rgb
  /** Autumn colour of the earliest and of the latest trees; those between are a mixture. */
  turn?: readonly [Rgb, Rgb]
  /** Day of the year on which leaves come out, turn and fall on the earliest trees: first day, last day. */
  out?: readonly [number, number]
  turning?: readonly [number, number]
  fall?: readonly [number, number]
  /** How many days later all this happens on the latest trees, in spring and in autumn. */
  lag?: readonly [number, number]
  /** Share of leaves that stay on through the winter, on the earliest and the latest trees, and their colour. A number below
   *  0 for the earliest means that only the later part of the trees keeps any. */
  stay?: readonly [number, number]
  dry?: Rgb
}

const evergreen = (bark: Rgb, twig: number, gloss: number, green: Rgb, dry: Rgb = green): Kind => ({ bark, twig, gloss, green, dry })

/** In the order of the forms in pipeline/tree_forms.py. */
export const KINDS: Record<string, Kind> = {
  // Willow oak and water oak.
  oak: {
    bark: [0.115, 0.104, 0.092], twig: 1.12, gloss: 0.012, green: [0.055, 0.088, 0.026], fresh: [0.13, 0.17, 0.045],
    turn: [[0.205, 0.132, 0.046], [0.145, 0.082, 0.04]], out: [88, 106], turning: [306, 326], fall: [318, 346], lag: [6, 16], stay: [-0.3, 0.24], dry: [0.135, 0.09, 0.05],
  },
  // Elm and hackberry.
  vase: {
    bark: [0.15, 0.136, 0.118], twig: 1, gloss: 0.006, green: [0.06, 0.096, 0.03], fresh: [0.13, 0.18, 0.05],
    turn: [[0.29, 0.208, 0.05], [0.225, 0.142, 0.046]], out: [82, 100], turning: [296, 314], fall: [304, 330], lag: [6, 10],
  },
  // Tulip poplar turns yellow, sweetgum red to purple, red maple between them.
  upright: {
    bark: [0.15, 0.137, 0.121], twig: 1, gloss: 0.008, green: [0.06, 0.1, 0.03], fresh: [0.13, 0.19, 0.05],
    turn: [[0.33, 0.225, 0.046], [0.215, 0.044, 0.036]], out: [80, 98], turning: [292, 312], fall: [304, 332], lag: [8, 14],
  },
  // Cottonwood, sycamore, silver maple.
  bottom: {
    bark: [0.2, 0.186, 0.163], twig: 0.9, gloss: 0.01, green: [0.075, 0.108, 0.04], fresh: [0.15, 0.19, 0.06],
    turn: [[0.285, 0.215, 0.056], [0.19, 0.126, 0.052]], out: [84, 102], turning: [288, 308], fall: [298, 326], lag: [6, 12],
  },
  willow: {
    bark: [0.12, 0.103, 0.084], twig: 1.45, gloss: 0.008, green: [0.085, 0.118, 0.05], fresh: [0.18, 0.21, 0.055],
    turn: [[0.3, 0.26, 0.06], [0.24, 0.2, 0.06]], out: [66, 86], turning: [310, 328], fall: [316, 342], lag: [6, 8],
  },
  cypress: {
    bark: [0.17, 0.135, 0.11], twig: 0.95, gloss: 0.004, green: [0.066, 0.108, 0.035], fresh: [0.13, 0.19, 0.05],
    turn: [[0.29, 0.13, 0.04], [0.22, 0.085, 0.034]], out: [82, 102], turning: [300, 318], fall: [312, 334], lag: [6, 8],
  },
  pine: evergreen([0.155, 0.096, 0.07], 0.8, 0.012, [0.026, 0.045, 0.017], [0.029, 0.04, 0.016]),
  magnolia: evergreen([0.165, 0.158, 0.146], 0.7, 0.05, [0.03, 0.05, 0.017]),
  // Crepe myrtle, redbud, dogwood.
  small: {
    bark: [0.235, 0.187, 0.15], twig: 0.66, gloss: 0.008, green: [0.055, 0.092, 0.03], fresh: [0.14, 0.15, 0.05],
    turn: [[0.3, 0.12, 0.036], [0.235, 0.05, 0.036]], out: [92, 112], turning: [298, 314], fall: [308, 328], lag: [6, 8],
  },
  // Bradford pear.
  pear: {
    bark: [0.13, 0.117, 0.103], twig: 0.95, gloss: 0.02, green: [0.05, 0.088, 0.027], fresh: [0.12, 0.18, 0.045],
    turn: [[0.24, 0.05, 0.035], [0.16, 0.03, 0.035]], out: [78, 92], turning: [312, 328], fall: [326, 344], lag: [4, 8],
  },
  // Red cedar and holly.
  cedar: evergreen([0.165, 0.118, 0.092], 0.8, 0.018, [0.042, 0.06, 0.028], [0.054, 0.058, 0.03]),
  young: {
    bark: [0.132, 0.117, 0.1], twig: 1.15, gloss: 0.008, green: [0.06, 0.1, 0.03], fresh: [0.13, 0.18, 0.05],
    turn: [[0.29, 0.165, 0.044], [0.23, 0.052, 0.036]], out: [82, 100], turning: [298, 314], fall: [308, 332], lag: [6, 12], stay: [-0.5, 0.18], dry: [0.135, 0.09, 0.05],
  },
  // Privet keeps part of its leaves all winter and is the green under the bare woods.
  shrub: {
    bark: [0.195, 0.154, 0.116], twig: 1.05, gloss: 0.01, green: [0.056, 0.092, 0.03], fresh: [0.12, 0.17, 0.05],
    turn: [[0.16, 0.14, 0.045], [0.08, 0.09, 0.035]], out: [72, 92], turning: [318, 338], fall: [326, 350], lag: [6, 8], stay: [-0.2, 0.75], dry: [0.046, 0.058, 0.03],
  },
}
KINDS['grove'] = { ...KINDS['bottom']!, bark: [0.17, 0.157, 0.138], twig: 0.95, stay: [0, 0.05], dry: [0.07, 0.075, 0.035] }
KINDS['wood'] = { ...KINDS['grove'], stay: [0.02, 0.1] }
KINDS['pines'] = KINDS['pine']!

interface Bloom {
  colour: Rgb
  /** Share of the crown in flower. */
  share: number
  /** Opens, full, starts to fade, over: days of the year. */
  days: readonly [number, number, number, number]
  /** Which half of the trees flowers: 1 or 2, 0 for all. */
  half: 0 | 1 | 2
}
const BLOOMS: Record<string, readonly Bloom[]> = {
  small: [
    { colour: [0.42, 0.135, 0.29], share: 0.55, days: [73, 83, 96, 106], half: 1 }, // redbud, one in three a dogwood
    { colour: [0.5, 0.12, 0.23], share: 0.5, days: [160, 178, 240, 268], half: 2 }, // crepe myrtle
  ],
  pear: [{ colour: [0.64, 0.64, 0.59], share: 1, days: [66, 73, 82, 90], half: 0 }],
  magnolia: [{ colour: [0.8, 0.78, 0.68], share: 0.07, days: [136, 146, 164, 178], half: 0 }],
  upright: [{ colour: [0.24, 0.05, 0.045], share: 0.42, days: [48, 60, 72, 84], half: 1 }], // red maple
}

/** What the skin of a leaf throws back of any light: it takes the garishness out of a green. A waxy one does more. */
const SHINE = 0.02
const WAX = 0.3

export interface Foliage {
  /** Per model: colour and share of the leaves on the earliest and on the latest trees. */
  early: Float32Array
  late: Float32Array
  /** Colour of the flowers and their share: up to 1 on the first half of the trees, below 0 on the second, 1 to 2 on all. */
  bloom: Float32Array
}

const mix = (a: Rgb, b: Rgb, t: number): Rgb => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]

/** Leaves of one kind on day `d`, `late` between the earliest tree (0) and the latest (1). */
export function leavesOf(kind: Kind, d: number, late: number): { colour: Rgb; share: number } {
  const winter = 1 - smoothstep(70, 105, d) + smoothstep(320, 350, d)
  if (!kind.out) return { colour: mix(kind.green, kind.dry ?? kind.green, Math.min(1, winter)), share: 1 }
  const spring = d - late * (kind.lag?.[0] ?? 0)
  const autumn = d - late * (kind.lag?.[1] ?? 0)
  const [f0, f1] = kind.fall!
  const stay = (kind.stay?.[0] ?? 0) * (1 - late) + (kind.stay?.[1] ?? 0) * late
  const out = smoothstep(kind.out[0], kind.out[1], spring)
  if (d < 200) {
    // Last year's leaves blow away through the winter and are pushed off by the new ones.
    const old = stay * (1 - 0.5 * smoothstep(0, 75, d)) * (1 - out)
    const share = out + old
    const green = mix(kind.fresh ?? kind.green, kind.green, smoothstep(kind.out[1] - 4, kind.out[1] + 34, spring))
    return { colour: mix(kind.dry ?? green, green, old > 0 ? out / share : 1), share }
  }
  const turned = smoothstep(kind.turning![0], kind.turning![1], autumn)
  const tired = mix(kind.green, [kind.green[0] * 1.2, kind.green[1] * 0.97, kind.green[2] * 1.05], smoothstep(205, 262, d))
  const colour = mix(tired, mix(kind.turn![0], kind.turn![1], late), turned)
  return { colour: mix(colour, kind.dry ?? colour, smoothstep(f1 - 8, f1 + 12, autumn)), share: 1 + (stay - 1) * smoothstep(f0, f1, autumn) }
}

export function foliageOf(ms: number, names: readonly string[]): Foliage {
  const d = dayOfYear(ms)
  const n = names.length
  const f: Foliage = { early: new Float32Array(n * 4), late: new Float32Array(n * 4), bloom: new Float32Array(n * 4) }
  names.forEach((name, i) => {
    const kind = KINDS[name]!
    const a = leavesOf(kind, d, 0)
    const b = leavesOf(kind, d, 1)
    const shine = SHINE + WAX * kind.gloss
    f.early.set([...a.colour.map((c) => c + shine), a.share], i * 4)
    f.late.set([...b.colour.map((c) => c + shine), b.share], i * 4)
    for (const b of BLOOMS[name] ?? []) {
      const s = b.share * smoothstep(b.days[0], b.days[1], d) * (1 - smoothstep(b.days[2], b.days[3], d))
      if (s > 0.001) f.bloom.set([...b.colour, b.half === 2 ? -s : b.half === 1 ? s : 1 + s], i * 4)
    }
  })
  return f
}
