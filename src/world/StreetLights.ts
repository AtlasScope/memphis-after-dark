/** Street lamps and everything else that lights the ground: the map of their light and the lamps themselves. */
import { AdditiveBlending, BufferAttribute, DynamicDrawUsage, Frustum, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Matrix4, Mesh, ShaderMaterial, Box3, Vector3, Vector4, type Texture } from 'three'
import { clamp, lerp, smoothstep } from '../core/math'
import { G, SKY, globals } from '../render/globals'
import { pupil } from '../render/Lighting'
import { LightMap, blankLightMap } from '../render/LightMap'
import { LAYER_REFLECT } from '../render/Shadows'
import vert from '../render/shaders/lamp.vert.glsl?raw'
import frag from '../render/shaders/lamp.frag.glsl?raw'
import { WEIGHT, again, cameraShare, deadShare, ledShare, ledSharePrivate, poolRadius, type Arranged, type LampKind, type Lamps, type LightInfo } from './lights.decode'
import { Festive, clock, floodlights } from './Festive'
import { LampPosts } from './LampPosts'
import { gunzip, loadLookup, type LookupOptions } from './loader'
import { loadBundle } from './Solid'
import type { Ground } from './ground'
import type { Context, Frame, System } from './World'

/** Share of the light that leaves a lamp backwards, away from its arm. */
const BACK: Record<string, number> = { cobra: 0.55, arterial: 0.5, highway: 0.5, mast: 0.12, wallpack: 0, tower: 0.05, stadium: 0.05, billboard: 0 }

/** All lamps in one buffer, sorted by cell and by their place in the order of thinning. */
export class LampField {
  readonly mesh: Mesh
  readonly material: ShaderMaterial
  /** Distance up to which all lamps are drawn, share of LED in the city's, nothing, twinkle. */
  readonly reach = new Vector4(9000, 1, 0, 0)
  /** Floodlights at the ballpark and at the stadium, camera boxes put up so far, 1 when nothing shall flash. */
  readonly game = new Vector4()
  drawn = 0
  /** Where the distance in `reach` is heading. */
  private goal = 9000
  private geometry = new InstancedBufferGeometry()
  private head: InstancedBufferAttribute
  private lamp: InstancedBufferAttribute
  readonly cells: { start: number; count: number; box: Box3 }[]
  private frustum = new Frustum()
  private grown = new Matrix4()
  private look = new Vector3()
  private last = { at: new Vector3(1e9, 0, 0), look: new Vector3(), fov: 0, dead: 0 }
  // The cells in view, their distance squared and how many of their lamps are drawn.
  private seen: Uint16Array
  private far: Float32Array
  private counts: Int32Array

