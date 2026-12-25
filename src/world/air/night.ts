/**
 * One recorded night of aircraft, unpacked. Times are seconds after 18:00 on the clock of Memphis; positions are
 * world metres (east, north, height above the gauge zero). Written by pipeline/air_traffic.py.
 */
export const MAGIC = 0x4144414d
export const DAY = 86400
/** What a flight does: land or leave here, practise here, the same at a small field nearby, or pass by. */
export const LANDS = 0
export const LEAVES = 1
export const PASSES = 6
const BUCKET = 300

export interface AircraftType {
  /** What to call it. Private aircraft only get their kind. */
  name: string
  /** Which model stands for it, and its length relative to that model. */
  model: string
  scale: number
  cls: string
}

export interface Flight {
  index: number
  kind: number
  type: AircraftType
  /** Operator code and name, for airlines and cargo carriers only. */
  op: string
  operator: string
  /** Where it comes from or goes to, where known. */
  place: string
  call: string
  runway: string
  /** Touchdown or lift-off. */
  event: number
  /** Start of the take-off run, or 0. */
  roll: number
  /** First and last measured second. Outside them the track is reconstructed. */
  first: number
  last: number
  from: number
  to: number
  t0: number
  t1: number
  medical: string | null
  /** A helicopter stays on its pad until this second. */
  stay: number
  /** Abandoned approaches before the landing, and the second when the last of them was lowest, or 0. */
  around: number
  low: number
}

export interface Night {
  date: string
  flights: Flight[]
  t: Float32Array
  x: Float32Array
  y: Float32Array
  z: Float32Array
  /** Slopes of the curve at the knots. */
  mx: Float32Array
  my: Float32Array
  mz: Float32Array
  buckets: Flight[][]
}

export interface Sample {
  x: number
  y: number
  z: number
  vx: number
  vy: number
  vz: number
}

/** Reads the zigzag varints that every column is written in. */
export class Reader {
  private i: number

  constructor(
    private bytes: Uint8Array,
    at = 0,
  ) {
    this.i = at
  }

  next(): number {
    let u = 0
    let k = 1
    for (;;) {
      const b = this.bytes[this.i++]!
      u += (b & 127) * k
      if (b < 128) break
      k *= 128
    }
    return u % 2 ? -(u + 1) / 2 : u / 2
  }

  column(n: number): Int32Array {
    const out = new Int32Array(n)
    for (let i = 0; i < n; i++) out[i] = this.next()
    return out
  }
}

/** Splits a file into its header and its columns. */
export function opened<T>(buffer: ArrayBuffer): { head: T; read: Reader } {
  const v = new DataView(buffer)
  if (v.getUint32(0, true) !== MAGIC) throw new Error('Not a night of aircraft')
  const n = v.getUint32(4, true)
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 8, n))) as T
  return { head, read: new Reader(new Uint8Array(buffer), 8 + n) }
}

interface Head {
  date: string
  n: number
  types: [string, string, number, string][]
  ops: [string, string][]
  places: string[]
  calls: string[]
  medical: [number, string][]
  stay: [number, number][]
  around: [number, number][]
}

