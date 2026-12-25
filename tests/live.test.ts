import { describe, expect, it } from 'vitest'
import { askNow, expected, liveStage, readAirport, readForecast, readGauge, readStation, report, rightNow, skyFor, spansOf, type Live } from '../src/app/live'
import { leversAt } from '../src/city/scenarios'

const NOW = Date.parse('2026-12-25T09:20:00Z')
const HOUR = 3600000

// Shortened copies of what the services answered on Christmas morning 2026.
const gauge = {
  lid: 'MEMT1',
  status: {
    observed: { primary: 10.52, primaryUnit: 'ft', secondary: 481, secondaryUnit: 'kcfs', validTime: '2026-12-25T09:00:00Z' },
    forecast: { primary: 10.5, primaryUnit: 'ft', secondary: 481, secondaryUnit: 'kcfs', validTime: '2026-12-25T12:00:00Z' },
  },
}
const forecast = {
  primaryUnits: 'ft',
  data: [
    { validTime: '2026-12-25T06:00:00Z', primary: 10.6, secondary: 483 },
    { validTime: '2026-12-25T12:00:00Z', primary: 10.4, secondary: 481 },
    { validTime: '2026-12-26T12:00:00Z', primary: 9.4, secondary: 470 },
    { validTime: '2026-12-27T12:00:00Z', primary: -999, secondary: -999 },
    { validTime: '2027-01-02T12:00:00Z', primary: 5.4, secondary: 400 },
  ],
}
const station = {
  value: {
    timeSeries: [
      { variable: { variableCode: [{ value: '00060' }] }, values: [{ value: [{ value: '481000', dateTime: '2026-12-25T03:00:00.000-06:00' }] }] },
      { variable: { variableCode: [{ value: '00065' }] }, values: [{ value: [{ value: '10.52', dateTime: '2026-12-25T03:00:00.000-06:00' }] }] },
    ],
  },
}
const quantity = (value: number | null) => ({ unitCode: 'wmoUnit:any', value })
const observation = (o: Record<string, unknown>) => ({
  properties: {
    timestamp: '2026-12-25T09:10:00+00:00',
    textDescription: 'Clear',
    presentWeather: [],
    cloudLayers: [{ amount: 'CLR' }],
    windDirection: quantity(250),
    windSpeed: quantity(5.544),
    temperature: quantity(-1),
    visibility: quantity(16093.44),
    ...o,
  },
})
const airport = { features: [observation({ timestamp: '2026-12-25T09:15:00+00:00', textDescription: '', cloudLayers: [] }), observation({})] }

const live = async (): Promise<Live> => askNow(NOW, async (url) => (url.includes('forecast') ? forecast : url.includes('MEMT1') ? gauge : url.includes('KMEM') ? airport : station))

describe('the river gauge right now', () => {
  it('reads stage, flow and time', () => {
    expect(readGauge(gauge, NOW)).toMatchObject({ ft: 10.52, cfs: 481000, ms: Date.parse('2026-12-25T09:00:00Z') })
  })

  it('takes nothing that is old, impossible or missing', () => {
    expect(readGauge(gauge, NOW + 24 * HOUR)).toBeNull()
    expect(readGauge({ status: { observed: { primary: -999, primaryUnit: 'ft', validTime: '2026-12-25T09:00:00Z' } } }, NOW)).toBeNull()
    expect(readGauge({ status: { observed: { primary: 3.2, primaryUnit: 'm', validTime: '2026-12-25T09:00:00Z' } } }, NOW)).toBeNull()
    for (const odd of [null, undefined, 7, 'text', [], {}, { status: null }, { status: { observed: 'high' } }]) expect(readGauge(odd, NOW)).toBeNull()
  })

  it('falls back to the Geological Survey', async () => {
    expect(readStation(station, NOW)).toMatchObject({ ft: 10.52, cfs: 481000 })
    const l = await askNow(NOW, async (url) => {
      if (url.includes('noaa.gov')) throw new Error('silent')
      return url.includes('usgs') ? station : airport
    })
    expect(l.river).toMatchObject({ ft: 10.52, source: { name: expect.stringContaining('Geological') } })
    expect(l.river!.ahead).toEqual([])
  })

  it('follows the forecast between its entries and leaves gaps out', () => {
    const ahead = readForecast(forecast, Date.parse('2026-12-25T09:00:00Z'))
    expect(ahead.map((x) => x.ft)).toEqual([10.4, 9.4, 5.4])
    const river = { ...readGauge(gauge, NOW)!, ahead }
    expect(expected(river, Date.parse('2026-12-26T00:00:00Z'))).toBeCloseTo(9.9, 5)
    expect(expected(river, Date.parse('2027-01-03T00:00:00Z'))).toBeNull()
  })
})