  constructor(
    lamps: Lamps,
    readonly all: Arranged,
    kinds: LampKind[],
    private capacity: number,
  ) {
    const g = this.geometry
    g.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3))
    g.setIndex([0, 1, 2, 0, 2, 3])
    this.head = new InstancedBufferAttribute(new Float32Array(capacity * 3), 3)
    this.lamp = new InstancedBufferAttribute(new Uint8Array(capacity * 4), 4)
    this.head.setUsage(DynamicDrawUsage)
    this.lamp.setUsage(DynamicDrawUsage)
    g.setAttribute('aHead', this.head)
    g.setAttribute('aLamp', this.lamp)
    g.instanceCount = 0
    const table = kinds.flatMap((k) => {
      const owner = ['city', 'private', 'event', 'stadium', 'police'].indexOf(k.own)
      return [new Vector4(...(k.cd[0] as [number, number, number, number])), new Vector4(...(k.cd[1] as [number, number, number, number])), new Vector4(k.klm[0], k.klm[1], k.size, BACK[k.name] ?? 1), new Vector4(owner, k.map, WEIGHT[k.name] ?? 1, poolRadius(k))]
    })
    this.material = new ShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: vert,
      fragmentShader: frag,
      defines: { KINDS: kinds.length },
      uniforms: {
        ...globals(...SKY, 'tLight', 'uLightRect', 'uLightFarRect', 'uLampColor', 'uLampLevel', 'uWarmLevel', 'uBendCenter', 'uPixel', 'uLampOn', 'uClipY'),
        uKinds: { value: table },
        uLamps: { value: this.reach },
        uGame: { value: this.game },
      },
      transparent: true,
      depthWrite: false,
      blending: AdditiveBlending,
      premultipliedAlpha: true,
    })
    this.mesh = new Mesh(g, this.material)
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 600
    this.mesh.layers.enable(LAYER_REFLECT)
    this.seen = new Uint16Array(lamps.cells.length)
    this.far = new Float32Array(lamps.cells.length)
    this.counts = new Int32Array(lamps.cells.length)
    this.cells = lamps.cells.map(({ start, count }, i) => ({ start, count, box: new Box3(new Vector3().fromArray(all.boxes, i * 6), new Vector3().fromArray(all.boxes, i * 6 + 3)) }))
  }

  /** Counts the lamps to draw in each cell in view if all of them were drawn up to a distance; returns their sum. */
  private within(reach: number, inView: number): number {
    const { place } = this.all
    let total = 0
    for (let i = 0; i < inView; i++) {
      const c = this.cells[this.seen[i]!]!
      const keep = (reach * reach) / this.far[i]!
      let lo = 0
      let hi = c.count
      while (lo < hi) {
        const mid = (lo + hi) >> 1
        if (place[c.start + mid]! < keep) lo = mid + 1
        else hi = mid
      }
      this.counts[i] = lo
      total += lo
    }
    return total
  }

  /** The longest distance up to `most` with no more than `room` lamps, found closely enough that it glides along with the camera. */
  private fit(most: number, inView: number, room: number): number {
    if (this.within(most, inView) <= room) return most
    let less = 0
    let more = most
    for (let i = 0; i < 14; i++) {
      const mid = (less + more) / 2
      if (this.within(mid, inView) > room) more = mid
      else less = mid
    }
    this.within(less, inView)
    return less
  }

  /** Lets the thinning follow the last choice within half a second, so that no lamp comes or goes at once. */
  ease(dt: number, instant: boolean): void {
    this.reach.x = instant ? this.goal : lerp(this.goal, this.reach.x, Math.exp(-dt * 5))
  }

  /** Copies the lamps in view into the buffer that is drawn, nearer cells with more of their lamps. */
  select(f: Frame, dead: number): void {
    const cam = f.camera
    const look = cam.getWorldDirection(this.look)
    const l = this.last
    const moved = cam.position.distanceTo(l.at)
    // A long lens has a narrow margin and brings more distant lamps closer.
    const lens = Math.max(1, lensOf(cam.fov))
    if (moved < (60 + cam.position.y * 0.02) / lens && look.dot(l.look) > Math.cos(0.054 / lens) && Math.abs(cam.fov - l.fov) < 0.5 / lens && dead === l.dead) return
    l.at.copy(cam.position)
    l.look.copy(look)
    l.fov = cam.fov
    l.dead = dead
    // A little wider than the view, so that turning does not show an edge.
    this.grown.copy(cam.projectionMatrix)
    this.grown.elements[0]! *= 0.8
    this.grown.elements[5]! *= 0.8
    this.grown.multiply(cam.matrixWorldInverse)
    this.frustum.setFromProjectionMatrix(this.grown, cam.coordinateSystem, cam.reversedDepth)
    const { cells, seen, far, counts } = this
    let inView = 0
    for (let i = 0; i < cells.length; i++) {
      const d = cells[i]!.box.distanceToPoint(cam.position)
      if (d > 400 && !this.frustum.intersectsBox(cells[i]!.box)) continue
      seen[inView] = i
      far[inView++] = Math.max(d, 1) ** 2
    }
    this.goal = this.fit(this.want * Math.min(lens, 4), inView, this.capacity * 0.92)
    // The buffer holds a few more: those that fade in on the way to the next choice, or fade out because fewer fit than before.
    const held = this.fit(Math.max(this.goal * 1.04, this.reach.x), inView, this.capacity)
    if (held < this.reach.x) this.reach.x = held
    const { heads: allHeads, bytes, luck: chance } = this.all
    let at = 0
    const heads = this.head.array as Float32Array
    const lampsOut = this.lamp.array as Uint8Array
    for (let i = 0; i < inView; i++) {
      const c = cells[seen[i]!]!
      const n = Math.min(counts[i]!, this.capacity - at)
      heads.set(allHeads.subarray(c.start * 3, (c.start + n) * 3), at * 3)
      lampsOut.set(bytes.subarray(c.start * 4, (c.start + n) * 4), at * 4)
      for (let j = 0; j < n; j++) {
        const luck = chance[c.start + j]!
        if (luck < dead) lampsOut[(at + j) * 4]! += luck < dead * 0.12 ? 64 : 32
      }
      at += n
    }
    this.drawn = at
    this.geometry.instanceCount = at
    for (const a of [this.head, this.lamp]) {
      a.clearUpdateRanges()
      a.addUpdateRange(0, at * a.itemSize)
      a.needsUpdate = true
    }
  }

  /** Distance to which every lamp of average brightness is drawn if there is room. */
  want = 9000
}

