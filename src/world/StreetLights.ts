/** Street lamps: the light they throw (a baked map) and the lamps themselves (sprites near the camera). */
import { G } from '../render/globals'
import { LightField, TINT, WITH_LAMPS } from '../render/Lights'
import { NearestFilter } from 'three'
import { gunzip, loadLookup } from './loader'
import type { Context, Frame, System } from './World'

const CELL = 1280

export class StreetLights implements System {
  readonly name = 'streetlights'
  private fields: { x: number; z: number; field: LightField }[] = []
  private reach = 14000

  async load(ctx: Context): Promise<void> {
    const base = ctx.loader.base + 'light/'
    const get = (name: string) => loadLookup(base + name, { anisotropy: 4 })
    const info = (await (await fetch(base + 'light.json')).json()) as { near: number[]; far: number[]; glow: number[] }
    const rect = (b: number[]) => [b[0]!, b[1]!, 1 / (b[2]! - b[0]!), 1 / (b[3]! - b[1]!)] as const
    const [near, far, glow, feeders] = await Promise.all([get('near.webp'), get('far.webp'), get('glow.webp'), loadLookup(base + 'feeders.png', { mipmaps: false })])
    feeders.magFilter = feeders.minFilter = NearestFilter
    G.tLight.value = near
    G.tLightFar.value = far
    G.tCityGlow.value = glow
    G.tFeeder.value = feeders
    G.uGlowRect.value.set(...rect(info.glow))
    G.uLightRect.value.set(...rect(info.near))
    G.uLightFarRect.value.set(...rect(info.far))
    this.reach = 14000 * ctx.quality.detail
    await this.loadLamps(ctx)
  }

  private async loadLamps(ctx: Context): Promise<void> {
    const raw = await gunzip(await fetch(ctx.loader.base + 'light/lamps.bin'))
    const n = new DataView(raw).getUint32(0, true)
    const e = new Uint16Array(raw.slice(4, 4 + 2 * n))
    const north = new Uint16Array(raw.slice(4 + 2 * n, 4 + 4 * n))
    const top = new Uint16Array(raw.slice(4 + 4 * n, 4 + 6 * n)) // lamp head above gauge zero, 2 cm steps from -40
    const kind = new Uint8Array(raw, 4 + 6 * n, n) // 0 warm LED, 1 white LED, 2 sodium, 3 post top
    const cells = new Map<string, number[]>()
    for (let i = 0; i < n; i++) {
      const k = `${Math.floor((e[i]! * 1.25 - 40960) / CELL)},${Math.floor((north[i]! * 1.25 - 40960) / CELL)}`
      const list = cells.get(k)
      if (list) list.push(i)
      else cells.set(k, [i])
    }
    for (const [key, list] of cells) {
      const [cx, cy] = key.split(',').map(Number) as [number, number]
      const field = new LightField(list.length, false)
      field.begin()
      for (const i of list) {
        const k = kind[i]!
        field.add({
          x: e[i]! * 1.25 - 40960,
          y: top[i]! * 0.02 - 40,
          z: 40960 - north[i]! * 1.25,
          size: k === 3 ? 0.2 : 0.16,
          color: k === 1 ? TINT.led : k === 2 ? TINT.sodium : TINT.ledWarm,
          candela: k === 3 ? 420 : 1500,
          dir: [0, -1, 0],
          cone: k === 3 ? -0.5 : 0.3,
          spill: k === 3 ? 0.4 : 0.055,
          power: WITH_LAMPS,
        })
      }
      field.end()
      ctx.engine.scene.add(field.mesh)
      this.fields.push({ x: (cx + 0.5) * CELL, z: -(cy + 0.5) * CELL, field })
    }
  }

  update(f: Frame): void {
    const on = G.uLampOn.value > 0
    for (const c of this.fields) c.field.mesh.visible = on && Math.hypot(c.x - f.camera.position.x, c.z - f.camera.position.z) < this.reach
  }
}
