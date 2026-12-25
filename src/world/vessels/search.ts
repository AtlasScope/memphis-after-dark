/**
 * Searchlights. A pilot uses them for a few seconds at a time: up to a buoy, across to the bank, along a bridge pier, off
 * again. Every move follows from the boat's own clock, so the same moment always shows the same beam.
 */
import { AdditiveBlending, BufferAttribute, DoubleSide, DynamicDrawUsage, GLSL3, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, ShaderMaterial } from 'three'
import { lerp, smoothstep } from '../../core/math'
import { hash01 } from '../../core/random'
import { belongs, G, globals, SKY } from '../../render/globals'
import type { LightField } from '../../render/Lights'
import { LAYER_REFLECT } from '../../render/Shadows'
import { fix, type Traffic } from '../../sim/river'
import type { ModelInfo } from '../../workers/fleet.decode'
import type { Fleet } from './Fleet'
import { out } from './lamps'
import type { Afloat } from './Yard'
import vert from '../../render/shaders/beam.vert.glsl?raw'
import frag from '../../render/shaders/beam.frag.glsl?raw'

const MOST = 8
/** Thousands of candela on the axis of a half-kilowatt xenon lamp, and the tangent of its half angle. */
const POWER = 22000
const SPREAD = 0.012

interface Aim {
  /** Unit direction, metres to what is lit, 0..1. */
  x: number
  y: number
  z: number
  far: number
  on: number
}

export class Searchlights {
  readonly mesh: Mesh
  private geometry = new InstancedBufferGeometry()
  private from = new InstancedBufferAttribute(new Float32Array(MOST * 4), 4)
  private to = new InstancedBufferAttribute(new Float32Array(MOST * 4), 4)
  private spread = new InstancedBufferAttribute(new Float32Array(MOST), 1)
  private damp = { value: 2.4e-4 }
  private n = 0
  private past = fix()

  constructor(
    private traffic: Traffic,
    private fleet: Fleet,
  ) {
    const steps = 14
    const at: number[] = []
    const index: number[] = []
    for (let i = 0; i <= steps; i++) {
      at.push(i / steps, -1, 0, i / steps, 1, 0)
      if (i) index.push(i * 2 - 2, i * 2 - 1, i * 2 + 1, i * 2 - 2, i * 2 + 1, i * 2)
    }
    const g = this.geometry
    g.setAttribute('position', new BufferAttribute(new Float32Array(at), 3))
    g.setIndex(index)
    for (const [name, a] of [
      ['aFrom', this.from],
      ['aTo', this.to],
      ['aSpread', this.spread],
    ] as const) {
      a.setUsage(DynamicDrawUsage)
      g.setAttribute(name, a)
    }
    g.instanceCount = 0
    this.mesh = new Mesh(
      g,
      new ShaderMaterial({
        glslVersion: GLSL3,
        vertexShader: vert,
        fragmentShader: frag,
        uniforms: { ...globals(...SKY, 'uBendCenter', 'uPixel', 'uClipY'), ...belongs('river'), uDamp: this.damp },
        transparent: true,
        depthWrite: false,
        side: DoubleSide,
        blending: AdditiveBlending,
        premultipliedAlpha: true,
      }),
    )
    this.mesh.frustumCulled = false
    this.mesh.renderOrder = 605
    this.mesh.layers.enable(LAYER_REFLECT)
  }

  begin(): void {
    this.n = 0
    // Air over the river is a little damp on the clearest evening (one sees some fifteen kilometres through it); fog makes the beam thick and short.
    this.damp.value = Math.max(2.6e-4, G.uHaze.value.x) + G.uHaze.value.z * 0.6
    for (const b of G.uBeamAt.value) b.w = 0
  }

