/**
 * The city's sound: the place around the camera and the band that plays the city. Off until the visitor asks for it.
 * This class deals with the browser; everything that sounds lives in `Studio`.
 */
import type { ChannelId } from '../city/types'
import { clamp } from '../core/math'
import type { Context, Frame, World } from '../world/World'
import { Studio } from './Studio'
import type { SoundEngine } from './types'
import { Watch } from './watch'

/** Seconds between two looks at the city. Everything in between is ramped by the audio thread. */
const TICK = 0.05
const FADE_IN = 2.6
const FADE_OUT = 0.5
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
  private asleep = 0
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
      window.clearTimeout(this.asleep)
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
    if (!this.on || !studio || audio?.state !== 'running') return
    const now = performance.now() / 1000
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
    const audio = new AudioContext({ latencyHint: 'playback' })
    this.audio = audio
    const { quality } = this.ctx
    const light = quality?.tier === 'low' || matchMedia('(pointer: coarse)').matches || (navigator.hardwareConcurrency ?? 8) < 4
    const studio = new Studio(audio, this.world, light)
    studio.setBalance(this.balance)
    this.studio = studio
    this.ready = studio.load()
    document.addEventListener('visibilitychange', () => {
      if (!this.on) return
      if (document.hidden) this.sleep()
      else {
        window.clearTimeout(this.asleep)
        void audio.resume().then(() => this.on && !document.hidden && this.wake(1.2))
      }
    })
    return audio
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
  }

  private sleep(): void {
    this.fade(0, FADE_OUT / 4)
    window.clearTimeout(this.asleep)
    this.asleep = window.setTimeout(() => void this.audio?.suspend(), FADE_OUT * 1000 + 250)
  }

  private fade(to: number, tau: number): void {
    const { audio, studio } = this
    if (!audio || !studio) return
    const g = studio.graph.volume.gain
    g.cancelScheduledValues(audio.currentTime)
    g.setTargetAtTime(to, audio.currentTime, tau)
  }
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
