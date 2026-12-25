/** A lightning bolt between cloud and ground, grown from its seed: the same moment always shows the same bolt. */
import { AdditiveBlending, BufferAttribute, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, ShaderMaterial } from 'three'
import { mulberry32 } from '../core/random'
import { globals, SKY } from '../render/globals'
import { LAYER_REFLECT } from '../render/Shadows'
import vert from '../render/shaders/bolt.vert.glsl?raw'
import frag from '../render/shaders/bolt.frag.glsl?raw'

const MOST = 420
type P = [x: number, y: number, z: number]

export class Bolt {
  readonly mesh: Mesh
  private readonly from = new InstancedBufferAttribute(new Float32Array(MOST * 4), 4)
  private readonly to = new InstancedBufferAttribute(new Float32Array(MOST * 4), 4)
  private readonly power = { value: 0 }
  private seed = NaN
  private count = 0

  constructor() {
    const g = new InstancedBufferGeometry()
    g.setAttribute('position', new BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0]), 3))
    g.setIndex([0, 1, 2, 0, 2, 3])
    g.setAttribute('aFrom', this.from)
    g.setAttribute('aTo', this.to)
    g.instanceCount = 0
    this.mesh = new Mesh(
      g,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: vert,
        fragmentShader: frag,
        uniforms: { ...globals(...SKY, 'uBendCenter', 'uPixel', 'uClipY'), uPower: this.power },
        transparent: true,
        depthWrite: false,
        blending: AdditiveBlending,
        premultipliedAlpha: true,
      }),
    )
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 505
    this.mesh.visible = false
    this.mesh.layers.enable(LAYER_REFLECT)
  }

  /** Lights the bolt of this strike. `x` and `z` are scene metres, `base` the height of the cloud, `level` how bright on screen. */
  show(seed: number, x: number, z: number, base: number, level: number): void {
    this.mesh.visible = level > 0.01
    this.power.value = level
    if (seed === this.seed) return
    this.seed = seed
    this.grow(mulberry32(seed), x, z, base)
  }

  hide(): void {
    this.mesh.visible = false
  }

  private grow(random: () => number, x: number, z: number, base: number): void {
    this.count = 0
    const slant = base * 0.55
    const top: P = [x + (random() - 0.5) * 2 * slant, base + 250, z + (random() - 0.5) * 2 * slant]
    const trunk = crooked(top, [x, 6, z], 6, 0.17, random)
    this.lay(trunk, (t) => 0.5 + 0.5 * t)
    // Branches leave the trunk downwards and die out in the air.
    const limbs = 4 + Math.floor(random() * 5)
    for (let i = 0; i < limbs; i++) {
      const at = Math.floor((0.12 + 0.62 * random()) * trunk.length)
      const [bx, by, bz] = trunk[at]!
      const turn = random() * Math.PI * 2
      const reach = by * (0.25 + 0.55 * random())
      const limb = crooked([bx, by, bz], [bx + Math.cos(turn) * reach, Math.max(40, by - reach * (0.45 + 0.6 * random())), bz + Math.sin(turn) * reach], 5, 0.19, random)
      const strength = 0.12 + 0.3 * random()
      this.lay(limb, (t) => strength * (1 - t) ** 0.7)
      if (random() < 0.6) {
        const [tx, ty, tz] = limb[Math.floor(limb.length * 0.45)]!
        const twist = turn + (random() - 0.5) * 2
        const twig = crooked([tx, ty, tz], [tx + Math.cos(twist) * reach * 0.4, Math.max(60, ty - reach * 0.3), tz + Math.sin(twist) * reach * 0.4], 4, 0.2, random)
        this.lay(twig, (t) => strength * 0.5 * (1 - t))
      }
    }
    const g = this.mesh.geometry as InstancedBufferGeometry
    g.instanceCount = this.count
    this.from.needsUpdate = true
    this.to.needsUpdate = true
  }

  private lay(line: P[], glow: (t: number) => number): void {
    const n = line.length - 1
    for (let i = 0; i < n && this.count < MOST; i++, this.count++) {
      this.from.set([...line[i]!, glow(i / n)], this.count * 4)
      this.to.set([...line[i + 1]!, glow((i + 1) / n)], this.count * 4)
    }
  }
}

/** A line broken at its middle again and again, each time by a smaller step. */
function crooked(a: P, b: P, times: number, rough: number, random: () => number): P[] {
  let line: P[] = [a, b]
  let step = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) * rough
  for (let k = 0; k < times; k++, step *= 0.56) {
    const next: P[] = [line[0]!]
    for (let i = 1; i < line.length; i++) {
      const p = line[i - 1]!
      const q = line[i]!
      next.push([(p[0] + q[0]) / 2 + (random() - 0.5) * 2 * step, (p[1] + q[1]) / 2 + (random() - 0.5) * step * 0.7, (p[2] + q[2]) / 2 + (random() - 0.5) * 2 * step], q)
    }
    line = next
  }
  return line
}