/** How much closer things look than in the usual picture, which is 46 degrees high. */
const lensOf = (fov: number) => 0.4245 / Math.tan((fov * Math.PI) / 360)

// Every surface samples the light map, also when this system is left out.
G.tLight.value = blankLightMap()

const SODIUM = new Vector3(1.34, 0.74, 0.2)
/** Lamps of 3000 K as a camera set to about 3500 K sees them, before the white balance of the night in Lighting.ts. */
const LED = new Vector3(1.17, 0.92, 0.65)

export class StreetLights implements System {
  readonly name = 'streetlights'
  map: LightMap | null = null
  field: LampField | null = null
  posts: LampPosts[] = []
  festive: Festive | null = null
  /** Set for visitors who prefer less motion. */
  calm = false
  private ctx: Context | null = null
  private near = { e: 0, n: 0 }
  private middle = { e: 0, n: 0 }
  private lit = { through: 0, led: 0, dead: 0, game: 0, old: 0 }
  private look = new Vector3()
  private metered = { at: new Vector3(1e9, 0, 0), look: new Vector3(), lens: 1, version: -1, out: 0, open: 1, lit: 1 }
  private feeders: Texture | null = null
  private districts: Districts | null = null

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const base = ctx.loader.base + 'light/'
    const small = ctx.quality.textureScale < 1
    const info = await again(async () => {
      const r = await fetch(base + 'light.json')
      if (!r.ok) throw new Error(`light.json: ${r.status}`)
      return (await r.json()) as LightInfo
    })
    const map = new LightMap(ctx.engine.renderer, new URL(base, location.href).href, info, small ? 64 : 128)
    // Without the glow over the city and the map of its power districts the lamps still burn.
    const extra = (name: string, o: LookupOptions) =>
      again(() => loadLookup(base + name, o)).catch((e: unknown) => {
        console.warn('Could not load', name, e)
        return null
      })
    const [glow, feeders, { lamps, arranged }] = await Promise.all([extra('glow.webp', { anisotropy: 4 }), extra('feeders.png', { codes: true }), map.lamps])
    if (glow) G.tCityGlow.value = glow
    if (feeders) G.tFeeder.value = this.feeders = feeders
    const [e0, n0, e1, n1] = info.glow as [number, number, number, number]
    G.uGlowRect.value.set(e0, n0, 1 / (e1 - e0), 1 / (n1 - n0))
    this.field = new LampField(lamps, arranged, info.kinds, small ? 15000 : 60000)
    this.field.want = small ? 3500 : 9000 * Math.sqrt(ctx.quality.detail)
    ctx.engine.scene.add(this.field.mesh)
    this.map = map
    ctx.loader.add('light/festive.bin', 4, async (r) => {
      this.festive = new Festive(await gunzip(r))
      for (const m of this.festive.meshes) ctx.engine.scene.add(m)
    })
    // The posts may come later: nobody misses them from the air.
    void loadBundle(ctx, 'light/posts.bin', 3).then((bundle) => {
      const d = ctx.quality.detail
      const near = [
        new LampPosts(ctx, bundle, lamps, info.kinds, { reach: 160 + 90 * Math.min(d, 1), stride: 14, step: 0.008, corners: small ? 14000 : 42000, tall: false }),
        new LampPosts(ctx, bundle, lamps, info.kinds, { reach: 500 + 600 * Math.min(d, 1), stride: 70, step: 0.04, corners: small ? 5000 : 16000, tall: true }),
      ]
      // Whoever zooms in from the pavement sees the row go on. Without a long lens these are not drawn.
      const beyond = near.map((p) => new LampPosts(ctx, bundle, lamps, info.kinds, { ...p.o, step: p.o.step * (p.o.tall ? 4 : 5), beyond: p }))
      this.posts = [...near, ...beyond]
      for (const p of this.posts) ctx.engine.scene.add(p.mesh)
    })
  }

  update(f: Frame): void {
    const { map, field } = this
    if (!map || !field) return
    const led = ledShare(f.ms)
    const dead = deadShare(f.ms)
    G.uLampColor.value.lerpVectors(SODIUM, LED, led)
    G.uWarmLevel.value *= openShops(G.uHour.value)

    // The fine square lies a little ahead of the camera, the middle one around the ground it looks at.
    const c = f.camera
    c.getWorldDirection(this.look)
    const flat = Math.hypot(this.look.x, this.look.z) || 1
    const above = Math.max(c.position.y, 2)
    const ahead = this.look.y < -0.02 ? (above / -this.look.y) * flat : 20000
    for (const o of [this.near, this.middle]) {
      const d = Math.min(ahead, o === this.near ? 620 : Math.max(2600, Math.min(above * 1.2, 9000)))
      o.e = c.position.x + (this.look.x / flat) * d
      o.n = -(c.position.z + (this.look.z / flat) * d)
    }
    const game = floodlights(clock(f.ms))
    const { lit } = this
    lit.through = 0.14 + 0.44 * G.uSeason.value.y
    lit.led = led
    lit.dead = dead
    lit.old = 1 - ledSharePrivate(f.ms)
    lit.game = (game.ballpark > 0.5 ? 1 : 0) + (game.stadium > 0.5 ? 2 : 0)
    map.update(this.near, this.middle, lit, f.dt, f.still)
    this.adapt(f, map)
    this.festive?.update(f.ms, this.ctx?.city.levers.event === 'newyear', G.uLampOn.value, this.calm)

    const lens = lensOf(c.fov)
    const half = Math.atan(Math.tan((c.fov * Math.PI) / 360) * c.aspect)
    for (const p of this.posts) {
      if (this.festive) p.show(this.festive.extras)
      p.burn.dead = dead
      p.burn.led = led
      p.burn.old = lit.old
      p.burn.night = G.uLampOn.value > 0
      p.update(c.position, this.look, lens, half)
    }

    field.mesh.visible = G.uLampOn.value > 0
    if (field.mesh.visible) {
      field.reach.y = led
      field.reach.w = this.calm || f.still || f.rate > 4 ? 0 : 0.35
      field.game.set(game.ballpark, game.stadium, cameraShare(f.ms), this.calm || f.rate > 6 ? 1 : 0)
      field.select(f, dead)
      field.ease(f.dt, f.still)
    }
  }

  settled(): boolean {
    return this.map?.settled ?? true
  }

  /**
   * At night one exposure does not fit all streets: Beale Street has twenty times the light of a side street in Midtown. As a
   * photographer would, the aperture closes in bright streets and opens in dark ones, half way, so that bright ones still look
   * brighter. For the view from high up it opens a little. While part of the city has no power it matters whether the lamps
   * burn right here.
   */
  private adapt(f: Frame, map: LightMap): void {
    const m = this.metered
    const c = f.camera.position
    const lens = Math.max(1, lensOf(f.camera.fov))
    const out = G.uOutage.value
    if (map.version !== m.version || out !== m.out || c.distanceTo(m.at) > 1.5 + c.y * 0.02 || this.look.dot(m.look) < Math.cos(0.077 / lens) || Math.abs(lens / m.lens - 1) > 0.1) {
      m.version = map.version
      m.out = out
      m.at.copy(c)
      m.look.copy(this.look)
      m.lens = lens
      const ground = this.ctx?.world?.get<Ground>('ground')?.terrain.heightAt(c.x, -c.z) ?? 20
      const above = Math.max(c.y - ground - 2, 0)
      const low = 1 - smoothstep(60, 220, above)
      const flat = Math.hypot(this.look.x, this.look.z) || 1
      const places = low > 0 ? AHEAD.length * 2 : 0
      if (out > 0 && this.feeders) this.districts ??= new Districts(this.feeders)
      let sum = 0
      let known = 0
      let on = 0
      for (let i = 0; i < places; i++) {
        const ahead = (AHEAD[i >> 1]! * lens + above) / flat
        const side = (i & 1 ? 8 : -8) / flat
        const east = c.x + this.look.x * ahead + this.look.z * side
        const north = -(c.z + this.look.z * ahead - this.look.x * side)
        on += out > 0 && this.districts ? this.districts.on(east, north, out) : 1
        const lux = map.luxAt(east, north)
        if (!lux) continue
        sum += Math.log(lux.lamps + lux.shops * openShops(G.uHour.value) + 0.5)
        known++
      }
      const street = known ? clamp(Math.sqrt(5 / Math.exp(sum / known)), 0.35, 1.7) : 1
      m.open = lerp(1, street, low) * lerp(1, 1.6, smoothstep(1200, 6000, above))
      m.lit = lerp(1 - out, places ? on / places : 1, low)
    }
    // While the sky is bright, the exposure of the whole scene is right.
    const stops = streetStops(m.open, m.lit, 1 - out) * smoothstep(4.5, 9.5, -f.light.sun.altitude)
    pupil.stops = f.still ? stops : lerp(stops, pupil.stops, Math.exp(-f.dt * 1.4))
  }
}

