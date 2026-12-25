/** Rendering budgets. `auto` picks one of these and then adapts resolution to the measured frame time. */
export type Tier = 'low' | 'medium' | 'high' | 'ultra'

export interface Quality {
  tier: Tier
  pixelRatio: number
  samples: number
  reflection: number // fraction of the drawing buffer height
  shadowSize: number
  highShadows: boolean
  waterTaps: number
  bloomLevels: number
  sky: { domeWidth: number; domeHeight: number; steps: number; tilesPerFrame: number; noiseSize: number; airSize: number }
  /** Multiplier for draw distances and instance counts. */
  detail: number
  textureScale: number
}

export const QUALITY: Record<Tier, Quality> = {
  low: {
    tier: 'low',
    pixelRatio: 1,
    samples: 2,
    reflection: 0.3,
    shadowSize: 1024,
    highShadows: false,
    waterTaps: 3,
    bloomLevels: 5,
    sky: { domeWidth: 1024, domeHeight: 256, steps: 22, tilesPerFrame: 1, noiseSize: 48, airSize: 512 },
    detail: 0.45,
    textureScale: 0.5,
  },
  medium: {
    tier: 'medium',
    pixelRatio: 1.5,
    samples: 4,
    reflection: 0.4,
    shadowSize: 1536,
    highShadows: false,
    waterTaps: 5,
    bloomLevels: 6,
    sky: { domeWidth: 1536, domeHeight: 384, steps: 30, tilesPerFrame: 1, noiseSize: 64, airSize: 768 },
    detail: 0.7,
    textureScale: 1,
  },
  high: {
    tier: 'high',
    pixelRatio: 2,
    samples: 4,
    reflection: 0.55,
    shadowSize: 2048,
    highShadows: true,
    waterTaps: 7,
    bloomLevels: 6,
    sky: { domeWidth: 2048, domeHeight: 512, steps: 40, tilesPerFrame: 2, noiseSize: 64, airSize: 1024 },
    detail: 1,
    textureScale: 1,
  },
  ultra: {
    tier: 'ultra',
    pixelRatio: 2,
    samples: 4,
    reflection: 0.75,
    shadowSize: 3072,
    highShadows: true,
    waterTaps: 9,
    bloomLevels: 7,
    sky: { domeWidth: 3072, domeHeight: 768, steps: 52, tilesPerFrame: 2, noiseSize: 96, airSize: 1536 },
    detail: 1.5,
    textureScale: 1,
  },
}
