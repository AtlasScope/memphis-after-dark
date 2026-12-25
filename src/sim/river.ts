/**
 * River traffic as a pure function of time. The tracks are AIS broadcasts of whole recorded days (noon to noon); a date that
 * was recorded plays at its own clock, every other date replays the day whose water level comes closest, stretched by a few
 * seconds so that its opening passage meets each evening's blue hour. A changed river stage moves boats to the lane, the
 * bridge span and the speed that boats used at that stage. Built by pipeline/river_traffic.py.
 */
import { clamp, lerp, saturate, smoothstep } from '../core/math'
import { hash01 } from '../core/random'
import { fromLocal, localParts } from '../core/time'
import { berthAt, type LandingPlan } from './landing'

export type VesselKind = 'towboat' | 'harbour' | 'tender' | 'dredge' | 'cruise' | 'excursion' | 'pleasure' | 'patrol'
export type BargeKind = 'hopper' | 'tank' | 'deck'

export interface RawVessel {
  name?: string
  kind: VesselKind
  model: string
  scale: number
  draft: number
  tow?: { rows: number; abreast: number; barge: BargeKind; basis: 'sent' | 'rule' }
  /** The farthest that the recorded path was moved to keep her outline off banks and piers, metres. */
  moved: number
  /** Time s, east and north in quarter metres, velocity cm/s, heading in tenths of a degree, current cm/s; each as differences. */
  knots: number[][]
  /** Seconds at which it passes the M bridge and the three southern bridges. */
  gates: [number | null, number | null]
  /** 1 upstream, -1 downstream, 0 neither. */
  way: number
  /**
   * A boat that left her barges in a fleet and went on without them is in the list in parts, one behind the other: when this
   * part takes over from the one before it and when the next one does, seconds. She rests there.
   */
  joins?: [from: number | null, until: number | null]
}

export interface DayEntry {
  day: string
  file: string
  /** Local noon the recording starts at, epoch seconds. */
  from: number
  span: number
  /** River stage that day, feet. */
  stage: number
  closed: boolean
  opening: { vessel: number; at: number } | null
  note: string
  up: number
  down: number
}

export interface DayFile {
  day: string
  vessels: RawVessel[]
}

export type Water = 'low' | 'normal' | 'high'

export interface RiverIndex {
  source: string
  models: Record<string, { length: number; width: number; antenna: number }>
  days: DayEntry[]
  /** Channel line, east and north every hundred metres going upstream. */
  line: number[]
  gates: { m: number; south: number }
  /** Distance of each navigation span from the line, metres toward Tennessee. */
  spans: { m: number[]; south: number[] }
  piers: [number, number, number][]
  room: { stages: number[]; left: number[][]; right: number[][] }
  lanes: { water: Water; way: number; off: number[]; speed: number[] }[]
  fleets: [string, number, number, number, number, number, BargeKind, string][]
  docks: [string, number, number, number, number][]
  landings: LandingPlan[]
  buoys: [number, number, 'r' | 'g'][]
  lights: [number, number, string, string, string][]
}

/** One instant of a track, in metres, metres per second and radians. */
export interface Fix {
  e: number
  n: number
  ve: number
  vn: number
  h: number
  /** Surface current where it is. */
  ce: number
  cn: number
}
export const fix = (): Fix => ({ e: 0, n: 0, ve: 0, vn: 0, h: 0, ce: 0, cn: 0 })

const RAD = Math.PI / 180
/** Seconds over which a boat that enters or leaves the recording appears or goes, and barges that she takes or leaves. */
const FADE = 25
const NONE: [null, null] = [null, null]

/** Share of low, normal and high water at a stage; they pass into each other over a few feet. */
export function waterShares(stage: number): Record<Water, number> {
  const low = 1 - smoothstep(-5, -1, stage)
  const high = smoothstep(21, 28, stage)
  return { low, normal: 1 - low - high, high }
}
export const waterClass = (stage: number): Water => (stage < -3 ? 'low' : stage > 25 ? 'high' : 'normal')

