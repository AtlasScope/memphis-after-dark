/**
 * Who is out: build, age, skin, hair and clothes of a person, drawn from a fixed seed. Nobody here is anybody: every
 * figure is put together from the same few heads, bodies and wardrobes.
 *
 * What the shares rest on. Memphis in the 2020 census: 63 percent Black, 24 percent white, 10 percent Hispanic or
 * Latino, 2 percent Asian (rounded). Heights: adults in the United States, CDC, 2015 to 2018: men 1.75 m, women 1.61 m,
 * each with a spread of 7 cm. Clothes follow the temperature, the hour and the errand; their shares are a drawn guess.
 */
import { mulberry32 } from '../core/random'
import { FRAMES, type PeopleData } from './people.decode'
import { FROM, HOW_MANY, type Shade } from './people.tones'
import { LOOK, NOTHING, PARTS, type PeopleWindow } from './people.window'

/** What brings somebody out, which decides what they wear. */
export type Errand = 'walk' | 'work' | 'night' | 'game' | 'innings' | 'run' | 'ride' | 'ward' | 'visit' | 'church' | 'gala'

/** The air outside: degrees Celsius as felt, and whether it rains or snows. */
export interface Air {
  felt: number
  wet: boolean
  dark: boolean
  /** Half the year in degrees: people in March still wear their coats at 12 degrees, in October they do not yet. */
  sun: number
}

export interface Look {
  skeleton: number
  size: number
  heavy: number
  dress: [number, number, number, number]
  parts: Uint16Array
  far: number
  /** Metres a second when nobody hurries them. */
  pace: number
  old: boolean
  child: boolean
}

/** Things in a hand or on a back. */
export type Thing = 'phone' | 'camera' | 'cup' | 'umbrella' | 'cane' | 'backpack' | 'bag' | 'guitar' | 'saxophone' | 'rod' | 'stroller' | 'wheelchair' | 'bicycle' | 'lead small' | 'lead large'
/** Things that change the outline of somebody far away: they stay when the figure becomes a single piece. */
const LARGE = new Set<Thing>(['umbrella', 'stroller', 'wheelchair', 'bicycle', 'rod', 'guitar'])

const enum Grow {
  strands,
  curls,
  ropes,
}
const MARK = { mirrored: 4, beard: 8, shaved: 16, screen: 32 }
const CLOTH = { denim: 1, quilted: 2, trainers: 4 }
const PLAIN = 0
const STRIPES = 1
const CHECKS = 2
const PRINT = 3
const FLOWERS = 4
const RAGLAN = 5

export type Kind = 'man' | 'woman' | 'child' | 'old' | 'grown'

type Table = readonly (readonly [name: string, share: number])[]

function pick(table: Table, r: number): string {
  let sum = 0
  for (const [, w] of table) sum += w
  r *= sum
  for (const [name, w] of table) if ((r -= w) < 0) return name
  return table[table.length - 1]![0]
}

/** Clothes by warmth: a share for each at a temperature, high in the middle of its range. */
const range = (t: number, from: number, to: number, soft = 4): number => Math.max(0, Math.min(1, (t - from) / soft + 0.5)) * Math.max(0, Math.min(1, (to - t) / soft + 0.5))

function mans(errand: Errand, t: number): Table {
  if (errand === 'run') return [['runner', range(t, 4, 50)], ['hoodie', range(t, -30, 10)]]
  if (errand === 'ride') return [['runner', 1.4 * range(t, 9, 50)], ['tee and shorts', 3 * range(t, 17, 50)], ['tee and jeans', 2 * range(t, 14, 45)], ['hoodie', 3 * range(t, -10, 19)], ['field jacket', 2 * range(t, -30, 13)]]
  if (errand === 'ward') return [['scrubs', 5], ['field jacket', 2 * range(t, -20, 14)], ['down jacket', 2 * range(t, -20, 7)]]
  const suit = errand === 'work' ? 2.4 : errand === 'night' ? 0.7 : errand === 'church' ? 5 : errand === 'gala' ? 9 : errand === 'visit' ? 0.03 : 0.25
  return [
    ['tee and jeans', 3 * range(t, 17, 45)],
    ['tee and shorts', 4 * range(t, 22, 50) * (errand === 'work' ? 0.15 : 1)],
    ['hoodie', 4 * range(t, 3, 19) * (errand === 'work' || errand === 'church' ? 0.3 : 1)],
    ['shirt and jeans', (errand === 'night' ? 3.2 : 2) * range(t, 12, 36)],
    ['field jacket', 3 * range(t, 4, 17)],
    ['suit', suit * range(t, 6, 40)],
    ['overcoat', (errand === 'work' || errand === 'church' || errand === 'gala' ? 3 : 1.1) * range(t, -20, 10)],
    ['down jacket', 3.4 * range(t, -30, 8)],
  ]
}

