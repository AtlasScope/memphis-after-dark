/**
 * Puts the people of one part of the city together for half a minute: who is there, second by second, how they make way
 * for one another, and what they do. The same half minute always comes out the same, whatever was asked before.
 */
import { people, type AreaId } from '../city/people'
import type { Levers } from '../city/levers'
import { dress, type Look } from './people.cast'
import { short } from './people.graph'
import { deeds, place, PLACE, type Person } from './people.motion'
import type { Post } from './people.places'
import { Beale } from './people.beale'
import { Trips, type Town } from './people.trips'
import { ACT, ACTS, blankWindow, POINT, POINTS, WINDOW, type PeopleWindow } from './people.window'

/** Seconds before and after the window that are needed to know how people make way at its rims. */
const BEFORE = 2
const SAMPLES = WINDOW + 2 * BEFORE + 1
/** Metres between the middles of two people who pass. */
const ELBOW = 0.6
/** Nobody comes closer than this, not even in a crowd. */
const TOUCH = 0.46
/** Seconds ahead that people look. */
const AHEAD = 2.6
const CELL = 3

export class PeopleSim {
  private readonly areas = new Map<AreaId, Trips | Beale>()
  private readonly posts = new Map<number, Post[]>()

  constructor(
    private readonly town: Town,
    readonly levers: Readonly<Levers>,
    private readonly limit: (area: AreaId) => number,
  ) {
    for (const p of town.places.posts) {
      const k = cell(p.east, p.north)
      const list = this.posts.get(k)
      if (list) list.push(p)
      else this.posts.set(k, [p])
    }
  }

  private part(id: AreaId): Trips | Beale {
    let a = this.areas.get(id)
    if (!a) {
      a = id === 'beale' ? new Beale(this.town, this.levers, this.limit(id)) : new Trips(id, this.town, this.levers, this.limit(id))
      this.areas.set(id, a)
    }
    return a
  }

  /** Everybody of a part who is out during a window. */
  crowd(id: AreaId, index: number): Person[] {
    const from = index * WINDOW - BEFORE
    const list: Person[] = []
    this.part(id).collect(from, from + SAMPLES - 1, list)
    return list
  }

  window(id: AreaId, index: number): PeopleWindow {
    const start = index * WINDOW
    const from = start - BEFORE
    let list = this.crowd(id, index)
    const most = this.limit(id)
    if (list.length > most) list = list.sort((a, b) => a.rank - b.rank).slice(0, most)
    const n = list.length
    const w = blankWindow(index, n, id)
    w.n = n
    w.counted = Math.round(people(id, (start + WINDOW / 2) * 1000, this.levers))
    const P = new Float64Array(n * SAMPLES * PLACE)
    const at = new Float64Array(PLACE)
    list.forEach((p, i) => {
      for (let k = 0; k < SAMPLES; k++) {
        place(p, from + k, at)
        P.set(at, (i * SAMPLES + k) * PLACE)
      }
    })
    const D = this.givingWay(list, P, from)
    const look = this.town.clip('look')
    list.forEach((p, i) => {
      for (let k = 0; k < POINTS; k++) {
        const s = k - 1 + BEFORE
        const o = (i * SAMPLES + s) * PLACE
        const q = (i * POINTS + k) * POINT
        const d = (i * SAMPLES + s) * 2
        const east = P[o]! + D[d]!
        const north = P[o + 2]! + D[d + 1]!
        w.points[q] = east
        w.points[q + 1] = P[o + 1]!
        w.points[q + 2] = -north
        w.points[q + 3] = P[o + 4]!
        // Whoever steps aside also looks where they go
        let h = P[o + 3]!
        if (P[o + 7]) {
          const a = o - PLACE
          const b = o + PLACE
          const [ve, vn] = [(P[b]! + D[d + 2]! - P[a]! - D[d - 2]!) / 2, (P[b + 2]! + D[d + 3]! - P[a + 2]! - D[d - 1]!) / 2]
          const speed = Math.hypot(ve, vn)
          if (speed > 0.3) h += short(Math.atan2(ve, vn) - h) * 0.75 * Math.min(1, (speed - 0.3) / 0.4)
        }
        w.points[q + 4] = h
      }
      w.span[i * 2] = p.from - start
      w.span[i * 2 + 1] = p.to - start
      this.acts(w, i, p, start, look)
      w.loose[i] = p.loose ? 1 : 0
      dress(w, i, this.look(p), p.rank, p.seed)
    })
    return w
  }