export function decodeNight(buffer: ArrayBuffer, runways: readonly string[]): Night {
  const { head, read } = opened<Head>(buffer)
  const n = head.n
  const [kind, type, op, place, runway, event, run, before, after, knots, start] = Array.from({ length: 11 }, () => read.column(n)) as [
    Int32Array,
    Int32Array,
    Int32Array,
    Int32Array,
    Int32Array,
    Int32Array,
    Int32Array,
    Int32Array,
    Int32Array,
    Int32Array,
    Int32Array,
  ]
  const total = knots.reduce((a, b) => a + b, 0)
  const night: Night = {
    date: head.date,
    flights: [],
    t: new Float32Array(total),
    x: new Float32Array(total),
    y: new Float32Array(total),
    z: new Float32Array(total),
    mx: new Float32Array(total),
    my: new Float32Array(total),
    mz: new Float32Array(total),
    buckets: Array.from({ length: Math.ceil(DAY / BUCKET) + 1 }, () => []),
  }
  const { t } = night
  const types: AircraftType[] = head.types.map(([name, model, scale, cls]) => ({ name, model, scale, cls }))
  let at = 0
  let t0 = 0
  for (let i = 0; i < n; i++) {
    t0 += start[i]!
    t[at] = t0
    for (let k = 1; k < knots[i]!; k++) t[at + k] = t[at + k - 1]! + read.next()
    at += knots[i]!
  }
  // Each knot is stored as its distance from where the previous step would have led.
  for (const [out, unit] of [
    [night.x, 0.5],
    [night.y, 0.5],
    [night.z, 0.25],
  ] as const) {
    at = 0
    for (let i = 0; i < n; i++) {
      let v = read.next()
      out[at] = v * unit
      let step = 0
      for (let k = 1; k < knots[i]!; k++) {
        const j = at + k
        const guess = k > 1 ? roundEven((step / Math.max(t[j - 1]! - t[j - 2]!, 1)) * (t[j]! - t[j - 1]!)) : 0
        step = guess + read.next()
        v += step
        out[j] = v * unit
      }
      at += knots[i]!
    }
  }
  at = 0
  const medical = new Map(head.medical)
  const stay = new Map(head.stay)
  const around = new Map(head.around)
  for (let i = 0; i < n; i++) {
    const from = at
    const to = at + knots[i]!
    at = to
    slopes(t, night.x, night.mx, from, to)
    slopes(t, night.y, night.my, from, to)
    steadied(t, night.x, night.y, night.mx, night.my, from, to)
    // The run of a take-off begins from standing still.
    if (run[i]!) night.mx[from] = night.my[from] = 0
    slopes(t, night.z, night.mz, from, to)
    const o = op[i]! ? head.ops[op[i]! - 1]! : ['', '']
    const f: Flight = {
      index: i,
      kind: kind[i]!,
      type: types[type[i]!]!,
      op: o[0]!,
      operator: o[1]!,
      place: place[i]! ? head.places[place[i]! - 1]! : '',
      call: head.calls[i]!,
      runway: runway[i]! ? runways[runway[i]! - 1]! : '',
      event: event[i]! / 10,
      roll: run[i]! ? (event[i]! - run[i]!) / 10 : 0,
      first: t[from]! + before[i]!,
      last: t[to - 1]! - after[i]!,
      from,
      to,
      t0: t[from]!,
      t1: t[to - 1]!,
      medical: medical.get(i) ?? null,
      stay: stay.get(i) ?? 0,
      around: around.get(i) ?? 0,
      low: 0,
    }
    if (f.around) f.low = lowest(night, f)
    night.flights.push(f)
    const end = Math.max(f.t1, f.stay)
    for (let b = Math.max(0, Math.floor(f.t0 / BUCKET)); b <= Math.min(night.buckets.length - 1, Math.floor(end / BUCKET)); b++) night.buckets[b]!.push(f)
  }
  return night
}

/** When an approach that was given up came closest to the ground: the lowest knot well before the landing itself. */
function lowest(n: Night, f: Flight): number {
  let low = 400
  let when = 0
  for (let i = f.from; i < f.to && n.t[i]! < f.event - 420; i++) {
    if (n.z[i]! >= low || Math.hypot(n.x[i]! - 7400, n.y[i]! + 11600) > 6000) continue
    low = n.z[i]!
    when = n.t[i]!
  }
  return when
}

/** Halves go to the even neighbour, as in the packing script. */
function roundEven(v: number): number {
  const r = Math.round(v)
  return Math.abs(v % 1) === 0.5 && r % 2 !== 0 ? r - 1 : r
}

