/**
 * Stalls on the open upper deck of the car park in front of the passenger terminal, for the cars of world/traffic. The rows
 * are those that pipeline/models/air/terminal.py paints on the deck.
 */

/** Two blocks of rows, near the terminal and far from it: north of their first and last line, stalls in each row. */
const BLOCKS = [
  [-11083, -11004.5, 30],
  [-10991.5, -10920, 27],
] as const
/** East of the heads of each row, and on which side of them the cars stand; the last two only fit into the near block. */
const ROWS = [7073, 7091.6, 7110.4, 7181.6, 7200.6, 7219.4].flatMap((x) => [[x, -1] as const, [x, 1] as const]).concat([
  [7045.6, -1],
  [7050, 1],
  [7242.6, -1],
  [7247, 1],
  [7170.3, -1],
  [7125, 1],
  [7269.2, -1],
])
const ONLY_NEAR = 2
const DEEP = 5.2

/** The deck falls a metre from the terminal to its far end. */
const height = (north: number): number => (north < -11000 ? 37.988 + ((-11000 - north) / 90) * 0.67 : 37.988 - ((north + 11000) / 90) * 0.38)

/** Five numbers for each stall: east, up and minus north of its middle, heading of the car, how far it is from the doors (0 to 1). */
export function deckStalls(): Float32Array {
  const out: number[] = []
  BLOCKS.forEach(([n0, n1, count], block) => {
    for (const [x, side] of block ? ROWS.slice(0, -ONLY_NEAR) : ROWS)
      for (let i = 0; i < count; i++) {
        const north = n0 + ((n1 - n0) * (i + 0.5)) / count
        out.push(x + (side * DEEP) / 2, height(north), -north, side < 0 ? Math.PI / 2 : 1.5 * Math.PI, (north + 11083) / 163)
      }
  })
  return new Float32Array(out)
}
