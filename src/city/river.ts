/** The river as a channel: how high it stands, who is on it, what they carry and which boats come past next. */
import { clamp } from '../core/math'
import { formatDate, localParts } from '../core/time'
import { fix, recordedAt, type Boat, type Choice, type RawVessel, type Traffic } from '../sim/river'
import { buildTow, count, type Tow } from '../sim/tow'
import type { City } from './City'
import { openingMoment } from './evening'
import { recordedStage, usualStage } from './stage'
import type { Channel, Happening, Reading, ViewSpec } from './types'

/** Lowest steel of the navigation spans above the gauge zero, feet (U.S. Coast Guard bridge data in the Inland ENC). */
export const M_BRIDGE_ROOM = 108.1
/** The M bridge crosses the channel here. */
const NORTH = 897

export interface RiverSource {
  traffic: Traffic
  /** Mean speed ft/s and flow ft3/s by stage, from the measurements at the Memphis gauge. */
  discharge(stage: number): number
  /** Asks for a recorded day. The channel is registered anew once it is there, so that whoever has drawn the river asks again. */
  need?(day: string): void
}

interface Passage {
  raw: RawVessel
  k: number
  /** Scene time at the M bridge. */
  ms: number
  tow: Tow | null
  choice: Choice
  changed: boolean
}

/** The distance to the nearest repetition. */
const wrap = (d: number, span: number): number => d - Math.round(d / span) * span
const thousands = (n: number): string => (Math.round(n / 1000) * 1000).toLocaleString('en-US')
const signed = (ft: number): string => (Math.abs(ft) < 0.05 ? 0 : ft).toFixed(1).replace('-', '\u2212')

