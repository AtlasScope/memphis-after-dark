/**
 * Everything that makes up the city, in the order it is added to the world. A new system is one more line here.
 * Provided order matters only for what reads another system through `world.get`.
 */
import { Buildings } from '../world/Buildings'
import { Ground } from '../world/ground'
import { Landmarks } from '../world/Landmarks'
import { River } from '../world/River'
import { Roads } from '../world/Roads'
import { StreetLights } from '../world/StreetLights'
import { Weather } from '../world/Weather'
import type { System } from '../world/World'

export const SYSTEMS: readonly (() => System)[] = [
  () => new Ground(),
  () => new River(),
  () => new Roads(),
  () => new Buildings(),
  () => new Landmarks(),
  () => new StreetLights(),
  () => new Weather(),
]

/** Builds the systems, all of them or only those named (as `?only=river,ground` asks for while working on one). */
export function buildSystems(only: readonly string[] | undefined): System[] {
  const all = SYSTEMS.map((f) => f())
  return only ? all.filter((s) => only.includes(s.name)) : all
}
