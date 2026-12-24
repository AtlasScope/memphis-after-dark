/**
 * How busy each system is along one tape, taken from the simulation itself. Asking a system about 300 moments may
 * take a while, so the work is spread over frames and kept until a lever moves.
 */
import type { Session } from '../app/Session'
import { packLevers } from '../city/levers'
import { CHANNELS, type ChannelId } from '../city/types'
import { momentAt, type TapeDay } from './tapeModel'

/** One sample every five minutes. */
export const COUNT = 289
const KEEP = 72

export class Samples {
  private done = new Map<string, Float32Array>()
  private jobs: { key: string; id: ChannelId; day: TapeDay; at: number; out: Float32Array }[] = []

  constructor(private session: Session) {}

  private key(id: ChannelId, day: TapeDay): string {
    const { scenario, byHand } = this.session
    const l = this.session.leversFor(day.from)
    return [id, this.session.city.channels.get(id)?.unit ?? '', day.from, scenario.id, packLevers({ ...l, ...byHand })].join('|')
  }

  /** The samples of a day; channels still being worked out are missing. */
  get(day: TapeDay): Partial<Record<ChannelId, Float32Array>> {
    const out: Partial<Record<ChannelId, Float32Array>> = {}
    for (const id of CHANNELS) {
      const key = this.key(id, day)
      const hit = this.done.get(key)
      if (hit) {
        out[id] = hit
        this.done.delete(key)
        this.done.set(key, hit)
      } else if (this.session.city.channels.has(id) && !this.jobs.some((j) => j.key === key)) this.jobs.push({ key, id, day, at: 0, out: new Float32Array(COUNT) })
    }
    return out
  }

  /** Forgets work that no longer matters, for instance while a lever is being dragged. */
  drop(): void {
    this.jobs.length = 0
  }

  /** Works for about `budget` milliseconds. True when a channel was finished. */
  work(budget: number): boolean {
    const { city } = this.session
    const end = performance.now() + budget
    let news = false
    while (this.jobs.length && performance.now() < end) {
      const job = this.jobs[0]!
      const channel = city.channels.get(job.id)
      if (!channel) {
        this.jobs.shift()
        continue
      }
      const until = Math.min(COUNT, job.at + 6)
      for (; job.at < until; job.at++) {
        const ms = momentAt(job.day, job.at / (COUNT - 1))
        job.out[job.at] = this.sample(ms, () => channel.activity(ms))
      }
      if (job.at < COUNT) continue
      this.jobs.shift()
      this.done.set(job.key, job.out)
      news = true
      if (this.done.size > KEEP) this.done.delete(this.done.keys().next().value!)
    }
    return news
  }

  /** Asks with the levers as they stand at that moment: on May 11, 2021 the river closes halfway along the tape. */
  private sample(ms: number, ask: () => number): number {
    const { city } = this.session
    const want = this.session.leversFor(ms)
    const have = { ...city.levers }
    const swap = packLevers(want) !== packLevers(have)
    if (swap) {
      Object.assign(city.levers, want)
      city.version++
    }
    let v = 0
    try {
      v = ask()
    } catch (e) {
      console.error('activity', e)
    }
    if (swap) {
      Object.assign(city.levers, have)
      city.version++
    }
    return Number.isFinite(v) ? v : 0
  }
}
