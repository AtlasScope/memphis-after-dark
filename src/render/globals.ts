/**
 * Uniforms shared by every material. Each entry is one object that all materials
 * hold by reference, so a value set here reaches every shader at once.
 */
import { DataTexture, FloatType, HalfFloatType, LinearFilter, Matrix4, RGBAFormat, RepeatWrapping, Texture, Vector2, Vector3, Vector4 } from 'three'
import type { ChannelId } from '../city/types'

export interface U<T> {
  value: T
}
const u = <T>(value: T): U<T> => ({ value })

function pixel(r: number, g: number, b: number, a = 1): DataTexture {
  const t = new DataTexture(new Float32Array([r, g, b, a]), 1, 1, RGBAFormat, FloatType)
  t.needsUpdate = true
  return t
}
export const BLACK = pixel(0, 0, 0, 1)
export const WHITE = pixel(1, 1, 1, 1)
export const FLAT_NORMAL = pixel(0.5, 0.5, 0, 0)

export const G = {
  uTime: u(0),
  uCam: u(new Vector3(0, 60, 0)),
  uBendCenter: u(new Vector3()), // true camera position, also during the reflection pass
  uExposure: u(1),
  uWaterLevel: u(3),
  uFall: u(0), // height of the river surface near the camera above its height at the gauge
  tShore: u<Texture | null>(null),
  uShore: u(new Vector4(0, 0, 1, 0)),

  // Atmosphere
  uAtmo: u(new Vector4(0.02, 1.1, 0.8, 0.14)),
  uSunDir: u(new Vector3(0, 1, 0)),
  uMoonDir: u(new Vector3(0, -1, 0)),
  uSunE: u(new Vector3(128, 128, 128)),
  uMoonE: u(new Vector3()),
  tSkyView: u<Texture>(BLACK),
  tEnv: u<Texture>(BLACK),
  tIrradiance: u<Texture>(BLACK),
  uEnvScale: u(1),
  uHaze: u(new Vector4(3.4e-5, 1100, 0, 30)),
  uFog: u(new Vector4(3, 1, 1, 0)),
  /** Sunlight that falls on ground fog from above, as the fog sends it on in every direction, kcd/m2. */
  uFogSun: u(new Vector3(0, 0, 0)),
  tCityGlow: u<Texture>(BLACK),
  uGlowRect: u(new Vector4(-20000, -20000, 1 / 40000, 1 / 40000)),

  // The grid: which districts are dark
  tFeeder: u<Texture>(WHITE),
  uFeederRect: u(new Vector4(-20480, -20480, 1 / 40960, 1 / 40960)),
  uOutage: u(0),

  // The x-ray lens on one channel: linear colour, amount
  uLens: u(new Vector4(0, 0, 0, 0)),

  // Direct light: the sun by day, the moon by night
  uKeyDir: u(new Vector3(0, 1, 0)),
  uKeyColor: u(new Vector3(1, 1, 1)), // illuminance at the ground, klx
  uCloudShadow: u(1),

  // Artificial light
  tLight: u<Texture>(BLACK), // R street lighting, G warm frontage light, B sky visibility
  tLightFar: u<Texture>(BLACK),
  uLightRect: u(new Vector4(0, 0, 0, 0)),
  uLightFarRect: u(new Vector4(0, 0, 0, 0)),
  uLampColor: u(new Vector3(1, 0.88, 0.72)),
  uLampLevel: u(0), // klx per unit of the light map
  uLampOn: u(0), // 0..1 share of street lamps burning
  uWarmLevel: u(0),
  uWindowLevel: u(0),
  uBeamAt: u([new Vector4(), new Vector4()]), // the two nearest searchlights: place, thousands of candela
  uBeamTo: u([new Vector4(), new Vector4()]), // their direction, and the cosine of the half angle
  uBurstAt: u([new Vector4(), new Vector4()]), // fireworks: middle of the light, thousands of candela
  uBurstColor: u([new Vector4(), new Vector4()]), // their colour, and how wide the ball of stars is
  uHour: u(20),
  uNight: u(1),

  // Season and weather on surfaces
  uSeason: u(new Vector4(0, 0, 0, 0)), // dormant grass, bare trees, autumn colour, fresh green
  uWet: u(0),
  uSnow: u(0),
  uWind: u(new Vector2(2, 1)),

  // Aerial imagery
  tOrtho: u<Texture>(BLACK),
  tOrthoIndex: u<Texture>(BLACK),

  // Ground materials for close views
  tDetail: u<Texture | null>(null),
  tGround: u<Texture>(BLACK),
  uGroundRect: u(new Vector4(0, 0, 0, 0)),

  // Shadows
  tShadow0: u<Texture | null>(null),
  tShadow1: u<Texture | null>(null),
  tShadow2: u<Texture | null>(null),
  uShadowMat: u([new Matrix4(), new Matrix4(), new Matrix4()]),
  uShadowTexel: u(new Vector4(0, 0, 0, 0)),
  uShadowOn: u(0),

  // The street in the rain: whatever stands above it, drawn upside down
  tReflect: u<Texture>(BLACK),
  uReflectMat: u(new Matrix4()),
  uStreet: u(new Vector4(0, 0, 0.002, 6)), // strength 0..1, height of the mirror, angle of one of its pixels, its mip levels

  /** Lightning: direction towards the flash and the light it throws on the city, klx. */
  uStroke: u(new Vector4(0, 1, 0, 0)),

  // Pass control
  uClipY: u(-1e6), // the reflection pass discards everything below this height
  uPixel: u(0.001), // radians per pixel, for distance-aware filtering
}

