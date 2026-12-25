import { readFileSync } from 'node:fs'
import { expect, test } from 'vitest'
import { benchTime, benchView } from '../src/app/bench'
import { Governor } from '../src/app/governor'
import { marksFor, nextMark } from '../src/app/moments'
import { guessTier, type DeviceHints } from '../src/app/tier'
import { openingMoment, sunCrossing } from '../src/city/evening'
import { knownAs, occasions, OCCASIONS, type Moment } from '../src/city/calendar'
import { AREAS, DISCOVERIES, discoveryNear, hintFor, isOpen, nextOpen, type Window } from '../src/city/discoveries'
import { fromOutline, PLACE_KINDS, PLACES } from '../src/city/places'
import { City } from '../src/city/City'
import { fillMissing } from '../src/city/provisional'
import { leversAt, SCENARIOS } from '../src/city/scenarios'
import { CHANNELS } from '../src/city/types'
import { fromLocal } from '../src/core/time'
import { noonOf, reached, STANDING, valueAt, type ColossusFile } from '../src/ui/colossusFile'
import {
  clockFace,
  compass,
  curly,
  distance,
  feet,
  figure,
  fromNow,
  grounds,
  house,
  longDate,
  momentText,
  named,
  plainDate,
  shiftSpeed,
  shortDate,
  speedLong,
  speedShort,
  SPEEDS,
  splitValue,
  tied,
  timeText,
  unpaced,
  unsigned,
} from '../src/ui/format'
import { SHELVES } from '../src/ui/Scenarios'
import { edgePush, fineness, Flick, hourMarks, momentAt, shareOf, tapeDay, TRACKS } from '../src/ui/tapeModel'

test('what a sign or a figure beside a text says is not said twice', () => {
  const said = (text: string) => unpaced(unsigned(text, 'simulated'))
  expect(said('Simulated: shopping, from Union Avenue to Main Street. 31 mph.')).toBe('Shopping, from Union Avenue to Main Street.')
  expect(said('Simulated: shopping, on Main Street. Waiting.')).toBe('Shopping, on Main Street. Waiting.')
  expect(said('Simulated, at 2.4 mph. About 38 people are out.')).toBe('About 38 people are out.')
  expect(said('Simulated. About 38 people are out.')).toBe('About 38 people are out.')
  expect(said('4 engines and 41 cars, for Memphis, running at 25 mph. It carries new cars.')).toBe('4 engines and 41 cars, for Memphis. It carries new cars.')
  expect(said('Northbound with 34 barges, 4 miles an hour. The tow is 1,600 feet long.')).toBe('Northbound with 34 barges. The tow is 1,600 feet long.')
  expect(said('4,200 feet up, landing on 18R, 180 miles an hour.')).toBe('4,200 feet up, landing on 18R.')
  expect(said('Upbound, loaded with fertilizer')).toBe('Upbound, loaded with fertilizer')
  expect(unsigned('Simulated: parked, visitors.', 'observed')).toBe('Simulated: parked, visitors.')
})

