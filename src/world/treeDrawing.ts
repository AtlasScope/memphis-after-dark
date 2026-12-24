/** The graphics side of the trees: pictures, skeletons, materials and the handful of meshes that draw them all. */
import {
  BufferAttribute,
  DataTexture,
  DoubleSide,
  DynamicDrawUsage,
  FloatType,
  GLSL3,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  NearestFilter,
  NoBlending,
  NormalBlending,
  RGBAFormat,
  RGBAIntegerFormat,
  RGFormat,
  ShaderMaterial,
  UnsignedByteType,
  UnsignedIntType,
  Vector2,
  Vector4,
  WebGLRenderTarget,
} from 'three'
import type { IUniform, OrthographicCamera, Scene, Texture, WebGLRenderer } from 'three'
import { FullscreenPass } from '../render/fullscreen'
import { globals, SURFACE } from '../render/globals'
import { LAYER_REFLECT, LAYER_SHADOW, RADII } from '../render/Shadows'
import type { FormInfo, Skeletons } from '../workers/trees.decode'
import { loadLookup } from './loader'
import common from '../render/shaders/tree.common.glsl?raw'
import near from '../render/shaders/tree.near.glsl?raw'
import farVert from '../render/shaders/tree.far.vert.glsl?raw'
import farFrag from '../render/shaders/tree.far.frag.glsl?raw'
import woodVert from '../render/shaders/tree.wood.vert.glsl?raw'
import woodFrag from '../render/shaders/tree.wood.frag.glsl?raw'
import cardVert from '../render/shaders/tree.card.vert.glsl?raw'
import cardFrag from '../render/shaders/tree.card.frag.glsl?raw'
import unpackFrag from '../render/shaders/tree.unpack.frag.glsl?raw'

/** Pieces of wood, or sprays, in one instance of the close-up geometry. */
export const BLOCK = 64
/** Texels in a row of the table of trees. */
export const ROW = 1024
const VIEWS = 11

export interface Forms {
  width: number
  height: number
  models: (FormInfo & { name: string; variant: number; evergreen: boolean; views: number[][] })[]
}

/** A list the processor writes and one instanced draw reads. */
export class List {
  readonly data: Uint32Array<ArrayBuffer>
  readonly attribute: InstancedBufferAttribute
  count = 0

  constructor(
    readonly capacity: number,
    readonly words: number,
  ) {
    this.data = new Uint32Array(capacity * words)
    this.attribute = new InstancedBufferAttribute(this.data, words)
    this.attribute.setUsage(DynamicDrawUsage)
  }

  /** Sends what was written to the graphics card. */
  commit(): void {
    this.attribute.clearUpdateRanges()
    if (!this.count) return
    this.attribute.addUpdateRange(0, this.count * this.words)
    this.attribute.needsUpdate = true
  }
}

function quads(n: number): BufferAttribute {
  const index = new Uint16Array(n * 6)
  for (let i = 0; i < n; i++) index.set([0, 1, 2, 2, 1, 3].map((v) => v + i * 4), i * 6)
  return new BufferAttribute(index, 1)
}

function integerTexture(data: Uint32Array<ArrayBuffer>, width: number, height: number): DataTexture {
  const t = new DataTexture(data, width, height, RGBAIntegerFormat, UnsignedIntType)
  t.internalFormat = 'RGBA32UI'
  t.minFilter = t.magFilter = NearestFilter
  t.needsUpdate = true
  return t
}

/** Fills whole rows so that the table is a rectangle. */
function padded(words: Uint32Array, width: number): DataTexture {
  const h = Math.max(1, Math.ceil(words.length / 4 / width))
  const data = new Uint32Array(width * h * 4)
  data.set(words)
  return integerTexture(data, width, h)
}

export class TreeDrawing {
  readonly names: string[]
  /** Height and crown radius of each model. */
  readonly sizes: [number, number][]
  readonly table: DataTexture
  readonly records: Uint32Array<ArrayBuffer>
  readonly uniforms: Record<string, IUniform>
  readonly solid: List
  readonly soft: List
  readonly mirror: List
  readonly shade: List[]
  readonly thick: List
  readonly fine: List
  readonly leafy: List
  readonly twiggy: List
  /** The pictures have arrived; the skeletons have. */
  pictures = false
  skeletons: Skeletons | null = null
  private meshes: Mesh[] = []
  private shadowUniforms: IUniform<number>[] = []