describe('the weather at the airport right now', () => {
  it('skips reports without words and takes the next one', () => {
    const a = readAirport(airport, NOW)!
    expect(a).toMatchObject({ kind: 'clear', words: 'Clear', windFrom: 250, celsius: -1 })
    expect(a.windSpeed).toBeCloseTo(1.54, 2)
  })

  it('finds the sky that fits', () => {
    expect(skyFor('Thunderstorms and Rain', ['thunderstorms', 'rain'], ['BKN'], 4000)).toBe('storm')
    expect(skyFor('Light Rain and Fog/Mist', ['rain', 'fog mist'], ['OVC'], 3000)).toBe('rain')
    expect(skyFor('Light Snow', ['snow'], ['OVC'], 3000)).toBe('snow')
    expect(skyFor('Fog', ['fog'], ['VV'], 400)).toBe('fog')
    expect(skyFor('Mostly Cloudy', [], ['FEW', 'BKN'], 16000)).toBe('overcast')
    expect(skyFor('Partly Cloudy', [], ['SCT'], 16000)).toBe('fair')
    expect(skyFor('Mostly Cloudy', [], [], null)).toBe('overcast')
    expect(skyFor('A Few Clouds', [], [], null)).toBe('fair')
    expect(skyFor('Clear', [], [], null)).toBe('clear')
  })

  it('leaves a storm that is only in sight outside the city', () => {
    const f = {
      features: [observation({ textDescription: 'Thunderstorms in Vicinity', presentWeather: [{ weather: 'thunderstorms', inVicinity: true }], cloudLayers: [{ amount: 'BKN' }] })],
    }
    expect(readAirport(f, NOW)!.kind).toBe('overcast')
  })

  it('takes nothing old', () => {
    expect(readAirport(airport, NOW + 5 * HOUR)).toBeNull()
    expect(readAirport({ features: 'none' }, NOW)).toBeNull()
  })
})

describe('the scenario "Right now"', () => {
  it('sets the levers near the hour of asking and lets go of them elsewhere', async () => {
    const s = rightNow(await live(), { from: [0, 0, 10], to: [0, 100, 10] })!
    expect(s.at(NOW)).toBe(NOW)
    expect(leversAt(s, NOW)).toMatchObject({ stage: 10.52, weather: 'clear', windFrom: 250, windSpeed: 1.5 })
    expect(leversAt(s, NOW - 12 * HOUR)).toMatchObject({ stage: null, weather: 'fair' })
    // Tomorrow the river follows the forecast; nobody knows the weather yet.
    const tomorrow = leversAt(s, Date.parse('2026-12-26T12:30:00Z'))
    expect(tomorrow.stage).toBeCloseTo(9.4, 1)
    expect(tomorrow.weather).toBe('fair')
    expect(leversAt(s, Date.parse('2027-01-10T12:00:00Z')).stage).toBeNull()
  })

  it('moves the river in steps nobody can see', async () => {
    const spans = spansOf(await live()).filter((x) => x.levers.stage !== undefined)
    for (let i = 1; i < spans.length; i++) {
      expect(spans[i]!.from).toBe(spans[i - 1]!.until)
      expect(Math.abs(spans[i]!.levers.stage! - spans[i - 1]!.levers.stage!)).toBeLessThan(0.15)
    }
  })

  it('says what is measured, what is forecast and what is neither', async () => {
    const l = await live()
    expect(liveStage(l, NOW)).toEqual({ ft: 10.52, text: 'read at 3:00 am' })
    expect(liveStage(l, NOW + 24 * HOUR)!.text).toContain('forecast')
    expect(liveStage(l, NOW - 24 * HOUR)).toBeNull()
    expect(report(l)).toBe(
      'The river stood at 10.5 ft at 3:00 am, falling to about 6 ft within a week. Clear at the airport at 3:10 am, 30 degrees, wind from the west-southwest at 3 miles an hour. Boats, trains, planes and traffic remain the recorded and the computed ones.',
    )
  })

  it('does not open when nobody answers, and opens with half an answer', async () => {
    const none = await askNow(NOW, () => Promise.reject(new Error('offline')))
    expect(none).toEqual({ asked: NOW, river: null, air: null })
    expect(rightNow(none, { from: [0, 0, 10], to: [0, 100, 10] })).toBeNull()
    const half = await askNow(NOW, (url) => (url.includes('KMEM') ? Promise.resolve(airport) : Promise.reject(new Error('silent'))))
    const s = rightNow(half, { from: [0, 0, 10], to: [0, 100, 10] })!
    expect(leversAt(s, NOW)).toMatchObject({ stage: null, weather: 'clear' })
    expect(s.sources).toHaveLength(1)
  })
})
