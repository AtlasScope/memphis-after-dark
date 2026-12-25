/**
 * The opening film: one take that begins and ends 3 m above the Mississippi. It is data, five tracks of timed
 * keys, and a small evaluator, so a shot is changed by moving a number.
 *
 * Keys are passed near, not through: see track.ts. Every track closes on itself, so the film can run round and round.
 */
import { openingMoment, sunCrossing } from '../city/evening'
import { clamp, smoothstep } from '../core/math'
import { fromLocal, localParts } from '../core/time'
import { Track } from './track'
import type { CameraPose } from './types'

/** Seconds from the first frame until the same frame comes round again. */
export const FILM_SECONDS = 226

/** Mid-river on the two railway bridges, metres east and north: where the night shot hopes for a train. */
export const RAIL_CROSSING = { east: -1449, north: -1814 } as const

/**
 * Where the camera is: seconds, metres east and north, height, and how far that height floats with the river. At 1
 * it is measured from the surface, so the boat shots keep their height at any stage; at 0 from the gauge zero.
 */
const EYE: readonly (readonly [at: number, east: number, north: number, up: number, afloat: number])[] = [
  // In the wake of a tow on its way north under the Hernando de Soto Bridge, then past her on the west side.
  [0, -427, 320, 3, 1],
  [5, -413, 360, 3, 1],
  [10, -404, 434, 3.4, 1],
  [15, -402, 548, 5, 1],
  [20, -390, 700, 8, 1],
  [24, -365, 835, 11.6, 0.62],
  // Out from under the west arch, then up and round over Mud Island.
  [28, -330, 958, 21.4, 0.11],
  [32, -275, 1065, 42, 0],
  [37, -170, 1140, 72, 0],
  [42, -40, 1150, 97, 0],
  [47, 80, 1080, 111, 0],
  [52, 150, 950, 115, 0],
  // South along the harbour with the skyline abeam.
  [57, 172, 785, 113, 0],
  [62, 165, 610, 108, 0],
  [67, 143, 440, 103, 0],
  [72, 118, 280, 98, 0],
  [77, 100, 120, 92, 0],
  [82, 104, -45, 85, 0],
  // Over Beale Street Landing and up the hill, clear of Waterford Plaza.
  [86.5, 118, -205, 78, 0],
  [90.5, 150, -340, 71, 0],
  [94, 222, -440, 65, 0],
  [97, 318, -496, 65, 0],
  [100, 402, -475, 67.5, 0],
  // Beale Street, from the arch at Main to the park where Handy stands.
  [103, 476, -516, 64.5, 0],
  [106.5, 540, -543, 52.5, 0],
  [110.5, 603, -563, 45, 0],
  [115.5, 680, -586, 44.5, 0],
  [120.5, 757, -606, 44, 0],
  [124.5, 888, -629, 58, 0],
  // Up and round the arena, with the ballpark, then the towers and the lit arches behind it.
  [128.5, 973, -727, 79, 0],
  [132.5, 981, -837, 93, 0],
  [136.5, 917, -930, 99, 0],
  [140, 799, -986, 101, 0],
  // West over South Main, down the length of Tom Lee Park and out across the river.
  [143.5, 643, -1002, 102, 0],
  [147, 424, -998, 99, 0],
  [151, 135, -988, 92, 0],
  [155, -125, -1050, 82, 0],
  [159, -385, -1150, 71, 0],
  [163, -652, -1241, 57, 0.2],
  [167, -900, -1307, 43, 0.6],
  [171, -1092, -1338, 31, 1],
  // On the water upstream of the three old bridges, almost at rest.
  [175, -1219, -1346, 21, 1],
  [180, -1290, -1335, 15, 1],
  [185, -1325, -1290, 17, 1],
  // Up the river past the waking city, and home.
  [189, -1330, -1190, 27, 1],
  [193, -1285, -1030, 36, 1],
  [197, -1190, -830, 40, 1],
  [201, -1060, -600, 38, 1],
  [205, -915, -345, 32, 1],
  [209, -764, -108, 22, 1],
  [213, -632, 72, 13, 1],
  [217, -533, 197, 7, 1],
  [221, -466, 272, 3.5, 1],
]

