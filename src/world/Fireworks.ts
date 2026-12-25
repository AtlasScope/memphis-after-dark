/**
 * Fireworks: the shells of src/city/celebrations.ts in the sky, their smoke, and their light on the city.
 *
 * Two draw calls, one for all stars with the trails they leave, one for the glow and the smoke; each is drawn once more
 * in the river. Where a star is follows in the vertex shader from the seconds since its shell burst, so the processor only
 * keeps the list of shells that are in the air, and a show can be watched backwards.
 */
import {
  BufferAttribute,
  CustomBlending,
  DataTexture,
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
  Vector2,
  Vector3,
  Vector4,
  type Ray,
} from 'three'
import { backyards, COLORS, festivities, LINGER, shellsOf, showsAt, STRENGTH, type Kind, type Shell, type Show } from '../city/celebrations'
import { clamp, smoothstep } from '../core/math'
import { G, globals, SKY, type U } from '../render/globals'
import { LAYER_REFLECT } from '../render/Shadows'
import smokeFrag from '../render/shaders/firework.smoke.frag.glsl?raw'
import smokeVert from '../render/shaders/firework.smoke.vert.glsl?raw'
import starFrag from '../render/shaders/firework.star.frag.glsl?raw'
import starVert from '../render/shaders/firework.star.vert.glsl?raw'
import table from '../render/shaders/firework.table.glsl?raw'
import type { Context, Frame, Pick, System } from './World'

/** Their order is that of the tables in firework.star.vert.glsl. */
const KINDS: readonly Kind[] = ['peony', 'chrysanthemum', 'willow', 'brocade', 'palm', 'ring', 'crossette', 'strobe', 'crackle', 'salute', 'comet', 'mine', 'confetti']
/** Stars of a shell: so many, and so many more for every inch of its caliber. */
const STARS: Record<Kind, readonly [number, number]> = {
  peony: [44, 14],
  chrysanthemum: [48, 13],
  willow: [40, 8],
  brocade: [66, 12],
  palm: [10, 1.2],
  ring: [22, 4],
  crossette: [24, 4],
  strobe: [44, 9],
  crackle: [36, 8],
  salute: [30, 0],
  comet: [0, 0],
  mine: [22, 3],
  confetti: [520, 0],
}
/** What the pointer reads. */
const WORDS: Record<Kind, readonly [string, string]> = {
  peony: ['Peony', 'A ball of colored stars without tails, the oldest shape in the sky.'],
  chrysanthemum: ['Chrysanthemum', 'Like a peony, but every star draws a line of sparks behind it.'],
  willow: ['Willow', 'Stars of charcoal burn slowly and fall for seconds like the branches of a tree.'],
  brocade: ['Brocade crown', 'Thick trails of glittering gold that hang in the air.'],
  palm: ['Palm tree', 'A few large stars with heavy tails, and the comet of the shell as its trunk.'],
  ring: ['Ring', 'Stars laid out in a circle inside the shell keep their order in the sky.'],
  crossette: ['Crossette', 'Every star carries a small charge of its own and splits in four.'],
  strobe: ['Strobe', 'Its stars go out and flare up again several times a second.'],
  crackle: ['Crackling shell', 'Every star ends in a handful of small cracks.'],
  salute: ['Salute', 'Hardly any stars: a white flash, and a bang that is felt in the chest.'],
  comet: ['Comet', 'A single large star that leaves a trail from the ground up.'],
  mine: ['Mine', 'It bursts in the mortar and throws its stars up from the ground.'],
  confetti: ['Confetti', 'Paper, shot over the crossing at midnight.'],
}

const COLUMNS = 6
const ROWS = 384
/** Seconds the smoke of a shell is drawn. */
const SMOKE = 74
/** Milliseconds between two looks at the list of shells. */
const STEP = 250
/** Farther away than this a show is a glimmer: no smoke, fewer stars. */
const FAR = 7000

interface Flying {
  shell: Shell
  /** Launch and burst in seconds after `zero`. */
  up: number
  open: number
  show: Show | null
}
interface Light {
  at: Vector3
  /** Thousands of candela. */
  power: number
  color: Vector3
  wide: number
}

/** Light of a whole shell, thousands of candela, `a` seconds after it burst. */
function lightOf(s: Shell, a: number, calm: boolean): number {
  if (a <= 0 || a > s.life || s.kind === 'confetti') return 0
  const [few, more] = STARS[s.kind]
  const metal = s.kind === 'willow' || s.kind === 'brocade'
  const steady = ((few + more * s.inches) * STRENGTH[s.color]! * (s.inches / 4) * (metal ? 1.2 : s.kind === 'salute' ? 1 : 4.4) * smoothstep(0, 0.05, a) * (1 - smoothstep(s.life * 0.5, s.life, a))) / (1 + 0.5 * a)
  const flash = calm ? 0 : (s.kind === 'salute' ? 520 : 42 * s.inches) * Math.exp(-a * (s.kind === 'salute' ? 20 : 17))
  return steady + flash
}