/** Speed over ground in m/s that tows make at a stage, up or down the river (fitted to 314 recorded crossings). */
export const usualPace = (way: number, stage: number): number => (way > 0 ? 7.24 - 0.034 * stage : 15.24 + 0.124 * stage) / 3.6

/** Share of crossings that take each span, by direction and water (16 recorded days, 2019 to 2026). */
const SPAN_USE: Record<'m' | 'south', Record<'up' | 'down', Record<Water, number[]>>> = {
  m: { up: { low: [0.66, 0.34], normal: [0.91, 0.09], high: [0.97, 0.03] }, down: { low: [0.02, 0.98], normal: [0.01, 0.99], high: [0.06, 0.94] } },
  south: {
    up: { low: [0.57, 0.43, 0], normal: [0.06, 0.91, 0.03], high: [0.18, 0.29, 0.53] },
    down: { low: [0.98, 0.02, 0], normal: [0.97, 0.02, 0.01], high: [0.91, 0.03, 0.06] },
  },
}

/** Share of the boats bound up that take the west arch of the M bridge in low water: near the record low none did (17 October 2023). */
const westArch = (stage: number): number => 0.66 * smoothstep(-11.5, -7.5, stage)

/** The channel as a ruler: metres upstream along the line, metres to the Tennessee side of it. */
export class Channel {
  readonly count: number
  constructor(private p: number[]) {
    this.count = p.length / 2
  }
  /** Nearest place on the line. */
  project(e: number, n: number): { s: number; d: number } {
    const p = this.p
    let best = Infinity
    let k = 0
    for (let i = 0; i < p.length; i += 2) {
      const q = (p[i]! - e) ** 2 + (p[i + 1]! - n) ** 2
      if (q < best) {
        best = q
        k = i / 2
      }
    }
    let out = { s: 0, d: Infinity }
    for (let i = Math.max(0, k - 1); i <= Math.min(this.count - 2, k); i++) {
      const [ax, ay, bx, by] = [p[i * 2]!, p[i * 2 + 1]!, p[i * 2 + 2]!, p[i * 2 + 3]!]
      const l = Math.hypot(bx - ax, by - ay)
      const u = clamp(((e - ax) * (bx - ax) + (n - ay) * (by - ay)) / (l * l), 0, 1)
      const [x, y] = [ax + (bx - ax) * u, ay + (by - ay) * u]
      const off = Math.hypot(e - x, n - y)
      if (off < Math.abs(out.d)) out = { s: (i + u) * 100, d: off * Math.sign((e - ax) * (by - ay) - (n - ay) * (bx - ax) || 1) }
    }
    return out
  }
  /** Unit vector pointing upstream, smoothed over a few hundred metres. */
  along(s: number): [number, number] {
    const k = clamp(s / 100, 1.5, this.count - 2.5)
    const [ax, ay] = this.at((k - 1.5) * 100)
    const [bx, by] = this.at((k + 1.5) * 100)
    const l = Math.hypot(bx - ax, by - ay)
    return [(bx - ax) / l, (by - ay) / l]
  }
  at(s: number): [number, number] {
    const k = clamp(s / 100, 0, this.count - 1.001)
    const i = Math.floor(k)
    const u = k - i
    return [lerp(this.p[i * 2]!, this.p[i * 2 + 2]!, u), lerp(this.p[i * 2 + 1]!, this.p[i * 2 + 3]!, u)]
  }
}

/** One vessel's recorded day. */
export class Track {
  readonly t: Float64Array
  private v: Float64Array[]
  /** Metres made ahead through the water until each knot, and the speed there; negative while she backs. */
  private made: Float64Array
  private pace: Float64Array
  /** Metres over ground since the last stop and to the next one, for each knot. */
  private since: Float64Array
  private until: Float64Array

