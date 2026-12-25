import {
  Color,
  DepthTexture,
  FloatType,
  HalfFloatType,
  LinearFilter,
  LinearMipmapLinearFilter,
  Matrix4,
  PerspectiveCamera,
  RGBAFormat,
  Scene,
  UnsignedIntType,
  Vector2,
  Vector3,
  WebGLRenderer,
  WebGLRenderTarget,
  LinearSRGBColorSpace,
  NoToneMapping,
} from 'three'
import type { Texture } from 'three'
import './glsl'
import { G } from './globals'
import { iris } from './Lighting'
import { Post } from './Post'
import { LAYER_REFLECT, Shadows } from './Shadows'
import { Sky } from './Sky'
import { Water } from './Water'
import type { Quality } from './quality'

/** Owns the frame: tables, shadows, reflection, scene, water, bloom, tone curve. */
export class Engine {
  readonly renderer: WebGLRenderer
  readonly scene = new Scene()
  readonly camera = new PerspectiveCamera(42, 1, 1, 160000)
  readonly sky: Sky
  readonly water: Water
  readonly post: Post
  readonly shadows: Shadows
  readonly reversedDepth: boolean
  /** Where the viewer's attention is; shadow detail concentrates here. */
  readonly focus = new Vector3()
  shadowReach = 300
  reflectionsOn = true
  resolutionScale = 1
  /** Called with the active camera before each scene pass so systems can cull. */
  onBeforePass: ((camera: PerspectiveCamera, pass: 'main' | 'reflection') => void) | null = null
  /** Development aid: show this texture instead of the finished frame. */
  debugTexture: Texture | null = null
  private main: WebGLRenderTarget
  private mirror: WebGLRenderTarget
  private mirrorCam = new PerspectiveCamera()
  private size = new Vector2(2, 2)
  private frame = 0

  constructor(
    canvas: HTMLCanvasElement,
    readonly quality: Quality,
  ) {
    this.renderer = new WebGLRenderer({
      canvas,
      antialias: false,
      alpha: false,
      depth: false,
      stencil: false,
      powerPreference: 'high-performance',
      reversedDepthBuffer: true,
    })
    const r = this.renderer
    r.outputColorSpace = LinearSRGBColorSpace // the composite pass writes display values itself
    r.toneMapping = NoToneMapping
    r.autoClear = false
    r.info.autoReset = false
    r.setClearColor(new Color(0, 0, 0), 1)
    this.reversedDepth = r.capabilities.reversedDepthBuffer === true
    this.sky = new Sky(quality.sky)
    this.water = new Water(quality.waterTaps, quality.highShadows)
    this.post = new Post(quality.bloomLevels)
    this.shadows = new Shadows(quality.shadowSize, this.reversedDepth)
    this.scene.matrixWorldAutoUpdate = true
    this.scene.add(this.sky.mesh, this.sky.stars, this.water.mesh)
    this.sky.mesh.layers.enable(LAYER_REFLECT)
    this.main = this.makeMain(2, 2)
    this.mirror = this.makeMirror(2, 2)
    this.mirrorCam.layers.set(LAYER_REFLECT)
  }

  private makeMain(w: number, h: number): WebGLRenderTarget {
    return new WebGLRenderTarget(w, h, {
      type: HalfFloatType,
      format: RGBAFormat,
      minFilter: LinearFilter,
      magFilter: LinearFilter,
      samples: this.quality.samples,
      depthTexture: new DepthTexture(w, h, this.reversedDepth ? FloatType : UnsignedIntType),
      resolveDepthBuffer: false,
    })
  }
  private makeMirror(w: number, h: number): WebGLRenderTarget {
    return new WebGLRenderTarget(w, h, {
      type: HalfFloatType,
      format: RGBAFormat,
      minFilter: LinearMipmapLinearFilter,
      magFilter: LinearFilter,
      generateMipmaps: true,
      depthTexture: new DepthTexture(w, h, this.reversedDepth ? FloatType : UnsignedIntType),
    })
  }

  get mirrorTexture(): Texture {
    return this.mirror.texture
  }

  get drawingSize(): Vector2 {
    return this.size
  }

