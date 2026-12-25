/**
 * One line about whoever is under the pointer. Nobody is counted by name: what somebody is up to is made up, but fits the
 * hour, the day and the way he takes, and the line says that it is simulated.
 */
import { roadClock } from '../../city/road'
import { hash01 } from '../../core/random'
import { MODEL, MODELS, type Model } from './fleet'

const NAMES: Record<Model, string> = {
  sedan: 'sedan',
  hatch: 'hatchback',
  crossover: 'crossover',
  suv: 'SUV',
  minivan: 'minivan',
  pickup: 'pickup',
  worktruck: 'work truck',
  van: 'van',
  police: 'Police car',
  tractor: 'Truck',
  dryvan: 'dry van',
  reefer: 'refrigerated trailer',
  flatbed: 'flatbed',
  tank: 'tank trailer',
  container: 'container',
  boxtruck: 'Box truck',
  dump: 'Dump truck',
  parcel: 'Parcel truck',
  citybus: 'City bus',
  schoolbus: 'School bus',
  ambulance: 'Ambulance',
  motorcycle: 'Motorcycle',
  carriage: 'Horse carriage',
  pedicab: 'Pedicab',
}

/** What to call a vehicle: with its colour where people would name one. */
export function called(model: number, trailer: number, color: string): string {
  const m = MODELS[model]!
  if (trailer) return `Truck with a ${NAMES[MODELS[trailer]!]}`
  const name = NAMES[m]
  return name[0] === name[0]!.toUpperCase() && m !== 'suv' ? name : `${color} ${name}`
}

type Lines = readonly string[]
const FREIGHT: Record<'dryvan' | 'reefer' | 'flatbed' | 'tank' | 'container', Lines> = {
  dryvan: ['with store goods for a warehouse on Lamar Avenue', 'empty, on the way to the next load', 'with parcels for the night sort at the airport', 'with furniture for Nashville', 'with paper from the mill'],
  reefer: ['with frozen food for Little Rock', 'with produce for the supermarkets', 'with medicine that has to stay cold'],
  flatbed: ['with steel for a building site', 'with pipes from the river port', 'with lumber'],
  tank: ['with fuel for the filling stations', 'with corn syrup from the river', 'empty, back to the refinery on the south side'],
  container: ['from the rail yard on Lamar Avenue', 'with a box that came by train from the Pacific', 'to the rail yard, for the evening train'],
}

const pick = (list: Lines, x: number): string => list[Math.floor(x * list.length)]!

/** Why somebody is on the road. `toward` is 1 for those who drive to the middle of the city, 2 for those who leave it. */
export function errand(ms: number, model: number, trailer: number, toward: number, seed: number, game: boolean): string {
  const { day, hour } = roadClock(ms)
  const x = hash01(Math.floor(seed * 1e6), 5)
  const work = day.weekday > 0 && day.weekday < 6 && day.holiday !== 'christmas'
  if (trailer) return pick(FREIGHT[MODELS[trailer] as keyof typeof FREIGHT], x)
  switch (model) {
    case MODEL.police:
      return 'on patrol'
    case MODEL.ambulance:
      return 'back to its station'
    case MODEL.boxtruck:
      return pick(['with deliveries for the restaurants', 'with somebody moving house', 'with a stage for tonight'], x)
    case MODEL.dump:
      return pick(['with gravel for a road repair', 'empty, back to the quarry', 'with earth from a building site'], x)
    case MODEL.parcel:
      return 'on its round'
    case MODEL.schoolbus:
      return work && hour < 9.5 ? 'on the morning round' : work && hour > 13 && hour < 17 ? 'on the way home with the children' : 'back to the depot'
    case MODEL.worktruck:
    case MODEL.van:
      if (hour > 6 && hour < 18) return pick(['to fix an air conditioner', 'with ladders and paint', 'to the next job', 'with flowers', 'with a band and its drums'], x)
  }
  if (hour < 5) return pick(['home from a late shift', 'to the night sort at the airport', 'home from Beale Street', 'to a bakery that starts early'], x)
  if (day.weekday === 0 && hour > 8.5 && hour < 13.5) return pick(hour < 11 ? ['to church', 'to church', 'to breakfast'] : ['home from church', 'to lunch with the family', 'to the zoo'], x)
  if (hour < 9.5 && work) return pick(toward === 2 ? ['home from the night shift', 'to a job out east', 'to school with two children'] : ['to work', 'to work', 'to a clinic in the Medical District', 'to school with two children', 'to an early meeting'], x)
  if (hour < 15) return pick(['to lunch', 'on an errand', 'to the doctor', 'to visit a sister', 'to the river with visitors', 'to the store'], x)
  if (game && toward !== 2 && hour < 20) return pick(['to the game', 'to the game', 'to dinner before the game'], x)
  if (game && toward !== 1 && hour > 20) return 'home from the game'
  if (hour < 19.5 && work && toward !== 1) return pick(['home from work', 'home from work', 'to pick up a child', 'to the store before dinner', 'to choir practice'], x)
  if (hour < 21.5) return pick(['to dinner downtown', 'to a late class', 'to friends', 'to barbecue', 'to a movie'], x)
  return pick(['home from dinner', 'to Beale Street', 'home from a double shift', 'to the night sort at the airport'], x)
}

/** Whose car stands there. */
export function owner(use: string, seed: number): string {
  const x = hash01(Math.floor(seed * 1e6), 9)
  switch (use) {
    case 'office':
      return pick(['here since the morning, the owner is at work', 'the owner has a meeting upstairs', 'here every working day'], x)
    case 'home':
      return pick(['at home', 'at home, next to its house', 'belongs to a neighbor'], x)
    case 'medical':
      return pick(['the owner works at the hospital', 'waits for a patient', 'the owner is on a long shift'], x)
    case 'shop':
      return pick(['the owner is shopping', 'back in ten minutes', 'the groceries come next'], x)
    case 'hotel':
      return pick(['guests from Mississippi', 'guests from out of town', 'a weekend in the city'], x)
    case 'arena':
      return 'the owner is at the arena'
    case 'hub':
      return 'the owner works the night sort'
    case 'church':
      return 'the owner is in church'
    case 'school':
      return pick(['belongs to a teacher', 'belongs to a student'], x)
    case 'works':
      return 'the owner is on shift'
  }
  return pick(['the owner is having lunch', 'the owner takes a walk to the river', 'the owner went to hear some music', 'visitors from out of town'], x)
}

/** A horse carriage or a pedicab, which only go round and round. */
export const ride = (model: number, speed: number, ms: number): string => {
  const minute = (ms / 60000) % 30
  const horse = model === MODEL.carriage
  if (speed < 0.3 && minute > 16) return `Simulated: waits at its stand for guests until the ${roadClock(ms).hour % 1 < 0.5 ? 'half' : 'full'} hour.`
  return `Simulated: ${horse ? 'a round past the Peabody, Cotton Row and Court Square' : 'visitors on their way between Beale Street, the river and the hotels'}. ${speed < 0.5 ? 'Waiting' : `${Math.max(1, Math.round(speed * 2.23694))} mph`}.`
}

/** Somebody in the traffic, in one line. */
export function story(purpose: string, from: string, to: string, speed: number): string {
  const mph = Math.round(speed * 2.23694)
  const way = from && to && from !== to ? `, from ${from} to ${to}` : from || to ? `, on ${to || from}` : ''
  return `Simulated: ${purpose}${way}. ${mph < 2 ? 'Waiting' : `${mph} mph`}.`
}
