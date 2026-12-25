/**
 * Lamps and the light they throw on the ground: unpacks the inventory and paints tiles of the light map.
 * Nothing here touches the page or WebGL, so that a worker and the tests can run it.
 */
import { clamp, lerp, smoothstep } from '../core/math'
import { hash01 } from '../core/random'

/** Tries a download three times: a phone on the move loses its connection now and then. */
export async function again<T>(what: () => Promise<T>, pause = 500): Promise<T> {
  for (let attempt = 1; ; attempt++) {
    try {
      return await what()
    } catch (e) {
      if (attempt === 3) throw e
      await new Promise((ok) => setTimeout(ok, pause * attempt))
    }
  }
}

/** One kind of lamp, as pipeline/lights.py describes it. */
export interface LampKind {
  name: string
  /** Light source above the ground and reach of the arm, metres. */
  h: number
  arm: number
  /** Pool on the ground in units of h: half width along the street, towards it, away from it, shift, steepness. */
  spread: [number, number, number, number, number]
  /** Thousands of lumens that reach the ground, before and after the change to LED. */
  klm: [number, number]
  /** Radius of the glowing part, metres. */
  size: number
  /** Who looks after it. Floodlights of the ballpark and the stadium burn on some evenings only; the police's lamps flash. */
  own: 'city' | 'private' | 'event' | 'stadium' | 'police'
  /** Channel of the light map: 0 street lamps, 1 white lamps of car parks and yards. */
  map: 0 | 1
  /** Candela per ground lumen straight down, at 65 degrees, level and upwards, for the old and the new lamp. */
  cd: [number[], number[]]
}

export interface LightInfo {
  glow: number[]
  /** Lux at full scale of the three light channels. */
  full: [number, number, number]
  /** Where the pool of a lamp ends, as the q of the formula in `poolOf`. */
  cut: number
  /** Stretches of interstate whose lamps are still sodium: east and north of both ends. */
  amber: [number, number, number, number][]
  kinds: LampKind[]
  /** Published tiles, level 6 at 2.5 m and level 4 at 10 m. */
  near: [number, number][]
  city: [number, number][]
}

export const CELL = 1280

export interface Lamps {
  count: number
  cells: { x: number; y: number; start: number; count: number }[]
  /** Foot of the post: east, north, height above gauge zero. */
  e: Float32Array
  n: Float32Array
  y: Float32Array
  kind: Uint8Array
  /** Direction of the arm, 256 steps per turn from east towards north. */
  az: Uint8Array
  /** Light as a share of the kind's, 64 = 1. */
  lum: Uint8Array
  /**
   * 1: post and light belong to a bridge, 2: on a wooden pole or, over pumps, with its own piece of roof, 4: still sodium
   * today, 8: post belongs to a model. 16 measured, 32 placed by rule.
   */
  flags: Uint8Array
  /** 0..1 per lamp: below the share given for a date the lamp is out of order. */
  luck: Float32Array
}

export function decodeLamps(raw: ArrayBuffer): Lamps {
  const v = new DataView(raw)
  if (v.getUint32(0, true) !== 0x31504d4c) throw new Error('not a lamp file')
  const nc = v.getUint32(4, true)
  const count = v.getUint32(8, true)
  const cells: Lamps['cells'] = []
  let at = 12
  let start = 0
  for (let i = 0; i < nc; i++, at += 8) {
    const c = { x: v.getInt16(at, true), y: v.getInt16(at + 2, true), start, count: v.getUint32(at + 4, true) }
    start += c.count
    cells.push(c)
  }
  const plane = (k: number) => new Uint8Array(raw, at + k * count, count)
  const [el, eh, nl, nh, bl, bh] = [plane(0), plane(1), plane(2), plane(3), plane(4), plane(5)]
  const e = new Float32Array(count)
  const n = new Float32Array(count)
  const y = new Float32Array(count)
  const luck = new Float32Array(count)
  let h = 0
  for (const c of cells) {
    for (let i = c.start; i < c.start + c.count; i++) {
      e[i] = c.x * CELL + (el[i]! + eh[i]! * 256) / 40
      n[i] = c.y * CELL + (nl[i]! + nh[i]! * 256) / 40
      h = (h + bl[i]! + bh[i]! * 256) & 0xffff
      y[i] = h / 100 - 40
      luck[i] = hash01(i, 77)
    }
  }
  return { count, cells, e, n, y, kind: plane(6), az: plane(7), lum: plane(8), flags: plane(9), luck }
}

