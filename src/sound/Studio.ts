/**
 * Everything that sounds, on any audio context: the live one, or an offline one when the mix is being measured.
 * `tick` is called about twenty times a second and only ever schedules smooth changes.
 */
import { CHANNELS, type ChannelId } from '../city/types'
import type { Frame, World } from '../world/World'
import { Bakery } from './bake'
import { Band } from './band'
import { Ears } from './ears'
import { Field } from './field'
import { Dial, FIELD, Graph } from './graph'
import { Listener } from './listener'
import { OPEN } from './loudness'
import { Booth } from './voices/booth'

/** How far a solo is brought forward, because one instrument alone is quieter than seven: in the band, and in the street. */
const SOLO: Record<ChannelId, readonly [band: number, field: number]> = {
  river: [1.35, 1.2],
  rail: [1.45, 1],
  road: [2.5, 1.3],
  runway: [2.4, 1.7],
  power: [1.8, 1.4],
  rhythm: [0.95, 1.2],
}

export class Studio {
  readonly graph: Graph
  readonly bakery: Bakery
  readonly booth: Booth
  readonly band: Band
  readonly ears: Ears
  readonly field: Field
  readonly listener: Listener
  private readonly fieldDials: Record<string, [Dial, Dial]> = {}
  private readonly bandDials: Record<string, [Dial, Dial]> = {}
  private readonly balance: [field: Dial, band: Dial]
  private readonly duck: Dial
  private readonly tape: Dial
  private pulled = 0

  constructor(
    readonly ctx: BaseAudioContext,
    readonly world: World,
    light: boolean,
  ) {
    this.graph = new Graph(ctx, light)
    this.bakery = new Bakery(ctx, light ? 26e6 : 48e6)
    this.booth = new Booth(ctx, this.graph, this.bakery, light)
    this.ears = new Ears(world)
    this.band = new Band(this.booth, this.ears)
    this.field = new Field(this.booth, world, this.ears)
    this.listener = new Listener(world, this.ears)
    this.duck = new Dial(this.graph.duck.gain, 0.35)
    this.tape = new Dial(this.graph.tape.frequency)
    for (const id of FIELD) this.fieldDials[id] = [new Dial(this.graph.field[id].dry.gain), new Dial(this.graph.field[id].wet.gain)]
    for (const id of CHANNELS) this.bandDials[id] = [new Dial(this.graph.band[id].dry.gain), new Dial(this.graph.band[id].wet.gain)]
    this.balance = [new Dial(this.graph.fieldLevel.gain, 0.15), new Dial(this.graph.bandLevel.gain, 0.15)]
  }

  async load(): Promise<void> {
    const shorter = this.booth.light ? 0.6 : 1
    // Whoever turns the sound on wants to hear something: first the city, which is audible everywhere, then all the rest.
    this.bakery.get('loop', { name: 'hum' }, 0)
    this.bakery.get('loop', { name: 'wash' }, 0)
    this.band.prepare()
    void this.listener.load()
    for (const name of ['studio', 'river', 'street', 'bridge'] as const) void this.bakery.want('room', { name, shorter }, 1).then((b) => b && this.graph.setRoom(name, b))
    await this.graph.finish()
  }

  /** 0 the place, 1 the band. Equal power, so that the middle is no quieter than the ends. */
  setBalance(v: number): void {
    const now = this.ctx.currentTime
    const a = (Math.min(1, Math.max(0, v)) * Math.PI) / 2
    this.balance[0].to(Math.cos(a) * Math.SQRT2, now)
    this.balance[1].to(Math.sin(a) * Math.SQRT2, now)
  }

  /** How hard the tape is being pulled, 0..1: the whole band sinks in pitch, grows dull and steps back, and comes up again when it is let go. */
  pull(drag: number): void {
    const now = this.ctx.currentTime
    this.booth.pull(-0.2 * drag, drag > 0.3 ? 0.12 : 0.28)
    this.tape.to(OPEN * Math.pow(0.05, drag), now, drag > 0.3 ? 0.08 : 0.3)
    this.pulled = drag
  }

  /** After a rest: whatever was written for the bars in between is thrown away. */
  rejoin(): void {
    this.band.clear()
  }

  tick(frame: Frame, tied: boolean, ahead: number): void {
    const now = this.ctx.currentTime
    this.mix(now)
    this.band.tick(now, frame.ms, frame.rate, tied, ahead)
    // The band steps back, by six decibels at most, when a train or a tow goes right past.
    this.duck.to((1 - 0.5 * this.field.update(this.listener.listen(frame, now))) * (1 - 0.45 * this.pulled), now)
  }

  /** Follows faders, mutes and solo. */
  private mix(now: number): void {
    const { city } = this.world.ctx
    for (const id of CHANNELS) {
      const [band, field] = city.solo === id ? SOLO[id] : [1, 1]
      for (const d of this.bandDials[id]!) d.to(city.gain(id) * band, now)
      for (const d of this.fieldDials[id]!) d.to(city.gain(id) * field, now)
    }
    for (const d of this.fieldDials['nature']!) d.to(city.solo ? 0 : 1, now, 0.25)
  }
}
