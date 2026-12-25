import { type Camera, Vector3 } from 'three'
import { horizontalToVector, moonPosition, sunPosition, type Horizontal, type MoonState } from '../geo/astronomy'
import { ORIGIN } from '../geo/projection'
import { localHour } from '../core/time'
import { clamp, curve, lerp, smoothstep } from '../core/math'
import { MOON_KLX, SUN_KLX, transmittanceToGround } from './Atmosphere'
import { G } from './globals'
import type { Post } from './Post'

/**
 * log10 of the mean luminance (kcd/m2) of a wide picture of sky, river and land against sun altitude in degrees, measured in
 * this renderer without city lights. Metering the ground alone would burn out every sunset: the sky stays bright much longer.
 */
const SCENE: [number, number][] = [
  [-18, -5.9],
  [-14, -5.37],
  [-10.2, -4.7],
  [-7.5, -3.48],
  [-5.7, -2.95],
  [-3.7, -1.86],
  [-1.7, -1.08],
  [0.3, -0.45],
  [2.3, -0.2],
  [5, 0.03],
  [9, 0.265],
  [15, 0.415],
  [25, 0.5],
  [42, 0.56],
  [90, 0.6],
]

/** How bright a careful photographer would place that mean: full by day, held back in the blue hour, open again for the lamps. */
const KEY: [number, number][] = [
  [-12, 0.245],
  [-9, 0.19],
  [-7, 0.152],
  [-5.5, 0.145],
  [-3.7, 0.16],
  [-1.7, 0.205],
  [0.3, 0.24],
  [2, 0.25],
  [5, 0.265],
  [10, 0.29],
  [30, 0.31],
]

export interface LightInputs {
  /** 0..1 share of the direct beam that clouds let through. */
  sunThroughClouds: number
  /** 0..1 how much of the city still has power. */
  power: number
  /** User exposure trim in stops. */
  exposureTrim: number
}

export interface LightState {
  sun: Horizontal
  moon: MoonState
  /** 0 full day .. 1 full night, crossing at civil twilight. */
  night: number
  /** Street lights: 0 off .. 1 on. */
  lamps: number
}

/**
 * Light thrown into the air above downtown on a clear, slightly humid night, kcd/m2. It makes the sky ten degrees above the
 * horizon about 0.05 cd/m2 bright, as over cities of this size.
 */
const GLOW = 1.4e-4

/** Stops by which the aperture closes further, at a place lit much brighter than a street. Each is set by the system that owns the place. */
export const dazzle = { stops: 0, street: 0 }

/** The same for streets at night: above zero in bright ones, below where there are few lamps. Set by StreetLights. */
export const pupil = { stops: 0 }

/** Stops by which it opens under a closed roof of leaves by day. Set by Trees. */
export const roof = { stops: 0 }

/** Stops by which it opens when all the ground in view lies in the shade of a cloud. Set by Stage; the last pass finds out how much of it does. */
export const shade = { stops: 0 }

/** How far the aperture closes when the camera looks towards a low sun, or stands in the floodlight of a ramp. */
export function iris(camera: Camera): number {
  const open = Math.pow(2, roof.stops - Math.max(dazzle.stops, dazzle.street, pupil.stops) - Math.min(pupil.stops, 0))
  const sun = G.uSunDir.value
  const height = (Math.asin(clamp(sun.y, -1, 1)) * 180) / Math.PI
  const low = smoothstep(-3, 2, height) * (1 - smoothstep(20, 40, height))
  if (low <= 0) return open
  const towards = smoothstep(0.3, 0.98, camera.getWorldDirection(tmp).dot(sun))
  return open * Math.pow(2, -0.9 * low * towards * G.uCloudShadow.value)
}

const tmp = new Vector3()

