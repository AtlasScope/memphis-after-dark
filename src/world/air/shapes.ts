/**
 * Sizes of the aircraft and where their lights sit, in metres: distances run aft from the nose, heights from the
 * wheels. The jets follow the makers' airport planning manuals, the rest the FAA aircraft tables.
 */
export interface Shape {
  length: number
  /** Nose to main gear. */
  gear: number
  halfSpan: number
  /** Wing tip: distance aft and height in flight. */
  tip: readonly [number, number]
  /** Tail light: distance aft and height. */
  tail: readonly [number, number]
  /** Fuselage: height of its axis and its radius. */
  body: readonly [number, number]
  /** Top of the fin. */
  fin: number
  /** Landing lamps: aside (both sides), aft, up, candela each. */
  lamps: readonly (readonly [number, number, number, number])[]
  /** Flashes of the white strobes in one burst. */
  burst: 1 | 2
  /** Seconds between bursts; divides eight hours, the span of the shared clock. */
  beat: number
  /** Metres between blade tips, for propellers and rotors. */
  disc?: number
}

const jet = (length: number, gear: number, halfSpan: number, tip: [number, number], tail: [number, number], body: [number, number], fin: number, root: [number, number, number], power: number, more: Partial<Shape> = {}): Shape => ({
  length,
  gear,
  halfSpan,
  tip,
  tail,
  body,
  fin,
  lamps: [
    [root[0], root[1], root[2], power],
    [0.35, gear * 0.2, 1.6, power * 0.72],
  ],
  burst: 1,
  beat: 1.125,
  ...more,
})

export const SHAPES: Record<string, Shape> = {
  b763: jet(54.9, 27.31, 23.8, [34.4, 6.6], [53.7, 5.4], [4.62, 2.6], 15.8, [3.45, 19.4, 3], 600000),
  b752: jet(47.3, 24.18, 19, [27.9, 6], [47.1, 5.1], [4.35, 1.95], 13.5, [2.45, 18.5, 3], 600000),
  b77l: jet(63.7, 31.78, 32.4, [43.4, 9.3], [63, 6.7], [5.52, 3.1], 18.5, [3.65, 22, 3.4], 700000, { beat: 1.2 }),
  a306: jet(54.1, 25.27, 22.4, [29.2, 7], [53.7, 6.8], [4.95, 2.82], 15.8, [3.35, 18.5, 3.1], 600000, { beat: 1.2 }),
  md11: jet(61.6, 33.1, 25.9, [42, 6.3], [58.8, 6.7], [5.3, 3.01], 18, [3.55, 24.2, 3.2], 600000, { beat: 1.2 }),
  b744: jet(70.7, 33.35, 31.3, [46.3, 7.8], [68.6, 8.6], [5.75, 3.44], 19.5, [3.9, 21.7, 3.5], 600000),
  b738: jet(39.5, 19.69, 17.1, [23.8, 4.7], [38, 4.6], [3.36, 1.94], 12.5, [2.1, 15.2, 2.2], 480000),
  a320: jet(37.6, 17.71, 17.1, [21, 4.7], [37.5, 5], [3.82, 2.02], 11.8, [2.2, 13, 2.45], 480000, { burst: 2, beat: 1.25 }),
  b712: jet(37.8, 19.9, 14.2, [23, 3.1], [34.4, 3.5], [2.95, 1.74], 8.9, [1.9, 16.3, 1.6], 420000),
  e75l: jet(31.7, 15.53, 14.2, [18.8, 4], [31.7, 3.95], [3.05, 1.59], 9.9, [1.8, 12.3, 1.95], 400000),
  crj9: jet(36.2, 19.5, 12.2, [22.4, 2.75], [35.1, 6.6], [2.7, 1.34], 7.1, [1.5, 15.9, 1.6], 340000, { beat: 1.2 }),
  at72: jet(27.2, 12.6, 13.5, [12.2, 5.2], [27, 4], [2.5, 1.43], 7.7, [1.5, 12, 1.2], 300000, { beat: 1.2 }),
  c408: jet(16.8, 8, 11, [6.8, 3.7], [16.6, 3], [1.9, 1.05], 6.3, [6.4, 6.2, 3.3], 160000, { beat: 1.2 }),
  c208: jet(12.7, 4.9, 7.9, [4.3, 3], [12.4, 1.9], [1.6, 0.85], 4.7, [5.4, 3.7, 2.7], 120000, { beat: 1.2 }),
  c17: jet(53, 22.13, 25.1, [26.8, 5.8], [48.5, 7], [3.92, 3.42], 16.8, [3.6, 15.6, 2.4], 500000),
  c680: jet(21, 9.5, 10.5, [13.6, 2.3], [20.6, 3.2], [1.7, 0.95], 5.6, [1.4, 9, 1.1], 250000, { beat: 1.2 }),
  b350: jet(14.2, 5.6, 8.8, [6.4, 2.2], [13.6, 1.9], [1.7, 0.8], 4.4, [1.2, 5.2, 1.2], 150000, { beat: 1.2 }),
  be58: jet(9.1, 3.4, 5.8, [3.6, 1.7], [8.6, 1.4], [1.4, 0.62], 3, [4.2, 3, 1.4], 90000, { beat: 1.2 }),
  pa28: jet(7.3, 2.6, 5, [3, 1.5], [6.9, 1.2], [1.2, 0.58], 2.3, [0.1, 0.4, 1.1], 75000, { beat: 1.2 }),
  c172: jet(8.3, 2.4, 5.5, [2.6, 2.4], [8, 1.2], [1.3, 0.55], 2.7, [4.1, 2.2, 2.2], 75000, { beat: 1.2 }),
  ec30: jet(10.7, 3.4, 1.25, [3, 1.3], [10.4, 2], [1.5, 0.95], 3.3, [0.35, 1.1, 0.5], 200000, { beat: 1, disc: 10.7 }),
}

/** How far the air bends the wing tips up in flight, as a share of the half span. */
export const bendOf = (model: string, cls: string): number => (model === 'b77l' ? 0.075 : cls === 'ga' ? 0.012 : 0.05)

export const shapeOf = (model: string): Shape => SHAPES[model] ?? SHAPES['b738']!
