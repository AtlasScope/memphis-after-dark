/** The Mississippi as a body of water: its level, its current and the patterns the current draws. */
import { G } from '../render/globals'
import { loadStages } from '../city/stage'
import { gunzip, loadLookup } from './loader'
import type { Context, Frame, System } from './World'

const FOOT = 0.3048

export class River implements System {
  readonly name = 'river'
  private ctx!: Context

  async load(ctx: Context): Promise<void> {
    this.ctx = ctx
    const [currents, stages] = await Promise.all([
      loadLookup(ctx.loader.base + 'water/currents.webp', { repeat: true, anisotropy: 8 }),
      fetch(ctx.loader.base + 'water/stage.bin').then(gunzip),
    ])
    ctx.engine.water.uniforms.tCurrents.value = currents
    loadStages(stages)
  }

  update(f: Frame): void {
    G.uWaterLevel.value = this.ctx.city.stageFt(f.ms) * FOOT
    this.ctx.engine.water.uniforms.uFlowInfo.value.w = G.uWaterLevel.value
  }
}
