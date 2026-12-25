/**
 * The city forest. Each tree is one record on the graphics card. Close to the viewer it is drawn branch by branch,
 * further off as a picture of itself, and far away fewer and wider trees stand in for the rest.
 */
import { Box3, Frustum, Matrix4, Sphere, Vector3 } from 'three'
import type { PerspectiveCamera } from 'three'
import { lerp, smoothstep } from '../core/math'
import { dayOfYear } from '../core/time'
import { G } from '../render/globals'
import { roof } from '../render/Lighting'
import { RADII } from '../render/Shadows'
import type { Tier } from '../render/quality'
import { CROWDED, type Skeletons, type TreeTiles } from '../workers/trees.decode'
import { foliageOf, KINDS } from './foliage'
import { ROOT_MIN, ROOT_SIZE, tileSize } from './quadtree'
import { BLOCK, TreeDrawing, type Forms, type List } from './treeDrawing'
import type { EachSurface, HeightAt } from './landWindow'
import { CEILING, Undergrowth } from './Undergrowth'
import type { Ground } from './ground'
import { readJson } from './loader'
import type { Landmarks } from './Landmarks'
import type { Roads } from './Roads'
import type { Context, Frame, System } from './World'

interface Limits {
  /** Distance where trees begin to thin out, and the same for the shadows they cast. */
  thin: number
  thinShade: number
  /** Beyond this no crown leaves its depth, so that a thin rim of one never cuts into the next. Not on `low`: a call less. */
  soft: number
  /** Trees closer than this, but no more than so many, are drawn branch by branch. With a finer grid or a longer lens it is more. */
  near: number
  trees: number
  /** Blocks of 64 strips for all close-up parts together. */
  blocks: number
  /** Radius in pixels of the thinnest wood drawn. Coarser, and the sprays at the tips seem to float. */
  hair: number
  /** Pictures of trees in the view, in the river, and in each cascade of shadows. */
  instances: number
  mirror: number
  shade: number
  /** Trees with shade and leaves about their feet, and how far off. */
  feet: number
  reach: number
}
// Two triangles an instance and 128 a block: with grass at most 0.25 million on `low`, 1.25 million on `high`,
// and in the densest wood of the city 0.2 and 0.8 million.
// On `high` the close-up circle ends where a picture is hardly stretched any more: 9 cm a pixel, seen from 110 m.
const LIMITS: Record<Tier, Limits> = {
  low: { thin: 900, thinShade: 420, soft: 1e9, near: 66, trees: 150, blocks: 640, hair: 0.1, instances: 30000, mirror: 10000, shade: 8000, feet: 260, reach: 90 },
  medium: { thin: 1700, thinShade: 800, soft: 800, near: 100, trees: 520, blocks: 2100, hair: 0.07, instances: 80000, mirror: 24000, shade: 20000, feet: 900, reach: 160 },
  high: { thin: 3000, thinShade: 1500, soft: 1200, near: 140, trees: 1300, blocks: 4600, hair: 0.05, instances: 110000, mirror: 50000, shade: 45000, feet: 1800, reach: 240 },
  ultra: { thin: 4500, thinShade: 2200, soft: 1600, near: 150, trees: 1600, blocks: 6400, hair: 0.04, instances: 280000, mirror: 80000, shade: 80000, feet: 3000, reach: 250 },
}

/** Stops by which the aperture opens in a closed wood in full leaf, where a thirtieth of the daylight arrives, and metres ahead at which it is metered. */
const OPEN = 2.6
const AHEAD = [0, 8, 20, 36]

interface Index {
  count: number
  files: { name: string; at: number; count: number; priority: number }[]
}

interface Tile {
  first: number
  count: number
  /** Without the undergrowth, which comes last. */
  tall: number
  /** Share of the usual distance where this tile thins out. */
  thin: number
  box: Box3
  middle: Vector3
  /** Distance of the last look, and how many of its trees are wanted. */
  d: number
  n: number
  /** What `order` holds at present: how many, how many of those have leaves (in `cores`), from which side and in which season. */
  held: number
  split: number
  side: number
  all: boolean
  season: number
  from: Vector3
}