  constructor(raw: RawVessel) {
    const scale = [1, 0.25, 0.25, 0.01, 0.01, 0.1 * RAD, 0.01, 0.01]
    const columns = raw.knots.map((c, k) => {
      let sum = 0
      return Float64Array.from(c, (d) => (sum += d) * scale[k]!)
    })
    this.t = columns[0]!
    this.v = columns
    const [, , , ve, vn, hd, ce, cn] = columns as [Float64Array, Float64Array, Float64Array, Float64Array, Float64Array, Float64Array, Float64Array, Float64Array]
    this.pace = this.t.map((_, k) => (ve[k]! - ce[k]!) * Math.sin(hd[k]!) + (vn[k]! - cn[k]!) * Math.cos(hd[k]!))
    let sum = 0
    this.made = this.t.map((t, k) => (sum += k ? ((t - this.t[k - 1]!) * (this.pace[k]! + this.pace[k - 1]!)) / 2 : 0))
    const speed = this.t.map((_, k) => Math.hypot(ve[k]!, vn[k]!))
    const way = (k: number) => ((this.t[k]! - this.t[k - 1]!) * (speed[k]! + speed[k - 1]!)) / 2
    const [since, until] = [new Float64Array(this.t.length).fill(1e6), new Float64Array(this.t.length).fill(1e6)]
    for (let k = 0; k < since.length; k++) since[k] = speed[k]! < 0.3 ? 0 : k ? since[k - 1]! + way(k) : 1e6
    for (let k = until.length - 1; k >= 0; k--) until[k] = speed[k]! < 0.3 ? 0 : k < until.length - 1 ? until[k + 1]! + way(k + 1) : 1e6
    this.since = since
    this.until = until
  }
  get first(): number {
    return this.t[0]!
  }
  get last(): number {
    return this.t[this.t.length - 1]!
  }

  /** The knot before a time that lies in the recording. */
  private before(t: number): number {
    let a = 0
    let b = this.t.length - 1
    while (b - a > 1) {
      const m = (a + b) >> 1
      if (this.t[m]! <= t) a = m
      else b = m
    }
    return a
  }

  /** Metres made ahead through the water since the recording began. Paddle wheels turn by it, backwards when she backs out. */
  through(time: number): number {
    const t = clamp(time, this.first, this.last)
    const a = this.before(t)
    const h = Math.max(this.t[a + 1]! - this.t[a]!, 1e-6)
    const x = t - this.t[a]!
    return this.made[a]! + x * (this.pace[a]! + ((this.pace[a + 1]! - this.pace[a]!) * x) / (2 * h))
  }

  /** How far she has come since she last lay still, and how far she goes until she does again, metres. */
  stops(time: number): [since: number, until: number] {
    const t = clamp(time, this.first, this.last)
    const a = this.before(t)
    const u = (t - this.t[a]!) / Math.max(this.t[a + 1]! - this.t[a]!, 1e-6)
    return [lerp(this.since[a]!, this.since[a + 1]!, u), lerp(this.until[a]!, this.until[a + 1]!, u)]
  }

  /** Position between the records: cubic pieces that keep position and velocity. */
  at(time: number, out: Fix): Fix {
    const t = clamp(time, this.first, this.last)
    const a = this.before(t)
    const b = a + 1
    const h = Math.max(this.t[b]! - this.t[a]!, 1e-6)
    const u = clamp((t - this.t[a]!) / h, 0, 1)
    const [, e, n, ve, vn, hd, ce, cn] = this.v as [Float64Array, Float64Array, Float64Array, Float64Array, Float64Array, Float64Array, Float64Array, Float64Array]
    const w = u * u
    const h00 = (1 + 2 * u) * (1 - u) * (1 - u)
    const h10 = u * (1 - u) * (1 - u) * h
    const h01 = w * (3 - 2 * u)
    const h11 = w * (u - 1) * h
    out.e = h00 * e[a]! + h10 * ve[a]! + h01 * e[b]! + h11 * ve[b]!
    out.n = h00 * n[a]! + h10 * vn[a]! + h01 * n[b]! + h11 * vn[b]!
    out.ve = lerp(ve[a]!, ve[b]!, u)
    out.vn = lerp(vn[a]!, vn[b]!, u)
    out.h = lerp(hd[a]!, hd[b]!, u)
    out.ce = lerp(ce[a]!, ce[b]!, u)
    out.cn = lerp(cn[a]!, cn[b]!, u)
    return out
  }
}

