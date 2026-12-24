/**
 * A plucked string: a delay line one period long with losses in the loop (after Karplus, Strong, Jaffe and Smith).
 * The pluck is the smoothed rectangle that an ideal plucked string carries round, the magnetic pickup hears it at one
 * point, and the string swings in two planes that are a hair out of tune and die away at different speeds.
 */
import { gauss, rng, TAU, type Rng } from './core'

export interface Touch {
  /** Seconds from the start. */
  at: number
  /** Pitch as a MIDI number, fractions allowed. */
  midi: number
  /** How hard, 0..1. */
  force: number
  /** Seconds until the string is stopped. */
  hold: number
  /** Hammered on, pulled off or slid to: the string keeps moving and only its length changes. */
  legato?: boolean
  /** Pitch gestures: [seconds after the touch, semitones above `midi`], joined by smooth curves. */
  bend?: readonly (readonly [number, number])[]
  /** Finger vibrato: depth in semitones, reached gently after a moment. */
  vibrato?: number
}

export interface StringMake {
  /** Seconds for the fundamental to fall by 60 dB at `ref`, and how many halvings of that for every octave up. */
  ring: number
  ref: number
  ringSlope: number
  /** Loss of the upper partials in the loop, 0 bright .. 0.6 dull. */
  dull: number
  /** Pitch of the open string: fretting shortens it, which moves the pick and the pickup towards its middle. */
  open: number
  /** Where along the open string it is picked and heard, as shares of its length from the bridge. */
  pickAt: number
  pickupAt: number
  /** Edge of the pick in milliseconds at full force; softer strokes are rounder. */
  edge: number
  /** Scrape of the pick or finger. */
  scrape: number
  /** Seconds to fall silent once stopped. */
  stop: number
}

const BLOCK = 16
const SIZE = 4096
const MASK = SIZE - 1

const smooth = (t: number): number => t * t * (3 - 2 * t)

function gesture(points: readonly (readonly [number, number])[], t: number): number {
  const first = points[0]!
  if (t <= first[0]) return first[1]
  for (let i = 1; i < points.length; i++) {
    const b = points[i]!
    if (t < b[0]) {
      const a = points[i - 1]!
      return a[1] + (b[1] - a[1]) * smooth((t - a[0]) / (b[0] - a[0]))
    }
  }
  return points[points.length - 1]![1]
}

/** Pitch in semitones at a time after a touch: bend, vibrato and the slight sharpness of a hard stroke. */
function pitchAt(t: Touch, s: number, phase: number): number {
  let p = t.midi
  if (t.bend) p += gesture(t.bend, s)
  if (t.vibrato && s > 0.16) {
    // Wide and unhurried, mostly above the note, because a string can only be pushed sharp.
    const grown = smooth(Math.min(1, (s - 0.16) / 0.45))
    p += t.vibrato * grown * (0.35 + Math.sin(TAU * (5.1 + 0.5 * grown) * (s - 0.16) + phase))
  }
  if (!t.legato) p += 0.07 * t.force * t.force * Math.exp(-s / 0.07)
  return p
}

/** A distance from the bridge as a share of the part of the string that is free to move. */
const along = (share: number, midi: number, open: number): number => Math.min(0.46, share * Math.pow(2, Math.max(0, midi - open) / 12))

/** Plays one string. Touches must be in order of time; each stroke of the pick ends the note before it. */
export function playString(touches: readonly Touch[], length: number, rate: number, seed: number, make: StringMake): Float32Array {
  const out = new Float32Array(Math.ceil(length * rate))
  const r = rng(seed)
  for (let i = 0; i < touches.length; ) {
    let j = i + 1
    while (j < touches.length && touches[j]!.legato) j++
    const until = j < touches.length ? touches[j]!.at : Infinity
    stroke(out, touches.slice(i, j), until, rate, r, make)
    i = j
  }
  return out
}