/** How long a kind stays when lamps are thinned out in the distance, relative to its number. */
export const WEIGHT: Record<string, number> = { tower: 40, stadium: 40, skycop: 12, highmast: 10, yardmast: 9, billboard: 3, mast: 8, town: 5, highway: 1.7, arterial: 1.4, shoebox: 1.3, canopy: 1, cobra: 0.85, teardrop: 0.7, twin: 0.6, pendant: 0.5, acorn: 0.4, posttop: 0.4, yard: 0.7, works: 0.4, wallpack: 0.3, globe: 0.25, lantern: 0.25, path: 0.2 }

/** The lamps as their sprites need them, in each cell sorted by their place in the order of thinning. */
export interface Arranged {
  /** The light source: east, up, south. */
  heads: Float32Array
  /** Kind (128 more when still sodium), direction, light and place in the order of thinning (23 steps per doubling from 1/256). */
  bytes: Uint8Array
  place: Float32Array
  /** As in `Lamps`; 1 for lamps the city does not look after. */
  luck: Float32Array
  /** Lowest and highest corner of each cell. */
  boxes: Float32Array
}

export function arrangeLamps(lamps: Lamps, kinds: LampKind[]): Arranged {
  const { count, cells } = lamps
  const out: Arranged = { heads: new Float32Array(count * 3), bytes: new Uint8Array(count * 4), place: new Float32Array(count), luck: new Float32Array(count), boxes: new Float32Array(cells.length * 6) }
  const weight = kinds.map((k) => WEIGHT[k.name] ?? 1)
  cells.forEach((c, cell) => {
    // Place and number in one key, so that plain numbers can be sorted.
    const keys = new Float64Array(c.count)
    for (let i = 0; i < c.count; i++) {
      const place = Math.min(Math.max(hash01(c.start + i, 5) / weight[lamps.kind[c.start + i]!]!, 1 / 256), 7.9)
      keys[i] = Math.round(place * 1048576) * 65536 + i
    }
    keys.sort()
    const low = [Infinity, Infinity, Infinity]
    const high = [-Infinity, -Infinity, -Infinity]
    for (let i = 0; i < c.count; i++) {
      const j = c.start + (keys[i]! % 65536)
      const at = c.start + i
      const place = Math.floor(keys[i]! / 65536) / 1048576
      const k = kinds[lamps.kind[j]!]!
      const turn = (lamps.az[j]! / 128) * Math.PI
      const p = [lamps.e[j]! + Math.cos(turn) * k.arm, lamps.y[j]! + k.h, -(lamps.n[j]! + Math.sin(turn) * k.arm)]
      for (let q = 0; q < 3; q++) {
        out.heads[at * 3 + q] = p[q]!
        low[q] = Math.min(low[q]!, p[q]!)
        high[q] = Math.max(high[q]!, p[q]!)
      }
      out.place[at] = place
      // Lamps of bridges are drawn with their bridge; only the light on the deck comes from here.
      out.bytes.set([lamps.kind[j]! + (lamps.flags[j]! & 4 ? 128 : 0), lamps.az[j]!, lamps.flags[j]! & 1 ? 0 : lamps.lum[j]!, Math.round(23 * (Math.log2(place) + 8))], at * 4)
      out.luck[at] = k.own === 'city' ? lamps.luck[j]! : 1
    }
    out.boxes.set([...low, ...high], cell * 6)
  })
  return out
}

/** Share of the city's own lamps that had been changed to LED. Milestones as MLGW reported them. */
const CHANGED: [number, number][] = [
  [Date.UTC(2023, 0, 25), 0],
  [Date.UTC(2023, 2, 21), 0.03],
  [Date.UTC(2023, 9, 13), 0.65],
  [Date.UTC(2023, 11, 31), 1],
]