export interface Day {
  entry: DayEntry
  vessels: RawVessel[]
  tracks: Track[]
  /** For each vessel the first part of the same boat's record: herself, unless she took or left barges on the way. */
  whole: number[]
  /** Whether the boat is there all day and ends in the place where she began, so that the repeated day has no seam for her. */
  round: boolean[]
  /** When the boat's record ends, a day earlier: where the day repeats, she does not appear before that. */
  again: number[]
}

/** Which recording plays, and where its clock stands. */
export interface Choice {
  entry: DayEntry
  /** Seconds after the recording's start. */
  t: number
  /** The scene's own date is the recorded one. */
  exact: boolean
  /** The repeated day comes round without a break. */
  loop: boolean
  /** The scene's own date (2026-12-24) and the river stage on it, feet. */
  day: string
  water: number
}

/** When the piece of recording that plays was made, ms. The repeated day starts again where it ends. */
export const recordedAt = (choice: Choice): number => (choice.entry.from + (choice.t % choice.entry.span)) * 1000

export interface Boat {
  /** Names it in links. */
  id: string
  raw: RawVessel
  day: Day
  track: Track
  /** Time on its own track, seconds. */
  t: number
  /** Seconds of its own time for each second of the scene. */
  pace: number
  at: Fix
  fade: number
  /** She stays all day and ends where she began. */
  round: boolean
  /** How much of her barges shows: they come and go where she takes or leaves them. */
  load: number
  /** Metres it was moved from where it was recorded. */
  moved: number
  /** Fixes everything about her that nobody recorded. */
  seed: number
  /** A riverboat's berth: where her antenna was recorded there, and how far off that place is now, as the landing moves with the river. */
  berth: { e: number; n: number; de: number; dn: number; dh: number } | null
}

const hashText = (s: string): number => {
  let h = 2166136261
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619)
  return h >>> 0
}
export const seedOf = (raw: RawVessel, k: number): number => (raw.name ? hashText(raw.name) : 977 + k * 31)

export class Traffic {
  readonly channel: Channel
  readonly days = new Map<string, Day>()
  /** Blue hours by local date: finding one takes a search for the sun, and the channel asks for thousands of moments. */
  private blue = new Map<string, number>()
  private asked: ((ms: number) => number) | null = null

  /** `speed` is the mean speed of the river at a stage; only its ratio between two stages matters here. */
  constructor(
    readonly index: RiverIndex,
    private speed: (stage: number) => number = (ft) => 3.1 + 0.075 * clamp(ft, -12, 48),
  ) {
    this.channel = new Channel(index.line)
  }

  put(file: DayFile): void {
    const entry = this.index.days.find((d) => d.day === file.day)
    if (!entry) return
    const { vessels } = file
    const whole: number[] = []
    vessels.forEach((v, k) => whole.push(typeof v.joins?.[0] === 'number' ? whole[k - 1]! : k))
    const tracks = vessels.map((v) => new Track(v))
    const [a, b] = [fix(), fix()]
    const closed = tracks.map((first, k) => {
      const last = tracks[whole.lastIndexOf(k)]
      if (!last || first.first > 0 || last.last < entry.span) return false
      first.at(first.first, a)
      last.at(last.last, b)
      return Math.hypot(a.e - b.e, a.n - b.n) < 3 && Math.cos(a.h - b.h) > 0.99
    })
    const again = whole.map((k) => tracks[whole.lastIndexOf(k)]!.last - entry.span)
    this.days.set(file.day, { entry, vessels, whole, tracks, round: whole.map((k) => closed[k]!), again })
  }

