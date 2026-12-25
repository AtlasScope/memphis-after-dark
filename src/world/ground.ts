/** Terrain meshes and the aerial imagery draped over them. */
import type { PerspectiveCamera } from 'three'
import { Ortho } from '../render/Ortho'
import { buildDetail } from '../render/Detail'
import { G } from '../render/globals'
import { loadLookup, readJson } from './loader'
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
    engine.ground = (e, n) => this.terrain.heightAt(e, n)
    const json = await readJson<ConstructorParameters<typeof TileIndex>[0]>(loader.base + 'ortho/index.json')
    // 1.4 MB of graphics memory each.
    const layers = { low: 48, medium: 80, high: 128, ultra: 160 }[quality.tier]
    this.ortho = new Ortho(engine.renderer, loader, new TileIndex(json), layers, quality.tier === 'low' ? 4 : 8)
    this.ortho.bias = quality.tier === 'low' ? 1.9 : quality.tier === 'medium' ? 1.5 : 1.2
    buildDetail(engine.renderer, quality.tier === 'low' ? 256 : 512)
    await Promise.all([this.terrain.load(), quality.tier === 'low' ? null : this.materials(loader.base + 'ground/')])
  }

  /** What the ground is made of around downtown. Elsewhere the photo decides. */
  private async materials(at: string): Promise<void> {
    const info = await readJson<{ rect: [number, number, number, number] }>(at + 'surface.json')
    G.tGround.value = await loadLookup(at + 'surface.webp', { codes: true })
    const [w, s, e, n] = info.rect
    G.uGroundRect.value.set(w, s, 1 / (e - w), 1 / (n - s))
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
