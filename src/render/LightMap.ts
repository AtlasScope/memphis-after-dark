/**
 * The light on the ground as three nested squares in one texture array. The two fine ones follow the camera: their tiles
 * wrap around the edges of the layer, so moving on means painting only what comes into reach.
 */
import { DataArrayTexture, ExternalTexture, type WebGLRenderer } from 'three'
import { LINEAR, TILE_METRES, type Arranged, type Lamps, type LightInfo } from '../world/lights.decode'
import type { LightWorkerReply, LightWorkerRequest } from '../workers/light.worker'
import { G } from './globals'
import { restoreState } from './Ortho'

const SLOTS = 8
/** Half width of the square shown and of the one kept ready, in tiles. Four would touch the far side of the ring. */
const SHOWN = 3.35
const READY = 3.45
/** Side of the small copy of each fine tile that stays readable, texels of 20 m. */
const METER = 16

/** Which tile, and the state of season and lamps it is painted for. Both as whole numbers, so that nothing is allocated to compare them. */
interface Key {
  place: number
  mark: number
}

interface Level {
  metres: number
  /** What each slot holds and what it has been promised: places and marks. */
  held: { place: Int32Array; mark: Int32Array }
  asked: { place: Int32Array; mark: Int32Array }
  half: number
  e: number
  n: number
}

interface Order extends Key {
  level: number
  slot: number
}

interface Ask extends Order {
  x: number
  y: number
  away: number
}

const slots = () => ({ place: new Int32Array(SLOTS * SLOTS).fill(-1), mark: new Int32Array(SLOTS * SLOTS) })
const placeOf = (x: number, y: number) => (y + 512) * 1024 + x + 512
const slotOf = (x: number, y: number) => (((y % SLOTS) + SLOTS) % SLOTS) * SLOTS + (((x % SLOTS) + SLOTS) % SLOTS)

/** An array with nothing in it but open sky, so that surfaces can be drawn before (or without) the lamps. */
export function blankLightMap(): DataArrayTexture {
  const t = new DataArrayTexture(new Uint8Array([0, 0, 0, 255, 0, 0, 0, 255, 0, 0, 0, 255]), 1, 1, 3)
  t.needsUpdate = true
  return t
}

export class LightMap {
  readonly texture = new ExternalTexture()
  /** The inventory, unpacked by the worker that paints with it. */
  readonly lamps: Promise<{ lamps: Lamps; arranged: Arranged }>
  private gl: WebGL2RenderingContext
  private array: WebGLTexture
  private worker: Worker
  private levels: Level[]
  private waiting = new Map<number, Order>()
  private arrived: (Order & { copies: Uint8Array[] })[] = []
  private asks: Ask[] = []
  private next = 1
  private wanted = 0
  /** Milliseconds the worker needed per tile, for the notes. */
  readonly spent = { tiles: 0, ms: 0 }
  private began = new Map<number, number>()
  private broken = false
  private meter = Array<Uint8Array | null>(SLOTS * SLOTS).fill(null)
  /** Goes up whenever a tile of the fine square changes. */
  version = 0

