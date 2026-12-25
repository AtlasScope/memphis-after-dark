/**
 * Everything that flies by itself, and the carp that try: the flocks of src/city/nature.ts, gulls behind the tows, herons at
 * the water's edge, pigeons on the squares.
 *
 * Two draw calls: twenty corners for every bird, and a modelled one of 690 triangles for those close by (the plain ones are
 * drawn once more in the river). Where a bird is and how it holds its wings follows in the vertex shader from the time
 * (bird.fly.glsl), so the processor only writes one row for each flock. The one thing that is not a function of time is
 * fright: whoever comes too close makes them scatter, and they return when it is quiet again.
 */
import {
  BufferAttribute,
  CustomBlending,
  DataTexture,
  DoubleSide,
  DynamicDrawUsage,
  FloatType,
  GLSL3,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  NearestFilter,
  OneFactor,
  OneMinusSrcAlphaFactor,
  RGBAFormat,
  ShaderMaterial,
  Vector3,
  type Ray,
} from 'three'
import { alongWay, carpPerMinute, CREATURES, flocksAt, gullsBehind, type Flock, type Shape, type Species, type Way } from '../city/nature'
import { clamp, damp, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { G, globals, SKY, SURFACE, type U } from '../render/globals'
import { LAYER_REFLECT } from '../render/Shadows'
import farFrag from '../render/shaders/bird.far.frag.glsl?raw'
import farVert from '../render/shaders/bird.far.vert.glsl?raw'
import fly from '../render/shaders/bird.fly.glsl?raw'
import nearFrag from '../render/shaders/bird.near.frag.glsl?raw'
import nearVert from '../render/shaders/bird.near.vert.glsl?raw'
import { MOVES, readFlyers, type Form } from './birds/forms'
import { bring, DOWN, Perches, tempo, type Perch } from './birds/perches'
import { gunzip } from './loader'
import type { River } from './River'
import type { Vessels } from './Vessels'
import type { Context, Followable, Frame, Pick, System } from './World'

const SHAPES: readonly Shape[] = ['vee', 'chain', 'loose', 'swirl', 'body', 'hunt']
/** The ways to be somewhere that need a boat or a place on the ground: after the shapes, as in bird.fly.glsl. */
const [TRAIL, STAND, FLOAT, LEAP] = [6, 7, 8, 9]

const ROWS = 64
const ACROSS = 8
/** Rows after the flocks for the places of those that stand, eight to a row. */
const SPOTS = 64
/** Seconds after which the clock of the wings starts anew: every beat fits into it a whole number of times. */
const TURN = 900
/** Meters around its base within which a flock is worth drawing at all. */
const REACH = 16000

/** One flock of this moment, as the shader needs it. */
interface Row {
  id: string
  species: Species
  style: number
  count: number
  /** Its middle now, roughly, and how far its birds are from it. */
  x: number
  y: number
  z: number
  wide: number
  away: number
  /** How many of them get the detailed mesh. */
  near: number
  flock?: Flock
  /** The way of the flock with heights of the scene. */
  way?: Way
  perch?: Perch
  /** What the shader reads: see flockAt() in bird.fly.glsl. */
  data: number[]
}

type Bare = Omit<Row, 'away' | 'near'>

/** Twenty corners: a spindle, a tail, two wings that bend at the wrist. Numbers as in bird.far.vert.glsl. */
const PLAIN = [0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 1, 5, 2, 1, 5, 3, 2, 5, 4, 3, 5, 1, 4, 5, 6, 7]
for (const at of [0, 2]) PLAIN.push(9 + at, 11 + at, 10 + at, 9 + at, 10 + at, 8 + at, 15 + at, 16 + at, 17 + at, 15 + at, 14 + at, 16 + at)

const round = (n: number): number => (n < 20 ? n : n < 100 ? Math.round(n / 5) * 5 : n < 1000 ? Math.round(n / 50) * 50 : Math.round(n / 500) * 500)
const WINDS = ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest']
const toward = (heading: number): string => WINDS[((Math.round((heading * 4) / Math.PI) % 8) + 8) % 8]!

export class Birds implements System {
  readonly name = 'birds'
  private ctx!: Context
  private forms = new Map<Species, { row: number; form: Form }>()
  private table = new Float32Array(ACROSS * (ROWS + SPOTS) * 4)
  private flocks = new DataTexture(this.table, ACROSS, ROWS + SPOTS, RGBAFormat, FloatType)
  private far?: Mesh<InstancedBufferGeometry, ShaderMaterial>
  private near?: Mesh<InstancedBufferGeometry, ShaderMaterial>
  private farOf!: InstancedBufferAttribute
  private nearOf!: InstancedBufferAttribute
  private tick: U<number> = { value: 0 }
  private eye: U<Vector3> = { value: new Vector3() }
  private perches!: Perches
  private rows: Row[] = []
  /** What is in the air, and who stands about, looked up again every second or two. */
  private flying: { flock: Flock; way: Way }[] = []
  private standing: Perch[] = []
  private wake = { gulls: 0, carp: 0 }
  private looked = { ms: NaN, levers: '', x: NaN, z: NaN, y: NaN }
  /** How frightened each flock is, 0 to 1, and how much that changes in a second. */
  private fear = new Map<string, { now: number; rate: number }>()
  private drawn = ''
  private most = { far: 5000, near: 150 }
  private ms = 0

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const { tier } = ctx.quality
    this.most = tier === 'low' ? { far: 1500, near: 40 } : tier === 'medium' ? { far: 3000, near: 80 } : this.most
    this.flocks.minFilter = this.flocks.magFilter = NearestFilter
    this.perches = new Perches({
      ground: (e, n) => ctx.engine.ground?.(e, n) ?? 20,
      water: (e, n) => ctx.world?.get<River>('river')?.levelAt(e, n) ?? G.uWaterLevel.value,
    })
    ctx.loader.add('models/birds.bin', 3.5, async (r) => this.build(await gunzip(r)))
  }

  private build(buffer: ArrayBuffer): void {
    const { engine, quality } = this.ctx
    const { forms, index, corners, kinds } = readFlyers(buffer)
    forms.forEach((form, row) => this.forms.set(form.name, { row, form }))
    const shared = { tFlocks: { value: this.flocks }, tKinds: { value: kinds }, uTick: this.tick, uEye: this.eye }
    const mesh = (name: string, order: Uint16Array | number[], count: number, room: number, vertex: string, fragment: string, uniforms: Record<string, U<unknown>>) => {
      const g = new InstancedBufferGeometry()
      // Only the number of the corner matters
      g.setAttribute('position', new BufferAttribute(new Float32Array(count * 3).map((_, i) => (i % 3 ? 0 : i / 3)), 3))
      g.setIndex(new BufferAttribute(order instanceof Uint16Array ? order : new Uint16Array(order), 1))
      const of = new InstancedBufferAttribute(new Uint16Array(room * 2), 2)
      of.setUsage(DynamicDrawUsage)
      g.setAttribute('aBird', of)
      g.instanceCount = 0
      const m = new Mesh(
        g,
        new ShaderMaterial({
          name,
          glslVersion: GLSL3,
          vertexShader: `#define MAD_NO_SHADE\n${vertex}`,
          fragmentShader: fragment,
          uniforms: { ...uniforms, ...shared },
          side: DoubleSide,
          transparent: true,
          blending: CustomBlending,
          blendSrc: OneFactor,
          blendDst: OneMinusSrcAlphaFactor,
        }),
      )
      m.frustumCulled = false
      m.visible = false
      engine.scene.add(m)
      return [m, of] as const
    }
    const seen = ['uBendCenter', 'uPixel', 'uClipY', 'uWind'] as const
    const lamps = ['tLight', 'uLightRect', 'uLightFarRect', 'uLampColor', 'uLampLevel', 'uWarmLevel'] as const
    const top = '#include <mad_common>\n#include <mad_vertex>\n#include <mad_sky>\n'
    ;[this.far, this.farOf] = mesh('birds far away', PLAIN, 20, this.most.far, `${top}#include <mad_lightmap>\n${fly}\n${farVert}`, farFrag, globals(...SKY, ...lamps, 'uKeyDir', 'uKeyColor', 'uCloudShadow', ...seen))
    ;[this.near, this.nearOf] = mesh('birds', index, corners.image.width, this.most.near, `#include <mad_common>\n#include <mad_vertex>\n${fly}\n${nearVert}`, nearFrag, { ...globals(...SURFACE, ...seen), tForms: { value: corners } })
    // After sky and water, before smoke, lights and rain
    this.far.renderOrder = 540
    this.near.renderOrder = 541
    if (quality.tier !== 'low') this.far.layers.enable(LAYER_REFLECT)
  }

  settled(): boolean {
    return !!this.far
  }

  update(f: Frame): void {
    this.ms = f.ms
    if (!this.far || !this.near) return
    const { camera } = f
    this.eye.value.copy(camera.position)
    this.tick.value = (f.ms / 1000) % TURN
    this.look(f)
    this.rows = this.gather(f)
    this.write(f)
  }

  /** Asks who is about. The answer holds for a second or two. */
  private look(f: Frame): void {
    const { levers } = this.ctx.city
    const { x, y, z } = f.camera.position
    const l = this.looked
    const key = `${levers.weather}|${levers.windFrom}|${levers.windSpeed}|${levers.riverClosed}|${levers.stage}`
    const moved = Math.hypot(x - l.x, y - l.y, z - l.z)
    if (Math.abs(f.ms - l.ms) < 1500 && key === l.levers && moved < 30 && !f.still) return
    this.looked = { ms: f.ms, levers: key, x, y, z }
    this.flying = flocksAt(f.ms, levers).map((flock) => ({ flock, way: { ...flock.way, up: flock.way.up + this.under(flock.way.e, flock.way.n) } }))
    this.wake = { gulls: gullsBehind(f.ms, levers), carp: carpPerMinute(f.ms) }
    const ground = this.ctx.engine.ground?.(x, -z) ?? 0
    this.standing = this.perches.around(f.ms, levers, x, -z, clamp(1500 - 1.2 * (y - ground), 0, 1500) * (this.ctx.quality.tier === 'low' ? 0.6 : 1), f.still)
  }

  private gather(f: Frame): Row[] {
    const rows: Row[] = []
    const { x, y, z } = f.camera.position
    const add = (row: Bare) => {
      const away = Math.max(0, Math.hypot(row.x - x, row.y - y, row.z - z) - row.wide)
      if (row.count > 0 && away < REACH && this.forms.has(row.species)) rows.push({ ...row, away, near: 0 })
    }
    for (const { flock, way } of this.flying) add(this.fly(flock, way, f.ms))
    for (const perch of this.standing) {
      bring(perch, f.ms)
      if (perch.shown > 0) add(this.stand(perch))
    }
    this.behind(f.ms, add)
    rows.sort((a, b) => a.away - b.away)
    return rows.length > ROWS ? rows.slice(0, ROWS) : rows
  }

  /** Height of whatever lies under a flock: they keep their distance from the ground, not from the sea. */
  private under(e: number, n: number): number {
    return Math.max(this.ctx.engine.ground?.(e, n) ?? 0, G.uWaterLevel.value)
  }

  private fly(flock: Flock, way: Way, ms: number): Bare {
    const { way: w, gap, species } = flock
    const base = way.up - w.up
    const t = (ms - w.ms) / 1000
    const stays = (flock.until - flock.from) / 2000
    const style = SHAPES.indexOf(flock.shape)
    // Where its middle is: behind the leader, or over the place it stays at
    const long = style === 0 ? Math.min(flock.count, 40) * gap[0] * 0.5 : style === 1 ? Math.min(flock.count, 18) * gap[0] : style === 2 ? gap[0] : 0
    const at = w.speed ? alongWay(way, ms - (long / w.speed) * 500) : { e: w.e, n: w.n, up: way.up, heading: 0 }
    const crowd = style === 0 ? long * 0.6 + flock.count * 0.25 : style === 1 ? long + (w.radius && t > 0 ? w.radius : 0) : style === 5 ? gap[0] * 1.3 : style === 4 ? gap[0] * 3 : gap[0] * 1.6 + w.radius
    // Terns dive to the water, the others drop to where they sleep
    const [climb, sink] = species === 'tern' ? [1, G.uWaterLevel.value + 0.1] : w.speed ? [w.climb, w.sink] : [0, base]
    return {
      id: flock.id,
      species,
      style,
      count: flock.count,
      x: at.e,
      y: at.up,
      z: -at.n,
      wide: crowd,
      flock,
      way,
      data: [way.e, way.up, -way.n, t, w.heading, w.speed, w.radius, w.turns, w.hand, climb, sink, style, w.driftE, -w.driftN, gap[0], gap[1], 0, flock.count, flock.seed & 4095, 0, 0, 1, 0, stays, 0, 0, 0, 0],
    }
  }

  private stand(p: Perch): Bare {
    // Whence they come and where they go: as in bird.fly.glsl
    const way = p.seed * 2.4
    return {
      id: p.id,
      species: p.species,
      style: p.float ? FLOAT : STAND,
      count: p.count,
      x: p.x + Math.sin(way) * p.off,
      y: p.y + p.up * p.high + 0.05 * p.off,
      z: p.z - Math.cos(way) * p.off,
      wide: 8 + p.up * p.around,
      perch: p,
      data: [p.x, p.y, p.z, p.t, 0, 0, 0, 0, 1, 0, p.y, p.float ? FLOAT : STAND, 0, p.leaving, 0, p.off, 0, p.count, p.seed, 0, 0, p.shown, 0, 0, 0, 0, p.around, p.high],
    }
  }

  /** Gulls that follow the tows, and carp that cannot stand their engines. */
  private behind(ms: number, add: (row: Bare) => void): void {
    const vessels = this.ctx.world?.get<Vessels>('vessels')
    if (!vessels) return
    const { gulls, carp } = this.wake
    if (gulls < 1 && carp < 0.5) return
    let room = 6
    for (const { boat, hull, spot, away } of vessels.afloat) {
      if (away > 5000 || room <= 0) break
      const { at, raw } = boat
      const pace = Math.hypot(at.ve - at.ce, at.vn - at.cn)
      // The current also runs past those that lie moored
      if (pace < 0.8 || Math.hypot(at.ve, at.vn) < 0.5 || boat.fade < 0.1 || raw.model === 'pontoon') continue
      room--
      const [x, z] = [spot.x - spot.sin * hull.astern, spot.z + spot.cos * hull.astern]
      const t = (ms / 1000) % 7200
      const row = (species: Species, style: number, count: number, every: number): Bare => ({
        id: `${species}-${boat.id}`,
        species,
        style,
        count,
        x: x - spot.sin * 24,
        y: spot.y + 4,
        z: z + spot.cos * 24,
        wide: 30,
        data: [x, spot.y, z, t, spot.h, 0, 0, 0, 1, 0, spot.y, style, 0, 0, 0, 0, 0, count, (hull.seed * 4093) & 4095, 0, 0, boat.fade, 0, every, at.ve, -at.vn, 0, 0],
      })
      const work = raw.tow || raw.kind === 'towboat' ? 1 : 0.4
      const follow = Math.round(gulls * work * (0.25 + 0.75 * hash01(hull.seed * 65521, 3)) * smoothstep(0.8, 2.2, pace))
      if (follow > 0) add(row('gull', TRAIL, follow, 0))
      // Each fish of the row jumps once in so many seconds
      const jumping = Math.min(6, Math.ceil(carp * 0.6))
      if (carp >= 0.5 && away < 900) add(row('carp', LEAP, jumping, (60 * jumping) / carp))
    }
  }

  /**
   * How frightened a flock is, and how much that changes in a second: standing ones take off when somebody comes close,
   * flying ones make way for whoever is among them.
   */
  private alarm(r: Row, f: Frame): readonly [now: number, rate: number] {
    if (r.style === LEAP) return [0, 0]
    const { x, y, z } = f.camera.position
    const s = this.fear.get(r.id) ?? { now: 0, rate: 0 }
    const { perch } = r
    if (!perch) {
      const wanted = r.away < 40 ? 1 : 0
      s.now = f.still ? wanted : damp(s.now, wanted, wanted > s.now ? 2.6 : 0.5, f.dt)
      this.keep(r.id, s)
      return [s.now < 0.004 ? 0 : s.now, 0]
    }
    let near = false
    if (r.away < 60) {
      const { spots, shy } = perch
      const above = Math.max(0, y - perch.y - 4) * 1.4
      // Once up they wait until the coast is clear. One startles all.
      const reach = shy * (s.now > 0 ? 2 : 1)
      for (let i = 0; i < spots.length && !near; i += 4) near = Math.hypot(spots[i]! - x, spots[i + 2]! - z, above) < reach
    }
    if (f.still) {
      s.now = near ? 1 : 0
      s.rate = 0
    } else {
      s.rate = damp(s.rate, near ? tempo(perch) : -DOWN * tempo(perch), 5, f.dt)
      const next = clamp(s.now + s.rate * f.dt)
      if (next === 0 || next === 1) s.rate = 0
      s.now = next
    }
    this.keep(r.id, s)
    return perch.up >= s.now ? [perch.up, perch.rising] : [s.now, s.rate]
  }

  private keep(id: string, s: { now: number; rate: number }): void {
    if (s.now > 0.002 || s.rate > 0) this.fear.set(id, s)
    else this.fear.delete(id)
  }

  private write(f: Frame): void {
    const { rows, table } = this
    let left = this.most.near
    let spots = 0
    let key = ''
    rows.forEach((r, i) => {
      const { row, form } = this.forms.get(r.species)!
      const { data } = r
      const limit = (form.far.half / (15 * f.pixel)) * (r.perch ? 4 : 1)
      r.near = r.away < limit * 1.15 ? Math.min(left, r.count) : 0
      left -= r.near
      data[16] = row
      data[19] = r.near
      ;[data[20], data[12]] = r.perch ? this.alarm(r, f) : [this.alarm(r, f)[0], data[12]!]
      if (r.perch) {
        const need = Math.ceil(r.count / ACROSS)
        if (spots + need > SPOTS) data[21] = 0
        else {
          data[22] = ROWS + spots
          table.set(r.perch.spots, (ROWS + spots) * ACROSS * 4)
          spots += need
        }
      }
      table.set(data, i * ACROSS * 4)
      key += `${r.id}:${r.count}:${r.near},`
    })
    this.flocks.needsUpdate = true
    if (key === this.drawn) return
    this.drawn = key
    // The nearest flocks come first; what does not fit are the last birds of the farthest
    const put = (mesh: Mesh<InstancedBufferGeometry>, of: InstancedBufferAttribute, many: (r: Row) => number) => {
      const a = of.array as Uint16Array
      let n = 0
      rows.forEach((r, i) => {
        for (let k = 0, end = many(r); k < end && n * 2 < a.length; k++, n++) {
          a[n * 2] = i
          a[n * 2 + 1] = k
        }
      })
      of.clearUpdateRanges()
      of.addUpdateRange(0, n * 2)
      of.needsUpdate = true
      mesh.geometry.instanceCount = n
      mesh.visible = n > 0
    }
    put(this.far!, this.farOf, (r) => r.count)
    put(this.near!, this.nearOf, (r) => r.near)
  }

  /** What the pointer reads, and for a flock on its way the camera that goes with it. */
  pick(ray: Ray, pixel: number): Pick | null {
    let best: { r: Row; d: number } | null = null
    const at = new Vector3()
    for (const r of this.rows) {
      const d = at.set(r.x, r.y, r.z).sub(ray.origin).dot(ray.direction)
      if (d < 1 || (best && d > best.d)) continue
      const off = ray.distanceToPoint(at.set(r.x, r.y, r.z))
      const half = this.forms.get(r.species)!.form.far.half
      // Birds too small to be seen cannot be meant
      if (half / d < pixel * 0.7) continue
      if (off < Math.min(r.wide, 14 + 0.25 * r.wide) * 0.75 + d * pixel * 9) best = { r, d }
    }
    if (!best) return null
    const { r, d } = best
    const c = CREATURES[r.species]
    const { flock } = r
    const speed = Math.round((flock?.way.speed || MOVES[r.species][7]) * 2.237)
    const title = r.count > 1 || r.style === LEAP ? c.name : c.one
    let detail = c.text
    if (flock?.way.speed) detail = `${r.count > 1 ? `About ${round(r.count)} of them` : 'One bird'}, heading ${toward(alongWay(flock.way, this.ms).heading)} at ${speed} miles an hour. ${c.text}`
    return { title, detail, basis: flock?.basis ?? c.basis, channel: 'river', at: at.set(r.x, r.y, r.z), distance: d, ...(flock?.way.speed ? { follow: this.follow(flock, r.way!) } : {}) }
  }

  private follow(flock: Flock, way: Way): Followable {
    const c = CREATURES[flock.species]
    return {
      id: `flock-${flock.id}`,
      channel: 'river',
      title: flock.count > 1 ? c.name : c.one,
      detail: flock.count > 1 ? `About ${round(flock.count)} on their way ${toward(way.heading)}` : `On its way ${toward(way.heading)}`,
      basis: flock.basis,
      length: flock.count > 1 ? 24 : 5,
      pose: (ms) => {
        if (ms < flock.from || ms >= flock.until) return null
        const p = alongWay(way, ms)
        return { x: p.e, y: p.up, z: -p.n, heading: p.heading, speed: way.speed }
      },
    }
  }

  /** One flock at most: the largest that is over the city now and will be for another two minutes. */
  followables(ms: number): Followable[] {
    let best: { flock: Flock; way: Way; score: number } | null = null
    for (const { flock, way } of this.rows) {
      if (!flock || !way?.speed || flock.count < 6 || ms < flock.from || ms > flock.until - 120000) continue
      const p = alongWay(way, ms)
      const away = Math.hypot(p.e, p.n)
      const score = Math.min(flock.count, 80) / 80 - away / 3000
      if (away < 5000 && (!best || score > best.score)) best = { flock, way, score }
    }
    return best ? [this.follow(best.flock, best.way)] : []
  }
}

