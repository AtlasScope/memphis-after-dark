/** The vocabulary every part of the city shares: six channels, what they report and what they set off. */
export type ChannelId = 'river' | 'rail' | 'road' | 'runway' | 'power' | 'rhythm'
export const CHANNELS: readonly ChannelId[] = ['river', 'rail', 'road', 'runway', 'power', 'rhythm']

/**
 * Where a number or a movement comes from.
 * observed: a dated record. live: read from a public service just now. reconstructed: a past event rebuilt from
 * sources. simulated: computed here from typical patterns.
 */
export type Basis = 'observed' | 'live' | 'reconstructed' | 'simulated'

export interface Reading {
  label: string
  /** Formatted for display, with its unit. */
  value: string
  basis: Basis
  /** One plain sentence: what was counted, or which record this is. */
  note?: string
}

/** East, north and height above the gauge zero, metres. */
export type Spot = readonly [east: number, north: number, up: number]

export interface ViewSpec {
  /** Camera position. */
  from: Spot
  /** Point looked at. */
  to: Spot
  /** Vertical field of view, degrees. */
  fov?: number
}

/** Something that happens at a known moment because of what the city is doing. */
export interface Happening {
  /** Stable: the same moment and levers always give the same id. */
  id: string
  channel: ChannelId
  ms: number
  until?: number
  title: string
  /** The knock-on effect in plain words, with the number behind it. */
  detail: string
  basis: Basis
  /** What set it off, when another channel did. */
  from?: ChannelId
  /** The name to show instead of the channel's, for what belongs to no channel: "Sky". */
  label?: string
  view?: ViewSpec
}

export interface Channel {
  readonly id: ChannelId
  readonly name: string
  /** sRGB hex used by the interface and the lens. */
  readonly color: string
  /** What `activity` measures at 1, e.g. "aircraft movements an hour". */
  readonly unit: string
  /**
   * How busy the system is, 0 to about 1, for the waveform on the timeline. The timeline keeps the answers: a system whose
   * record arrives later adds a new channel object to the city then, and is asked again.
   */
  activity(ms: number): number
  /** The one number that matters now, then up to three more. */
  readings(ms: number): Reading[]
  /** Happenings that start inside [from, to). */
  happenings?(from: number, to: number): Happening[]
}
