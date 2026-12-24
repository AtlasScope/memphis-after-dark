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

/**
 * The tow the first shot is built on, at the moment the film opens: the middle of the towboat in metres east and
 * north, its compass heading in degrees and its speed over the ground in metres a second. Its barges, about 300 m
 * of them, are just passing under the west arch. Whoever runs the river keeps a tow here every evening.
 */
export const OPENING_TOW = { east: -307, north: 690, heading: 9, speed: 1.9 } as const

/**
 * Where the camera is: seconds, metres east and north, height, and how far that height floats with the river. At 1
 * it is measured from the surface, so the boat shots keep their height at any stage; at 0 from the gauge zero.
 */
const EYE: readonly (readonly [at: number, east: number, north: number, up: number, afloat: number])[] = [
  // On the river below the Hernando de Soto Bridge, west of a tow on its way north.
  [0, -478, 430, 3, 1],
  [5, -468, 466, 3, 1],
  [10, -452, 524, 3.3, 1],
  [15, -428, 610, 4.5, 1],
  [20, -396, 730, 7, 1],
  [24, -365, 850, 11.5, 0.65],
  // Out from under the west arch, then up and round over Mud Island.
  [28, -330, 965, 22.5, 0.15],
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
  [94, 222, -440, 64, 0],
  [97, 318, -496, 61, 0],
  [100, 402, -475, 59.5, 0],
  // Beale Street, from the arch at Main to the park where Handy stands.
  [103, 476, -516, 56.5, 0],
  [106.5, 540, -543, 49, 0],
  [110.5, 603, -563, 45, 0],
  [115.5, 680, -586, 44.5, 0],
  [120.5, 757, -606, 44, 0],
  [124.5, 818, -622, 50, 0],
  // Up over the arena, the ballpark behind it.
  [128.5, 862, -665, 75, 0],
  [132.5, 866, -735, 91, 0],
  [136.5, 810, -812, 99, 0],
  [140, 712, -868, 103, 0],
  // West over South Main and Tom Lee Park, and across the river.
  [143.5, 575, -903, 102, 0],
  [147, 390, -930, 99, 0],
  [151, 140, -965, 93, 0],
  [155, -130, -1010, 85, 0],
  [159, -410, -1070, 74, 0],
  [163, -690, -1145, 61, 0],
  [167, -940, -1230, 45, 0.5],
  [171, -1130, -1300, 33, 1],
  // On the water upstream of the three old bridges, almost at rest.
  [175, -1240, -1335, 21, 1],
  [180, -1290, -1335, 15, 1],
  [185, -1325, -1290, 17, 1],
  // Up the river past the waking city, and home.
  [189, -1330, -1190, 27, 1],
  [193, -1285, -1030, 36, 1],
  [197, -1190, -830, 40, 1],
  [201, -1060, -600, 38, 1],
  [205, -915, -345, 32, 1],
  [209, -765, -85, 22, 1],
  [213, -640, 140, 13, 1],
  [217, -553, 298, 7, 1],
  [221, -507, 381, 3.5, 1],
]

/** Where it looks: seconds, compass bearing and tilt in degrees. */
const AIM: readonly (readonly [at: number, bearing: number, tilt: number])[] = [
  [0, 31, 2.8],
  [10, 34, 3.5],
  [17, 38, 7],
  [22, 50, 9],
  [27, 70, 4.5],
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
  [82, 77, -0.5],
  [86.5, 86, -2],
  [91, 101, -4.5],
  [96, 107, -6],
  [103, 107.5, -7.5],
  [111, 105, -7],
  [118, 99, -6],
  [122, 90, -5.5],
  [127, 55, -6],
  [132, 26, -8],
  [137, 13, -9],
  [142, 2, -9],
  [147, -28, -8],
  [152, -62, -6.5],
  [157, -95, -4.5],
  [162, -117, -3],
  [167, -134, -1.5],
  [172, -155, 0.5],
  [177, -168, 2],
  [182, -176, 2.2],
  [186, -190, 1.5],
  [190, -215, 0],
  [194, -246, -1],
  [198, -274, -1.5],
  [202, -297, -1.5],
  [206, -310, -1],
  [212, -320, 0.5],
  [219, -327, 2],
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
  [0, 3, 1],
  [18, 0, 3],
  [30, 0, 0],
  [60, 0, -3],
  [84, 0, -3],
  [92, 6, -2],
  [100, 0, -3],
  [130, 0, -3],
  [150, 0, -4],
  [164, 0, -6],
  [184, 0, -6],
  [196, 0, 5],
  [207, 0, 5],
  [220, 3, 1],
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
  [98, 1],
  [130, 1],
  [138, 450],
  [160, 450],
  [170, 1],
  [183, 1],
  [189, 1800],
  [194, 1500],
  [200, 200],
  [205, 1],
  [210, 1],
  [216, 6000],
  [223, 1],
]

/** Moments in the film the clock is tied to; each lies in a stretch of real time. */
const OPENING = 0
const BEALE = 112
const BRIDGES = 178
const DAWN = 208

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

/**
 * The vertical field of view that shows as much on this screen as `fov` does on a 16:9 one. The picture covers the
 * same area, so an upright phone sees taller and narrower, but never narrower than 30 degrees.
 */
export function lensFor(fov: number, aspect: number): number {
  if (aspect >= WIDE) return fov
  const half = Math.tan((fov * RAD) / 2)
  const area = half * Math.sqrt(WIDE / aspect)
  const least = Math.min(half * (WIDE / aspect), Math.tan(15 * RAD) / aspect)
  return Math.min(78, (2 * Math.atan((area ** 8 + least ** 8) ** (1 / 8))) / RAD)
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
  private stretch: number[]

  /** `ms` is any moment on the date whose evening the film opens on. */
  constructor(ms: number) {
    const opening = openingMoment(ms)
    const d = localParts(opening)
    const next = opening + 24 * HOUR
    this.stops = [
      { at: OPENING, ms: opening },
      { at: BEALE, ms: Math.max(opening + HOUR, fromLocal(d.year, d.month, d.day, 21, 45)) },
      { at: BRIDGES, ms: fromLocal(d.year, d.month, d.day + 1, 1, 20) },
      { at: DAWN, ms: sunCrossing(next, -5.5, true) },
      { at: FILM_SECONDS, ms: openingMoment(next) },
    ]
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
