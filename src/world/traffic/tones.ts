/** Colours of all models in one table, so that a vehicle keeps its paint when a box takes the place of its body. */
import { DataTexture, NearestFilter, RGBAFormat, UnsignedByteType } from 'three'
import { KIND, make } from './fleet'
import { paintOf } from './paint'

/** Colours for each model. */
export const TONES = 64

export class Tones {
  readonly paints: Uint32Array
  /** What a parked car is, for a number from 0 to 63. */
  readonly cars: Uint8Array
  /** One row for each model; the fourth number of the first row holds `cars`. */
  readonly texture: DataTexture

  constructor(models: number) {
    this.paints = new Uint32Array(models * TONES)
    this.cars = Uint8Array.from({ length: TONES }, (_, i) => make(KIND.car, (i + 0.5) / TONES).model)
    const data = new Uint8Array(models * TONES * 4)
    for (let m = 0; m < models; m++) {
      for (let i = 0; i < TONES; i++) {
        const c = paintOf(m, (i + 0.5) / TONES)
        this.paints[m * TONES + i] = c
        data.set([c & 255, (c >> 8) & 255, c >> 16, m === 0 ? this.cars[i]! : 255], (m * TONES + i) * 4)
      }
    }
    this.texture = new DataTexture(data, TONES, models, RGBAFormat, UnsignedByteType)
    this.texture.minFilter = this.texture.magFilter = NearestFilter
    this.texture.needsUpdate = true
  }
}
