/**
 * What each kind of building usually looks like in Memphis: how its windows are made and spaced, what happens at the
 * street, how far its eaves reach. The order of KINDS matches pipeline/building_looks.py; the numbers of windows,
 * street fronts and styles match building.frag.glsl.
 */
export const KINDS = [
  'cottage', 'shotgun', 'bungalow', 'foursquare', 'tudor', 'ranch', 'suburb', 'harbor', 'trailer', 'shed', 'loft', 'mainstreet', 'office_early',
  'office_mid', 'office_glass', 'parking', 'hospital', 'garden_flats', 'new_flats', 'church', 'bigbox', 'strip', 'tiltup', 'metalshed', 'factory', 'school',
  'civic', 'tank', 'canopy', 'hotel', 'tower_flats', 'villa',
] as const // prettier-ignore
export type KindName = (typeof KINDS)[number]

export const enum Win {
  None,
  Sash, // double-hung, one pane over one
  Sash2, // two over two
  Sash6, // six over six
  Steel, // factory sash with many small panes
  Casement,
  Picture, // a wide fixed pane between two narrow ones
  Ribbon,
  Curtain,
  Fixed, // punched modern opening
  Slider,
  Deck, // open parking deck
  Stained,
  Loft, // three-part window of the early office block
  Slit,
}
export const enum Shop {
  Same,
  Old, // shopfront with bulkhead, plate glass and transom
  Plate, // aluminium and glass
  Lobby,
  Doors, // warehouse openings
  Box, // blank wall with one glazed entrance
  Dock,
  Ramp,
}
/** Bits that switch ornament on. */
export const enum Style {
  Sills = 1,
  Lintels = 2,
  Cornice = 4,
  Quoins = 8,
  Arches = 16,
  Shutters = 32,
  Flood = 64,
  Piers = 128,
}

export interface Look {
  /** Distance between window centres, metres. */
  bay: number
  /** Share of a bay and of a storey that is opening. */
  win: [number, number]
  /** Height of the window's middle above the middle of its storey, metres. */
  lift: number
  window: Win
  shop: Shop
  style: number
  /** Overhang of a pitched roof, metres. */
  eaves: number
  /** Share of windows left out on walls that do not face the street. */
  sparse: number
}

const look = (bay: number, w: number, h: number, lift: number, window: Win, shop: Shop, style: number, eaves: number, sparse: number): Look => ({ bay, win: [w, h], lift, window, shop, style, eaves, sparse })

const S = Style.Sills
const SL = Style.Sills | Style.Lintels

export const LOOKS: Record<KindName, Look> = {
  cottage: look(3.1, 0.3, 0.5, 0.12, Win.Sash6, Shop.Same, S, 0.25, 0.35),
  shotgun: look(2.5, 0.34, 0.5, 0.08, Win.Sash, Shop.Same, 0, 0.35, 0.4),
  bungalow: look(3.0, 0.34, 0.48, 0.12, Win.Sash, Shop.Same, S, 0.6, 0.35),
  foursquare: look(3.3, 0.32, 0.5, 0.1, Win.Sash, Shop.Same, SL, 0.6, 0.35),
  tudor: look(3.2, 0.36, 0.5, 0.12, Win.Casement, Shop.Same, S, 0.2, 0.35),
  ranch: look(3.8, 0.4, 0.42, 0.22, Win.Picture, Shop.Same, S, 0.55, 0.4),
  suburb: look(3.4, 0.32, 0.5, 0.14, Win.Sash6, Shop.Same, SL, 0.35, 0.45),
  harbor: look(2.3, 0.42, 0.6, 0.06, Win.Sash6, Shop.Same, 0, 0.35, 0.3),
  trailer: look(3.2, 0.28, 0.36, 0.2, Win.Slider, Shop.Same, 0, 0.1, 0.4),
  shed: look(3.4, 0.22, 0.3, 0.2, Win.Sash, Shop.Same, 0, 0.15, 0.85),
  loft: look(3.2, 0.42, 0.56, 0.05, Win.Sash2, Shop.Doors, SL | Style.Cornice, 0, 0.25),
  mainstreet: look(2.4, 0.46, 0.58, 0.05, Win.Sash2, Shop.Old, SL | Style.Cornice, 0, 0.4),
  office_early: look(3.0, 0.5, 0.56, 0.02, Win.Loft, Shop.Lobby, S | Style.Cornice, 0, 0.2),
  office_mid: look(2.6, 0.72, 0.5, 0.1, Win.Ribbon, Shop.Lobby, 0, 0, 0.1),
  office_glass: look(1.5, 0.97, 0.94, 0, Win.Curtain, Shop.Lobby, 0, 0, 0),
  parking: look(8.6, 0.95, 0.56, 0.25, Win.Deck, Shop.Ramp, 0, 0, 0),
  hospital: look(2.9, 0.6, 0.46, 0.12, Win.Ribbon, Shop.Lobby, 0, 0, 0.1),
  garden_flats: look(3.4, 0.42, 0.5, 0.08, Win.Slider, Shop.Same, 0, 0.5, 0.35),
  new_flats: look(3.2, 0.52, 0.66, -0.05, Win.Fixed, Shop.Plate, 0, 0.3, 0.12),
  church: look(3.6, 0.3, 0.62, 0.1, Win.Stained, Shop.Same, S | Style.Arches, 0.3, 0.1),
  bigbox: look(6.0, 0.5, 0.4, 0, Win.None, Shop.Box, 0, 0, 1),
  strip: look(3.4, 0.8, 0.6, -0.1, Win.Fixed, Shop.Plate, 0, 0.5, 0.9),
  tiltup: look(7.6, 0.2, 0.1, 0, Win.None, Shop.Dock, 0, 0, 1),
  metalshed: look(6.0, 0.24, 0.2, 0.6, Win.None, Shop.Dock, 0, 0.1, 1),
  factory: look(4.6, 0.78, 0.6, 0.1, Win.Steel, Shop.Doors, S | Style.Piers, 0, 0.1),
  school: look(3.0, 0.78, 0.56, 0.12, Win.Ribbon, Shop.Same, S, 0.3, 0.1),
  civic: look(3.2, 0.44, 0.6, 0.05, Win.Fixed, Shop.Lobby, S | Style.Cornice, 0, 0.15),
  tank: look(6, 0, 0, 0, Win.None, Shop.Same, 0, 0, 1),
  canopy: look(6, 0, 0, 0, Win.None, Shop.Same, 0, 0, 1),
  hotel: look(3.7, 0.46, 0.52, 0.05, Win.Fixed, Shop.Lobby, 0, 0.2, 0.1),
  tower_flats: look(3.3, 0.6, 0.56, 0.05, Win.Slider, Shop.Lobby, 0, 0, 0.05),
  villa: look(3.4, 0.34, 0.54, 0.08, Win.Sash6, Shop.Same, SL | Style.Shutters, 0.55, 0.25),
}

