/** The place: everything that can be heard from where the visitor stands. */
import { smoothstep } from '../core/math'
import type { World } from '../world/World'
import { Cast } from './cast'
import type { Ears } from './ears'
import type { Graph } from './graph'
import type { Here } from './listener'
import { Beale } from './voices/beale'
import type { Booth } from './voices/booth'
import { Evenings } from './voices/evenings'
import { Flocks } from './voices/flocks'
import { Fountains } from './voices/fountains'
import { Hours } from './voices/hours'
import { Port } from './voices/port'
import { River } from './voices/river'
import { Steps } from './voices/steps'
import { Streets } from './voices/streets'
import { Town } from './voices/town'
import { WeatherSounds } from './voices/weather'
import { Wildlife } from './voices/wildlife'
import { Works } from './voices/works'

export class Field {
  readonly cast: Cast
  private readonly river: River
  private readonly weather: WeatherSounds
  private readonly wildlife: Wildlife
  private readonly flocks: Flocks
  private readonly town: Town
  private readonly beale: Beale
  private readonly evenings: Evenings
  private readonly steps: Steps
  private readonly hours: Hours
  private readonly works: Works
  private readonly port: Port
  private readonly fountains: Fountains
  private readonly streets: Streets
  private readonly air: Graph['air']

  constructor(booth: Booth, world: World, ears: Ears) {
    this.cast = new Cast(booth, ears)
    this.river = new River(booth, ears)
    this.weather = new WeatherSounds(booth, world)
    this.wildlife = new Wildlife(booth)
    this.flocks = new Flocks(booth, world, ears)
    this.town = new Town(booth, world.ctx.city)
    this.beale = new Beale(booth)
    this.evenings = new Evenings(booth, world)
    this.steps = new Steps(booth, ears)
    this.hours = new Hours(booth, world.ctx.city)
    this.works = new Works(booth, world.ctx.city)
    this.port = new Port(booth, ears)
    this.fountains = new Fountains(booth)
    this.streets = new Streets(booth, ears)
    this.air = booth.graph.air
  }

  /**
   * Returns 0..1, how far the band should step back for something close by.
   * While time stands still the city holds its breath: what moves falls silent and the rest goes on quietly.
   */
  update(h: Here): number {
    const still = 0.45 + 0.55 * smoothstep(0, 0.3, Math.abs(h.rate))
    this.river.update(h, still)
    this.weather.update(h, still)
    this.wildlife.update(h, still)
    this.flocks.update(h)
    this.town.update(h, still)
    this.beale.update(h, still)
    this.evenings.update(h, still)
    this.steps.update(h)
    this.hours.update(h, still)
    this.works.update(h, still)
    this.port.update(h, still)
    this.fountains.update(h, still)
    this.streets.update(h)
    this.cast.update(h)
    const under = h.under
    const street = h.canyon * (1 - under)
    this.air.bridge.set(0.9 * under, h.now)
    this.air.street.set(0.85 * street, h.now)
    this.air.river.set(0.7 * (1 - under) * (1 - street), h.now)
    return smoothstep(63, 88, this.cast.loudest)
  }
}