  private readonly looks = new WeakMap<Person, Look>()
  private look(p: Person): Look {
    let l = this.looks.get(p)
    if (!l) this.looks.set(p, (l = p.look()))
    return l
  }

  private acts(w: PeopleWindow, i: number, p: Person, start: number, look: number): void {
    const shift = (p.seed % 997) / 12.5
    const rows: number[][] = []
    deeds(p, start - 1, start + WINDOW + 1, (t, low, high, lift) => {
      if (t < start + WINDOW + 1) rows.push([t - start, low, high < 0 ? look : high, lift, shift])
    })
    // The last one that began before the window, and those that follow
    let first = 0
    for (let k = 1; k < rows.length; k++) if (rows[k]![0]! <= -1) first = k
    const list = rows.slice(first, first + ACTS)
    if (!list.length) list.push([-1e6, look, look, 0, shift])
    list[0]![0] = Math.min(list[0]![0]!, -0.001) < -0.6 ? list[0]![0]! : -1e6
    for (let k = 0; k < ACTS; k++) {
      const o = (i * ACTS + k) * ACT
      const r = list[Math.min(k, list.length - 1)]!
      w.acts[o] = k < list.length ? r[0]! : 1e9
      for (let c = 1; c < ACT; c++) w.acts[o + c] = r[c]!
    }
  }

