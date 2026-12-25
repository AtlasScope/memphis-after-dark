/** Chooses which moving things are heard: the ones that would be loudest from here, with a fair share for every kind. */
import type { Followable } from '../world/World'
import { kindOf, type Ears, type Kind } from './ears'
import type { Here } from './listener'
import { fall } from './loudness'
import { Track } from './track'
import { Helicopter, Jet, Propeller } from './voices/aircraft'
import type { Booth } from './voices/booth'
import { Carriage } from './voices/hooves'
import type { Mover } from './voices/mover'
import { Boat, astern } from './voices/tow'
import { Train } from './voices/train'
import { Tram, Trolley } from './voices/trolley'
import { Wheels } from './voices/wheels'

interface Part {
  /** dB(A) at thirty metres, for the choice only. */
  loud: number
  /** Most voices of this kind at once, on a computer and on a phone. */
  most: readonly [number, number]
  make: (f: Followable, b: Booth) => Mover
}

const PARTS: Record<Kind, Part> = {
  tow: { loud: 74, most: [2, 1], make: (f, b) => new Boat(f, b, 'tow') },
  riverboat: { loud: 68, most: [1, 1], make: (f, b) => new Boat(f, b, 'wheel') },
  launch: { loud: 66, most: [1, 1], make: (f, b) => new Boat(f, b, 'launch') },
  dredge: { loud: 76, most: [1, 1], make: (f, b) => new Boat(f, b, 'dredge') },
  train: { loud: 84, most: [2, 1], make: (f, b) => new Train(f, b) },
  trolley: { loud: 64, most: [1, 1], make: (f, b) => new Trolley(f, b) },
  tram: { loud: 55, most: [1, 1], make: (f, b) => new Tram(f, b) },
  jet: { loud: 100, most: [3, 2], make: (f, b) => new Jet(f, b) },
  propeller: { loud: 87, most: [2, 1], make: (f, b) => new Propeller(f, b) },
  helicopter: { loud: 88, most: [1, 1], make: (f, b) => new Helicopter(f, b) },
  truck: { loud: 66, most: [2, 1], make: (f, b) => new Wheels(f, b, 'truck') },
  motorcycle: { loud: 70, most: [1, 1], make: (f, b) => new Wheels(f, b, 'motorcycle') },
  car: { loud: 59, most: [3, 2], make: (f, b) => new Wheels(f, b, 'car') },
  carriage: { loud: 49, most: [1, 1], make: (f, b) => new Carriage(f, b) },
}
/** Voices at once, on a computer and on a phone. */
const ALL = [9, 5] as const
/** Seconds between looks at who is around, and seconds a voice takes to come and go. */
const LOOK = 0.45
const FADE = 1.4
/** Quieter than this at the ear it is not worth a voice. */
const FAINT = 25
/** Head start for whoever is already heard, dB, so that two equals do not keep swapping places. */
const LOYAL = 5
/** Things looked at in one go. */
const CROWD = 600

interface Playing {
  voice: Mover
  share: number
  wanted: boolean
}

export class Cast {
  private readonly playing = new Map<string, Playing>()
  private looked = -1
  private last = 0
  /** dB(A) at the ear of the loudest moving thing. */
  loudest = 0

  constructor(
    private readonly booth: Booth,
    private readonly ears: Ears,
  ) {}

  /** Names of the voices, for tests and tuning. */
  get names(): string[] {
    return [...this.playing.keys()]
  }

  update(h: Here): void {
    if (this.looked < 0 || h.now - this.looked >= LOOK) {
      this.looked = h.now
      this.choose(h)
    }
    const dt = Math.min(0.2, Math.max(0, h.now - this.last))
    this.last = h.now
    this.loudest = 0
    for (const [id, p] of this.playing) {
      p.share = p.wanted ? Math.min(1, p.share + dt / FADE) : Math.max(0, p.share - dt / FADE)
      if (!p.wanted && p.share === 0) {
        p.voice.stop()
        this.playing.delete(id)
        continue
      }
      const share = p.share * h.motion
      p.voice.update(h, share)
      if (share > 0.2) this.loudest = Math.max(this.loudest, p.voice.loud)
    }
  }

  private choose(h: Here): void {
    const size = this.booth.light ? 1 : 0
    const found: { f: Followable; kind: Kind; level: number }[] = []
    if (h.motion > 0.02)
      for (const f of this.ears.around(h).slice(0, CROWD)) {
        const kind = kindOf(f)
        if (!kind) continue
        const p = f.pose(h.ms)
        if (!p) continue
        // A tow is as near as its engines at the stern, a long train as its nearest car, which is somewhere behind the engine.
        const back = kind === 'tow' ? astern(f.length) : 0
        const d = Math.hypot(p.x - Math.sin(p.heading) * back - h.x, p.y - h.y, p.z + Math.cos(p.heading) * back - h.z) - (kind === 'train' ? f.length * 0.5 : 0)
        // Of a car one hears the tyres above all, and they whisper when it creeps.
        const pace = kind === 'car' ? 26 * Math.log10(Math.max(p.speed, 1) / 14) : 0
        const level = fall(PARTS[kind].loud + pace, d) - Math.max(0, d) / 900 + (this.playing.has(f.id) ? LOYAL : 0)
        if (level > FAINT) found.push({ f, kind, level })
      }
    found.sort((a, b) => b.level - a.level)
    const used: Partial<Record<Kind, number>> = {}
    const chosen = new Set<string>()
    for (const { f, kind } of found) {
      if (chosen.size >= ALL[size]) break
      const n = used[kind] ?? 0
      if (n >= PARTS[kind].most[size]) continue
      used[kind] = n + 1
      chosen.add(f.id)
      const p = this.playing.get(f.id)
      if (p) p.wanted = true
      else this.playing.set(f.id, { voice: PARTS[kind].make(Track.of(f), this.booth), share: 0, wanted: true })
    }
    for (const [id, p] of this.playing) if (!chosen.has(id)) p.wanted = false
  }

  clear(): void {
    for (const p of this.playing.values()) p.voice.stop()
    this.playing.clear()
  }
}
