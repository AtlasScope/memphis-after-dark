/**
 * How busy each system is along one tape, taken from the simulation itself. Asking a system about 300 moments may
 * take a while, so the work is spread over frames and kept until a lever moves.
 */
import { guard } from '../app/guard'
import type { Session } from '../app/Session'
import { packLevers } from '../city/levers'
import { CHANNELS, type Channel, type ChannelId } from '../city/types'
import { momentAt, type TapeDay } from './tapeModel'

/** One sample every five minutes. */
export const COUNT = 289
const KEEP = 72

export class Samples {
  private done = new Map<string, Float32Array>()
  /** The last answer for each track of an evening, shown until a newer one is there. */
  private latest = new Map<string, Float32Array>()
  private asked = 0
  /**
   * A number for every channel that was ever registered. A system registers a new one when more of its record has arrived,
   * and what its earlier one answered no longer counts.
   */
  private issue = new WeakMap<Channel, number>()
  private issues = 0
  private jobs: { key: string; id: ChannelId; day: TapeDay; at: number; out: Float32Array }[] = []

  constructor(private session: Session) {}

  private key(id: ChannelId, day: TapeDay): string {
    const { scenario, byHand, city } = this.session
    const l = this.session.leversFor(day.from)
    const channel = city.channels.get(id)
    if (channel && !this.issue.has(channel)) this.issue.set(channel, ++this.issues)
    return [id, channel ? this.issue.get(channel) : '', day.from, scenario.id, packLevers({ ...l, ...byHand })].join('|')
  }

  /** The samples of a day; channels that have never been worked out for it are missing. */
  get(day: TapeDay): Partial<Record<ChannelId, Float32Array>> {
    const out: Partial<Record<ChannelId, Float32Array>> = {}
    for (const id of CHANNELS) {
      const key = this.key(id, day)
      const hit = this.done.get(key)
      if (hit) {
        this.done.delete(key)
        this.done.set(key, hit)
      } else if (this.session.city.channels.has(id) && !this.jobs.some((j) => j.key === key)) {
        // Whatever was being worked out for this track has just been overtaken.
        this.jobs = this.jobs.filter((j) => j.id !== id || j.day.from !== day.from)
        this.jobs.push({ key, id, day, at: 0, out: new Float32Array(COUNT) })
      }
      const before = hit ?? this.latest.get(`${id}|${day.from}`)
      if (before) out[id] = before
    }
    return out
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
      // The river alone may take a millisecond for one answer, so the time is looked at after each of them.
      do {
        const ms = momentAt(job.day, job.at / (COUNT - 1))
        job.out[job.at++] = this.sample(ms, () => channel.activity(ms))
      } while (job.at < COUNT && performance.now() < end)
      if (job.at < COUNT) continue
      this.jobs.shift()
      this.done.set(job.key, job.out)
      this.latest.set(`${job.id}|${job.day.from}`, job.out)
      news = true
      for (const kept of [this.done, this.latest]) if (kept.size > KEEP) kept.delete(kept.keys().next().value!)
    }
    return news
  }

  /** Asks with the levers as they stand at that moment: on May 11, 2021 the river closes halfway along the tape. */
  private sample(ms: number, ask: () => number): number {
    const { city } = this.session
    const want = this.session.leversFor(ms)
    const have = { ...city.levers }
    const swap = packLevers(want) !== packLevers(have)
    const { version } = city
    if (swap) {
      Object.assign(city.levers, want)
      // A number of its own for every question: whoever keeps results by version must neither reuse these later nor
      // take the levers for changed when they are back.
      city.version = version + ++this.asked * 1e-7
    }
    const v = guard('activity', ask, 0)
    if (swap) {
      Object.assign(city.levers, have)
      city.version = version
    }
    return Number.isFinite(v) ? v : 0
  }
}
