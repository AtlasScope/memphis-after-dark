/** Destination signs of the buses: amber dots, sixteen high, the number of the line large on the left and two rows of text. */
import { ClampToEdgeWrapping, DataTexture, LinearFilter, LinearMipmapLinearFilter, RedFormat, UnsignedByteType } from 'three'

/** Dots of a sign. The shader (traffic.body.frag.glsl) knows the same numbers. */
export const SIGN = { width: 144, height: 16 } as const

/** Letters five dots wide and seven high, one number per row. */
const FONT: Record<string, readonly number[]> = {
  A: [14, 17, 17, 31, 17, 17, 17],
  B: [30, 17, 17, 30, 17, 17, 30],
  C: [14, 17, 16, 16, 16, 17, 14],
  D: [30, 17, 17, 17, 17, 17, 30],
  E: [31, 16, 16, 30, 16, 16, 31],
  F: [31, 16, 16, 30, 16, 16, 16],
  G: [14, 17, 16, 23, 17, 17, 15],
  H: [17, 17, 17, 31, 17, 17, 17],
  I: [14, 4, 4, 4, 4, 4, 14],
  J: [7, 2, 2, 2, 2, 18, 12],
  K: [17, 18, 20, 24, 20, 18, 17],
  L: [16, 16, 16, 16, 16, 16, 31],
  M: [17, 27, 21, 21, 17, 17, 17],
  N: [17, 17, 25, 21, 19, 17, 17],
  O: [14, 17, 17, 17, 17, 17, 14],
  P: [30, 17, 17, 30, 16, 16, 16],
  Q: [14, 17, 17, 17, 21, 18, 13],
  R: [30, 17, 17, 30, 20, 18, 17],
  S: [15, 16, 16, 14, 1, 1, 30],
  T: [31, 4, 4, 4, 4, 4, 4],
  U: [17, 17, 17, 17, 17, 17, 14],
  V: [17, 17, 17, 17, 17, 10, 4],
  W: [17, 17, 17, 21, 21, 21, 10],
  X: [17, 17, 10, 4, 10, 17, 17],
  Y: [17, 17, 10, 4, 4, 4, 4],
  Z: [31, 1, 2, 4, 8, 16, 31],
  0: [14, 17, 17, 17, 17, 17, 14],
  1: [4, 12, 4, 4, 4, 4, 14],
  2: [14, 17, 1, 2, 4, 8, 31],
  3: [31, 2, 4, 2, 1, 17, 14],
  4: [2, 6, 10, 18, 31, 2, 2],
  5: [31, 16, 30, 1, 1, 17, 14],
  6: [6, 8, 16, 30, 17, 17, 14],
  7: [31, 1, 2, 4, 8, 8, 8],
  8: [14, 17, 17, 14, 17, 17, 14],
  9: [14, 17, 17, 15, 1, 2, 12],
  '&': [12, 18, 20, 8, 21, 18, 13],
  '-': [0, 0, 0, 31, 0, 0, 0],
  '.': [0, 0, 0, 0, 0, 12, 12],
  "'": [12, 4, 8, 0, 0, 0, 0],
  '@': [14, 17, 1, 13, 21, 21, 14],
}

const LETTER = 6

/** Cuts a text into one or two rows of at most `most` letters. */
export function rows(text: string, most: number): string[] {
  const words = text.toUpperCase().split(' ').filter(Boolean)
  const out = ['']
  for (const w of words) {
    const line = out[out.length - 1]!
    if (line && line.length + 1 + w.length > most) out.push(w)
    else out[out.length - 1] = line ? `${line} ${w}` : w
  }
  return out.slice(0, 2).map((s) => s.slice(0, most))
}

/** One texture with a row of signs, each a number and a text. */
export function signTexture(signs: readonly (readonly [number: string, text: string])[]): DataTexture {
  const { width, height } = SIGN
  const data = new Uint8Array(width * height * signs.length)
  signs.forEach(([number, text], k) => {
    const dot = (x: number, y: number): void => {
      // Row 0 of a texture is its lower edge
      if (x >= 0 && x < width && y >= 0 && y < height) data[(k * height + y) * width + x] = 255
    }
    const write = (s: string, x: number, y: number, big: number): void => {
      for (const c of s) {
        FONT[c]?.forEach((bits, r) => {
          for (let i = 0; i < 5; i++) if (bits & (16 >> i)) for (let a = 0; a < big; a++) for (let b = 0; b < big; b++) dot(x + i * big + a, y + r * big + b)
        })
        x += LETTER * big
      }
    }
    write(number, 1, 1, 2)
    const from = 1 + number.length * LETTER * 2 + 4
    const lines = rows(text, Math.floor((width - from) / LETTER))
    lines.forEach((s, i) => write(s, from + Math.floor((width - from - s.length * LETTER) / 2), lines.length === 1 ? 5 : 1 + i * 8, 1))
  })
  const t = new DataTexture(data, width, height * signs.length, RedFormat, UnsignedByteType)
  t.magFilter = LinearFilter
  t.minFilter = LinearMipmapLinearFilter
  t.generateMipmaps = true
  t.wrapS = t.wrapT = ClampToEdgeWrapping
  t.needsUpdate = true
  return t
}
