/** The band: writes each bar from the state of the city a little ahead of time and hands the notes to the players. */
import type { ChannelId } from '../city/types'
import type { Booth } from './voices/booth'
import { Conductor, type Cue } from './conductor'
import type { Ears } from './ears'
import { compose, type Music, type Note } from './score'
import { Bass } from './voices/bass'
import { Cymbals } from './voices/cymbals'
import { Guitar } from './voices/guitar'
import { Organ } from './voices/organ'
import { Snare } from './voices/snare'
import { Vibes } from './voices/vibes'

/** Seconds ahead of the downbeat at which a bar is written: long enough for the workshop to play the guitar in. */
const WRITE_AHEAD = 3.1

/** A bar on its way to the players. */
interface Sheet {
  music: Music
  cue: Cue
  done: number
  holds: number
  phrase: boolean
  outage: number
}

const PLAYER: Record<Note['part'], ChannelId> = {
  bass: 'river',
  kick: 'rail',
  tap: 'rail',
  swirl: 'rail',
  rim: 'rail',
  hat: 'road',
  open: 'road',
  foot: 'road',
  shaker: 'road',
  vibes: 'runway',
}

export class Band {
  readonly conductor = new Conductor()
  private readonly bass: Bass
  private readonly snare: Snare
  private readonly cymbals: Cymbals
  private readonly vibes: Vibes
  private readonly organ: Organ
  private readonly guitar: Guitar
  private readonly sheets: Sheet[] = []
  /** The bar being played, for anyone who wants to show it. */
  now: Music | null = null

  constructor(
    booth: Booth,
    private readonly ears: Ears,
  ) {
    this.bass = new Bass(booth)
    this.snare = new Snare(booth)
    this.cymbals = new Cymbals(booth)
    this.vibes = new Vibes(booth)
    this.organ = new Organ(booth)
    this.guitar = new Guitar(booth)
  }

  /** Orders the sounds every bar needs. */
  prepare(): void {
    this.snare.prepare()
    this.cymbals.prepare()
  }

  /** Drops what has been written but not played. */
  clear(): void {
    this.sheets.length = 0
    this.conductor.reset()
  }

  /**
   * @param now audio time
   * @param ms scene time at `now`
   * @param rate scene seconds a real second
   * @param tied the bars follow the clock of the city
   * @param ahead seconds of notes to hand over at once
   */
  tick(now: number, ms: number, rate: number, tied: boolean, ahead: number): void {
    const { city } = this.ears.world.ctx
    for (let cue = this.conductor.next(now, now + WRITE_AHEAD, ms, tied); cue; cue = this.conductor.next(now, now + WRITE_AHEAD, ms, tied)) {
      const at = tied ? cue.bar.start : ms + (cue.at - now) * rate * 1000
      const moment = this.ears.moment(cue.bar, at, cue.length * 1000 * Math.abs(rate))
      const music = compose({ ...cue.bar, length: cue.length * 1000 }, moment)
      for (const n of music.notes) {
        if (n.part === 'bass') this.bass.prepare(n)
        else if (n.part === 'vibes') this.vibes.prepare(n)
      }
      if (music.phrase) this.guitar.prepare(music.phrase, cue.bar.id, moment.outage)
      this.sheets.push({ music, cue, done: 0, holds: 0, phrase: !music.phrase, outage: moment.outage })
    }
    const until = now + ahead
    for (const s of this.sheets) this.play(s, now, until)
    while (this.sheets.length && this.finished(this.sheets[0]!)) this.sheets.shift()

    const current = this.now
    const place = current?.bar.place ?? 0
    const load = this.ears.activity('power', ms)
    const crowd = this.ears.activity('rhythm', ms)
    const power = 1 - Math.min(1, Math.max(0, (city.levers.outage - 0.12) / 0.5))
    this.organ.set(load, power, crowd > 0.6 && (place === 8 || place === 9), now)
  }

  private finished(s: Sheet): boolean {
    return s.phrase && s.done >= s.music.notes.length && s.holds >= s.music.organ.length
  }

  private play(s: Sheet, now: number, until: number): void {
    const { music, cue } = s
    const beat = music.beat
    const { phrase, notes, organ } = music
    if (!s.phrase && phrase) {
      const at = cue.at + phrase.beat * beat
      if (at < until) {
        s.phrase = true
        // Half a second late still reads as a player taking his time; later than that he sits this one out.
        if (at > now - 0.5) this.guitar.play(phrase, Math.max(now + 0.01, at), cue.bar.id, s.outage)
      }
    }
    while (s.holds < organ.length && cue.at + organ[s.holds]!.beat * beat < until) {
      const h = organ[s.holds++]!
      if (h.beat === 0) this.now = music
      this.organ.hold(h, Math.max(now, cue.at + h.beat * beat))
    }
    while (s.done < notes.length && cue.at + notes[s.done]!.beat * beat < until) {
      const n = notes[s.done++]!
      const at = cue.at + n.beat * beat
      if (at < now - 0.03) continue
      this.strike(n, Math.max(now, at), beat, now)
    }
  }

  private strike(n: Note, at: number, beat: number, now: number): void {
    switch (PLAYER[n.part]) {
      case 'river':
        this.bass.play(n, at, beat)
        break
      case 'rail':
        this.snare.play(n, at, beat)
        break
      case 'road':
        this.cymbals.play(n, at)
        break
      case 'runway':
        this.vibes.tempo(beat, now)
        this.vibes.play(n, at)
        break
    }
  }
}