/**
 * Buildings of one kind are not copies of each other. These are other habits seen in the same streets, as changes to the
 * usual look; a building takes one of them, or the usual look, by its own number.
 */
const OTHERS: Partial<Record<KindName, readonly Partial<Look>[]>> = {
  cottage: [{ window: Win.Sash, win: [0.34, 0.5] }, { bay: 2.7, window: Win.Sash2, win: [0.36, 0.52] }],
  shotgun: [{ window: Win.Sash2 }, { window: Win.Sash6, win: [0.32, 0.48] }],
  bungalow: [{ window: Win.Sash6 }, { window: Win.Casement, win: [0.42, 0.46] }, { bay: 3.4, win: [0.32, 0.5] }],
  foursquare: [{ window: Win.Sash6 }, { bay: 2.9, win: [0.36, 0.52] }],
  tudor: [{ window: Win.Sash6, win: [0.32, 0.52] }],
  ranch: [{ window: Win.Slider, win: [0.4, 0.34], lift: 0.36 }, { bay: 3.2, window: Win.Sash, win: [0.32, 0.48], lift: 0.14 }, { bay: 3.4, window: Win.Sash6, win: [0.32, 0.46], lift: 0.16 }],
  suburb: [{ window: Win.Sash, win: [0.36, 0.5] }, { bay: 4, window: Win.Picture, win: [0.4, 0.48] }],
  harbor: [{ window: Win.Sash }, { bay: 2.6, win: [0.38, 0.62] }, { window: Win.Sash2 }],
  loft: [
    { bay: 3.9, window: Win.Steel, win: [0.64, 0.56] }, { bay: 2.8, win: [0.4, 0.6], style: SL | Style.Cornice | Style.Arches }, { bay: 3.6, window: Win.Sash, win: [0.5, 0.52] },
    { bay: 4.4, window: Win.Loft, win: [0.58, 0.54], style: SL | Style.Cornice | Style.Piers },
  ],
  mainstreet: [
    { bay: 3.6, window: Win.Loft, win: [0.64, 0.5] }, { bay: 2, win: [0.44, 0.64], style: SL | Style.Cornice | Style.Arches }, { bay: 2.7, window: Win.Sash, win: [0.42, 0.54] },
    { bay: 2.9, window: Win.Fixed, win: [0.6, 0.5], style: S }, { bay: 2.2, window: Win.Sash6, win: [0.46, 0.56] },
  ],
  office_early: [{ bay: 2.3, window: Win.Sash, win: [0.46, 0.56] }, { bay: 2.7, window: Win.Sash2, win: [0.44, 0.58] }, { bay: 3.2, window: Win.Fixed, win: [0.54, 0.54] }],
  office_mid: [{ bay: 1.8, window: Win.Fixed, win: [0.6, 0.62], lift: 0.05 }, { bay: 1.5, window: Win.Slit, win: [0.44, 0.9], lift: 0 }, { bay: 3.4, win: [0.88, 0.44] }],
  office_glass: [{ win: [0.97, 0.58] }, { bay: 1.25 }, { bay: 3, win: [0.97, 0.66] }],
  hospital: [{ bay: 3.6, window: Win.Fixed, win: [0.46, 0.5] }, { bay: 2.2, window: Win.Fixed, win: [0.6, 0.56] }, { bay: 3.6, win: [0.92, 0.42] }],
  garden_flats: [{ bay: 3.9, win: [0.36, 0.46] }, { bay: 3, window: Win.Sash, win: [0.36, 0.5] }, { bay: 3.2, window: Win.Sash6, win: [0.34, 0.5] }],
  new_flats: [{ bay: 3.8, win: [0.46, 0.62] }, { window: Win.Slider, win: [0.5, 0.6] }, { bay: 2.8, window: Win.Sash, win: [0.44, 0.56] }],
  church: [{ bay: 4.4, win: [0.2, 0.7] }, { bay: 3, window: Win.Sash6, win: [0.34, 0.62] }],
  strip: [{ bay: 4.2 }, { bay: 2.8, win: [0.72, 0.6] }],
  factory: [{ bay: 6, win: [0.82, 0.5] }, { bay: 3.4, window: Win.Sash2, win: [0.42, 0.54], style: SL | Style.Arches }, { bay: 3.6, win: [0.62, 0.6] }],
  school: [{ bay: 3.2, window: Win.Fixed, win: [0.62, 0.56] }, { bay: 2.2, window: Win.Sash6, win: [0.52, 0.58] }],
  civic: [{ bay: 2.8, window: Win.Sash6, win: [0.4, 0.6] }, { bay: 2, window: Win.Slit, win: [0.4, 0.84] }],
  hotel: [{ bay: 4, window: Win.Slider, win: [0.42, 0.46] }, { bay: 3.4, win: [0.54, 0.56] }],
  tower_flats: [{ window: Win.Fixed, win: [0.5, 0.52] }, { bay: 4, window: Win.Ribbon, win: [0.8, 0.48] }],
  villa: [{ window: Win.Sash }, { bay: 3.8, win: [0.32, 0.52], style: SL }],
} // prettier-ignore
const HABITS: readonly (readonly Look[])[] = KINDS.map((k) => [LOOKS[k], ...(OTHERS[k] ?? []).map((o) => ({ ...LOOKS[k], ...o }))])