  /**
   * The recording for a moment. `opening` gives the blue hour of a date, `usual` the river stage of the date itself (not of
   * the lever, so that pulling it changes the boats on the river rather than swapping them).
   */
  choose(ms: number, closed: boolean, opening: (ms: number) => number, usual: (ms: number) => number): Choice {
    const s = ms / 1000
    const p = localParts(ms)
    const days = this.index.days
    const own = { day: `${p.year}-${String(p.month).padStart(2, '0')}-${String(p.day).padStart(2, '0')}`, water: usual(ms) }
    if (closed) {
      const entry = days.find((d) => d.closed)
      if (entry) {
        const t = s - entry.from
        if (t >= 0 && t < entry.span) return { entry, t, exact: true, loop: false, ...own }
        // Any other date holds the same queue at the same time of day.
        const noon = fromLocal(p.year, p.month, p.day - (p.hour < 12 ? 1 : 0), 12) / 1000
        return { entry, t: clamp(s - noon, 0, entry.span - 1), exact: false, loop: true, ...own }
      }
    }
    const open = days.filter((d) => !d.closed)
    const same = open.find((d) => s >= d.from && s < d.from + d.span)
    if (same) return { entry: same, t: s - same.from, exact: true, loop: false, ...own }
    if (opening !== this.asked || this.blue.size > 400) this.blue.clear()
    this.asked = opening
    const blue = (shift: number): number => {
      const key = `${p.year} ${p.month} ${p.day + shift}`
      let at = this.blue.get(key)
      if (at === undefined) this.blue.set(key, (at = opening(fromLocal(p.year, p.month, p.day + shift, 12))))
      return at
    }
    let a = blue(0)
    let b
    if (ms < a) [a, b] = [blue(-1), a]
    else b = blue(1)
    const share = (ms - a) / (b - a)
    // When rising or falling water calls for another recording, the change comes toward noon, not in the evening.
    const stage = usual(share < 0.78 ? a : b)
    const entry = open.reduce((x, y) => (Math.abs(y.stage - stage) < Math.abs(x.stage - stage) - 0.01 ? y : x))
    return { entry, t: (entry.opening?.at ?? 0) + share * entry.span, exact: false, loop: true, ...own }
  }

  /**
   * Everything that is under way or lying in the recording at this moment, or only the boat that `only` is a part of. Null
   * until the day has arrived.
   */
  boats(choice: Choice, stage: number, only = -1): Boat[] | null {
    const day = this.days.get(choice.entry.day)
    if (!day) return null
    const { span, closed } = day.entry
    const moored = closed || Math.abs(stage - day.entry.stage) < 1.5
    const out: Boat[] = []
    day.vessels.forEach((raw, k) => {
      if (only >= 0 && day.whole[k] !== day.whole[only]) return
      const track = day.tracks[k]!
      const [from, until] = raw.joins ?? NONE
      for (const turn of choice.loop ? [0, -1] : [0]) {
        const scene = choice.t + turn * span
        const round = day.round[k]!
        const [t, pace] = round ? [scene, 1] : this.clock(raw, track, scene, day.entry.stage, stage)
        const begin = from ?? (choice.loop ? Math.max(track.first, day.again[k]!) : track.first)
        const end = until ?? track.last
        if (t < begin || t > end || t === until || (choice.loop && round && t === end)) continue
        // Boats that stay are there all day; the others dissolve where their recording begins and ends. Two parts of one
        // record meet in the same place, unless another stage has moved them.
        const starts = from !== null ? moored : round || (!choice.loop && track.first <= 0 && track.first > -60)
        const ends = until !== null ? moored : round || (!choice.loop && track.last >= span - 1 && track.last < span + 60)
        const fade = Math.min(starts ? 1 : saturate((t - begin) / FADE), ends ? 1 : saturate((end - t) / FADE))
        if (fade <= 0) continue
        const load = Math.min(from === null ? 1 : saturate((t - from) / FADE), until === null ? 1 : saturate((until - t) / FADE))
        const boat: Boat = {
          id: `${day.entry.day}-${day.whole[k]}`,
          raw,
          day,
          track,
          t,
          pace,
          at: fix(),
          fade,
          round,
          load,
          moved: 0,
          seed: seedOf(raw, day.whole[k]!),
          berth: this.berth(raw, choice, stage),
        }
        boat.moved = this.place(boat, 0, stage, boat.at)
        out.push(boat)
      }
    })
    return out
  }