test('times and dates read the way they are said in Memphis', () => {
  const ms = fromLocal(2026, 12, 24, 19, 42, 5)
  expect(timeText(ms)).toBe('7:42 pm')
  expect(clockFace(fromLocal(2026, 1, 1, 0, 5))).toEqual({ time: '12:05', half: 'am', seconds: '00' })
  expect(timeText(fromLocal(2026, 1, 1, 12), true)).toBe('noon')
  expect(timeText(fromLocal(2026, 1, 1, 0), true)).toBe('midnight')
  expect(shortDate(ms, 2026)).toBe('Thu, Dec 24')
  expect(shortDate(ms, 2027)).toBe('Thu, Dec 24, 2026')
  expect(plainDate(fromLocal(1937, 2, 10, 18))).toBe('February 10, 1937')
  expect(plainDate(ms, 2026)).toBe('December 24')
  expect(longDate(fromLocal(1885, 1, 2, 12))).toBe('Friday, January 2, 1885')
  expect(momentText(ms)).toBe('7:42 pm, Thursday, December 24, 2026')
  // The systems format their own times; the browser puts a narrow space before the letters.
  expect(house('In sunlight until 5:43\u202fPM, then dark until 6:41 AM.')).toBe('In sunlight until 5:43 pm, then dark until 6:41 am.')
  expect(house('AM radio on 1070')).toBe('AM radio on 1070')
  expect(house('The tow is 1600 feet long, built in 1995.')).toBe('The tow is 1,600 feet long, built in 1995.')
  expect(house('On 8 May 1925 he rowed out. Opened on 1 May, 98 metres to the tip.')).toBe('On May 8, 1925 he rowed out. Opened on May 1, 320 feet to the tip.')
  expect(house('A 16-storey block of flats, once a theatre: the Orpheum Theatre.')).toBe('A 16-story block of apartments, once a theater: the Orpheum Theatre.')
  expect(house("Elvis Presley's house, 21 storeys")).toBe('Elvis Presley\u2019s house, 21 stories')
  expect(house("Memphis Rock 'n' Soul Museum, built in the '20s")).toBe('Memphis Rock \u2019n\u2019 Soul Museum, built in the \u201920s')
  expect(house('They ride the lift down to a walk round the dome, on the north-east corner.')).toBe(
    'They ride the elevator down to a walk around the dome, on the northeast corner.',
  )
  expect(house('Raised car park held by a long concrete wall.')).toBe('Raised parking lot held by a long concrete wall.')
  expect(house('The round corner looks over Beale, extended eastwards.')).toBe('The round corner looks over Beale, extended eastward.')
  expect(house('Railway station of 1914, modelled on another, rebuilt for 226.5 million dollars.')).toBe('Train station of 1914, modeled on another, rebuilt for $226.5 million.')
})

test('levels, figures and speeds', () => {
  expect(feet(-12.04, 2)).toBe('\u221212.04 ft')
  expect(feet(48.7, 2)).toBe('48.70 ft')
  expect(figure(-0.001, 1)).toBe('0.0')
  expect(figure(4310)).toBe('4,310')
  expect(SPEEDS.map(speedShort)).toEqual(['\u221210 min/s', '\u22121 min/s', 'Real time', '10\u00d7', '1 min/s', '10 min/s', '1 h/s'])
  expect(speedLong(-600)).toBe('Backwards, 10 minutes a second')
  expect(shiftSpeed(1, 1)).toBe(10)
  expect(shiftSpeed(1, -1)).toBe(-60)
  expect(shiftSpeed(-600, -1)).toBe(-600)
  expect(shiftSpeed(3600, 1)).toBe(3600)
  expect(shiftSpeed(30, 1)).toBe(60)
  expect(shiftSpeed(30, -1)).toBe(10)
  expect(compass(225)).toBe('southwest')
  expect(compass(-10)).toBe('north')
  expect(distance(100)).toBe('350 ft')
  expect(distance(4000)).toBe('2.5 miles')
  expect(fromNow(1500000, 0)).toBe('in 25 min')
  expect(fromNow(-7200000, 0)).toBe('2 h ago')
  expect(fromNow(20000, 0)).toBe('now')
})

test('a strip sets the figure and its unit apart', () => {
  expect(grounds('observed', 'Read at 8 am.')).toBe('Observed. Read at 8 am.')
  expect(grounds('simulated', 'Simulated from the federal inventory.')).toBe('Simulated from the federal inventory.')
  expect(grounds('live')).toBe('Live.')
  expect(splitValue('4,310 vehicles an hour')).toEqual({ figure: '4,310', unit: 'vehicles an hour' })
  expect(splitValue('\u22129.4 ft, falling')).toEqual({ figure: '\u22129.4', unit: 'ft, falling' })
  expect(splitValue('70 % dark')).toEqual({ figure: '70%', unit: 'dark' })
  expect(splitValue('Closed')).toEqual({ figure: 'Closed', unit: '' })
  // Words for small numbers are for sentences, not for a row of figures.
  expect(splitValue('No train')).toEqual({ figure: '0', unit: 'trains' })
  expect(splitValue('One train')).toEqual({ figure: '1', unit: 'train' })
  expect(splitValue('No signal here')).toEqual({ figure: 'No signal here', unit: '' })
})

