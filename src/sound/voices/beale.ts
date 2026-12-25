/** Beale Street: people, the band through the doors of the clubs that are open, and on some Wednesdays motorcycles. */
import { smoothstep } from '../../core/math'
import { Dial } from '../graph'
import { bearing, type Here } from '../listener'
import { airCutoff, fall, heard } from '../loudness'
import { BEALE, toSegment } from '../places'
import { STREET, bikeNight, playing, type Stage } from '../stages'
import { db } from '../synth/core'
import type { Booth } from './booth'
import { Loop } from './loop'

/** What the band leaves the desk at compared with the common level of the loops, dB. */
const LOUDER = -7.5
/** The door across the street is half hidden behind the first. */
const SECOND = 0.65
/** Seconds between looks at who is playing. */
const LOOK = 2

interface Door {
  level: Dial
  tone: Dial
  pan: Dial
  wet: Dial
}

/** How loud a crowd is around midnight, 0..1: ten counts, one a second, then a roar that takes minutes to settle. */
export function rejoice(seconds: number): number {
  if (seconds < -10 || seconds > 180) return 0
  if (seconds < 0) return (0.5 + 0.035 * (10 + seconds)) * ((seconds + 10) % 1 < 0.45 ? 1 : 0.06)
  return Math.min(1, 0.6 + seconds) * (0.3 + 0.7 * Math.exp(-Math.max(0, seconds - 6) / 22)) * (1 - smoothstep(70, 180, seconds))
}

export class Beale {
  private readonly crowd: Loop
  private readonly cheer: Loop
  private readonly bikes: Loop
  private readonly doors: Door[] = []
  private stages: Stage[] = []
  private riders = 0
  private looked = -1e9

  constructor(private readonly booth: Booth) {
    const { field, band } = booth.graph
    this.crowd = new Loop(booth, () => booth.bakery.get('loop', { name: 'crowd' }), field.rhythm, { twin: true, glide: 0.4 })
    this.cheer = new Loop(booth, () => booth.bakery.get('loop', { name: 'cheer' }), field.rhythm, { glide: 0.06 })
    this.bikes = new Loop(booth, () => booth.bakery.get('loop', { name: 'bikes' }), field.rhythm, { twin: true, glide: 0.4 })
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
    const busy = h.busy.beale
    const { distance, along } = toSegment(h.east, h.north, BEALE)
    const [a, b] = BEALE
    const high = h.y - STREET
    const d = Math.hypot(distance, high)
    const street = bearing(h, a[0] + (b[0] - a[0]) * along, STREET, -(a[1] + (b[1] - a[1]) * along))
    // Standing in the crowd it is on every side; from a distance it is one murmur.
    const people = 71 + 8 * Math.log10(0.02 + busy) - 13 * Math.log10(Math.max(d, 14) / 14) - d / 260
    this.crowd.set({ level: heard(people) * smoothstep(0.015, 0.07, busy) * still, cutoff: Math.min(9000, airCutoff(d) * 1.2), pan: street.pan * smoothstep(20, 120, d) * 0.8, wet: 0.2 + 0.25 * smoothstep(20, 200, d) }, h.now)

    // At midnight a street full of people who have counted down together lets go.
    const party = 85 - 13 * Math.log10(Math.max(d, 14) / 14) - d / 500
    // Made in good time, so that it is there on the second. Nobody can count down while the clock races.
    if (h.newYear > -90 && h.newYear < 60) this.booth.bakery.get('loop', { name: 'cheer' })
    this.cheer.set({ level: h.newYear < 0 && !h.events ? 0 : 0.85 * heard(party) * rejoice(h.newYear) * still, cutoff: airCutoff(d), pan: street.pan * smoothstep(20, 160, d) * 0.7, wet: 0.25 + 0.25 * smoothstep(20, 300, d) }, h.now)

    if (h.now - this.looked >= LOOK) {
      this.looked = h.now
      this.stages = playing(h.ms, h.rain < 0.15 && h.snow < 0.1)
      this.riders = bikeNight(h.ms) * (1 - smoothstep(0.1, 0.5, h.rain))
    }
    const engines = 73 - 13 * Math.log10(Math.max(d, 14) / 14) - d / 320
    this.bikes.set({ level: heard(engines) * Math.sqrt(this.riders) * still, cutoff: airCutoff(d) * 1.2, pan: street.pan * smoothstep(20, 120, d) * 0.8, wet: 0.2 + 0.25 * smoothstep(20, 200, d) }, h.now)
    // With the band already up in the mix its bass must not come round a second time through the wall.
    const own = 1 - 0.4 * Math.min(1, this.booth.graph.bandLevel.gain.value)
    // Without power the amplifiers are silent.
    const power = 1 - smoothstep(0.1, 0.4, h.outage)
    const near = this.stages
      .map(({ at, up, loud, outdoors }) => {
        const p = bearing(h, at[0], up, -at[1])
        return { pan: p.pan, distance: p.distance, level: fall(loud, p.distance) - p.distance / 200, outdoors }
      })
      .sort((p, q) => q.level - p.level)
    this.doors.forEach((door, i) => {
      const p = near[i]
      if (!p) return door.level.to(0, h.now)
      door.level.to(heard(p.level - 6 * smoothstep(40, 200, high)) * (i ? SECOND : 1) * db(LOUDER) * own * power * Math.max(0.3, still), h.now)
      // Right at the door the cymbals come through too, and before a stage in the open air nothing is in their way.
      door.tone.to(Math.min(p.outdoors ? 7000 : 420 + 60000 / (p.distance + 18), airCutoff(p.distance)), h.now)
      door.pan.to(p.pan, h.now)
      door.wet.to(0.25 + 0.5 * smoothstep(15, 220, p.distance), h.now)
    })
  }
}
