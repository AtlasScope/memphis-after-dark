/** Terrain meshes and the aerial imagery draped over them. */
import type { PerspectiveCamera } from 'three'
import { Ortho } from '../render/Ortho'
import { Terrain } from './Terrain'
import { TileIndex } from './quadtree'
import type { Context, Frame, System } from './World'

export class Ground implements System {
  readonly name = 'ground'
  terrain!: Terrain
  ortho!: Ortho

  async load(ctx: Context): Promise<void> {
    const { engine, loader, pool, quality } = ctx
    this.terrain = new Terrain(loader, pool, quality.highShadows)
    this.terrain.tolerance = 1.7 / quality.detail
    engine.scene.add(this.terrain.group)
    const json = await (await fetch(loader.base + 'ortho/index.json')).json()
    const layers = { low: 56, medium: 80, high: 128, ultra: 160 }[quality.tier]
    this.ortho = new Ortho(engine.renderer, loader, new TileIndex(json), layers, quality.tier === 'low')
    this.ortho.bias = quality.tier === 'low' ? 1.9 : quality.tier === 'medium' ? 1.5 : 1.2
    await this.terrain.load()
  }

  update(f: Frame): void {
    this.ortho.instant = f.still
    this.ortho.update(f.camera, f.pixel, f.dt, f.still ? 200 : 3)
  }

  beforePass(camera: PerspectiveCamera, pass: 'main' | 'reflection', pixel: number): void {
    this.terrain.update(camera, pixel, pass === 'reflection' ? 2.5 : 1)
  }

  settled(): boolean {
    return this.terrain.settled && this.ortho.settled
  }
}
