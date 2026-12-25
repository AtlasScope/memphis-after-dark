/** Street lamps and everything else that lights the ground: the map of their light and the lamps themselves. */
import { AdditiveBlending, BufferAttribute, DynamicDrawUsage, Frustum, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Matrix4, Mesh, NearestFilter, ShaderMaterial, Box3, Vector2, Vector3, Vector4 } from 'three'
import { hash01 } from '../core/random'
import { smoothstep } from '../core/math'
import { localParts } from '../core/time'
import { G, SKY, globals } from '../render/globals'
import { LightMap, blankLightMap } from '../render/LightMap'
import { LAYER_REFLECT } from '../render/Shadows'
import vert from '../render/shaders/lamp.vert.glsl?raw'
import frag from '../render/shaders/lamp.frag.glsl?raw'
import { deadShare, decodeLamps, ledShare, ledSharePrivate, type LampKind, type Lamps, type LightInfo } from './lights.decode'
import { Festive, floodlights } from './Festive'
import { LampPosts } from './LampPosts'
import { gunzip, loadLookup } from './loader'
import { loadBundle } from './Solid'
import type { Context, Frame, System } from './World'

/** How long a kind stays when lamps are thinned out in the distance, relative to its number. */
const WEIGHT: Record<string, number> = { tower: 40, stadium: 40, highmast: 10, billboard: 3, mast: 8, highway: 1.7, arterial: 1.4, shoebox: 1.3, canopy: 1, cobra: 0.85, teardrop: 0.7, pendant: 0.5, acorn: 0.4, posttop: 0.4, wallpack: 0.3, globe: 0.25, path: 0.2 }
/** Share of the light that leaves a lamp backwards, away from its arm. */
const BACK: Record<string, number> = { cobra: 0.55, arterial: 0.5, highway: 0.5, mast: 0.12, wallpack: 0, tower: 0.05, stadium: 0.05, billboard: 0 }

/** All lamps in one buffer, sorted by cell and by their place in the order of thinning. */
class LampField {
  readonly mesh: Mesh
  readonly material: ShaderMaterial
  readonly reach = new Vector4(9000, 1, 0.8, 0)
  readonly game = new Vector2()
  drawn = 0
  private geometry = new InstancedBufferGeometry()
  private head: InstancedBufferAttribute
  private lamp: InstancedBufferAttribute
  private allHeads: Float32Array
  private allLamps: Uint8Array
  private place: Float32Array
  private luck: Float32Array
  private cells: { start: number; count: number; box: Box3 }[] = []
  private frustum = new Frustum()
  private grown = new Matrix4()
  private last = { at: new Vector3(1e9, 0, 0), look: new Vector3(), fov: 0, state: '' }

  constructor(
    private lamps: Lamps,
    private kinds: LampKind[],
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
      const owner = ['city', 'private', 'event', 'stadium'].indexOf(k.own)
      return [new Vector4(...(k.cd[0] as [number, number, number, number])), new Vector4(...(k.cd[1] as [number, number, number, number])), new Vector4(k.klm[0], k.klm[1], k.size, BACK[k.name] ?? 1), new Vector4(owner, k.map, WEIGHT[k.name] ?? 1, 0)]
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
    const n = lamps.count
    this.allHeads = new Float32Array(n * 3)
    this.allLamps = new Uint8Array(n * 4)
    this.place = new Float32Array(n)
    this.luck = new Float32Array(n)
    this.arrange()
  }

  private arrange(): void {
    const { lamps, kinds } = this
    for (const c of lamps.cells) {
      const order = Array.from({ length: c.count }, (_, i) => {
        const j = c.start + i
        const w = WEIGHT[kinds[lamps.kind[j]!]!.name] ?? 1
        return { j, place: Math.min(Math.max(hash01(j, 5) / w, 1 / 256), 7.9) }
      }).sort((a, b) => a.place - b.place)
      const box = new Box3()
      const p = new Vector3()
      order.forEach(({ j, place }, i) => {
        const at = c.start + i
        const k = kinds[lamps.kind[j]!]!
        const turn = (lamps.az[j]! / 128) * Math.PI
        p.set(lamps.e[j]! + Math.cos(turn) * k.arm, lamps.y[j]! + k.h, -(lamps.n[j]! + Math.sin(turn) * k.arm))
        box.expandByPoint(p)
        p.toArray(this.allHeads, at * 3)
        this.place[at] = place
        this.allLamps[at * 4] = lamps.kind[j]!
        this.allLamps[at * 4 + 1] = lamps.az[j]!
        this.allLamps[at * 4 + 2] = lamps.lum[j]!
        this.allLamps[at * 4 + 3] = Math.round(23 * (Math.log2(place) + 8))
        // Kept here until `select` knows the date: how unlucky the lamp is.
        this.luck[at] = k.own === 'city' ? lamps.luck[j]! : 1
      })
      this.cells.push({ start: c.start, count: c.count, box })
    }
  }

