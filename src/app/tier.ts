/** A quick guess at what this device can draw. The governor corrects it while the picture runs. */
import type { Tier } from '../render/quality'

export interface DeviceHints {
  /** False when the browser or the graphics driver has no WebGL 2. */
  webgl2: boolean
  /** Name of the graphics hardware as the browser reports it; may be empty. */
  renderer: string
  cores: number
  /** Gigabytes, capped at 8 by browsers; 0 when unknown. */
  memory: number
  touch: boolean
  /** Shorter side of the screen in CSS pixels. */
  shortSide: number
}

export const TIERS: readonly Tier[] = ['low', 'medium', 'high', 'ultra']
export const isTier = (s: string | null | undefined): s is Tier => TIERS.includes(s as Tier)

const SOFTWARE = /swiftshader|llvmpipe|softpipe|basic render|software/iu
const STRONG = /\brtx\b|\brx [5-9]\d{3}|radeon pro|apple m\d|\bgtx 1[06]\d0|quadro|arc a\d/iu
const WEAK_DESKTOP = /\bhd graphics\b|uhd graphics 6[0-2]\d|intel.*(gma|hd) |mali-[t4]|adreno \(tm\) [2-5]\d\d|powervr|videocore/iu
/** Graphics built into the processor draw the city well, but not at the setting meant for a card of its own. */
const SHARED = /intel|radeon(\(tm\))?( \d{3}m)? graphics|vega \d+|adreno|mali/iu
/** The words with which every iPhone, iPad and Safari answers. */
const APPLE = /^apple gpu$/iu
const WEAK_PHONE = /mali-(t|g5[0-2]|4)|adreno \(tm\) ([2-5]\d\d|6[01]\d)\b|powervr (sgx|ge|gx6)/iu

export function guessTier(d: DeviceHints): Tier {
  if (SOFTWARE.test(d.renderer)) return 'low'
  const phone = d.touch && d.shortSide < 600
  // WebKit says four cores for anything below eight, so the number tells nothing about an iPhone.
  if (phone && APPLE.test(d.renderer)) return 'medium'
  if (phone) return WEAK_PHONE.test(d.renderer) || (d.memory > 0 && d.memory <= 3) || d.cores <= 4 ? 'low' : 'medium'
  // Firefox names one old chip for everything a maker has built since: "Intel(R) HD Graphics 400, or similar".
  const vague = / or similar$/iu.test(d.renderer)
  if (d.cores <= 2 || (WEAK_DESKTOP.test(d.renderer) && !(vague && d.cores >= 8))) return 'low'
  if (STRONG.test(d.renderer)) return 'high'
  if (SHARED.test(d.renderer)) return 'medium'
  if (d.touch) return d.cores >= 8 ? 'high' : 'medium'
  return d.cores >= 8 && (d.memory === 0 || d.memory >= 8) ? 'high' : 'medium'
}

/** Opens a throwaway context to see whether WebGL 2 works and what draws it. */
export function readHints(): DeviceHints {
  const nav = navigator as Navigator & { deviceMemory?: number }
  const hints: DeviceHints = {
    webgl2: false,
    renderer: '',
    cores: nav.hardwareConcurrency || 4,
    memory: nav.deviceMemory ?? 0,
    touch: matchMedia('(pointer: coarse)').matches,
    shortSide: Math.min(screen.width, screen.height),
  }
  try {
    const gl = document.createElement('canvas').getContext('webgl2', { depth: false, antialias: false })
    if (!gl) return hints
    hints.webgl2 = true
    const info = gl.getExtension('WEBGL_debug_renderer_info')
    hints.renderer = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER) ?? '')
    gl.getExtension('WEBGL_lose_context')?.loseContext()
  } catch {
    hints.webgl2 = false
  }
  return hints
}
