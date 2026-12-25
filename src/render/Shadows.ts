import {
  DepthTexture,
  FloatType,
  GreaterEqualCompare,
  LessEqualCompare,
  Matrix4,
  Mesh,
  NearestFilter,
  LinearFilter,
  OrthographicCamera,
  Scene,
  UnsignedIntType,
  Vector3,
  WebGLRenderer,
  WebGLRenderTarget,
} from 'three'
import type { Material } from 'three'
import { G } from './globals'

export const LAYER_SHADOW = 1
export const LAYER_REFLECT = 2
/** What the widest cascade sees: a texel there is nine metres across, so only the ground and tall or broad things belong. */
export const LAYER_SHADOW_FAR = 3

/** Adds a depth-only twin of a mesh to the shadow layer. `far: false` keeps small things out of the widest cascade. */
export function castShadow(mesh: Mesh, depthMaterial: Material, far = true): Mesh {
  const twin = mesh.clone(false) as Mesh
  twin.material = depthMaterial
  twin.position.set(0, 0, 0)
  twin.quaternion.identity()
  twin.scale.set(1, 1, 1)
  twin.updateMatrix() // the clone copies the parent's matrix, which would apply twice
  twin.layers.set(LAYER_SHADOW)
  if (far) twin.layers.enable(LAYER_SHADOW_FAR)
  mesh.add(twin)
  return twin
}

/** Half width of each cascade, times the reach. */
export const RADII = [1, 5, 26]
/** Frames until a cascade is drawn again although nothing asks for it, and the fewest between two drawings while the sun runs. */
const LONGEST = [2, 8, 60]
const SHORTEST = [1, 3, 11]

export class Shadows {
  private targets: WebGLRenderTarget[]
  private cams: OrthographicCamera[]
  private suns = ['', '', '']
  private places = ['', '', '']
  private age = [0, 0, 0]
  private center = new Vector3()

  constructor(
    private size: number,
    private reversed: boolean,
    /** Small devices: no shadows by moonlight, which street lamps outshine anyway, and drawn less often. */
    private thrifty = false,
  ) {
    this.targets = RADII.map(() => {
      const t = new WebGLRenderTarget(size, size, { minFilter: NearestFilter, magFilter: NearestFilter })
      const d = new DepthTexture(size, size, reversed ? FloatType : UnsignedIntType)
      d.compareFunction = reversed ? GreaterEqualCompare : LessEqualCompare
      d.minFilter = d.magFilter = LinearFilter
      t.depthTexture = d
      return t
    })
    this.cams = RADII.map((_, i) => {
      const c = new OrthographicCamera()
      c.layers.set(i === RADII.length - 1 ? LAYER_SHADOW_FAR : LAYER_SHADOW)
      return c
    })
    G.tShadow0.value = this.targets[0]!.depthTexture
    G.tShadow1.value = this.targets[1]!.depthTexture
    G.tShadow2.value = this.targets[2]!.depthTexture
  }

  private ready = false

  update(renderer: WebGLRenderer, scene: Scene, focus: Vector3, reach: number, force: boolean): void {
    if (!this.ready) {
      // Shadow samplers must be bound to real depth textures even while no light casts shadows.
      this.ready = true
      for (const t of this.targets) {
        renderer.setRenderTarget(t)
        renderer.clear(true, true, false)
      }
    }
    const dir = G.uKeyDir.value
    // The sun gives a thousand times the light of the moon; anything above a thousandth of a kilolux is the sun.
    const enough = !this.thrifty || G.uKeyColor.value.y > 0.001
    const strong = enough && G.uKeyColor.value.y * G.uCloudShadow.value * G.uExposure.value > 0.004 && dir.y > 0
    G.uShadowOn.value = strong ? 1 : 0
    if (!strong) return
    const texel = G.uShadowTexel.value
    let drawn = 0
    RADII.forEach((k, i) => {
      const r = Math.min(reach * k, 9000)
      const cam = this.cams[i]!
      const step = r / 6
      this.center.set(Math.round(focus.x / step) * step, focus.y, Math.round(focus.z / step) * step)
      const sun = `${dir.x.toFixed(4)},${dir.y.toFixed(4)},${dir.z.toFixed(4)}`
      const place = `${this.center.x.toFixed(0)},${this.center.z.toFixed(0)},${r.toFixed(0)}`
      const age = ++this.age[i]!
      const due = (sun === this.suns[i] ? LONGEST : SHORTEST)[i]! * (this.thrifty ? 1.5 : 1)
      const wanted = place !== this.places[i] || age >= due
      // One map a frame keeps frames alike: a wider one waits for a frame in which no other was drawn, though not for long.
      if (!force && (!wanted || drawn > 1 || (drawn > 0 && age < 2 * due))) return
      drawn++
      this.suns[i] = sun
      this.places[i] = place
      this.age[i] = 0
      const depth = r + 900
      cam.left = -r
      cam.right = r
      cam.top = r
      cam.bottom = -r
      cam.near = 1
      cam.far = depth * 2 + 2000
      cam.position.copy(this.center).addScaledVector(dir, depth + 800)
      cam.up.set(0, 1, 0)
      if (dir.y > 0.99) cam.up.set(0, 0, -1)
      cam.lookAt(this.center)
      cam.updateMatrixWorld()
      cam.updateProjectionMatrix()
      renderer.setRenderTarget(this.targets[i]!)
      renderer.clear(true, true, false)
      renderer.render(scene, cam)
      const m = G.uShadowMat.value[i]!
      const bias = this.reversed
        ? new Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 1, 0, 0, 0, 0, 1)
        : new Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1)
      m.multiplyMatrices(bias, new Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse))
      texel.setComponent(i, (2 * r) / this.size)
    })
  }
}
