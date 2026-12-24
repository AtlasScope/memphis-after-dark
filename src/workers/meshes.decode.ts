/** Reads mesh bundles written by pipeline/mesh_format.py. */
export interface MeshData {
  name: string
  origin: [number, number, number]
  scale: number
  /** x, y, z quantised, window pattern (0 none) */
  position: Uint16Array
  /** octahedral normal, 2 spare */
  normal: Int8Array
  /** sRGB colour, material id */
  color: Uint8Array
  /** luminance code, switch program, occlusion, spare */
  glow: Uint8Array
  /** metres x 32 */
  uv: Uint16Array
  index: Uint16Array | Uint32Array
  /** window patterns, 24 numbers each, in the order of MeshBuilder.glazing() */
  glazing: Float32Array
}

export function decodeMeshes(buffer: ArrayBuffer): MeshData[] {
  const v = new DataView(buffer)
  if (v.getUint32(0, true) !== 0x4d44414e) throw new Error('Not a mesh bundle')
  const count = v.getUint32(4, true)
  const text = new TextDecoder()
  let at = 8
  const take = (n: number) => {
    const a = buffer.slice(at, at + n)
    at += n
    return a
  }
  const out: MeshData[] = []
  for (let k = 0; k < count; k++) {
    const len = v.getUint8(at)
    const name = text.decode(new Uint8Array(buffer, at + 1, len))
    at += 1 + len
    const nv = v.getUint32(at, true)
    const ni = v.getUint32(at + 4, true)
    const wide = v.getUint8(at + 8) === 1
    const origin: [number, number, number] = [v.getFloat32(at + 9, true), v.getFloat32(at + 13, true), v.getFloat32(at + 17, true)]
    const scale = v.getFloat32(at + 21, true)
    at += 25
    const presets = v.getUint8(at)
    at += 1
    const glazing = new Float32Array(take(presets * 96))
    out.push({
      name,
      origin,
      scale,
      position: new Uint16Array(take(nv * 8)),
      normal: new Int8Array(take(nv * 4)),
      color: new Uint8Array(take(nv * 4)),
      glow: new Uint8Array(take(nv * 4)),
      uv: new Uint16Array(take(nv * 4)),
      glazing,
      index: wide ? new Uint32Array(take(ni * 4)) : new Uint16Array(take(ni * 2)),
    })
  }
  return out
}