export function riverChannel(city: City, source: RiverSource): Channel {
  const { traffic } = source
  const choose = (ms: number) => traffic.choose(ms, city.levers.riverClosed, openingMoment, usualStage)
  const changed = (ms: number, choice: Choice) => city.levers.stage !== null || Math.abs(city.stageFt(ms) - choice.entry.stage) > 9
  const stageOf = (ms: number, choice: Choice) => (changed(ms, choice) ? city.stageFt(ms) : choice.entry.stage)
  const tows = new WeakMap<RawVessel, Map<string, Tow | null>>()
  const towOf = (raw: RawVessel, k: number, stage: number): Tow | null => {
    const water = stage < -3 ? 'low' : stage > 25 ? 'high' : 'normal'
    let known = tows.get(raw)
    if (!known) tows.set(raw, (known = new Map()))
    if (!known.has(water)) known.set(water, buildTow(raw, k, traffic.index.models[raw.model]!.length * raw.scale, stage))
    return known.get(water)!
  }

  /** Everything that passes the M bridge between two moments, from the recording that plays then. */
  const passages = (from: number, to: number): Passage[] => {
    const out: Passage[] = []
    const seen = new Set<string>()
    for (const probe of [from, (from + to) / 2, to - 1]) {
      const choice = choose(probe)
      const key = `${choice.entry.day}${choice.exact}`
      const day = traffic.days.get(choice.entry.day)
      if (!day || seen.has(key)) continue
      seen.add(key)
      const shifts = choice.loop ? [-1, 0, 1] : [0]
      day.vessels.forEach((raw, k) => {
        const at = raw.gates[0]
        if (at === null || (raw.kind !== 'towboat' && raw.kind !== 'cruise' && raw.kind !== 'excursion')) return
        for (const j of shifts) {
          let ms = probe + (at + j * choice.entry.span - choice.t) * 1000
          if (ms < from - 120000 || ms >= to + 120000) continue
          let own = choose(ms)
          // A repeated day is a minute longer or shorter than the recorded one: the second look is exact, whatever was asked for.
          if (choice.loop) own = choose((ms += wrap(at - own.t, choice.entry.span) * 1000))
          if (ms < from || ms >= to || own.entry.day !== choice.entry.day || own.exact !== choice.exact) continue
          out.push({ raw, k, ms, tow: towOf(raw, day.whole[k]!, stageOf(ms, own)), choice: own, changed: changed(ms, own) })
        }
      })
    }
    return out.sort((a, b) => a.ms - b.ms)
  }

  const noonBefore = (ms: number): number => {
    const p = localParts(ms)
    return ms - (((p.hour + 12) % 24) * 3600 + p.minute * 60) * 1000
  }

  /** Tows whose head and boat are both between the old bridges and the M bridge, or that wait there. */
  const between = (ms: number): Boat[] => {
    const choice = choose(ms)
    const boats = traffic.boats(choice, stageOf(ms, choice)) ?? []
    const { m, south } = traffic.index.gates
    return boats.filter((b) => {
      if (b.raw.kind !== 'towboat' || !b.raw.tow) return false
      const { s, d } = traffic.channel.project(b.at.e, b.at.n)
      return s > south - 200 && s < m + 200 && Math.abs(d) < 700
    })
  }

  const readings = (ms: number): Reading[] => {
    const { levers } = city
    const ft = city.stageFt(ms)
    const change = levers.stage === null ? ft - usualStage(ms - 86400000) : 0
    const trend = levers.stage !== null ? 'held by you' : change > 0.12 ? 'rising' : change < -0.12 ? 'falling' : 'steady'
    const choice = choose(ms)
    const loose = changed(ms, choice)
    const known = recordedStage(ms) !== null
    const recorded = `Recorded on ${formatDate(recordedAt(choice))}.`
    const near = between(ms)
    const noon = noonBefore(ms)
    const day = passages(noon, noon + 86400000)
    const sum = (way: number) => day.reduce((t, p) => t + (p.raw.way === way ? (p.tow?.tons ?? 0) : 0), 0)
    const out: Reading[] = [
      {
        label: 'Stage at Memphis',
        value: `${signed(ft)} ft, ${trend}`,
        basis: levers.stage !== null ? 'simulated' : known ? 'observed' : 'reconstructed',
        note: `${thousands(source.discharge(ft))} cubic feet of water go by every second. ${levers.stage !== null ? '' : known ? 'Read on the Memphis gauge.' : 'The usual level for this time of year.'}`.trim(),
      },
    ]
    if (levers.riverClosed) {
      const waiting = traffic.boats(choice, choice.entry.stage)?.filter((b) => b.raw.kind === 'towboat' && b.raw.tow).length ?? 0
      out.push({ label: 'Tows waiting', value: String(waiting), basis: choice.exact ? 'observed' : 'simulated', note: `Nobody may pass under the M bridge. ${recorded}` })
    } else {
      out.push({
        label: 'Tows between the bridges',
        value: near.length ? String(near.length) : 'none',
        basis: loose ? 'simulated' : 'observed',
        note: `${near.length ? `${near.map((b) => b.raw.name).join(', ')}. ` : ''}${recorded}`,
      })
      if (day.length)
        out.push({
          label: 'Cargo of the day',
          value: `${thousands(sum(1))} tons north, ${thousands(sum(-1))} south`,
          basis: 'reconstructed',
          note: `${day.filter((p) => p.tow).length} tows from noon to noon, with loads typical for each direction.`,
        })
    }
    out.push({
      label: 'Room under the M bridge',
      value: `${Math.round(M_BRIDGE_ROOM - ft)} ft`,
      basis: out[0]!.basis,
      note: 'From the water to the steel over the channel. In the flood of 1937 it was 59 feet.',
    })
    return out
  }

  /** The outlines of all boats and tows that will lie on the water near a place within the next two and a half minutes. */
  const hulls = (boats: readonly Boat[], stage: number, x: number, y: number) =>
    boats
      .filter((b) => Math.hypot(b.at.e - x, b.at.n - y) < 1200 + 150 * Math.hypot(b.at.ve, b.at.vn))
      .map((b) => {
        const { day, raw } = b
        const { length, width } = traffic.index.models[raw.model]!
        const tow = towOf(raw, day.whole[day.vessels.indexOf(raw)]!, stage)
        const way = Array.from({ length: 16 }, (_, i) => {
          const at = fix()
          traffic.place(b, -10 * i, stage, at)
          return at
        })
        return { way, back: length + 25, reach: (tow?.reach ?? length) + 25, half: Math.max(tow?.width ?? 0, width * raw.scale) / 2 + 25 }
      })

  /**
   * Both ways are seen from the water below the bridge: a boat going up over her quarter as she comes under the arch, a boat coming
   * down over the length of her barges, from beside her way and if possible with the city behind her. No boat may run over the camera.
   */
  const viewOf = (p: Passage): ViewSpec => {
    const stage = stageOf(p.ms, p.choice)
    const up = city.stageFt(p.ms) * 0.3048
    const boats = traffic.boats(p.choice, stage) ?? []
    // Around the seam of the repeated day the same boat can be there twice.
    const own = boats.find((b) => b.raw === p.raw && Math.abs(b.t - p.raw.gates[0]!) < 300)
    if (!own) return { from: [-230, NORTH - 517, up + 10], to: [20, NORTH + 20, up + 17], fov: 42 }
    const { e, n, ve, vn } = own.at
    const speed = Math.max(Math.hypot(ve, vn), 0.5)
    const north = p.raw.way > 0
    const near = hulls(boats, stage, e, n - 400)
    const there = fix()
    const stand = (side: number): readonly [number, number] => {
      traffic.place(own, (north ? 250 + Math.abs(side) / 4 : -517) / speed, stage, there)
      const right = (north ? side : -side) / speed
      return [there.e + vn * right, there.n - ve * right]
    }
    const free = ([x, y]: readonly [number, number]): boolean => {
      const { s, d } = traffic.channel.project(x, y)
      const [left, right] = traffic.room(stage, s)
      if (d < left || d > right) return false
      return near.every(({ way, back, reach, half }) =>
        way.every((at) => {
          const [sin, cos] = [Math.sin(at.h), Math.cos(at.h)]
          const ahead = (x - at.e) * sin + (y - at.n) * cos
          return ahead < -back || ahead > reach || Math.abs((x - at.e) * cos - (y - at.n) * sin) > half
        }),
      )
    }
    const sides = north ? [-125, 125, -190, 190] : [-95, 95, -150, 150, -210, 210]
    const side = sides.find((x) => free(stand(x))) ?? sides[0]!
    const from = stand(side)
    return north ? { from: [...from, up + 9], to: [e + 15, n + 30, up + 22], fov: 46 } : { from: [...from, up + 10], to: [e - Math.sign(side) * 50, n + 20, up + 17], fov: 42 }
  }

  /** Times at which the dredge has dropped back to the foot of the bar and starts up it again, seconds of the recording, with her place. */
  const cuts = (choice: Choice): [t: number, e: number, n: number][] => {
    const day = traffic.days.get(choice.entry.day)
    const k = day?.vessels.findIndex((v) => v.model === 'dredge') ?? -1
    if (!day || k < 0 || !day.vessels.some((v) => v.model === 'pontoon')) return []
    const out: [number, number, number][] = []
    const track = day.tracks[k]!
    const [now, next] = [fix(), fix()]
    let top = -Infinity
    for (let t = track.first; t < track.last - 600; t += 600) {
      track.at(t, now)
      track.at(t + 600, next)
      top = Math.max(top, now.n)
      if (next.n > now.n + 2 && top - now.n > 200) {
        out.push([t, now.e, now.n])
        top = now.n
      }
    }
    return out
  }

  const happenings = (from: number, to: number): Happening[] => {
    const out: Happening[] = passages(from, to).map((p) => {
      const n = p.tow?.barges.length ?? 0
      const what = n ? `with ${count(n)} barge${n === 1 ? '' : 's'}` : p.raw.kind === 'towboat' ? 'without barges' : 'with passengers'
      const load = p.tow && p.tow.tons >= 1500 ? `, about ${thousands(p.tow.tons)} tons` : ''
      const trucks =
        p.tow && p.tow.tons >= 10000 ? ` It would take ${(Math.round(p.tow.tons / 26 / 50) * 50).toLocaleString('en-US')} trucks to carry that over the bridge above.` : ''
      return {
        id: `river-${p.choice.entry.day}-${p.k}-${Math.round(p.ms / 3600000)}`,
        channel: 'river',
        ms: p.ms,
        // Coming down she has soon gone past the place she is seen from.
        until: p.ms + (p.raw.way > 0 ? 240000 : 90000),
        title: `${p.raw.name ?? 'A towboat'} passes the M bridge`,
        detail: `${p.raw.way > 0 ? 'Northbound' : 'Southbound'} ${what}${load}.${trucks} Recorded on ${formatDate(recordedAt(p.choice))}.`,
        basis: p.changed ? 'simulated' : 'observed',
        // Worked out when somebody wants to look.
        get view() {
          return viewOf(p)
        },
      } satisfies Happening
    })
    const choice = choose(from)
    for (const [t, e, n] of cuts(choice)) {
      const ms = from + (t - choice.t) * 1000
      if (ms < from || ms >= to || choose(ms).entry.day !== choice.entry.day) continue
      const up = city.stageFt(ms) * 0.3048
      out.push({
        id: `river-dredge-${Math.round(ms / 600000)}`,
        channel: 'river',
        ms,
        title: 'The dredge Hurley begins another cut',
        detail: `She works her way up a bar 3.4 miles above the M bridge so that tows can pass at the lowest water ever measured here. Recorded on ${formatDate((choice.entry.from + t) * 1000)}.`,
        basis: 'observed',
        view: { from: [e + 260, n - 190, up + 70], to: [e, n + 60, up], fov: 48 },
      })
    }
    if (city.levers.riverClosed) {
      const noon = noonBefore(from)
      for (let ms = noon + 8 * 3600000; ms < to; ms += 86400000)
        if (ms >= from)
          out.push({
            id: `river-queue-${Math.round(ms / 3600000)}`,
            channel: 'river',
            ms,
            title: 'Tows wait above and below the bridge',
            detail: 'With the channel closed at the M bridge, every tow on the lower Mississippi stops here. In May 2021 it came to 62 vessels with 1,058 barges in three days.',
            basis: 'reconstructed',
            from: 'road',
            // Over the towboat that waits below the bridge, along her barges to the empty channel.
            view: { from: [-1330, -1250, 38], to: [-876, -359, 8], fov: 42 },
          })
    }
    return out.sort((a, b) => a.ms - b.ms)
  }

  return {
    id: 'river',
    name: 'River',
    color: '#6FB7C9',
    unit: 'tows past the M bridge in an hour and a half',
    activity: (ms) => {
      if (city.levers.riverClosed) return 0.04
      const list = passages(ms - 5400000, ms + 5400000)
      const { day } = choose(ms).entry
      if (!list.length && !traffic.days.has(day)) {
        source.need?.(day)
        return 0.3
      }
      // Big tows count for more; each is felt for about an hour and a half around its passage.
      const sum = list.reduce((t, p) => t + Math.exp(-(((ms - p.ms) / 2700000) ** 2)) * (0.45 + (p.tow?.barges.length ?? 0) / 40), 0)
      return clamp(0.08 + sum * 0.55, 0, 1.2)
    },
    readings,
    happenings,
  }
}
