/**
 * The glass around the three halls of the passenger terminal, through which one sees the counters, the inner stems and
 * their lamps. The halls themselves are a landmark; places and heights here are those of pipeline/models/air/terminal.py.
 */
import { BufferAttribute, BufferGeometry, CustomBlending, DoubleSide, GLSL3, Mesh, OneFactor, OneMinusSrcAlphaFactor, ShaderMaterial, ZeroFactor } from 'three'
import { globals, SKY } from '../../render/globals'
import vert from '../../render/shaders/pane.vert.glsl?raw'
import frag from '../../render/shaders/pane.frag.glsl?raw'

/** Edges of the roofs, east from and to, north from and to, and the umbrellas across and deep. */
const ROOFS = [
  [7027.5, 7077.5, -11190.5, -11122, 4, 5],
  [7101, 7199, -11188.5, -11120.5, 8, 5],
  [7222.5, 7273, -11187, -11119, 4, 5],
] as const
/** Floor, heads of the stems, underside of the roof's edge. */
const FLOOR = 38.93
const HEAD = 47.41
const EDGE = 51.56
const PANES = 8

/** Middle of the terminal, east and south. */
export const TERMINAL = [7149, 11155] as const

/** Share of a half umbrella between a place and the nearest stem, 0 to 1. */
const off = (v: number, from: number, half: number): number => Math.abs(((((v - from) / half) % 2) + 2) % 2 - 1)

/** Corners of the panes: place, and for each where its wall faces (east, south), panes along the wall, and the height. */
export function panes(): { position: Float32Array<ArrayBuffer>; wall: Float32Array<ArrayBuffer>; index: Uint16Array<ArrayBuffer> } {
  const position: number[] = []
  const wall: number[] = []
  const index: number[] = []
  for (const [e0, e1, n0, n1, across, deep] of ROOFS) {
    const he = (e1 - e0) / across / 2
    const hn = (n1 - n0) / deep / 2
    const [west, east, south, north] = [e0 + 1.25 * he, e1 - 1.25 * he, n0 + 1.3 * hn, n1 - 3.3 * hn]
    const top = (e: number, n: number): number => HEAD + (EDGE - HEAD) * (1 - (1 - off(e, e0, he)) * (1 - off(n, n0, hn)))
    const strip = (along: 'e' | 'n', at: number, from: number, to: number, face: readonly [number, number]): void => {
      const [zero, half] = along === 'e' ? [e0, he] : [n0, hn]
      const steps = [from]
      // The roof runs straight between the edges and the middles of the umbrellas.
      for (let k = Math.ceil((from - zero) / half + 1e-6); zero + k * half < to - 1e-6; k++) steps.push(zero + k * half)
      steps.push(to)
      for (let k = 0; k < steps.length; k++) {
        const v = steps[k]!
        const [e, n] = along === 'e' ? [v, at] : [at, v]
        const s = ((v - zero) / (2 * half)) * PANES
        const high = top(e, n)
        if (k > 0) {
          const i = position.length / 3
          index.push(i - 2, i, i + 1, i - 2, i + 1, i - 1)
        }
        position.push(e, FLOOR, -n, e, high, -n)
        wall.push(...face, s, FLOOR, ...face, s, high)
      }
    }
    // From the back to the front, the order in which most people see them.
    strip('e', south, west, east, [0, 1])
    strip('n', west, south, north, [-1, 0])
    strip('n', east, south, north, [1, 0])
    strip('e', north, west, east, [0, -1])
  }
  return { position: new Float32Array(position), wall: new Float32Array(wall), index: new Uint16Array(index) }
}

export function glassHalls(): Mesh {
  const p = panes()
  const g = new BufferGeometry()
  g.setAttribute('position', new BufferAttribute(p.position, 3))
  g.setAttribute('aWall', new BufferAttribute(p.wall, 4))
  g.setIndex(new BufferAttribute(p.index, 1))
  g.computeBoundingSphere()
  const m = new ShaderMaterial({
    glslVersion: GLSL3,
    vertexShader: vert,
    fragmentShader: frag,
    uniforms: globals(...SKY, 'uBendCenter', 'uLampOn'),
    side: DoubleSide,
    transparent: true,
    depthWrite: false,
    blending: CustomBlending,
    blendSrc: OneFactor,
    blendDst: OneMinusSrcAlphaFactor,
    blendSrcAlpha: ZeroFactor,
    blendDstAlpha: OneFactor,
  })
  const mesh = new Mesh(g, m)
  mesh.name = 'terminal glass'
  mesh.renderOrder = 520
  return mesh
}