/** Metres ahead of the camera at which the light is metered. */
const AHEAD = [6, 20, 38, 60, 90]

/** Light for which updateLighting() exposes the picture at night when a share of all lamps burns. */
const exposed = (power: number): number => lerp(0.00006, 0.00065, power)

/**
 * Stops by which the eye closes in a street, on top of the exposure for the whole city: `open` follows from the light on the
 * street, `lit` is the share of the ground ahead that has power, `city` that of the whole city. In a dark block it opens only
 * half as far as the darkness asks for, or it would not look dark.
 */
export function streetStops(open: number, lit: number, city: number): number {
  const change = Math.log2(exposed(lit) / exposed(city))
  return change * (change < 0 ? 0.5 : 1) - Math.log2(open) * lit
}

/** The picture of the power districts, read here and not on the graphics card. */
class Districts {
  private g: OffscreenCanvasRenderingContext2D | null = null

  constructor(picture: Texture) {
    const image = picture.image as ImageBitmap
    if (typeof OffscreenCanvas !== 'undefined') this.g = new OffscreenCanvas(image.width, image.height).getContext('2d', { willReadFrequently: true })
    this.g?.drawImage(image, 0, 0)
  }

  /** 1 where the lamps burn while a share of the city is without power, else 0. The same as powerAt() in the shaders. */
  on(east: number, north: number, outage: number): number {
    if (!this.g) return 1
    const r = G.uFeederRect.value
    const { width, height } = this.g.canvas
    const x = clamp(Math.floor((east - r.x) * r.z * width), 0, width - 1)
    const y = clamp(Math.floor((north - r.y) * r.w * height), 0, height - 1)
    return this.g.getImageData(x, y, 1, 1).data[0]! / 255 >= outage ? 1 : 0
  }
}

/** Share of shopfront light still on at an hour of the night. */
function openShops(hour: number): number {
  const h = hour < 12 ? hour + 24 : hour
  return h < 29.5 ? 1 - 0.22 * smoothstep(21, 22.5, h) - 0.2 * smoothstep(23, 25, h) - 0.12 * smoothstep(26, 27.5, h) : 0.46 + 0.3 * smoothstep(29.5, 31, h)
}
