/** Trains in plain words: whose they are, what they carry, where they are going. */
import { formatTime } from '../core/time'
import { WAYS, type Call, type Train } from './rail'
import type { CarType, Consist, Kind, Railroad } from './consist'

export const RAILROADS: Record<Railroad, string> = { UP: 'Union Pacific', BNSF: 'BNSF', CN: 'Canadian National', NS: 'Norfolk Southern', CSX: 'CSX', Amtrak: 'Amtrak' }

const KINDS: Record<Kind, string> = {
  stack: 'container train',
  auto: 'automobile train',
  mixed: 'mixed freight',
  coal: 'coal train',
  empty: 'empty coal train',
  grain: 'grain train',
  tank: 'tank train',
  steel: 'steel train',
  passenger: 'passenger train',
}
const LOADS: Record<Kind, string> = {
  stack: 'containers, most of them two high',
  auto: 'new cars and trucks behind perforated steel',
  mixed: 'a bit of everything: grain, plastics, chemicals, lumber, steel, paper',
  coal: 'coal, about 115 tons in every car',
  empty: 'nothing, on its way back to the mines',
  grain: 'corn, soybeans or wheat, about 110 tons in every car',
  tank: 'one liquid in every tank: ethanol, crude oil or fuel',
  steel: 'steel coils under round hoods, and scrap',
  passenger: 'passengers, in two decks of seats and sleeping rooms',
}

/** Where a way leads, by its name: first the end a train on "name>" runs to, then the other one. */
const ENDS: readonly (readonly [begins: string, to: string, back: string])[] = [
  ['marion-ns', 'Chattanooga', 'the yards at Marion, Arkansas'],
  ['marion-cn', 'the Canadian National yard south of the city', 'the yards at Marion, Arkansas'],
  ['marion-sargent', 'Sargent Yard in Memphis', 'the yards at Marion, Arkansas'],
  ['marion-csx', 'Nashville', 'the yards at Marion, Arkansas'],
  ['brinkley-ns', 'Chattanooga', 'Little Rock'],
  ['brinkley-cn', 'the Canadian National yard south of the city', 'Little Rock'],
  ['brinkley-sargent', 'Sargent Yard in Memphis', 'Little Rock'],
  ['bnsf-ramp', 'the container yard on Lamar Avenue', 'Springfield, Missouri'],
  ['bnsf', 'Birmingham', 'Springfield, Missouri'],
  ['cn-east-yard', 'the Canadian National yard south of the city', 'Chicago'],
  ['cn', 'Jackson, Mississippi', 'Chicago'],
  ['amtrak', 'New Orleans', 'Chicago'],
  ['ns-forrest', 'Forrest Yard in Memphis', 'Chattanooga'],
  ['csx', 'Leewood Yard in Memphis', 'Nashville'],
]
/** The place a way leads to. */
export function bound(way: number): string {
  const name = WAYS[way]!
  const [, to, back] = ENDS.find((e) => name.startsWith(e[0]))!
  return name.endsWith('>') ? to : back
}

const group = (n: number): string => Math.round(n).toLocaleString('en-US')
export const feet = (metres: number): string => `${group(Math.round(metres / 0.3048 / 10) * 10)} feet`
/** A length as people say it: feet for short trains, miles for long ones. */
export function longish(metres: number): string {
  const miles = metres / 1609.34
  return miles < 0.9 ? feet(metres) : miles < 1.15 ? 'a mile' : `${miles.toFixed(1)} miles`
}
export const mph = (speed: number): number => Math.round(speed * 2.23694)
/** American tons. */
export const tons = (tonnes: number): string => group(Math.round((tonnes * 1.10231) / 10) * 10)

export const titleOf = (t: Pick<Train, 'railroad' | 'kind' | 'number'>): string => (t.number ? `Amtrak ${t.number}, City of New Orleans` : `${RAILROADS[t.railroad]} ${KINDS[t.kind]}`)

/** "3 engines and 96 cars". */
export function makeup(c: Consist): string {
  const cars = c.cars.length - c.engines
  return `${c.engines} engine${c.engines === 1 ? '' : 's'} and ${cars} cars`
}

const CARS: Record<CarType, string> = {
  gevo: 'a six-axle General Electric diesel of 4,400 horsepower',
  sd70: 'a six-axle EMD diesel of 4,300 horsepower',
  gp38: 'a four-axle diesel from the 1970s, used around the yards',
  charger: 'a Siemens Charger, the engine that has pulled Amtrak\'s long-distance trains since 2022',
  sleeper: 'a sleeping car',
  diner: 'the dining car, with the kitchen below the tables',
  lounge: 'the lounge, whose windows reach into the roof',
  coach: 'a coach',
  well: 'a well car, whose floor hangs low between the wheels so that two containers fit under the bridges',
  autorack: 'an automobile car with two or three decks',
  hopper: 'a covered hopper for grain, plastic or cement',
  tank: 'a tank car of about 30,000 gallons',
  gondola: 'a gondola for scrap and steel',
  coal: 'a coal gondola',
  boxcar: 'a boxcar',
  hicube: 'a high boxcar for paper and car parts',
  lumber: 'a centerbeam car for lumber',
  coil: 'a coil car',
}

/** What a train is, does and carries, for a caption; `car` counts from the front and adds what that one is. */
export function tell(t: Train, call: Call | null, ms: number, car?: number): string {
  const one = car === undefined ? '' : ` This is ${car === 0 ? 'the first engine' : `number ${car + 1} from the front`}, ${CARS[t.consist.cars[car]!.type]}.`
  if (t.number) {
    let when = ''
    if (call) when = ms < call.arrives ? ` Due at Central Station at ${formatTime(call.arrives)}.` : ms < call.leaves ? ` Leaves at ${formatTime(call.leaves)}.` : ` Left Central Station at ${formatTime(call.leaves)}.`
    return `One engine and seven Superliner cars for ${bound(t.way)}, ${doing(t)}.${when}${one}`
  }
  return `${makeup(t.consist)}, ${longish(t.length)} and ${tons(t.consist.tonnes)} tons, for ${bound(t.way)}, ${doing(t)}. It carries ${LOADS[t.kind]}.${one}`
}
function doing(t: Train): string {
  if (t.doing === 'waiting') return 'held at a signal until the line ahead is clear'
  if (t.doing === 'standing') return 'standing in the yard'
  if (t.doing === 'boarding') return 'at the platform'
  return `running at ${Math.max(mph(t.speed), 1)} mph`
}
