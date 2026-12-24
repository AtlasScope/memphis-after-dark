/** Beale Street: people, and the band through the doors of the clubs. */
import { smoothstep } from '../../core/math'
import { Dial } from '../graph'
import { bearing, type Here } from '../listener'
import { airCutoff, fall, heard } from '../loudness'
import { BEALE, CLUBS, toSegment } from '../places'
import { db } from '../synth/core'
import type { Booth } from './booth'
import { Loop } from './loop'

/** Height of the street above the gauge zero, metres. */
const STREET = 21
/** What the band leaves the desk at compared with the common level of the loops, dB. */
const LOUDER = -5

interface Door {
  level: Dial
  tone: Dial
  pan: Dial
  wet: Dial
}

export class Beale {
  private readonly crowd: Loop
  private readonly doors: Door[] = []

  constructor(booth: Booth) {
    const { field, band } = booth.graph
    this.crowd = new Loop(booth, () => booth.bakery.get('loop', { name: 'crowd' }), field.rhythm, { twin: true, glide: 0.4 })
    // The clubs play what the city plays: walk down the street and the band is behind the next door.
    const stage = booth.gain(1)
    for (const [id, share] of [
      ['rhythm', 1],
      ['river', 1.1],
      ['rail', 1],
      ['road', 0.5],
      ['power', 0.7],
      ['runway', 0.4],
    ] as const)
      band[id].dry.connect(booth.gain(share, stage))
    const mono = booth.gain(1)
    mono.channelCount = 1
    mono.channelCountMode = 'explicit'
    // Walls let the bass out; a doorway gives the rest some middle.
    const wall = booth.filter('highpass', 62, 0.7, mono)
    const wood = booth.ctx.createBiquadFilter()
    wood.type = 'peaking'
    wood.frequency.value = 190
    wood.Q.value = 0.8
    wood.gain.value = 4
    wood.connect(wall)
    stage.connect(wood)
    for (let i = 0; i < (booth.light ? 1 : 2); i++) {
      const pan = booth.pan(0, field.rhythm.dry)
      const level = booth.gain(0, pan)
      const wet = booth.gain(0, field.rhythm.wet)
      level.connect(wet)
      const tone = booth.filter('lowpass', 700, 0.8, level)
      mono.connect(tone)
      this.doors.push({ level: new Dial(level.gain, 0.3), tone: new Dial(tone.frequency, 0.3), pan: new Dial(pan.pan, 0.2), wet: new Dial(wet.gain, 0.3) })
    }
  }

  update(h: Here, still: number): void {
    const busy = h.busy.rhythm
    const open = smoothstep(0.1, 0.42, busy)
    const { distance, along } = toSegment(h.east, h.north, BEALE)
    const [a, b] = BEALE
    const high = h.y - STREET
    const d = Math.hypot(distance, high)
    const street = bearing(h, a[0] + (b[0] - a[0]) * along, STREET, -(a[1] + (b[1] - a[1]) * along))
    // Standing in the crowd it is on every side; from a distance it is one murmur.
    const people = 73 + 8 * Math.log10(0.02 + busy) - 13 * Math.log10(Math.max(d, 14) / 14) - d / 260
    this.crowd.set({ level: busy > 0.03 ? heard(people) * still : 0, cutoff: Math.min(9000, airCutoff(d) * 1.2), pan: street.pan * smoothstep(20, 120, d) * 0.8, wet: 0.2 + 0.25 * smoothstep(20, 200, d) }, h.now)

    const nearest = CLUBS.map((c) => bearing(h, c.at[0], STREET + 2, -c.at[1])).sort((p, q) => p.distance - q.distance)
    this.doors.forEach((door, i) => {
      const p = nearest[i]!
      const level = fall(71, p.distance) - p.distance / 200 - 4 * i - 6 * smoothstep(40, 200, high)
      door.level.to(open > 0 ? heard(level) * db(LOUDER) * open * Math.max(0.3, still) : 0, h.now)
      // Right at the door the cymbals come through too.
      door.tone.to(Math.min(420 + 60000 / (p.distance + 18), airCutoff(p.distance)), h.now)
      door.pan.to(p.pan, h.now)
      door.wet.to(0.25 + 0.5 * smoothstep(15, 220, p.distance), h.now)
    })
  }
}