/** Sets every light in the scene for a moment in time. Nothing here depends on history, so any moment can be revisited. */
export function updateLighting(ms: number, inputs: LightInputs, post: Post): LightState {
  const sun = sunPosition(ms, ORIGIN.lat, ORIGIN.lon)
  const moon = moonPosition(ms, ORIGIN.lat, ORIGIN.lon)
  const refraction = (h: number) => h + (h > -1 ? 0.0167 / Math.tan(((h + 7.31 / (h + 4.4)) * Math.PI) / 180) : 0)
  const sunAlt = refraction(sun.altitude)
  G.uSunDir.value.set(...horizontalToVector({ altitude: sunAlt, azimuth: sun.azimuth }))
  G.uMoonDir.value.set(...horizontalToVector(moon))

  const night = 1 - smoothstep(-7.5, 1.5, sunAlt)
  // Photocells switch the lamps on around sunset; the ramp hides thousands of tiny individual delays.
  const lamps = 1 - smoothstep(-4.2, -0.6, sunAlt)
  G.uNight.value = night
  G.uHour.value = localHour(ms)
  // Districts without power are dark on the ground: the shaders look that up with powerAt().
  G.uLampLevel.value = 0.03 * lamps
  G.uLampOn.value = lamps
  G.uWarmLevel.value = 0.05 * lamps
  G.uWindowLevel.value = 1
  G.uFog.value.y = GLOW * lamps

  const key = G.uKeyColor.value
  if (sunAlt > -0.9) {
    const s = Math.sin((Math.max(sunAlt, 0.02) * Math.PI) / 180)
    transmittanceToGround(s, tmp)
    key.copy(tmp).multiplyScalar(SUN_KLX * smoothstep(-0.9, 0.5, sunAlt))
    G.uKeyDir.value.copy(G.uSunDir.value)
    if (G.uKeyDir.value.y < 0.012) G.uKeyDir.value.setY(0.012).normalize()
  } else if (moon.altitude > 1) {
    transmittanceToGround(Math.sin((moon.altitude * Math.PI) / 180), tmp)
    const strength = MOON_KLX * Math.pow(moon.illumination, 1.6) * smoothstep(1, 6, moon.altitude) * (1 - smoothstep(-8, -3, sunAlt))
    key.set(0.93, 0.97, 1.05).multiply(tmp).multiplyScalar(strength)
    G.uKeyDir.value.copy(G.uMoonDir.value)
  } else {
    key.set(0, 0, 0)
    G.uKeyDir.value.set(0, 1, 0)
  }
  G.uCloudShadow.value = inputs.sunThroughClouds
  // A thick fog returns about seven tenths of the light on its upper side, whitened on the way.
  const above = key.y * Math.max(G.uKeyDir.value.y, 0.02) * inputs.sunThroughClouds * 0.22
  G.uFogSun.value
    .copy(key)
    .multiplyScalar(above / Math.max(key.y, 1e-9))
    .lerp(tmp.set(above, above, above), 0.35)

  // Exposure follows the scene; lamps and windows take over as the sky goes dark. Without power the eye opens to the moonlight.
  // Thick cloud takes most of the daylight away, and a camera follows most of the way: a grey day is grey, not dusk. A storm stays dark.
  const grey = lerp(0.33, 0.19, smoothstep(0.02, 0.045, inputs.sunThroughClouds))
  const sky = Math.pow(10, curve(SCENE, sunAlt)) * lerp(lerp(grey, 0.35, night), 1, inputs.sunThroughClouds)
  const moonlight = moon.altitude > 0 ? (MOON_KLX * Math.pow(moon.illumination, 1.6) * Math.sin((moon.altitude * Math.PI) / 180) * 0.2) / Math.PI : 0
  const city = lerp(0.00006, 0.00065, inputs.power * lamps)
  // Holding back suits a grey day. By night the same clouds hang bright over the lamps.
  G.uExposure.value = (curve(KEY, sunAlt) / (sky + moonlight + city)) * Math.pow(2, inputs.exposureTrim * lerp(1, 0.1, night))

  const w = post.look.uWhite.value
  const n = clamp(night)
  const golden = Math.exp(-Math.pow((sunAlt - 2) / 5, 2))
  w.set(lerp(1, 0.9, n) + 0.03 * golden, lerp(1, 0.98, n), lerp(1, 1.13, n) - 0.03 * golden)
  // Film-like night: shadows lean blue, lamps stay warm. By day the picture is crisper.
  post.look.uShade.value.set(lerp(0.97, 0.72, n), lerp(1, 0.97, n), lerp(1.04, 1.5, n))
  const blue = Math.exp(-(((sunAlt + 5) / 2.6) ** 2))
  post.look.uLook.value.x = lerp(1.4, 1.14, n) + 0.12 * blue
  post.look.uLook.value.y = lerp(1.35, 1.2, n)
  post.look.uLook.value.w = smoothstep(3, 16, sunAlt)
  // Rain and fog wrap every lamp in light.
  post.look.uBloom.value = lerp(0.028, 0.085 + 0.06 * G.uWet.value, n)
  post.look.uVignette.value = lerp(0.14, 0.3, n)
  post.look.uLift.value = 0.5 * smoothstep(0, 10, sunAlt)
  return { sun: { altitude: sunAlt, azimuth: sun.azimuth }, moon, night, lamps }
}
