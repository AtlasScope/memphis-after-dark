import { ClampToEdgeWrapping, LinearFilter, RedFormat, Texture, UnsignedByteType, WebGLArrayRenderTarget, WebGLRenderer } from 'three'
import { FullscreenPass } from './fullscreen'

const COPY = `uniform sampler2D tFrom;
in vec2 vUv;
out vec4 outColor;
void main() { outColor = vec4(textureLod(tFrom, vUv, 0.0).r, 0.0, 0.0, 1.0); }`

/** Stacks grey pictures of the same size into one array texture, one byte a pixel, and lets go of the originals. */
export function stack(renderer: WebGLRenderer, from: Texture[], size: number): Texture {
  const target = new WebGLArrayRenderTarget(size, size, from.length, {
    format: RedFormat,
    type: UnsignedByteType,
    minFilter: LinearFilter,
    magFilter: LinearFilter,
    wrapS: ClampToEdgeWrapping,
    wrapT: ClampToEdgeWrapping,
    depthBuffer: false,
  })
  const pass = new FullscreenPass(COPY, { tFrom: { value: null } })
  const before = renderer.getRenderTarget()
  from.forEach((t, i) => {
    pass.material.uniforms['tFrom']!.value = t
    pass.render(renderer, target, i)
    t.dispose()
  })
  renderer.setRenderTarget(before)
  pass.material.dispose()
  return target.texture
}
