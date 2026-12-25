/** What the camera rig offers to the rest of the app. Angles are radians unless a name says degrees. */
import type { Ray } from 'three'
import type { ViewSpec } from '../city/types'
import type { Followable } from '../world/World'

export interface CameraPose {
  east: number
  north: number
  /** Height above the river gauge zero, metres. */
  up: number
  /** Clockwise from north. */
  yaw: number
  /** Up is positive. */
  pitch: number
  /** Vertical field of view, degrees. */
  fov: number
}

/**
 * flight: the opening film. free: the visitor has the camera. travel: on the way to a place.
 * follow: riding with something. stand: on foot, eyes 1.65 m above the ground.
 */
export type RigMode = 'flight' | 'free' | 'travel' | 'follow' | 'stand'

export interface TravelOptions {
  /** Real seconds; chosen from the distance when left out. */
  seconds?: number
  /** Arrive at once behind a short fade, as people who prefer reduced motion get. */
  cut?: boolean
}

export interface CameraRig {
  readonly mode: RigMode
  readonly pose: Readonly<CameraPose>
  readonly following: Followable | null
  /** 0..1 progress of the opening film, and whether it can be picked up again where it was left. */
  readonly flight: { progress: number; resumable: boolean }
  /** Places the camera at once. */
  set(pose: CameraPose): void
  /** Moves every frame. `dt` real seconds, `ms` scene time. */
  update(dt: number, ms: number): void
  /** Flies to a view on a smooth arc; resolves true on arrival, false when the visitor took over on the way. */
  travel(view: ViewSpec, o?: TravelOptions): Promise<boolean>
  follow(target: Followable | null): void
  stand(east: number, north: number): void
  startFlight(from?: number): void
  /** Hands the camera to the visitor exactly where it is, keeping its momentum. */
  release(): void
  onMode(f: (mode: RigMode) => void): () => void
}

/** Where a pointer is: on the page in CSS pixels, and as a line into the city. */
export interface Touchpoint {
  /** World space: x east, y up, z south. */
  ray: Ray
  x: number
  y: number
  pointerType: 'mouse' | 'touch' | 'pen'
}

/** What the film asks of the clock. */
export interface Conducting {
  /** Scene time, epoch milliseconds. */
  ms: number
  /** Scene seconds per real second. */
  rate: number
}

/** The part of the clock the film needs. */
export interface Conducted {
  ms: number
  rate: number
  playing: boolean
  onChange(f: () => void): () => void
}

/** The rest of what the real rig can do, for the code that wires it to the clock and the pointer. */
export interface LiveRig extends CameraRig {
  /** Cut through a short fade instead of flying, for people who prefer reduced motion. */
  calm: boolean
  /** Keys and gestures with what they do, for the interface to show. Keys are parted by two spaces. */
  readonly help: readonly (readonly [keys: string, does: string])[]
  /** Time and speed the clock should take now, or null while the clock is the visitor's. Read it after `update`. */
  readonly conducting: Conducting | null
  /** Lets the film set this clock from within `update`, until anybody else changes it. */
  conduct(clock: Conducted): () => void
  /** The visitor has set the clock: a running film goes on, but leaves the time alone. */
  freeClock(): void
  /** Whether the camera sits beside the thing it rides with or comes after it; null when it rides with nothing. */
  readonly beside: boolean | null
  /** Changes the seat, as a double click does. */
  sit(beside: boolean): void
  /** Lands on foot, facing a point if one is given, otherwise along the street. */
  stand(east: number, north: number, facing?: readonly [east: number, north: number]): void
  /** A click or tap that was not a drag. */
  onTap(f: (at: Touchpoint) => void): () => void
  /** The mouse moved over the picture, at most twenty times a second; null when it left. */
  onHover(f: (at: Touchpoint | null) => void): () => void
  /** Where a world-space ray first meets ground or water. */
  ground(ray: Ray): { east: number; north: number; up: number } | null
  dispose(): void
}
