/**
 * Heights of the ground around the viewer, how wooded it is and where it is paved, as a small texture that wraps round, so
 * that shaders can stand things on it.
 */
import { DataTexture, FloatType, NearestFilter, RGBAFormat } from 'three'
import { SURFACE } from '../workers/roads.decode'

export type HeightAt = (east: number, north: number) => number
/** Calls back for each triangle of street around a place: what it is made of, then east and north of its corners. */
export type EachSurface = (east: number, north: number, reach: number, visit: (kind: number, ax: number, ay: number, bx: number, by: number, cx: number, cy: number) => void) => void

/** A piece of ground and the holes in it: rings of corners, east and north by turns. */
export type Outline = number[][]

/** Cells along each side. Shaders find a cell by its number modulo this. */
export const SIDE = 64
/** Cells to each side over which the share of ground under crowns is averaged: a wood fills them, a street tree does not. */
const AROUND = 7
/** Pavement is known for so many squares along each side of a cell: the strip of grass beside a kerb is narrower than a cell. */
const FINE = 4

export class LandWindow {
  /** Height of the ground, share of the land around that is under crowns, one bit for every paved square of the cell. */
  private data = new Float32Array(SIDE * SIDE * 4)
  readonly texture = new DataTexture(this.data, SIDE, SIDE, RGBAFormat, FloatType)
  /** Which cell of the city each texel holds. */
  private held = new Int32Array(SIDE * SIDE * 2).fill(1 << 30)
  private next = 0
  private crowns = new Uint8Array(SIDE * SIDE)
  private sums = new Uint32Array((SIDE + 1) * (SIDE + 1))
  private paved = new Uint16Array(SIDE * SIDE)

  /** `cell`: metres from one height to the next. `again`: how many are read once more in every frame. */
  constructor(
    readonly cell: number,
    private again: number,
  ) {
    this.texture.minFilter = this.texture.magFilter = NearestFilter
  }

  update(x: number, z: number, heightAt: HeightAt, all: boolean): void {
    const x0 = Math.floor(x / this.cell) - SIDE / 2
    const z0 = Math.floor(z / this.cell) - SIDE / 2
    let changed = false
    for (let j = z0; j < z0 + SIDE; j++) {
      for (let i = x0; i < x0 + SIDE; i++) {
        const k = (j & (SIDE - 1)) * SIDE + (i & (SIDE - 1))
        if (!all && this.held[k * 2] === i && this.held[k * 2 + 1] === j) continue
        this.held[k * 2] = i
        this.held[k * 2 + 1] = j
        this.data[k * 4] = heightAt(i * this.cell, -j * this.cell)
        changed = true
      }
    }
    // The ground gets finer as its tiles arrive.
    for (let n = 0; n < this.again; n++) {
      const k = this.next
      this.next = (this.next + 1) % (SIDE * SIDE)
      const h = heightAt(this.held[k * 2]! * this.cell, -this.held[k * 2 + 1]! * this.cell)
      if (Math.abs(h - this.data[k * 4]!) < 0.005) continue
      this.data[k * 4] = h
      changed = true
    }
    if (changed) this.texture.needsUpdate = true
  }

  /** Share of the land around a place inside the window that lies under crowns, as wood() last found it. */
  woodAt(x: number, z: number): number {
    const j = Math.floor(z / this.cell) & (SIDE - 1)
    return this.data[(j * SIDE + (Math.floor(x / this.cell) & (SIDE - 1))) * 4 + 1]!
  }