  constructor(
    private renderer: WebGLRenderer,
    base: string,
    private info: LightInfo,
    /** Texels per tile: 128 or 64. */
    readonly px: number,
  ) {
    const gl = (this.gl = renderer.getContext() as WebGL2RenderingContext)
    const size = px * SLOTS
    const copies = Math.log2(px / 4) + 1
    this.array = gl.createTexture()!
    renderer.state.activeTexture(gl.TEXTURE0)
    renderer.state.bindTexture(gl.TEXTURE_2D_ARRAY, this.array)
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, copies, gl.SRGB8_ALPHA8, size, size, 3)
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR)
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.REPEAT)
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.REPEAT)
    const aniso = gl.getExtension('EXT_texture_filter_anisotropic')
    if (aniso) gl.texParameterf(gl.TEXTURE_2D_ARRAY, aniso.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(4, gl.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT) as number))
    restoreState(renderer)
    this.texture.sourceTexture = this.array
    this.levels = TILE_METRES.map((metres) => ({ metres, held: slots(), asked: slots(), half: 0, e: 0, n: 0 }))
    this.worker = new Worker(new URL('../workers/light.worker.ts', import.meta.url), { type: 'module' })
    this.lamps = new Promise((ok, no) => {
      // A worker that cannot start must not keep the whole city waiting: what is painted stays, nothing more is asked for.
      this.worker.onerror = (event) => {
        this.broken = true
        this.waiting.clear()
        no(new Error(event.message || 'The light worker did not start'))
      }
      this.worker.onmessage = (event: MessageEvent<LightWorkerReply>) => {
        const m = event.data
        if (m.kind === 'lamps') return ok(m)
        if (m.kind === 'failed') return no(new Error(m.why))
        const w = this.waiting.get(m.id)
        if (!w) return
        this.waiting.delete(m.id)
        this.spent.tiles++
        this.spent.ms += performance.now() - (this.began.get(m.id) ?? 0)
        this.began.delete(m.id)
        this.arrived.push({ ...w, copies: m.copies })
      }
    })
    this.worker.postMessage({ kind: 'start', base, info, keep: px === 128 ? 24 : 12 } satisfies LightWorkerRequest)
  }

  /** True when both squares around the camera are complete. */
  get settled(): boolean {
    return this.broken || (this.wanted === 0 && this.arrived.length === 0 && this.waiting.size === 0)
  }

  /** Mean light of street lamps and shopfronts on the ground around a place, lux, or nothing where the fine square is not ready. */
  luxAt(east: number, north: number): { lamps: number; shops: number } | null {
    const l = this.levels[0]!
    const x = Math.floor(east / l.metres)
    const y = Math.floor(north / l.metres)
    const slot = slotOf(x, y)
    const c = this.meter[slot]
    if (!c || l.held.place[slot] !== placeOf(x, y)) return null
    const i = (Math.floor((north / l.metres - y) * METER) * METER + Math.floor((east / l.metres - x) * METER)) * 4
    const [street, white, warm] = this.info.full
    return { lamps: LINEAR[c[i]!]! * street + LINEAR[c[i + 1]!]! * white, shops: LINEAR[c[i + 2]!]! * warm }
  }

  /**
   * Keeps the squares around their centres. `through` is the share of light that passes the crowns, `led` and `dead` the
   * state of the city's lamps, `game` which floodlights burn; tiles are painted again when these change noticeably.
   * `old` is the share of private lamps that are not LED yet. It only colours the light, see yardColour() in mad_lightmap.glsl.
   */
  update(near: { e: number; n: number }, middle: { e: number; n: number }, state: { through: number; led: number; dead: number; game: number; old?: number }, dt: number, instant: boolean): void {
    const mark = Math.round(state.through * 12) + 100 * Math.round(state.led * 10) + 10000 * Math.round(state.dead * 50) + 1000000 * state.game
    if (this.arrived.length) {
      for (let i = 0; i < (instant ? 200 : 4) && this.arrived.length; i++) this.upload(this.arrived.shift()!)
      restoreState(this.renderer)
    }
    const { asks, levels } = this
    asks.length = 0
    this.wanted = 0
    for (let level = 0; level < 3; level++) {
      const l = levels[level]!
      // The outer square stands still.
      if (level < 2) {
        const c = level === 0 ? near : middle
        l.e = c.e
        l.n = c.n
      }
      const reach = level === 2 ? 3.99 : READY
      const ce = l.e / l.metres
      const cn = l.n / l.metres
      let clear = SHOWN
      for (let y = Math.floor(cn - reach); y <= Math.floor(cn + reach); y++) {
        for (let x = Math.floor(ce - reach); x <= Math.floor(ce + reach); x++) {
          const slot = slotOf(x, y)
          const place = placeOf(x, y)
          const away = Math.max(x - ce, ce - x - 1, y - cn, cn - y - 1, 0)
          const here = l.held.place[slot] === place
          if (!here) clear = Math.min(clear, away)
          if (here && l.held.mark[slot] === mark) continue
          this.wanted++
          if (l.asked.place[slot] !== place || l.asked.mark[slot] !== mark) asks.push({ level, slot, place, mark, x, y, away: away + (level === 2 ? -2 : level === 1 ? 0.5 : 0) })
        }
      }
      // The outer one shows when it is complete, the others as far as they are.
      if (level === 2) l.half = clear >= SHOWN ? 4 * l.metres : 0
      else {
        const goal = clear * l.metres
        l.half = goal < l.half || instant ? goal : Math.min(goal, l.half + (dt / 0.5) * SHOWN * l.metres)
      }
    }
    if (asks.length > 1) asks.sort((a, b) => a.away - b.away)
    for (const a of asks) {
      if (this.broken || this.waiting.size >= (instant ? 48 : 6)) break
      const id = this.next++
      const asked = levels[a.level]!.asked
      asked.place[a.slot] = a.place
      asked.mark[a.slot] = a.mark
      this.waiting.set(id, a)
      this.began.set(id, performance.now())
      this.worker.postMessage({ kind: 'tile', id, tile: { level: a.level as 0 | 1 | 2, x: a.x, y: a.y, px: this.px, ...state } } satisfies LightWorkerRequest)
    }
    const [a, b, far] = this.levels as [Level, Level, Level]
    G.tLight.value = this.texture
    G.uLightRect.value.set(a.e, a.n, Math.max(a.half, 1), a.half > 1 ? 1 : 0)
    G.uLightFarRect.value.set(b.e, b.n, Math.max(b.half, 1), (b.half > 1 ? 1 : 0) + (far.half > 0 ? 2 : 0) + 0.4 * (state.old ?? 0))
  }

  private upload(a: Order & { copies: Uint8Array[] }): void {
    const l = this.levels[a.level]!
    if (l.asked.place[a.slot] !== a.place || l.asked.mark[a.slot] !== a.mark) return // the camera has moved on
    const gl = this.gl
    const state = this.renderer.state
    state.activeTexture(gl.TEXTURE0)
    state.bindTexture(gl.TEXTURE_2D_ARRAY, this.array)
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false)
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false)
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4)
    const x = a.slot % SLOTS
    const y = (a.slot / SLOTS) | 0
    a.copies.forEach((c, i) => {
      const s = this.px >> i
      gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, i, x * s, y * s, a.level, s, s, 1, gl.RGBA, gl.UNSIGNED_BYTE, c)
    })
    l.held.place[a.slot] = a.place
    l.held.mark[a.slot] = a.mark
    if (a.level > 0) return
    this.meter[a.slot] = a.copies[Math.log2(this.px / METER)]!
    this.version++
  }

  dispose(): void {
    this.worker.terminate()
    this.gl.deleteTexture(this.array)
  }
}