export function ledShare(ms: number): number {
  if (ms <= CHANGED[0]![0]) return 0
  for (let i = 1; i < CHANGED.length; i++) {
    const [t1, s1] = CHANGED[i]!
    const [t0, s0] = CHANGED[i - 1]!
    if (ms < t1) return s0 + ((s1 - s0) * (ms - t0)) / (t1 - t0)
  }
  return 1
}

/** Owners of car parks and yards changed theirs one by one. */
export function ledSharePrivate(ms: number): number {
  const year = 1970 + ms / 31556952000
  return Math.min(Math.max((year - 2010) / 19, 0), 0.9)
}

const fract = (x: number): number => x - Math.floor(x)

/** hash12() and vnoise() of mad_common.glsl. */
function hash12(x: number, y: number): number {
  let a = fract(x * 0.1031)
  let b = fract(y * 0.1031)
  let c = a
  const d = a * (b + 33.33) + b * (c + 33.33) + c * (a + 33.33)
  a += d
  b += d
  c += d
  return fract((a + b) * c)
}

function vnoise(x: number, y: number): number {
  const i = Math.floor(x)
  const j = Math.floor(y)
  const u = smoothstep(0, 1, x - i)
  const v = smoothstep(0, 1, y - j)
  return lerp(lerp(hash12(i, j), hash12(i + 1, j), u), lerp(hash12(i, j + 1), hash12(i + 1, j + 1), u), v)
}

/** yardAge() of mad_lightmap.glsl: 1 where the owner of a car park or yard has not changed to LED yet. `old` is the share of those. */
export function yardAge(east: number, north: number, old: number): number {
  if (old <= 0) return 0
  const edge = lerp(0.66 * Math.sqrt(old), 1 - 0.66 * Math.sqrt(1 - old), smoothstep(0.35, 0.65, old))
  const ramps = Math.max(Math.abs(east - 7900) / 1500, Math.abs(north + 10300) / 2200)
  return smoothstep(1, 1.1, ramps) * (1 - smoothstep(edge - 0.02, edge + 0.02, vnoise(east / 260 + 71.3, north / 260 + 71.3)))
}

type Colour = readonly [r: number, g: number, b: number]
const SODIUM: Colour = [1.95, 0.82, 0.12]
const WARM_LED: Colour = [1.14, 0.98, 0.72]
const mix3 = (a: Colour, b: Colour, t: number): Colour => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)]

/** Colour of the light in the glass of a lamp, as lamp.vert.glsl has it for the lamps far away. `led` and `old` are the shares of ledShare() and ledSharePrivate(). */
export function glassColour(kind: Pick<LampKind, 'own' | 'map'>, east: number, north: number, amber: boolean, order: number, led: number, old: number): Colour {
  const aged = kind.own === 'city' ? 0 : yardAge(east, north, old)
  if (kind.map === 1) {
    const hue = vnoise(east / 170 + 13.1, north / 170 + 13.1)
    const now = mix3([1.06, 0.99, 0.86], [0.96, 1, 1.12], smoothstep(0.25, 0.75, hue))
    return mix3(now, mix3(SODIUM, [0.93, 1.04, 0.92], smoothstep(0.48, 0.54, hue)), aged)
  }
  if (kind.own !== 'city') return mix3(WARM_LED, SODIUM, aged)
  // They were changed from west to east, more or less.
  return !amber && clamp((east + 14000) / 36000) * 0.8 + 0.2 * order <= led ? WARM_LED : SODIUM
}

/** Share of city lamps that do not burn. The council heard of 5,600 dark ones in October 2026. */
export function deadShare(ms: number): number {
  return ms > Date.UTC(2025, 5, 1) ? 0.07 : 0.02
}

/** Share of the camera boxes of the police that hang already. Memphis put them up from 2010 and counted 2,100 cameras in 2021. */
export function cameraShare(ms: number): number {
  return Math.min(Math.max((1970 + ms / 31556952000 - 2010) / 11, 0), 1)
}

export interface Pool {
  a: number
  b1: number
  b2: number
  v0: number
  p: number
  k0: number
  edge: number
}

