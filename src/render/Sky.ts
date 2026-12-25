import {
  AdditiveBlending,
  BufferAttribute,
  BufferGeometry,
  ClampToEdgeWrapping,
  GLSL3,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  LinearFilter,
  LinearMipmapLinearFilter,
  Matrix3,
  Matrix4,
  Mesh,
  PerspectiveCamera,
  RepeatWrapping,
  RGBAFormat,
  ShaderMaterial,
  Texture,
  UnsignedByteType,
  Vector2,
  Vector3,
  Vector4,
  WebGL3DRenderTarget,
  WebGLRenderer,
  WebGLRenderTarget,
} from 'three'
import { FullscreenPass } from './fullscreen'
import { Atmosphere } from './Atmosphere'
import { BLACK, G, LUT, WRAP_X, globals, SKY, WHITE } from './globals'
import noiseFrag from './shaders/cloudnoise.frag.glsl?raw'
import mapFrag from './shaders/cloudmap.frag.glsl?raw'
import cloudFrag from './shaders/clouds.frag.glsl?raw'
import airFrag from './shaders/airmap.frag.glsl?raw'
import envFrag from './shaders/env.frag.glsl?raw'
import irrFrag from './shaders/irradiance.frag.glsl?raw'
import skyFrag from './shaders/sky.frag.glsl?raw'
import skyVert from './shaders/sky.vert.glsl?raw'
import starVert from './shaders/stars.vert.glsl?raw'
import starFrag from './shaders/stars.frag.glsl?raw'
import { siderealTime } from '../geo/astronomy'
import { starFrame } from '../geo/planets'

export interface CloudState {
  cover: number
  base: number
  thickness: number
  density: number
  cirrus: number
  /** Share of the sky with small high puffs, and their height in km. */
  alto: number
  altoHeight: number
  stratus: number
  scale: number
  seed: number
  /** 0 an even layer, 1 a thunderstorm with deep cells and a torn base. */
  turmoil: number
  rain: number
  snow: number
}

export interface SkyQuality {
  domeWidth: number
  domeHeight: number
  steps: number
  tilesPerFrame: number
  noiseSize: number
  /** Texels on a side of the map with cloud shadows. */
  airSize: number
}

const TILE_COLS = 8
const TILE_ROWS = 4
const TILES = TILE_COLS * TILE_ROWS

export class Sky {
  readonly atmosphere = new Atmosphere()
  readonly mesh: Mesh
  readonly stars: Mesh
  private noise: WebGL3DRenderTarget
  private map: WebGLRenderTarget
  private noiseReady = false
  private domes: WebGLRenderTarget[]
  private domeExposure = [1, 1, 1]
  private domeDip = [0, 0, 0]
  private prev = 0
  private cur = 1
  private back = 2
  private tile = 0
  private filled = 0
  /** The whole dome was drawn at once: the one before it belongs to another hour and must not come back. */
  private alone = false
  private cloudPass: FullscreenPass
  private env: WebGLRenderTarget
  private irr: [WebGLRenderTarget, WebGLRenderTarget]
  private irrIndex = 0
  private envPass: FullscreenPass
  private airPass: FullscreenPass
  private air: WebGLRenderTarget
  private irrPass: FullscreenPass
  private cloudUniforms = {
    tCloudA: { value: BLACK as Texture },
    tCloudB: { value: BLACK as Texture },
    uCloudMix: { value: new Vector3(1, 1, 1) },
    uCloudDip: { value: new Vector2() },
  }
  private starMatrix = new Matrix3()
  readonly uniforms = {
    uCloud: { value: new Vector4(0.35, 1.4, 1.1, 1) },
    uCloud2: { value: new Vector4(0.4, 0.1, 7, 0) },
    uAlto: { value: new Vector2(0, 4.4) },
    uDrift: { value: new Vector4() },
    uTurmoil: { value: 0 },
    uShafts: { value: 0 },
    uSteps: { value: 40 },
    uDip: { value: 0 },
    tMoon: { value: WHITE as Texture },
    uMoonInfo: { value: new Vector4(0.0045, 1, 1, 0) },
    uMoonRight: { value: new Vector3(1, 0, 0) },
    uMilky: { value: 1.4e-6 },
    uFlash: { value: new Vector4(0, 1, 0, 0) },
    uInvViewProj: { value: new Matrix4() },
    uStarGain: { value: 1 },
  }
  /** When true every update redraws the whole sky at once: used for stills and tests. */
  immediate = false