test('a figure stays with its unit', () => {
  expect(tied('It fell to about 6 ft at 5:00 am, 12 feet in 3 days.')).toBe('It fell to about 6\u00a0ft at 5:00\u00a0am, 12\u00a0feet in 3 days.')
  expect(tied('Backed a pause, 9 to 3.')).toBe('Backed a pause, 9\u00a0to\u00a03.')
  expect(named('Holiday Inn;School of Hospitality')).toBe('Holiday Inn, School of Hospitality')
  expect(house('From Elders Row Drive to I 40.')).toBe('From Elders Row Drive to I-40.')
})

test('the loading screen letters the tracks as the desk does', () => {
  const city = new City()
  fillMissing(city)
  for (const id of CHANNELS) {
    const c = city.channels.get(id)!
    expect({ name: c.name, color: c.color.toLowerCase() }).toEqual({ ...TRACKS[id], color: TRACKS[id].color.toLowerCase() })
  }
})

test('every scenario has its shelf', () => {
  expect(SHELVES.flatMap((s) => s.ids).toSorted()).toEqual(SCENARIOS.map((s) => s.id).toSorted())
})

test('the tape runs from noon to noon, also when the clocks change', () => {
  const evening = tapeDay(fromLocal(2026, 12, 24, 19))
  expect(evening).toEqual({ from: fromLocal(2026, 12, 24, 12), to: fromLocal(2026, 12, 25, 12) })
  expect(tapeDay(fromLocal(2026, 12, 25, 11, 59))).toEqual(evening)
  expect(shareOf(evening, fromLocal(2026, 12, 25, 0))).toBeCloseTo(0.5)
  expect(momentAt(evening, 0.5)).toBe(fromLocal(2026, 12, 25, 0))
  const short = tapeDay(fromLocal(2026, 3, 7, 20))
  expect((short.to - short.from) / 3600000).toBe(23)
  const long = tapeDay(fromLocal(2026, 10, 31, 20))
  expect((long.to - long.from) / 3600000).toBe(25)
  expect(hourMarks(long).at(0)!.hour).toBe(12)
  expect(hourMarks(long).at(-1)!.hour).toBe(12)
})

test('a thrown tape runs out, a slow one stays put, and the edge winds on', () => {
  const f = new Flick()
  f.begin(0, 0)
  for (let i = 1; i <= 6; i++) f.move(i * 16, i * 60000)
  f.release(100)
  expect(f.speed).toBeGreaterThan(0)
  let run = 0
  for (let i = 0; i < 600; i++) run += f.step(1 / 60)
  expect(run).toBeGreaterThan(60000)
  expect(f.speed).toBe(0)
  f.begin(0, 0)
  f.move(16, 60000)
  f.release(600)
  expect(f.speed).toBe(0)
  expect(fineness(0)).toBe(1)
  expect(fineness(400)).toBeLessThan(0.2)
  expect(edgePush(700, 1400)).toBe(0)
  expect(edgePush(1399, 1400)).toBeGreaterThan(0)
  expect(edgePush(1, 1400)).toBeLessThan(0)
})

