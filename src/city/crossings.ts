/**
 * Lines on the river bridges that others move along: road lanes, railroad tracks, footpaths and the tram, each with its
 * height, and how much room there is between the river and the steel.
 */
import data from './crossings.json'
import type { Basis, Spot } from './types'

export type BridgeId = 'hernando_de_soto' | 'harahan' | 'frisco' | 'memphis_arkansas' | 'mud_island'

export interface BridgeFacts {
  id: BridgeId
  name: string
  /** What people here call it. */
  known?: string
  /** Date of the opening, or the year alone. */
  opened: string
  /** Left out where no source names one. */
  engineer?: string
  carries: string
  /** One more thing worth knowing. */
  story: string
}

export const BRIDGES: Readonly<Record<BridgeId, BridgeFacts>> = {
  hernando_de_soto: { id: 'hernando_de_soto', name: 'Hernando de Soto Bridge', known: 'the M bridge', opened: '1973-08-02', carries: 'Interstate 40, six lanes', story: 'Strengthened from 2000 to 2015 to stand through an earthquake of magnitude 7.7.' },
  harahan: { id: 'harahan', name: 'Harahan Bridge', opened: '1916-07-14', engineer: 'Ralph Modjeski', carries: 'two Union Pacific tracks and, since October 22, 2016, the walkway of Big River Crossing', story: 'Before 1949 cars crossed as well, on roadways hung outside the trusses.' },
  frisco: { id: 'frisco', name: 'Frisco Bridge', opened: '1892-05-12', engineer: 'George S. Morison', carries: 'one BNSF track', story: 'The first bridge over the lower Mississippi.' },
  memphis_arkansas: { id: 'memphis_arkansas', name: 'Memphis & Arkansas Bridge', known: 'the Old Bridge', opened: '1949-12-17', engineer: 'Modjeski and Masters', carries: 'Interstate 55, four lanes', story: 'It took the cars off the Harahan next door. Its own replacement, Kings\' Crossing, is being designed: a cable-stayed bridge with a main span of 1,412 feet.' },
  mud_island: { id: 'mud_island', name: 'Mud Island bridge', opened: '1982-07-03', carries: 'a footbridge with a suspended tram under it, closed since July 2018', story: 'The two cars hung on one cable and passed each other in the middle.' },
}

/** A line of points in the direction of travel. */
export interface Line {
  id: string
  bridge: BridgeId
  points: readonly Spot[]
}

export interface Lane extends Line {
  road: 'I-40' | 'I-55'
  direction: string
  kind: 'through' | 'exit' | 'entrance'
  /** Metres. */
  width: number
  mph: number
  /** Lanes that begin where this one ends; none where the road leaves the bridge. */
  next: string[]
  /** This lane parts from the side of another, so many metres along it. */
  leaves?: Fork
  /** This lane ends by merging into the side of another, so many metres along it. */
  joins?: Fork
}

export interface Fork {
  id: string
  metres: number
}

export interface Track extends Line {
  railroad: string
}

export interface Path extends Line {
  width: number
}

/** The room between two piers. */
export interface Span {
  bridge: BridgeId
  name: string
  from: readonly [east: number, north: number]
  to: readonly [east: number, north: number]
  /** Lowest steel above the zero of the Memphis gauge, metres. */
  low: number
  /** Whether tows use it. */
  channel: boolean
  /** The main channel in the Coast Guard's Light List of 2024: number, feet above the zero of the gauge, feet from pier to pier. */
  official?: { entry: number; feet: number; wide: number }
  /** How the height was found. */
  basis: string
}

// The file is written by the pipeline and checked in tests/bridges.test.ts
const file = data as unknown as { lanes: Lane[]; tracks: Track[]; paths: Path[]; trams: Line[]; spans: Span[] }

/** Road lanes of Interstate 40 and 55 with their ramps. */
export const lanes = (bridge?: BridgeId): readonly Lane[] => (bridge ? file.lanes.filter((l) => l.bridge === bridge) : file.lanes)
/** Top of rail from Memphis to Arkansas. */
export const tracks = (bridge?: BridgeId): readonly Track[] => (bridge ? file.tracks.filter((l) => l.bridge === bridge) : file.tracks)
/** Big River Crossing on the Harahan Bridge and the walkway to Mud Island. */
export const paths = (): readonly Path[] => file.paths
/** The two beams of the tram below the walkway to Mud Island, at half their height. They run on into both stations. */
export const trams = (): readonly Line[] => file.trams
export const spans = (bridge?: BridgeId): readonly Span[] => (bridge ? file.spans.filter((s) => s.bridge === bridge) : file.spans)

const lengths = new WeakMap<Line, Float64Array>()
/** Metres from the start to each point. */
function measure(line: Line): Float64Array {
  let d = lengths.get(line)
  if (!d) {
    d = new Float64Array(line.points.length)
    for (let i = 1; i < d.length; i++) {
      const a = line.points[i - 1]!
      const b = line.points[i]!
      d[i] = d[i - 1]! + Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2])
    }
    lengths.set(line, d)
  }
  return d
}

export const lengthOf = (line: Line): number => measure(line)[line.points.length - 1]!

export interface Place {
  east: number
  north: number
  up: number
  /** Radians clockwise from north. */
  heading: number
  /** Rise over run, positive uphill. */
  slope: number
}

