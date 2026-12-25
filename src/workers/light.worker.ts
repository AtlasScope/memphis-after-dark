/** Unpacks the lamp inventory and paints tiles of the light map from it and from the baked pictures, off the main thread. */
import { arrangeLamps, composeTile, decodeLamps, type Arranged, type Lamps, type LightInfo, type Planes, type TileRequest } from '../world/lights.decode'

export type LightWorkerRequest = { kind: 'start'; base: string; info: LightInfo; keep: number } | { kind: 'tile'; id: number; tile: TileRequest }
export type LightWorkerReply = { kind: 'lamps'; lamps: Lamps; arranged: Arranged } | { kind: 'failed'; why: string } | { kind: 'tile'; id: number; copies: Uint8Array[] }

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

/** The lamps, with a copy for the main thread; tiles wait for them. */
async function start(): Promise<void> {
  const r = await fetch(base + 'lamps.bin')
  if (!r.ok || !r.body) throw new Error(`lamps.bin: ${r.status}`)
  lamps = decodeLamps(await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())
  const arranged = arrangeLamps(lamps, info.kinds)
  const copy: Lamps = { ...lamps, e: lamps.e.slice(), n: lamps.n.slice(), y: lamps.y.slice(), kind: lamps.kind.slice(), az: lamps.az.slice(), lum: lamps.lum.slice(), flags: lamps.flags.slice(), luck: lamps.luck.slice() }
  const reply: LightWorkerReply = { kind: 'lamps', lamps: copy, arranged }
  const parts = [...Object.values(copy), ...Object.values(arranged)].filter((v) => ArrayBuffer.isView(v)) as (Float32Array<ArrayBuffer> | Uint8Array<ArrayBuffer>)[]
  self.postMessage(reply, { transfer: parts.map((v) => v.buffer) })
}
let started: Promise<void> = Promise.resolve()

self.onmessage = async (event: MessageEvent<LightWorkerRequest>) => {
  const m = event.data
  if (m.kind === 'start') {
    base = m.base
    info = m.info
    keep = m.keep
    for (const t of info.near) near.add(t.join())
    for (const t of info.city) city.add(t.join())
    started = start().catch((e: unknown) => self.postMessage({ kind: 'failed', why: String(e) } satisfies LightWorkerReply))
    return
  }
  await started
  let copies: Uint8Array[]
  try {
    copies = await paint(m.tile)
  } catch (e) {
    // Dark ground under an open sky is better than a tile that never comes.
    console.warn('Could not paint the light on the ground', e)
    copies = []
    for (let px = m.tile.px; px >= 4; px /= 2) copies.push(new Uint8Array(px * px * 4).map((_, i) => (i % 4 === 3 ? 255 : 0)))
  }
  self.postMessage({ kind: 'tile', id: m.id, copies } satisfies LightWorkerReply, { transfer: copies.map((v) => v.buffer) })
}

async function paint(tile: TileRequest): Promise<Uint8Array[]> {
  const { level, x, y } = tile
  // Published tiles count from the south-west corner of the common quadtree, these from the origin.
  const n = [Math.floor(x / 4) + 32, Math.floor(y / 4) + 32].join('_')
  const by = level === 0 ? 16 : 4
  const c = [Math.floor(x / by) + 8, Math.floor(y / by) + 8].join('_')
  const detailed = level === 0 && near.has(n.replace('_', ','))
  const coarse = level < 2 && !detailed && city.has(c.replace('_', ','))
  const [a, b, f] = await Promise.all([picture(`near/${n}.webp`, detailed), picture(`city/${c}.webp`, coarse), picture('far.webp', !detailed && !coarse)])
  return composeTile(tile, info, { lamps, near: a, city: b, far: f })
}