  /** Copies the lamps in view into the buffer that is drawn, nearer cells with more of their lamps. */
  select(f: Frame, dead: number): void {
    const cam = f.camera
    const look = cam.getWorldDirection(new Vector3())
    const state = `${dead}`
    const l = this.last
    const moved = cam.position.distanceTo(l.at)
    if (moved < 60 + cam.position.y * 0.02 && look.dot(l.look) > 0.9985 && Math.abs(cam.fov - l.fov) < 0.5 && state === l.state) return
    l.at.copy(cam.position)
    l.look.copy(look)
    l.fov = cam.fov
    l.state = state
    // A little wider than the view, so that turning does not show an edge.
    this.grown.copy(cam.projectionMatrix)
    this.grown.elements[0]! *= 0.8
    this.grown.elements[5]! *= 0.8
    this.grown.multiply(cam.matrixWorldInverse)
    this.frustum.setFromProjectionMatrix(this.grown, cam.coordinateSystem, cam.reversedDepth)
    const seen: { start: number; count: number; d2: number }[] = []
    for (const c of this.cells) if (this.frustum.intersectsBox(c.box) || c.box.distanceToPoint(cam.position) < 400) seen.push({ start: c.start, count: c.count, d2: Math.max(c.box.distanceToPoint(cam.position), 1) ** 2 })
    const counts = new Int32Array(seen.length)
    let all = this.want
    let total = 0
    for (let attempt = 0; attempt < 12; attempt++) {
      total = 0
      seen.forEach((c, i) => {
        const keep = (all * all) / c.d2
        let lo = 0
        let hi = c.count
        while (lo < hi) {
          const mid = (lo + hi) >> 1
          if (this.place[c.start + mid]! < keep) lo = mid + 1
          else hi = mid
        }
        counts[i] = lo
        total += lo
      })
      if (total <= this.capacity) break
      all *= 0.86
    }
    this.reach.x = all
    let at = 0
    const heads = this.head.array as Float32Array
    const lampsOut = this.lamp.array as Uint8Array
    seen.forEach((c, i) => {
      const n = Math.min(counts[i]!, this.capacity - at)
      heads.set(this.allHeads.subarray(c.start * 3, (c.start + n) * 3), at * 3)
      lampsOut.set(this.allLamps.subarray(c.start * 4, (c.start + n) * 4), at * 4)
      for (let j = 0; j < n; j++) {
        const luck = this.luck[c.start + j]!
        if (luck < dead) lampsOut[(at + j) * 4]! += luck < dead * 0.12 ? 64 : 32
      }
      at += n
    })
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

// Every surface samples the light map, also when this system is left out.
G.tLight.value = blankLightMap()

const SODIUM = new Vector3(1.34, 0.74, 0.2)
const LED = new Vector3(1.06, 0.88, 0.62)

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
  private look = new Vector3()

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const base = ctx.loader.base + 'light/'
    const [info, glow, feeders, raw] = await Promise.all([
      fetch(base + 'light.json').then((r) => r.json() as Promise<LightInfo>),
      loadLookup(base + 'glow.webp', { anisotropy: 4 }),
      loadLookup(base + 'feeders.png', { mipmaps: false }),
      fetch(base + 'lamps.bin').then(gunzip),
    ])
    feeders.magFilter = feeders.minFilter = NearestFilter
    G.tCityGlow.value = glow
    G.tFeeder.value = feeders
    const [e0, n0, e1, n1] = info.glow as [number, number, number, number]
    G.uGlowRect.value.set(e0, n0, 1 / (e1 - e0), 1 / (n1 - n0))
    const small = ctx.quality.textureScale < 1
    const lamps = decodeLamps(raw)
    this.field = new LampField(lamps, info.kinds, small ? 15000 : 60000)
    this.field.want = small ? 3500 : 9000 * Math.sqrt(ctx.quality.detail)
    ctx.engine.scene.add(this.field.mesh)
    this.map = new LightMap(ctx.engine.renderer, new URL(base, location.href).href, info, raw.slice(0), small ? 64 : 128)
    ctx.loader.add('light/festive.bin', 4, async (r) => {
      this.festive = new Festive(await gunzip(r))
      for (const m of this.festive.meshes) ctx.engine.scene.add(m)
    })
    // The posts may come later: nobody misses them from the air.
    void loadBundle(ctx, 'light/posts.bin', 3).then((bundle) => {
      const d = ctx.quality.detail
      this.posts = [
        new LampPosts(ctx, bundle, lamps, info.kinds, { reach: 160 + 90 * Math.min(d, 1), stride: 14, step: 0.008, corners: small ? 14000 : 42000, tall: false }),
        new LampPosts(ctx, bundle, lamps, info.kinds, { reach: 500 + 600 * Math.min(d, 1), stride: 70, step: 0.04, corners: small ? 5000 : 16000, tall: true }),
      ]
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
    const place = (o: { e: number; n: number }, limit: number) => {
      const d = Math.min(ahead, limit)
      o.e = c.position.x + (this.look.x / flat) * d
      o.n = -(c.position.z + (this.look.z / flat) * d)
    }
    place(this.near, 620)
    place(this.middle, Math.max(2600, Math.min(above * 1.2, 9000)))
    const game = floodlights(localParts(f.ms))
    map.update(this.near, this.middle, { through: 0.14 + 0.44 * G.uSeason.value.y, led, dead, game: (game.ballpark > 0.5 ? 1 : 0) + (game.stadium > 0.5 ? 2 : 0) }, f.dt, f.still)
    this.festive?.update(f.ms, this.ctx?.city.levers.event === 'newyear', G.uLampOn.value, this.calm)

    if (this.festive) this.posts[0]?.show(this.festive.extras)
    for (const p of this.posts) p.update(c.position)

    field.mesh.visible = G.uLampOn.value > 0
    if (field.mesh.visible) {
      field.reach.y = led
      field.reach.z = ledSharePrivate(f.ms)
      field.reach.w = this.calm || f.still || f.rate > 4 ? 0 : 0.35
      field.game.set(game.ballpark, game.stadium)
      field.select(f, dead)
    }
  }

  settled(): boolean {
    return this.map?.settled ?? true
  }
}

/** Share of shopfront light still on at an hour of the night. */
function openShops(hour: number): number {
  const h = hour < 12 ? hour + 24 : hour
  return h < 29.5 ? 1 - 0.22 * smoothstep(21, 22.5, h) - 0.2 * smoothstep(23, 25, h) - 0.12 * smoothstep(26, 27.5, h) : 0.46 + 0.3 * smoothstep(29.5, 31, h)
}
