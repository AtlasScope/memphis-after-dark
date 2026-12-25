/** How each car of a train looks: which model, paint, marks, numbers and boxes. Follows from its type, owner, load and number alone. */
import { isEngine, type Car, type CarType, type Consist } from '../../city/consist'
import { hash01 } from '../../core/random'
import type { Stock } from './Stock'

export interface Look {
  model: number
  /** The model of its trucks, and metres from the middle of the car to each. */
  bogie: number
  trucks: number
  paint: number
  scheme: number
  number: number
  seed: number
  words: number
  boxes: number
  engine: boolean
  /** Doors that open at the platform. */
  doors: boolean
  /** Height above the rail, metres. */
  high: number
}

type Shares = readonly (readonly [string, number])[]
const pick = (list: Shares, x: number): string => {
  for (const [name, share] of list) if ((x -= share) < 0) return name
  return list[0]![0]
}

const PAINT: Partial<Record<CarType, Shares>> = {
  well: [['well-yellow', 0.52], ['well-brown', 0.3], ['well-grey', 0.18]],
  autorack: [['rack-yellow', 0.44], ['rack-brown', 0.24], ['rack-maroon', 0.12], ['rack-white', 0.2]],
  hopper: [['hop-grey', 0.5], ['hop-white', 0.2], ['hop-tan', 0.14], ['hop-blue', 0.09], ['hop-green', 0.07]],
  tank: [['tank-black', 0.6], ['tank-black2', 0.22], ['tank-white', 0.11], ['tank-grey', 0.07]],
  gondola: [['gon-black', 0.42], ['gon-brown', 0.26], ['gon-rust', 0.22], ['gon-blue', 0.1]],
  boxcar: [['bx-yellow', 0.24], ['bx-brown', 0.26], ['bx-oxide', 0.16], ['bx-blue', 0.1], ['bx-green', 0.1], ['bx-white', 0.05], ['bx-orange', 0.09]],
  hicube: [['bx-brown', 0.24], ['bx-yellow', 0.22], ['bx-oxide', 0.14], ['bx-blue', 0.1], ['bx-green', 0.08], ['bx-white', 0.1], ['bx-orange', 0.12]],
  lumber: [['beam-blue', 0.34], ['beam-yellow', 0.2], ['beam-brown', 0.26], ['beam-green', 0.2]],
  coil: [['coil-black', 0.62], ['coil-blue', 0.38]],
}
const COAL: Shares = [['coal-steel', 0.72], ['coal-black', 0.18], ['coal-red', 0.1]]
/** Domestic boxes are 53 feet long, two of three white and the rest green, blue or orange; the ones from the sea have 40 feet and every colour. */
const LONG: Shares = [['box-white', 0.3], ['box-white2', 0.21], ['box-white3', 0.14], ['box-green', 0.1], ['box-blue', 0.09], ['box-orange', 0.08], ['box-navy', 0.04], ['box-grey', 0.04]]
const SHORT: Shares = [['box-blue', 0.15], ['box-rust', 0.16], ['box-green', 0.13], ['box-sky', 0.12], ['box-orange', 0.1], ['box-grey', 0.1], ['box-white', 0.08], ['box-brown', 0.05], ['box-magenta', 0.05], ['box-sand', 0.03], ['box-teal', 0.03]]

/** Heights above the rail where they are not those of most cars. */
const HIGH: Record<string, number> = { well: 1.5, well_53: 3.4, well_40: 3.4, well_53_53: 6.1, well_40_40: 5.7, well_40_53: 6.0, autorack: 5.8, gondola: 2.6, gondola_full: 2.8, coal: 3.8, coal_full: 4.1, coil: 3.2, hicube: 5.2, sleeper: 4.9, coach: 4.9, diner: 4.9, lounge: 4.9 }

/** First two digits of the numbers that Amtrak's cars carry. */
const SUPERLINER: Partial<Record<CarType, readonly [first: number, many: number]>> = { sleeper: [32000, 118], diner: [38000, 68], lounge: [33000, 50], coach: [34000, 140] }

/** The looks of every car of a train, front to back. `day` changes the numbers on Amtrak's cars, whose trains are all alike. */
export function dress(stock: Stock, c: Consist, day = 0): Look[] {
  const train = c.cars[0]!.seed
  const sea = hash01(train, 3) < 0.45 // boxes from the ports in California, or from trucks
  return c.cars.map((car, k) => dressed(stock, c, car, k, train, sea, day))
}

function dressed(stock: Stock, c: Consist, car: Car, k: number, train: number, sea: boolean, day: number): Look {
  const r = (i: number) => hash01(car.seed, i, day)
  // Cars that follow each other come from the same owner more often than not.
  const block = (i: number) => (hash01(train, Math.floor(k / 5), i) < 0.6 ? hash01(train, Math.floor(k / 5), i + 50) : hash01(car.seed, i))
  const loaded = car.load > 0.5
  let model: string = car.type
  let scheme: string = car.type
  let paint = 'coach'
  let number = Math.floor(100000 + r(1) * 899999)
  let words = 0
  let boxes = -1
  const mark = 10 + Math.floor(block(2) * 6)
  if (isEngine(car.type)) {
    paint = car.owner
    scheme = car.type === 'charger' ? 'charger' : `${car.type}:${car.owner}`
    number = car.type === 'charger' ? 300 + Math.floor(r(1) * 75) : Math.floor((car.type === 'gp38' ? 1500 : 4000) + r(1) * (car.type === 'gp38' ? 1400 : 5200))
  } else if (SUPERLINER[car.type]) {
    const [first, many] = SUPERLINER[car.type]!
    scheme = 'coach'
    number = first + Math.floor(r(1) * many)
  } else if (car.type === 'well') {
    paint = pick(PAINT.well!, block(4))
    const long = (i: number) => (sea ? r(i) < 0.12 : r(i) < 0.88)
    const low = long(5) ? 53 : 40
    const high = low === 40 && long(6) ? 53 : low // a long box does not go on top of nothing
    const colour = (feet: number, i: number) => stock.paint(pick(feet === 53 ? LONG : SHORT, r(i)))
    if (car.load > 0.75) model = `well_${low}_${high}`
    else if (car.load > 0.25) model = `well_${low}`
    if (car.load > 0.25) boxes = colour(low, 7) + 256 * colour(high, 8)
    scheme = model
    words = Math.floor(r(9) * 10) + 32 * (14 + Math.floor(r(2) * 2)) + 1024 * Math.floor(r(10) * 10)
  } else {
    if (car.type === 'hopper' && hash01(train, c.kind === 'grain' ? 0 : Math.floor(k / 4), 61) < 0.42) model = scheme = 'hopper2'
    if (loaded && (car.type === 'gondola' || car.type === 'coal' || car.type === 'lumber')) model = `${car.type}_full`
    paint = car.type === 'coal' ? pick(COAL, hash01(train, r(3) < 0.93 ? 0 : k, 62)) : pick(PAINT[car.type]!, block(4))
  }
  if (!words) words = 32 * mark
  const m = stock.model(model)
  const { marks } = stock.about(m)
  return { model: m, bogie: stock.model(marks.bogie!), trucks: marks.trucks!, paint: stock.paint(paint), scheme: stock.scheme(scheme), number, seed: r(11), words, boxes, engine: isEngine(car.type), doors: car.type === 'sleeper' || car.type === 'coach', high: HIGH[model] ?? 4.7 }
}
