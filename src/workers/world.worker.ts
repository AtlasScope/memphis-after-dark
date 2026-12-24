/** Unpacks and meshes streamed data away from the main thread. */
import { decodeTerrain } from './terrain.decode'
import { decodeMeshes } from './meshes.decode'
import { decodeBuildings, meshBuildings } from './buildings.decode'
import { decodeStreets, meshStreets } from './roads.decode'
import { bridgeBuffers, decodeBridges } from './bridges.decode'
import { decodeForms, decodeTrees, type FormInfo } from './trees.decode'

export interface WorkerRequest {
  id: number
  kind: string
  data: ArrayBuffer
  options?: unknown
}

type Handler = (data: ArrayBuffer, options: unknown) => { result: unknown; transfer: Transferable[] }

const handlers: Record<string, Handler> = {
  bridges: (data) => {
    const result = decodeBridges(data)
    return { result, transfer: bridgeBuffers(result) as Transferable[] }
  },
  meshes: (data) => {
    const result = decodeMeshes(data)
    return {
      result,
      transfer: result.flatMap((m) => [m.position.buffer, m.normal.buffer, m.color.buffer, m.glow.buffer, m.uv.buffer, m.index.buffer, m.glazing.buffer]) as Transferable[],
    }
  },
  buildings: (data, options) => {
    const { unit, parapets } = options as { unit: number; parapets: boolean }
    const result = meshBuildings(decodeBuildings(data), unit, Infinity, parapets)
    return { result, transfer: [result.position.buffer, result.wall.buffer, result.info.buffer, result.index.buffer, result.data.buffer] as Transferable[] }
  },
  roads: (data, options) => {
    const { near, part } = options as { near: boolean; part?: [number, number, number, number] }
    const t = decodeStreets(data)
    const m = meshStreets(t, { near, part: part && [part[0] - t.east, part[1] - t.north, part[2] - t.east, part[3] - t.north] })
    const result = { ...m, east: t.east, north: t.north, base: t.base, step: t.step }
    return { result, transfer: [m.position.buffer, m.dir.buffer, m.uv.buffer, m.tone.buffer, m.index.buffer] as Transferable[] }
  },
  trees: (data, options) => {
    const { min, size } = options as { min: number; size: number }
    const result = decodeTrees(data, min, size)
    return { result, transfer: [result.tiles.buffer, result.records.buffer] as Transferable[] }
  },
  forms: (data, options) => {
    const result = decodeForms(data, options as FormInfo[])
    return { result, transfer: [result.wood.buffer, result.spray.buffer, result.parts.buffer, result.thin.buffer] as Transferable[] }
  },
  terrain: (data) => {
    const result = decodeTerrain(data)
    return { result, transfer: result.flatMap((t) => [t.position.buffer, t.normal.buffer, t.index.buffer]) as Transferable[] }
  },
}

self.onmessage = async (e: MessageEvent<WorkerRequest>) => {
  const { id, kind, data, options } = e.data
  try {
    const raw = await new Response(new Response(data).body!.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
    const { result, transfer } = handlers[kind]!(raw, options)
    self.postMessage({ id, result }, { transfer })
  } catch (error) {
    self.postMessage({ id, error: String(error) })
  }
}
