/**
 * Paint schemes. The colours are read from photographs of the real aircraft and rounded; patterns on the fin are
 * simplified. Private aircraft get one of a few invented schemes, so that nothing points to a real owner.
 */
import { hash01 } from '../../core/random'
import type { Flight } from './night'

type RGB = readonly [number, number, number]

/** How the renderer draws the fin, see aircraft.frag.glsl. */
export const PATTERN = { plain: 0, flag: 1, widget: 2, bands: 3, globe: 4, stripe: 5, gold: 6, sun: 7 } as const

export interface Livery {
  /** Text above the windows, from the lettering of the model file. */
  title?: string
  /** False where the painted "FedEx" of the freighter models has to go. */
  fedex?: boolean
  pattern?: number
  body: RGB
  rear: RGB
  belly?: RGB
  cowl?: RGB
  tip?: RGB
  ink?: RGB
  /** Up to three colours for the pattern. */
  more?: readonly RGB[]
  /** Below this height along the skin, in metres from half way up, the body has the colour of the belly. */
  line?: number
}

const WHITE: RGB = [214, 216, 220]
/** Letters on a coloured skin: a plain bright white, or they would look grey beside light blue. */
const CHALK: RGB = [246, 247, 248]
// Paint is darker than the colour of the brand on paper: these are read from photographs of the aircraft in daylight.
const PURPLE: RGB = [62, 20, 112]
const ORANGE: RGB = [234, 82, 12]
const SILVER: RGB = [196, 202, 208]

export const LIVERIES: Record<string, Livery> = {
  fedex: { fedex: true, body: WHITE, rear: PURPLE, belly: [204, 207, 211], cowl: WHITE, tip: PURPLE },
  southwest: { title: 'southwest', pattern: PATTERN.bands, body: [48, 76, 178], rear: [48, 76, 178], belly: [40, 62, 150], cowl: [48, 76, 178], tip: [213, 43, 30], ink: CHALK, more: [[213, 43, 30], [255, 182, 18], [190, 196, 204]] },
  american: { title: 'american', pattern: PATTERN.flag, body: SILVER, rear: SILVER, belly: [178, 184, 190], cowl: SILVER, tip: SILVER, ink: [58, 76, 100], more: [[190, 30, 45], [0, 62, 126], [226, 229, 233]] },
  delta: { title: 'delta', pattern: PATTERN.widget, body: WHITE, rear: [0, 48, 100], belly: [0, 48, 100], cowl: [0, 48, 100], tip: WHITE, ink: [0, 48, 100], more: [[200, 16, 46], [150, 14, 38], [0, 48, 100]], line: -1.25 },
  united: { title: 'united', pattern: PATTERN.globe, body: WHITE, rear: [0, 82, 166], belly: [176, 182, 190], cowl: [0, 60, 130], tip: [0, 82, 166], ink: [0, 60, 130], more: [[60, 140, 210], [0, 60, 130], WHITE], line: -0.75 },
  allegiant: { title: 'allegiant', pattern: PATTERN.sun, body: WHITE, rear: [0, 72, 150], belly: [226, 229, 233], cowl: [0, 72, 150], tip: [240, 130, 30], ink: [0, 72, 150], more: [[250, 170, 30], [240, 120, 30], [0, 72, 150]] },
  frontier: { title: 'frontier', pattern: PATTERN.sun, body: WHITE, rear: [30, 110, 70], belly: [210, 216, 214], cowl: WHITE, tip: [30, 110, 70], ink: [0, 90, 60], more: [[90, 140, 90], [200, 190, 150], [30, 110, 70]] },
  breeze: { title: 'breeze', pattern: PATTERN.plain, body: [120, 196, 232], rear: [16, 60, 140], belly: [16, 60, 140], cowl: [16, 60, 140], tip: [16, 60, 140], ink: CHALK, line: -0.9 },
  ups: { title: 'ups', pattern: PATTERN.gold, body: WHITE, rear: [72, 44, 26], belly: [72, 44, 26], cowl: WHITE, tip: [72, 44, 26], ink: [72, 44, 26], more: [[250, 184, 30], [72, 44, 26], [250, 184, 30]], line: -1.7 },
  kalitta: { title: 'kalitta', pattern: PATTERN.gold, body: WHITE, rear: [140, 22, 32], belly: [200, 204, 208], cowl: WHITE, tip: [140, 22, 32], ink: [140, 22, 32], more: [[214, 160, 60], [140, 22, 32], [214, 160, 60]], line: -1.9 },
  airforce: { title: 'force', body: [118, 123, 126], rear: [118, 123, 126], belly: [118, 123, 126], cowl: [118, 123, 126], tip: [118, 123, 126], ink: [46, 50, 54] },
  medical: { pattern: PATTERN.stripe, body: [232, 233, 234], rear: [24, 60, 116], cowl: [24, 60, 116], belly: [24, 60, 116], more: [[188, 30, 38], [24, 60, 116], WHITE] },
  plain: { body: WHITE, rear: WHITE, cowl: WHITE, belly: [222, 225, 228], tip: WHITE },
  private1: { pattern: PATTERN.stripe, body: WHITE, rear: WHITE, belly: WHITE, more: [[28, 44, 84], [150, 156, 164], [28, 44, 84]] },
  private2: { pattern: PATTERN.stripe, body: WHITE, rear: WHITE, belly: WHITE, more: [[140, 26, 32], [40, 42, 46], [140, 26, 32]] },
  private3: { pattern: PATTERN.stripe, body: [236, 232, 222], rear: [236, 232, 222], belly: [236, 232, 222], more: [[120, 96, 52], [60, 52, 40], [120, 96, 52]] },
  private4: { pattern: PATTERN.stripe, body: WHITE, rear: [40, 48, 60], belly: [40, 48, 60], cowl: WHITE, tip: [40, 48, 60], more: [[40, 48, 60], [170, 176, 184], [40, 48, 60]], line: -0.42 },
  private5: { pattern: PATTERN.stripe, body: WHITE, rear: WHITE, belly: WHITE, more: [[22, 92, 70], [22, 92, 70], [200, 170, 80]] },
}

