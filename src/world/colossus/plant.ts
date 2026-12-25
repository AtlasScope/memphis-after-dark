/** The material of everything at the Colossus sites, in three variants: whole sites, single machines drawn many times, distant fleets. */
import { DoubleSide, GLSL3, ShaderMaterial, Vector4 } from 'three'
import type { Texture } from 'three'
import { belongs, globals, SURFACE, type U } from '../../render/globals'
import type { Context } from '../World'
import vert from '../../render/shaders/plant.vert.glsl?raw'
import frag from '../../render/shaders/plant.frag.glsl?raw'
import castVert from '../../render/shaders/plant.cast.vert.glsl?raw'

const CAST_FRAG = 'out vec4 o; void main() { o = vec4(1.0); }'

export interface PlantOptions {
  /** How much of each phase stands, 0 to 1, by the number in the upper byte of aPos.w. */
  stand?: U<Float32Array>
  instanced?: boolean
  /** Which machines of a merged fleet are drawn. */
  shown?: Texture
  /** 1 to 0 where detail dissolves with distance. */
  fade?: U<number>
}

export function plantMaterials(ctx: Context, quant: readonly [number, number, number, number], o: PlantOptions): { main: ShaderMaterial; cast: ShaderMaterial } {
  const defines: Record<string, number> = {}
  const place: Record<string, U<unknown>> = { uQuant: { value: new Vector4(...quant) }, uGround: { value: 0 } }
  if (o.instanced) defines['INSTANCED'] = 1
  if (o.stand) {
    defines['PHASES'] = o.stand.value.length
    place['uStand'] = o.stand
  }
  if (o.shown) {
    defines['FLEET'] = 1
    place['tShown'] = { value: o.shown }
  }
  const main: Record<string, number> = { ...defines }
  const cast: Record<string, number> = { ...defines }
  if (ctx.quality.highShadows) {
    main['HIGH_SHADOWS'] = 1
    cast['WIDE_FILTER'] = ctx.quality.shadowSize // texels across a shadow map
  }
  const uniforms: Record<string, U<unknown>> = { ...globals(...SURFACE, 'uBendCenter', 'uLampOn'), ...belongs('power'), ...place }
  if (o.fade) {
    main['FADED'] = 1
    uniforms['uFade'] = o.fade
  }
  return {
    main: new ShaderMaterial({ glslVersion: GLSL3, vertexShader: vert, fragmentShader: frag, defines: main, uniforms }),
    cast: new ShaderMaterial({ glslVersion: GLSL3, vertexShader: castVert, fragmentShader: CAST_FRAG, defines: cast, uniforms: place, side: DoubleSide }),
  }
}
