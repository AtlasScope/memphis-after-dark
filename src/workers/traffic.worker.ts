/**
 * Runs the simulations of the traffic, downtown and of the wide city, off the main thread. The page says which windows of
 * time it would like to have, the most urgent first; a newer wish replaces an older one, also in the middle of the work.
 */
import { Network, readColumns, readParking, type Columns } from '../city/network'
import { lanes } from '../city/crossings'
import { decodeVehicles, type VehicleData } from './traffic.decode'
import type { CoreWindow } from './traffic.core'
import { buildBuses, type BusLines } from './traffic.buses'
import { fingerprint, noRoutes, usualFlows } from './traffic.match'
import { RibbonMaker, type Ribbons } from './traffic.ribbons'
import { buildRides } from './traffic.rides'
import { buildStalls, type Stalls } from './traffic.stalls'
import { buildStreets, type Course } from './traffic.streets'
import { buildWide, type Strands, type Wide, type WideOptions, type WideWindow } from './traffic.wide'
import { createWindows, type Setting, type Windows } from './traffic.windows'

/** A window of downtown or of the wide city. */
export interface Wish {
  what: 'core' | 'wide'
  index: number
}

export type TrafficAsk =
  /** `lots`: car parks of the whole city, not only downtown. `lines`: metres that a line of light may miss its lane. */
  | { kind: 'start'; base: string; wide: WideOptions; lots: boolean; lines: readonly [number, number] }
  /** `stamp` counts the changes of the setting, `got` the windows that have arrived so far. */
  | { kind: 'want'; stamp: number; setting: Setting; windows: Wish[]; got: number }

export type TrafficSays =
  | { kind: 'vehicles'; data: VehicleData }
  /** The streets for drawing, with a name for each piece of them (an index into `names`). */
  | { kind: 'course'; course: Course; names: string[]; name: Int32Array }
  /** The timetable of the buses. Comes before the first window. */
  | { kind: 'buses'; buses: BusLines }
  | { kind: 'window'; index: number; stamp: number; window: CoreWindow }
  | { kind: 'strands'; strands: Strands }
  | { kind: 'ribbons'; ribbons: Ribbons }
  | { kind: 'wide'; stamp: number; window: WideWindow }
  | { kind: 'stalls'; stalls: Stalls }
  | { kind: 'failed'; why: string }

const post = (m: TrafficSays, parts: ArrayBufferView[] = []): void => self.postMessage(m, { transfer: parts.map((v) => v.buffer as ArrayBuffer) })

async function unpacked(url: string): Promise<ArrayBuffer> {
  for (let attempt = 0; ; attempt++) {
    try {
      const r = await fetch(url)
      if (!r.ok || !r.body) throw new Error(`${r.status} ${url}`)
      return await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
    } catch (e) {
      if (attempt === 2) throw e
      await new Promise((ok) => setTimeout(ok, 500 * (attempt + 1)))
    }
  }
}

/** Share of an outage that every signal survives, read from the picture that also darkens the lamps and windows. */
async function powerOf(base: string, net: Network): Promise<Float32Array | null> {
  if (typeof OffscreenCanvas === 'undefined') return null
  const r = await fetch(base + 'light/feeders.png')
  if (!r.ok) return null
  const bitmap = await createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })
  const g = new OffscreenCanvas(bitmap.width, bitmap.height).getContext('2d', { willReadFrequently: true })
  if (!g) return null
  g.drawImage(bitmap, 0, 0)
  const d = g.getImageData(0, 0, bitmap.width, bitmap.height)
  return Float32Array.from(net.signals, (s) => {
    const x = Math.min(d.width - 1, Math.max(0, Math.floor(((s.east + 20480) / 40960) * d.width)))
    const y = Math.min(d.height - 1, Math.max(0, Math.floor(((s.north + 20480) / 40960) * d.height)))
    return d.data[(y * d.width + x) * 4]! / 255
  })
}

let windows: Windows | null = null
let wide: Wide | null = null
let wish: Extract<TrafficAsk, { kind: 'want' }> | null = null
let sent: { stamp: number; what: string; index: number }[] = []
let count = 0
let busy = false

// A message to ourselves lets the messages of the page in between two steps of the work
const channel = new MessageChannel()
const waiting: (() => void)[] = []
channel.port1.onmessage = () => waiting.shift()?.()
const pause = (): Promise<void> =>
  new Promise((ok) => {
    waiting.push(ok)
    channel.port2.postMessage(0)
  })

function next(): Wish | null {
  if (!wish) return null
  // What is still on its way to the page need not be computed twice
  const flying = sent.slice(Math.max(0, sent.length - (count - wish.got)))
  return wish.windows.find((w) => (w.what === 'core' ? windows : wide) && !flying.some((f) => f.stamp === wish!.stamp && f.what === w.what && f.index === w.index)) ?? null
}

const same = (a: Wish | null, b: Wish): boolean => a !== null && a.what === b.what && a.index === b.index