  /**
   * The time on a boat's own track, and how fast it runs. At another stage she passes the bridge when she did, faster or slower
   * than she was, and is back in step with her record farther off: there she meets, waits for and leaves the others as she did.
   */
  private clock(raw: RawVessel, track: Track, scene: number, known: number, stage: number): [t: number, pace: number] {
    if (!raw.way || Math.abs(stage - known) < 1.5) return [scene, 1]
    const more = usualPace(raw.way, stage) / usualPace(raw.way, known) - 1
    const [from, hub, until] = this.passage(raw, track)
    const d = scene - hub
    const x = Math.min(1, d / ((d < 0 ? from : until) - hub))
    return [scene + d * more * (1 - x) ** 2, 1 + more * (1 - x) * (1 - 3 * x)]
  }

  private passages = new WeakMap<RawVessel, [from: number, hub: number, until: number]>()
  /** When she passes the bridge, and how long before and after it she is on her way: at most forty minutes, and not beyond a stop. */
  private passage(raw: RawVessel, track: Track): [from: number, hub: number, until: number] {
    const known = this.passages.get(raw)
    if (known) return known
    const hub = raw.gates[0] ?? raw.gates[1] ?? (track.first + track.last) / 2
    const at = fix()
    const free = (way: number): number => {
      const end = raw.joins?.[way < 0 ? 0 : 1] ?? null
      let t = hub
      while (Math.abs(t - hub) < 2400 && (end === null || (end - t) * way > 30)) {
        track.at((t += 30 * way), at)
        if (Math.hypot(at.ve, at.vn) < 0.4) break
      }
      return t === hub ? hub + way : t
    }
    const found: [number, number, number] = [free(-1), hub, free(1)]
    this.passages.set(raw, found)
    return found
  }

  private berth(raw: RawVessel, { entry, day, water }: Choice, stage: number): Boat['berth'] {
    if (raw.kind !== 'excursion' || !raw.name) return null
    // Boats keep to the recorded stage while the lever is not used; the landing lies in the water that is seen.
    const seen = stage + (water - entry.stage) * (1 - smoothstep(0, 1.5, Math.abs(stage - entry.stage)))
    const was = berthAt(this.index.landings, entry.day, entry.stage, raw.name)
    const is = berthAt(this.index.landings, day, seen, raw.name)
    if (!was || !is) return null
    const { length, antenna } = this.index.models[raw.model]!
    const ahead = (length / 2 - antenna) * raw.scale
    const e = was.e + Math.sin(was.h) * ahead
    const n = was.n + Math.cos(was.h) * ahead
    return { e, n, de: is.e + Math.sin(is.h) * ahead - e, dn: is.n + Math.cos(is.h) * ahead - n, dh: Math.atan2(Math.sin(is.h - was.h), Math.cos(is.h - was.h)) }
  }

  /** Where a boat was some seconds ago (or will be, for negative ones). Returns how far that is from the recorded place. */
  place(boat: Boat, ago: number, stage: number, out: Fix, seed = boat.seed): number {
    const { track, berth } = boat
    const t = boat.t - ago * boat.pace
    track.at(t, out)
    out.ve *= boat.pace
    out.vn *= boat.pace
    const home = berth ? 1 - smoothstep(60, 300, Math.hypot(out.e - berth.e, out.n - berth.n)) : 0
    const moved = home < 1 ? this.lever(boat, t, stage, out, seed, 1 - home) : 0
    if (!berth || home <= 0) return moved
    out.e += berth.de * home
    out.n += berth.dn * home
    out.h += berth.dh * home
    return Math.max(moved, Math.hypot(berth.de, berth.dn) * home)
  }

