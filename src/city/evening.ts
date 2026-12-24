/** The moment the film opens on: blue hour, when the street lamps are on and the sky still holds colour. */
import { fromLocal, localParts } from '../core/time'
import { sunPosition } from '../geo/astronomy'
import { ORIGIN } from '../geo/projection'

/** The evening (or, with `rising`, the morning) instant on the local date of `ms` when the sun's centre stands at an altitude in degrees. */
export function sunCrossing(ms: number, altitude: number, rising = false): number {
  const d = localParts(ms)
  let a = fromLocal(d.year, d.month, d.day, rising ? 2 : 12)
  let b = fromLocal(d.year, d.month, d.day, rising ? 12 : 23)
  for (let i = 0; i < 32; i++) {
    const m = (a + b) / 2
    const above = sunPosition(m, ORIGIN.lat, ORIGIN.lon).altitude > altitude
    if (above === rising) b = m
    else a = m
  }
  return (a + b) / 2
}

/** Where every visit begins unless the link says otherwise. */
export const openingMoment = (ms: number): number => Math.round(sunCrossing(ms, -4.2) / 1000) * 1000
