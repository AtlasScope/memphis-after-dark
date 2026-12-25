/**
 * Aerial imagery as one world-mapped texture. Tiles live in the layers of a texture array and a
 * small index texture says which layer covers each cell, so terrain, roofs and roads can all ask
 * for the colour of a place without knowing about tiles.
 */
import { ExternalTexture, Frustum, Matrix4, PerspectiveCamera, Box3, Vector3, WebGLRenderer } from 'three'
import { G } from './globals'
import { ROOT_MIN, TileIndex, tileKey, tileSize } from '../world/quadtree'
import type { Job, Loader } from '../world/loader'

const PX = 512
const INNER = 504
const CELL_LEVEL = 9
const CELLS = 1 << CELL_LEVEL

interface Tile {
  level: number
  x: number
  y: number
  key: number
  /** The file it was cut from, or is being fetched from. */
  path: string
  layer: number
  job: Job | null
  used: number
  fade: number
  bitmap: ImageBitmap | null
}

/** Hands the GL context back to Three.js after raw calls. Its own reset forgets reversed depth and the clear value. */
export function restoreState(renderer: WebGLRenderer): void {
  renderer.resetState()
  const depth = renderer.state.buffers.depth
  if (renderer.capabilities.reversedDepthBuffer) depth.setReversed(true)
  depth.setClear(1)
}

export class Ortho {
  readonly texture = new ExternalTexture()
  readonly indexTexture = new ExternalTexture()
  private tiles = new Map<number, Tile>()
  private free: number[] = []
  private table = new Uint8Array(CELLS * CELLS * 4)
  private ready: Tile[] = []
  private tick = 0
  private gl: WebGL2RenderingContext
  private array: WebGLTexture
  private indexTex: WebGLTexture
  private fbRead: WebGLFramebuffer
  private fbDraw: WebGLFramebuffer
  private frustum = new Frustum()
  private pv = new Matrix4()
  private box = new Box3()
  private cam = new Vector3()
  private wanted: { level: number; x: number; y: number; score: number }[] = []
  private dirty = { x0: 0, y0: 0, x1: CELLS, y1: CELLS }
  /** Texel size allowed relative to one screen pixel; larger is blurrier and lighter. */
  bias = 1.25
  /**
   * Where the picture of a cell comes from at the date on the clock: a file, null where nothing finer than the parent is
   * right, undefined for the published tile. Whoever sets this calls renew() when its answers change.
   */
  dated: ((level: number, x: number, y: number) => string | null | undefined) | null = null