test('marks lie in order inside the evening and can be stepped through', () => {
  const day = tapeDay(fromLocal(2026, 12, 24, 19))
  const marks = marksFor(day.from, day.to, [], occasions(day.from, day.to))
  expect(marks.length).toBeGreaterThan(6)
  for (const [i, m] of marks.entries()) {
    expect(m.ms).toBeGreaterThanOrEqual(day.from)
    expect(m.ms).toBeLessThan(day.to)
    if (i) expect(m.ms).toBeGreaterThanOrEqual(marks[i - 1]!.ms)
  }
  const sunset = sunCrossing(day.from, -0.833)
  expect(marks.some((m) => m.label === 'Sunset' && Math.abs(m.ms - sunset) < 120000)).toBe(true)
  const list = (ms: number) => {
    const d = tapeDay(ms)
    return marksFor(d.from, d.to, [], occasions(d.from, d.to))
  }
  const next = nextMark(marks[1]!.ms, 1, list)!
  expect(next.ms).toBe(marks[2]!.ms)
  expect(nextMark(next.ms, -1, list)!.ms).toBe(marks[1]!.ms)
})

test('what a system adds to the evening takes its place among the marks', () => {
  const day = tapeDay(fromLocal(2026, 12, 24, 19))
  const bank = { ms: fromLocal(2026, 12, 24, 22), label: 'FedEx starts to land', basis: 'observed' as const }
  const outside = { ...bank, ms: day.to + 60000 }
  const marks = marksFor(day.from, day.to, [], [outside, bank])
  expect(marks.filter((m) => m.label === bank.label)).toEqual([{ ...bank, kind: 'city' }])
  expect(marks.map((m) => m.ms)).toEqual(marks.map((m) => m.ms).toSorted((a, b) => a - b))
  // What an open scenario tells itself is not told twice.
  const own = { ...bank, ms: bank.ms + 20000, label: 'Told by the scenario' }
  expect(marksFor(day.from, day.to, [own], [bank]).filter((m) => m.kind !== 'sky')).toEqual([{ ...own, kind: 'event' }])
})

test('the calendar knows what is on, and when it is not', () => {
  const evening = (...day: [number, number, number]) => {
    const { from, to } = tapeDay(fromLocal(...day, 19))
    return occasions(from, to)
  }
  const at = (list: readonly Moment[], word: string) => list.find((m) => m.label.includes(word))?.ms
  // Fireworks when the scene fires some: on Saturdays and New Year's Eve while the ballpark is decked out, and on the Fourth.
  const shows = (...day: [number, number, number]) =>
    evening(...day)
      .filter((m) => /fireworks|Independence/iu.test(m.label))
      .map(knownAs)
  expect(shows(2026, 12, 26)).toEqual([fromLocal(2026, 12, 26, 20)])
  expect(shows(2026, 11, 28)).toEqual([fromLocal(2026, 11, 28, 20)])
  expect(shows(2026, 12, 31)).toEqual([fromLocal(2026, 12, 31, 20)])
  for (const day of [24, 25, 27] as const) expect(shows(2026, 12, day)).toEqual([])
  expect(shows(2027, 1, 9)).toEqual([])
  expect(shows(2026, 7, 4)).toContain(fromLocal(2026, 7, 4, 21))
  expect(at(evening(2026, 12, 29), 'Tip-off')).toBe(fromLocal(2026, 12, 29, 19))
  expect(at(evening(2026, 12, 12), 'Tip-off')).toBe(fromLocal(2026, 12, 12, 16))
  expect(at(evening(2026, 12, 24), 'Tip-off')).toBeUndefined()
  expect(at(evening(2026, 12, 31), 'record')).toBe(fromLocal(2027, 1, 1))
  // The morning train of December 24 was fifty minutes late, and the list says so.
  expect(at(evening(2026, 12, 23), 'New Orleans')).toBe(fromLocal(2026, 12, 24, 7, 30, 30))
  expect(at(evening(2026, 12, 24), 'New Orleans')).toBe(fromLocal(2026, 12, 25, 6, 41, 30))
  // It is named by the minute it stops, as on the desk, and shown while it still rolls.
  expect(
    evening(2026, 12, 24)
      .filter((m) => m.label.includes('New Orleans'))
      .map(knownAs),
  ).toEqual([fromLocal(2026, 12, 25, 6, 42)])
  expect(evening(1937, 2, 10)).toEqual([])
})

