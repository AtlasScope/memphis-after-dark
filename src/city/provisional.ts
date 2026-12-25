/**
 * PROVISIONAL. Stand-in channels so that the desk, the tape and the sends have something to show while a real
 * system is missing or failed to load. `fillMissing` registers one only for an id nobody has claimed. The curves
 * are typical days drawn by hand, not measurements, and every reading says so.
 */
import { clamp, curve } from '../core/math'
import { hash01 } from '../core/random'
import { fromLocal, localHour, localParts, localWeekday } from '../core/time'
import type { City } from './City'
import { CHANNELS, type Channel, type ChannelId, type Happening, type Reading, type ViewSpec } from './types'

type Shape = readonly (readonly [hour: number, level: number])[]

/** Busyness by local hour, 0 to 1. */
const DAY: Record<ChannelId, Shape> = {
  river: [
    [0, 0.5],
    [6, 0.56],
    [12, 0.6],
    [18, 0.54],
    [24, 0.5],
  ],
  rail: [
    [0, 0.62],
    [4, 0.5],
    [9, 0.36],
    [15, 0.42],
    [21, 0.66],
    [24, 0.62],
  ],
  road: [
    [0, 0.14],
    [3, 0.08],
    [5, 0.2],
    [7.4, 0.86],
    [9.5, 0.55],
    [12, 0.6],
    [15, 0.74],
    [17.2, 1],
    [19, 0.6],
    [22, 0.3],
    [24, 0.14],
  ],
  runway: [
    [0, 0.95],
    [1.2, 0.3],
    [2.2, 0.25],
    [3.2, 0.9],
    [4.6, 0.7],
    [6, 0.12],
    [11, 0.2],
    [13, 0.34],
    [16, 0.42],
    [18, 0.14],
    [21.8, 0.14],
    [22.8, 0.8],
    [24, 0.95],
  ],
  power: [
    [0, 0.5],
    [4, 0.44],
    [7.5, 0.66],
    [12, 0.6],
    [15, 0.64],
    [18.4, 0.76],
    [21, 0.68],
    [24, 0.5],
  ],
  rhythm: [
    [0, 0.62],
    [2, 0.3],
    [4, 0.02],
    [10, 0.05],
    [12, 0.18],
    [17, 0.3],
    [20, 0.62],
    [22.5, 0.86],
    [24, 0.62],
  ],
}

const NOTE = 'Provisional figure from a typical day.'
const M_BRIDGE: ViewSpec = { from: [-700, 420, 95], to: [-150, 897, 45], fov: 44 }
const OLD_BRIDGES: ViewSpec = { from: [-760, -2060, 90], to: [-1480, -1840, 40], fov: 46 }
const HUB: ViewSpec = { from: [5200, -9300, 420], to: [7000, -11500, 80], fov: 44 }
const BEALE: ViewSpec = { from: [420, -520, 48], to: [760, -600, 20], fov: 48 }
const BLUFF: ViewSpec = { from: [-900, 120, 180], to: [800, 60, 30], fov: 46 }

/** Slow, repeatable unevenness so a drawn line looks like a day and not a diagram. */
function grain(id: ChannelId, ms: number): number {
  const seed = CHANNELS.indexOf(id) * 977
  const t = ms / 1500000
  const i = Math.floor(t)
  const f = t - i
  const k = f * f * (3 - 2 * f)
  return hash01(i, seed) * (1 - k) + hash01(i + 1, seed) * k
}

const reading = (label: string, value: string, note = NOTE): Reading => ({ label, value, basis: 'simulated', note })
const count = (n: number, step = 1) => (Math.round(n / step) * step).toLocaleString('en-US')
const trains = (n: number) => (Math.round(n) === 1 ? '1 train' : `${count(n)} trains`)

function level(city: City, id: ChannelId, ms: number): number {
  const l = city.levers
  const day = localWeekday(ms)
  let v = curve(DAY[id], localHour(ms)) * (0.8 + 0.4 * grain(id, ms))
  if (id === 'river' && l.riverClosed) v = 0
  if (id === 'road') v *= (day === 0 || day === 6 ? 0.78 : 1) * (l.i40 || l.i55 ? 1 : 0.1) * (l.weather === 'snow' ? 0.35 : 1)
  if (id === 'runway' && l.weather === 'storm') v *= 0.3
  if (id === 'power') v *= 1 - l.outage
  if (id === 'rhythm')
    v =
      l.event === 'newyear'
        ? Math.max(
            v,
            curve(
              [
                [0, 1],
                [2, 0.7],
                [17, 0.3],
                [21, 0.95],
                [24, 1],
              ],
              localHour(ms),
            ),
          )
        : v * (day === 5 || day === 6 ? 1.1 : 0.62) * (1 - 0.7 * l.outage)
  return clamp(v, 0, 1.05)
}