/** Works on one window until it is done or something else has become more urgent. */
async function compute<T>(job: Wish, steps: Generator<void, T>, done: (w: T) => void): Promise<void> {
  const { stamp } = wish!
  for (;;) {
    const r = steps.next()
    if (r.done) {
      sent = [...sent.slice(-9), { stamp, ...job }]
      count++
      done(r.value)
      return
    }
    await pause()
    if (wish!.stamp !== stamp || !same(next(), job)) return
  }
}

async function work(): Promise<void> {
  if (busy) return
  busy = true
  try {
    for (let job = next(); job !== null; job = next()) {
      const { stamp, setting } = wish!
      const { index } = job
      if (job.what === 'core') {
        await compute(job, windows!.compute(index, setting), (w) => post({ kind: 'window', index, stamp, window: w }, [w.id, w.route, w.model, w.trailer, w.begin, w.first, w.metres, w.flags, w.gone]))
      } else {
        await compute(job, wide!.compute(index, setting.levers), (w) => post({ kind: 'wide', stamp, window: w }, [w.first, w.rows, w.nodes, w.starts, w.ends]))
      }
      await pause()
    }
  } finally {
    busy = false
  }
}

async function start({ base, wide: o, lots, lines: fine }: Extract<TrafficAsk, { kind: 'start' }>): Promise<void> {
  const data = decodeVehicles(await unpacked(base + 'models/vehicles.bin'))
  post({ kind: 'vehicles', data }, [data.corners])
  const [network, routes, flows, table] = await Promise.all([unpacked(base + 'roads/network.bin'), unpacked(base + 'traffic/routes.bin'), unpacked(base + 'traffic/flows.bin'), unpacked(base + 'traffic/buses.bin').catch(() => null)])
  const net = new Network(readColumns(network))
  const bridges = lanes()
  const own = await fingerprint(net)
  const fits = (c: Columns): boolean => own === null || c.info.network === own
  let ways = readColumns(routes)
  const whole = !fits(ways) || ways.info.lanes !== net.lane.count
  if (whole) {
    console.warn('traffic/routes.bin belongs to another network.bin: no simulation downtown until pipeline/traffic.py has built flows, routes and buses again')
    ways = noRoutes()
  }
  const streets = buildStreets(net, ways, bridges)
  windows = createWindows(net, streets)
  windows.rides = buildRides(streets, ways).scripted
  const lines = table && !whole ? readColumns(table) : null
  const buses = lines && fits(lines) ? buildBuses(net, streets, lines) : null
  if (buses) windows.buses = buses.scripted
  const maker = new RibbonMaker()
  maker.downtown(net, streets, fine[0])
  const names: string[] = []
  const known = new Map<string, number>()
  const name = Int32Array.from(streets.street, (s) => {
    const n = s >= 0 ? net.streetName(s) : (bridges[-1 - s]?.bridge ?? '')
    let k = known.get(n)
    if (k === undefined) {
      known.set(n, (k = names.length))
      names.push(n)
    }
    return k
  })
  // The simulation itself has no more use for the drawn streets
  const course: Course = {
    lanes: streets.lanes,
    first: streets.first,
    step: streets.step,
    length: streets.length,
    points: streets.points,
    turn: streets.turn,
    street: streets.street,
    segFirst: streets.segFirst,
    segPiece: streets.segPiece,
    segFrom: streets.segFrom,
    segAt: streets.segAt,
    segTo: streets.segTo,
    routeLength: streets.routeLength,
    ends: streets.ends,
    toward: streets.toward,
  }
  post({ kind: 'course', course, names, name }, [name, ...Object.values(course).filter((v): v is Float32Array | Int32Array | Uint8Array => ArrayBuffer.isView(v))])
  if (buses) post({ kind: 'buses', buses: buses.page }, [buses.page.points])
  void work()
  const power = await powerOf(base, net).catch(() => null)
  windows.power = power
  await pause()
  const day = readColumns(flows)
  wide = buildWide(net, fits(day) ? day : usualFlows(net), { ...o, whole })
  wide.power = power
  const s = wide.strands
  maker.outside(s, fine[1])
  const ribbons = maker.done()
  post({ kind: 'strands', strands: s }, [s.points, s.sphere, s.cellFirst, s.cellStrand, s.cellFrom, s.cellTo])
  post({ kind: 'ribbons', ribbons }, [ribbons.points])
  void work()
  await pause()
  const [stands, places] = await Promise.all([lots ? unpacked(base + 'traffic/lots.bin').catch(() => null) : null, unpacked(base + 'roads/parking.bin').catch(() => null)])
  const stalls = buildStalls(stands && readColumns(stands), places && readParking(places))
  post({ kind: 'stalls', stalls }, [stalls.data, stalls.hash, stalls.cells, stalls.spheres, stalls.blocks, stalls.around])
}

self.onmessage = (event: MessageEvent<TrafficAsk>) => {
  const m = event.data
  if (m.kind === 'start') start(m).catch((e: unknown) => post({ kind: 'failed', why: String(e) }))
  else {
    wish = m
    void work()
  }
}