  constructor(
    private renderer: WebGLRenderer,
    private scene: Scene,
    private forms: Forms,
    trees: number,
    limits: { instances: number; shade: number; blocks: number; thin: number },
    high: boolean,
  ) {
    this.names = forms.models.map((m) => m.name)
    this.sizes = forms.models.map((m) => [m.height, m.radius])
    const rows = Math.ceil(trees / ROW)
    this.records = new Uint32Array(ROW * rows * 4)
    this.table = integerTexture(this.records, ROW, rows)
    const n = forms.models.length
    const wide = 1 + VIEWS * 2
    const data = new Float32Array(wide * n * 4)
    forms.models.forEach((m, j) => {
      data.set([m.height, m.radius, 0, 0], j * wide * 4)
      m.views.forEach(([x, y, w, h, mw, mh, mid, el], i) => {
        // Pictures are stored top row first; the corner that counts is the one at the foot.
        data.set([x! / forms.width, (y! + h!) / forms.height, w! / forms.width, -h! / forms.height, mw!, mh!, mid!, el!], (j * wide + 1 + i * 2) * 4)
      })
    })
    const model = new DataTexture(data, wide, n, RGBAFormat, FloatType)
    model.minFilter = model.magFilter = NearestFilter
    model.needsUpdate = true
    this.uniforms = {
      ...globals(...SURFACE, 'uBendCenter', 'uSeason', 'uWind'),
      tTree: { value: this.table },
      tModel: { value: model },
      uNear: { value: 0 },
      uThin: { value: 1000 },
      uSheet: { value: new Vector2(forms.width, forms.height) },
      uBark: { value: new Float32Array(n * 4) },
      uLeafA: { value: new Float32Array(n * 4) },
      uLeafB: { value: new Float32Array(n * 4) },
      uBloom: { value: new Float32Array(n * 4) },
      uGloss: { value: new Float32Array(n) },
      tFar: { value: null },
      tFarBare: { value: null },
      tFarLeaf: { value: null },
      tCard: { value: null },
      tCardAux: { value: null },
      tWood: { value: null },
      tSpray: { value: null },
    }
    this.solid = new List(limits.instances, 1)
    this.soft = new List(limits.instances, 1)
    this.mirror = new List(limits.instances >> 1, 1)
    this.shade = RADII.map(() => new List(limits.shade, 1))
    this.thick = new List(limits.blocks, 4)
    this.fine = new List(limits.blocks, 4)
    this.leafy = new List(limits.blocks, 4)
    this.twiggy = new List(limits.blocks, 4)

    const far = [common, farVert].join('\n')
    const wood = [common, '#include <tree_lit>', near, woodVert].join('\n')
    const card = [common, '#include <tree_lit>', near, cardVert].join('\n')
    const defines = high ? { HIGH_SHADOWS: 1 } : {}
    const one = quads(1)
    const many = quads(BLOCK)
    const make = (list: List, index: BufferAttribute, vertexShader: string, fragmentShader: string, soft: boolean, more: Record<string, number>, order: number, extra: Record<string, IUniform> = {}) => {
      const g = new InstancedBufferGeometry()
      g.setIndex(index)
      g.setAttribute(list.words === 1 ? 'aId' : 'aBlock', list.attribute)
      g.instanceCount = 0
      const m = new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader,
        fragmentShader,
        uniforms: { ...this.uniforms, ...extra },
        defines: { ...defines, ...more },
        side: DoubleSide,
        transparent: soft,
        depthWrite: !soft,
        blending: soft ? NormalBlending : NoBlending,
      })
      const mesh = new Mesh(g, m)
      mesh.frustumCulled = false
      mesh.renderOrder = order
      mesh.visible = false
      mesh.matrixAutoUpdate = false
      mesh.onBeforeRender = () => {
        g.instanceCount = list.count
      }
      this.meshes.push(mesh)
      this.scene.add(mesh)
      return mesh
    }
    const solid = make(this.solid, one, far, farFrag, false, {}, 120)
    ;(solid.material as ShaderMaterial).alphaToCoverage = true
    // Bare crowns and distant ones melt into what is behind them: after the sky and the stars, before the lamps.
    make(this.soft, one, far, farFrag, true, { SOFT: 1 }, 550)
    make(this.mirror, one, far, farFrag, false, { MIRROR: 1 }, 120).layers.set(LAYER_REFLECT)
    this.shade.forEach((list, i) => {
      const texel = { value: 1 }
      this.shadowUniforms.push(texel)
      const mesh = make(list, one, far, farFrag, false, { SHADOW: 1 }, 0, { uTexel: texel, uThin: { value: limits.thin } })
      mesh.layers.set(LAYER_SHADOW)
      const g = mesh.geometry as InstancedBufferGeometry
      // All three cascades render the same layer; each list belongs to one of them.
      mesh.onBeforeRender = (_r, _s, camera) => {
        const wide = (camera as OrthographicCamera).right
        g.instanceCount = this.cascadeOf(wide) === i ? list.count : 0
      }
    })
    make(this.thick, many, wood, woodFrag, false, {}, 40)
    make(this.fine, many, wood, woodFrag, true, { THIN: 1 }, 552)
    ;(make(this.leafy, many, card, cardFrag, false, {}, 110).material as ShaderMaterial).alphaToCoverage = true
    make(this.twiggy, many, card, cardFrag, true, { SOFT: 1 }, 553)
  }

  private radii = RADII.map(() => 0)
  private cascadeOf(wide: number): number {
    let best = 0
    for (let i = 1; i < 3; i++) if (Math.abs(this.radii[i]! - wide) < Math.abs(this.radii[best]! - wide)) best = i
    return best
  }
  /** Half width of a cascade and metres per texel. */
  setCascade(i: number, radius: number, texel: number): void {
    this.radii[i] = radius
    this.shadowUniforms[i]!.value = texel
  }

  /** Pictures for the distance and sprays for close by, gathered from grey planes into colour channels. */
  async loadPictures(base: string, small: boolean, anisotropy: number): Promise<void> {
    const s = small ? '_small.webp' : '.webp'
    const [far, aux, spray] = await Promise.all(['far', 'far_aux', 'spray'].map((n) => loadLookup(base + n + s, { mipmaps: false })))
    const u = this.uniforms
    const { width: w, height: h } = this.forms
    const k = small ? 2 : 1
    const column = (x: number) => [0, 1, 2, 3].map((i) => [x, i / 4, 0] as const)
    u['tFar']!.value = this.unpack(far!, w / k, h / k, [[0, 0, 1], [0, 0.5, 0]], [1, 0.5], RGFormat)
    u['tFarBare']!.value = this.unpack(aux!, w / 2 / k, h / 2 / k, column(0), [0.5, 0.25], RGBAFormat)
    u['tFarLeaf']!.value = this.unpack(aux!, w / 2 / k, h / 2 / k, column(0.5), [0.5, 0.25], RGBAFormat)
    u['tCard']!.value = this.unpack(spray!, 2048 / k, 1024 / k, [[0, 0, 1], [0, 1 / 3, 0]], [1, 1 / 3], RGFormat, anisotropy)
    u['tCardAux']!.value = this.unpack(spray!, 1024 / k, 512 / k, [[0, 4 / 6, 0], [0.5, 4 / 6, 0], [0, 5 / 6, 0]], [0.5, 1 / 6], RGBAFormat, anisotropy)
    u['uSheet']!.value.set(w / k, h / k)
    for (const t of [far, aux, spray]) t!.dispose()
    this.pictures = true
  }

  private unpack(from: Texture, w: number, h: number, planes: (readonly [number, number, number])[], size: [number, number], format: typeof RGFormat | typeof RGBAFormat, anisotropy = 1): Texture {
    const target = new WebGLRenderTarget(w, h, { format, type: UnsignedByteType, depthBuffer: false, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, generateMipmaps: true, anisotropy })
    const at = [0, 1, 2, 3].map((i) => new Vector4(...(planes[i] ?? planes[0]!), 0))
    const pass = new FullscreenPass(unpackFrag, { tFrom: { value: from }, uPlanes: { value: at }, uPlane: { value: new Vector2(...size) } })
    const before = this.renderer.getRenderTarget()
    pass.render(this.renderer, target)
    this.renderer.setRenderTarget(before)
    pass.material.dispose()
    return target.texture
  }

  setSkeletons(s: Skeletons): void {
    this.uniforms['tWood']!.value = padded(s.wood, 2048)
    this.uniforms['tSpray']!.value = padded(s.spray, 2048)
    this.skeletons = s
  }

  /** Nothing is drawn before the pictures are there, nor a list that is empty. */
  show(): void {
    const lists = [this.solid, this.soft, this.mirror, ...this.shade, this.thick, this.fine, this.leafy, this.twiggy]
    this.meshes.forEach((m, i) => {
      m.visible = this.pictures && lists[i]!.count > 0
    })
  }
}