export const ROWS = Object.keys(LIVERIES)

const UNITED = new Set(['IAH', 'EWR', 'IAD', 'DEN', 'SFO', 'LAX'])
const AMERICAN = new Set(['DFW', 'CLT', 'MIA', 'PHL', 'DCA', 'PHX', 'LGA', 'ORD'])
const FLIES_FOR: Record<string, string> = {
  FDX: 'fedex', MTN: 'fedex', CFS: 'fedex', BVN: 'fedex', WIG: 'fedex', CPT: 'fedex',
  SWA: 'southwest', AAL: 'american', JIA: 'american', ENY: 'american', PDT: 'american', AWI: 'american',
  DAL: 'delta', EDV: 'delta', UAL: 'united', ASH: 'united', GJS: 'united', UCA: 'united',
  AAY: 'allegiant', FFT: 'frontier', MXY: 'breeze', UPS: 'ups', CKS: 'kalitta',
}

/** Row of the paint a flight wears. Regional airlines fly in the colours of the airline whose hub they serve. */
export function liveryOf(f: Pick<Flight, 'index' | 'type'> & { op?: string | null; place?: string | null }): number {
  const cls = f.type.cls
  let name = f.op ? FLIES_FOR[f.op] : undefined
  if (!name && (f.op === 'RPA' || f.op === 'SKW')) name = UNITED.has(f.place ?? '') ? 'united' : AMERICAN.has(f.place ?? '') ? 'american' : 'delta'
  if (!name && f.type.model === 'c17') name = 'airforce'
  if (!name && cls === 'heli') name = 'medical'
  if (!name) name = f.op ? 'plain' : `private${1 + Math.floor(hash01(f.index, 91) * 5)}`
  return ROWS.indexOf(name)
}

/** Sixteen colours for each scheme: flags, then the painted parts in the order of pipeline/models/air/airframe.py. */
export function paint(words: readonly string[]): Uint8Array<ArrayBuffer> {
  const data = new Uint8Array(ROWS.length * 16 * 4)
  ROWS.forEach((name, r) => {
    const l = LIVERIES[name]!
    const put = (k: number, c: RGB | undefined) => data.set([...(c ?? l.body), 255], (r * 16 + k) * 4)
    data.set([l.title ? words.indexOf(l.title) + 1 : 0, l.pattern ?? 0, l.line === undefined ? 0 : Math.round(128 + l.line * 40), l.fedex ? 1 : 0], r * 64)
    put(1, l.body)
    put(2, l.rear)
    put(3, l.belly)
    put(4, l.cowl)
    put(5, l.tip)
    put(6, PURPLE)
    put(7, ORANGE)
    put(8, [236, 237, 240])
    put(9, ORANGE)
    put(10, l.ink)
    put(11, [58, 30, 98])
    l.more?.forEach((c, k) => put(13 + k, c))
  })
  return data
}
