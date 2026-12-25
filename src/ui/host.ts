/** What the interface needs from the application around it. The lab page used for design work provides a stand-in. */
import type { Ray, Vector3 } from 'three'
import type { Live } from '../app/live'
import type { Session } from '../app/Session'
import type { SoundEngine } from '../sound/types'
import type { Tier } from '../render/quality'
import type { Pick } from '../world/World'

export interface Host {
  readonly session: Session
  readonly sound: SoundEngine
  readonly canvas: HTMLCanvasElement
  /** Address of the folder with the city's data. */
  readonly data: string
  /** Where a point of the city is on the page, or null when it is behind the camera. */
  project(p: Vector3): { x: number; y: number } | null
  /** What the pointer is on; a finger is allowed to miss by a little more. */
  pick(ray: Ray, touch: boolean): Pick | null
  /** Where a ray meets dry ground, for standing there. */
  ground(ray: Ray): { east: number; north: number } | null
  /** Whether somebody could stand at a place without getting wet. */
  dry(east: number, north: number): boolean
  /** Whether a landmark has been modelled at a spot. */
  modelled(east: number, north: number): boolean
  /** 0 in full daylight, 1 at night: how dark the picture behind the lettering is. */
  darkness(): number
  /** Draws the current view once more, finer if asked, and hands over a PNG. */
  photo(o: { scale: number; caption: boolean }): Promise<void>
  /** Address of exactly this view and moment. */
  link(): string
  /** Asks the public services how river and weather stand at this minute. Only ever on a visitor's request. */
  ask(): Promise<Live>
  readonly quality: {
    readonly tier: Tier
    /** True when the visitor chose the tier; otherwise it was guessed and adapts. */
    readonly chosen: boolean
    choose(tier: Tier | null): void
  }
  /** Reduced motion: from the system, or switched on in the settings. */
  calm: boolean
}