/** The look of one building; `pick` is its own number from 0 to 1. The usual look is twice as common as each other one. */
export function lookOf(kind: number, pick: number): Look {
  const list = HABITS[kind]!
  return list[Math.max(0, Math.floor(pick * (list.length + 1)) - 1)]!
}
export const kindIndex = (k: KindName): number => KINDS.indexOf(k)

const HOUSES = new Set<KindName>(['cottage', 'shotgun', 'bungalow', 'foursquare', 'tudor', 'ranch', 'suburb', 'harbor', 'trailer', 'villa'])
export const isHouse = (kind: number): boolean => HOUSES.has(KINDS[kind]!)

/** Words for people, by use and kind. */
export const USES = ['House', 'Offices', 'Shop', 'Warehouse', 'Public building', 'Hotel', 'Hospital', 'Church', 'Apartments', 'Garage', 'School', 'Empty building']
/** Styles of houses as the National Register nominations call them, in words for a caption. */
export const STYLE_WORDS: Record<string, string> = {
  'Craftsman bungalow': 'Craftsman bungalow',
  'Airplane bungalow': 'Airplane bungalow',
  'Minimal Traditional': 'Minimal Traditional cottage',
  'Colonial Revival': 'Colonial Revival house',
  'Queen Anne': 'Queen Anne house',
  'Classical Revival': 'Classical Revival house',
  'Gothic Revival': 'Gothic Revival house',
  Italianate: 'Italianate house',
  Prairie: 'Prairie house',
  Spanish: 'Spanish Revival house',
  French: 'French Revival house',
  Contemporary: 'Contemporary house',
}
export const KIND_WORDS: Partial<Record<KindName, string>> = {
  shotgun: 'Shotgun house',
  bungalow: 'Bungalow',
  foursquare: 'Foursquare house',
  tudor: 'Tudor cottage',
  ranch: 'Ranch house',
  cottage: 'Cottage',
  shed: 'Shed or garage',
  loft: 'Warehouse loft',
  parking: 'Parking garage',
  tank: 'Storage tank',
  canopy: 'Canopy',
  bigbox: 'Large store',
  factory: 'Factory',
  trailer: 'Mobile home',
}
