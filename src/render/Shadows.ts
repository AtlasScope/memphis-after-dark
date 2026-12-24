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

/** Adds a depth-only twin of a mesh to the shadow layer. */
export function castShadow(mesh: Mesh, depthMaterial: Material): Mesh {
  const twin = mesh.clone(false) as Mesh
  twin.material = depthMaterial
  twin.position.set(0, 0, 0)
  twin.quaternion.identity()
  twin.scale.set(1, 1, 1)
  twin.updateMatrix() // the clone copies the parent's matrix, which would apply twice
  twin.layers.set(LAYER_SHADOW)
  mesh.add(twin)
  return twin
}

/** Half width of each cascade, times the reach. */
export const RADII = [1, 5, 26]

export class Shadows {
  private targets: WebGLRenderTarget[]
  private cams: OrthographicCamera[]
  private keys = ['', '', '']
  private age = [0, 0, 0]
  private center = new Vector3()

  constructor(
    private size: number,
    private reversed: boolean,
  ) {
    this.targets = RADII.map(() => {
      const t = new WebGLRenderTarget(size, size, { minFilter: NearestFilter, magFilter: NearestFilter })
      const d = new DepthTexture(size, size, reversed ? FloatType : UnsignedIntType)
      d.compareFunction = reversed ? GreaterEqualCompare : LessEqualCompare
      d.minFilter = d.magFilter = LinearFilter
      t.depthTexture = d
      return t
    })
    this.cams = RADII.map(() => {
      const c = new OrthographicCamera()
      c.layers.set(LAYER_SHADOW)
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
    const strong = G.uKeyColor.value.y * G.uCloudShadow.value * G.uExposure.value > 0.004 && dir.y > 0
    G.uShadowOn.value = strong ? 1 : 0
    if (!strong) return
    const texel = G.uShadowTexel.value
    RADII.forEach((k, i) => {
      const r = Math.min(reach * k, 9000)
      const cam = this.cams[i]!
      const step = r / 6
      this.center.set(Math.round(focus.x / step) * step, focus.y, Math.round(focus.z / step) * step)
      const key = `${dir.x.toFixed(4)},${dir.y.toFixed(4)},${dir.z.toFixed(4)},${this.center.x.toFixed(0)},${this.center.z.toFixed(0)},${r.toFixed(0)}`
      this.age[i]!++
      const maxAge = [2, 8, 60][i]!
      if (!force && key === this.keys[i] && this.age[i]! < maxAge) return
      this.keys[i] = key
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
