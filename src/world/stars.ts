import { LinearFilter, NoColorSpace, RepeatWrapping, TextureLoader } from 'three'
import type { Sky } from '../render/Sky'

/** Loads the star catalogue and the lunar map. */
export async function loadNightSky(sky: Sky, base: string): Promise<void> {
  const [buf, moon] = await Promise.all([fetch(`${base}data/sky/stars.bin`).then((r) => r.arrayBuffer()), new TextureLoader().loadAsync(`${base}data/sky/moon.webp`)])
  const n = Math.floor(buf.byteLength / 9)
  const i16 = new Int16Array(buf, 0, n * 4)
  const bv = new Uint8Array(buf, n * 8, n)
  const dirMag = new Float32Array(n * 4)
  const color = new Float32Array(n * 3)
  for (let i = 0; i < n; i++) {
    dirMag[i * 4] = i16[i * 4]! / 32767
    dirMag[i * 4 + 1] = i16[i * 4 + 1]! / 32767
    dirMag[i * 4 + 2] = i16[i * 4 + 2]! / 32767
    dirMag[i * 4 + 3] = i16[i * 4 + 3]! / 1000
    // B-V to a gentle colour: blue-white through white to orange.
    const c = (bv[i]! / 255) * 2.4 - 0.4
    const t = Math.min(1, Math.max(0, (c + 0.2) / 1.8))
    color[i * 3] = 0.72 + 0.5 * t
    color[i * 3 + 1] = 0.86 + 0.16 * Math.sin(t * Math.PI) - 0.1 * t
    color[i * 3 + 2] = 1.25 - 0.8 * t
  }
  sky.setStars(dirMag, color)
  moon.colorSpace = NoColorSpace
  moon.wrapS = RepeatWrapping
  moon.minFilter = LinearFilter
  moon.generateMipmaps = false
  sky.uniforms.tMoon.value = moon
}
