/** What the sound engine offers. It stays silent until the visitor turns it on. */
import type { ChannelId } from '../city/types'
import type { Frame } from '../world/World'

export interface SoundEngine {
  /** True from the moment the visitor asks for sound until they turn it off. */
  readonly on: boolean
  /** 0..1. */
  readonly volume: number
  /** 0 is the place alone, 1 the band alone. */
  readonly balance: number
  /** Must be called from a click, tap or key press: browsers insist on it. */
  start(): Promise<void>
  stop(): void
  /** 0..1. */
  setVolume(v: number): void
  /** Crossfades between the sound of the place (0) and the city playing itself (1). */
  setBalance(v: number): void
  /** How loud a channel is right now, 0..1, for a meter on its strip. 0 while the sound is off. */
  level(id: ChannelId): number
  /** Follows the camera, the clock and the mix. Cheap when off. */
  update(frame: Frame): void
}

/** The instrument each channel plays and what in the city moves it. */
export const PARTS: Readonly<Record<ChannelId, { instrument: string; plays: string }>> = {
  river: { instrument: 'Bass', plays: 'The river stage sets the key. A passing tow makes the line walk.' },
  rail: { instrument: 'Snare and brushes', plays: 'A train on the old bridges brings in the train beat.' },
  road: { instrument: 'Hi-hat and shaker', plays: 'Traffic decides how often they are struck.' },
  runway: { instrument: 'Vibraphone', plays: 'Each aircraft plays a note as it passes a height on the way up or down.' },
  power: { instrument: 'Organ', plays: 'The drawbars open with the load. It runs down when the power fails.' },
  rhythm: { instrument: 'Guitar', plays: 'The fuller Beale Street is, the more it has to say.' },
}