  constructor(private quality: SkyQuality) {
    const { domeWidth: w, domeHeight: h, noiseSize: n } = quality
    this.noise = new WebGL3DRenderTarget(n, n, n, {
      type: UnsignedByteType,
      format: RGBAFormat,
      minFilter: LinearFilter,
      magFilter: LinearFilter,
      wrapS: RepeatWrapping,
      wrapT: RepeatWrapping,
      depthBuffer: false,
    })
    this.noise.texture.wrapR = RepeatWrapping
    const m = w > 1600 ? 1024 : 512
    this.map = new WebGLRenderTarget(m, m, {
      type: UnsignedByteType,
      format: RGBAFormat,
      minFilter: LinearFilter,
      magFilter: LinearFilter,
      wrapS: RepeatWrapping,
      wrapT: RepeatWrapping,
      depthBuffer: false,
    })
    this.domes = [0, 1, 2].map(() => new WebGLRenderTarget(w, h, { ...LUT, ...WRAP_X }))
    this.env = new WebGLRenderTarget(256, 128, { ...LUT, ...WRAP_X, minFilter: LinearMipmapLinearFilter, generateMipmaps: true, wrapT: ClampToEdgeWrapping })
    this.irr = [new WebGLRenderTarget(16, 16, LUT), new WebGLRenderTarget(16, 16, LUT)]
    this.uniforms.uSteps.value = quality.steps

    const { uCloud, uCloud2, uAlto, uDrift, uTurmoil } = this.uniforms
    const shape = { tNoise: { value: this.noise.texture }, tCloudMap: { value: this.map.texture }, uCloud, uCloud2, uAlto, uDrift, uTurmoil }
    const light = globals('uSunDir', 'uMoonDir', 'uSunE', 'uMoonE', 'uAtmo')
    const trans = { tTransmittance: { value: this.atmosphere.transmittance } }
    this.cloudPass = new FullscreenPass(cloudFrag, {
      ...globals(...SKY, 'uWind'),
      ...light,
      ...trans,
      ...shape,
      uShafts: this.uniforms.uShafts,
      uSteps: this.uniforms.uSteps,
      uDip: this.uniforms.uDip,
    })
    this.envPass = new FullscreenPass(envFrag, {
      ...globals(...SKY, 'uKeyDir', 'uKeyColor', 'uCloudShadow'),
      ...this.cloudUniforms,
      tIrrPrev: { value: BLACK },
    })
    this.irrPass = new FullscreenPass(irrFrag, { ...globals('uTime', 'uCam', 'uExposure', 'uWaterLevel'), tEnvMap: { value: this.env.texture } })
    G.tEnv.value = this.env.texture
    this.air = new WebGLRenderTarget(quality.airSize, quality.airSize, {
      type: UnsignedByteType,
      format: RGBAFormat,
      minFilter: LinearFilter,
      magFilter: LinearFilter,
      depthBuffer: false,
    })
    this.airPass = new FullscreenPass(airFrag, {
      ...globals('uGlowRect', 'uKeyDir'),
      ...shape,
      tGlowSource: { value: BLACK },
    })

    const geo = new BufferGeometry()
    geo.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3))
    this.mesh = new Mesh(
      geo,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: skyVert,
        fragmentShader: skyFrag,
        uniforms: {
          ...globals(...SKY),
          ...light,
          ...trans,
          ...this.cloudUniforms,
          tNoise: shape.tNoise,
          uStarMat: { value: this.starMatrix },
          tMoon: this.uniforms.tMoon,
          uMoonInfo: this.uniforms.uMoonInfo,
          uMoonRight: this.uniforms.uMoonRight,
          uMilky: this.uniforms.uMilky,
          uFlash: this.uniforms.uFlash,
          uInvViewProj: this.uniforms.uInvViewProj,
        },
        depthWrite: false,
      }),
    )
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 500
    this.stars = this.buildStars()
  }

  private buildStars(): Mesh {
    const geo = new InstancedBufferGeometry()
    geo.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3))
    geo.setIndex([0, 1, 2, 0, 2, 3])
    geo.instanceCount = 0
    const mesh = new Mesh(
      geo,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: starVert,
        fragmentShader: starFrag,
        uniforms: { ...globals(...SKY, 'uPixel'), ...this.cloudUniforms, uStarMat: { value: this.starMatrix }, uGain: this.uniforms.uStarGain },
        depthWrite: false,
        transparent: true,
        blending: AdditiveBlending,
      }),
    )
    mesh.frustumCulled = false
    mesh.renderOrder = 510
    return mesh
  }

  /** Star data: unit vectors (equatorial), visual magnitude and linear colour. */
  setStars(dirMag: Float32Array, color: Float32Array): void {
    const geo = this.stars.geometry as InstancedBufferGeometry
    geo.setAttribute('aStar', new InstancedBufferAttribute(dirMag, 4))
    geo.setAttribute('aColor', new InstancedBufferAttribute(color, 3))
    geo.instanceCount = dirMag.length / 4
  }

  setClouds(c: CloudState): void {
    this.uniforms.uCloud.value.set(c.cover, c.base, c.thickness, c.density)
    this.uniforms.uCloud2.value.set(c.cirrus, c.stratus, c.scale, c.seed)
    this.uniforms.uAlto.value.set(c.alto, c.altoHeight)
    this.uniforms.uTurmoil.value = c.turmoil
    this.uniforms.uShafts.value = Math.max(c.rain, c.snow * 0.6)
  }

  /** World (+X east, +Y up, -Z north) to equatorial, in the frame of the star catalogue. */
  updateStarMatrix(ms: number, lat: number, lon: number): void {
    const lst = ((siderealTime(ms) + lon) * Math.PI) / 180
    const phi = (lat * Math.PI) / 180
    const sl = Math.sin(phi)
    const cl = Math.cos(phi)
    const st = Math.sin(lst)
    const ct = Math.cos(lst)
    // Rows: equatorial x, y, z expressed in east, up, south.
    this.starMatrix.set(-st, cl * ct, sl * ct, ct, cl * st, sl * st, 0, sl, -cl)
    // The stars are packed for the equinox of 2026, which has moved by 1.8 degrees since 1900.
    this.starMatrix.premultiply(new Matrix3().fromArray(starFrame(ms)).transpose())
  }

  private renderNoise(renderer: WebGLRenderer): void {
    const pass = new FullscreenPass(noiseFrag, { uSlice: { value: 0 }, uSize: { value: this.quality.noiseSize } })
    for (let i = 0; i < this.quality.noiseSize; i++) {
      pass.material.uniforms['uSlice']!.value = i
      pass.render(renderer, this.noise as unknown as WebGLRenderTarget, i)
    }
    pass.material.dispose()
    const map = new FullscreenPass(mapFrag, {})
    map.render(renderer, this.map)
    map.material.dispose()
    this.noiseReady = true
  }

  /** How far below level the clouds can be seen from here: down to the horizon, and further from above them. */
  private dip(): number {
    const h = Math.max(G.uCam.value.y, 0) / 1000
    return Math.min(0.3, Math.acos(6371 / (6371 + h)) + Math.max(0, h - this.uniforms.uCloud.value.y) / 24 + 0.002)
  }

  private drawTiles(renderer: WebGLRenderer, count: number): void {
    const { domeWidth: w, domeHeight: h } = this.quality
    const target = this.domes[this.back]!
    if (this.tile === 0) {
      this.domeExposure[this.back] = G.uExposure.value
      this.domeDip[this.back] = this.dip()
    }
    this.uniforms.uDip.value = this.domeDip[this.back]!
    const exposure = G.uExposure.value
    G.uExposure.value = this.domeExposure[this.back]!
    target.scissorTest = true
    for (let k = 0; k < count && this.tile < TILES; k++, this.tile++) {
      const tw = w / TILE_COLS
      const th = h / TILE_ROWS
      target.scissor.set((this.tile % TILE_COLS) * tw, Math.floor(this.tile / TILE_COLS) * th, tw, th)
      this.cloudPass.render(renderer, target)
    }
    target.scissorTest = false
    G.uExposure.value = exposure
  }

  update(renderer: WebGLRenderer, moonIllumination: number, urgency: number): void {
    if (!this.noiseReady) this.renderNoise(renderer)
    const autoClear = renderer.autoClear
    renderer.autoClear = false
    const changed = this.atmosphere.update(renderer, moonIllumination)
    this.updateAir(renderer, urgency)
    // After a leap in time the clouds of the old hour would glow white, or go black, in the light of the new one.
    const leap = Math.abs(Math.log2(G.uExposure.value / this.domeExposure[this.cur]!)) > 2
    const all = this.immediate || this.filled < 2 || leap
    const passes = all ? (this.filled < 2 ? 2 - this.filled : 1) : 1
    for (let p = 0; p < passes; p++) {
      if (all) this.tile = 0
      this.drawTiles(renderer, all ? TILES : Math.min(TILES, Math.ceil(this.quality.tilesPerFrame * (1 + urgency * 5))))
      if (this.tile >= TILES) {
        const old = this.prev
        this.prev = this.cur
        this.cur = this.back
        this.back = old
        this.tile = 0
        this.filled = Math.min(2, this.filled + 1)
        this.alone = all
      }
    }
    const c = this.cloudUniforms
    const a = this.alone ? this.cur : this.prev
    c.tCloudA.value = this.domes[a]!.texture
    c.tCloudB.value = this.domes[this.cur]!.texture
    c.uCloudDip.value.set(this.domeDip[a]!, this.domeDip[this.cur]!)
    const e = G.uExposure.value
    c.uCloudMix.value.set(all ? 1 : this.tile / TILES, e / this.domeExposure[a]!, e / this.domeExposure[this.cur]!)

    if (changed || all || this.tile % 4 === 0) this.refreshEnvironment(renderer)
    G.uEnvScale.value = e / this.bakedExposure
    renderer.autoClear = autoClear
  }

  private airAge = 99
  /** Cloud shadows, folded into the city glow map so that no material needs another texture. */
  private updateAir(renderer: WebGLRenderer, urgency: number): void {
    const glow = G.tCityGlow.value
    const fresh = glow !== this.air.texture
    if (fresh) this.airPass.material.uniforms['tGlowSource']!.value = glow
    if (!fresh && !this.immediate && urgency <= 0 && ++this.airAge < 6) return
    this.airAge = 0
    this.airPass.render(renderer, this.air)
    G.tCityGlow.value = this.air.texture
  }

  /** Redraws the environment map and the irradiance table from the current sky. */
  refreshEnvironment(renderer: WebGLRenderer): void {
    const next = 1 - this.irrIndex
    this.envPass.material.uniforms['tIrrPrev']!.value = this.irr[this.irrIndex]!.texture
    this.envPass.render(renderer, this.env)
    this.irrPass.render(renderer, this.irr[next]!)
    this.irrIndex = next
    G.tIrradiance.value = this.irr[next]!.texture
    this.bakedExposure = G.uExposure.value
    G.uEnvScale.value = 1
  }

  private bakedExposure = 1

  updateCamera(camera: PerspectiveCamera): void {
    this.uniforms.uInvViewProj.value.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).invert()
  }
}
