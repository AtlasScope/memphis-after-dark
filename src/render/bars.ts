/** Straight bars of towers, poles and yards as pipeline/grid.py writes them; for the page and for its worker. */

/** Twelve numbers a bar: both ends with their radius, material, level, solidity, turn of the sides. */
export type Bars = Float32Array
export const BAR = 12

/** Materials the page has to tell apart; all of them stand in chunks/wire_table.glsl. The sixteenth bit means flat sides. */
export const MESH = 9
export const LACE = 10
export const STUFF = 15