  /** What the pilot looks for in one spell of light: a pier, a buoy or the edge of the bank ahead. */
  private aim(a: Afloat, stage: number, water: number, seconds: number, which: number, spell: number, from: readonly number[], into: Aim): void {
    const { boat, hull } = a
    const { seed } = hull
    const { piers, buoys } = this.traffic.index
    this.traffic.place(boat, seconds, stage, this.past, seed)
    const { e, n, h } = this.past
    const sin = Math.sin(h)
    const cos = Math.cos(h)
    const u = hash01(seed, spell * 2 + which, 31)
    const found: [number, number, number][] = []
    const look = (te: number, tn: number, up: number, least: number, most: number) => {
      const ahead = (te - e) * sin + (tn - n) * cos
      const right = (te - e) * cos - (tn - n) * sin
      if (ahead > least && ahead < most && Math.abs(right) < 420) found.push([te, tn, up])
    }
    for (const [pe, pn] of piers) look(pe, pn, water + 4 + 9 * hash01(seed, spell, 32), 60, 1100)
    const atPier = found.length > 0
    if (!atPier || u < 0.45) {
      found.length = u < 0.45 ? 0 : found.length
      for (const b of buoys) look(b[0], b[1], water + 1.2, 90, 1500)
    }
    let te: number
    let tn: number
    let up: number
    const pick = found[Math.floor(hash01(seed, spell, 33 + which) * found.length)]
    if (pick) [te, tn, up] = pick
    else {
      const ahead = lerp(260, 760, hash01(seed, spell, 35))
      const side = hash01(seed, spell, 36) < 0.5 ? -1 : 1
      const [be, bn] = this.traffic.bank(e + sin * ahead, n + cos * ahead, side, stage)
      te = be
      tn = bn
      up = water + 1.5
    }
    const x = te - from[0]!
    const y = up - from[1]!
    const z = -tn - from[2]!
    into.far = Math.hypot(x, y, z)
    into.x = x / into.far
    into.y = y / into.far
    into.z = z / into.far
    into.on = hash01(seed, spell, 37 + which) < (atPier ? 0.8 : 0.42) ? 1 : 0
  }

  private now: Aim = { x: 0, y: 0, z: 1, far: 1, on: 0 }
  private before: Aim = { x: 0, y: 0, z: 1, far: 1, on: 0 }

  /** Points and lights the lamps of one boat. `sun` is its height in degrees: every pilot waits until the buoys are hard to see. */
  add(field: LightField, a: Afloat, info: ModelInfo, stage: number, water: number, sun: number): void {
    const { boat, hull, spot } = a
    const { raw } = boat
    const marks = info.marks.search ?? []
    const sails = raw.kind === 'towboat' && Math.hypot(boat.at.ve, boat.at.vn) > 0.4
    const dark = smoothstep(0.15, -0.15, sun + 3.6 + 2.6 * hash01(hull.seed, 28))
    marks.forEach(([right, ahead, up], which) => {
      const from = out(spot, right! * raw.scale, ahead! * raw.scale, up! * raw.scale)
      const long = 17 + 9 * which + 6 * hash01(hull.seed, 30 + which)
      const clock = boat.t + (hull.seed % 977)
      const spell = Math.floor(clock / long)
      const t = clock - spell * long
      const { now, before } = this
      this.aim(a, stage, water, t, which, spell, from, now)
      this.aim(a, stage, water, t + long, which, spell - 1, from, before)
      // Swing over within two seconds, then feel along the thing a little.
      const swing = smoothstep(0.2, 2.4, t)
      let x = lerp(before.x, now.x, swing)
      let y = lerp(before.y, now.y, swing)
      let z = lerp(before.z, now.z, swing)
      const along = Math.sin(t * 0.42 + spell) * 0.022 * smoothstep(3, 6, t)
      ;[x, z] = [x + z * along, z - x * along]
      y += Math.sin(t * 0.31 + spell * 1.7) * 0.004
      const l = Math.hypot(x, y, z) || 1
      x /= l
      y /= l
      z /= l
      const far = lerp(before.far, now.far, swing)
      const on = lerp(before.on, now.on, smoothstep(0, 0.5, t - (now.on > before.on ? 2 : 0))) * dark * (sails ? 1 : 0) * boat.fade
      const yaw = Math.atan2(x, -z)
      if (a.away < 700)
        this.fleet.add({ model: this.fleet.model('searchlight'), x: from[0], y: from[1], z: from[2], heading: yaw, spin: Math.asin(y), lit: on, fade: boat.fade, seed: hull.seed })
      if (on < 0.01 || this.n >= MOST) return
      const glass = 0.3
      const [px, py, pz] = [from[0] + x * glass, from[1] + y * glass, from[2] + z * glass]
      const i = this.n++
      this.from.setXYZW(i, px, py, pz, POWER * on)
      this.to.setXYZW(i, x, y, z, Math.min(far * 1.02, 1600))
      this.spread.setX(i, SPREAD)
      // From inside the beam the lamp blinds; from beside it only the glass shows.
      field.add({ x: px, y: py, z: pz, size: 0.24, color: [0.92, 0.98, 1.08], candela: 1.2e6 * on, dir: [x, y, z], cone: 0.9992, spill: 0.00006 })
      if (i < 2) {
        G.uBeamAt.value[i]!.set(px, py, pz, POWER * on)
        G.uBeamTo.value[i]!.set(x, y, z, 1 / Math.hypot(1, SPREAD * 1.5))
      }
    })
  }

  end(): void {
    this.geometry.instanceCount = this.n
    this.mesh.visible = this.n > 0
    this.from.needsUpdate = this.to.needsUpdate = this.spread.needsUpdate = true
  }
}
