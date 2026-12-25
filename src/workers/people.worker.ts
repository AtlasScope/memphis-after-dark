/** Works out where everybody is, off the main thread, half a minute and one part of the city at a time. */
import { readColumns, readSignals, readWalks } from '../city/network'
import { AREA_IDS, AREAS, type AreaId } from '../city/people'
import type { Levers } from '../city/levers'
import { Cast } from './people.cast'
import { decodePeople, type PeopleData } from './people.decode'
import { joined, Net, type Walks } from './people.graph'
import { readPlaces } from './people.places'
import { PeopleSim } from './people.sim'
import type { Town } from './people.trips'
import { memory, type PeopleWindow } from './people.window'

export interface Wish {
  area: AreaId
  index: number
}
/** What people feel of the levers: anything else does not send for new windows. */
export interface Mood {
  levers: Levers
  /** Height of the river, metres over the zero of the gauge. */
  river: number
}
/** A sidewalk where people gather, for the glow of a crowd: east, up, north and metres along it, and how much belongs to it. */
export interface Vein {
  area: AreaId
  points: Float32Array
  share: number
}
/** `got`: how many windows have reached the page. Whatever it asks for and has had before that, it has let go of. */
export type PeopleAsk = { kind: 'start'; base: string; most: number } | { kind: 'want'; stamp: number; mood: Mood; windows: Wish[]; got: number }
export type PeopleSays =
  | { kind: 'figures'; data: PeopleData }
  | { kind: 'veins'; veins: Vein[] }
  | { kind: 'window'; stamp: number; window: PeopleWindow }
  | { kind: 'failed'; why: string }

const post = (m: PeopleSays, transfer: ArrayBuffer[] = []): void => self.postMessage(m, { transfer })

async function fetched(url: string): Promise<ArrayBuffer> {
  for (let attempt = 0; ; attempt++) {
    try {
      const r = await fetch(url)
      if (!r.ok) throw new Error(`${r.status} ${url}`)
      const b = await r.arrayBuffer()
      const [a, z] = new Uint8Array(b, 0, 2)
      // Some servers unpack a file themselves
      return a === 0x1f && z === 0x8b ? await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : b
    } catch (e) {
      if (attempt === 2) throw e
      await new Promise((ok) => setTimeout(ok, 500 * (attempt + 1)))
    }
  }
}

// A message to ourselves lets the messages of the page in between two steps of the work
const channel = new MessageChannel()
const waiting: (() => void)[] = []
channel.port1.onmessage = () => waiting.shift()?.()
const pause = (): Promise<void> =>
  new Promise((ok) => {
    waiting.push(ok)
    channel.port2.postMessage(0)
  })

let town: Omit<Town, 'river'> | null = null
let most = 1000
let wish: Extract<PeopleAsk, { kind: 'want' }> | null = null
let sim: PeopleSim | null = null
let stamp = -1
let busy = false
/** What has been sent for the present stamp: which one it was of all that ever were. */
const sent = new Map<string, number>()
let count = 0

async function work(): Promise<void> {
  if (busy || !town) return
  busy = true
  try {
    for (;;) {
      await pause()
      if (!wish) break
      if (wish.stamp !== stamp || !sim) {
        stamp = wish.stamp
        sent.clear()
        sim = new PeopleSim({ ...town, river: wish.mood.river }, wish.mood.levers, () => most)
      }
      const { windows, got } = wish
      const next = windows.find((w) => (sent.get(w.area + w.index) ?? 0) <= got)
      if (!next) break
      const window = sim.window(next.area, next.index)
      sent.set(next.area + next.index, ++count)
      post({ kind: 'window', stamp, window }, memory(window))
    }
  } catch (e) {
    post({ kind: 'failed', why: e instanceof Error ? (e.stack ?? e.message) : String(e) })
  }
  busy = false
}

/** The sidewalks next to where people gather, for the light of the lens. */
function veins(walks: Walks): Vein[] {
  const out: Vein[] = []
  for (const area of AREA_IDS) {
    const found: { points: number[]; share: number }[] = []
    for (let i = 0; i < walks.count; i++) {
      const p = walks.path(i)
      const metres = p[p.length - 1]!
      if (metres < 14) continue
      const m = Math.floor(p.length / 8) * 4
      const [e, n] = [p[m]!, p[m + 1]!]
      let share = 0
      for (const [he, hn, spread, part] of AREAS[area].hearts) share += part * Math.exp(-((e - he) ** 2 + (n - hn) ** 2) / (2 * (spread * 1.1) ** 2))
      if (share < 0.05) continue
      const points: number[] = []
      let last = -99
      for (let k = 0; k < p.length; k += 4) {
        if (p[k + 3]! - last < 9 && k + 4 < p.length) continue
        points.push(p[k]!, p[k + 2]! + 1.1, p[k + 1]!, p[k + 3]!)
        last = p[k + 3]!
      }
      found.push({ points, share })
    }
    for (const f of found.sort((a, b) => b.share - a.share).slice(0, 90)) out.push({ area, points: Float32Array.from(f.points), share: f.share })
  }
  return out
}

async function start(base: string): Promise<void> {
  const [figures, motion, places, walks, paths, signs] = ['models/people.bin', 'people/motion.bin', 'people/places.bin', 'roads/walks.bin', 'people/paths.bin', 'roads/signs.bin'].map((f) => fetched(base + f)) as [Promise<ArrayBuffer>, Promise<ArrayBuffer>, Promise<ArrayBuffer>, Promise<ArrayBuffer>, Promise<ArrayBuffer>, Promise<ArrayBuffer>]
  const all = decodePeople(await figures, await motion)
  const cast = new Cast({ pieces: all.pieces, far: all.far })
  const loops = new Map(all.clips.map((c, i) => [c.name, i]))
  post({ kind: 'figures', data: all }, [all.corners, all.bones, all.faces].map((v) => v.buffer as ArrayBuffer))
  await pause()
  const net = new Net(joined(readWalks(await walks), readWalks(await paths)))
  post({ kind: 'veins', veins: veins(net.walks) })
  await pause()
  town = {
    net,
    places: readPlaces(JSON.parse(new TextDecoder().decode(await places))),
    signals: readSignals(readColumns(await signs)),
    cast,
    clip: (name) => {
      const c = loops.get(name)
      if (c === undefined) throw new Error(`There is no movement called ${name}`)
      return c
    },
  }
  await work()
}

self.onmessage = (event: MessageEvent<PeopleAsk>) => {
  const m = event.data
  if (m.kind === 'start') {
    most = m.most
    start(m.base).catch((e: unknown) => post({ kind: 'failed', why: String(e) }))
  } else {
    wish = m
    void work()
  }
}