  /**
   * How far everybody steps aside, east and north for every second. People see one another coming: whoever would pass
   * closer than an elbow's width moves to their right, or away from the other's line, and back again. It is worked out
   * from the ways they would take alone, so that no window needs to know the one before.
   */
  private givingWay(list: readonly Person[], P: Float64Array, from: number): Float64Array {
    const n = list.length
    const D = new Float64Array(n * SAMPLES * 2)
    // Those who are about at one second: place, speed, whether they walk. Neighbours are found over chains in a table.
    const [X, Y, U, V] = [new Float64Array(n), new Float64Array(n), new Float64Array(n), new Float64Array(n)]
    const walks = new Uint8Array(n)
    const group = Int32Array.from(list, (p) => p.group)
    const head = new Int32Array(8192)
    const next = new Int32Array(n)
    const slot = (cx: number, cy: number): number => ((cx * 73 + cy * 4099) & 8191) >>> 0
    let x = 0
    let y = 0
    const push = (re: number, rn: number, we: number, wn: number, reach: number, share: number): void => {
      const w2 = we * we + wn * wn
      if (w2 > 0.04) {
        const tc = -(re * we + rn * wn) / w2
        if (tc >= AHEAD || tc <= -AHEAD) return
        const w = Math.sqrt(w2)
        // The normal to the right of the other's way as seen from here; how far off its line passes
        const ne = wn / w
        const nn = -we / w
        const miss = (re + we * tc) * ne + (rn + wn * tc) * nn
        const over = reach - Math.abs(miss)
        if (over <= 0) return
        const f = 1 - (tc / AHEAD) ** 2
        const s = (miss < -0.02 ? 1 : -1) * over * f * f * share
        x += ne * s
        y += nn * s
      } else {
        const r = Math.hypot(re, rn)
        if (r < reach && r > 1e-3) {
          x -= (re / r) * (reach - r) * share
          y -= (rn / r) * (reach - r) * share
        }
      }
    }
    for (let k = 0; k < SAMPLES; k++) {
      head.fill(-1)
      const t = from + k
      for (let i = 0; i < n; i++) {
        const p = list[i]!
        walks[i] = 0
        if (t <= p.from - 0.5 || t >= p.to + 0.5) continue
        const o = (i * SAMPLES + k) * PLACE
        X[i] = P[o]!
        Y[i] = P[o + 2]!
        U[i] = V[i] = 0
        if (P[o + 7]) {
          walks[i] = 1
          const a = k > 0 ? o - PLACE : o
          const b = k < SAMPLES - 1 ? o + PLACE : o
          const f = a === o || b === o ? 1 : 0.5
          U[i] = (P[b]! - P[a]!) * f
          V[i] = (P[b + 2]! - P[a + 2]!) * f
        }
        const h = slot(Math.floor(X[i]! / CELL), Math.floor(Y[i]! / CELL))
        next[i] = head[h]!
        head[h] = i
      }
      for (let i = 0; i < n; i++) {
        if (!walks[i]) continue // Whoever stands lets the others walk round
        const o = (i * SAMPLES + k) * PLACE
        const e = X[i]!
        const no = Y[i]!
        const ve = U[i]!
        const vn = V[i]!
        x = y = 0
        const [cx, cy] = [Math.floor(e / CELL), Math.floor(no / CELL)]
        for (let dy = -2; dy <= 2; dy++) {
          for (let dx = -2; dx <= 2; dx++) {
            for (let j = head[slot(cx + dx, cy + dy)]!; j >= 0; j = next[j]!) {
              if (j === i || group[j] === group[i]) continue
              const re = X[j]! - e
              const rn = Y[j]! - no
              const far = re * re + rn * rn
              if (far > 38 || (far > 9 && !walks[j])) continue
              push(re, rn, U[j]! - ve, V[j]! - vn, ELBOW, walks[j] ? 0.5 : 1)
            }
          }
        }
        for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
          const posts = this.posts.get(key(cx + dx, cy + dy))
          if (posts) for (const post of posts) push(post.east - e, post.north - no, -ve, -vn, post.radius + 0.3, 1)
        }
        if (!x && !y) continue
        // To the side no further than the walk is wide, and never much back or forth
        const h = P[o + 3]!
        const re = Math.cos(h)
        const rn = -Math.sin(h)
        const side = Math.max(-Math.min(0.75, Math.max(0, P[o + 5]! - 0.1)), Math.min(Math.min(0.75, Math.max(0, P[o + 6]! - 0.1)), x * re + y * rn))
        const ahead = Math.max(-0.3, Math.min(0.3, x * Math.sin(h) + y * Math.cos(h)))
        D[(i * SAMPLES + k) * 2] = re * side + Math.sin(h) * ahead
        D[(i * SAMPLES + k) * 2 + 1] = rn * side + Math.cos(h) * ahead
      }
      // In a crowd some give way to one and end up on top of another: these part once more, from where they are now
      for (let i = 0; i < n; i++) {
        const d = (i * SAMPLES + k) * 2
        U[i] = X[i]! + D[d]!
        V[i] = Y[i]! + D[d + 1]!
      }
      for (let i = 0; i < n; i++) {
        if (!walks[i]) continue
        const [cx, cy] = [Math.floor(X[i]! / CELL), Math.floor(Y[i]! / CELL)]
        x = y = 0
        for (let dy = -1; dy <= 1; dy++) {
          for (let dx = -1; dx <= 1; dx++) {
            for (let j = head[slot(cx + dx, cy + dy)]!; j >= 0; j = next[j]!) {
              if (j === i) continue
              const re = U[i]! - U[j]!
              const rn = V[i]! - V[j]!
              const r = Math.hypot(re, rn)
              if (r >= TOUCH) continue
              const f = ((TOUCH - r) * (walks[j] ? 0.5 : 1)) / Math.max(r, 0.05)
              // Two in the same place part to the side
              const h = P[(i * SAMPLES + k) * PLACE + 3]!
              const turn = r < 0.05 ? (list[i]!.seed > list[j]!.seed ? 0.05 : -0.05) : 0
              x += (re + turn * Math.cos(h)) * f
              y += (rn - turn * Math.sin(h)) * f
            }
          }
        }
        const far = Math.hypot(x, y)
        if (!far) continue
        const most = Math.min(1, 0.4 / far)
        D[(i * SAMPLES + k) * 2]! += x * most
        D[(i * SAMPLES + k) * 2 + 1]! += y * most
      }
    }
    // A dog and its owner step aside together, mostly for whatever is more in the way of either
    list.forEach((dog, i) => {
      if (dog.heels === undefined) return
      const j = list.findIndex((p) => p.seed === dog.heels)
      if (j < 0) return
      for (let k = 0; k < SAMPLES; k++) {
        const [a, b] = [(i * SAMPLES + k) * 2, (j * SAMPLES + k) * 2]
        const [p, q] = [Math.hypot(D[a]!, D[a + 1]!), Math.hypot(D[b]!, D[b + 1]!)]
        for (const c of [0, 1]) D[a + c] = D[b + c] = p + q > 0 ? (D[a + c]! * p + D[b + c]! * q) / (p + q) : 0
      }
    })
    return D
  }
}

const key = (cx: number, cy: number): number => (cx + 16384) * 32768 + cy + 16384
const cell = (e: number, n: number): number => key(Math.floor(e / CELL), Math.floor(n / CELL))
