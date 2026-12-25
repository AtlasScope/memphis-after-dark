/** The city's shared state: levers, channels, and which channel the visitor is listening to. */
import type { Channel, ChannelId, Happening } from './types'
import { DEFAULT_LEVERS, type Levers } from './levers'
import { usualStage } from './stage'

export class City {
  readonly levers: Levers = { ...DEFAULT_LEVERS }
  readonly channels = new Map<ChannelId, Channel>()
  /** The one channel shown alone, or null for the whole mix. */
  solo: ChannelId | null = null
  readonly muted = new Set<ChannelId>()
  /** Fader positions, 0..1.5, for sound and emphasis. */
  readonly faders: Record<ChannelId, number> = { river: 1, rail: 1, road: 1, runway: 1, power: 1, rhythm: 1 }
  /** Where happenings come from that belong to no single channel, such as those in the sky. */
  readonly others: ((from: number, to: number) => Happening[])[] = []
  /** Goes up whenever a lever, fader, solo or mute changes. */
  version = 0
  private listeners: (() => void)[] = []
  private silent = new Set<string>()

  add(channel: Channel): void {
    this.channels.set(channel.id, channel)
    this.touch()
  }

  set(change: Partial<Levers>): void {
    Object.assign(this.levers, change)
    this.touch()
  }

  setSolo(id: ChannelId | null): void {
    this.solo = id
    this.touch()
  }

  setMuted(id: ChannelId, muted: boolean): void {
    if (muted) this.muted.add(id)
    else this.muted.delete(id)
    this.touch()
  }

  setFader(id: ChannelId, value: number): void {
    this.faders[id] = value
    this.touch()
  }

  /** Loudness of a channel in the mix, after solo, mute and fader. */
  gain(id: ChannelId): number {
    if (this.solo) return this.solo === id ? this.faders[id] : 0
    return this.muted.has(id) ? 0 : this.faders[id]
  }

  /** Whether a channel's moving things should be drawn at all. */
  visible(id: ChannelId): boolean {
    return this.solo === id || !this.muted.has(id)
  }

  /** River stage in feet at a moment. */
  stageFt(ms: number): number {
    return this.levers.stage ?? usualStage(ms)
  }

  happenings(from: number, to: number): Happening[] {
    const out: Happening[] = []
    const ask = (who: string, answer: () => Happening[]): void => {
      try {
        out.push(...answer())
      } catch (e) {
        // The others still have something to tell.
        if (!this.silent.has(who)) console.error(`${who} has no happenings to tell`, e)
        this.silent.add(who)
      }
    }
    for (const c of this.channels.values()) ask(c.id, () => c.happenings?.(from, to) ?? [])
    for (const [i, f] of this.others.entries()) ask(`source ${i + 1}`, () => f(from, to))
    return out.sort((a, b) => a.ms - b.ms)
  }

  onChange(f: () => void): () => void {
    this.listeners.push(f)
    return () => {
      this.listeners = this.listeners.filter((g) => g !== f)
    }
  }

  private touch(): void {
    this.version++
    for (const f of this.listeners) f()
  }
}
