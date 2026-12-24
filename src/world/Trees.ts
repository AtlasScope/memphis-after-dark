/**
 * The city forest. Each tree is one record on the graphics card. Close to the viewer it is drawn branch by branch,
 * further off as a picture of itself, and far away fewer and wider trees stand in for the rest.
 */
import { Box3, Frustum, Matrix4, Sphere, Vector3 } from 'three'
import type { PerspectiveCamera } from 'three'
import { dayOfYear } from '../core/time'
import { G } from '../render/globals'
import { RADII } from '../render/Shadows'
import type { Tier } from '../render/quality'
import type { Skeletons, TreeTiles } from '../workers/trees.decode'
import { foliageOf, KINDS } from './foliage'
import { ROOT_MIN, ROOT_SIZE, tileSize } from './quadtree'
import { BLOCK, TreeDrawing, type Forms, type List } from './treeDrawing'
import type { Context, Frame, System } from './World'

interface Limits {
  /** Distance where trees begin to thin out, and the same for the shadows they cast. */
  thin: number
  thinShade: number
  /** Beyond this all trees are blended back to front, which keeps small crowns steady. */
  soft: number
  /** Trees closer than this, but no more than so many, are drawn branch by branch. */
  near: number
  trees: number
  /** Blocks of 64 strips for each kind of close-up part. */
  blocks: number
  instances: number
  shade: number
}
const LIMITS: Record<Tier, Limits> = {
  low: { thin: 900, thinShade: 420, soft: 500, near: 32, trees: 14, blocks: 170, instances: 32000, shade: 9000 },
  medium: { thin: 1700, thinShade: 800, soft: 800, near: 48, trees: 36, blocks: 700, instances: 80000, shade: 24000 },
  high: { thin: 3000, thinShade: 1500, soft: 1200, near: 72, trees: 80, blocks: 1800, instances: 170000, shade: 60000 },
  ultra: { thin: 4500, thinShade: 2200, soft: 1600, near: 95, trees: 130, blocks: 3200, instances: 280000, shade: 90000 },
}

interface Index {
  count: number
  files: { name: string; at: number; count: number; priority: number }[]
}

interface Tile {
  first: number
  count: number
  box: Box3
  middle: Vector3
  /** Distance of the last look, and how many of its trees are wanted. */
  d: number
  n: number
  /** What `order` holds at present: how many, how many of those are opaque, from which side and in which season. */
  held: number
  split: number
  side: number
  all: boolean
  season: number
  from: Vector3
}

/** Trees that keep more than this share of their leaves are drawn as solid crowns. */
const LEAFY = 0.5
const SIDES = 16