export class Fireworks implements System {
  readonly name = 'fireworks'
  /** Set for visitors who prefer less motion: no flashes, no strobing, no flicker on the walls. */
  calm = false
  /** Everything between launch and the last wisp of smoke. */
  private flying: Flying[] = []
  private key = ''
  private zero = 0
  private data = new Float32Array(COLUMNS * ROWS * 4)
  private table = new DataTexture(this.data, COLUMNS, ROWS, RGBAFormat, FloatType)
  private stars!: Mesh<InstancedBufferGeometry, ShaderMaterial>
  private smoke!: Mesh<InstancedBufferGeometry, ShaderMaterial>
  private starOf!: InstancedBufferAttribute
  private puffOf!: InstancedBufferAttribute
  private now: U<number> = { value: 0 }
  private gale: U<Vector2> = { value: new Vector2() }
  private still: U<number> = { value: 0 }
  private flareAt: U<Vector4[]> = { value: Array.from({ length: 4 }, () => new Vector4()) }
  private flareColor: U<Vector3[]> = { value: Array.from({ length: 4 }, () => new Vector3()) }
  private lights: Light[] = Array.from({ length: 48 }, () => ({ at: new Vector3(), power: 0, color: new Vector3(), wide: 1 }))
  private detail = 1
  private puffs = 40
  private spot = new Vector3()
  /** Scene time of the last frame, for the pointer. */
  private ms = 0

