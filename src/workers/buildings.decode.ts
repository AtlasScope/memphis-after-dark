/** Reads building tiles written by pipeline/building_format.py. Runs in workers, and in Node for tests. */

export const STEP = 0.05
export const HEIGHT_OFFSET = -40
export const HEIGHT_SCALE = 0.02
export const FIRST_YEAR = 1800

export const enum Form {
  Blocks,
  Parts,
  Tank,
}
export const enum Flag {
  Measured = 4,
  ExactYear = 8,
  Named = 16,
  Generator = 32,
  OldTown = 64,
  Fine = 128,
}
/** What a wall looks at. */
export const enum Role {
  Inner,
  Front,
  Street,
  Yard,
  Alley,
  Party,
  Hidden,
}
export const enum BlockRole {
  Body,
  Porch,
  Dormer,
  Carport,
}
export const enum Roof {
  GableU,
  GableV,
  ShedU0,
  ShedU1,
  ShedV0,
  ShedV1,
  Flat,
  Round,
}
export const enum UnitKind {
  Box,
  Drum,
  Chimney,
  Spire,
  Dome,
  Penthouse,
  Mast,
}

export interface BuildingTile {
  count: number
  palette: Uint8Array
  /** Origin of each building's frame, in steps of the tile's own grid. */
  cx: Uint16Array
  cy: Uint16Array
  base: Uint16Array // STEP above HEIGHT_OFFSET
  floor0: Uint8Array // entrance above base, decimetres
  angle: Uint16Array // quarter turn / 65535
  form: Uint8Array // Form | Flag
  pieces: Uint8Array
  units: Uint8Array
  kind: Uint8Array
  use: Uint8Array
  wall: Uint8Array
  trim: Uint8Array
  accent: Uint8Array
  mats: Uint8Array
  roofR: Uint8Array
  roofG: Uint8Array
  roofB: Uint8Array
  year: Uint8Array
  floorH: Uint8Array
  groundH: Uint8Array
  front: Uint8Array
  tiltU: Int8Array
  tiltV: Int8Array
  cell: Uint8Array
  // Rectangles
  bu: Int16Array
  bv: Int16Array
  hu: Uint16Array
  hv: Uint16Array
  bForm: Uint8Array
  eave: Uint16Array
  slope: Uint8Array
  // Polygons
  pRings: Uint8Array
  pz: Int16Array
  pb: Int8Array
  pc: Int8Array
  lip: Uint8Array
  ringSize: Uint16Array
  u: Int16Array
  v: Int16Array
  role: Uint8Array
  gnd: Uint8Array
  // Things on roofs
  qu: Int16Array
  qv: Int16Array
  qz: Uint16Array
  qhu: Uint8Array
  qhv: Uint8Array
  qh: Uint8Array
  qKind: Uint8Array
  // Studied buildings
  xAt: Uint16Array
  xBay: Uint8Array
  xW: Uint8Array
  xH: Uint8Array
  xWindow: Uint8Array
  xFrame: Uint8Array
  xGlass: Uint8Array
  xStreet: Uint8Array
  xNight: Uint8Array
  /** First piece, unit, ring and corner of each building or part; one longer than the list. */
  firstBlock: Uint32Array
  firstPart: Uint32Array
  firstUnit: Uint32Array
  firstRing: Uint32Array
  firstCorner: Uint32Array
}

class Reader {
  at = 0
  constructor(private bytes: Uint8Array) {}
  u8(n: number): Uint8Array {
    const a = this.bytes.slice(this.at, this.at + n)
    this.at += n
    return a
  }
  i8(n: number): Int8Array {
    return new Int8Array(this.u8(n).buffer)
  }
  /** Low bytes first, then high bytes. */
  u16(n: number): Uint16Array {
    const out = new Uint16Array(n)
    for (let i = 0; i < n; i++) out[i] = this.bytes[this.at + i]! | (this.bytes[this.at + n + i]! << 8)
    this.at += 2 * n
    return out
  }
  /** Signed, zig-zag coded. */
  zig(n: number): Int16Array {
    const out = new Int16Array(n)
    for (let i = 0; i < n; i++) {
      const u = this.bytes[this.at + i]! | (this.bytes[this.at + n + i]! << 8)
      out[i] = (u >>> 1) ^ -(u & 1)
    }
    this.at += 2 * n
    return out
  }
  /** Steps from one value to the next, zig-zag coded. */
  delta(n: number): Uint16Array {
    const out = new Uint16Array(n)
    let v = 0
    for (let i = 0; i < n; i++) {
      const u = this.bytes[this.at + i]! | (this.bytes[this.at + n + i]! << 8)
      v = (v + ((u >>> 1) ^ -(u & 1))) & 0xffff
      out[i] = v
    }
    this.at += 2 * n
    return out
  }
}

