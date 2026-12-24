/** The place: everything that can be heard from where the visitor stands. */
import { smoothstep } from '../core/math'
import type { World } from '../world/World'
import { Cast } from './cast'
import type { Ears } from './ears'
import { Dial } from './graph'
import type { Here } from './listener'
import { Beale } from './voices/beale'
import type { Booth } from './voices/booth'
import { River } from './voices/river'
import { Town } from './voices/town'
import { WeatherSounds } from './voices/weather'
import { Wildlife } from './voices/wildlife'

export class Field {
  readonly cast: Cast
  private readonly river: River
  private readonly weather: WeatherSounds
  private readonly wildlife: Wildlife
  private readonly town: Town
  private readonly beale: Beale
  private readonly air: { river: Dial; street: Dial; bridge: Dial }

  constructor(booth: Booth, world: World, ears: Ears) {
    this.cast = new Cast(booth, ears)
    this.river = new River(booth)
    this.weather = new WeatherSounds(booth, world)
    this.wildlife = new Wildlife(booth)
    this.town = new Town(booth, world.ctx.city)
    this.beale = new Beale(booth)
    const { air } = booth.graph
    this.air = { river: new Dial(air.river.gain, 0.5), street: new Dial(air.street.gain, 0.5), bridge: new Dial(air.bridge.gain, 0.5) }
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
    this.town.update(h, still)
    this.beale.update(h, still)
    this.cast.update(h)
    const under = h.under
    const street = h.canyon * (1 - under)
    this.air.bridge.to(0.9 * under, h.now)
    this.air.street.to(0.85 * street, h.now)
    this.air.river.to(0.7 * (1 - under) * (1 - street), h.now)
    return smoothstep(63, 88, this.cast.loudest)
  }
}