/** Trees that keep more than this share of their leaves are drawn as solid crowns. */
const LEAFY = 0.5
/** Their pictures serve from this share of the distance on: bare twigs have to stay crisp for longer than leaves. */
const LEAFY_NEAR = 0.85
/** Width of a pixel a metre away for which the limits are meant: 1080 rows over 50 degrees. */
const PIXEL = 0.00086
const SIDES = 16

export class Trees implements System {
  readonly name = 'trees'
  private ctx!: Context
  private limits!: Limits
  private index!: Index
  private drawing!: TreeDrawing
  private undergrowth!: Undergrowth
  private tiles: Tile[] = []
  private seen: Tile[] = []
  private shading: Tile[] = []
  private identity!: Uint32Array
  private order!: Uint32Array
  private cores!: Uint32Array
  private keys = new Float64Array(1 << 16)
  private frustum = new Frustum()
  private pv = new Matrix4()
  private busy = 0
  private day = -1
  private season = 0
  private solid = new Uint8Array(32).fill(1)
  /** Below 1 while more trees are in view than can be drawn. */
  private crowd = 1
  private still = false
  private near = 0
  /** Above 1 while the parts of close trees would not fit: how much coarser they are drawn; then below 1, how small the circle gets. */
  private closeUp = 1
  private circle = 1
  private signature = [0, 0]
  private heightAt: HeightAt | undefined
  private stood = new Float64Array(5)
  private readonly eachSurface: EachSurface = (...a) => this.ctx.world?.get<Roads>('roads')?.eachSurface(...a)
  private look = new Vector3()
  private cascades = RADII.map(() => new Float64Array(8))
  private seenFrom = new Float64Array(12)
  private now = new Float64Array(12)

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const { engine, loader, pool, quality } = ctx
    this.limits = LIMITS[quality.tier]
    const base = loader.base + 'trees/'
    const [index, forms] = await Promise.all(['index.json', 'forms.json'].map((f) => readJson<unknown>(base + f)))
    this.index = index as Index
    this.identity = Uint32Array.from({ length: this.index.count }, (_, i) => i)
    this.order = this.identity.slice()
    this.cores = this.identity.slice()
    const d = new TreeDrawing(engine.renderer, engine.scene, forms as Forms, this.index.count, this.limits, quality.highShadows)
    this.drawing = d
    this.undergrowth = new Undergrowth(engine.scene, quality.tier, d.uniforms, d.land, quality.highShadows)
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
    for (let k = 0; k < t.tiles.length; k += 6) {
      const [level, x, y, first, count, tall] = t.tiles.subarray(k, k + 6) as unknown as [number, number, number, number, number, number]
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
      const crowd = (t.records[first * 4 + 3]! >>> 6) & 3
      this.tiles.push({
        first: at + first,
        count,
        tall,
        thin: CROWDED ** crowd,
        box,
        middle: box.getCenter(new Vector3()),
        d: 0,
        n: 0,
        held: 0,
        split: 0,
        side: -1,
        all: false,
        season: -1,
        from: new Vector3(),
      })
    }
    this.signature.fill(0)
  }

  update(f: Frame): void {
    const d = this.drawing
    this.still = f.still
    const day = dayOfYear(f.ms)
    if (day !== this.day) {
      this.day = day
      this.leaves(f.ms)
    }
    this.stand(f)
    this.chooseNear(f)
    for (let i = 0; i < RADII.length; i++) this.castShade(i)
    d.show()
  }

  /** What stands and lies on the ground close by: grass, fallen leaves, the shade at the foot of each tree. */
  private stand(f: Frame): void {
    const d = this.drawing
    const { feet, land, landWide } = d
    const ground = this.ctx.world?.get<Ground>('ground')?.terrain
    if (ground) this.heightAt ??= (e, n) => ground.heightAt(e, n)
    const { x, y, z } = f.camera.position
    const above = this.heightAt && d.pictures ? y - this.heightAt(x, -z) : 1e9
    this.undergrowth.show(above)
    const { reach } = this.limits
    this.adapt(f, above)
    if (!this.heightAt || above > reach) {
      feet.count = 0
      this.stood.fill(0)
      return
    }
    land.update(x, z, this.heightAt, f.still)
    landWide.update(x, z, this.heightAt, f.still)
    // The list only changes with the place; the patches fade out before its edge.
    const { now } = this
    now[0] = Math.round(x / 8)
    now[1] = Math.round(y / 8)
    now[2] = Math.round(z / 8)
    now[3] = this.tiles.length
    now[4] = this.ctx.world?.get<Roads>('roads')?.changes ?? 0
    if (!moved(this.stood, now, 0)) return
    const { place } = d
    feet.count = 0
    for (const t of this.tiles) {
      if (t.box.distanceToPoint(f.camera.position) > reach) continue
      for (let i = t.first; i < t.first + t.tall && feet.count < feet.capacity; i++) {
        const dx = place[i * 4]! - x
        const dz = place[i * 4 + 1]! - z
        if (dx * dx + dz * dz < reach * reach) feet.data[feet.count++] = i
      }
    }
    feet.commit()
    land.wood(x, z, feet.data, feet.count, place, d.records)
    if (above < CEILING + 10) land.pave(x, z, this.eachSurface, this.ctx.world?.get<Landmarks>('landmarks')?.kept(x, -z, 66)) // ten metres hold at least one step of the list
  }

  /** Under a closed roof of leaves the aperture opens by day, as a photographer's would and as it does in dark streets at night. */
  private adapt(f: Frame, above: number): void {
    const leaves = 1 - G.uSeason.value.y
    let stops = 0
    if (above < 18 && leaves > 0) {
      const { x, z } = f.camera.position
      const look = f.camera.getWorldDirection(this.look)
      const flat = Math.hypot(look.x, look.z) || 1
      let share = 0
      for (const d of AHEAD) share += this.drawing.land.woodAt(x + (look.x / flat) * d, z + (look.z / flat) * d) / AHEAD.length
      stops = OPEN * leaves * smoothstep(0.62, 0.9, share) * (1 - smoothstep(10, 18, above)) * smoothstep(-5, 3, f.light.sun.altitude)
    }
    roof.stops = f.still ? stops : lerp(stops, roof.stops, Math.exp(-f.dt * 1.4))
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

  /** How many trees of a tile are wanted at a distance: the most important come first and stand in for the rest, but for the undergrowth. */
  private wanted(t: Tile, d: number, thin: number): number {
    const keep = 1.16 * Math.min(1, (thin * t.thin) / d) ** 1.3
    return keep >= 1 ? t.count : Math.min(t.tall, Math.ceil((keep + 1 / 256) * t.tall) + 1)
  }

  /** The distance where thinning has to begin so that the trees of these tiles find room in a list; sets their `n`. */
  private fit(tiles: Tile[], thin: number, room: number): number {
    for (let i = 0; ; i++) {
      let total = 0
      for (const t of tiles) total += t.n = this.wanted(t, t.d, thin)
      if (total <= room || i > 5) return thin
      thin *= (room / total) ** 0.85
    }
  }

  beforePass(camera: PerspectiveCamera, pass: 'main' | 'reflection'): void {
    if (!this.drawing.pictures) return
    this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    this.frustum.setFromProjectionMatrix(this.pv, camera.coordinateSystem, camera.reversedDepth)
    this.seen.length = 0
    for (const t of this.tiles) {
      if (!this.frustum.intersectsBox(t.box)) continue
      t.d = t.box.distanceToPoint(camera.position)
      this.seen.push(t)
    }
    if (pass === 'main') this.listMain(camera.position)
    else this.listMirror()
    this.drawing.show()
  }

  private listMain(eye: Vector3): void {
    const { seen, limits } = this
    const thin = limits.thin * this.crowd
    this.drawing.uniforms['uThin']!.value = thin
    let total = 0
    let sum = this.season + 1
    for (const t of seen) {
      // Steps, so that a tile is not sorted again for every metre flown.
      t.n = Math.min(t.count, Math.ceil((this.wanted(t, t.d, thin) / t.count) * 12) * Math.ceil(t.count / 12))
      total += t.n
      sum = (Math.imul(sum, 31) + t.first + t.n) | 0
    }
    const room = limits.instances * 0.9
    // Between these bounds it rests: growing right up to the limit would make the forest breathe.
    if (total > room) this.crowd = Math.max(0.2, this.crowd * (room / total) ** 0.8)
    else if (total < room * 0.86) this.crowd = Math.min(1, this.crowd * 1.02)
    let changed = sum !== this.signature[0]
    seen.sort(farthest)
    let budget = this.still ? Infinity : 32
    for (let i = seen.length - 1; i >= 0; i--) {
      if (!this.arrange(seen[i]!, eye, budget > 0)) continue
      budget--
      changed = true
    }
    if (!changed) return
    this.signature[0] = sum
    this.fillMain()
  }

  private listMirror(): void {
    const { mirror, uniforms } = this.drawing
    uniforms['uThin']!.value = this.fit(this.seen, this.limits.thin * 0.4, mirror.capacity)
    let sum = 1
    for (const t of this.seen) sum = (Math.imul(sum, 31) + t.first + t.n) | 0
    if (sum === this.signature[1]) return
    this.signature[1] = sum
    mirror.count = 0
    for (const t of this.seen) append(mirror, this.identity, t.first, t.n)
    mirror.commit()
  }

  private fillMain(): void {
    const { far, solid, soft } = this.drawing
    far.count = solid.count = soft.count = 0
    for (const t of this.seen) {
      if (t.all) {
        append(far, this.order, t.first, t.held)
        continue
      }
      append(soft, this.order, t.first, t.held)
    }
    for (let k = this.seen.length - 1; k >= 0; k--) append(solid, this.cores, this.seen[k]!.first, this.seen[k]!.split)
    far.commit()
    solid.commit()
    soft.commit()
  }

  /**
   * Puts the wanted trees of a tile in drawing order, back to front, and those with leaves once more the other way round.
   * Returns true if anything moved. Without leave to sort, the trees of a tile that is new stand in the order of the
   * file until its turn comes: a turn of the head must not cost a hitch.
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
    const { records, place } = this.drawing
    const { order, cores, keys, solid } = this
    const l = Math.hypot(dx, dz) || 1
    if (may) {
      for (let i = 0; i < t.n; i++) {
        const j = (t.first + i) * 4
        const x = place[j]! - eye.x
        const z = place[j + 1]! - eye.z
        const far = close ? Math.hypot(x, z) : (x * dx + z * dz) / l
        keys[i] = Math.round(Math.max(0, far + 200) * 16) * 65536 + i
      }
      const sorted = keys.subarray(0, t.n).sort()
      for (let k = t.n - 1, a = t.first; k >= 0; k--) order[a++] = t.first + (sorted[k]! % 65536)
    } else for (let i = t.first; i < t.first + t.n; i++) order[i] = i
    let leafy = 0
    if (!all) for (let k = t.first + t.n - 1; k >= t.first; k--) if (solid[records[order[k]! * 4 + 3]! & 31]) cores[t.first + leafy++] = order[k]!
    t.held = t.n
    t.split = leafy
    t.all = all
    t.season = this.season
    t.side = may ? side : -1
    t.from.copy(eye)
    return true
  }

  /** The trees around the viewer, thickest wood first, as many as the budget allows. */
  private chooseNear(f: Frame): void {
    const d = this.drawing
    const { skeletons, records, place, parts } = d
    const u = d.uniforms['uNear']!.value as Float32Array
    if (!skeletons || !d.pictures) return
    const { keys, limits, now } = this
    const { position: eye, quaternion: turn, projectionMatrix: lens } = f.camera
    const zoom = Math.min(2, Math.max(1, PIXEL / f.pixel))
    const within = limits.near * zoom
    const most = Math.round(limits.trees * zoom * zoom)
    eye.toArray(now, 0)
    turn.toArray(now, 3)
    now[7] = lens.elements[0]!
    now[8] = lens.elements[5]!
    now[9] = f.pixel
    now[10] = this.season * 1e4 + this.tiles.length
    now[11] = this.near + this.closeUp * 1e3 + this.circle * 1e6
    if (!moved(this.seenFrom, now, 1e-5) && !f.still) return
    let n = 0
    for (let k = 0; k < this.tiles.length; k++) {
      const t = this.tiles[k]!
      if (t.box.distanceToPoint(eye) > within) continue
      for (let i = t.first; i < t.first + t.count; i++) {
        const j = i * 4
        const z = records[j + 2]!
        const dx = place[j]! - eye.x
        const dy = (z & 65535) * 0.005 - 60 + ((z >>> 16) & 255) * 0.1 - eye.y
        const dz = place[j + 1]! - eye.z
        const q = dx * dx + dy * dy + dz * dz
        if (q < within * within && n < keys.length) keys[n++] = Math.round(q * 64) * 1048576 + i
      }
    }
    const list = keys.subarray(0, n).sort()
    // In a dense wood the circle shrinks until it holds no more trees than allowed.
    const room = n > most ? Math.sqrt(Math.floor(list[most]! / 1048576) / 64) : within
    n = Math.min(n, most)
    this.pv.multiplyMatrices(lens, f.camera.matrixWorldInverse)
    this.frustum.setFromProjectionMatrix(this.pv, f.camera.coordinateSystem, f.camera.reversedDepth)
    let ease = f.still ? 1 : Math.min(1, f.dt * 3)
    for (let attempt = 0; attempt < 24; attempt++) {
      const reach = Math.min(room, within * this.circle)
      // Never past the last tree of the list: the ones behind it have no branches, and need their pictures.
      this.near = Math.abs(this.near - reach) < 0.2 ? reach : Math.min(room, this.near + (reach - this.near) * ease)
      ease = 0
      for (let i = 0; i < u.length; i++) u[i] = this.reach(i)
      let blocks = 0
      for (const l of parts) l.count = 0
      // Farthest first: the thin parts are blended.
      for (let k = n - 1; k >= 0; k--) this.buildNear(list[k]! % 1048576, Math.sqrt(Math.floor(list[k]! / 1048576) / 64), f.pixel, skeletons)
      for (const l of parts) blocks += l.count
      const full = blocks / limits.blocks
      // Too much: first coarser, then in a smaller circle, one step a frame unless parts are missing.
      if (full > 0.95) {
        const step = Math.min(1.5, Math.max(1.12, Math.sqrt(full)))
        if (this.closeUp < 2) this.closeUp = Math.min(2.2, this.closeUp * step)
        else this.circle *= step ** -0.6
        if (f.still || full > 1.5) {
          ease = 1
          continue
        }
      } else if (full < 0.75) {
        if (this.circle < 1) this.circle = Math.min(1, this.circle * 1.01)
        else this.closeUp = Math.max(1, this.closeUp * 0.99)
      }
      break
    }
    for (const l of parts) l.commit()
  }

  /** Trees of one model closer than this are drawn branch by branch. */
  private reach(model: number): number {
    return this.near * (this.solid[model] ? LEAFY_NEAR : 1)
  }

  private buildNear(id: number, dist: number, pixel: number, s: Skeletons): void {
    const d = this.drawing
    const j = id * 4
    const z = d.records[j + 2]!
    const model = d.records[j + 3]! & 31
    if (dist > this.reach(model)) return
    const height = ((z >>> 16) & 255) * 0.2
    const radius = (z >>> 24) * 0.2
    const wood = s.parts[model * 4]!
    const pieces = s.parts[model * 4 + 1]!
    const spray = s.parts[model * 4 + 2]!
    const sprays = s.parts[model * 4 + 3]!
    if (!pieces) return
    sphere.center.set(d.place[j]!, (z & 65535) * 0.005 - 60 + height / 2, d.place[j + 1]!)
    sphere.radius = Math.max(height / 2, radius) * 1.3
    if (!this.frustum.intersectsSphere(sphere)) return
    const info = d.sizes[model]!
    const fat = Math.sqrt((height / info[0]) * (radius / info[1]))
    const close = Math.max(1, dist - sphere.radius)
    const far = dist + sphere.radius
    // Wood thinner than a good part of a pixel is a line; thinner than a fifth of one it is left to the sprays.
    push(d.thick, id, wood, 0, thicker(s.thin, wood, pieces, (0.8 * pixel * close) / fat))
    const from = Math.floor(thicker(s.thin, wood, pieces, (0.8 * pixel * far) / fat) / BLOCK) * BLOCK
    // Leaves hide most of the wood, and need the more sprays.
    const leafy = this.solid[model]!
    push(d.fine, id, wood, from, thicker(s.thin, wood, pieces, (this.limits.hair * (leafy ? 4 : 1) * this.closeUp * pixel * Math.max(close, dist * 0.7)) / fat))
    const share = Math.min(1, ((leafy ? 40 : 13) / (this.closeUp * Math.max(1, dist - radius * 0.7))) ** 0.95)
    push(leafy ? d.leafy : d.twiggy, id, spray, 0, Math.max(Math.min(sprays, 60), Math.ceil(sprays * share)))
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
    const { now } = this
    now[0] = x
    now[1] = z
    now[2] = r
    dir.toArray(now, 3)
    now[6] = Math.round(eye.x / hold) * 1e4 + Math.round(eye.z / hold)
    now[7] = this.tiles.length
    if (!moved(this.cascades[i]!, now, 1e-4)) return
    // Axes of the light's view, as Shadows.ts sets them up.
    if (dir.y > 0.99) right.set(1, 0, 0)
    else right.set(dir.z, 0, -dir.x).normalize()
    up.crossVectors(dir, right)
    centre.set(x, engine.focus.y, z)
    const { shading } = this
    shading.length = 0
    for (const t of this.tiles) {
      const reach = r + t.box.min.distanceTo(t.box.max) / 2
      toTile.copy(t.middle).sub(centre)
      if (Math.abs(toTile.dot(right)) > reach || Math.abs(toTile.dot(up)) > reach) continue
      t.d = Math.max(1, t.box.distanceToPoint(eye) - hold)
      shading.push(t)
    }
    d.setCascade(i, r, (2 * r) / this.ctx.quality.shadowSize, this.fit(shading, this.limits.thinShade, list.capacity))
    list.count = 0
    for (const t of shading) append(list, this.identity, t.first, t.n)
    list.commit()
  }
}

const sphere = new Sphere()
const right = new Vector3()
const up = new Vector3()
const centre = new Vector3()
const toTile = new Vector3()
const farthest = (a: Tile, b: Tile) => b.d - a.d

/** Whether anything differs from what was held; if so, that is what is held from now on. */
function moved(held: Float64Array, now: Float64Array, slack: number): boolean {
  let same = true
  for (let i = 0; i < held.length; i++) if (!(Math.abs(held[i]! - now[i]!) <= slack)) same = false
  if (!same) for (let i = 0; i < held.length; i++) held[i] = now[i]!
  return !same
}

function append(list: List, from: Uint32Array, first: number, n: number): void {
  const end = Math.min(list.count + n, list.capacity)
  while (list.count < end) list.data[list.count++] = from[first++]!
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
