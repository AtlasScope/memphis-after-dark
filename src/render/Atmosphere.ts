import { Vector3, WebGLRenderTarget } from 'three'
import type { WebGLRenderer } from 'three'
import { FullscreenPass } from './fullscreen'
import { G, LUT, WRAP_X, globals } from './globals'
import transmittanceFrag from './shaders/transmittance.frag.glsl?raw'
import multiFrag from './shaders/multiscatter.frag.glsl?raw'
import skyFrag from './shaders/skyview.frag.glsl?raw'

const RG = 6371
const RT = 6471
const SUN_ILLUMINANCE = 128 // klx above the atmosphere
const MOON_ILLUMINANCE = 0.00027 // klx, full moon

/** Lookup tables for the sky, refreshed only when their inputs change. */
export class Atmosphere {
  private tTrans = new WebGLRenderTarget(256, 64, LUT)
  private tMulti = new WebGLRenderTarget(32, 32, LUT)
  private tSky = new WebGLRenderTarget(256, 160, { ...LUT, ...WRAP_X })
  private transPass = new FullscreenPass(transmittanceFrag, globals('uAtmo', 'uTime', 'uCam', 'uExposure', 'uWaterLevel'))
  private multiPass = new FullscreenPass(multiFrag, {
    ...globals('uAtmo', 'uTime', 'uCam', 'uExposure', 'uWaterLevel'),
    tTransmittance: { value: this.tTrans.texture },
  })
  private skyPass = new FullscreenPass(skyFrag, {
    ...globals('uAtmo', 'uTime', 'uCam', 'uExposure', 'uWaterLevel', 'uSunDir', 'uMoonDir', 'uSunE', 'uMoonE'),
    tTransmittance: { value: this.tTrans.texture },
    tMultiScatter: { value: this.tMulti.texture },
  })
  private lutKey = ''
  private skyKey = ''

  constructor() {
    G.tSkyView.value = this.tSky.texture
  }

  /** Transmittance table for passes that draw the sun and moon discs. */
  get transmittance() {
    return this.tTrans.texture
  }

  /** Returns true when the sky changed and dependants should refresh. */
  update(renderer: WebGLRenderer, moonIllumination: number): boolean {
    G.uSunE.value.setScalar(SUN_ILLUMINANCE)
    G.uMoonE.value.set(0.93, 0.97, 1.05).multiplyScalar(MOON_ILLUMINANCE * Math.pow(moonIllumination, 1.6))
    const a = G.uAtmo.value
    const lutKey = `${a.x.toFixed(4)},${a.y.toFixed(2)},${a.w.toFixed(2)}`
    if (lutKey !== this.lutKey) {
      this.lutKey = lutKey
      this.skyKey = ''
      this.transPass.render(renderer, this.tTrans)
      this.multiPass.render(renderer, this.tMulti)
    }
    const s = G.uSunDir.value
    const m = G.uMoonDir.value
    const skyKey = [s.x, s.y, s.z, m.x, m.y, moonIllumination].map((v) => v.toFixed(3)).join() + (G.uCam.value.y / 200).toFixed(0)
    if (skyKey === this.skyKey) return false
    this.skyKey = skyKey
    this.skyPass.render(renderer, this.tSky)
    return true
  }
}

/** CPU copy of the transmittance integral, for the colour of direct sun and moon light. */
export function transmittanceToGround(sinAlt: number, out: Vector3): Vector3 {
  const a = G.uAtmo.value
  const r0 = RG + 0.08
  const b = r0 * sinAlt
  const hitGround = b < 0 && b * b - (r0 - RG) * (r0 + RG) > 0
  if (hitGround) return out.set(0, 0, 0)
  const d = -b + Math.sqrt(b * b + (RT - r0) * (RT + r0))
  let tr = 0
  let tg = 0
  let tb = 0
  const N = 48
  let prev = 0
  for (let i = 1; i <= N; i++) {
    const x = i / N
    const t1 = d * x * x
    const t = (prev + t1) / 2
    const dt = t1 - prev
    prev = t1
    const h = Math.max(0, Math.sqrt(r0 * r0 + t * t + 2 * r0 * sinAlt * t) - RG)
    const R = Math.exp(-h / 8)
    const M = (a.x * Math.exp(-h / a.y) + 1.2e-3 * Math.exp(-h / 1.2)) * 1.11
    const O = Math.max(0, 1 - Math.abs(h - 25) / 15)
    tr += (7.87e-3 * R + M + 2.15e-3 * O) * dt
    tg += (14.59e-3 * R + M + 1.65e-3 * O) * dt
    tb += (30.25e-3 * R + M + 0.09e-3 * O) * dt
  }
  return out.set(Math.exp(-tr), Math.exp(-tg), Math.exp(-tb))
}

export const SUN_KLX = SUN_ILLUMINANCE
export const MOON_KLX = MOON_ILLUMINANCE