/** Where it looks: seconds, compass bearing and tilt in degrees. */
const AIM: readonly (readonly [at: number, bearing: number, tilt: number])[] = [
  [0, 22.5, 2.6],
  [10, 25, 3.2],
  [16, 32, 6],
  [21, 47, 8.5],
  [26.5, 69, 5],
  [32, 82, 0.5],
  [37, 99, -1.5],
  [42, 114, -3],
  [47, 126, -4],
  [52, 136, -4],
  [57, 137, -3.5],
  [62, 128, -2.5],
  [67, 115, -1.5],
  [72, 98, -1],
  [77, 82, -0.5],
  [81.5, 77, -0.5],
  // Round Waterford Plaza with the eye on the Orpheum, so that the street opens from behind the corner.
  [85.5, 90, -1.8],
  [89, 111, -3.5],
  [92.5, 126, -4.8],
  [95.5, 122, -5.8],
  [99, 112, -7],
  // Down the street; then the corner at Fourth falls away below.
  [103, 107.5, -8],
  [111, 105, -8.5],
  [117, 101, -8.5],
  [121, 84, -9.5],
  [126, 48, -10.5],
  // Ballpark, arena and towers pass, and far behind them the arches play their ten o'clock show.
  [131, 12, -10],
  [136, -16, -9.5],
  [141, -28, -8],
  [147, -34, -7.5],
  // Down on the lamps of the park, and along its bank up to the old bridges.
  [151, -50, -11],
  [155, -76, -14],
  [159, -105, -10.5],
  [163, -125, -3.5],
  [167, -138, -0.5],
  [172, -156, 1.6],
  [177, -168, 2.2],
  [182, -176, 2.4],
  // Hours pass: the stars wheel over the dark bluff until the towers stand against first light.
  [186, -190, 3.5],
  [190, -215, 7],
  [194, -246, 8.5],
  [198, -274, 6],
  [202, -297, 2.8],
  [206, -310, 2.2],
  [212, -322, 1.5],
  [219, -335, 2],
]

/** Vertical field of view in degrees on a 16:9 screen; `lensFor` widens it for tall ones. */
const LENS: readonly (readonly [at: number, fov: number])[] = [
  [0, 31],
  [10, 34],
  [17, 43],
  [23, 50],
  [30, 47],
  [38, 43],
  [46, 40],
  [54, 33],
  [62, 27],
  [70, 24],
  [80, 23],
  [86, 28],
  [94, 35],
  [101, 31],
  [109, 26],
  [117, 27],
  [124, 36],
  [131, 42],
  [146, 42],
  [155, 38],
  [164, 31],
  [172, 28],
  [182, 28],
  [189, 36],
  [197, 40],
  [206, 37],
  [217, 31],
]

/** On a tall screen: degrees to turn right and to tilt up, where what matters stands off centre. */
const TALL: readonly (readonly [at: number, right: number, up: number])[] = [
  // One whole arch, with the tow under it.
  [0, -9.5, 2],
  [9, -8, 2],
  [18, 0, 3],
  [30, 0, 0],
  // The Pyramid as long as it can be kept.
  [35, -6, 0],
  [40, -14, 0],
  [45, -8, -1],
  [51, 0, -3],
  [84, 0, -3],
  [92, 3, -2],
  [100, 0, -2],
  [120, 0, -2],
  [130, -2, 3],
  [139, -1, 3],
  // The arches for as long as they can be kept.
  [144, 4, 2],
  [148, 7, 1],
  [153, 0, 0],
  [164, 0, -3],
  [184, 0, -3],
  // The towers rather than the bridge.
  [194, 6, 1],
  [201, 18, 3],
  [207, 16, 3],
  [216, 0, 1],
]

/**
 * How fast the clock runs, in scene seconds per second on a long winter night. Real time where things move close by;
 * hours fly where only light and sky do. Between the stops below everything is stretched to arrive on time.
 */
const PACE: readonly (readonly [at: number, rate: number])[] = [
  [0, 1],
  [30, 1],
  [42, 100],
  [77, 100],
  [87, 3000],
  // From Beale Street to the old bridges in one breath: people, traffic, trains and boats move as they do.
  [98, 1],
  [183, 1],
  // Most of the night goes by over the old bridges, so that the camera turns east into first light.
  [187.5, 3000],
  [191, 3000],
  [195, 160],
  [201, 110],
  [205.5, 1],
  [210.5, 1],
  [215.5, 6000],
  [221, 1],
]

/** Moments in the film the clock is tied to; each lies in a stretch of real time. */
const OPENING = 0
export const BRIDGES = 178
const DAWN = 207.5

/** Until here the clock keeps real time, whatever comes later: the minute of the stretch by night can still be changed. */
export const SETTLED = 26

const eye = new Track(EYE, FILM_SECONDS, 6)
// The view turns once round to the left in the course of the film.
const aim = new Track(AIM, FILM_SECONDS, 5, [-360, 0])
const lens = new Track(LENS, FILM_SECONDS, 6)
const tall = new Track(TALL, FILM_SECONDS, 6)
const pace = new Track(
  PACE.map(([at, rate]) => [at, Math.log2(rate)]),
  FILM_SECONDS,
  3,
)

const RAD = Math.PI / 180
const WIDE = 16 / 9
const HOUR = 3600000

/** Tangents of half the narrowest view a tall screen gets, across, and of half the tallest, before it is all sky. */
const NARROW = Math.tan(15.4 * RAD)
const TALLEST = Math.tan(39 * RAD)

