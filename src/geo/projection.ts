/**
 * Local map projection: a transverse Mercator centred on the Memphis riverfront.
 * World axes: +X east, +Y up, -Z north, all in metres. World Y = 0 is the zero of
 * the Memphis river gauge, so the water surface height is simply the river stage.
 */
export const ORIGIN = { lat: 35.145, lon: -90.06 } as const

const A = 6378137
const F = 1 / 298.257222101
const E2 = F * (2 - F)
const EP2 = E2 / (1 - E2)
const DEG = Math.PI / 180

function meridianArc(phi: number): number {
  const e4 = E2 * E2
  const e6 = e4 * E2
  return (
    A *
    ((1 - E2 / 4 - (3 * e4) / 64 - (5 * e6) / 256) * phi -
      ((3 * E2) / 8 + (3 * e4) / 32 + (45 * e6) / 1024) * Math.sin(2 * phi) +
      ((15 * e4) / 256 + (45 * e6) / 1024) * Math.sin(4 * phi) -
      ((35 * e6) / 3072) * Math.sin(6 * phi))
  )
}

const M0 = meridianArc(ORIGIN.lat * DEG)

/** Geographic coordinates to local metres (east, north). */
export function toLocal(lon: number, lat: number): { e: number; n: number } {
  const phi = lat * DEG
  const dl = (lon - ORIGIN.lon) * DEG
  const s = Math.sin(phi)
  const c = Math.cos(phi)
  const t = Math.tan(phi)
  const nu = A / Math.sqrt(1 - E2 * s * s)
  const T = t * t
  const C = EP2 * c * c
  const a = dl * c
  const e = nu * (a + ((1 - T + C) * a ** 3) / 6 + ((5 - 18 * T + T * T + 72 * C - 58 * EP2) * a ** 5) / 120)
  const n = meridianArc(phi) - M0 + nu * t * ((a * a) / 2 + ((5 - T + 9 * C + 4 * C * C) * a ** 4) / 24 + ((61 - 58 * T + T * T + 600 * C - 330 * EP2) * a ** 6) / 720)
  return { e, n }
}

/** Local metres (east, north) back to geographic coordinates. */
export function toGeographic(e: number, n: number): { lon: number; lat: number } {
  const M = M0 + n
  const mu = M / (A * (1 - E2 / 4 - (3 * E2 * E2) / 64 - (5 * E2 ** 3) / 256))
  const e1 = (1 - Math.sqrt(1 - E2)) / (1 + Math.sqrt(1 - E2))
  const p1 =
    mu + ((3 * e1) / 2 - (27 * e1 ** 3) / 32) * Math.sin(2 * mu) + ((21 * e1 * e1) / 16 - (55 * e1 ** 4) / 32) * Math.sin(4 * mu) + ((151 * e1 ** 3) / 96) * Math.sin(6 * mu)
  const s = Math.sin(p1)
  const c = Math.cos(p1)
  const t = Math.tan(p1)
  const C1 = EP2 * c * c
  const T1 = t * t
  const N1 = A / Math.sqrt(1 - E2 * s * s)
  const R1 = (A * (1 - E2)) / (1 - E2 * s * s) ** 1.5
  const D = e / N1
  const lat =
    p1 -
    ((N1 * t) / R1) *
      ((D * D) / 2 - ((5 + 3 * T1 + 10 * C1 - 4 * C1 * C1 - 9 * EP2) * D ** 4) / 24 + ((61 + 90 * T1 + 298 * C1 + 45 * T1 * T1 - 252 * EP2 - 3 * C1 * C1) * D ** 6) / 720)
  const lon = (D - ((1 + 2 * T1 + C1) * D ** 3) / 6 + ((5 - 2 * C1 + 28 * T1 - 3 * C1 * C1 + 8 * EP2 + 24 * T1 * T1) * D ** 5) / 120) / c
  return { lon: ORIGIN.lon + lon / DEG, lat: lat / DEG }
}
