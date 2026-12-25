/** The colours of people.tones.ts as one row of texels: reflectance, and how rough the surface is. */
import { DataTexture, FloatType, NearestFilter, RGBAFormat } from 'three'
import { ROUGH, TABLES, TONES, type Shade } from '../../workers/people.tones'

const linear = (v: number): number => {
  const x = v / 255
  return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4
}

export function palette(): DataTexture {
  const data = new Float32Array(TONES * 4)
  let o = 0
  for (const [name, list] of Object.entries(TABLES)) {
    for (const c of list) {
      for (const v of c) data[o++] = linear(v)
      data[o++] = ROUGH[name as Shade]
    }
  }
  const t = new DataTexture(data, TONES, 1, RGBAFormat, FloatType)
  t.minFilter = t.magFilter = NearestFilter
  t.needsUpdate = true
  return t
}
