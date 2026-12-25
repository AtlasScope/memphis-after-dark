import { Ray, Vector3 } from 'three'
import { expect, test, vi } from 'vitest'
import { FIRST_MOMENT, LAST_MOMENT, packState, packTime, unpackState, unpackTime, wideLens, type LinkState } from '../src/app/share'
import { City } from '../src/city/City'
import { Clock } from '../src/city/clock'
import { openingMoment } from '../src/city/evening'
import { leversAt, scenarioById, SCENARIOS } from '../src/city/scenarios'
import type { Channel } from '../src/city/types'
import { Session, TONIGHT, type DeskRig } from '../src/app/Session'
import { fromLocal } from '../src/core/time'
import { Samples } from '../src/ui/samples'
import { tapeDay } from '../src/ui/tapeModel'
import { lensFor } from '../src/view/film'
import type { CameraPose } from '../src/view/types'
import { World, type Context, type Followable } from '../src/world/World'

const pose: CameraPose = { east: -523.4, north: 331.2, up: 9, yaw: 0.71, pitch: -0.12, fov: 46 }
const NOW = Date.parse('2026-12-24T20:00:00Z')

test('a full link comes back as it was', () => {
  const s: LinkState = {
    pose,
    ms: fromLocal(2021, 5, 12, 20, 14, 7),
    rate: -600,
    playing: false,
    scenario: 'crack',
    levers: 's12_wr',
    solo: 'river',
    muted: ['road', 'runway'],
    follow: 'tow-2021.05:3',
    satellites: true,
  }
  const back = unpackState('#' + packState(s))!
  expect(back).toMatchObject({
    ms: s.ms,
    rate: -600,
    playing: false,
    scenario: 'crack',
    levers: 's12_wr',
    solo: 'river',
    muted: ['road', 'runway'],
    follow: 'tow-2021.05:3',
    satellites: true,
  })
  expect(back.pose!.east).toBeCloseTo(pose.east, 1)
  expect(back.pose!.yaw).toBeCloseTo(pose.yaw, 3)
  expect(back.pose!.pitch).toBeCloseTo(pose.pitch, 3)
})

test('a link stays short and leaves out what is usual', () => {
  const text = packState({ pose, ms: fromLocal(2026, 12, 24, 17, 12), rate: 1, playing: true, muted: [] })
  expect(text).toBe('v=-523.4,331.2,9,40.68,-6.88,46&t=2026-12-24T17:12')
})

test('a damaged or foreign address is ignored part by part', () => {
  expect(unpackState('')).toBeNull()
  expect(unpackState('#section-2')).toBeNull()
  expect(unpackState('#v=1,2&t=yesterday&x=NaN&s=<script>&mute=everything&solo=choir&f=a b')).toBeNull()
  expect(unpackState('#v=%E0%A4%A&t=2026-12-24T17:12')).toEqual({ ms: fromLocal(2026, 12, 24, 17, 12) })
  expect(unpackState('#x=99999&t=1600-01-01T00:00')).toEqual({ rate: 3600, ms: FIRST_MOMENT })
  expect(unpackTime('3000-01-01T00:00')).toBe(LAST_MOMENT)
  expect(unpackTime('2026-02-30T25:00')).toBeUndefined()
})

test('times survive in both halves of the repeated hour and across the spring gap', () => {
  const hour = 3600000
  const twice = Date.UTC(2026, 10, 1, 6, 30) // 1:30 am CDT, the first of two
  for (const ms of [twice, twice + hour, fromLocal(2026, 3, 8, 1, 59, 59), fromLocal(2026, 3, 8, 3), fromLocal(1937, 2, 10, 17, 30)]) expect(unpackTime(packTime(ms))).toBe(ms)
})

test('a camera pose is clamped to what the city can show', () => {
  expect(unpackState('#v=0,0,99999,725,120,1')!.pose).toMatchObject({ up: 30000, fov: 8 })
  expect((unpackState('#v=0,0,9,-90,0')!.pose!.yaw * 180) / Math.PI).toBeCloseTo(270)
  expect(unpackState('#v=0,,9,0,0')).toBeNull()
  expect(packState({ pose: { ...pose, yaw: -0.1 } })).toContain(',354.27,')
})

/** A visit without graphics: only what the session needs of the camera and the world. `aspect` is width over height. */
function visit(aspect = 16 / 9): { session: Session; clock: Clock; city: City; rig: DeskRig } {
  let at: CameraPose = { ...pose }
  const rig: DeskRig = {
    conducting: null,
    freeClock: () => {},
    mode: 'free',
    get pose() {
      return at
    },
    following: null,
    flight: { progress: 0, resumable: false },
    set: (p) => {
      at = { ...p }
    },
    update: () => {},
    travel: async () => true,
    follow: () => {},
    beside: null,
    sit: () => {},
    stand: () => {},
    startFlight: () => {},
    release: () => {},
    onMode: () => () => {},
  }
  const world = { followables: () => [], get: () => undefined, ctx: { engine: { camera: { aspect } } } } as unknown as World
  const clock = new Clock(openingMoment(NOW))
  const city = new City()
  return { session: new Session(clock, city, world, rig, NOW, () => false), clock, city, rig }
}