  async load(ctx: Context): Promise<void> {
    const { quality, city, engine } = ctx
    city.others.push(festivities)
    const small = quality.tier === 'low'
    this.detail = clamp(quality.detail ** 0.6, 0.5, 1.15)
    this.puffs = small ? 22 : quality.tier === 'medium' ? 60 : 110
    this.table.minFilter = this.table.magFilter = NearestFilter
    this.table.needsUpdate = true
    const shared = { tShells: { value: this.table }, uNow: this.now, uGale: this.gale, uCalm: this.still }

    const steps = small ? 5 : 9
    const ribbon = new Float32Array((steps + 1) * 6)
    const index: number[] = []
    for (let i = 0; i <= steps; i++) {
      ribbon.set([i / steps, -1, 0, i / steps, 1, 0], i * 6)
      if (i) index.push(i * 2 - 2, i * 2 - 1, i * 2, i * 2, i * 2 - 1, i * 2 + 1)
    }
    const uniforms = () => ({ ...globals(...SKY, 'uBendCenter', 'uPixel', 'uClipY'), ...shared })
    const prefix = '#include <mad_sky>\n#include <mad_vertex>\n' + table
    const stars = this.instanced(ribbon, index, 'aStar', small ? 2600 : 7000)
    this.starOf = stars.of
    this.stars = new Mesh(
      stars.geometry,
      new ShaderMaterial({ name: 'fireworks', glslVersion: GLSL3, vertexShader: prefix + starVert, fragmentShader: starFrag, uniforms: uniforms(), transparent: true, depthWrite: false, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneFactor }),
    )
    const puffs = this.instanced(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), [0, 1, 2, 0, 2, 3], 'aPuff', this.puffs + 80)
    this.puffOf = puffs.of
    this.smoke = new Mesh(
      puffs.geometry,
      new ShaderMaterial({
        name: 'smoke of fireworks',
        glslVersion: GLSL3,
        vertexShader: prefix + smokeVert,
        fragmentShader: smokeFrag,
        uniforms: { ...uniforms(), uFlareAt: this.flareAt, uFlareColor: this.flareColor },
        transparent: true,
        depthWrite: false,
        blending: CustomBlending,
        blendSrc: OneFactor,
        blendDst: OneMinusSrcAlphaFactor,
      }),
    )
    this.smoke.renderOrder = 560
    this.stars.renderOrder = 565
    for (const m of [this.smoke, this.stars]) {
      m.frustumCulled = false
      m.visible = false
      m.layers.enable(LAYER_REFLECT)
      engine.scene.add(m)
    }
  }

  private instanced(position: Float32Array, index: number[], name: string, room: number): { geometry: InstancedBufferGeometry; of: InstancedBufferAttribute } {
    const geometry = new InstancedBufferGeometry()
    geometry.setAttribute('position', new BufferAttribute(position, 3))
    geometry.setIndex(index)
    const of = new InstancedBufferAttribute(new Uint16Array(room * 2), 2)
    of.setUsage(DynamicDrawUsage)
    geometry.setAttribute(name, of)
    geometry.instanceCount = 0
    return { geometry, of }
  }

  update(f: Frame): void {
    const { ms } = f
    this.ms = ms
    this.still.value = this.calm ? 1 : 0
    const step = Math.floor(ms / STEP)
    const shows = showsAt(ms)
    const away = shows.map((s) => this.distance(s, f))
    // The list only changes when a shell is fired or its smoke has gone, or when the visitor has come much closer
    const key = `${step} ${away.map((d) => (d < 3500 ? 0 : d < FAR ? 1 : 2)).join('')}`
    if (key !== this.key) {
      this.key = key
      this.gather(step * STEP, shows, away, f)
    }
    const shown = this.flying.length > 0
    this.stars.visible = shown && this.stars.geometry.instanceCount > 0
    this.smoke.visible = shown && this.smoke.geometry.instanceCount > 0
    for (const b of G.uBurstAt.value) b.w = 0
    if (!shown) return
    this.now.value = (ms - this.zero) / 1000
    // Two hundred meters up it blows half as hard again as in the street
    this.gale.value.copy(G.uWind.value).multiplyScalar(1.5)
    this.shine(this.now.value)
  }

  private distance(s: Show, f: Frame): number {
    const [e, n, up] = s.view.to
    return this.spot.set(e, up, -n).distanceTo(f.camera.position)
  }

  /** Lists the shells that are in the air during the next quarter of a second and gives each of them its stars and its smoke. */
  private gather(from: number, shows: readonly Show[], away: readonly number[], f: Frame): void {
    const { flying, data } = this
    flying.length = 0
    this.zero = Math.floor(from / 600000) * 600000
    const start = (from - this.zero) / 1000
    const end = start + STEP / 1000
    const add = (shell: Shell, up: number, show: Show | null) => {
      const open = up + shell.rise
      if (up < end && start < open + SMOKE) flying.push({ shell, up, open, show })
    }
    shows.forEach((s) => {
      const t0 = (s.ms - this.zero) / 1000
      const all = shellsOf(s)
      let lo = 0
      for (let hi = all.length; lo < hi; ) {
        const mid = (lo + hi) >> 1
        if (t0 + all[mid]!.at < start - LINGER) lo = mid + 1
        else hi = mid
      }
      for (let i = lo; i < all.length && t0 + all[i]!.at < end; i++) add(all[i]!, t0 + all[i]!.at, s)
    })
    for (const s of backyards(from - 9000, from + STEP, this.zero)) add(s, s.at, null)

    // The latest first: when there is no more room, it is the oldest smoke that is left out. Back yards come after the shows
    flying.sort((a, b) => (a.show ? 0 : 1) - (b.show ? 0 : 1) || b.up - a.up)
    const stars = this.starOf.array as Uint16Array
    const puffs = this.puffOf.array as Uint16Array
    const room = this.starOf.count
    let n = 0
    let glows = 0
    let clouds = 0
    let row = 0
    for (const x of flying) {
      const { shell: s, show } = x
      const d = show ? away[shows.indexOf(show)]! : this.spot.set(...s.to).distanceTo(f.camera.position)
      const burning = start < x.open + s.life * 1.2 + (s.kind === 'willow' || s.kind === 'brocade' ? 2.6 : 1)
      const smokes = s.kind !== 'comet' && s.kind !== 'confetti' && d < (show ? FAR : 1200) && clouds < this.puffs
      if (row >= ROWS || !(burning || smokes)) continue
      flying[row] = x
      const [few, more] = STARS[s.kind]
      const all = few + more * s.inches
      const lod = show ? (d < 3500 ? 1 : d < FAR ? 0.7 : 0.42) : d < 1500 ? 0.5 : d < 3500 ? 0.35 : d < FAR ? 0.21 : 0.14
      let count = Math.max(Math.round(all * this.detail * lod), 1)
      if (s.kind === 'crossette') count = Math.max(count - (count % 4), 16)
      if (s.kind === 'confetti' && this.puffs < 40) count = 130
      const c = COLORS[s.color]!
      const c2 = COLORS[s.second]!
      let share = 0
      if (burning) {
        const last = Math.min(count + 1, room - n)
        for (let k = 0; k < last; k++, n++) {
          stars[n * 2] = row
          stars[n * 2 + 1] = k
        }
        if (glows < 80 && d < 20000 && end > x.open) puffs.set([row, 0], (clouds + glows++) * 2)
      }
      const own = !show ? 1 : s.inches >= 5 ? 3 : s.inches >= 3 && s.kind !== 'salute' ? 2 : 1
      if (smokes) {
        // The oldest that still find room are already fading
        share = 1 - smoothstep(this.puffs * 0.6, this.puffs, clouds)
        // Glows come after the smoke in the list: the first of them makes room
        for (let k = 1; k <= own && clouds < this.puffs; k++) {
          const at = clouds * 2
          puffs.copyWithin(at + 2, at, (clouds + glows) * 2)
          puffs.set([row, k], at)
          clouds++
        }
      }
      // The few stars that stand for a small shell in the distance give the light of all
      const each = show ? 1 : Math.min(all / count, 9) ** 0.75
      data.set([...s.to, x.open, ...s.from, s.rise, s.radius, s.life, KINDS.indexOf(s.kind), s.seed, ...c, STRENGTH[s.color]!, ...c2, count + 1, share, each, 0, 0], row * COLUMNS * 4)
      row++
    }
    flying.length = row
    this.stars.geometry.instanceCount = n
    this.smoke.geometry.instanceCount = clouds + glows
    if (!flying.length) return
    this.starOf.clearUpdateRanges()
    this.starOf.addUpdateRange(0, n * 2)
    this.starOf.needsUpdate = true
    this.puffOf.clearUpdateRanges()
    this.puffOf.addUpdateRange(0, (clouds + glows) * 2)
    this.puffOf.needsUpdate = true
    this.table.needsUpdate = true
  }

  /** The four strongest lights go into the smoke. The city gets two: the strongest, and all others as one. */
  private shine(now: number): void {
    const { lights, flareAt, flareColor } = this
    let n = 0
    for (const x of this.flying) {
      const a = now - x.open
      const power = lightOf(x.shell, a, this.calm)
      if (power <= 0.5 || n >= lights.length) continue
      const l = lights[n++]!
      const s = x.shell
      const flash = clamp(1 - a * 9)
      const c = COLORS[s.color]!
      l.at.set(s.to[0], s.to[1] - (1.6 * a * a) / (1 + 0.35 * a), s.to[2])
      // As strong to the eye whatever its color, and white for the moment of the burst
      l.color.set(c[0], c[1], c[2]).lerp(WHITE_HOT, s.kind === 'salute' ? 1 : flash)
      l.power = power
      l.wide = s.radius
    }
    for (let i = 0; i < 4; i++) {
      let best = i
      for (let k = i + 1; k < n; k++) if (lights[k]!.power > lights[best]!.power) best = k
      if (i < n) {
        const l = lights[best]!
        lights[best] = lights[i]!
        lights[i] = l
        flareAt.value[i]!.set(l.at.x, l.at.y, l.at.z, l.power)
        flareColor.value[i]!.copy(l.color)
      } else flareAt.value[i]!.w = 0
    }
    if (!n) return
    const first = lights[0]!
    const [one, two] = G.uBurstAt.value as [Vector4, Vector4]
    const [oneColor, twoColor] = G.uBurstColor.value as [Vector4, Vector4]
    one.set(first.at.x, first.at.y, first.at.z, first.power)
    oneColor.set(first.color.x, first.color.y, first.color.z, first.wide)
    let sum = 0
    let wide = 0
    two.set(0, 0, 0, 0)
    twoColor.set(0, 0, 0, 0)
    for (let i = 1; i < n; i++) {
      const l = lights[i]!
      // One far away show must not drag the middle of the other over the river
      if (l.at.distanceToSquared(first.at) > 1e6) continue
      sum += l.power
      wide += l.wide * l.power
      two.x += l.at.x * l.power
      two.y += l.at.y * l.power
      two.z += l.at.z * l.power
      twoColor.x += l.color.x * l.power
      twoColor.y += l.color.y * l.power
      twoColor.z += l.color.z * l.power
    }
    if (sum > 0) {
      two.multiplyScalar(1 / sum)
      twoColor.multiplyScalar(1 / sum)
      two.w = sum
      twoColor.w = wide / sum + 20
    }
  }

  pick(ray: Ray, pixel: number): Pick | null {
    const now = (this.ms - this.zero) / 1000
    let best: Pick | null = null
    let least = 1
    for (const { shell: s, show, open, up } of this.flying) {
      const a = now - open
      if (now < up || a > s.life || s.kind === 'confetti') continue
      const at = this.spot.set(...s.to)
      const d = ray.origin.distanceTo(at)
      const r = a < 0 ? 12 : s.radius * 0.8
      const off = Math.sqrt(ray.distanceSqToPoint(at)) / (r + 12 * pixel * d)
      if (off >= least || ray.direction.dot(at.clone().sub(ray.origin)) < 0) continue
      least = off
      const [title, words] = WORDS[s.kind]
      const inches = Math.round(s.inches * 2) / 2
      best = {
        title: show ? `${title}, ${inches} inches` : 'Fireworks over a back yard',
        detail: show ? `${words} ${show.text}` : 'Forbidden inside the city and done all the same: police counted 347 complaints on one Fourth of July.',
        basis: 'simulated',
        at: at.clone(),
        distance: d,
      }
    }
    return best
  }
}

const WHITE_HOT = new Vector3(1, 0.94, 0.84)
