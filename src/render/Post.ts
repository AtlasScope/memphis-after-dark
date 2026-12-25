import { HalfFloatType, LinearFilter, NoBlending, RGBAFormat, Vector2, Vector3, Vector4, WebGLRenderer, WebGLRenderTarget } from 'three'
import type { Texture } from 'three'
import { FullscreenPass } from './fullscreen'
import { BLACK, globals } from './globals'
import down from './shaders/bloomdown.frag.glsl?raw'
import up from './shaders/bloomup.frag.glsl?raw'
import composite from './shaders/composite.frag.glsl?raw'
import compositeVert from './shaders/composite.vert.glsl?raw'

const RT = { type: HalfFloatType, format: RGBAFormat, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false } as const

export class Post {
  private downs: WebGLRenderTarget[] = []
  private ups: WebGLRenderTarget[] = []
  private downPass = new FullscreenPass(down, { tSrc: { value: BLACK }, uTexel: { value: new Vector2() }, uFirst: { value: 0 } })
  private upPass = new FullscreenPass(up, {
    tSrc: { value: BLACK },
    tBase: { value: BLACK },
    uTexel: { value: new Vector2() },
    uSpread: { value: 0.62 },
  })
  readonly look = {
    uBloom: { value: 0.055 },
    uGrain: { value: 0.012 },
    uVignette: { value: 0.28 },
    uSeed: { value: 0 },
    uWhite: { value: new Vector3(1, 1, 1) },
    uLook: { value: new Vector4(1.12, 1.16, 0, 0) },
    uTexel: { value: new Vector2() },
    uSharpen: { value: 0 },
    uFade: { value: 1 },
    uShade: { value: new Vector3(1, 1, 1) },
    uIris: { value: 1 },
    uGaze: { value: new Vector4() },
    uLift: { value: 0 },
  }
  private final = new FullscreenPass(
    composite,
    { tScene: { value: BLACK }, tBloom: { value: BLACK }, tAround: { value: BLACK }, ...this.look, ...globals('uCam', 'tCityGlow', 'uGlowRect') },
    {},
    NoBlending,
    compositeVert,
  )

  constructor(private levels: number) {}

  setSize(w: number, h: number): void {
    for (const t of [...this.downs, ...this.ups]) t.dispose()
    this.downs = []
    this.ups = []
    let dw = w
    let dh = h
    for (let i = 0; i < this.levels; i++) {
      dw = Math.max(2, Math.round(dw / 2))
      dh = Math.max(2, Math.round(dh / 2))
      this.downs.push(new WebGLRenderTarget(dw, dh, RT))
      if (i < this.levels - 1) this.ups.push(new WebGLRenderTarget(dw, dh, RT))
    }
    this.look.uTexel.value.set(1 / w, 1 / h)
  }

  render(renderer: WebGLRenderer, scene: Texture, target: WebGLRenderTarget | null): void {
    const d = this.downPass.material.uniforms
    let src = scene
    let sw = 1 / this.look.uTexel.value.x
    let sh = 1 / this.look.uTexel.value.y
    this.downs.forEach((t, i) => {
      d['tSrc']!.value = src
      d['uTexel']!.value.set(1 / sw, 1 / sh)
      d['uFirst']!.value = i === 0 ? 1 : 0
      this.downPass.render(renderer, t)
      src = t.texture
      sw = t.width
      sh = t.height
    })
    const u = this.upPass.material.uniforms
    for (let i = this.levels - 2; i >= 0; i--) {
      u['tSrc']!.value = src
      u['tBase']!.value = this.downs[i]!.texture
      u['uTexel']!.value.set(1 / sw, 1 / sh)
      this.upPass.render(renderer, this.ups[i]!)
      src = this.ups[i]!.texture
      sw = this.ups[i]!.width
      sh = this.ups[i]!.height
    }
    const f = this.final.material.uniforms
    f['tScene']!.value = scene
    f['tBloom']!.value = src
    f['tAround']!.value = (this.ups[Math.min(3, this.ups.length - 1)] ?? this.downs.at(-1))?.texture ?? BLACK
    this.final.render(renderer, target)
  }
}