/** Shape of the pool of one lamp; `blur` widens it by the size of a texel in lamp heights. Same as pool() in lightmap.py. */
export function poolOf(kind: LampKind, cut: number, blur = 0): Pool {
  const [sa, s1, s2, v0, p] = kind.spread
  const a = Math.hypot(sa, blur * 0.6)
  const b1 = Math.hypot(s1, blur * 0.6)
  const b2 = Math.hypot(s2, blur * 0.6)
  const edge = Math.pow(1 + cut, -p)
  const share = 1 - Math.pow(1 + cut, 1 - p) - (p - 1) * cut * edge
  return { a, b1, b2, v0, p, k0: (p - 1) / (((Math.PI * a * (b1 + b2)) / 2) * share), edge }
}

/**
 * Radius in metres of the pool under a floodlight, 0 for all other lamps. Far away lamp.vert.glsl draws these pools, because
 * the coarse map would smear them; lightmap.py leaves the same lamps out of it.
 */
export function poolRadius(kind: LampKind): number {
  const [along, towards, away] = kind.spread
  return kind.size > 0.5 ? ((along + (towards + away) / 2) / 2) * kind.h : 0
}

/** Illuminance in lux on flat ground, u metres along the street and v metres towards it from below the light. */
export function luxAt(kind: LampKind, cut: number, klm: number, u: number, v: number, blur = 0): number {
  const o = poolOf(kind, cut, blur / kind.h)
  const x = u / kind.h / o.a
  const w = v / kind.h - o.v0
  const y = w / (w > 0 ? o.b1 : o.b2)
  const q = x * x + y * y
  return q < cut ? ((klm * 1000) / (kind.h * kind.h)) * o.k0 * (Math.pow(1 + q, -o.p) - o.edge) : 0
}

/** Rows between two planes of a picture, so that WebP does not mix them where they meet. */
export const GUARD = 16

/** Grey picture with square planes stacked from top to bottom, north at the top of each. */
export interface Planes {
  px: number
  data: Uint8Array
}

export interface TileRequest {
  /** 0: 320 m tile, 1: 1280 m, 2: 5120 m. */
  level: 0 | 1 | 2
  /** Tile counted from the origin in its own size, east and north. */
  x: number
  y: number
  px: number
  /** Share of the light that finds its way through the crowns in this season. */
  through: number
  /** Share of city lamps that are LED, share that is dark. */
  led: number
  dead: number
  /** 1 while the ballpark is floodlit, plus 2 for the stadium. */
  game: number
}

export const TILE_METRES = [320, 1280, 5120] as const

/** Share of full scale by code of a texel. */
export const LINEAR = new Float32Array(256)
for (let i = 0; i < 256; i++) LINEAR[i] = i <= 10 ? i / 255 / 12.92 : Math.pow((i / 255 + 0.055) / 1.055, 2.4)
const STEPS = 8192
const CODED = new Uint8Array(STEPS + 1)
for (let i = 0; i <= STEPS; i++) {
  const x = i / STEPS
  CODED[i] = Math.round((x <= 0.0031308 ? x * 12.92 : 1.055 * Math.pow(x, 1 / 2.4) - 0.055) * 255)
}

const KERNEL = 512

/** `lit`: every lamp that burns at the moment. `baked`: the state the published tiles show. `games`: floodlights only. */
type Which = 'lit' | 'baked' | 'games'