  /** What another stage than the recorded one changes about a place, in the given share. */
  private lever({ raw, day, track }: Boat, t: number, stage: number, out: Fix, seed: number, share: number): number {
    const known = day.entry.stage
    const change = Math.abs(stage - known)
    if (change < 1.5 || day.entry.closed) return 0
    const flow = this.speed(stage) / this.speed(known)
    out.ce *= flow
    out.cn *= flow
    const { s, d } = this.channel.project(out.e, out.n)
    if (Math.abs(d) > 1100) return 0 // in a harbour, not on the river
    // A boat that lies still stays where she was recorded, among the others there: only on her way she changes to the lane of this stage.
    const [since, until] = track.stops(t)
    const under = (more: number) => smoothstep(0, 1500, Math.min(since + more, until - more))
    const [full, otherSpan] = this.shift(raw, seed, s, d, known, stage, under(0))
    const shift = full * share
    const other = otherSpan * share
    if (Math.abs(shift) < 0.05) return 0
    const ahead = this.shift(raw, seed, s + 60, d, known, stage, under(60 * raw.way))[0] * share
    const [ue, un] = this.channel.along(s)
    // Toward Tennessee is to the right of upstream.
    out.e += un * shift
    out.n -= ue * shift
    if (raw.way) {
      const slope = (ahead - shift) / 60
      // The recorded angle belongs to the recorded span; through another one the tow runs straight.
      const straight = Math.atan2(ue, un) + (raw.way > 0 ? 0 : Math.PI)
      out.h += Math.atan(slope) + Math.atan2(Math.sin(straight - out.h), Math.cos(straight - out.h)) * other
      const going = out.ve * ue + out.vn * un
      out.ve += un * slope * going
      out.vn -= ue * slope * going
    }
    return Math.abs(shift)
  }

  /** The water's edge beside a place, toward Arkansas (-1) or Tennessee (1), at a stage. */
  bank(e: number, n: number, side: number, stage: number): [number, number] {
    const { s } = this.channel.project(e, n)
    const d = this.room(stage, s)[side < 0 ? 0 : 1] + side * 22
    const [x, y] = this.channel.at(s)
    const [ue, un] = this.channel.along(s)
    return [x + un * d, y - ue * d]
  }

  /** How far to the side a boat runs at this stage compared with the recorded one. */
  private shift(raw: RawVessel, seed: number, s: number, d: number, known: number, stage: number, under: number): [metres: number, otherSpan: number] {
    let shift = 0
    let other = 0
    if (raw.way) {
      shift = (this.lane(raw.way, stage, s) - this.lane(raw.way, known, s)) * under
      for (const [name, at] of [
        ['m', this.index.gates.m],
        ['south', this.index.gates.south],
      ] as const) {
        const w = 1 - smoothstep(620, 1600, Math.abs(s - at))
        if (w <= 0) continue
        const [to, share] = this.span(raw, seed, name, known, stage, d)
        shift = lerp(shift, to, w)
        other = lerp(other, share, w)
      }
    }
    // Nobody runs where there is less than three metres of water.
    const half = raw.tow ? raw.tow.abreast * 5.6 + 8 : 12
    const [lo, hi] = this.room(stage, s)
    const want = d + shift
    const held = hi - lo > half * 2 ? clamp(want, lo + half, hi - half) : (lo + hi) / 2
    const [lo0, hi0] = this.room(known, s)
    // A boat recorded outside these limits (at a dock) keeps its distance from the bank.
    const spare = want < held ? Math.max(0, lo0 + half - d) : Math.max(0, d - hi0 + half)
    return [shift + (held - want) * saturate(1 - spare / 60), other]
  }