/** One stroke of the pick and the hammered or slid notes that follow on the same string, up to the next stroke. */
function stroke(out: Float32Array, touches: readonly Touch[], until: number, rate: number, r: Rng, make: StringMake): void {
  const start = Math.round(touches[0]!.at * rate)
  const choke = until * rate
  const end = Math.min(out.length, Number.isFinite(until) ? Math.round(choke + 0.03 * rate) : out.length)
  const lines = [new Float32Array(SIZE), new Float32Array(SIZE)] as const
  const hear = new Float32Array(SIZE)
  const detune = [1, 1.00055] as const
  const share = [0.72, 0.4] as const
  const lasting = [1, 0.45] as const
  const delay = [0, 0]
  const step = [0, 0]
  const gain = [0, 0]
  const held = [0, 0]
  let now = touches[0]!
  let next = 1
  let began = start
  let phase = r() * TAU
  let excite = pluck(now, rate, r, make)
  let excited = 0
  let from = 0
  let glide = 0
  let period = 100
  let a = make.dull
  let heard = along(make.pickupAt, now.midi, make.open)
  let quiet = 0

  for (let n = start; n < end; n++) {
    const due = touches[next]
    if (due && n >= Math.round(due.at * rate)) {
      from = now.midi + (now.bend ? gesture(now.bend, (n - began) / rate) : 0) - due.midi
      glide = Math.min(0.09, 0.004 + 0.006 * Math.abs(from))
      excite = tap(due, rate, r)
      excited = 0
      phase = r() * TAU
      now = due
      heard = along(make.pickupAt, now.midi, make.open)
      began = n
      next++
    }
    if ((n - start) % BLOCK === 0) {
      const s = (n - began) / rate
      const stopped = s > now.hold || n > choke
      const slide = s < glide ? from * (1 - smooth(s / glide)) : 0
      const f = 440 * Math.pow(2, (pitchAt(now, s, phase) + slide - 69) / 12)
      period = rate / f
      const w = (TAU * f) / rate
      a = stopped ? Math.max(0.5, make.dull) : make.dull
      // The loss filter delays the wave too; the line is shortened by as much to stay in tune.
      const lag = Math.atan2(a * Math.sin(w), 1 - a * Math.cos(w)) / w
      const loss = (1 - a) / Math.sqrt(1 - 2 * a * Math.cos(w) + a * a)
      const ring = n > choke ? 0.03 : stopped ? make.stop : make.ring * Math.pow(2, (-make.ringSlope * (now.midi - make.ref)) / 12)
      for (let k = 0; k < 2; k++) {
        const d = period * detune[k]! - lag
        if (n === start) delay[k] = d
        step[k] = (d - delay[k]!) / BLOCK
        gain[k] = Math.min(0.99995, Math.pow(10, -3 / (f * ring * (stopped ? 1 : lasting[k]!))) / loss)
      }
      if (quiet > rate * 0.05) return
    }
    const e = excited < excite.length ? excite[excited++]! : 0
    let sum = 0
    for (let k = 0; k < 2; k++) {
      const line = lines[k]!
      const d = (delay[k]! += step[k]!)
      // Third-order Lagrange interpolation between samples keeps the pitch exact and the top end intact.
      const whole = Math.floor(d)
      const x = d - whole
      const p = n - whole
      const v =
        line[(p + 1) & MASK]! * ((-x * (x - 1) * (x - 2)) / 6) +
        line[p & MASK]! * (((x + 1) * (x - 1) * (x - 2)) / 2) +
        line[(p - 1) & MASK]! * ((-(x + 1) * x * (x - 2)) / 2) +
        line[(p - 2) & MASK]! * (((x + 1) * x * (x - 1)) / 6)
      held[k]! += (1 - a) * (v - held[k]!)
      const y = held[k]! * gain[k]! + (k === 0 ? e : e * 0.6)
      line[n & MASK] = y
      sum += y * share[k]!
    }
    hear[n & MASK] = sum
    // The pickup hears the wave pass and come back from the bridge turned over.
    const back = period * heard
    const i = Math.floor(back)
    const u = back - i
    out[n]! += sum - (hear[(n - i) & MASK]! * (1 - u) + hear[(n - i - 1) & MASK]! * u) * 0.92
    quiet = Math.abs(sum) < 2e-5 ? quiet + 1 : 0
  }
}

/** The rectangle an ideal pluck sends round the string, with edges as round as the pick is soft. */
function pluck(t: Touch, rate: number, r: Rng, make: StringMake): Float32Array {
  const period = rate / (440 * Math.pow(2, (t.midi - 69) / 12))
  const n = Math.round(period)
  const wide = Math.max(1.5, period * along(make.pickAt, t.midi, make.open) * (0.94 + 0.12 * r()))
  const edge = Math.max(1, (make.edge * rate * 0.001) / (0.35 + 0.65 * t.force))
  const x = new Float32Array(n + Math.ceil(edge) + 2)
  const level = 0.22 + 0.78 * Math.pow(t.force, 1.3)
  const rise = (i: number): number => (i <= 0 ? 0 : i >= edge ? 1 : 0.5 - 0.5 * Math.cos((Math.PI * i) / edge))
  let mean = 0
  for (let i = 0; i < x.length; i++) {
    x[i] = rise(i) - rise(i - wide)
    mean += x[i]!
  }
  mean /= n
  let lp = 0
  for (let i = 0; i < x.length; i++) {
    lp += 0.45 * (gauss(r) - lp)
    const scrape = lp * make.scrape * t.force * Math.exp(-i / (0.0016 * rate))
    x[i] = (x[i]! - (i < n ? mean : 0) + scrape) * level
  }
  return x
}

/** The small knock of a finger landing on a string that is already sounding. */
function tap(t: Touch, rate: number, r: Rng): Float32Array {
  const x = new Float32Array(Math.round(0.0022 * rate))
  for (let i = 0; i < x.length; i++) x[i] = (0.5 - 0.5 * Math.cos((TAU * i) / x.length)) * (0.1 + 0.12 * t.force) * (1 + 0.2 * gauss(r))
  return x
}