function build(city: City, id: ChannelId): Channel {
  const at = (ms: number) => level(city, id, ms)
  const l = city.levers
  switch (id) {
    case 'river':
      return {
        id,
        name: 'River',
        color: '#6FB7C9',
        unit: 'tows past the M bridge an hour',
        activity: at,
        readings: (ms) => {
          const now = city.stageFt(ms)
          const change = now - city.stageFt(ms - 86400000)
          const trend = Math.abs(change) < 0.05 ? 'steady' : change > 0 ? 'rising' : 'falling'
          return [
            reading('Stage at Memphis', `${now.toFixed(1).replace('-', '\u2212')} ft, ${trend}`),
            reading('Tows in view', l.riverClosed ? '0, river closed' : count(at(ms) * 5)),
          ]
        },
      }
    case 'rail':
      return {
        id,
        name: 'Rail',
        color: '#D9A066',
        unit: 'trains on the old bridges an hour',
        activity: at,
        readings: (ms) => [reading('On the Harahan and Frisco', trains(at(ms) * 3)), reading('Expected today', '44 trains')],
      }
    case 'road':
      return {
        id,
        name: 'Road',
        color: '#F2C14E',
        unit: 'vehicles an hour on the two interstate bridges',
        activity: at,
        readings: (ms) => {
          const all = at(ms) * 6400
          const share = l.i40 && l.i55 ? 0.46 : l.i40 ? 1 : 0
          return [
            reading('I-55 bridge', `${count(all * (1 - share), 10)} vehicles an hour`),
            reading('I-40 bridge', l.i40 ? `${count(all * share, 10)} vehicles an hour` : 'Closed'),
          ]
        },
      }
    case 'runway':
      return {
        id,
        name: 'Runway',
        color: '#A78BFA',
        unit: 'aircraft movements an hour',
        activity: at,
        readings: (ms) => [reading('Landing or taking off', `${count(at(ms) * 88)} an hour`), reading('In the air nearby', `${count(at(ms) * 22)} aircraft`)],
      }
    case 'power':
      return {
        id,
        name: 'Power',
        color: '#F26B3A',
        unit: 'megawatts, as a share of the yearly peak',
        activity: at,
        readings: (ms) => [reading('City load', `${count(at(ms) * 3100, 10)} MW`), reading('Without power', `${Math.round(l.outage * 100)}% of customers`)],
      }
    case 'rhythm':
      return {
        id,
        name: 'Rhythm',
        color: '#E05C8A',
        unit: 'people out on Beale Street',
        activity: at,
        readings: (ms) => [reading('On Beale Street', `${count(at(ms) * 7800, 50)} people`)],
      }
  }
}

/** Happenings that follow from the levers and the clock, for the channels filled in here. */
function happenings(city: City, id: ChannelId, from: number, to: number): Happening[] {
  const l = city.levers
  const out: Happening[] = []
  const add = (hour: number, h: Omit<Happening, 'ms' | 'id' | 'channel' | 'basis'> & { key: string; lasts?: number }) => {
    for (let t = from - 86400000; t <= to + 86400000; t += 86400000) {
      const p = localParts(t)
      const ms = fromLocal(p.year, p.month, p.day) + hour * 3600000
      if (ms < from || ms >= to) continue
      const { key, lasts, ...rest } = h
      out.push({ ...rest, id: `${id}-${key}-${p.year}-${p.month}-${p.day}`, channel: id, basis: 'simulated', ms, ...(lasts ? { until: ms + lasts * 3600000 } : {}) })
    }
  }
  if (id === 'road') {
    if (!l.i40)
      add(16, {
        key: 'shift',
        lasts: 3,
        title: 'I-55 carries both interstates',
        detail: 'With the I-40 bridge shut, its 40,000 vehicles a day cross the river on I-55.',
        from: 'river',
        view: OLD_BRIDGES,
      })
    add(16.75, {
      key: 'rush',
      lasts: 1.5,
      title: 'Evening rush on the bridges',
      detail: 'The busiest hour of the day: about 6,400 vehicles between the two interstate bridges.',
      view: M_BRIDGE,
    })
  }
  if (id === 'river' && l.riverClosed)
    add(12, {
      key: 'queue',
      lasts: 12,
      title: 'Tows wait above and below the bridge',
      detail: 'No vessel may pass, so tows tie off along the bank until the river opens.',
      from: 'road',
      view: M_BRIDGE,
    })
  if (id === 'runway') {
    add(22.5, { key: 'inbound', lasts: 2.5, title: 'The inbound wave', detail: 'About 150 aircraft land between now and one in the morning.', view: HUB })
    add(2.5, { key: 'outbound', lasts: 2.5, title: 'The outbound wave', detail: 'The same aircraft leave again before five, sorted and reloaded.', view: HUB })
  }
  if (id === 'power') {
    if (l.outage > 0.02)
      add(19, {
        key: 'dark',
        lasts: 10,
        title: 'Districts without power',
        detail: `${Math.round(l.outage * 100)} percent of customers are dark. Street lamps, signals and windows go with them.`,
        view: BLUFF,
      })
    else add(17.5, { key: 'lamps', title: 'Street lamps take the load', detail: 'Photocells switch the lamps on as the sky dims.', view: BLUFF })
  }
  if (id === 'rhythm') {
    if (l.event === 'grizzlies')
      add(21.5, { key: 'letout', lasts: 0.75, title: 'The arena lets out', detail: 'Up to 17,794 people leave FedExForum and spill towards Beale Street.', view: BEALE })
    if (l.event === 'newyear') add(23.98, { key: 'midnight', title: 'Midnight on Beale Street', detail: 'A record drops at Beale and Second as the year turns.', view: BEALE })
    add(20, { key: 'bands', lasts: 5, title: 'The clubs fill up', detail: 'Bands start along Beale Street and the street closes to cars.', view: BEALE })
  }
  return out
}

/** Registers a provisional channel for every id nobody has claimed. */
export function fillMissing(city: City): ChannelId[] {
  const missing = CHANNELS.filter((id) => !city.channels.has(id))
  for (const id of missing) city.add({ ...build(city, id), happenings: (from, to) => happenings(city, id, from, to) })
  return missing
}
