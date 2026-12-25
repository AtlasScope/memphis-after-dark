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
import { smoothstep } from '../core/math'
import { BLACK, G } from './globals'
import { iris, shade } from './Lighting'
import { Post } from './Post'
import { LAYER_REFLECT, Shadows } from './Shadows'
import { Sky } from './Sky'
import { Water } from './Water'
import type { Quality } from './quality'

/** Slopes of the lines of sight that look for water. */
const DIPS = [0.004, 0.008, 0.015, 0.027, 0.045, 0.075, 0.12, 0.2, 0.33, 0.55, 0.95, 1.8, 5]

/** Where the height of a wet street is taken, metres ahead of the camera, and how much each place counts. */
const AHEAD = [
  [6, 0.45],
  [14, 0.35],
  [30, 0.2],
] as const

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
  /** Tells whether a place on the map is under water. The mirror rests while no water is in view. */
  wet: ((east: number, north: number) => boolean) | null = null
  /** Height of the ground at a place on the map. In the rain the street around a low camera becomes the mirror. */
  ground: ((east: number, north: number) => number) | null = null
  /** How far ahead the first water in view lies, metres along the line of sight. Infinity: there is none. */
  private shore = 0
  private street = { share: 0, height: NaN }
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
    this.shadows = new Shadows(quality.shadowSize, this.reversedDepth, quality.tier === 'low')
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
      // Water and wet asphalt blur the picture far more towards the eye than sideways.
      anisotropy: { low: 4, medium: 4, high: 8, ultra: 16 }[this.quality.tier],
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

  /** Looks along a fan of lines of sight, most of them close to the horizon, for the nearest that meets water. Buildings in between do not count. */
  private nearestWater(): number {
    if (!this.wet) return 0
    const cam = this.camera
    const up = cam.position.y - G.uWaterLevel.value
    if (up < 30 && this.wet(cam.position.x, -cam.position.z)) return 0
    const e = cam.matrixWorld.elements
    const tall = Math.tan((cam.fov * Math.PI) / 360) * 1.15
    const wide = tall * cam.aspect
    const ahead = Math.atan2(-e[8]!, e[10]!) // clockwise from north
    const span = Math.min(Math.PI, Math.atan(wide / Math.max(0.05, Math.hypot(e[8]!, e[10]!) - tall * Math.abs(e[9]!))))
    let nearest = Infinity
    for (let i = -8; i <= 8; i++) {
      const a = ahead + (span * i) / 8
      const x = Math.sin(a)
      const z = -Math.cos(a)
      /** Distance in front of the camera where this line of sight meets water, or Infinity. */
      const meets = (dip: number): number => {
        const far = up / dip
        // Within the picture? In the camera's own axes, looking along -z.
        const front = -(e[8]! * x - e[9]! * dip + e[10]! * z)
        if (far > 14000 || front * far >= nearest || front <= 0) return Infinity
        if (Math.abs(e[0]! * x - e[1]! * dip + e[2]! * z) > front * wide || Math.abs(e[4]! * x - e[5]! * dip + e[6]! * z) > front * tall) return Infinity
        return this.wet!(cam.position.x + x * far, -(cam.position.z + z * far)) ? front * far : Infinity
      }
      // From the steepest line up: the first hit is the nearest, and between it and the line below lies the bank.
      for (let d = DIPS.length - 1; d >= 0; d--) {
        let found = meets(DIPS[d]!)
        if (found === Infinity) continue
        nearest = found
        let near = DIPS[d]!
        let past = DIPS[d + 1] ?? near * 2
        for (let k = 0; k < 4; k++) {
          const mid = Math.sqrt(near * past)
          found = meets(mid)
          if (found === Infinity) past = mid
          else {
            nearest = found
            near = mid
          }
        }
        break
      }
    }
    return nearest
  }

  /** How much of the mirror belongs to the wet street: all of it for somebody standing there, nothing from the air or over the river. */
  private wetStreet(still: boolean): number {
    const rain = smoothstep(0.2, 0.6, G.uWet.value)
    if (!this.ground || rain <= 0) return 0
    const { x, y, z } = this.camera.position
    const under = this.ground(x, -z)
    const share = rain * (1 - smoothstep(10, 17, y - under))
    if (share <= 0 || under <= G.uWaterLevel.value + 0.3) return 0
    // The mirror lies at the height of the pavement one looks at, some steps ahead.
    const e = this.camera.matrixWorld.elements
    const flat = Math.max(0.2, Math.hypot(e[8]!, e[10]!))
    let height = 0
    for (const [metres, weight] of AHEAD) height += weight * this.ground(x - (e[8]! / flat) * metres, -(z - (e[10]! / flat) * metres))
    const s = this.street
    s.height = still || !(Math.abs(height - s.height) < 3) ? height : s.height + (height - s.height) * 0.12
    return share
  }

  /** `first`: nothing nearer than this can show in the mirror, because the mirror itself only begins there. */
  private renderMirror(level: number, street = false, first = 0): void {
    const cam = this.camera
    const m = this.mirrorCam
    // Slightly wider than the view: ripples look a little past the frame edge.
    const wide = 1.12
    m.fov = (Math.atan(Math.tan((cam.fov * Math.PI) / 360) * wide) * 360) / Math.PI
    m.aspect = cam.aspect
    m.near = Math.max(cam.near, first)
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
    // Beside a wet street everything counts, not only what the river can see.
    m.layers.set(LAYER_REFLECT)
    if (street && this.quality.tier !== 'low') m.layers.enable(0)
    this.water.mesh.visible = !street
    G.tReflect.value = BLACK
    G.uStreet.value.x = 0
    this.sky.updateCamera(m)
    this.onBeforePass?.(m, 'reflection')
    const r = this.renderer
    r.setRenderTarget(this.mirror)
    r.clear(true, true, false)
    r.render(this.scene, m)
    this.water.mesh.visible = true
    const w = this.water.uniforms
    const view = new Matrix4().multiplyMatrices(m.projectionMatrix, m.matrixWorldInverse)
    if (street) {
      G.tReflect.value = this.mirror.texture
      G.uReflectMat.value.copy(view)
      G.uStreet.value.set(1, level, G.uPixel.value, 0)
    } else {
      const p = m.projectionMatrix.elements
      w.tReflect.value = this.mirror.texture
      w.tReflectDepth.value = this.mirror.depthTexture!
      w.uReflectDepth.value.set(p[10]!, p[14]!, this.reversedDepth ? 1 : 0)
      w.uReflectMat.value.copy(view)
      w.uReflect.value.set(1, 0, G.uPixel.value, w.uReflect.value.w)
    }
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

    if (still || this.frame % 6 === 0) this.shore = this.nearestWater()
    // Small devices draw the mirror in every other frame; it keeps the matrices it was drawn with, so it stays in place.
    const river = this.water.uniforms.uReflect.value
    const street = this.reflectionsOn ? this.wetStreet(still) : 0
    const due = still || this.quality.reflection > 0.5 || this.frame % 2 === 0
    if (street > 0) {
      river.x = 0
      if (due || G.uStreet.value.x === 0) this.renderMirror(this.street.height, true)
      G.uStreet.value.x = street
    } else {
      G.uStreet.value.x = 0
      if (!this.reflectionsOn || this.shore === Infinity) river.x = 0
      // The houses between the viewer and the bank stand in front of the mirror, not in it.
      else if (due || river.x === 0) this.renderMirror(G.uWaterLevel.value, false, this.shore * 0.7)
    }

    this.sky.updateCamera(this.camera)
    this.onBeforePass?.(this.camera, 'main')
    r.setRenderTarget(this.main)
    r.clear(true, true, false)
    r.render(this.scene, this.camera)
    this.post.look.uIris.value = iris(this.camera)
    const { x, y, z } = this.camera.position
    const e = this.camera.matrixWorld.elements
    this.post.look.uGaze.value.set(-e[8]!, -e[10]!, Math.max(0, y - (this.ground?.(x, -z) ?? y)), shade.stops)
    this.post.look.uSeed.value = still ? 0.37 : (this.frame % 64) / 64
    this.post.render(r, this.debugTexture ?? this.main.texture, null)
  }
}
