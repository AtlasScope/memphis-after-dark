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
  [31.6, -282, 1085, 41.3, 0],
  [36, -170, 1148, 74.5, 0],
  [40.3, -33, 1167, 99.2, 0],
  [44.6, 94, 1086, 112.5, 0],
  [49, 159, 945, 115.3, 0],
  // South along the harbour with the skyline abeam, and wide round the end of it into the line of Beale Street.
  [53.8, 177, 790, 113.5, 0],
  [58.8, 166, 596, 108.5, 0],
  [63.5, 145, 437, 103.8, 0],
  [68, 115, 275, 97.8, 0],
  [72.5, 96, 114, 93, 0],
  [77, 88, -59, 85.4, 0],
  [81, 72, -179, 79, 0],
  [84.5, 66, -289, 75.5, 0],
  [88, 101, -382, 71.9, 0],
  // Past Waterford Plaza, over the hotels, down between the Orpheum and the block across the way.
  [91.5, 190, -460, 68.7, 0],
  [95, 313, -470, 69.2, 0],
  [98, 375, -495, 61.8, 0],
  // Beale Street, from the arch at Main, slower and lower to the park where Handy stands: almost at rest.
  [101, 479, -519, 68.2, 0],
  [104, 541, -544, 46.1, 0],
  [107.5, 613, -560, 47.5, 0],
  [111, 668, -583, 44.5, 0],
  [114.5, 720, -598, 48.4, 0],
  [118, 744, -602, 37.2, 0],
  [121.5, 757, -597, 38.1, 0],
  // Up and back over the roofs like a crane, until the towers stand behind the street.
  [125, 788, -607, 41.9, 0],
  [128.5, 802, -664, 63.2, 0],
  [132, 796, -721, 74.6, 0],
  [135.5, 749, -767, 83.9, 0],
  // West past the Chisca, over the bluff and down on Tom Lee Park, along its bank and out across the river: high enough
  // to look over the railing of the old bridges at the tracks.
  [139, 657, -793, 87.5, 0],
  [142.5, 528, -807, 87.2, 0],
  [146, 375, -825, 81.9, 0],
  [149.5, 202, -855, 77.2, 0],
  [153, 20, -897, 67.2, 0],
  [156.5, -142, -973, 61, 0],
  [160, -297, -1078, 50, 0],
  [163.5, -464, -1190, 46, 0],
  [167, -676, -1289, 44, 0],
  [170.5, -903, -1347, 42, 0.1],
  // Sinking to the water upstream of them, almost at rest, until the steel stands against the sky.
  [174, -1087, -1369, 35, 0.4],
  [178, -1215, -1362, 24, 0.8],
  [182.5, -1305, -1323, 14, 1],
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
  // The bridge, the tow beneath it, and what comes into sight beyond.
  [0, 22.5, 2.6],
  [10, 25, 3.2],
  [16, 32, 6],
  [21, 47, 8.5],
  [26.5, 69, 5],
  [31.5, 80.3, 0.4],
  [36, 98.4, -1.6],
  [40.4, 113.5, -3],
  [44.8, 125.5, -4.2],
  [49.3, 137.8, -4],
  [54, 138.4, -3.6],
  [59, 128.7, -2.5],
  [63.5, 115.5, -1.4],
  [68, 99.1, -1],
  [72.5, 82.2, -0.7],
  [77, 77.3, -0.7],
  [81, 83, -1.5],
  // Into the turn, ahead of the camera, so that the street opens from behind the corner of Waterford Plaza.
  [84.5, 93.2, -2.7],
  [88, 102.2, -4],
  [91.5, 110.1, -5],
  [95, 109.8, -5.7],
  [98, 108.2, -6.9],
  // Down the street, then left to the stage and the statue. The tilt hides the towers until the camera rises.
  [101, 108, -7.8],
  [104, 105.6, -8.9],
  [107.5, 105, -8.8],
  [111, 101.9, -9.3],
  [114.5, 84, -11.2],
  [118, 56, -14.5],
  [121.5, 33, -15.1],
  // The towers, and far behind them the arches, which play their show at half past ten.
  [125, 14.9, -12.6],
  [128.5, 2.4, -9.7],
  [132, -4.6, -8.4],
  [135.5, -11.3, -7.6],
  [139, -16.5, -7.2],
  [142.5, -21.6, -7.3],
  // Left across the bluff, down on the canopy and the lamps of the park, and along its bank up to the old bridges.
  [146, -31.1, -8.9],
  [149.5, -50.1, -12.1],
  [153, -73.5, -13.9],
  [156.5, -96.9, -12.2],
  [160, -115.7, -8.4],
  [163.5, -125.7, -4.5],
  [167, -134.7, -2],
  [170.5, -145.2, -0.5],
  [174, -157.2, 0.6],
  [178, -169.6, 0.8],
  [182, -178.6, 1],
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
  [29.5, 45.5],
  [36, 37.1],
  [43, 40.1],
  [51, 32.9],
  [59, 26.7],
  [67, 23.7],
  [76, 23.3],
  [83, 28.9],
  [89, 30.9],
  [95, 29.9],
  [101, 29.3],
  [107, 26.2],
  [114, 29.2],
  [120, 33.8],
  [126, 39.6],
  [132, 40.7],
  [140, 39.9],
  [148, 39.8],
  [155, 37.3],
  [162, 32.5],
  [169, 28],
  [175, 24],
  [181, 23.5],
  [187, 33.9],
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
  [33, 0, -0.2],
  [36.5, -17.7, 0.4],
  [41, -8.6, -1],
  [47, 0.2, -2.7],
  [53, 0, -3.1],
  [79, -0.7, -3.1],
  // The street rather than the tower beside it.
  [84, 3.4, -2.6],
  [88, 9.8, -1.8],
  [93, 0.6, -1.9],
  [98, -0.1, -2.5],
  [104, 0, -3.1],
  [108, 0.2, -3.1],
  // The stage and Handy together; then the towers, for as long as they can be kept; then the arches.
  [112, -3, -2.6],
  [116, -3.8, -1.7],
  [119.5, -5.6, 0],
  [122.5, -0.5, -0.6],
  [125.5, -7.3, 1.1],
  [129, -7, 2.5],
  [132.5, 1.6, 1.7],
  [136.5, 13.3, 2.4],
  [141, -3, 1],
  [145.5, 8.2, -0.4],
  [150, 1.6, 0.3],
  [154, -2.3, -0.5],
  [159, 0.6, -1.3],
  [164, -0.1, -3.3],
  [184, -0.6, -3.4],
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
  [29.5, 1],
  [39.5, 100],
  [74, 100],
  [84, 3000],
  // From Beale Street to the old bridges in one breath: people, traffic, trains and boats move as they do.
  [95, 1],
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
      // begins just before the arches come into the picture; after it they rest in one colour until dawn.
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