  /** The way over to the bridge span that boats use at this stage. */
  private span(raw: RawVessel, seed: number, gate: 'm' | 'south', known: number, stage: number, d: number): [metres: number, otherSpan: number] {
    const centres = this.index.spans[gate]
    const at = raw.gates[gate === 'm' ? 0 : 1]
    if (at === null) return [this.lane(raw.way, stage, this.index.gates[gate]) - this.lane(raw.way, known, this.index.gates[gate]), 0]
    const index = this.recorded(raw, gate)
    const use = SPAN_USE[gate][raw.way > 0 ? 'up' : 'down']
    const pick = (water: Water): number => {
      const roll = hash01(seed, gate === 'm' ? 1 : 2, water === 'low' ? 1 : water === 'high' ? 3 : 2)
      const same = water === waterClass(known)
      if (gate === 'm' && raw.way > 0 && water === 'low') {
        const west = roll < westArch(stage)
        return same && west === roll < westArch(known) ? index : west ? 0 : 1
      }
      if (same) return index
      let sum = 0
      return Math.max(
        0,
        use[water].findIndex((p) => roll < (sum += p)),
      )
    }
    // Each boat changes over at a stage of its own, and at once: anything between two spans is a pier.
    const edge = hash01(seed, 5) * 3 - 1.5
    const k = pick(stage < -3 + edge ? 'low' : stage > 25 + edge ? 'high' : 'normal')
    // Close to the middle of the other span: some of them are narrower than the recorded one.
    return k === index ? [0, 0] : [centres[k]! + (d - centres[index]!) * 0.3 - d, 1]
  }
  private spanOf = new WeakMap<RawVessel, { m: number; south: number }>()
  /** Which span the recorded passage took. */
  private recorded(raw: RawVessel, gate: 'm' | 'south'): number {
    let known = this.spanOf.get(raw)
    if (!known) {
      const track = [...this.days.values()].flatMap((d) => d.vessels.map((v, k) => [v, d.tracks[k]!] as const)).find(([v]) => v === raw)![1]
      const nearest = (at: number | null, centres: number[]) => {
        if (at === null) return 0
        const f = track.at(at, fix())
        const { d } = this.channel.project(f.e, f.n)
        return centres.reduce((b, c, k) => (Math.abs(c - d) < Math.abs(centres[b]! - d) ? k : b), 0)
      }
      known = { m: nearest(raw.gates[0], this.index.spans.m), south: nearest(raw.gates[1], this.index.spans.south) }
      this.spanOf.set(raw, known)
    }
    return known[gate]
  }

  /** Metres from the line at which boats of one direction run, by the water. */
  private lane(way: number, stage: number, s: number): number {
    const share = waterShares(stage)
    let sum = 0
    for (const l of this.index.lanes) {
      if (l.way !== way || share[l.water] <= 0) continue
      const k = clamp(s / 500, 0, l.off.length - 1.001)
      const i = Math.floor(k)
      sum += share[l.water] * lerp(l.off[i]!, l.off[i + 1]!, k - i)
    }
    return sum
  }

  /** Limits of water three metres deep on either side of the line. */
  room(stage: number, s: number): [number, number] {
    const { stages, left, right } = this.index.room
    const f = clamp(stage, stages[0]!, stages.at(-1)! - 0.001)
    const j = Math.max(0, stages.findIndex((v) => v > f) - 1)
    const v = (f - stages[j]!) / (stages[j + 1]! - stages[j]!)
    const k = clamp(s / 100, 0, left[0]!.length - 1.001)
    const i = Math.floor(k)
    const read = (side: number[][]) => lerp(lerp(side[j]![i]!, side[j]![i + 1]!, k - i), lerp(side[j + 1]![i]!, side[j + 1]![i + 1]!, k - i), v)
    return [read(left), read(right)]
  }
}
