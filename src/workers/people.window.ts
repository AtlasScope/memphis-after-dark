/**
 * What the worker hands to the page: where everybody is during half a minute, second by second, and what they do meanwhile.
 * The page only has to draw smooth curves through it, so a frame costs the same whatever people are up to.
 */

import type { AreaId } from '../city/people'

/** Seconds in a window. */
export const WINDOW = 30
/** Points a person has: one before the window, one each second, two after it. */
export const POINTS = WINDOW + 3
/** East, up, south (scene axes), metres walked, heading in radians clockwise from north. */
export const POINT = 5
/** Things somebody can do one after the other within a window. */
export const ACTS = 6
/** Begin in seconds since the window began, lower loop, upper loop, height of the feet above the ground, seconds the loops are shifted. */
export const ACT = 5
/** Size, heaviness, three packed colours, marks (all as in people.vert.glsl), skeleton, order in which people vanish with distance. */
export const LOOK = 8
/** Body, face, hair, a large thing, two small ones. */
export const PARTS = 6
export const NOTHING = 0xffff

export interface PeopleWindow {
  /** Part of the city, and half minutes since 1970. */
  area: AreaId
  index: number
  n: number
  points: Float32Array
  acts: Float32Array
  /** Seconds since the window began at which somebody appears and is gone again, two numbers each. */
  span: Float32Array
  look: Float32Array
  parts: Uint16Array
  /** Chunk of the figure for far away. */
  far: Uint16Array
  /** Number of the person in the crowd, the same in every window. */
  who: Int32Array
  /** 1 for those whose height comes from a coarser survey than the ground that is drawn: the page sets their feet on it. */
  loose: Uint8Array
  /** How many people are out here in truth, where not all of them can be drawn. */
  counted: number
}

export function blankWindow(index: number, room: number, area: AreaId = 'beale'): PeopleWindow {
  return {
    area,
    index,
    n: 0,
    points: new Float32Array(room * POINTS * POINT),
    acts: new Float32Array(room * ACTS * ACT),
    span: new Float32Array(room * 2),
    look: new Float32Array(room * LOOK),
    parts: new Uint16Array(room * PARTS).fill(NOTHING),
    far: new Uint16Array(room),
    who: new Int32Array(room),
    loose: new Uint8Array(room),
    counted: 0,
  }
}

/** The memory behind a window, to be handed over instead of copied. */
export const memory = (w: PeopleWindow): ArrayBuffer[] => [w.points, w.acts, w.span, w.look, w.parts, w.far, w.who, w.loose].map((v) => v.buffer as ArrayBuffer)
