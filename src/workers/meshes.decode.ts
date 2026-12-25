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
  /** luminance code, switch program, occlusion, ground height code (0 none) */
  glow: Uint8Array
  /** metres x 32 */
  uv: Uint16Array
  index: Uint16Array | Uint32Array
  /** window patterns, 24 numbers each, in the order of MeshBuilder.glazing() */
  glazing: Float32Array
  /** centre and radius in model space */
  sphere: [number, number, number, number]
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
    const form = v.getUint8(at + 8)
    const origin: [number, number, number] = [v.getFloat32(at + 9, true), v.getFloat32(at + 13, true), v.getFloat32(at + 17, true)]
    const scale = v.getFloat32(at + 21, true)
    at += 25
    const presets = v.getUint8(at)
    at += 1
    const glazing = new Float32Array(take(presets * 96))
    const packed = form === 2 ? unpack(new Uint8Array(buffer, at, nv * 24 + ni * 4), nv, ni) : null
    if (packed) at += nv * 24 + ni * 4
    const position = packed?.position ?? new Uint16Array(take(nv * 8))
    const top = [0, 0, 0]
    for (let i = 0; i < position.length; i += 4) for (let a = 0; a < 3; a++) if (position[i + a]! > top[a]!) top[a] = position[i + a]!
    const half = top.map((t) => (t * scale) / 2) as [number, number, number]
    out.push({
      name,
      origin,
      scale,
      position,
      sphere: [origin[0] + half[0], origin[1] + half[1], origin[2] + half[2], Math.hypot(...half)],
      normal: packed?.normal ?? new Int8Array(take(nv * 4)),
      color: packed?.color ?? new Uint8Array(take(nv * 4)),
      glow: packed?.glow ?? new Uint8Array(take(nv * 4)),
      uv: packed?.uv ?? new Uint16Array(take(nv * 4)),
      glazing,
      index: packed?.index ?? (form === 1 ? new Uint32Array(take(ni * 4)) : new Uint16Array(take(ni * 2))),
    })
  }
  return out
}

/** Undoes `pack` of mesh_format.py: every column holds differences to the vertex before, low bytes first, then high bytes. */
function unpack(bytes: Uint8Array, nv: number, ni: number) {
  let at = 0
  const words = (width: number) => {
    const out = new Uint16Array(nv * width)
    for (let k = 0; k < width; k++, at += nv * 2) {
      let x = 0
      for (let i = 0; i < nv; i++) {
        const z = bytes[at + i]! | (bytes[at + nv + i]! << 8)
        x = (x + ((z >>> 1) ^ -(z & 1))) & 0xffff
        out[i * width + k] = x
      }
    }
    return out
  }
  const small = <T extends Uint8Array | Int8Array>(out: T): T => {
    for (let k = 0; k < 4; k++, at += nv) {
      let x = 0
      for (let i = 0; i < nv; i++) {
        x = (x + bytes[at + i]!) & 0xff
        out[i * 4 + k] = x
      }
    }
    return out
  }
  const position = words(4)
  const normal = small(new Int8Array(nv * 4))
  const color = small(new Uint8Array(nv * 4))
  const glow = small(new Uint8Array(nv * 4))
  const uv = words(2)
  const index = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni)
  let fresh = 0
  for (let i = 0; i < ni; i++) {
    const back = bytes[at + i]! | (bytes[at + ni + i]! << 8) | (bytes[at + 2 * ni + i]! << 16)
    index[i] = fresh - back
    if (back === 0) fresh++
  }
  return { position, normal, color, glow, uv, index }
}