/** Adds the lamps around a tile to `out` (four numbers per texel, south row first, shares of full scale). */
function splat(out: Float32Array, r: TileRequest, info: LightInfo, lamps: Lamps, which: Which = 'lit'): void {
  const size = TILE_METRES[r.level]
  const step = size / r.px
  const e0 = r.x * size
  const n0 = r.y * size
  const pools = info.kinds.map((k) => {
    const o = poolOf(k, info.cut, step / k.h)
    const table = new Float32Array(KERNEL + 2)
    for (let i = 0; i <= KERNEL; i++) table[i] = Math.max(Math.pow(1 + (i / KERNEL) * info.cut, -o.p) - o.edge, 0)
    return { ...o, table, reach: k.h * (Math.max(o.a, o.b1, o.b2) * Math.sqrt(info.cut) + Math.abs(o.v0)) }
  })
  const far = 240
  for (const c of lamps.cells) {
    if ((c.x + 1) * CELL < e0 - far || c.x * CELL > e0 + size + far || (c.y + 1) * CELL < n0 - far || c.y * CELL > n0 + size + far) continue
    for (let i = c.start; i < c.start + c.count; i++) {
      const k = info.kinds[lamps.kind[i]!]!
      const game = k.own === 'event' ? 1 : k.own === 'stadium' ? 2 : 0
      if (game ? which === 'baked' || !(r.game & game) : which === 'games' || (which === 'lit' && k.own === 'city' && lamps.luck[i]! < r.dead)) continue
      const o = pools[lamps.kind[i]!]!
      const angle = (lamps.az[i]! / 128) * Math.PI
      const cos = Math.cos(angle)
      const sin = Math.sin(angle)
      const e = lamps.e[i]! + cos * k.arm - e0
      const n = lamps.n[i]! + sin * k.arm - n0
      if (e < -o.reach || n < -o.reach || e > size + o.reach || n > size + o.reach) continue
      // Lamps that stayed sodium join the warm channel once the others have changed.
      const amber = (lamps.flags[i]! & 4) > 0
      const channel = amber && (which === 'baked' || r.led > 0.5) ? 2 : k.map
      const led = amber ? 0 : k.own === 'city' && which !== 'baked' ? r.led : 1
      const gain = (((k.klm[0] + (k.klm[1] - k.klm[0]) * led) * 1000 * lamps.lum[i]!) / 64 / (k.h * k.h) / info.full[channel]) * o.k0
      const x0 = Math.max(Math.ceil((e - o.reach) / step - 0.5), 0)
      const x1 = Math.min(Math.floor((e + o.reach) / step - 0.5), r.px - 1)
      const y0 = Math.max(Math.ceil((n - o.reach) / step - 0.5), 0)
      const y1 = Math.min(Math.floor((n + o.reach) / step - 0.5), r.px - 1)
      const scale = KERNEL / info.cut
      for (let y = y0; y <= y1; y++) {
        const dy = ((y + 0.5) * step - n) / k.h
        for (let x = x0; x <= x1; x++) {
          const dx = ((x + 0.5) * step - e) / k.h
          const v = dx * cos + dy * sin - o.v0
          const u = (dy * cos - dx * sin) / o.a
          const w = v / (v > 0 ? o.b1 : o.b2)
          const q = (u * u + w * w) * scale
          if (q >= KERNEL) continue
          const j = q | 0
          out[(y * r.px + x) * 4 + channel] += gain * (o.table[j]! + (o.table[j + 1]! - o.table[j]!) * (q - j))
        }
      }
    }
  }
}

/** Reads a square of one plane into a channel: averaged when the source is finer, blended when it is coarser. */
function take(out: Float32Array, channel: number, px: number, src: Planes, plane: number, west: number, south: number, span: number, light: boolean, gain = 1): void {
  const { px: w, data } = src
  const top = plane * (w + GUARD) * w
  const read = (x: number, y: number) => {
    const c = data[top + (w - 1 - Math.min(Math.max(y, 0), w - 1)) * w + Math.min(Math.max(x, 0), w - 1)]!
    return light ? LINEAR[c]! : c / 255
  }
  const f = span / px
  for (let y = 0; y < px; y++) {
    for (let x = 0; x < px; x++) {
      let s = 0
      if (f >= 1) {
        for (let j = 0; j < f; j++) for (let i = 0; i < f; i++) s += read(west + x * f + i, south + y * f + j)
        s /= f * f
      } else {
        const u = west + (x + 0.5) * f - 0.5
        const v = south + (y + 0.5) * f - 0.5
        const x0 = Math.floor(u)
        const y0 = Math.floor(v)
        const a = u - x0
        const b = v - y0
        s = (read(x0, y0) * (1 - a) + read(x0 + 1, y0) * a) * (1 - b) + (read(x0, y0 + 1) * (1 - a) + read(x0 + 1, y0 + 1) * a) * b
      }
      out[(y * px + x) * 4 + channel] += s * gain
    }
  }
}

/** Whole number division that also works west and south of the origin. */
const part = (v: number, by: number) => [Math.floor(v / by), ((v % by) + by) % by] as const