function starts(size: ArrayLike<number>, n: number, only?: (i: number) => boolean): Uint32Array {
  const out = new Uint32Array(n + 1)
  let k = 0
  for (let i = 0; i < n; i++) {
    out[i] = k
    if (!only || only(i)) k += size[i]!
  }
  out[n] = k
  return out
}

export function decodeBuildings(buffer: ArrayBuffer): BuildingTile {
  const head = new Uint32Array(buffer.slice(0, 36))
  if (head[0] !== 0x32444c42) throw new Error('Not a building tile')
  const [, n, blocks, parts, rings, corners, units, extras, colours] = head as unknown as number[] as [number, number, number, number, number, number, number, number, number]
  const r = new Reader(new Uint8Array(buffer))
  r.at = 36
  const palette = r.u8(colours * 3)
  const t = {
    count: n,
    palette,
    cx: r.delta(n),
    cy: r.delta(n),
    base: r.delta(n),
    floor0: r.u8(n),
    angle: r.u16(n),
    form: r.u8(n),
    pieces: r.u8(n),
    units: r.u8(n),
    kind: r.u8(n),
    use: r.u8(n),
    wall: r.u8(n),
    trim: r.u8(n),
    accent: r.u8(n),
    mats: r.u8(n),
    roofR: r.u8(n),
    roofG: r.u8(n),
    roofB: r.u8(n),
    year: r.u8(n),
    floorH: r.u8(n),
    groundH: r.u8(n),
    front: r.u8(n),
    tiltU: r.i8(n),
    tiltV: r.i8(n),
    cell: r.u8(n),
    bu: r.zig(blocks),
    bv: r.zig(blocks),
    hu: r.u16(blocks),
    hv: r.u16(blocks),
    bForm: r.u8(blocks),
    eave: r.u16(blocks),
    slope: r.u8(blocks),
    pRings: r.u8(parts),
    pz: r.zig(parts),
    pb: r.i8(parts),
    pc: r.i8(parts),
    lip: r.u8(parts),
    ringSize: r.u16(rings),
    u: new Int16Array(r.delta(corners).buffer),
    v: new Int16Array(r.delta(corners).buffer),
    role: r.u8(corners),
    gnd: r.u8(corners),
    qu: r.zig(units),
    qv: r.zig(units),
    qz: r.u16(units),
    qhu: r.u8(units),
    qhv: r.u8(units),
    qh: r.u8(units),
    qKind: r.u8(units),
    xAt: r.u16(extras),
    xBay: r.u8(extras),
    xW: r.u8(extras),
    xH: r.u8(extras),
    xWindow: r.u8(extras),
    xFrame: r.u8(extras),
    xGlass: r.u8(extras),
    xStreet: r.u8(extras),
    xNight: r.u8(extras),
  }
  if (r.at !== buffer.byteLength) throw new Error(`Building tile has ${buffer.byteLength - r.at} bytes left over`)
  return {
    ...t,
    firstBlock: starts(t.pieces, n, (i) => (t.form[i]! & 3) !== Form.Parts),
    firstPart: starts(t.pieces, n, (i) => (t.form[i]! & 3) === Form.Parts),
    firstUnit: starts(t.units, n),
    firstRing: starts(t.pRings, parts),
    firstCorner: starts(t.ringSize, rings),
  }
}

/** Every array of a tile, for handing them from the worker to the page without copying. */
export function buffersOf(tile: object): ArrayBuffer[] {
  return Object.values(tile)
    .filter((v): v is Uint8Array => ArrayBuffer.isView(v))
    .map((v) => v.buffer as ArrayBuffer)
}
