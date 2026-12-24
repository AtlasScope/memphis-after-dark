/** Ground materials finer than any aerial photo, drawn by the graphics card at start-up: nothing to download. */
import { HalfFloatType, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, RGBAFormat, RGFormat, UnsignedByteType, WebGLArrayRenderTarget, WebGLRenderer, WebGLRenderTarget } from 'three'
import { FullscreenPass } from './fullscreen'
import { G } from './globals'
import reliefFrag from './shaders/detail.frag.glsl?raw'
import packFrag from './shaders/detailpack.frag.glsl?raw'

/** Width of one tile of each material in metres; the same numbers stand in mad_detail.glsl. */
export const DETAIL_METRES = [2.2, 3, 2.4, 3.2, 3, 3.2, 5, 3, 2.4, 3, 1.6, 1.2]

export function buildDetail(renderer: WebGLRenderer, size: number): void {
  const wrap = { wrapS: RepeatWrapping, wrapT: RepeatWrapping, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, generateMipmaps: true, depthBuffer: false }
  const relief = new WebGLRenderTarget(size, size, { ...wrap, format: RGFormat, type: HalfFloatType })
  const out = new WebGLArrayRenderTarget(size, size, DETAIL_METRES.length, { ...wrap, format: RGBAFormat, type: UnsignedByteType, generateMipmaps: false })
  const draw = new FullscreenPass(reliefFrag, { uLayer: { value: 0 } })
  const pack = new FullscreenPass(packFrag, { tRelief: { value: relief.texture }, uMetres: { value: 1 } })
  const before = renderer.getRenderTarget()
  DETAIL_METRES.forEach((metres, i) => {
    draw.material.uniforms['uLayer']!.value = i
    draw.render(renderer, relief)
    pack.material.uniforms['uMetres']!.value = metres
    // Mip levels are only worth making once every layer is in place.
    out.texture.generateMipmaps = i === DETAIL_METRES.length - 1
    pack.render(renderer, out, i)
  })
  renderer.setRenderTarget(before)
  draw.material.dispose()
  pack.material.dispose()
  relief.dispose()
  out.texture.anisotropy = 8
  G.tDetail.value = out.texture
}
