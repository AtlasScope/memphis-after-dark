/**
 * Colours of vehicles. Shares of new cars in North America in the last years (white, black, grey and silver make four out of
 * five) with a little more silver, red, blue and beige for the older cars that are still on the road. White paint sends
 * back about two thirds of the light.
 */
import { MODEL } from './fleet'

type Tone = readonly [share: number, rgb: number]
const rgb = (r: number, g: number, b: number): number => r | (g << 8) | (b << 16)

const CARS: readonly Tone[] = [
  [0.19, rgb(213, 214, 212)], // white
  [0.05, rgb(204, 201, 192)], // pearl
  [0.2, rgb(17, 18, 20)], // black
  [0.09, rgb(73, 77, 81)], // grey
  [0.07, rgb(98, 101, 103)],
  [0.05, rgb(52, 56, 62)],
  [0.1, rgb(166, 169, 171)], // silver
  [0.035, rgb(143, 146, 148)],
  [0.04, rgb(27, 43, 77)], // blue
  [0.03, rgb(40, 73, 120)],
  [0.018, rgb(84, 114, 146)],
  [0.045, rgb(116, 18, 22)], // red
  [0.03, rgb(150, 24, 26)],
  [0.012, rgb(82, 17, 24)],
  [0.018, rgb(148, 132, 108)], // beige and brown
  [0.01, rgb(74, 56, 43)],
  [0.012, rgb(35, 58, 48)], // green
  [0.005, rgb(196, 86, 24)], // orange
  [0.005, rgb(201, 170, 44)], // yellow
]
/** Work trucks and vans are white, now and then the colour of the company. */
const WORK: readonly Tone[] = [
  [0.78, rgb(210, 211, 208)],
  [0.07, rgb(160, 163, 165)],
  [0.05, rgb(33, 51, 92)],
  [0.04, rgb(140, 24, 26)],
  [0.03, rgb(24, 25, 27)],
  [0.03, rgb(204, 168, 52)],
]
const TRACTORS: readonly Tone[] = [
  [0.44, rgb(210, 211, 208)],
  [0.14, rgb(124, 20, 24)],
  [0.14, rgb(28, 46, 92)],
  [0.1, rgb(22, 23, 25)],
  [0.07, rgb(150, 153, 156)],
  [0.05, rgb(38, 76, 58)],
  [0.06, rgb(196, 92, 30)],
]
const TRAILERS: readonly Tone[] = [
  [0.84, rgb(206, 207, 204)],
  [0.05, rgb(178, 181, 183)],
  [0.04, rgb(46, 74, 130)],
  [0.04, rgb(190, 152, 40)],
  [0.03, rgb(132, 30, 28)],
]
const BOXES: readonly Tone[] = [
  [0.22, rgb(120, 48, 36)],
  [0.18, rgb(38, 66, 108)],
  [0.14, rgb(196, 198, 196)],
  [0.14, rgb(150, 74, 34)],
  [0.12, rgb(44, 88, 82)],
  [0.1, rgb(90, 94, 98)],
  [0.1, rgb(186, 60, 104)],
]
const BIKES: readonly Tone[] = [
  [0.5, rgb(18, 18, 20)],
  [0.2, rgb(120, 20, 22)],
  [0.15, rgb(30, 48, 96)],
  [0.15, rgb(150, 152, 154)],
]

function choose(from: readonly Tone[], x: number): number {
  let sum = 0
  for (const [w] of from) sum += w
  let y = x * sum
  for (const [w, c] of from) if ((y -= w) < 0) return c
  return from[0]![1]
}

const FIXED = new Map<number, number>([
  [MODEL.police, rgb(212, 213, 212)],
  [MODEL.ambulance, rgb(214, 214, 212)],
  [MODEL.parcel, rgb(216, 216, 213)],
  [MODEL.schoolbus, rgb(222, 146, 20)],
  [MODEL.citybus, rgb(212, 213, 211)],
  [MODEL.carriage, rgb(236, 233, 226)],
  [MODEL.pedicab, rgb(118, 24, 27)],
])

/** Paint of a vehicle as 24 bits of sRGB, always the same for the same model and number between 0 and 1. */
export function paintOf(model: number, x: number): number {
  const c = FIXED.get(model)
  if (c !== undefined) return c
  if (model === MODEL.tractor) return choose(TRACTORS, x)
  if (model === MODEL.container) return choose(BOXES, x)
  if (model >= MODEL.dryvan && model <= MODEL.tank) return choose(TRAILERS, x)
  if (model === MODEL.worktruck || model === MODEL.van || model === MODEL.boxtruck || model === MODEL.dump) return choose(WORK, x)
  if (model === MODEL.motorcycle) return choose(BIKES, x)
  // Vans of families are rarely black, small trucks often white
  return choose(CARS, x)
}

/** What people call the colour, for the line under the pointer. */
export function colorName(c: number): string {
  const r = c & 255
  const g = (c >> 8) & 255
  const b = c >> 16
  const most = Math.max(r, g, b)
  const least = Math.min(r, g, b)
  if (most - least < 26) return most > 200 ? 'White' : most > 130 ? 'Silver' : most > 45 ? 'Gray' : 'Black'
  if (r === most) return g > r * 0.75 ? (r > 180 ? 'Yellow' : 'Beige') : g > r * 0.42 ? (r > 150 ? 'Orange' : 'Brown') : 'Red'
  return b === most ? 'Blue' : 'Green'
}