  /** Marks what streets, walks and car parks cover, and what is `kept` as paving or mown lawn elsewhere, so that nothing grows out of it. */
  pave(x: number, z: number, eachSurface: EachSurface | undefined, kept: Iterable<Outline> = []): void {
    const { cell, paved, data } = this
    const side = SIDE * FINE
    const fine = cell / FINE
    const x0 = (Math.floor(x / cell) - SIDE / 2) * cell
    const z0 = (Math.floor(z / cell) - SIDE / 2) * cell
    paved.fill(0)
    const mark = (i: number, j: number) => {
      paved[Math.floor(j / FINE) * SIDE + Math.floor(i / FINE)]! |= 1 << ((j % FINE) * FINE + (i % FINE))
    }
    eachSurface?.(x, -z, (SIDE * cell) / 2, (kind, ax, ay, bx, by, cx, cy) => {
      if (kind === SURFACE.verge || kind === SURFACE.dirt) return
      // In squares from the corner of the window, rows going south.
      const [ai, bi, ci] = [(ax - x0) / fine - 0.5, (bx - x0) / fine - 0.5, (cx - x0) / fine - 0.5]
      const [aj, bj, cj] = [(-ay - z0) / fine - 0.5, (-by - z0) / fine - 0.5, (-cy - z0) / fine - 0.5]
      const area = (bi - ai) * (cj - aj) - (bj - aj) * (ci - ai)
      if (Math.abs(area) < 1e-6) return
      const sign = Math.sign(area)
      const last = Math.min(side - 1, Math.max(ai, bi, ci))
      for (let j = Math.max(0, Math.ceil(Math.min(aj, bj, cj))); j <= Math.min(side - 1, Math.max(aj, bj, cj)); j++) {
        for (let i = Math.max(0, Math.ceil(Math.min(ai, bi, ci))); i <= last; i++) {
          const inside =
            ((bi - ai) * (j - aj) - (bj - aj) * (i - ai)) * sign >= 0 && ((ci - bi) * (j - bj) - (cj - bj) * (i - bi)) * sign >= 0 && ((ai - ci) * (j - cj) - (aj - cj) * (i - ci)) * sign >= 0
          if (inside) mark(i, j)
        }
      }
    })
    // Row by row: an outline lies between every other pair of places where its edges cross the row.
    for (const rings of kept) {
      for (let j = 0; j < side; j++) {
        const n = -(z0 + (j + 0.5) * fine)
        const cuts: number[] = []
        for (const r of rings) {
          for (let b = 0, a = r.length - 2; b < r.length; a = b, b += 2) {
            const [an, bn] = [r[a + 1]!, r[b + 1]!]
            if (an > n !== bn > n) cuts.push((r[a]! + ((n - an) / (bn - an)) * (r[b]! - r[a]!) - x0) / fine - 0.5)
          }
        }
        cuts.sort((a, b) => a - b)
        for (let k = 1; k < cuts.length; k += 2) for (let i = Math.max(0, Math.ceil(cuts[k - 1]!)); i <= Math.min(side - 1, cuts[k]!); i++) mark(i, j)
      }
    }
    const i0 = x0 / cell
    const j0 = z0 / cell
    for (let j = 0; j < SIDE; j++) {
      for (let i = 0; i < SIDE; i++) data[(((j + j0) & (SIDE - 1)) * SIDE + ((i + i0) & (SIDE - 1))) * 4 + 2] = paved[j * SIDE + i]!
    }
    this.texture.needsUpdate = true
  }

  /** Works out where woods are from `count` trees in the table of Trees.ts: x and z in `place`, crown radius in `records`. */
  wood(x: number, z: number, list: Uint32Array, count: number, place: Float32Array, records: Uint32Array): void {
    const { cell, crowns, sums, data } = this
    const x0 = Math.floor(x / cell) - SIDE / 2
    const z0 = Math.floor(z / cell) - SIDE / 2
    crowns.fill(0)
    for (let n = 0; n < count; n++) {
      const t = list[n]! * 4
      const r = ((records[t + 2]! >>> 24) * 0.2) / cell
      const cx = place[t]! / cell - x0
      const cz = place[t + 1]! / cell - z0
      for (let j = Math.max(0, Math.ceil(cz - r)); j <= Math.min(SIDE - 1, cz + r); j++) {
        for (let i = Math.max(0, Math.ceil(cx - r)); i <= Math.min(SIDE - 1, cx + r); i++) {
          if ((i - cx) ** 2 + (j - cz) ** 2 <= r * r) crowns[j * SIDE + i] = 1
        }
      }
    }
    const wide = SIDE + 1
    for (let j = 0; j < SIDE; j++) {
      for (let i = 0, row = 0; i < SIDE; i++) {
        row += crowns[j * SIDE + i]!
        sums[(j + 1) * wide + i + 1] = sums[j * wide + i + 1]! + row
      }
    }
    for (let j = 0; j < SIDE; j++) {
      const a = Math.max(0, j - AROUND) * wide
      const b = Math.min(SIDE, j + AROUND + 1) * wide
      for (let i = 0; i < SIDE; i++) {
        const l = Math.max(0, i - AROUND)
        const r = Math.min(SIDE, i + AROUND + 1)
        const k = ((j + z0) & (SIDE - 1)) * SIDE + ((i + x0) & (SIDE - 1))
        data[k * 4 + 1] = ((sums[b + r]! - sums[a + r]! - sums[b + l]! + sums[a + l]!) * wide) / ((b - a) * (r - l))
      }
    }
    this.texture.needsUpdate = true
  }
}