/**
 * The vertical field of view that shows as much on this screen as `fov` does on a 16:9 one. The picture covers the
 * same area, so an upright phone sees taller and narrower, but never narrower than 30 degrees. Every limit is
 * approached gently: a zoom that ran into one would be seen to stop.
 */
export function lensFor(fov: number, aspect: number): number {
  if (aspect >= WIDE) return fov
  const half = Math.tan((fov * RAD) / 2)
  const area = half * Math.sqrt(WIDE / aspect)
  const least = Math.min(half * (WIDE / aspect), NARROW / aspect)
  const both = (area ** 8 + least ** 8) ** (1 / 8)
  return (2 * Math.atan(both / (1 + (both / TALLEST) ** 8) ** (1 / 8))) / RAD
}

/** Seconds of fast time gathered by each moment of the film, sampled every STEP seconds. */
const STEP = 0.05
const swift = (t: number): number => 2 ** pace.at(t)[0]! - 1
const gathered = (() => {
  const n = Math.round(FILM_SECONDS / STEP)
  const out = new Float64Array(n + 1)
  for (let i = 0; i < n; i++) out[i + 1] = out[i]! + (STEP / 6) * (swift(i * STEP) + 4 * swift((i + 0.5) * STEP) + swift((i + 1) * STEP))
  return out
})()
function gather(t: number): number {
  const i = Math.min(gathered.length - 2, Math.floor(t / STEP))
  const u = t / STEP - i
  const a = gathered[i]!
  const b = gathered[i + 1]!
  // Hermite: the rate at both ends of the step is known.
  const p = swift(i * STEP) * STEP
  const q = swift((i + 1) * STEP) * STEP
  return a + u * (p + u * (3 * (b - a) - 2 * p - q + u * (2 * (a - b) + p + q)))
}

interface Stop {
  /** Seconds into the film. */
  at: number
  /** Epoch milliseconds. */
  ms: number
}

/** The film on one particular night. */
export class Film {
  readonly stops: readonly Stop[]
  /** Whether a train has been looked for already. */
  cast = false
  private stretch: number[] = []

  /** `ms` is any moment on the date whose evening the film opens on. */
  constructor(ms: number) {
    const opening = openingMoment(ms)
    const d = localParts(opening)
    const next = opening + 24 * HOUR
    this.stops = [
      { at: OPENING, ms: opening },
      // All bridges play light shows together, on the hour and the half hour. The one at half past ten is the last. It
      // begins just before the arches come into the picture, and when it is over they go dark.
      { at: BRIDGES, ms: fromLocal(d.year, d.month, d.day, 22, 30) + 52000 },
      { at: DAWN, ms: sunCrossing(next, -5.5, true) },
      { at: FILM_SECONDS, ms: openingMoment(next) },
    ]
    this.tie()
  }

  /** Scene time of the night shot of the old bridges. */
  get bridges(): number {
    return this.stops.find((s) => s.at === BRIDGES)!.ms
  }

  /** Moves that shot to another moment of the night, and with it everything from Beale Street on. */
  set bridges(ms: number) {
    this.stops.find((s) => s.at === BRIDGES)!.ms = ms
    this.tie()
  }

  private tie(): void {
    this.stretch = this.stops.slice(1).map((b, i) => {
      const a = this.stops[i]!
      return ((b.ms - a.ms) / 1000 - (b.at - a.at)) / (gather(b.at) - gather(a.at))
    })
  }

  /** Scene time at a point of the film, 0..1, in epoch milliseconds. */
  timeAt(progress: number): number {
    const t = clamp(progress) * FILM_SECONDS
    const i = this.leg(t)
    const a = this.stops[i]!
    return a.ms + 1000 * (t - a.at + this.stretch[i]! * (gather(t) - gather(a.at)))
  }

  /** Scene seconds per real second at a point of the film. */
  rateAt(progress: number): number {
    const t = clamp(progress) * FILM_SECONDS
    return 1 + this.stretch[this.leg(t)]! * swift(t)
  }

  private leg(t: number): number {
    let i = 0
    while (i < this.stretch.length - 1 && t >= this.stops[i + 1]!.at) i++
    return i
  }
}

const e: number[] = []
const a: number[] = []
const s: number[] = []

/** Where the camera is at a point of the film. `aspect` is width over height, `water` the height of the river. */
export function filmPose(progress: number, aspect: number, water: number, out: CameraPose = { east: 0, north: 0, up: 0, yaw: 0, pitch: 0, fov: 0 }): CameraPose {
  const t = progress * FILM_SECONDS
  eye.at(t, e)
  aim.at(t, a)
  tall.at(t, s)
  const upright = 1 - smoothstep(0.7, 1.4, aspect)
  out.east = e[0]!
  out.north = e[1]!
  out.up = e[2]! + e[3]! * water
  out.yaw = (a[0]! + s[0]! * upright) * RAD
  out.pitch = (a[1]! + s[1]! * upright) * RAD
  out.fov = lensFor(lens.at(t)[0]!, aspect)
  return out
}