function womans(errand: Errand, t: number): Table {
  if (errand === 'run') return [['runner', range(t, 4, 50)], ['sweater and leggings', range(t, -30, 10)]]
  if (errand === 'ride') return [['runner', 1.6 * range(t, 9, 50)], ['tank and shorts', 3 * range(t, 20, 50)], ['tee and jeans', 2 * range(t, 14, 45)], ['sweater and leggings', 4 * range(t, -10, 19)], ['down jacket', 2 * range(t, -30, 8)]]
  if (errand === 'ward') return [['scrubs', 5], ['long coat', 1.4 * range(t, -20, 10)], ['down jacket', 2 * range(t, -20, 8)]]
  const fine = errand === 'night' || errand === 'gala' ? 1 : 0
  return [
    ['tee and jeans', 3 * range(t, 16, 45)],
    ['tank and shorts', 3.4 * range(t, 24, 50) * (errand === 'work' || errand === 'church' ? 0.1 : 1)],
    ['short dress', (1.4 + 1.8 * fine) * range(t, 21, 50)],
    ['long dress', (1.1 + (errand === 'church' ? 3 : 0)) * range(t, 21, 50)],
    ['skirt and blouse', (errand === 'work' || errand === 'church' ? 3 : 0.9) * range(t, 13, 40)],
    ['sweater and leggings', 3.6 * range(t, 3, 19)],
    ['long coat', (1.8 + fine) * range(t, -20, 12)],
    ['down jacket', 3.2 * range(t, -30, 9)],
    ['evening dress', (errand === 'gala' ? 9 : 1.2 * fine) * range(t, 12, 45)],
    ['suit', (errand === 'work' ? 2 : errand === 'visit' ? 0.03 : 0.25) * range(t, 8, 34)],
  ]
}

const childs = (t: number): Table => [
  ['tee and shorts', 3 * range(t, 15, 50)],
  ['dress', 1.5 * range(t, 17, 50)],
  ['down jacket', 3 * range(t, -30, 16)],
]

/** Indices into the table of cloth, by how such things are bought. */
const DARK = [0, 0, 1, 2, 8, 8, 19, 28, 13, 32]
const COATS = [0, 0, 0, 1, 2, 3, 8, 8, 20, 28, 29, 30, 13]
const BRIGHT = [6, 7, 14, 15, 16, 17, 18, 21, 22, 23, 24, 25, 26, 27, 33, 11, 10]
const TEES = [0, 0, 0, 0, 0, 1, 1, 2, 2, 3, 4, 4, 4, 5, 6, 6, 6, 6, 6, 7, 8, 8, 8, 9, 9, 13, 14, 20, 19, 12, 12, 33, 17, 22, 26, 30]
const SHIRTS = [6, 6, 6, 12, 12, 11, 7, 10, 4, 5, 21, 27, 31, 0, 8]
const TROUSERS = [0, 1, 2, 30, 30, 8, 20, 28, 31]
const SPORT = [0, 0, 1, 8, 9, 14, 16, 18, 22, 26]
const WARD = [9, 8, 10, 22, 2, 13, 32]

export class Cast {
  private readonly names: Map<string, number>
  private readonly far: PeopleData['far']
  private readonly dog: number

  constructor(d: Pick<PeopleData, 'pieces' | 'far'>) {
    this.names = new Map(Object.keys(d.pieces).map((n, i) => [n, i]))
    this.far = d.far
    this.dog = d.pieces.dog!.first[2]
  }

  private piece(name: string): number {
    return this.names.get(name) ?? NOTHING
  }

  /** Who somebody is, without what they wear: the first throws of the dice of `person`. */
  static nature(r: () => number, errand: Errand, kind?: Kind): { share: number; who: 'man' | 'woman' | 'child'; old: boolean } {
    const share = r()
    const child = kind === 'child'
    const who = child ? 'child' : kind === 'man' || kind === 'woman' ? kind : r() < (errand === 'ward' ? 0.24 : errand === 'run' ? 0.55 : 0.5) ? 'man' : 'woman'
    const old = kind === 'old' || (kind !== 'grown' && !child && errand !== 'run' && errand !== 'night' && r() < 0.13)
    return { share, who, old }
  }

