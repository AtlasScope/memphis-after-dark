/** Joins plain models of all machines of a site into one mesh, so that the distance costs one draw call. */
import { BufferAttribute, BufferGeometry, Sphere, Vector3, type Camera } from 'three'
import type { MeshData } from '../../workers/meshes.decode'
import { View } from './view'

export interface Placed {
  model: MeshData
  x: number
  y: number
  z: number
  /** Radians clockwise from north. */
  heading: number
  scale: number
  /** Linear paint colour for the parts that take one. */
  paint?: readonly [number, number, number]
}

/** Machines that follow each other in the list, as a piece of the index of the joined mesh, with the box around them. */
export interface Stretch {
  from: number
  to: number
  lo: Vector3
  hi: Vector3
}

const STRETCHES = 48
/** Metres that a machine may reach from its place in any direction. */
const REACH = 20

/** Materials that take the paint of the machine: see pipeline/models/colossus/kit.py. */
const PAINTED = new Set([5, 43, 45, 46])
const toSrgb = (v: number) => 255 * (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055)

/** Normals of a model turned by a heading, octahedral like those of the file. */
function turned(d: MeshData, heading: number): Int8Array {
  const c = Math.cos(heading)
  const s = Math.sin(heading)
  const out = new Int8Array(d.normal.length)
  for (let i = 0; i < out.length; i += 4) {
    let x = d.normal[i]! / 127
    let z = d.normal[i + 1]! / 127
    let y = 1 - Math.abs(x) - Math.abs(z)
    const t = Math.max(-y, 0)
    x += x >= 0 ? -t : t
    z += z >= 0 ? -t : t
    const xx = x * c - z * s
    const zz = x * s + z * c
    const m = Math.abs(xx) + Math.abs(y) + Math.abs(zz)
    x = xx / m
    z = zz / m
    y /= m
    if (y < 0) {
      const a = (1 - Math.abs(z)) * (x >= 0 ? 1 : -1)
      z = (1 - Math.abs(x)) * (z >= 0 ? 1 : -1)
      x = a
    }
    out[i] = Math.round(x * 127)
    out[i + 1] = Math.round(z * 127)
  }
  return out
}

const view = new View()

/**
 * Lets `g` draw only what `camera` can see: from the first stretch in sight to the last, so that it stays one call. Called before
 * every drawing, because the picture and each shadow map look at another part of the site.
 */
export function narrow(g: BufferGeometry, stretches: readonly Stretch[], camera: Camera): void {
  view.from(camera)
  let from = Infinity
  let to = 0
  for (const s of stretches) {
    const { lo, hi } = s
    if (!view.box((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2, (hi.x - lo.x) / 2, (hi.y - lo.y) / 2, (hi.z - lo.z) / 2)) continue
    from = Math.min(from, s.from)
    to = s.to
  }
  g.setDrawRange(to ? from : 0, to ? to - from : 0)
}

/** One geometry for `list`; vertex attribute aUnit holds the place in the list, aPos.w the height above the foot. */
export function merge(list: readonly Placed[]): { geometry: BufferGeometry; stretches: Stretch[] } {
  let nv = 0
  let ni = 0
  for (const p of list) {
    nv += p.model.position.length / 4
    ni += p.model.index.length
  }
  const pos = new Float32Array(nv * 4)
  const nrm = new Int8Array(nv * 4)
  const col = new Uint8Array(nv * 4)
  const glow = new Uint8Array(nv * 4)
  const uv = new Uint16Array(nv * 2)
  const unit = new Uint16Array(nv)
  const index = new Uint32Array(ni)
  const known = new Map<string, Int8Array>()
  const stretches: Stretch[] = []
  let v = 0
  let w = 0
  list.forEach((p, k) => {
    const d = p.model
    const n = d.position.length / 4
    const key = `${d.name},${p.heading.toFixed(3)}`
    let normals = known.get(key)
    if (!normals) known.set(key, (normals = turned(d, p.heading)))
    nrm.set(normals, v * 4)
    col.set(d.color, v * 4)
    glow.set(d.glow, v * 4)
    uv.set(d.uv, v * 2)
    unit.fill(k, v, v + n)
    const c = Math.cos(p.heading)
    const s = Math.sin(p.heading)
    const q = d.scale * p.scale
    for (let i = 0; i < n; i++) {
      const x = d.position[i * 4]! * q + d.origin[0] * p.scale
      const y = d.position[i * 4 + 1]! * q + d.origin[1] * p.scale
      const z = d.position[i * 4 + 2]! * q + d.origin[2] * p.scale
      const o = (v + i) * 4
      pos[o] = x * c - z * s + p.x
      pos[o + 1] = y + p.y
      pos[o + 2] = x * s + z * c + p.z
      pos[o + 3] = y
      const mat = col[o + 3]
      if (p.paint && PAINTED.has(mat!)) for (let j = 0; j < 3; j++) col[o + j] = toSrgb(p.paint[j]!) * (col[o + j]! / 255)
    }
    for (let i = 0; i < d.index.length; i++) index[w + i] = d.index[i]! + v
    let last = stretches.at(-1)
    if (!last || last.to - last.from >= ni / STRETCHES) {
      last = { from: w, to: w, lo: new Vector3(Infinity, Infinity, Infinity), hi: new Vector3(-Infinity, -Infinity, -Infinity) }
      stretches.push(last)
    }
    last.lo.min(new Vector3(p.x - REACH, p.y - REACH, p.z - REACH))
    last.hi.max(new Vector3(p.x + REACH, p.y + REACH, p.z + REACH))
    v += n
    w += d.index.length
    last.to = w
  })
  const g = new BufferGeometry()
  const a = new BufferAttribute(pos, 4)
  g.setAttribute('position', a)
  g.setAttribute('aPos', a)
  g.setAttribute('aNrm', new BufferAttribute(nrm, 4, true))
  g.setAttribute('aCol', new BufferAttribute(col, 4, true))
  g.setAttribute('aGlow', new BufferAttribute(glow, 4))
  g.setAttribute('aUv', new BufferAttribute(uv, 2))
  g.setAttribute('aUnit', new BufferAttribute(unit, 1))
  g.setIndex(new BufferAttribute(index, 1))
  const lo = new Vector3(Infinity, Infinity, Infinity)
  const hi = new Vector3(-Infinity, -Infinity, -Infinity)
  for (const t of stretches) {
    lo.min(t.lo)
    hi.max(t.hi)
  }
  g.boundingSphere = new Sphere(lo.clone().add(hi).multiplyScalar(0.5), lo.distanceTo(hi) / 2 + 30)
  return { geometry: g, stretches }
}
