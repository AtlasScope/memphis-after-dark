/**
 * The light on the ground as three nested squares in one texture array. The two fine ones follow the camera: their tiles
 * wrap around the edges of the layer, so moving on means painting only what comes into reach.
 */
import { DataArrayTexture, ExternalTexture, type WebGLRenderer } from 'three'
import type { LightInfo } from '../world/lights.decode'
import { TILE_METRES } from '../world/lights.decode'
import type { LightWorkerRequest } from '../workers/light.worker'
import { G } from './globals'
import { restoreState } from './Ortho'

const SLOTS = 8
/** Half width of the square shown and of the one kept ready, in tiles. Four would touch the far side of the ring. */
const SHOWN = 3.35
const READY = 3.45

interface Level {
  metres: number
  /** What each slot holds and what it has been promised: tile east, north and the season it was painted for. */
  held: string[]
  asked: string[]
  half: number
  e: number
  n: number
}

interface Arrival {
  level: number
  slot: number
  key: string
  copies: Uint8Array[]
}

/** An array with nothing in it but open sky, so that surfaces can be drawn before (or without) the lamps. */
export function blankLightMap(): DataArrayTexture {
  const t = new DataArrayTexture(new Uint8Array([0, 0, 0, 255, 0, 0, 0, 255, 0, 0, 0, 255]), 1, 1, 3)
  t.needsUpdate = true
  return t
}

export class LightMap {
  readonly texture = new ExternalTexture()
  private gl: WebGL2RenderingContext
  private array: WebGLTexture
  private worker: Worker
  private levels: Level[]
  private waiting = new Map<number, { level: number; slot: number; key: string }>()
  private arrived: Arrival[] = []
  private next = 1
  private wanted = 0
  /** Milliseconds the worker needed per tile, for the notes. */
  readonly spent = { tiles: 0, ms: 0 }
  private began = new Map<number, number>()

  constructor(
    private renderer: WebGLRenderer,
    base: string,
    info: LightInfo,
    lamps: ArrayBuffer,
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
    this.levels = TILE_METRES.map((metres) => ({ metres, held: Array<string>(SLOTS * SLOTS).fill(''), asked: Array<string>(SLOTS * SLOTS).fill(''), half: 0, e: 0, n: 0 }))
    this.worker = new Worker(new URL('../workers/light.worker.ts', import.meta.url), { type: 'module' })
    this.worker.onmessage = (event: MessageEvent<{ id: number; copies: Uint8Array[] }>) => {
      const w = this.waiting.get(event.data.id)
      if (!w) return
      this.waiting.delete(event.data.id)
      this.spent.tiles++
      this.spent.ms += performance.now() - (this.began.get(event.data.id) ?? 0)
      this.began.delete(event.data.id)
      this.arrived.push({ ...w, copies: event.data.copies })
    }
    this.post({ kind: 'start', base, info, lamps, keep: px === 128 ? 24 : 12 }, [lamps])
  }

  private post(m: LightWorkerRequest, transfer: Transferable[] = []): void {
    this.worker.postMessage(m, transfer)
  }

  /** True when both squares around the camera are complete. */
  get settled(): boolean {
    return this.wanted === 0 && this.arrived.length === 0 && this.waiting.size === 0
  }

  /**
   * Keeps the squares around their centres. `through` is the share of light that passes the crowns, `led` and `dead` the
   * state of the city's lamps, `game` which floodlights burn; tiles are painted again when these change noticeably.
   */
  update(near: { e: number; n: number }, middle: { e: number; n: number }, state: { through: number; led: number; dead: number; game: number }, dt: number, instant: boolean): void {
    const mark = `${Math.round(state.through * 12)},${Math.round(state.led * 10)},${Math.round(state.dead * 50)},${state.game}`
    if (this.arrived.length) {
      for (let i = 0; i < (instant ? 200 : 4) && this.arrived.length; i++) this.upload(this.arrived.shift()!)
      restoreState(this.renderer)
    }
    const asks: { level: 0 | 1 | 2; x: number; y: number; slot: number; key: string; order: number }[] = []
    this.wanted = 0
    this.levels.forEach((l, index) => {
      const c = index === 0 ? near : index === 1 ? middle : { e: 0, n: 0 }
      const reach = index === 2 ? 3.99 : READY
      const ce = c.e / l.metres
      const cn = c.n / l.metres
      let clear = SHOWN
      for (let y = Math.floor(cn - reach); y <= Math.floor(cn + reach); y++) {
        for (let x = Math.floor(ce - reach); x <= Math.floor(ce + reach); x++) {
          const slot = (((y % SLOTS) + SLOTS) % SLOTS) * SLOTS + (((x % SLOTS) + SLOTS) % SLOTS)
          const place = `${x},${y}`
          const key = `${place},${mark}`
          const away = Math.max(x - ce, ce - x - 1, y - cn, cn - y - 1, 0)
          if (!l.held[slot]!.startsWith(place + ',')) clear = Math.min(clear, away)
          if (l.held[slot] === key) continue
          this.wanted++
          if (l.asked[slot] !== key) asks.push({ level: index as 0 | 1 | 2, x, y, slot, key, order: away + (index === 2 ? -2 : index === 1 ? 0.5 : 0) })
        }
      }
      if (index === 2) {
        // The outer square stands still: it shows when it is complete.
        l.half = clear >= SHOWN ? 4 * l.metres : 0
        return
      }
      l.e = c.e
      l.n = c.n
      const goal = clear * l.metres
      l.half = goal < l.half || instant ? goal : Math.min(goal, l.half + (dt / 0.5) * SHOWN * l.metres)
    })
    asks.sort((a, b) => a.order - b.order)
    for (const a of asks) {
      if (this.waiting.size >= (instant ? 48 : 6)) break
      const id = this.next++
      this.levels[a.level]!.asked[a.slot] = a.key
      this.waiting.set(id, { level: a.level, slot: a.slot, key: a.key })
      this.began.set(id, performance.now())
      this.post({ kind: 'tile', id, tile: { level: a.level, x: a.x, y: a.y, px: this.px, ...state } })
    }
    const [a, b, far] = this.levels as [Level, Level, Level]
    G.tLight.value = this.texture
    G.uLightRect.value.set(a.e, a.n, Math.max(a.half, 1), a.half > 1 ? 1 : 0)
    G.uLightFarRect.value.set(b.e, b.n, Math.max(b.half, 1), (b.half > 1 ? 1 : 0) + (far.half > 0 ? 2 : 0))
  }

  private upload(a: Arrival): void {
    const l = this.levels[a.level]!
    if (l.asked[a.slot] !== a.key) return // the camera has moved on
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
    l.held[a.slot] = a.key
  }

  dispose(): void {
    this.worker.terminate()
    this.gl.deleteTexture(this.array)
  }
}