  /** One person. `kind` asks for somebody in particular; everything else follows from the seed. */
  person(seed: number, errand: Errand, air: Air, things: readonly Thing[] = [], kind?: Kind): Look {
    const r = mulberry32(seed)
    const { share, who, old } = Cast.nature(r, errand, kind)
    const child = who === 'child'
    // People of Memphis; those who came from elsewhere are a little lighter on the whole
    const folk = share < 0.65 ? 'black' : share < 0.86 ? 'white' : share < 0.96 ? 'latin' : 'asian'
    const bell = (r() + r() + r()) / 3
    const skin = Math.round(folk === 'black' ? 0.2 + 6.4 * bell : folk === 'white' ? 8.7 + 2.8 * bell : folk === 'latin' ? 5.6 + 4 * bell : 7.4 + 3 * bell)
    const grey = old ? (r() < 0.75 ? 6 + Math.floor(r() * 2) : 1) : r() < 0.05 ? 6 : -1
    const dark = folk === 'black' || folk === 'asian' ? (r() < 0.94 ? Math.floor(r() * 2.4) : folk === 'black' && who === 'woman' ? [8, 9, 10, 4][Math.floor(r() * 4)]! : 2) : folk === 'latin' ? Math.floor(r() * 3.4) : [2, 3, 3, 4, 4, 5, 8][Math.floor(r() * 7)]!
    const hairTone = grey >= 0 ? grey : dark
    const t = air.felt + (r() + r() - 1) * 7
    const usual = pick(who === 'man' ? mans(errand, t) : who === 'woman' ? womans(errand, t) : childs(t), r())
    // Nobody goes fishing in a suit
    const outfit = things.includes('rod') ? (t > 20 ? 'tee and jeans' : t > 9 ? 'hoodie' : 'field jacket') : usual
    const cold = t < 7

    // Hair and hats
    let hair: string
    let grow: Grow = Grow.strands
    let shaved = false
    let beard = false
    if (who === 'man') {
      hair = folk === 'black' ? pick([['fade', 46], ['bald', 9], ['round', 11], ['locs', 11], ['cap', 13], ['beanie', cold ? 22 : 2], ['fedora', errand === 'church' || old ? 6 : 1]], r()) : pick([['short', 26], ['parted', 22], ['crop', 12], ['fade', 6], ['bald', old ? 16 : 5], ['cap', 16], ['beanie', cold ? 16 : 1], ['fedora', 0.6]], r())
      if (outfit === 'hoodie' && (air.wet || cold) && r() < 0.35) hair = 'hood'
      if (things.includes('rod')) hair = cold ? 'beanie' : 'cap'
      beard = r() < (folk === 'black' ? 0.52 : 0.36)
    } else if (who === 'woman') {
      hair = folk === 'black' ? pick([['braids', 24], ['locs', 10], ['afro', 11], ['bun', 12], ['bob', 12], ['long', 12], ['tail', 9], ['short', 7], ['wrap', 6], ['beanie', cold ? 10 : 0.5]], r()) : pick([['long', 34], ['tail', 22], ['bob', 14], ['bun', 14], ['beanie', cold ? 12 : 0.5]], r())
      if (errand === 'run') hair = folk === 'black' ? pick([['bun', 3], ['tail', 3], ['braids', 2]], r()) : pick([['tail', 5], ['bun', 2]], r())
      if (share > 0.996) hair = 'drape'
    } else {
      hair = pick([[folk === 'black' ? 'puffs' : 'tail', outfit === 'dress' ? 9 : 3.6], ['short', outfit === 'dress' ? 0 : 6], ['cap', outfit === 'dress' ? 0 : 1.3], ['beanie', cold ? 9 : 0]], r())
    }
    if (hair === 'round' || hair === 'afro' || hair === 'puffs' || (hair === 'short' && folk === 'black')) grow = Grow.curls
    if (hair === 'locs' || hair === 'braids') grow = Grow.ropes
    // Hats sit on short hair, which is painted on the head like a fade
    if (hair === 'fade' || hair === 'cap' || hair === 'beanie' || hair === 'fedora' || hair === 'hood') shaved = who === 'man' || hair === 'fade'

    // Colours
    const of = (table: Shade, k: number): number => FROM[table] + Math.min(HOW_MANY[table] - 1, Math.max(0, k))
    const one = (list: readonly number[]): number => FROM.cloth + list[Math.floor(r() * list.length)]!
    let top = one(TEES)
    let bottom = one(TROUSERS)
    let under = one(SHIRTS)
    let extra = one(DARK)
    let shoes = of('trainer', [0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 2, 2, 3, 4][Math.floor(r() * 16)]!)
    let cloth: number = CLOTH.trainers
    let pattern = PLAIN
    const denim = of('denim', [0, 0, 1, 1, 2, 2, 3, 4][Math.floor(r() * 8)]!)
    const jeans = (): void => {
      bottom = denim
      cloth |= CLOTH.denim
    }
    const smart = (): void => {
      shoes = of('leather', Math.floor(r() * 2.6))
      cloth &= ~CLOTH.trainers
    }
    switch (outfit) {
      case 'tee and jeans':
        jeans()
        pattern = [PLAIN, PLAIN, PRINT, PRINT, STRIPES, RAGLAN][Math.floor(r() * 6)]!
        break
      case 'tee and shorts':
        if (r() < 0.35) jeans()
        pattern = [PLAIN, PRINT, PRINT, STRIPES, RAGLAN][Math.floor(r() * 5)]!
        break
      case 'tank and shorts':
        top = r() < 0.3 ? one(BRIGHT) : one(TEES)
        if (r() < 0.6) jeans()
        break
      case 'hoodie':
        top = r() < 0.65 ? one(DARK) : one(TEES)
        if (r() < 0.62) jeans()
        pattern = r() < 0.4 ? PRINT : PLAIN
        break
      case 'shirt and jeans':
        top = r() < 0.78 ? one(SHIRTS) : one(BRIGHT)
        pattern = r() < 0.36 ? CHECKS : PLAIN
        if (r() < 0.75) jeans()
        if (r() < 0.6) smart()
        break
      case 'field jacket':
        top = one(COATS)
        jeans()
        if (r() < 0.4) smart()
        break
      case 'suit':
        top = bottom = FROM.cloth + [0, 1, 2, 8, 8, 28, 3, 30][Math.floor(r() * 8)]!
        under = FROM.cloth + [6, 6, 6, 12, 7][Math.floor(r() * 5)]!
        extra = one([13, 14, 8, 0, 24, 19])
        smart()
        break
      case 'overcoat':
      case 'long coat':
        top = FROM.cloth + [0, 0, 2, 8, 29, 29, 30, 13, 7][Math.floor(r() * (who === 'woman' ? 9 : 7))]!
        if (r() < 0.5) jeans()
        smart()
        break
      case 'down jacket':
        top = r() < 0.72 ? one(COATS) : one(BRIGHT)
        if (who !== 'woman' || r() < 0.6) jeans()
        break
      case 'scrubs':
        top = bottom = one(WARD)
        break
      case 'runner':
        top = one([...SPORT, 18, 16, 6])
        bottom = one([0, 0, 1, 8])
        shoes = of('trainer', Math.floor(r() * 5))
        break
      case 'sweater and leggings':
        top = r() < 0.5 ? one(TEES) : one([7, 13, 17, 28, 29, 26, 19, 25, 22])
        bottom = one([0, 0, 0, 1, 2, 8, 28])
        pattern = r() < 0.2 ? STRIPES : PLAIN
        if (r() < 0.6) smart()
        break
      case 'skirt and blouse':
        top = one(SHIRTS)
        bottom = one([0, 0, 1, 8, 13, 29, 19, 24])
        smart()
        break
      case 'short dress':
      case 'long dress':
      case 'dress':
        top = bottom = r() < 0.55 ? one(BRIGHT) : one(DARK)
        under = one([6, 7, 27, 18])
        pattern = r() < 0.45 ? FLOWERS : PLAIN
        if (r() < 0.6) smart()
        break
      case 'evening dress':
        top = bottom = one([0, 0, 14, 13, 19, 24, 8, 17, 6])
        smart()
    }
    if ((errand === 'game' || errand === 'innings') && r() < 0.55) {
      // Blues for basketball, reds for baseball
      top = FROM.cloth + (errand === 'game' ? [8, 8, 33, 10, 6, 0] : [14, 14, 14, 13, 6, 8])[Math.floor(r() * 6)]!
      if (outfit !== 'long coat' && outfit !== 'overcoat' && outfit !== 'down jacket') pattern = PRINT
      under = FROM.cloth + [6, errand === 'game' ? 33 : 8, 18][Math.floor(r() * 3)]!
    }
    if (outfit === 'down jacket') cloth |= CLOTH.quilted
    // Hats and wraps have the colour of the extra piece
    const covered = hair === 'cap' || hair === 'beanie' || hair === 'wrap' || hair === 'fedora' || hair === 'drape'
    if (hair === 'wrap' || hair === 'drape') extra = one(BRIGHT)
    if (hair === 'hood') extra = top
    const bag = r() < 0.6 ? of('leather', Math.floor(r() * 4)) : one(DARK)

    const skeleton = FRAMES.indexOf(who)
    const parts = new Uint16Array(PARTS).fill(NOTHING)
    parts[0] = this.piece(`${who}/body/${outfit}`)
    parts[1] = this.piece(`${who}/face/${Math.floor(r() * 3)}`)
    if (parts[1] === NOTHING) parts[1] = this.piece(`${who}/face/0`)
    parts[2] = this.piece(`${who}/hair/${hair}`)
    let screen = false
    // The dog walks on the right, so that is the hand for the lead
    const led = things.some((x) => x.startsWith('lead'))
    let small = 4
    for (const thing of things) {
      const n = this.piece(`${who}/thing/${thing}`)
      if (LARGE.has(thing)) parts[3] = n
      else if (small < PARTS) parts[small++] = n
      if (thing === 'phone' || thing === 'camera') screen = true
    }
    const f = this.far[skeleton]!
    const top3 = f.hairs.indexOf(hair) < 0 ? f.hairs.indexOf('none') : f.hairs.indexOf(hair)
    const mean = who === 'man' ? 1 : who === 'woman' ? 0.985 : 0.92
    const size = who === 'child' ? 0.78 + 0.3 * r() : mean * (1 + 0.035 * (r() + r() + r() - 1.5) * 1.6) * (old ? 0.975 : 1)
    const heavy = errand === 'run' ? -0.3 + 0.4 * r() : Math.max(-0.4, Math.min(1, 0.22 + (r() + r() + r() - 1.5) * 0.75))
    const marks = skeleton + (r() < 0.5 && !led ? MARK.mirrored : 0) + (beard ? MARK.beard : 0) + (shaved ? MARK.shaved : 0) + (screen ? MARK.screen : 0) + grow * 64 + cloth * 512
    return {
      skeleton,
      size,
      heavy,
      dress: [of('skin', skin) + 256 * of('hair', hairTone) + 65536 * top, bottom + 256 * shoes + 65536 * (covered || hair === 'hood' || outfit === 'suit' ? extra : extra), under + 256 * bag + 65536 * pattern, marks],
      parts,
      far: f.first + f.outfits.indexOf(outfit) * f.hairs.length + top3,
      pace: errand === 'run' ? 2.5 + 1.1 * r() : (old ? 0.92 : child ? 1.12 : errand === 'work' || errand === 'ward' ? 1.42 : errand === 'visit' || errand === 'night' ? 1.12 : 1.27) + (r() + r() - 1) * 0.16,
      old,
      child,
    }
  }

