/** The worker's side of the buildings: one tile file in, one mesh out, at the level of detail that is asked for. */
import { buffersOf, decodeBuildings, type BuildingTile } from './buildings.decode'
import { meshDetail, type DetailOptions } from './buildings.detail'
import { meshBuildings, type BuildingMesh, type MeshOptions } from './buildings.mesh'

export type BuildingRequest = { mesh: MeshOptions; keep: boolean } | { detail: DetailOptions }
export interface BuildingReply {
  mesh: BuildingMesh
  /** The records themselves, for finding out what is under the pointer. */
  tile: BuildingTile | null
}

export function buildBuildings(data: ArrayBuffer, options: unknown): { result: BuildingReply; transfer: Transferable[] } {
  const o = options as BuildingRequest
  const tile = decodeBuildings(data)
  const mesh = 'detail' in o ? meshDetail(tile, o.detail) : meshBuildings(tile, o.mesh)
  const keep = 'mesh' in o && o.keep ? tile : null
  return { result: { mesh, tile: keep }, transfer: [...buffersOf(mesh), ...(keep ? buffersOf(keep) : [])] }
}