export class Trees implements System {
  readonly name = 'trees'
  private ctx!: Context
  private limits!: Limits
  private index!: Index
  private drawing!: TreeDrawing
  private tiles: Tile[] = []
  private seen: Tile[] = []
  private identity!: Uint32Array
  private order!: Uint32Array
  private keys = new Float64Array(1 << 16)
  private frustum = new Frustum()
  private pv = new Matrix4()
  private busy = 0
  private day = -1
  private season = 0
  private solid = new Uint8Array(32).fill(1)
  /** Below 1 while more trees are in view than can be drawn. */
  private crowd = 1
  private near = 0
  private closeUp = 1
  private signature = [0, 0]
  private cascades = RADII.map(() => new Float64Array(8))

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const { engine, loader, pool, quality } = ctx
    this.limits = LIMITS[quality.tier]
    const base = loader.base + 'trees/'
    const [index, forms] = await Promise.all(['index.json', 'forms.json'].map(async (f) => (await fetch(base + f)).json()))
    this.index = index as Index
    this.identity = Uint32Array.from({ length: this.index.count }, (_, i) => i)
    this.order = this.identity.slice()
    const d = new TreeDrawing(engine.renderer, engine.scene, forms as Forms, this.index.count, { ...this.limits, thin: this.limits.thinShade }, quality.highShadows)
    this.drawing = d
    d.names.forEach((name, i) => {
      const k = KINDS[name]!
      ;(d.uniforms['uBark']!.value as Float32Array).set([...k.bark, k.twig], i * 4)
      ;(d.uniforms['uGloss']!.value as Float32Array)[i] = k.gloss
    })
    this.busy = 2 + this.index.files.length
    // The city can open without its trees; they follow as fast as they arrive.
    void d.loadPictures(base, quality.tier === 'low', 4).then(
      () => this.busy--,
      (e) => {
        this.busy--
        console.warn('Could not load the pictures of trees', e)
      },
    )
    loader.add('trees/forms.bin', 1.4, async (r) => {
      d.setSkeletons(await pool.run<Skeletons>('forms', await r.arrayBuffer(), (forms as Forms).models))
      this.busy--
    })
    for (const f of this.index.files) {
      loader.add('trees/' + f.name, f.priority, async (r) => {
        this.place(await pool.run<TreeTiles>('trees', await r.arrayBuffer(), { min: ROOT_MIN, size: ROOT_SIZE }), f.at)
        this.busy--
      })
    }
  }

  settled(): boolean {
    return this.busy === 0
  }

  /** Files the trees of one file and works out how much room each tile takes. */
  private place(t: TreeTiles, at: number): void {
    const { records, table } = this.drawing
    records.set(t.records, at * 4)
    table.needsUpdate = true
    for (let k = 0; k < t.tiles.length; k += 5) {
      const [level, x, y, first, count] = t.tiles.subarray(k, k + 5) as unknown as [number, number, number, number, number]
      const s = tileSize(level)
      let low = 1e9
      let high = -1e9
      for (let i = first; i < first + count; i++) {
        const z = t.records[i * 4 + 2]!
        const foot = (z & 65535) * 0.005 - 60
        low = Math.min(low, foot)
        high = Math.max(high, foot + ((z >>> 16) & 255) * 0.2)
      }
      const e = ROOT_MIN + x * s
      const n = ROOT_MIN + y * s
      const box = new Box3(new Vector3(e - 12, low - 2, -(n + s) - 12), new Vector3(e + s + 12, high + 4, -n + 12))
      this.tiles.push({ first: at + first, count, box, middle: box.getCenter(new Vector3()), d: 0, n: 0, held: 0, split: 0, side: -1, all: false, season: -1, from: new Vector3() })
    }
    this.signature.fill(0)
  }

  update(f: Frame): void {
    const d = this.drawing
    const day = dayOfYear(f.ms)
    if (day !== this.day) {
      this.day = day
      this.leaves(f.ms)
    }
    this.chooseNear(f)
    for (let i = 0; i < RADII.length; i++) this.castShade(i)
    d.show()
  }

  private leaves(ms: number): void {
    const { names, uniforms } = this.drawing
    const l = foliageOf(ms, names)
    uniforms['uLeafA']!.value = l.early
    uniforms['uLeafB']!.value = l.late
    uniforms['uBloom']!.value = l.bloom
    names.forEach((_, i) => {
      const leafy = (l.early[i * 4 + 3]! + l.late[i * 4 + 3]!) / 2 > LEAFY ? 1 : 0
      if (this.solid[i] !== leafy) this.season++
      this.solid[i] = leafy
    })
  }

  /** How many trees of a tile are wanted at a distance: the most important come first and stand in for the rest. */
  private wanted(t: Tile, d: number, thin: number): number {
    const keep = 1.16 * Math.min(1, thin / d) ** 1.3
    return keep >= 1 ? t.count : Math.min(t.count, Math.ceil((keep + 1 / 256) * t.count) + 1)
  }

  beforePass(camera: PerspectiveCamera, pass: 'main' | 'reflection'): void {
    const d = this.drawing
    if (!d.pictures) return
    this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    this.frustum.setFromProjectionMatrix(this.pv, camera.coordinateSystem, camera.reversedDepth)
    const eye = camera.position
    const main = pass === 'main'
    const thin = this.limits.thin * (main ? this.crowd : 0.4)
    d.uniforms['uThin']!.value = thin
    const seen = this.seen
    seen.length = 0
    let total = 0
    let sum = this.season + 1
    for (let i = 0; i < this.tiles.length; i++) {
      const t = this.tiles[i]!
      if (!this.frustum.intersectsBox(t.box)) continue
      t.d = t.box.distanceToPoint(eye)
      // Steps, so that a tile is not sorted again for every metre flown.
      t.n = Math.min(t.count, Math.ceil((this.wanted(t, t.d, thin) / t.count) * 12) * Math.ceil(t.count / 12))
      total += t.n
      sum = (Math.imul(sum, 31) + i * 64 + t.n) | 0
      seen.push(t)
    }
    if (main) {
      const room = this.limits.instances * 0.9
      const want = total > room ? Math.max(0.2, this.crowd * Math.min(1, (room / total) ** 0.8)) : Math.min(1, this.crowd * 1.04)
      this.crowd = want
      let changed = sum !== this.signature[0]
      seen.sort(farthest)
      let budget = 24
      for (const t of seen) if (this.arrange(t, eye, budget > 0)) (budget--, (changed = true))
      if (changed) {
        this.signature[0] = sum
        this.fillMain()
      }
    } else if (sum !== this.signature[1]) {
      this.signature[1] = sum
      d.mirror.count = 0
      for (const t of seen) append(d.mirror, this.identity, t.first, t.n)
      d.mirror.commit()
    }
    d.show()
  }

  private fillMain(): void {
    const { solid, soft } = this.drawing
    solid.count = soft.count = 0
    for (const t of this.seen) {
      const split = t.all ? 0 : t.split
      append(solid, this.order, t.first, split)
      append(soft, this.order, t.first + split, t.held - split)
    }
    solid.commit()
    soft.commit()
  }

  /**
   * Puts the wanted trees of a tile in drawing order: solid crowns first, then the see-through ones back to front.
   * Returns true if anything moved. Without leave to sort, a tile that is new keeps the order of the file.
   */
  private arrange(t: Tile, eye: Vector3, may: boolean): boolean {
    const all = t.d > this.limits.soft
    const dx = t.middle.x - eye.x
    const dz = t.middle.z - eye.z
    const close = t.d < 400
    const side = close ? -2 : Math.floor((Math.atan2(dz, dx) / (2 * Math.PI) + 1) * SIDES) % SIDES
    const same = t.held === t.n && t.season === this.season && t.all === all && t.side === side
    if (same && (!close || eye.distanceToSquared(t.from) < Math.max(1, (t.d * 0.05) ** 2))) return false
    if (!may && t.held === t.n && t.season === this.season && t.all === all) return false
    const records = this.drawing.records
    const place = new Float32Array(records.buffer)
    const { order, keys, solid } = this
    const l = Math.hypot(dx, dz) || 1
    let a = t.first
    let b = 0
    for (let i = 0; i < t.n; i++) {
      const j = (t.first + i) * 4
      if (!all && solid[records[j + 3]! & 31]) {
        order[a++] = t.first + i
        continue
      }
      const x = place[j]! - eye.x
      const z = place[j + 1]! - eye.z
      const far = close ? Math.hypot(x, z) : (x * dx + z * dz) / l
      keys[b++] = Math.round(Math.max(0, far + 200) * 16) * 65536 + i
    }
    const sorted = keys.subarray(0, b).sort()
    for (let k = b - 1; k >= 0; k--) order[a++] = t.first + (sorted[k]! % 65536)
    t.held = t.n
    t.split = t.n - b
    t.all = all
    t.season = this.season
    t.side = side
    t.from.copy(eye)
    return true
  }

  /** The trees around the viewer, thickest wood first, as many as the budget allows. */
  private chooseNear(f: Frame): void {
    const d = this.drawing
    const parts = d.skeletons
    const { thick, fine, leafy, twiggy } = d
    thick.count = fine.count = leafy.count = twiggy.count = 0
    const u = d.uniforms['uNear']!
    if (!parts || !d.pictures) {
      u.value = 0
      return
    }
    const eye = f.camera.position
    const { records } = d
    const place = new Float32Array(records.buffer)
    const { keys, limits } = this
    let n = 0
    for (const t of this.tiles) {
      if (t.box.distanceToPoint(eye) > limits.near) continue
      for (let i = t.first; i < t.first + t.count; i++) {
        const j = i * 4
        const z = records[j + 2]!
        const dx = place[j]! - eye.x
        const dy = (z & 65535) * 0.005 - 60 + ((z >>> 16) & 255) * 0.1 - eye.y
        const dz = place[j + 1]! - eye.z
        const q = dx * dx + dy * dy + dz * dz
        if (q < limits.near * limits.near && n < keys.length) keys[n++] = Math.round(q * 64) * 1048576 + i
      }
    }
    const list = keys.subarray(0, n).sort()
    // In a dense wood the circle shrinks until it holds no more trees than allowed.
    const reach = n > limits.trees ? Math.sqrt(Math.floor(list[limits.trees]! / 1048576) / 64) : limits.near
    this.near = f.still || Math.abs(this.near - reach) < 0.2 ? reach : this.near + (reach - this.near) * Math.min(1, f.dt * 3)
    if (this.near > reach) this.near = reach
    u.value = this.near
    n = Math.min(n, limits.trees)
    if (!n) return
    this.pv.multiplyMatrices(f.camera.projectionMatrix, f.camera.matrixWorldInverse)
    this.frustum.setFromProjectionMatrix(this.pv, f.camera.coordinateSystem, f.camera.reversedDepth)
    for (let attempt = 0; attempt < (f.still ? 6 : 1); attempt++) {
      thick.count = fine.count = leafy.count = twiggy.count = 0
      // Farthest first: the thin parts are blended.
      for (let k = n - 1; k >= 0; k--) this.buildNear(list[k]! % 1048576, Math.sqrt(Math.floor(list[k]! / 1048576) / 64), f.pixel, parts)
      const full = Math.max(thick.count, fine.count, leafy.count, twiggy.count) / thick.capacity
      if (full > 0.95) this.closeUp *= 1.25
      else {
        if (full < 0.75) this.closeUp = Math.max(1, this.closeUp * 0.99)
        break
      }
    }
    for (const l of [thick, fine, leafy, twiggy]) l.commit()
  }

  private buildNear(id: number, dist: number, pixel: number, parts: Skeletons): void {
    if (dist > this.near) return
    const d = this.drawing
    const j = id * 4
    const z = d.records[j + 2]!
    const model = d.records[j + 3]! & 31
    const place = new Float32Array(d.records.buffer, j * 4, 2)
    const height = ((z >>> 16) & 255) * 0.2
    const radius = (z >>> 24) * 0.2
    const [w0, wn, s0, sn] = parts.parts.subarray(model * 4, model * 4 + 4) as unknown as [number, number, number, number]
    if (!wn) return
    sphere.center.set(place[0]!, (z & 65535) * 0.005 - 60 + height / 2, place[1]!)
    sphere.radius = Math.max(height / 2, radius) * 1.3
    if (!this.frustum.intersectsSphere(sphere)) return
    const info = d.sizes[model]!
    const fat = Math.sqrt((height / info[0]) * (radius / info[1]))
    const close = Math.max(1, dist - sphere.radius)
    const far = dist + sphere.radius
    const thin = parts.thin
    const count = (r: number) => thicker(thin, w0, wn, r / fat)
    // Wood thinner than a good part of a pixel is a line; thinner than a fifth of one it is left to the sprays.
    push(d.thick, id, w0, 0, count(0.8 * pixel * close))
    const from = Math.floor(count(0.8 * pixel * far) / BLOCK) * BLOCK
    push(d.fine, id, w0, from, count(0.1 * this.closeUp * pixel * Math.max(close, dist * 0.7)))
    const share = Math.min(1, (13 / (this.closeUp * Math.max(1, dist - radius * 0.7))) ** 0.95)
    push(this.solid[model] ? d.leafy : d.twiggy, id, s0, 0, Math.max(Math.min(sn, 60), Math.ceil(sn * share)))
  }

  /** The trees whose shadow can fall into one cascade. Only looked for again once the cascade has moved. */
  private castShade(i: number): void {
    const d = this.drawing
    const list = d.shade[i]!
    const { engine } = this.ctx
    const dir = G.uKeyDir.value
    if (!d.pictures || dir.y <= 0) {
      list.count = 0
      return
    }
    const r = Math.min(engine.shadowReach * RADII[i]!, 9000)
    const step = r / 6
    const x = Math.round(engine.focus.x / step) * step
    const z = Math.round(engine.focus.z / step) * step
    const eye = engine.camera.position
    const hold = Math.max(20, step / 2)
    const now = [x, z, r, dir.x, dir.y, dir.z, Math.round(eye.x / hold) * 1e4 + Math.round(eye.z / hold), this.tiles.length]
    const held = this.cascades[i]!
    if (now.every((v, k) => Math.abs(v - held[k]!) < 1e-4)) return
    held.set(now)
    d.setCascade(i, r, (2 * r) / this.ctx.quality.shadowSize)
    // Axes of the light's view, as Shadows.ts sets them up.
    if (dir.y > 0.99) right.set(1, 0, 0)
    else right.set(dir.z, 0, -dir.x).normalize()
    up.crossVectors(dir, right)
    centre.set(x, engine.focus.y, z)
    list.count = 0
    for (const t of this.tiles) {
      const reach = r + t.box.min.distanceTo(t.box.max) / 2
      toTile.copy(t.middle).sub(centre)
      if (Math.abs(toTile.dot(right)) > reach || Math.abs(toTile.dot(up)) > reach) continue
      append(list, this.identity, t.first, this.wanted(t, Math.max(1, t.box.distanceToPoint(eye) - hold), this.limits.thinShade))
    }
    list.commit()
  }
}

const sphere = new Sphere()
const right = new Vector3()
const up = new Vector3()
const centre = new Vector3()
const toTile = new Vector3()
const farthest = (a: Tile, b: Tile) => b.d - a.d

function append(list: List, from: Uint32Array, first: number, n: number): void {
  n = Math.min(n, list.capacity - list.count)
  if (n <= 0) return
  list.data.set(from.subarray(first, first + n), list.count)
  list.count += n
}

/** Adds parts `from` to `to` of a tree, in blocks. */
function push(list: List, id: number, first: number, from: number, to: number): void {
  for (let k = from; k < to && list.count < list.capacity; k += BLOCK) {
    const at = list.count++ * 4
    list.data[at] = id
    list.data[at + 1] = first + k
    list.data[at + 2] = k
    list.data[at + 3] = to
  }
}

/** How many pieces of a list sorted by falling radius are thicker than r. */
export function thicker(thin: Float32Array, first: number, n: number, r: number): number {
  let lo = 0
  let hi = n
  while (lo < hi) {
    const m = (lo + hi) >> 1
    if (thin[first + m]! > r) lo = m + 1
    else hi = m
  }
  return lo
}
