/**
 * The city's sound: the place around the camera and the band that plays the city. Off until the visitor asks for it.
 * This class deals with the browser; everything that sounds lives in `Studio`, which is fetched when it is wanted.
 */
import type { ChannelId } from '../city/types'
import { clamp } from '../core/math'
import type { Context, Frame, World } from '../world/World'
import type { Studio } from './Studio'
import type { SoundEngine } from './types'
import { Watch } from './watch'

/** Seconds between two looks at the city. Everything in between is ramped by the audio thread. */
const TICK = 0.05
const FADE_IN = 2.6
const FADE_OUT = 0.5
/** Milliseconds between two looks at whether the picture still moves. */
const PATROL = 4000
/** Where the volume slider rests when the mix is as loud as it was made to be. */
const HOME = 0.8

/** Newer phones let a page say that it plays, rather than decorates; the ringer switch then leaves it alone. */
interface AudioSession {
  type: string
}

export class Sound implements SoundEngine {
  on = false
  volume = HOME
  balance = 0.5
  private audio: AudioContext | null = null
  private studio: Studio | null = null
  private readonly watch = new Watch()
  private ticked = -1
  private gap = 0.05
  private asleep: ReturnType<typeof setTimeout> | undefined
  private patrol: ReturnType<typeof setInterval> | undefined
  /** Gone quiet because no picture came any more. */
  private dozing = false
  private nudged = 0
  private failures = 0
  private ready: Promise<void> = Promise.resolve()

  constructor(
    readonly ctx: Context,
    readonly world: World,
  ) {}

  /** Call it from a click or a key press. Rejects if the browser will not play. */
  async start(): Promise<void> {
    if (this.on) return
    this.on = true
    try {
      clearTimeout(this.asleep)
      session('playback')
      const audio = this.audio ?? this.open()
      // Asked for at once, while the browser still remembers the click.
      const running = audio.resume()
      await this.ready
      await Promise.race([running, new Promise((_, no) => setTimeout(() => no(new Error('The browser kept the sound asleep')), 4000))])
      if (!this.on) return
      this.wake(FADE_IN)
    } catch (e) {
      this.on = false
      session('auto')
      throw e
    }
  }

  stop(): void {
    if (!this.on) return
    this.on = false
    this.sleep()
    session('auto')
  }

  setVolume(v: number): void {
    this.volume = clamp(v)
    if (this.on) this.fade(this.gain, 0.09)
  }

  setBalance(v: number): void {
    this.balance = clamp(v)
    this.studio?.setBalance(this.balance)
  }

  level(id: ChannelId): number {
    if (!this.on || !this.studio) return 0
    const peak = this.studio.graph.level(id)
    // Fifty decibels from the bottom of the meter to the top.
    return peak > 0 ? clamp((20 * Math.log10(peak) + 52) / 50) : 0
  }

  update(frame: Frame): void {
    const { audio, studio } = this
    if (!this.on || !studio || !audio || document.hidden) return
    if (this.dozing) return this.rise()
    const now = performance.now() / 1000
    if (audio.state !== 'running') {
      // A telephone call, or another app that wanted the loudspeaker: ask for it back now and then.
      if (now - this.nudged > 2) {
        this.nudged = now
        audio.resume().catch(() => undefined)
      }
      return
    }
    if (now - this.ticked < TICK) return
    const gap = Math.min(1, now - this.ticked)
    this.gap += ((this.ticked < 0 ? TICK : gap) - this.gap) * 0.2
    this.ticked = now
    this.watch.look(now, frame.ms)
    try {
      studio.pull(this.watch.drag)
      // Slow frames need notes handed over further ahead.
      studio.tick(frame, this.watch.tied, clamp(this.gap * 5, 0.4, 1.4))
      this.failures = 0
    } catch (e) {
      // The picture matters more than the sound: after a run of errors the sound gives up quietly.
      if (++this.failures <= 2) console.error('sound', e)
      if (this.failures > 40) this.stop()
    }
  }

  private open(): AudioContext {
    const light = this.ctx.quality?.tier === 'low' || matchMedia('(pointer: coarse)').matches || (navigator.hardwareConcurrency ?? 8) < 4
    const audio = listenIn(light)
    this.audio = audio
    this.ready = this.furnish(audio, light).catch((e: unknown) => {
      // Half an engine must not be found by the next attempt.
      this.audio = this.studio = null
      void audio.close()
      throw e
    })
    document.addEventListener('visibilitychange', this.hideOrShow)
    return audio
  }

  private async furnish(audio: AudioContext, light: boolean): Promise<void> {
    const { Studio } = await import('./Studio')
    const studio = new Studio(audio, this.world, light)
    studio.setBalance(this.balance)
    this.studio = studio
    await studio.load()
  }

  /** Nobody wants a city humming in a tab that is not looked at. */
  private readonly hideOrShow = (): void => {
    if (!this.on) return
    if (document.hidden) this.sleep()
    else this.rise()
  }

  /** Comes back after a rest that the visitor did not ask for. */
  private rise(): void {
    this.dozing = false
    clearTimeout(this.asleep)
    this.audio?.resume().then(
      () => this.on && !document.hidden && this.wake(1.2),
      () => undefined,
    )
  }

  /** A slider moves loudness, not voltage. */
  private get gain(): number {
    return Math.pow(this.volume / HOME, 2.2)
  }

  private wake(seconds: number): void {
    this.watch.reset()
    this.ticked = -1
    this.studio?.rejoin()
    this.fade(this.gain, seconds / 3)
    // Should the picture stop for good, say because the graphics were lost, nothing would steer the sound: it must not drone on.
    clearInterval(this.patrol)
    let seen = NaN
    this.patrol = setInterval(() => {
      if (this.ticked === seen) {
        this.sleep()
        this.dozing = true
      }
      seen = this.ticked
    }, PATROL)
  }

  private sleep(): void {
    this.dozing = false
    clearInterval(this.patrol)
    this.fade(0, FADE_OUT / 4)
    clearTimeout(this.asleep)
    this.asleep = setTimeout(() => void this.audio?.suspend(), FADE_OUT * 1000 + 250)
  }

  private fade(to: number, tau: number): void {
    const { audio, studio } = this
    if (!audio || !studio) return
    const g = studio.graph.volume.gain
    g.cancelScheduledValues(audio.currentTime)
    g.setTargetAtTime(to, audio.currentTime, tau)
  }
}

/** The slower clock makes everything a third cheaper and leaves out only what lies above sixteen kilohertz. */
const SLOW_CLOCK = 32000

function listenIn(light: boolean): AudioContext {
  if (light)
    try {
      return new AudioContext({ latencyHint: 'playback', sampleRate: SLOW_CLOCK })
    } catch {
      // Some browsers insist on the clock of the loudspeaker.
    }
  return new AudioContext({ latencyHint: 'playback' })
}

function session(type: 'playback' | 'auto'): void {
  const s = (navigator as Navigator & { audioSession?: AudioSession }).audioSession
  if (s)
    try {
      s.type = type
    } catch {
      // Some versions refuse to change it; the sound plays all the same.
    }
}