test('the last night of the year fills Beale Street without a lever', () => {
  const tonight = SCENARIOS[0]!
  const event = (...t: [number, number, number, number]) => leversAt(tonight, fromLocal(...t)).event
  expect([event(2026, 12, 31, 15), event(2026, 12, 31, 16), event(2027, 1, 1, 2), event(2027, 1, 1, 3)]).toEqual(['none', 'newyear', 'newyear', 'none'])
  expect([event(2026, 12, 30, 23), event(1990, 12, 31, 23)]).toEqual(['none', 'none'])
  // A scenario that has its own event keeps it.
  expect(
    leversAt(
      SCENARIOS.find((s) => s.id === 'grizzlies'),
      fromLocal(2026, 12, 31, 23),
    ).event,
  ).toBe('grizzlies')
})

test('the picture gives way quickly and recovers with patience', () => {
  const seen: number[] = []
  let asked = 0
  const g = new Governor(
    (s) => seen.push(s),
    () => asked++,
    { budget: 20, window: 10 },
  )
  const run = (ms: number, windows: number) => {
    for (let i = 0; i < windows * 10; i++) g.frame(ms)
  }
  run(12, 5)
  expect(seen).toEqual([])
  run(30, 1)
  expect(g.scale).toBeLessThan(0.9)
  run(60, 8)
  expect(g.scale).toBe(0.5)
  run(60, 8)
  expect(asked).toBeGreaterThan(0)
  run(10, 4)
  expect(g.scale).toBeCloseTo(0.6)
  // The step up did not hold: back at once, and twice as patient.
  run(30, 1)
  expect(g.scale).toBe(0.5)
  run(10, 7)
  expect(g.scale).toBe(0.5)
  run(10, 1)
  expect(g.scale).toBeCloseTo(0.6)
})

test('a phone that saves power keeps its sharp picture', () => {
  const g = new Governor(
    () => {},
    () => {},
    { budget: 20, window: 10 },
  )
  for (let i = 0; i < 200; i++) g.frame(33.3)
  expect(g.scale).toBe(1)
})

test('a tier is guessed from what the browser tells', () => {
  const d: DeviceHints = { webgl2: true, renderer: '', cores: 8, memory: 8, touch: false, shortSide: 1080 }
  expect(guessTier({ ...d, renderer: 'ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device))' })).toBe('low')
  expect(guessTier({ ...d, renderer: 'ANGLE (Apple, ANGLE Metal Renderer: Apple M2)' })).toBe('high')
  expect(guessTier({ ...d, renderer: 'ANGLE (Intel, Intel(R) UHD Graphics 620)' })).toBe('low')
  // Safari answers "four" for the six cores of an iPhone.
  expect(guessTier({ ...d, renderer: 'Apple GPU', touch: true, shortSide: 390, cores: 4, memory: 0 })).toBe('medium')
  expect(guessTier({ ...d, renderer: 'Apple GPU', memory: 0 })).toBe('high')
  expect(guessTier({ ...d, renderer: 'ANGLE (Intel, Intel(R) Iris(R) Xe Graphics (0x000046A6) Direct3D11 vs_5_0 ps_5_0, D3D11)' })).toBe('medium')
  expect(guessTier({ ...d, renderer: 'ANGLE (AMD, AMD Radeon(TM) 780M Graphics (0x000015BF) Direct3D11 vs_5_0 ps_5_0, D3D11)' })).toBe('medium')
  expect(guessTier({ ...d, renderer: 'ANGLE (NVIDIA, NVIDIA GeForce RTX 4070 (0x00002786) Direct3D11 vs_5_0 ps_5_0, D3D11)' })).toBe('high')
  expect(guessTier({ ...d, renderer: 'Intel(R) HD Graphics 400, or similar' })).toBe('medium')
  expect(guessTier({ ...d, renderer: 'Intel(R) HD Graphics 400, or similar', cores: 4 })).toBe('low')
  expect(guessTier({ ...d, renderer: 'Adreno (TM) 740', touch: true, shortSide: 384 })).toBe('medium')
  expect(guessTier({ ...d, renderer: 'Mali-G52', touch: true, shortSide: 360, memory: 4 })).toBe('low')
})