test('every scenario can be shared and opened again with the changes made to it', () => {
  for (const s of SCENARIOS) {
    const a = visit()
    a.session.open(s.id)
    a.session.setLever('weather', 'fog')
    a.session.setLever('i55', false)
    a.city.setMuted('road', true)
    a.city.setSolo('power')
    const b = visit()
    b.session.restore(unpackState(packState(a.session.state()))!)
    expect(b.session.scenario.id).toBe(s.id)
    expect(b.clock.ms).toBe(Math.round(a.clock.ms / 1000) * 1000)
    expect(b.city.levers).toEqual({ ...a.city.levers, stage: b.city.levers.stage })
    expect(b.city.levers.weather).toBe('fog')
    expect(b.city.solo).toBe('power')
    expect([...b.city.muted]).toEqual(['road'])
  }
})

test('a view fits the screen it is opened on, whichever screen it was shared from', () => {
  const phone = 390 / 844
  const desk = visit()
  const link = packState(desk.session.state())
  const held = visit(phone)
  held.session.restore(unpackState(link)!)
  // An upright screen needs a taller lens for the same piece of the city.
  expect(held.rig.pose.fov).toBeGreaterThan(60)
  expect(held.rig.pose.fov).toBeCloseTo(lensFor(46, phone), 5)
  // Sent back, the desk shows what it showed before.
  const back = visit()
  back.session.restore(unpackState(packState(held.session.state()))!)
  expect(back.rig.pose.fov).toBeCloseTo(46, 1)
  for (const fov of [30, 40, 55]) expect(wideLens(lensFor(fov, phone), phone)).toBeCloseTo(fov, 3)
  expect(wideLens(46, 21 / 9)).toBe(46)
})

test('dated levers follow the tape in both directions', () => {
  const { session, city } = visit()
  session.open('crack')
  expect(city.levers.i40).toBe(false)
  session.goTo(fromLocal(2021, 5, 11, 9))
  expect(city.levers.i40).toBe(true)
  session.goTo(fromLocal(2021, 5, 12, 9))
  expect(city.levers).toMatchObject({ i40: false, riverClosed: true })
  session.goTo(fromLocal(2021, 5, 20, 9))
  expect(city.levers).toMatchObject({ i40: false, riverClosed: false })
  session.goTo(fromLocal(2021, 8, 3, 9))
  expect(city.levers.i40).toBe(true)
  // A hand on the lever wins over the date until it is put back.
  session.setLever('i40', false)
  session.goTo(fromLocal(2021, 8, 9, 9))
  expect(city.levers.i40).toBe(false)
  session.setLever('i40', undefined)
  expect(city.levers.i40).toBe(true)
})

test('back to tonight restores the evening that was left', () => {
  const { session, clock, city } = visit()
  clock.seek(openingMoment(NOW) + 3600000)
  clock.run(60)
  const left = clock.ms
  session.open('hurricane-elvis')
  session.setLever('outage', 1)
  session.goTo(fromLocal(1937, 2, 10, 18))
  expect(session.away).toBe(true)
  session.backToTonight()
  expect(session.away).toBe(false)
  expect(session.scenario).toBe(TONIGHT)
  expect(clock.ms).toBe(left)
  expect(clock.rate).toBe(60)
  expect(city.levers).toEqual(leversAt(scenarioById('tonight')!, left))
})

test('what the services say moves river and sky for a while, is marked as live and travels in a link as levers', () => {
  const { session, clock, city } = visit()
  const asked = fromLocal(2026, 12, 25, 9, 20)
  const river = { ms: asked - 1200000, ft: 10.52, cfs: 481000, ahead: [{ ms: asked + 48 * 3600000, ft: 9.4 }], source: { name: 'Gauge', url: 'https://example.org' } }
  const air = { ms: asked - 300000, kind: 'rain', words: 'Light Rain', windFrom: 250, windSpeed: 5.5, celsius: 4 } as const
  city.add({ id: 'river', name: 'River', color: '#6FB7C9', unit: 'tows', activity: () => 0, readings: () => [{ label: 'Stage at Memphis', value: '10.5 ft, held by you', basis: 'simulated', note: 'Water goes by.' }] })
  const left = clock.ms
  expect(session.openLive({ asked, river: null, air: null })).toBe(false)
  expect(session.away).toBe(false)

  expect(session.openLive({ asked, river, air })).toBe(true)
  expect(clock.ms).toBe(asked)
  expect(city.levers).toMatchObject({ stage: 10.52, weather: 'rain', windFrom: 250, windSpeed: 5.5 })
  expect(session.stageNote()).toEqual({ ft: 10.52, basis: 'live', text: 'read at 9:00 am' })
  expect(session.readings('river')[0]).toMatchObject({ value: '10.5 ft, live', basis: 'live', note: 'Water goes by. Read at 9:00 am.' })
  // The next day only the forecast still speaks, and long after that nobody.
  expect(session.stageNote(asked + 24 * 3600000)).toMatchObject({ basis: 'live', text: 'forecast by the National Weather Service' })
  expect(session.stageNote(asked + 96 * 3600000).basis).not.toBe('live')

  const other = visit()
  other.session.restore(unpackState(packState(session.state()))!)
  expect(other.session.scenario).toBe(TONIGHT)
  expect(other.city.levers).toMatchObject({ weather: 'rain', windFrom: 250, stage: 10.5 })

  // A hand on the staff wins over the service.
  session.setLever('stage', 30)
  expect(session.stageNote()).toEqual({ ft: 30, basis: 'simulated', text: 'set by hand' })
  expect(session.readings('river')[0]!.value).toBe('10.5 ft, held by you')
  session.backToTonight()
  expect(clock.ms).toBe(left)
  expect(city.levers.stage).toBeNull()
})

