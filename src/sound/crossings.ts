/** Which street a train comes to next, and which bell rings beside the listener. The streets are those of the city's own railway. */
import { CROSSINGS, closing, type Crossing } from '../city/rail'
import type { Followable } from '../world/World'

/** Where engineers blow: everywhere but in the quiet zone of Midtown. */
const LOUD = CROSSINGS.filter((c) => !c.quiet)
/** Lamps and gates come with a bell on the mast. */
const BELLS = CROSSINGS.filter((c) => c.lamps || c.gates)

/** How far beside its street a train may seem to pass, metres: straight lines between two seconds cut the curves short. */
const MISS = 30

/** The next street that the front of a train will cross, and in how many seconds, if it gets there within `within` seconds. */
export function nextCrossing(train: Followable, ms: number, within: number): { crossing: Crossing; seconds: number } | null {
  const here = train.pose(ms)
  if (!here || here.speed < 1) return null
  const [x, z] = [here.x, here.z]
  const reach = here.speed * within * 1.2 + 60
  const around = LOUD.filter((c) => Math.hypot(x - c.east, z + c.north) < reach)
  if (!around.length) return null
  const best = around.map(() => MISS)
  const when = around.map(() => -1)
  let last = 0
  for (let t = 0; t <= within; t++) {
    const p = train.pose(ms + t * 1000)
    if (!p) break
    last = t
    around.forEach((c, i) => {
      const d = Math.hypot(p.x - c.east, p.z + c.north)
      if (d >= best[i]!) return
      best[i] = d
      when[i] = t
    })
  }
  let found: { crossing: Crossing; seconds: number } | null = null
  // A street at either end of the search is behind the engine already, or still too far ahead to say when.
  around.forEach((crossing, i) => {
    const seconds = when[i]!
    if (seconds > 0 && seconds < last && (!found || seconds < found.seconds)) found = { crossing, seconds }
  })
  return found
}

/** The nearest street within earshot whose bell rings at a moment: from the first flash of its lamps until the last car is over. */
export function ringing(east: number, north: number, ms: number, earshot: number): Crossing | null {
  const far = (c: Crossing): number => Math.hypot(c.east - east, c.north - north)
  return (
    BELLS.filter((c) => far(c) < earshot)
      .sort((a, b) => far(a) - far(b))
      .find((c) => closing(c.id, ms)) ?? null
  )
}