export interface TileSources {
  lamps: Lamps | null
  near: Planes | null
  city: Planes | null
  far: Planes | null
}

/**
 * One tile of the light map with its smaller copies down to 4 texels, south row first: street lamps, white lamps and
 * warm light coded like sRGB colours, sky view as it is.
 */
export function composeTile(r: TileRequest, info: LightInfo, src: TileSources): Uint8Array[] {
  const { px } = r
  const out = new Float32Array(px * px * 4)
  const sky = (p: Planes, first: number, west: number, south: number, span: number) => {
    take(out, 3, px, p, first, west, south, span, false, r.through)
    take(out, 3, px, p, first + 1, west, south, span, false, 1 - r.through)
  }
  if (r.level === 2 && src.far) {
    const west = (r.x + 4) * 128
    const south = (r.y + 4) * 128
    for (let k = 0; k < 3; k++) take(out, k, px, src.far, k, west, south, 128, true)
    sky(src.far, 3, west, south, 128)
  } else if (r.level === 0 && src.near) {
    const west = part(r.x, 4)[1] * 128
    const south = part(r.y, 4)[1] * 128
    for (let k = 0; k < 3; k++) take(out, k, px, src.near, k, west, south, 128, true)
    sky(src.near, 3, west, south, 128)
    if (src.lamps) {
      // The picture shows every lamp in good order. What burns now is worked out as a share of that.
      const [lit, baked] = [new Float32Array(out.length), new Float32Array(out.length)]
      splat(lit, { ...r, game: 0 }, info, src.lamps)
      splat(baked, r, info, src.lamps, 'baked')
      for (let i = 0; i < out.length; i += 4) {
        out[i] = baked[i]! > 1e-4 ? (out[i]! * lit[i]!) / baked[i]! : out[i]! + lit[i]!
        // The warm channel also holds shopfronts, which do not depend on the lamps.
        const lamp = Math.min(out[i + 2]!, baked[i + 2]!)
        out[i + 2] = out[i + 2]! - lamp + (baked[i + 2]! > 1e-4 ? (lamp * lit[i + 2]!) / baked[i + 2]! : lit[i + 2]!)
      }
    }
    if (r.game && src.lamps) splat(out, r, info, src.lamps, 'games')
  } else {
    if (src.lamps && r.level < 2) splat(out, r, info, src.lamps)
    if (src.city && r.level < 2) {
      const by = r.level === 0 ? 16 : 4
      const span = 512 / by
      const west = part(r.x, by)[1] * span
      const south = part(r.y, by)[1] * span
      take(out, 2, px, src.city, 0, west, south, span, true)
      sky(src.city, 1, west, south, span)
    } else {
      // Woods and fields without a picture of their own keep the shade they have from afar, 40 m to the texel.
      const span = TILE_METRES[r.level] / 40
      const west = r.x * span + 512
      const south = r.y * span + 512
      if (src.far && west >= 0 && south >= 0 && west < 1024 && south < 1024) sky(src.far, 3, west, south, span)
      else for (let i = 3; i < out.length; i += 4) out[i] = 1
    }
  }
  const copies: Uint8Array[] = []
  let a = out
  for (let s = px; ; s >>= 1) {
    const b = new Uint8Array(s * s * 4)
    for (let i = 0; i < b.length; i += 4) {
      b[i] = CODED[Math.min(a[i]!, 1) * STEPS | 0]!
      b[i + 1] = CODED[Math.min(a[i + 1]!, 1) * STEPS | 0]!
      b[i + 2] = CODED[Math.min(a[i + 2]!, 1) * STEPS | 0]!
      b[i + 3] = Math.min(a[i + 3]!, 1) * 255 + 0.5
    }
    copies.push(b)
    if (s <= 4) return copies
    const h = s >> 1
    const m = new Float32Array(h * h * 4)
    for (let y = 0; y < h; y++)
      for (let x = 0; x < h; x++)
        for (let k = 0; k < 4; k++) {
          const i = (y * 2 * s + x * 2) * 4 + k
          m[(y * h + x) * 4 + k] = (a[i]! + a[i + 4]! + a[i + s * 4]! + a[i + s * 4 + 4]!) / 4
        }
    a = m
  }
}
