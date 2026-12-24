import {
  GLSL3,
  HalfFloatType,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  PlaneGeometry,
  RepeatWrapping,
  RGBAFormat,
  ShaderMaterial,
  Texture,
  Vector2,
  Vector3,
  Vector4,
  Matrix4,
  WebGLRenderer,
  WebGLRenderTarget,
} from 'three'
import { FullscreenPass } from './fullscreen'
import { belongs, BLACK, FLAT_NORMAL, G, globals, SURFACE } from './globals'
import { mulberry32 } from '../core/random'
import wavesFrag from './shaders/waves.frag.glsl?raw'
import vert from './shaders/water.vert.glsl?raw'
import frag from './shaders/water.frag.glsl?raw'

const WAVES = 64
/** Sizes of the four bands: metres covered by one copy of the texture. Must match TILE in the shader. */
const TILE = [4.3, 11, 29, 83]
/** Typical number of waves across one copy. */
const CYCLES = 13

/** Waves of similar length running within a cone around +x, as integers so the tile repeats. */
function waveSet(): Vector4[] {
  const rnd = mulberry32(1865)
  const out: Vector4[] = []
  for (let i = 0; i < WAVES; i++) {
    const k = CYCLES * Math.pow(2, (i / (WAVES - 1) - 0.5) * 2.1)
    const spread = (rnd() + rnd() + rnd() - 1.5) * 1.15
    const kx = Math.max(1, Math.round(Math.cos(spread) * k))
    const ky = Math.round(Math.sin(spread) * k)
    // Root-mean-square slope of the whole tile comes out at one.
    out.push(new Vector4(kx, ky, Math.sqrt(2 / WAVES / 1.06) * (0.55 + 0.9 * rnd()), rnd()))
  }
  return out
}

export class Water {
  readonly mesh: Mesh
  readonly uniforms
  private waves: WebGLRenderTarget
  private ready = false
  /** Wind over the water, m/s, as a vector towards which it blows (east, south). */
  readonly wind = new Vector2(-1.6, 2.2)
  /** 0 calm to 1 rain. */
  rain = 0

  constructor(taps: number, highShadows: boolean, size = 512, anisotropy = 8) {
    this.waves = new WebGLRenderTarget(size, size, {
      type: HalfFloatType,
      format: RGBAFormat,
      minFilter: LinearMipmapLinearFilter,
      magFilter: LinearFilter,
      wrapS: RepeatWrapping,
      wrapT: RepeatWrapping,
      depthBuffer: false,
      generateMipmaps: true,
      anisotropy,
    })
    this.uniforms = {
      ...globals(...SURFACE, 'uBendCenter'),
      ...belongs('river'),
      tWaves: { value: this.waves.texture },
      tCurrents: { value: FLAT_NORMAL as Texture },
      uScroll: { value: new Vector4() },
      uBand: { value: new Vector4() },
      uWaveDir: { value: new Vector2(0, 1) },
      tReflect: { value: BLACK as Texture },
      uReflectMat: { value: new Matrix4() },
      uReflect: { value: new Vector4(0, 6, 0.002, 700) },
      tFlow: { value: BLACK as Texture },
      uFlowRect: { value: new Vector4(0, 0, 1, 1) },
      uFlowInfo: { value: new Vector4(1, 1.4, 0, 3) },
      uRain: { value: 0 },
      tWake: { value: BLACK as Texture },
      uWakeRect: { value: new Vector4(1e6, 1e6, 1e-6, 1e-6) },
      uMud: { value: new Vector3(0.128, 0.098, 0.063) },
      uRiverSlope: { value: 0.00008 },
    }
    const geo = new PlaneGeometry(90000, 90000, 48, 48)
    geo.rotateX(-Math.PI / 2)
    this.mesh = new Mesh(
      geo,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: vert,
        fragmentShader: frag,
        uniforms: this.uniforms,
        defines: { TAPS: taps, ...(highShadows ? { HIGH_SHADOWS: 1 } : {}) },
      }),
    )
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 400
  }

  prepare(renderer: WebGLRenderer): void {
    if (!this.ready) {
      this.ready = true
      const pass = new FullscreenPass(wavesFrag, { uWaves: { value: waveSet() } })
      pass.render(renderer, this.waves)
      pass.material.dispose()
    }
    const u = this.uniforms
    const t = G.uTime.value
    const wind = Math.min(12, Math.max(0.6, this.wind.length()))
    u.uWaveDir.value.copy(this.wind).normalize()
    // Deep-water waves travel at sqrt(g L / 2 pi); worked out here in double precision.
    const travel = TILE.map((size) => {
      const speed = Math.sqrt((9.81 * (size / CYCLES)) / (2 * Math.PI))
      return ((speed * t) / size) % 1
    })
    u.uScroll.value.set(travel[0]!, travel[1]!, travel[2]!, travel[3]!)
    // Total slope variance follows Cox and Munk; the river's fetch is too short for long waves.
    const total = 0.003 + 0.00512 * wind
    const share = [0.3, 0.36, 0.2, 0.035 * Math.min(1, wind / 6)]
    u.uBand.value.set(...(share.map((s) => Math.sqrt(s * total)) as [number, number, number, number]))
    u.uRain.value = this.rain
  }
}