  constructor(
    private renderer: WebGLRenderer,
    private loader: Loader,
    private index: TileIndex,
    private layers: number,
    /** Samples along the slope of the ground; more keeps distant streets sharp. */
    anisotropy: number,
    /** Highest ground in the area, for conservative distance tests. */
    private top = 60,
  ) {
    const gl = (this.gl = renderer.getContext() as WebGL2RenderingContext)
    this.array = gl.createTexture()!
    renderer.state.activeTexture(gl.TEXTURE0)
    renderer.state.bindTexture(gl.TEXTURE_2D_ARRAY, this.array)
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 10, gl.SRGB8_ALPHA8, PX, PX, layers)
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR)
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE)
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)
    const aniso = gl.getExtension('EXT_texture_filter_anisotropic')
    if (aniso) {
      const max = gl.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT) as number
      gl.texParameterf(gl.TEXTURE_2D_ARRAY, aniso.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(anisotropy, max))
    }
    this.indexTex = gl.createTexture()!
    renderer.state.bindTexture(gl.TEXTURE_2D, this.indexTex)
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, CELLS, CELLS)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST)
    this.fbRead = gl.createFramebuffer()!
    this.fbDraw = gl.createFramebuffer()!
    restoreState(renderer)
    this.texture.sourceTexture = this.array
    this.indexTexture.sourceTexture = this.indexTex
    for (let i = layers - 1; i >= 0; i--) this.free.push(i)
    this.table.fill(255)
    G.tOrtho.value = this.texture
    G.tOrthoIndex.value = this.indexTexture
  }

  get resident(): number {
    let n = 0
    for (const t of this.tiles.values()) if (t.layer >= 0) n++
    return n
  }

  /** Chooses tiles for the view, uploads what has arrived and refreshes the index. */
  update(camera: PerspectiveCamera, pixelAngle: number, dt: number, uploads: number): void {
    this.tick++
    this.cam.copy(camera.position)
    this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    this.frustum.setFromProjectionMatrix(this.pv, camera.coordinateSystem, camera.reversedDepth)
    this.wanted.length = 0
    this.visit(0, 0, 0, pixelAngle)
    this.wanted.sort((a, b) => a.score - b.score)
    // The first two levels never leave (see claim). Those that this view does not ask for take up layers all the same: uncounted,
    // the last tiles of the list would be fetched, turned away and fetched again in every frame.
    let idle = 0
    for (const t of this.tiles.values()) if (t.layer >= 0 && t.level <= this.index.minLevel + 1) idle++
    for (const w of this.wanted) if (w.level <= this.index.minLevel + 1) idle--
    const limit = this.layers - Math.max(6, idle)
    if (this.wanted.length > limit) this.wanted.length = limit
    for (const w of this.wanted) {
      const key = tileKey(w.level, w.x, w.y)
      let t = this.tiles.get(key)
      if (!t) {
        t = { level: w.level, x: w.x, y: w.y, key, path: '', layer: -1, job: null, used: 0, fade: 0, bitmap: null }
        this.tiles.set(key, t)
        this.fetch(t, this.path(w.level, w.x, w.y)!, w.score)
      }
      t.used = this.tick
      if (t.job) t.job.priority = w.score
    }
    // Forget requests the camera has moved away from.
    for (const t of this.tiles.values()) {
      if (t.layer < 0 && !t.bitmap && t.used < this.tick - 40 && t.job) {
        this.loader.cancel(t.job)
        this.tiles.delete(t.key)
      }
    }
    if (this.ready.length) {
      this.ready.sort((a, b) => a.level - b.level)
      let changed = false
      for (let i = 0; i < uploads && this.ready.length; i++) {
        const t = this.ready.shift()!
        // One that waited here for a newer picture may have lost its layer to another tile.
        const lost = this.tiles.get(t.key) !== t
        const layer = lost ? -1 : t.layer >= 0 ? t.layer : this.claim()
        if (layer < 0) {
          t.bitmap?.close()
          if (!lost) this.tiles.delete(t.key)
          continue
        }
        this.upload(t, layer)
        changed = true
      }
      if (changed) restoreState(this.renderer)
    }
    for (const t of this.tiles.values()) {
      if (t.layer >= 0 && t.fade < 1) {
        t.fade = Math.min(1, t.fade + dt / 0.35)
        this.touch(t)
      }
    }
    if (this.dirty.x1 > this.dirty.x0) this.writeIndex()
  }

  private path(level: number, x: number, y: number): string | null {
    const other = this.dated?.(level, x, y)
    return other === undefined ? `ortho/${level}/${x}_${y}.webp` : other
  }

  private fetch(t: Tile, path: string, priority: number): void {
    t.path = path
    t.job = this.loader.add(path, priority, async (r) => {
      const bitmap = await createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })
      // The camera or the date may have moved on meanwhile.
      if (this.tiles.get(t.key) !== t || t.path !== path) return bitmap.close()
      t.bitmap = bitmap
      this.ready.push(t)
    })
  }

  /** Asks again where every tile comes from, after the date has changed. What is on the screen stays until its successor is here. */
  renew(): void {
    for (const t of this.tiles.values()) {
      const path = this.path(t.level, t.x, t.y)
      if (path === t.path) continue
      if (t.job) this.loader.cancel(t.job)
      const i = this.ready.indexOf(t)
      if (i >= 0) this.ready.splice(i, 1)
      t.bitmap?.close()
      t.bitmap = null
      if (path !== null) this.fetch(t, path, t.level)
      else {
        this.tiles.delete(t.key)
        if (t.layer < 0) continue
        this.free.push(t.layer)
        this.touch(t)
      }
    }
  }

  /** True when every tile the last view asked for is on the GPU. */
  get settled(): boolean {
    if (this.ready.length) return false
    for (const w of this.wanted) {
      const t = this.tiles.get(tileKey(w.level, w.x, w.y))
      if (!t || t.layer < 0 || t.job) return false
    }
    return true
  }

  private visit(level: number, x: number, y: number, pixelAngle: number): void {
    const s = tileSize(level)
    const e = ROOT_MIN + x * s
    const n = ROOT_MIN + y * s
    this.box.min.set(e, -4, -(n + s))
    this.box.max.set(e + s, this.top, -n)
    const d = Math.max(this.box.distanceToPoint(this.cam), 1)
    const seen = this.frustum.intersectsBox(this.box)
    const texel = s / INNER
    const allowed = d * pixelAngle * this.bias * (seen ? 1 : 5)
    const exists = this.has(level, x, y)
    if (exists) this.wanted.push({ level, x, y, score: level <= this.index.minLevel + 1 ? level : level + (seen ? 0 : 6) + d / 20000 })
    if (texel <= allowed || level >= this.index.maxLevel) return
    for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) this.visitChild(level + 1, x * 2 + i, y * 2 + j, pixelAngle)
  }

  private has(level: number, x: number, y: number): boolean {
    return this.index.has(level, x, y) && this.dated?.(level, x, y) !== null
  }

  private visitChild(level: number, x: number, y: number, pixelAngle: number): void {
    // Branches without published tiles below the top levels hold nothing further down.
    if (level > this.index.minLevel && !this.has(level, x, y)) return
    this.visit(level, x, y, pixelAngle)
  }

  private claim(): number {
    const f = this.free.pop()
    if (f !== undefined) return f
    let oldest: Tile | null = null
    for (const t of this.tiles.values()) {
      if (t.layer < 0 || t.used >= this.tick || t.level <= this.index.minLevel + 1) continue
      if (!oldest || t.used < oldest.used || (t.used === oldest.used && t.level > oldest.level)) oldest = t
    }
    if (!oldest) return -1
    const layer = oldest.layer
    this.tiles.delete(oldest.key)
    this.touch(oldest)
    return layer
  }

  private upload(t: Tile, layer: number): void {
    const gl = this.gl
    const state = this.renderer.state
    state.activeTexture(gl.TEXTURE0)
    state.bindTexture(gl.TEXTURE_2D_ARRAY, this.array)
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false)
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false)
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE)
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4)
    gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, layer, PX, PX, 1, gl.RGBA, gl.UNSIGNED_BYTE, t.bitmap!)
    t.bitmap!.close()
    t.bitmap = null
    t.job = null
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.fbRead)
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.fbDraw)
    for (let l = 0, s = PX; l < 9; l++, s >>= 1) {
      gl.framebufferTextureLayer(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, this.array, l, layer)
      gl.framebufferTextureLayer(gl.DRAW_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, this.array, l + 1, layer)
      gl.blitFramebuffer(0, 0, s, s, 0, 0, s >> 1, s >> 1, gl.COLOR_BUFFER_BIT, gl.LINEAR)
    }
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null)
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, null)
    // One that takes the place of an older picture of the same cell is shown at once: the coarser tile would flash up in between.
    t.fade = this.instant || t.layer >= 0 ? 1 : 0
    t.layer = layer
    this.touch(t)
  }

  private touch(t: Tile): void {
    const span = CELLS >> t.level
    const d = this.dirty
    d.x0 = Math.min(d.x0, t.x * span)
    d.y0 = Math.min(d.y0, t.y * span)
    d.x1 = Math.max(d.x1, (t.x + 1) * span)
    d.y1 = Math.max(d.y1, (t.y + 1) * span)
  }

  /** Skip cross-fades, for stills. */
  instant = false

  /** Rewrites the changed part of the index: coarse tiles first so finer ones overwrite them. */
  private writeIndex(): void {
    const d = this.dirty
    const list = [...this.tiles.values()].filter((t) => t.layer >= 0).sort((a, b) => a.level - b.level)
    const table = this.table
    for (let y = d.y0; y < d.y1; y++) table.fill(255, (y * CELLS + d.x0) * 4, (y * CELLS + d.x1) * 4)
    for (const t of list) {
      const span = CELLS >> t.level
      const x0 = Math.max(d.x0, t.x * span)
      const x1 = Math.min(d.x1, (t.x + 1) * span)
      const y0 = Math.max(d.y0, t.y * span)
      const y1 = Math.min(d.y1, (t.y + 1) * span)
      const fade = Math.round(t.fade * 255)
      for (let y = y0; y < y1; y++) {
        let i = (y * CELLS + x0) * 4
        for (let x = x0; x < x1; x++, i += 4) {
          const under = table[i]!
          const underLevel = table[i + 1]! & 15
          const blank = under === 255
          table[i] = t.layer
          table[i + 1] = t.level | ((blank ? t.level : underLevel) << 4)
          table[i + 2] = blank ? t.layer : under
          table[i + 3] = fade
        }
      }
    }
    const gl = this.gl
    this.renderer.state.activeTexture(gl.TEXTURE0)
    this.renderer.state.bindTexture(gl.TEXTURE_2D, this.indexTex)
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false)
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false)
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4)
    gl.pixelStorei(gl.UNPACK_ROW_LENGTH, CELLS)
    gl.pixelStorei(gl.UNPACK_SKIP_PIXELS, d.x0)
    gl.pixelStorei(gl.UNPACK_SKIP_ROWS, d.y0)
    gl.texSubImage2D(gl.TEXTURE_2D, 0, d.x0, d.y0, d.x1 - d.x0, d.y1 - d.y0, gl.RGBA, gl.UNSIGNED_BYTE, table)
    gl.pixelStorei(gl.UNPACK_ROW_LENGTH, 0)
    gl.pixelStorei(gl.UNPACK_SKIP_PIXELS, 0)
    gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0)
    restoreState(this.renderer)
    this.dirty = { x0: CELLS, y0: CELLS, x1: 0, y1: 0 }
  }
}