test('a level that comes with a scenario is not put down to the visitor', () => {
  const { session, city } = visit()
  city.add({ id: 'river', name: 'River', color: '#6FB7C9', unit: 'tows', activity: () => 0, readings: () => [{ label: 'Stage at Memphis', value: '48.0 ft, held by you', basis: 'simulated' }] })
  session.open('high-water')
  expect(session.readings('river')[0]).toMatchObject({ value: '48.0 ft, recorded', basis: 'observed', note: 'Recorded that day.' })
})

test('a fault in one system leaves the desk working and is reported once', () => {
  const { session, city } = visit()
  const fault = () => {
    throw new Error('broken')
  }
  city.channels.set('rail', { id: 'rail', name: 'Rail', color: '#d9a066', unit: 'trains', activity: fault, readings: fault, happenings: fault })
  const heard = vi.spyOn(console, 'error').mockImplementation(() => {})
  for (let i = 0; i < 3; i++) {
    expect(session.readings('rail')).toEqual([])
    expect(session.activity('rail')).toBe(0)
    expect(session.happenings(NOW, NOW + 3600000)).toEqual([])
  }
  expect(heard).toHaveBeenCalledTimes(3)
  heard.mockRestore()
})

test('the tape asks a system again once more of its record has arrived', () => {
  const { session, city, clock } = visit()
  const river = (busy: number): Channel => ({ id: 'river', name: 'River', color: '#6FB7C9', unit: 'tows an hour', activity: () => busy, readings: () => [] })
  const samples = new Samples(session)
  const day = tapeDay(clock.ms)
  const settled = () => {
    let news = false
    samples.get(day)
    for (let i = 0; i < 400 && !news; i++) news = samples.work(20)
    return samples.get(day).river![100]
  }
  city.add(river(0.25))
  expect(samples.get(day).river).toBeUndefined()
  expect(settled()).toBe(0.25)
  // The guess stays on the tape until the answer is there.
  city.add(river(0.75))
  expect(samples.get(day).river![100]).toBe(0.25)
  expect(settled()).toBe(0.75)
  // Asked once more without news, it does not start again.
  expect(samples.work(20)).toBe(false)
})

test('a lever moved while the tape is being worked out leaves no mixed line behind', () => {
  const { session, city, clock } = visit()
  city.add({ id: 'river', name: 'River', color: '#6FB7C9', unit: 'tows an hour', activity: () => (city.levers.riverClosed ? 0.25 : 0.75), readings: () => [] })
  const samples = new Samples(session)
  const day = tapeDay(clock.ms)
  let now = 0
  const time = vi.spyOn(performance, 'now').mockImplementation(() => now++)
  samples.get(day)
  // Time for about a third of the answers.
  expect(samples.work(100)).toBe(false)
  session.setLever('riverClosed', true)
  samples.work(1000)
  samples.get(day)
  samples.work(1000)
  expect(new Set(samples.get(day).river)).toEqual(new Set([0.25]))
  session.setLever('riverClosed', false)
  samples.get(day)
  samples.work(1000)
  expect(new Set(samples.get(day).river)).toEqual(new Set([0.75]))
  time.mockRestore()
})

test('a fault in one system does not silence the others', () => {
  const told = vi.spyOn(console, 'error').mockImplementation(() => {})
  const broken = () => {
    throw new Error('no data')
  }
  const world = new World({} as Context)
  const at = { title: 'The Pyramid', detail: 'It holds a shop and a hotel.', at: new Vector3(), distance: 700 }
  world.add({ name: 'broken', pick: broken, followables: broken })
  world.add({ name: 'landmarks', pick: () => at, followables: () => [{ id: 'tow' } as Followable] })
  for (let i = 0; i < 3; i++) expect(world.pick(new Ray(), 0.001)).toBe(at)
  expect(world.followables(0).map((f) => f.id)).toEqual(['tow'])

  const { city } = visit()
  const news = { id: 'a', channel: 'rail', ms: 5, title: 'A train', detail: 'It passes.', basis: 'simulated' } as const
  city.add({ id: 'river', name: 'River', color: '#6FB7C9', unit: 'tows', activity: () => 0, readings: () => [], happenings: broken })
  city.others.push(() => [news])
  for (let i = 0; i < 3; i++) expect(city.happenings(0, 10)).toEqual([news])
  // Once each, not with every frame.
  expect(told).toHaveBeenCalledTimes(2)
  told.mockRestore()
})
