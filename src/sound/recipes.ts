/** Everything the engine can make ahead of time, by name. Runs in the worker, in tests, and on the main thread if it must. */
import { chopper, leaves, propeller, roar, thunder, whine, wind } from './synth/air'
import { mortar, shell, stars, type Stars } from './synth/bangs'
import { bass } from './synth/bass'
import type { Clip } from './synth/core'
import { bird, cicadas, combs, crickets, katydids, pebbles, peepers, toads, treefrogs, type Bird } from './synth/creatures'
import { airBrake, bikes, compressor, engine, motorcycle, streetcar, type EngineName } from './synth/engines'
import { guitar, type GuitarNote, type GuitarTone } from './synth/guitar'
import { clack, crossingBell, crossingCall, fogSignal, gong, hoof, rolling, squeal, steel } from './synth/iron'
import { brushSwirl, brushTap, hat, hatFoot, kick, rim, shaker } from './synth/kit'
import { arc, flare, pour, refinery } from './synth/port'
import { room, type Room } from './synth/rooms'
import { bell, siren } from './synth/signals'
import { step, type Shoe } from './synth/steps'
import { cheer, crowd, halt, highway, hum, joint, mains, skates, spray, tyres } from './synth/town'
import { vibes } from './synth/vibes'
import { fountain, laps, paddle, rain, rainOnWater, screws, wash } from './synth/water'
import { cranes, honkers, snowGeese } from './synth/wings'
import { fans, turbines } from './synth/works'

/** What each recipe needs to know. Plain data, so that it can be posted to a worker and used as a key. */
export interface Orders {
  bass: { midi: number; force: number }
  kick: { seed: number }
  tap: { seed: number }
  swirl: { seed: number }
  rim: { seed: number }
  hat: { seed: number; open: number }
  foot: { seed: number }
  shaker: { seed: number; accent: boolean }
  vibes: { midi: number; force: number }
  guitar: { notes: readonly GuitarNote[]; seconds: number; seed: number; tone: GuitarTone }
  room: { name: Room; shorter: number }
  /** An endless sound, by name. */
  loop: { name: LoopName }
  engine: { name: EngineName }
  thunder: { seed: number; km: number }
  bird: { name: Bird; seed: number }
  clack: { seed: number }
  joint: { seed: number }
  gong: { seed: number }
  hoof: { seed: number }
  brake: { seed: number }
  halt: { seed: number }
  step: { seed: number; shoe: Shoe }
  bell: { seed: number }
  horn: { seed: number; brisk: boolean }
  fog: { seed: number }
  mortar: { seed: number }
  shell: { seed: number; salute: boolean }
  stars: { seed: number; name: Stars }
}
export type Dish = keyof Orders

/** The loops, each with the highest rate it needs: what a low rumble does not contain need not be stored. */
const LOOPS = {
  wash: [wash, 24000],
  laps: [laps, 24000],
  rain: [rain, 32000],
  rainOnWater: [rainOnWater, 32000],
  fountain: [fountain, 24000],
  screws: [screws, 24000],
  paddle: [paddle, 24000],
  wind: [wind, 12000],
  leaves: [leaves, 32000],
  roar: [roar, 24000],
  whine: [whine, 24000],
  chopper: [chopper, 24000],
  piston: [(rate: number) => propeller(rate, false), 16000],
  turboprop: [(rate: number) => propeller(rate, true), 16000],
  streetcar: [streetcar, 16000],
  compressor: [compressor, 12000],
  motorcycle: [motorcycle, 16000],
  bikes: [bikes, 16000],
  rolling: [rolling, 24000],
  steel: [steel, 16000],
  squeal: [squeal, 16000],
  crossing: [crossingBell, 16000],
  hum: [hum, 12000],
  mains: [mains, 12000],
  highway: [highway, 24000],
  tyres: [tyres, 24000],
  spray: [spray, 32000],
  turbines: [turbines, 16000],
  fans: [fans, 16000],
  refinery: [refinery, 16000],
  flare: [flare, 16000],
  arc: [arc, 12000],
  pour: [pour, 24000],
  crowd: [crowd, 16000],
  cheer: [cheer, 16000],
  skates: [skates, 24000],
  siren: [siren, 16000],
  crickets: [crickets, 24000],
  katydids: [katydids, 24000],
  treefrogs: [treefrogs, 16000],
  peepers: [peepers, 16000],
  combs: [combs, 16000],
  toads: [toads, 16000],
  pebbles: [pebbles, 16000],
  cicadas: [cicadas, 24000],
  snowGeese: [snowGeese, 12000],
  honkers: [honkers, 12000],
  cranes: [cranes, 16000],
} as const
export type LoopName = keyof typeof LOOPS

type Recipes = { [K in Dish]: (o: Orders[K], rate: number) => Clip }

/** Dark sounds do not need every sample: half the rate is half the memory and half the work. */
const half = (rate: number): number => rate / 2

const RECIPES: Recipes = {
  bass: (o, rate) => bass({ midi: o.midi, force: o.force, hold: 5 }, half(rate), o.midi * 31),
  kick: (o, rate) => kick(half(rate), o.seed),
  tap: (o, rate) => brushTap(rate, o.seed),
  swirl: (o, rate) => brushSwirl(rate, o.seed),
  rim: (o, rate) => rim(rate, o.seed),
  hat: (o, rate) => hat(rate, o.seed, o.open),
  foot: (o, rate) => hatFoot(rate, o.seed),
  shaker: (o, rate) => shaker(rate, o.seed, o.accent),
  vibes: (o, rate) => vibes(o.midi, o.force, rate, o.midi),
  guitar: (o, rate) => guitar(o.notes, o.seconds, rate, o.seed, o.tone),
  // A convolver insists on the sample rate of its context.
  room: (o, rate) => room(o.name, rate, o.shorter),
  loop: (o) => {
    const [make, rate] = LOOPS[o.name]
    return make(rate)
  },
  engine: (o) => engine(16000, o.name),
  thunder: (o) => thunder(12000, o.seed, o.km),
  bird: (o) => bird(24000, o.name, o.seed),
  clack: (o) => clack(16000, o.seed),
  joint: (o) => joint(12000, o.seed),
  gong: (o) => gong(24000, o.seed),
  hoof: (o) => hoof(16000, o.seed),
  brake: (o) => airBrake(24000, o.seed),
  halt: (o) => halt(24000, o.seed),
  step: (o) => step(24000, o.seed, o.shoe),
  bell: () => bell(16000),
  horn: (o) => crossingCall(24000, o.seed, o.brisk),
  fog: () => fogSignal(12000),
  mortar: (o) => mortar(12000, o.seed),
  shell: (o) => shell(16000, o.seed, o.salute),
  stars: (o) => stars(24000, o.seed, o.name),
}

export function cook<K extends Dish>(name: K, order: Orders[K], rate: number): Clip {
  return RECIPES[name](order, rate)
}
