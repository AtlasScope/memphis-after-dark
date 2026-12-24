/**
 * Sizes of the aircraft and where their lights sit, in metres: distances run aft from the nose, heights from the
 * wheels. Freighter outlines are measured from aerial photographs, the rest follow the FAA aircraft tables.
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
  b763: jet(55, 28.4, 23.8, [34.5, 6.6], [55, 6.3], [4.65, 2.52], 16, [3, 21.6, 3.3], 600000),
  b752: jet(47.3, 24, 19, [29.2, 6], [47.2, 5.6], [4.7, 1.9], 13.7, [2.4, 19.8, 3.4], 600000),
  b77l: jet(63.7, 33.4, 32.3, [44, 8.4], [63.6, 7.4], [5.4, 3.1], 18.7, [3.7, 24.6, 3.6], 700000, { beat: 1.2 }),
  a306: jet(54.1, 26.3, 22.4, [31.6, 6.4], [54, 6.7], [5.1, 2.82], 16.7, [3.3, 20.6, 3.4], 600000, { beat: 1.2 }),
  md11: jet(61.6, 34.3, 25.9, [43, 7.2], [58, 9.6], [5.2, 3.01], 17.9, [3.4, 26.4, 3.4], 600000, { beat: 1.2 }),
  b744: jet(70.7, 32, 30, [44, 9], [70.6, 8.6], [5.6, 3.25], 19.6, [3.9, 23.5, 3.9], 600000),
  b738: jet(39.5, 19.6, 17.2, [23.4, 5.4], [39.4, 5.4], [3.5, 1.9], 12.6, [2.1, 14.4, 2.2], 480000),
  a320: jet(37.6, 17.7, 17, [21.8, 5.4], [37.5, 5.6], [3.6, 2], 12.1, [2.2, 13.4, 2.2], 480000, { burst: 2, beat: 1.25 }),
  b712: jet(37.8, 20.2, 14.2, [24.4, 3.6], [35.6, 5.2], [3.2, 1.67], 9.1, [1.9, 16.8, 1.8], 420000),
  e75l: jet(31.7, 14.6, 14.3, [18.8, 4.6], [31.6, 4.7], [3.4, 1.52], 9.9, [1.8, 11.6, 2], 400000),
  crj9: jet(36.2, 20.5, 12.4, [25.8, 3], [34.6, 4], [2.6, 1.35], 7.6, [1.5, 17.6, 1.5], 340000, { beat: 1.2 }),
  at72: jet(27.2, 12.6, 13.5, [12.2, 5.2], [27, 4], [2.5, 1.43], 7.7, [1.5, 12, 1.2], 300000, { beat: 1.2 }),
  c408: jet(16.8, 8, 11, [6.8, 3.7], [16.6, 3], [1.9, 1.05], 6.3, [6.4, 6.2, 3.3], 160000, { beat: 1.2 }),
  c208: jet(12.7, 4.9, 7.9, [4.3, 3], [12.4, 1.9], [1.6, 0.85], 4.7, [5.4, 3.7, 2.7], 120000, { beat: 1.2 }),
  c17: jet(53, 22.5, 25.9, [33, 6.2], [51, 7], [4.4, 3.4], 16.8, [4.2, 19, 4], 500000),
  c680: jet(21, 9.5, 10.5, [13.6, 2.3], [20.6, 3.2], [1.7, 0.95], 5.6, [1.4, 9, 1.1], 250000, { beat: 1.2 }),
  b350: jet(14.2, 5.6, 8.8, [6.4, 2.2], [13.6, 1.9], [1.7, 0.8], 4.4, [1.2, 5.2, 1.2], 150000, { beat: 1.2 }),
  be58: jet(9.1, 3.4, 5.8, [3.6, 1.7], [8.6, 1.4], [1.4, 0.62], 3, [4.2, 3, 1.4], 90000, { beat: 1.2 }),
  pa28: jet(7.3, 2.6, 5, [3, 1.5], [6.9, 1.2], [1.2, 0.58], 2.3, [0.1, 0.4, 1.1], 75000, { beat: 1.2 }),
  c172: jet(8.3, 2.4, 5.5, [2.6, 2.4], [8, 1.2], [1.3, 0.55], 2.7, [4.1, 2.2, 2.2], 75000, { beat: 1.2 }),
  ec30: jet(10.7, 3.4, 1.25, [3, 1.3], [10.4, 2], [1.5, 0.95], 3.3, [0.35, 1.1, 0.5], 200000, { beat: 1, disc: 10.7 }),
}

export const shapeOf = (model: string): Shape => SHAPES[model] ?? SHAPES['b738']!