/** Slopes of a cubic curve through unevenly spaced knots: neighbouring differences, weighted by time. */
export function slopes(t: Float32Array, v: Float32Array, m: Float32Array, from: number, to: number): void {
  if (to - from < 2) return
  const d = (i: number) => (v[i + 1]! - v[i]!) / Math.max(t[i + 1]! - t[i]!, 1e-3)
  m[from] = d(from)
  m[to - 1] = d(to - 2)
  for (let i = from + 1; i < to - 1; i++) {
    const h0 = t[i]! - t[i - 1]!
    const h1 = t[i + 1]! - t[i]!
    m[i] = (d(i - 1) * h1 + d(i) * h0) / (h0 + h1)
  }
}

/** Keeps the curve from swinging back where somebody stands still or sets off: no knot is passed at over three times the slower speed beside it. */
export function steadied(t: Float32Array, x: Float32Array, y: Float32Array, mx: Float32Array, my: Float32Array, from: number, to: number): void {
  const pace = (i: number) => Math.hypot(x[i + 1]! - x[i]!, y[i + 1]! - y[i]!) / Math.max(t[i + 1]! - t[i]!, 1e-3)
  for (let i = from; i < to; i++) {
    const most = 3 * Math.min(i > from ? pace(i - 1) : Infinity, i < to - 1 ? pace(i) : Infinity)
    const v = Math.hypot(mx[i]!, my[i]!)
    if (v <= most) continue
    mx[i]! *= most / v
    my[i]! *= most / v
  }
}

/** Index of the last knot at or before `t`, never the very last one. */
export function knotAt(times: Float32Array, from: number, to: number, t: number): number {
  let lo = from
  let hi = to - 2
  while (lo < hi) {
    const m = (lo + hi + 1) >> 1
    if (times[m]! <= t) lo = m
    else hi = m - 1
  }
  return lo
}

/** Position and velocity on the recorded curve; clamped to its ends. */
export function sample(n: Night, f: Flight, time: number, out: Sample): Sample {
  const t = time < f.t0 ? f.t0 : time > f.t1 ? f.t1 : time
  if (f.to - f.from < 2) {
    out.x = n.x[f.from]!
    out.y = n.y[f.from]!
    out.z = n.z[f.from]!
    out.vx = out.vy = out.vz = 0
    return out
  }
  const i = knotAt(n.t, f.from, f.to, t)
  const h = Math.max(n.t[i + 1]! - n.t[i]!, 1e-3)
  const s = (t - n.t[i]!) / h
  const s2 = s * s
  const s3 = s2 * s
  const a = 2 * s3 - 3 * s2 + 1
  const b = (s3 - 2 * s2 + s) * h
  const c = 3 * s2 - 2 * s3
  const d = (s3 - s2) * h
  const da = (6 * s2 - 6 * s) / h
  const db = 3 * s2 - 4 * s + 1
  const dd = 3 * s2 - 2 * s
  out.x = a * n.x[i]! + b * n.mx[i]! + c * n.x[i + 1]! + d * n.mx[i + 1]!
  out.y = a * n.y[i]! + b * n.my[i]! + c * n.y[i + 1]! + d * n.my[i + 1]!
  out.z = a * n.z[i]! + b * n.mz[i]! + c * n.z[i + 1]! + d * n.mz[i + 1]!
  out.vx = da * (n.x[i]! - n.x[i + 1]!) + db * n.mx[i]! + dd * n.mx[i + 1]!
  out.vy = da * (n.y[i]! - n.y[i + 1]!) + db * n.my[i]! + dd * n.my[i + 1]!
  out.vz = da * (n.z[i]! - n.z[i + 1]!) + db * n.mz[i]! + dd * n.mz[i + 1]!
  return out
}

/** Flights that exist at a moment, helicopters waiting on a pad included. */
export function aloft(n: Night, t: number, out: Flight[]): Flight[] {
  out.length = 0
  const b = n.buckets[Math.max(0, Math.min(n.buckets.length - 1, Math.floor(t / BUCKET)))]!
  for (const f of b) if (t >= f.t0 && t <= Math.max(f.t1, f.stay)) out.push(f)
  return out
}
