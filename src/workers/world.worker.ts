/** Unpacks and meshes streamed data away from the main thread. */
import { decodeTerrain } from './terrain.decode'
import { decodeMeshes } from './meshes.decode'
import { decodeBuildings, meshBuildings } from './buildings.decode'

export interface WorkerRequest {
  id: number
  kind: string
  data: ArrayBuffer
  options?: unknown
}

type Handler = (data: ArrayBuffer, options: unknown) => { result: unknown; transfer: Transferable[] }

const handlers: Record<string, Handler> = {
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
