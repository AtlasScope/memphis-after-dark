/**
 * What a towboat pushes, barge by barge. The recording gives rows and strings at best; which barges are covered, open, loaded
 * or empty, their paint and their draft are drawn from the measured mix at Memphis with the boat's own seed, so the same boat
 * always has the same tow.
 */
import { hash01 } from '../core/random'
import { seedOf, waterClass, type BargeKind, type RawVessel } from './river'

/** Length and width of one barge with the gap to the next (measured in aerial photographs), metres. */
export const PITCH: Record<BargeKind, [number, number]> = { hopper: [60.1, 10.82], tank: [91.5, 16.62], deck: [59.9, 10.82] }
export const DEPTH: Record<BargeKind, number> = { hopper: 3.66, tank: 3.96, deck: 2.75 }

export type Cargo = 'covered' | 'coal' | 'stone' | 'sand' | 'open' | 'tank' | 'deck' | 'crane'

export interface Barge {
  kind: BargeKind
  cargo: Cargo
  /** Middle of the barge ahead of and to starboard of the middle of the boat, metres. */
  ahead: number
  right: number
  /** Raked at the front, at the back, or square at both ends. */
  rake: 'bow' | 'stern' | 'none'
  loaded: boolean
  draft: number
  /** Lean and trim, radians. */
  roll: number
  pitch: number
  /** Row of the paint table within the kind, 0..1. */
  paint: number
  seed: number
  row: number
  column: number
}

export interface Tow {
  barges: Barge[]
  rows: number
  abreast: number
  /** From the boat's middle to the head of the tow. */
  reach: number
  width: number
  tons: number
  /** Corner barges that are missing, added up: 1 and 2 at the head, 4 and 8 beside the boat, port before starboard. */
  gaps: number
}

/** Short tons in a loaded barge: about 200 for each foot of draft in a dry cargo barge, twice that in a tank barge. */
const tonsOf = (kind: BargeKind, draft: number): number => (kind === 'tank' ? 380 : 200) * (draft / 0.3048 - 2) * (kind === 'deck' ? 0.7 : 1)

/** Draft of a loaded dry cargo barge: owners load for the depth the channel has. */
export const loadedDraft = (stage: number): number => (stage < -3 ? 2.7 : stage > 25 ? 3.25 : 3.0)

export function buildTow(raw: RawVessel, k: number, boatLength: number, stage: number): Tow | null {
  if (!raw.tow) return null
  const seed = seedOf(raw, k)
  const { barge } = raw.tow
  let { rows, abreast } = raw.tow
  // In extreme low water no more than five by five are allowed and most tows are smaller (the 2022 and 2023 low waters).
  if (waterClass(stage) === 'low' && rows * abreast > 25) [rows, abreast] = [Math.min(rows, 5), Math.min(abreast, 5)]
  const [long, wide] = PITCH[barge]
  const start = boatLength / 2 + 0.5
  const down = raw.way < 0
  // Grain and coal go down, fertiliser, salt, steel and empties come up.
  const fullShare = raw.way === 0 ? 0.55 : down ? 0.88 : 0.42
  const openShare = down ? 0.16 : 0.24
  const barges: Barge[] = []
  let tons = 0
  let gaps = 0
  const roll = (a: number, b = 0) => hash01(seed, 40 + a, b)
  for (let row = 0; row < rows; row++) {
    // Strings of empties and loads are kept together; corners of the first and last row are often missing.
    const missing =
      barge === 'hopper' && rows > 2 && abreast > 2 && ((row === rows - 1 && roll(1) < 0.3) || (row === 0 && roll(2) < 0.25)) ? (roll(3, row) < 0.5 ? 0 : abreast - 1) : -1
    if (missing >= 0) gaps += (row === 0 ? 4 : 1) * (missing ? 2 : 1)
    for (let column = 0; column < abreast; column++) {
      if (column === missing) continue
      const id = row * 16 + column
      const s = hash01(seed, 7, id)
      const block = hash01(seed, 9, column) * 0.65 + hash01(seed, 11, id) * 0.35
      const loaded = barge === 'deck' ? true : barge === 'tank' ? roll(5) < (down ? 0.85 : 0.5) : block < fullShare
      let cargo: Cargo = 'covered'
      if (barge === 'tank') cargo = 'tank'
      else if (barge === 'deck') cargo = hash01(seed, 13, id) < 0.22 ? 'crane' : hash01(seed, 13, id) < 0.6 ? 'stone' : 'deck'
      else if (hash01(seed, 15, column) * 0.7 + hash01(seed, 17, id) * 0.3 < openShare) cargo = !loaded ? 'open' : down ? 'coal' : hash01(seed, 19, column) < 0.5 ? 'stone' : 'sand'
      const full = barge === 'tank' ? 2.95 : barge === 'deck' ? 1.55 : loadedDraft(stage)
      const draft = loaded ? full + (s - 0.5) * 0.28 : 0.58 + s * 0.14
      if (loaded) tons += tonsOf(barge, draft)
      barges.push({
        kind: barge,
        cargo,
        ahead: start + (row + 0.5) * long + (hash01(seed, 21, id) - 0.5) * 0.25,
        right: (column - (abreast - 1) / 2) * wide + (hash01(seed, 23, id) - 0.5) * 0.06,
        rake:
          row === rows - 1
            ? 'bow'
            : row === 0 && rows > 1
              ? hash01(seed, 25, id) < 0.6
                ? 'stern'
                : 'none'
              : hash01(seed, 27, id) < 0.4
                ? 'bow'
                : hash01(seed, 27, id) < 0.6
                  ? 'stern'
                  : 'none',
        loaded,
        draft,
        roll: (hash01(seed, 29, id) - 0.5) * 0.008,
        pitch: (hash01(seed, 31, id) - 0.5) * 0.004,
        paint: hash01(seed, 33, id),
        seed: hash01(seed, 35, id),
        row,
        column,
      })
    }
  }
  return { barges, rows, abreast, reach: start + rows * long, width: abreast * wide, tons: Math.round(tons / 100) * 100, gaps }
}

const WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine']
/** A number of barges as people write it. */
export const count = (n: number): string => WORDS[n] ?? String(n)