/** 1 while a channel is shown alone. Spread `belongs('river')` into the uniforms of anything that is part of it. */
export const LENS: Record<ChannelId, U<number>> = { river: u(0), rail: u(0), road: u(0), runway: u(0), power: u(0), rhythm: u(0) }
export const belongs = (channel?: ChannelId): Record<string, U<unknown>> => (channel ? { uBelong: LENS[channel] } : {})

export type GlobalName = keyof typeof G

/** Picks shared uniforms by name for a ShaderMaterial. */
export function globals(...names: GlobalName[]): Record<string, U<unknown>> {
  const out: Record<string, U<unknown>> = {}
  for (const n of names) out[n] = G[n] as U<unknown>
  return out
}

export const COMMON: GlobalName[] = ['uTime', 'uCam', 'uExposure', 'uWaterLevel']
export const SKY: GlobalName[] = [
  ...COMMON,
  'tSkyView',
  'tEnv',
  'tIrradiance',
  'uEnvScale',
  'uHaze',
  'uFog',
  'uFogSun',
  'tCityGlow',
  'uGlowRect',
  'tFeeder',
  'uFeederRect',
  'uOutage',
  'uLens',
]
/** Everything `mad_surface` needs. */
export const SURFACE: GlobalName[] = [
  ...SKY,
  'uKeyDir',
  'uKeyColor',
  'uCloudShadow',
  'tLight',
  'tLightFar',
  'uLightRect',
  'uLightFarRect',
  'uBeamAt',
  'uBeamTo',
  'uBurstAt',
  'uBurstColor',
  'uLampColor',
  'uLampLevel',
  'uWarmLevel',
  'uWindowLevel',
  'uHour',
  'uNight',
  'uWet',
  'uSnow',
  'tShadow0',
  'tShadow1',
  'tShadow2',
  'uShadowMat',
  'uShadowTexel',
  'uShadowOn',
  'uStroke',
  'tReflect',
  'uReflectMat',
  'uStreet',
  'uClipY',
  'uPixel',
]

export const ORTHO: GlobalName[] = ['tOrtho', 'tOrthoIndex']

/** Options for a small HDR lookup table render target. */
export const LUT = {
  type: HalfFloatType,
  format: RGBAFormat,
  minFilter: LinearFilter,
  magFilter: LinearFilter,
  depthBuffer: false,
  generateMipmaps: false,
} as const
export const WRAP_X = { wrapS: RepeatWrapping } as const
