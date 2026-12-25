/**
 * Everything that makes up the city, in the order it is added to the world. A new system is one more line here.
 * Provided order matters only for what reads another system through `world.get`.
 */
import { Air } from '../world/Air'
import { Birds } from '../world/Birds'
import { Bridges } from '../world/Bridges'
import { Buildings } from '../world/Buildings'
import { Colossus } from '../world/Colossus'
import { Fireflies } from '../world/Fireflies'
import { Fireworks } from '../world/Fireworks'
import { Grid } from '../world/Grid'
import { Ground } from '../world/ground'
import { Heavens } from '../world/Heavens'
import { Industry } from '../world/Industry'
import { Landmarks } from '../world/Landmarks'
import { Mist } from '../world/Mist'
import { Neon } from '../world/Neon'
import { People } from '../world/People'
import { Plumes } from '../world/Plumes'
import { River } from '../world/River'
import { Riverside } from '../world/Riverside'
import { Roads } from '../world/Roads'
import { StreetLights } from '../world/StreetLights'
import { Traffic } from '../world/Traffic'
import { Trains } from '../world/Trains'
import { Trees } from '../world/Trees'
import { Trolleys } from '../world/Trolleys'
import { Vessels } from '../world/Vessels'
import { Weather } from '../world/Weather'
import type { System } from '../world/World'

export const SYSTEMS: readonly (() => System)[] = [
  () => new Ground(),
  () => new River(),
  () => new Vessels(),
  () => new Roads(),
  () => new Buildings(),
  () => new Bridges(),
  () => new Landmarks(),
  () => new Neon(),
  () => new Riverside(),
  () => new Colossus(),
  () => new Industry(),
  () => new StreetLights(),
  () => new Trees(),
  () => new Grid(),
  () => new Weather(),
  // After the weather, whose fog it adds to.
  () => new Mist(),
  // After the weather, whose wind carries the steam.
  () => new Plumes(),
  () => new Fireworks(),
  // After the boats, which some gulls follow.
  () => new Birds(),
  () => new Fireflies(),
  // After the boats, whose searchlights share their two beams with the engines.
  () => new Trains(),
  () => new Trolleys(),
  () => new Traffic(),
  () => new People(),
  // Before the aircraft: the list of what can be followed is short, and theirs is long.
  () => new Heavens(),
  () => new Air(),
]

/** Builds the systems, all of them or only those named (as `?only=river,ground` asks for while working on one). */
export function buildSystems(only: readonly string[] | undefined): System[] {
  const all = SYSTEMS.map((f) => f())
  return only ? all.filter((s) => only.includes(s.name)) : all
}