/** The place `metres` along a line, with the direction of travel. Fills and returns `out` when given one. */
export function placeOn(line: Line, metres: number, out: Place = { east: 0, north: 0, up: 0, heading: 0, slope: 0 }): Place {
  const d = measure(line)
  let lo = 0
  let hi = d.length - 1
  while (hi - lo > 1) {
    const m = (lo + hi) >> 1
    if (d[m]! <= metres) lo = m
    else hi = m
  }
  const a = line.points[lo]!
  const b = line.points[hi]!
  const k = Math.min(1, Math.max(0, (metres - d[lo]!) / (d[hi]! - d[lo]!)))
  const e = b[0] - a[0]
  const n = b[1] - a[1]
  out.east = a[0] + e * k
  out.north = a[1] + n * k
  out.up = a[2] + (b[2] - a[2]) * k
  out.heading = Math.atan2(e, n)
  out.slope = (b[2] - a[2]) / Math.hypot(e, n)
  return out
}

/** A line with the room beside it that still is deck, metres, and the box around both. */
interface Strip {
  points: readonly Spot[]
  half: number
  /** From the line down to the floor. */
  drop: number
  west: number
  south: number
  east: number
  north: number
}

let decks: Strip[] | null = null
let footways: Strip[] | null = null
const strip = (line: Line, half: number, drop = 0): Strip => {
  const e = line.points.map((p) => p[0])
  const n = line.points.map((p) => p[1])
  return { points: line.points, half, drop, west: Math.min(...e) - half, south: Math.min(...n) - half, east: Math.max(...e) + half, north: Math.max(...n) + half }
}

/** The highest of the strips at a place that is not above `from`, or null. */
function highest(strips: readonly Strip[], east: number, north: number, from: number): number | null {
  let best = -Infinity
  for (const s of strips) {
    if (east < s.west || east > s.east || north < s.south || north > s.north) continue
    let near = s.half
    let height = -Infinity
    for (let i = 1; i < s.points.length; i++) {
      const a = s.points[i - 1]!
      const b = s.points[i]!
      const x = b[0] - a[0]
      const y = b[1] - a[1]
      const long = x * x + y * y
      if (long === 0) continue
      const k = ((east - a[0]) * x + (north - a[1]) * y) / long
      // A deck ends where its line does, it is not round there
      if ((k < 0 && i === 1) || (k > 1 && i === s.points.length - 1)) continue
      const t = Math.min(1, Math.max(0, k))
      const off = Math.hypot(east - a[0] - x * t, north - a[1] - y * t)
      const h = a[2] + (b[2] - a[2]) * t - s.drop
      // The ramp in Arkansas winds below the bridge it comes from: the higher of two parts counts, and in it the nearest point
      if (off > s.half || h > from || h < height - 1 || (h < height + 1 && off > near)) continue
      near = off
      height = h
    }
    if (height > best) best = height
  }
  return best > -Infinity ? best : null
}

/**
 * Height of the bridge deck at a place, or null beside the bridges. Where several lie above each other it is the
 * highest that is not above `from`: whoever stands on a road or below a bridge passes the height of the eyes.
 */
export function deckAt(east: number, north: number, from = Infinity): number | null {
  // Shoulders reach about three metres beyond the outer lanes, the floor of an open railroad deck a step beyond the ties
  decks ??= [...file.lanes.map((l) => strip(l, l.width / 2 + 3)), ...file.tracks.map((t) => strip(t, 1.9, 0.17)), ...file.paths.map((p) => strip(p, p.width / 2 + 0.05))]
  return highest(decks, east, north, from)
}

/** The same for people on foot: Big River Crossing and the walkway to Mud Island, as near to the railings as one can walk. */
export function footAt(east: number, north: number, from = Infinity): number | null {
  footways ??= file.paths.map((p) => strip(p, p.width / 2 - 0.3))
  return highest(footways, east, north, from)
}

export interface Clearance {
  span: Span
  /** Metres between the river and the lowest steel now, as measured. */
  metres: number
  feet: number
  /** What a pilot reckons with: the Coast Guard's figure for the main channel less the stage, feet. */
  official: number | null
  basis: Basis
}

/**
 * Room under each span at the present stage. `level` gives the height of the river surface at a place, normally
 * `(east, north) => river.levelAt(east, north)`, because the surface falls on its way past the four bridges.
 */
export function clearances(level: (east: number, north: number) => number, bridge?: BridgeId): Clearance[] {
  return spans(bridge).map((span) => {
    const river = level((span.from[0] + span.to[0]) / 2, (span.from[1] + span.to[1]) / 2)
    const metres = span.low - river
    return { span, metres, feet: metres / 0.3048, official: span.official ? span.official.feet - river / 0.3048 : null, basis: 'reconstructed' }
  })
}

/** The main channel of a bridge, or its tightest span where the Coast Guard names none: what a pilot has to know. */
export function clearanceOf(bridge: BridgeId, level: (east: number, north: number) => number): Clearance {
  const all = clearances(level, bridge)
  const main = all.filter((c) => c.official !== null)
  return (main.length ? main : all).reduce((a, b) => (b.metres < a.metres ? b : a))
}