test('the measuring path starts, ends and never jumps', () => {
  let last = benchView(0)
  for (let t = 0.25; t <= 60; t += 0.25) {
    const v = benchView(t)
    expect(Math.hypot(v.from[0] - last.from[0], v.from[1] - last.from[1], v.from[2] - last.from[2])).toBeLessThan(60)
    last = v
  }
  expect(benchTime(60) - benchTime(0)).toBe(3600000)
})

test('scenarios, places and discoveries are complete and carry their sources', () => {
  const now = Date.parse('2026-12-24T20:00:00Z')
  const texts: string[] = []
  expect(SCENARIOS[0]!.at(now)).toBe(openingMoment(now))
  for (const s of SCENARIOS) {
    expect(Number.isFinite(s.at(now))).toBe(true)
    if (s.kind !== 'simulation') expect(s.sources.length).toBeGreaterThan(0)
    for (const q of s.sources) expect(q.url).toMatch(/^https:\/\//u)
    texts.push(s.title, s.text, s.when)
  }
  for (const p of PLACES) {
    expect(PLACE_KINDS[p.kind]).toBeTruthy()
    expect(p.source.url).toMatch(/^https:\/\//u)
    texts.push(p.name, p.line)
  }
  for (const d of DISCOVERIES) {
    expect(d.source.url).toMatch(/^https:\/\//u)
    expect(d.within).toBeGreaterThan(0)
    for (const s of d.more ?? []) expect(s.url).toMatch(/^https:\/\//u)
    expect(AREAS[d.area]).toBeTruthy()
    // Whoever is told that something waits must also be told until when.
    if (d.time) expect(d.when).toBeTruthy()
    texts.push(d.title, d.text, hintFor(d))
  }
  for (const { what, source } of OCCASIONS) {
    expect(source.url).toMatch(/^https:\/\//u)
    if (what.place) expect(PLACES.map((p) => p.id)).toContain(what.place)
    texts.push(what.label, what.text ?? '')
  }
  for (const list of [SCENARIOS, PLACES, DISCOVERIES]) expect(new Set(list.map((x) => x.id)).size).toBe(list.length)
  // House style: calm sentences, American spelling, no dashes standing in for a full stop.
  for (const t of texts) expect(t).not.toMatch(/[!\u2014\u2013]|per cent|colour|centre\b/u)
})

test('a discovery opens only at its place and in its hours', () => {
  const ducks = DISCOVERIES.find((d) => d.id === 'ducks')!
  const [from] = (ducks.when as Window).hours![0]!
  const base = fromLocal(2026, 12, 23, 0)
  const open = base + (from + 0.02) * 3600000
  expect(isOpen(ducks.when, open, 10)).toBe(true)
  expect(isOpen(ducks.when, open - 7200000, 10)).toBe(false)
  expect(discoveryNear(ducks.east, ducks.north, ducks.up, open, 10, new Set())?.id).toBe(ducks.id)
  expect(discoveryNear(ducks.east, ducks.north, ducks.up, open, 10, new Set([ducks.id]))?.id).not.toBe(ducks.id)
  expect(discoveryNear(ducks.east + 30000, ducks.north, ducks.up, open, 10, new Set())).toBeNull()
  // At another hour it is only known to be waiting.
  expect(discoveryNear(ducks.east, ducks.north, ducks.up, open + 7200000, 10, new Set(), false)?.when).toBeTruthy()
})

test('the next opening of a discovery is found on the calendar', () => {
  const noon = fromLocal(2026, 12, 24, 12)
  const at = (when: Window | readonly Window[], from = noon) => {
    const ms = nextOpen(when, from, 10)
    return ms === null ? null : formatIn(ms)
  }
  const formatIn = (ms: number) => new Intl.DateTimeFormat('en-US', { timeZone: 'America/Chicago', dateStyle: 'short', timeStyle: 'short', hourCycle: 'h23' }).format(ms)
  expect(
    at({
      hours: [
        [10.9, 11.25],
        [16.9, 17.25],
      ],
    }),
  ).toBe('12/24/26, 16:57')
  expect(
    at(
      {
        hours: [
          [10.9, 11.25],
          [16.9, 17.25],
        ],
      },
      noon + 7 * 3600000,
    ),
  ).toBe('12/25/26, 10:57')
  // Sunset on Christmas Eve is at 4:52.
  expect(at({ sun: 'down' })).toMatch(/^12\/24\/26, 16:5\d$/u)
  expect(at({ weekdays: [3], hours: [[15.45, 15.6]] })).toBe('12/30/26, 15:30')
  expect(
    at([
      { months: [4], days: [28], hours: [[19.1, 19.75]] },
      { months: [2], days: [2] },
    ]),
  ).toBe('2/2/27, 00:03')
  expect(at({ stage: [44, 60] })).toBeNull()
  expect(at({ years: [2020, 2021] })).toBeNull()
  // Whatever waits for a date or an hour can be reached from any day.
  for (const d of DISCOVERIES) {
    const list = d.when ? ([] as Window[]).concat(d.when) : []
    if (!list.length || list.some((w) => w.stage || w.years)) continue
    const ms = nextOpen(d.when, noon, 10)
    expect(ms, d.id).not.toBeNull()
    expect(isOpen(d.when, ms!, 10), d.id).toBe(true)
  }
})

test('the distance to an outline is zero inside it', () => {
  const house: [number, number][] = [
    [10, 10],
    [30, 10],
    [30, 20],
    [10, 20],
  ]
  expect(fromOutline(house, 20, 15)).toBe(0)
  expect(fromOutline(house, 40, 15)).toBeCloseTo(10)
  expect(fromOutline(house, 33, 24)).toBeCloseTo(5)
})

test('the file on Colossus can be read by the desk', () => {
  const file = JSON.parse(readFileSync('public/data/colossus/facts.json', 'utf8')) as ColossusFile
  const { facts, debate, timeline, series } = file
  expect(facts.length).toBeGreaterThan(50)
  for (const f of facts) {
    expect(file.topics[f.topic], f.id).toBeTruthy()
    expect(STANDING[f.status], f.id).toBeTruthy()
    expect(f.url, f.id).toMatch(/^https?:/u)
    expect(noonOf(f.date), f.id).toBeLessThanOrEqual(noonOf(file.asOf))
  }
  for (const d of debate) expect(d.sides, d.title).toHaveLength(2)
  expect(timeline.map((t) => t.date)).toEqual(timeline.map((t) => t.date).toSorted())
  const one = series.colossus1_it_power_mw
  expect(valueAt(one, noonOf('2024-06-01'))).toBe(0)
  expect(valueAt(one, noonOf('2024-09-02'))).toBe(139)
  expect(valueAt(one, noonOf('2024-12-25'))).toBe(139)
})

test('the timeline stands at the last thing that has happened', () => {
  const at = (date: string) => ({ date, text: '', status: 'official' as const, url: '' })
  const line = [at('2024-06-05'), at('2024-07-22'), at('2024-07-22'), at('2025-01-01')]
  expect(reached(line, '2024-06-04')).toBe(-1)
  expect(reached(line, '2024-06-05')).toBe(0)
  expect(reached(line, '2024-07-22')).toBe(2)
  expect(reached(line, '2026-01-01')).toBe(3)
})

test('quotes and apostrophes are set as a printer would', () => {
  expect(curly('Musk\'s "Gigafactory of Compute" in the neighbors\' view')).toBe('Musk\u2019s \u201cGigafactory of Compute\u201d in the neighbors\u2019 view')
})
