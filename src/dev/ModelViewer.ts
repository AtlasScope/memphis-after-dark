/**
 * Puts a model bundle into the city for inspection while modelling:
 * ?model=models/bridges.bin&at=<east>,<up>,<north>,<heading degrees>[&pick=meshName,meshName][&row=30]
 * With `row` the meshes stand side by side that many metres apart instead of all at one origin.
 */
import { loadBundle, solidMesh } from '../world/Solid'
import type { Context, System } from '../world/World'

export class ModelViewer implements System {
  readonly name = 'model'
  constructor(private params: URLSearchParams) {}

  async load(ctx: Context): Promise<void> {
    const [east = 0, up = 0, north = 0, heading = 0] = (this.params.get('at') ?? '').split(',').map(Number)
    const pick = this.params.get('pick')?.split(',')
    const row = Number(this.params.get('row') ?? 0)
    const bundle = await loadBundle(ctx, this.params.get('model')!)
    let i = 0
    for (const [name, data] of bundle) {
      if (pick && !pick.includes(name)) continue
      const m = solidMesh(data, ctx, { ground: up, doubleSided: this.params.has('double') })
      const a = (heading * Math.PI) / 180
      m.position.set(east + Math.cos(a) * row * i, up, -north + Math.sin(a) * row * i)
      m.rotation.y = -a
      m.updateMatrixWorld()
      ctx.engine.scene.add(m)
      i++
    }
  }
}