  resize(cssWidth: number, cssHeight: number, devicePixelRatio: number): void {
    const pr = Math.min(devicePixelRatio, this.quality.pixelRatio) * this.resolutionScale
    const w = Math.max(2, Math.round(cssWidth * pr))
    const h = Math.max(2, Math.round(cssHeight * pr))
    this.camera.aspect = cssWidth / Math.max(1, cssHeight)
    this.camera.updateProjectionMatrix()
    if (w === this.size.x && h === this.size.y) return
    this.size.set(w, h)
    this.renderer.setPixelRatio(1)
    this.renderer.setSize(w, h, false)
    this.main.dispose()
    this.mirror.dispose()
    this.main = this.makeMain(w, h)
    this.mirror = this.makeMirror(Math.max(2, Math.round(w * this.quality.reflection)), Math.max(2, Math.round(h * this.quality.reflection)))
    this.post.setSize(w, h)
  }

  private renderMirror(): void {
    const cam = this.camera
    const m = this.mirrorCam
    const level = G.uWaterLevel.value
    // Slightly wider than the view: ripples look a little past the frame edge.
    const wide = 1.12
    m.fov = (Math.atan(Math.tan((cam.fov * Math.PI) / 360) * wide) * 360) / Math.PI
    m.aspect = cam.aspect
    m.near = cam.near
    m.far = cam.far
    m.position.set(cam.position.x, 2 * level - cam.position.y, cam.position.z)
    const fwd = new Vector3(0, 0, -1).applyQuaternion(cam.quaternion)
    const up = new Vector3(0, 1, 0).applyQuaternion(cam.quaternion)
    fwd.y *= -1
    up.y *= -1
    // Negating the mirrored up vector keeps the usual triangle winding; the image is flipped back by the projection.
    m.up.copy(up)
    m.lookAt(m.position.clone().add(fwd))
    m.updateMatrixWorld()
    m.updateProjectionMatrix()
    // The picture may stand aside for an open panel; the mirror then looks the same way, left and right swapped.
    const v = cam.view
    if (v?.enabled) m.setViewOffset(v.fullWidth, v.fullHeight, -v.offsetX / wide, v.offsetY / wide, v.width, v.height)
    else if (m.view?.enabled) m.clearViewOffset()
    const camSave = G.uCam.value.clone()
    const pixelSave = G.uPixel.value
    const clipSave = G.uClipY.value
    G.uCam.value.copy(m.position)
    G.uClipY.value = level - 0.05
    G.uPixel.value = (pixelSave * wide) / this.quality.reflection
    this.sky.updateCamera(m)
    this.onBeforePass?.(m, 'reflection')
    const r = this.renderer
    r.setRenderTarget(this.mirror)
    r.clear(true, true, false)
    r.render(this.scene, m)
    const w = this.water.uniforms
    w.tReflect.value = this.mirror.texture
    w.uReflectMat.value.copy(new Matrix4().multiplyMatrices(m.projectionMatrix, m.matrixWorldInverse))
    w.uReflect.value.set(1, Math.log2(this.mirror.width) - 2, G.uPixel.value, w.uReflect.value.w)
    G.uCam.value.copy(camSave)
    G.uClipY.value = clipSave
    G.uPixel.value = pixelSave
  }

  render(moonIllumination: number, urgency = 0, still = false): void {
    const r = this.renderer
    r.info.reset()
    this.frame++
    this.camera.updateMatrixWorld()
    G.uCam.value.copy(this.camera.position)
    G.uBendCenter.value.copy(this.camera.position)
    G.uPixel.value = (2 * Math.tan((this.camera.fov * Math.PI) / 360)) / this.size.y
    this.water.prepare(r)
    this.sky.immediate = still
    this.sky.update(r, moonIllumination, urgency)
    if (still) this.sky.refreshEnvironment(r)
    this.shadows.update(r, this.scene, this.focus, this.shadowReach, still)

    if (this.reflectionsOn) this.renderMirror()
    else this.water.uniforms.uReflect.value.x = 0

    this.sky.updateCamera(this.camera)
    this.onBeforePass?.(this.camera, 'main')
    r.setRenderTarget(this.main)
    r.clear(true, true, false)
    r.render(this.scene, this.camera)
    this.post.look.uIris.value = iris(this.camera)
    this.post.look.uSeed.value = still ? 0.37 : (this.frame % 64) / 64
    this.post.render(r, this.debugTexture ?? this.main.texture, null)
  }
}
