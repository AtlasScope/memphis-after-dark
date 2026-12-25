/** Every colour that a person can wear or have. The page makes one row of texels of it, the worker picks from it. */

/** sRGB as painters write it, 0 to 255. */
type Paint = readonly [r: number, g: number, b: number]

/** From very dark to very light. Measured skin reflects between 4 and 45 percent of the light (Fitzpatrick VI to I). */
const SKIN: Paint[] = [
  [62, 40, 31],
  [74, 47, 35],
  [87, 56, 41],
  [100, 65, 46],
  [113, 74, 53],
  [128, 86, 61],
  [144, 99, 71],
  [161, 113, 82],
  [178, 130, 98],
  [196, 150, 118],
  [210, 168, 138],
  [221, 184, 157],
]
/** Black, dark and light browns, grey, white, and what the hairdresser sells: copper, blond, wine. */
const HAIR: Paint[] = [
  [27, 23, 22],
  [34, 27, 24],
  [48, 35, 28],
  [72, 50, 36],
  [104, 74, 48],
  [150, 114, 72],
  [104, 100, 97],
  [168, 164, 158],
  [128, 66, 34],
  [176, 138, 84],
  [92, 30, 34],
]
/** Clothes as they hang in American wardrobes: more than half black, white, grey and blue. */
const CLOTH: Paint[] = [
  [24, 24, 27], // black
  [38, 38, 42],
  [56, 57, 61], // charcoal
  [92, 93, 96],
  [140, 141, 142], // heather grey
  [186, 185, 181],
  [226, 224, 218], // white
  [214, 204, 184], // cream
  [27, 34, 56], // navy
  [38, 54, 92],
  [58, 86, 130],
  [106, 138, 172], // light blue
  [148, 176, 198],
  [98, 24, 32], // maroon
  [158, 32, 38], // red
  [186, 62, 48],
  [206, 104, 52], // orange
  [212, 160, 62], // mustard
  [232, 200, 104],
  [44, 62, 46], // forest
  [82, 92, 62], // olive
  [118, 140, 108],
  [28, 96, 100], // teal
  [72, 148, 152],
  [70, 44, 88], // purple
  [128, 98, 158],
  [186, 92, 124], // rose
  [222, 164, 176],
  [96, 72, 54], // brown
  [142, 108, 76], // camel
  [182, 158, 126], // khaki
  [204, 188, 160],
  [16, 58, 84],
  [94, 118, 168], // the pale blue of the basketball team
]
/** Raw, dark, washed, light and black denim. */
const DENIM: Paint[] = [
  [36, 43, 64],
  [50, 64, 92],
  [72, 92, 122],
  [112, 134, 158],
  [34, 35, 40],
]
const LEATHER: Paint[] = [
  [28, 24, 22],
  [58, 38, 27],
  [104, 68, 42],
  [150, 108, 70],
]
const TRAINER: Paint[] = [
  [222, 221, 216],
  [40, 40, 43],
  [128, 129, 131],
  [150, 40, 42],
  [44, 62, 104],
]
/** Dogs. */
const FUR: Paint[] = [
  [38, 33, 30],
  [52, 40, 32],
  [96, 64, 41],
  [128, 88, 54],
  [156, 120, 80],
  [98, 90, 82],
  [186, 166, 136],
]

export const TABLES = { skin: SKIN, hair: HAIR, cloth: CLOTH, denim: DENIM, leather: LEATHER, trainer: TRAINER, fur: FUR }
export const ROUGH = { skin: 0.5, hair: 0.6, cloth: 0.92, denim: 0.9, leather: 0.45, trainer: 0.7, fur: 0.8 }
export type Shade = keyof typeof TABLES

/** Where each table begins in the row. */
export const FROM = {} as Record<Shade, number>
export const HOW_MANY = {} as Record<Shade, number>
let total = 0
for (const [name, list] of Object.entries(TABLES)) {
  FROM[name as Shade] = total
  HOW_MANY[name as Shade] = list.length
  total += list.length
}
/** Colours in all. */
export const TONES = total