  /** A dog, with a coat of its own. A lead comes in two lengths, and a dog fits one of them. */
  hound(seed: number, large: boolean): Look {
    const r = mulberry32(seed)
    const fur = (): number => FROM.fur + Math.floor(r() * HOW_MANY.fur)
    const coat = fur()
    const parts = new Uint16Array(PARTS).fill(NOTHING)
    parts[0] = this.piece('dog')
    return {
      skeleton: 3,
      size: large ? 0.98 + 0.16 * r() : 0.74 + 0.13 * r(),
      heavy: 0,
      dress: [coat + 256 * fur() + 65536 * coat, coat + 256 * coat + 65536 * (FROM.cloth + 14), coat + 256 * coat, 3],
      parts,
      far: this.dog,
      pace: 1.2,
      old: false,
      child: false,
    }
  }
}

/** Writes a look into a window. `rank` (0 to 1) says how late somebody disappears with distance. */
export function dress(w: PeopleWindow, i: number, look: Look, rank: number, who: number): void {
  const o = i * LOOK
  w.look[o] = look.size
  w.look[o + 1] = look.heavy
  w.look.set(look.dress, o + 2)
  w.look[o + 6] = look.skeleton
  w.look[o + 7] = rank
  w.parts.set(look.parts, i * PARTS)
  w.far[i] = look.far
  w.who[i] = who
}
