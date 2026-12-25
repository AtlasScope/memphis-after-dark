/** Paints tiles of the light map from the lamp inventory and the baked pictures, away from the main thread. */
import { composeTile, decodeLamps, type Lamps, type LightInfo, type Planes, type TileRequest } from '../world/lights.decode'

export type LightWorkerRequest = { kind: 'start'; base: string; info: LightInfo; lamps: ArrayBuffer; keep: number } | { kind: 'tile'; id: number; tile: TileRequest }

let base = ''
let info: LightInfo
let lamps: Lamps | null = null
let keep = 12
const near = new Set<string>()
const city = new Set<string>()
const pictures = new Map<string, Promise<Planes | null>>()

/** A grey picture as plain numbers. Without a canvas to read it back the map does with the lamps alone. */
async function load(name: string): Promise<Planes | null> {
  if (typeof OffscreenCanvas === 'undefined') return null
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      const r = await fetch(base + name)
      if (!r.ok) throw new Error(`${r.status} ${name}`)
      const bitmap = await createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })
      const g = new OffscreenCanvas(bitmap.width, bitmap.height).getContext('2d', { willReadFrequently: true })
      if (!g) return null
      g.drawImage(bitmap, 0, 0)
      const d = g.getImageData(0, 0, bitmap.width, bitmap.height).data
      const data = new Uint8Array(bitmap.width * bitmap.height)
      for (let i = 0; i < data.length; i++) data[i] = d[i * 4]!
      const px = bitmap.width
      bitmap.close()
      return { px, data }
    } catch (e) {
      if (attempt === 2) console.warn('Could not load', name, e)
      else await new Promise((ok) => setTimeout(ok, 500 * (attempt + 1)))
    }
  }
  return null
}

function picture(name: string, known: boolean): Promise<Planes | null> {
  if (!known) return Promise.resolve(null)
  let p = pictures.get(name)
  if (p) pictures.delete(name)
  else p = load(name)
  pictures.set(name, p) // most recently used last
  if (pictures.size > keep) pictures.delete(pictures.keys().next().value!)
  return p
}

self.onmessage = async (event: MessageEvent<LightWorkerRequest>) => {
  const m = event.data
  if (m.kind === 'start') {
    base = m.base
    info = m.info
    keep = m.keep
    for (const t of info.near) near.add(t.join())
    for (const t of info.city) city.add(t.join())
    lamps = decodeLamps(m.lamps)
    return
  }
  const { level, x, y } = m.tile
  // Published tiles count from the south-west corner of the common quadtree, these from the origin.
  const n = [Math.floor(x / 4) + 32, Math.floor(y / 4) + 32].join('_')
  const by = level === 0 ? 16 : 4
  const c = [Math.floor(x / by) + 8, Math.floor(y / by) + 8].join('_')
  const detailed = level === 0 && near.has(n.replace('_', ','))
  const [a, b, f] = await Promise.all([picture(`near/${n}.webp`, detailed), picture(`city/${c}.webp`, level < 2 && !detailed && city.has(c.replace('_', ','))), picture('far.webp', level === 2)])
  const copies = composeTile(m.tile, info, { lamps, near: a, city: b, far: f })
  self.postMessage({ id: m.id, copies }, { transfer: copies.map((v) => v.buffer) })
}
