/**
 * Published numbers about electricity in Memphis, with their dates and sources. Only tables here; `power.ts` joins them.
 *
 * MLGW is Memphis Light, Gas and Water, the city's utility. TVA is the Tennessee Valley Authority, which makes the
 * power that MLGW sells. EIA is the statistics office of the US Department of Energy.
 */
export type Dated = readonly (readonly [ms: number, value: number])[]
/** Noon in Memphis, near enough, on a date. */
export const on = (date: string): number => Date.parse(`${date}T18:00:00Z`)
const dated = (...rows: [date: string, value: number][]): Dated => rows.map(([d, v]) => [on(d), v])

/** The last day the facts were checked. Everything later is a deadline, a projection or an assumption. */
export const AS_OF = on('2026-12-24')

// ---- the city ---------------------------------------------------------------------------------------------------

/**
 * Hourly demand of the city in MW, for the 24 hours of the day (each value stands for the middle of its hour).
 * Shape: least squares on the measured hourly demand of the TVA area, 2018 to 2026 (EIA-930, public domain), against
 * hour, weekday and temperature. Level: MLGW's yearly energy and yearly peak, 1999 to 2024 (Siemens for MLGW, Integrated
 * Resource Plan 2020; MLGW Facts and Figures), with the temperatures of the Memphis airport. It meets every yearly
 * peak, and the energy of each year within 2.5 percent.
 */
export const SHAPE = {
  /** On a weekday without heating or cooling, in 2008. */
  base: [1213, 1176, 1157, 1157, 1192, 1287, 1392, 1435, 1459, 1474, 1487, 1488, 1483, 1471, 1465, 1470, 1493, 1523, 1535, 1542, 1518, 1451, 1361, 1276],
  /** Added on a Saturday and on a Sunday. */
  saturday: [-16, -20, -26, -36, -62, -124, -182, -170, -131, -107, -103, -104, -108, -105, -103, -100, -99, -103, -108, -118, -116, -99, -77, -66],
  sunday: [-58, -61, -65, -76, -105, -173, -234, -214, -170, -153, -157, -149, -139, -126, -119, -110, -99, -92, -88, -87, -84, -77, -68, -61],
  /** Per degree Celsius above 20 and below 14. */
  cooling: [82.5, 79.2, 76.4, 73.9, 70.8, 64.5, 57.8, 64.3, 77.3, 92.5, 106.3, 117.3, 124.5, 128.4, 131.1, 132.2, 129.9, 123, 113.7, 105, 101.3, 96.8, 91.5, 86.7],
  heating: [29.6, 30.2, 30.7, 31.2, 31.7, 32.4, 33.1, 32.7, 30.5, 28, 26.3, 24.9, 23.9, 23.3, 22.7, 22.9, 24.7, 28.1, 29, 28.4, 28, 28.2, 28.4, 29],
} as const

/** Share of the 2008 level by year: base load, then cooling. From 1999 on from the fit; before that from the electricity sold in the whole country (EIA). */
export const BASE_LEVEL = [
  [1920, 0.012],
  [1940, 0.04],
  [1950, 0.084],
  [1960, 0.2],
  [1970, 0.403],
  [1980, 0.607],
  [1990, 0.786],
  [1999, 0.96],
  [2008, 1],
  [2027, 0.78],
] as const
/**
 * Cooling since 1999, year by year: set so that the hottest hour of each year meets the peak MLGW published. 2021 and 2022
 * lie between their neighbors, from 2025 on the last value stays.
 */
// prettier-ignore
const COOLING_SINCE_1999 = [
  0.976, 0.881, 1.101, 1.05, 1.092, 1.108, 1.071, 1.017, 0.955, 1.044, 1.016, 0.942, 0.961, 0.956, 1.13, 0.998, 1.017, 1.009, 1.003, 1.109, 1.104, 1.071, 1.064, 1.058, 1.051, 1.096,
]
export const COOLING_LEVEL: readonly (readonly [year: number, level: number])[] = [
  [1935, 0],
  [1950, 0.05],
  [1960, 0.18],
  [1970, 0.42],
  [1980, 0.66],
  [1990, 0.84],
  // The same from April to October, so that a year has one value while it is hot
  ...COOLING_SINCE_1999.flatMap((v, i) => [[1999.3 + i, v] as const, [1999.8 + i, v] as const]),
]

/** Highest hourly demand of each year, MW, as MLGW publishes it. The tests hold the model against these. */
// prettier-ignore
export const YEARLY_PEAK: Readonly<Record<number, number>> = {
  1999: 3234, 2000: 3334, 2001: 3174, 2002: 3211, 2003: 3264, 2004: 3269, 2005: 3390, 2006: 3466, 2007: 3533, 2008: 3336,
  2009: 3287, 2010: 3444, 2011: 3507, 2012: 3256, 2013: 3195, 2014: 3062, 2015: 3226, 2016: 3155, 2017: 3086, 2018: 3097,
  2019: 3161, 2020: 3043, 2023: 3258, 2024: 3090,
}
/** Energy of each year, GWh, from the same sources. */
// prettier-ignore
export const YEARLY_ENERGY: Readonly<Record<number, number>> = {
  1999: 14323, 2000: 14898, 2001: 14629, 2002: 14927, 2003: 14540, 2004: 14866, 2005: 15446, 2006: 15374, 2007: 15869, 2008: 15164,
  2009: 14364, 2010: 15434, 2011: 14863, 2012: 14660, 2013: 14443, 2014: 14297, 2015: 14231, 2016: 14396, 2017: 13795, 2018: 14415,
  2019: 13998, 2020: 13246,
}

/**
 * The city built the coal plant at Allen itself: work began in 1956, power came in 1959. TVA leased it in 1965 and bought
 * it in 1984. Coal ended on 31 March 2018, gas has done the work since the end of April. Southaven opened on 30 May 2003 (TVA).
 */
export const ALLEN_FIRST = on('1959-07-01')
export const ALLEN_LEASED = on('1965-01-01')
export const ALLEN_GAS = on('2018-04-30')
export const SOUTHAVEN_OPEN = on('2003-05-30')

/** The highest hour ever: 15 August 2007 (MLGW Facts and Figures 2024). A press release the next day said 3,484. */
export const RECORD_MW = 3533
/** Average number of electric customers in 2024 (Facts and Figures), in July 2013 (MLGW), and before the storm of 2003 (339,000 were "more than 80 percent" of them). */
export const CUSTOMERS_2024 = 439607
export const CUSTOMERS_2013 = 421000
export const CUSTOMERS_2003 = 420000
/** Street lights MLGW looks after, end of 2024 (Facts and Figures 2024). */
export const STREET_LIGHTS = 111145

/** Mean daily high and low at the airport by month, Celsius, 1991 to 2020 (NOAA, public domain). */
export const HIGHS = [10.4, 12.9, 17.7, 22.8, 27.5, 31.7, 33.1, 32.9, 29.9, 23.8, 16.8, 11.8] as const
export const LOWS = [0.8, 2.7, 7, 11.8, 17, 21.4, 23.3, 22.7, 19, 12.4, 6.2, 2.5] as const

/**
 * Days since May 2025 on which the TVA area drew as much as on the fifteen hardest days of 2026 up to 1 September,
 * 31,358 MW or more (EIA-930), and the hour the order is assumed to begin. MLGW says it gave data centers 15 orders to
 * cut back in that time and does not say when: these are our best guess. The record ends on 6 December 2026.
 */
// prettier-ignore
export const SCARCE_DAYS: Readonly<Record<string, number>> = {
  '2025-07-17': 14, '2025-07-29': 14, '2025-07-30': 14, '2025-08-19': 14, '2025-12-15': 6,
  '2026-01-27': 6, '2026-01-31': 6, '2026-06-30': 14, '2026-07-01': 14, '2026-07-02': 14, '2026-07-21': 14, '2026-07-27': 14, '2026-07-28': 14,
  '2026-08-11': 14, '2026-08-13': 14, '2026-08-14': 14, '2026-08-15': 14, '2026-08-16': 14, '2026-08-17': 14, '2026-08-31': 14,
  '2026-09-01': 14, '2026-09-02': 14, '2026-09-03': 14, '2026-09-04': 14, '2026-09-15': 14, '2026-09-18': 14,
}
export const SCARCE_UNTIL = on('2026-12-06')

/**
 * Customers without power after the storm of 22 July 2003, thousands, one value a day. Peak and tenth day are printed
 * on the chart, the rest is measured from its bars (S. McNeil, National Weather Service, for the Storm Prediction
 * Center; public domain). MLGW: "nearly 339,000", more than 80 percent of its customers.
 */
export const STORM_2003 = [338, 230, 200, 176, 134, 110, 81, 74, 69, 59, 47, 26, 16, 9, 3, 0] as const

// ---- Colossus ---------------------------------------------------------------------------------------------------

/**
 * Power the installed computers can draw, MW. Epoch AI (CC BY 4.0), estimated from satellite images. Between two pictures
 * the halls fill evenly (assumed). After the last one, of 28 October 2026, nothing is added until the two weeks before the
 * dates that Epoch AI expects for the next halls, 5 February and 5 March 2027: no source confirms that they started earlier.
 */
export const COMPUTE_1 = dated(['2024-07-03', 0], ['2024-08-11', 35], ['2024-09-02', 139], ['2025-02-17', 278], ['2025-07-22', 340], ['2025-09-17', 268], ['2025-11-07', 340])
export const COMPUTE_2 = dated(
  ['2025-08-01', 0],
  ['2025-10-19', 239],
  ['2026-04-06', 490],
  ['2026-06-15', 946],
  ['2026-09-16', 1119],
  ['2026-10-28', 1246],
  ['2027-01-22', 1246],
  ['2027-02-05', 1511],
  ['2027-02-19', 1511],
  ['2027-03-05', 1776],
)
/**
 * Chips. Epoch AI and the company's stock prospectus; the last figure for Colossus 2, of 25 September 2026, is Elon Musk's.
 * He also named 1.2 million for the end of 2026. Nobody has counted those, so the number stays where it is.
 */
export const CHIPS_1 = dated(['2024-07-03', 0], ['2024-07-22', 32000], ['2024-09-02', 100000], ['2025-02-17', 200000], ['2025-07-22', 230000])
export const CHIPS_2 = dated(['2025-09-15', 0], ['2026-01-31', 110000], ['2026-04-30', 220000], ['2026-06-30', 440000], ['2026-09-25', 550000])

/** Turbines standing at Colossus 1: up to 35 in the first year, a county permit for 15 on 2 July 2025, 12 counted in images of 2026. The growth in between is assumed. */
export const STANDING_1 = dated(['2024-07-03', 0], ['2024-09-02', 18], ['2025-03-31', 35], ['2025-06-15', 35], ['2025-07-22', 15], ['2026-01-31', 12])
/**
 * The temporary turbines of the Southaven plant as the state lists them: day added, last day, MW by the maker, how many.
 * Mississippi DEQ, agreed order 7739-26 of 30 July 2026 as amended on 11 September 2026, appendix A, which has 68 units and
 * one that never came. Last days after AS_OF are deadlines.
 */
// prettier-ignore
export const LISTED: readonly (readonly [added: string, last: string, mw: number, units: number])[] = [
  ['2025-08-01', '2026-12-31', 16, 3], ['2025-08-18', '2026-12-31', 16, 1], ['2025-08-19', '2026-12-31', 16, 1], ['2025-08-19', '2026-08-18', 35, 1],
  ['2025-08-20', '2026-12-31', 16, 1], ['2025-08-21', '2026-12-31', 16, 1], ['2025-08-23', '2026-08-22', 35, 1], ['2025-08-25', '2026-08-24', 35, 1],
  ['2025-08-26', '2026-08-25', 30.988, 2], ['2025-08-27', '2026-08-26', 30.988, 1], ['2025-08-28', '2026-08-27', 30.988, 2], ['2025-08-28', '2027-05-05', 30.988, 1],
  ['2025-08-28', '2027-05-08', 30.988, 1], ['2025-08-29', '2026-08-28', 30.988, 1], ['2025-11-30', '2026-12-31', 16, 3], ['2025-12-03', '2026-12-31', 16, 1],
  ['2025-12-05', '2026-12-31', 16, 1], ['2025-12-07', '2026-12-31', 16, 1], ['2025-12-18', '2026-12-17', 35, 1], ['2025-12-18', '2026-12-17', 30.988, 1],
  ['2026-01-06', '2026-12-31', 16, 1], ['2026-03-24', '2027-03-23', 29.4, 1], ['2026-03-25', '2027-03-24', 36.9, 1], ['2026-03-25', '2027-03-24', 35, 2],
  ['2026-03-25', '2027-03-24', 29.4, 2], ['2026-03-27', '2027-03-26', 35, 1], ['2026-04-03', '2027-04-02', 36.9, 1], ['2026-04-03', '2027-04-02', 29.4, 2],
  ['2026-04-23', '2027-04-22', 29.4, 1], ['2026-04-27', '2027-04-26', 35, 1], ['2026-04-28', '2027-04-27', 29.4, 2], ['2026-04-28', '2027-04-27', 22.5, 2],
  ['2026-05-01', '2027-04-30', 22.5, 2], ['2026-05-02', '2027-05-01', 30.988, 1], ['2026-05-02', '2027-05-01', 35, 3], ['2026-05-02', '2027-05-01', 36.9, 1],
  ['2026-05-03', '2027-05-02', 35, 1], ['2026-05-06', '2027-05-05', 22.5, 1], ['2026-05-06', '2026-08-27', 29.4, 1], ['2026-05-07', '2027-05-06', 30.988, 1],
  ['2026-05-09', '2026-08-27', 29.4, 1], ['2026-05-09', '2027-05-08', 29.4, 2], ['2026-06-09', '2027-06-08', 30.988, 1], ['2026-06-10', '2027-06-09', 22.5, 1],
  ['2026-07-09', '2027-07-08', 29.4, 3], ['2026-07-10', '2027-07-09', 29.4, 3], ['2026-07-14', '2027-07-13', 29.4, 1], ['2026-07-15', '2027-07-14', 29.4, 2],
]
/** What the units on the list add up to, as a series that changes at midnight. */
function listed(of: (mw: number, units: number) => number): Dated {
  const HALF = 12 * 3600000
  const units = LISTED.map(([added, last, mw, n]) => [on(added) - HALF, on(last) + HALF, of(mw, n)] as const)
  const sum = (ms: number) => units.reduce((s, [from, until, v]) => (ms > from && ms <= until ? s + v : s), 0)
  const days = [...new Set(units.flatMap(([from, until]) => [from, until]))].sort((a, b) => a - b)
  return days.flatMap((ms) => [[ms, sum(ms)] as const, [ms + 1, sum(ms + 1)] as const])
}
/** How many temporary turbines stand there, and their MW together. */
export const TEMPORARY_2 = listed((_, units) => units)
export const RATED_2 = listed((mw, units) => mw * units)
/** Permanent turbines standing there: 34 of the 41 permitted ones on 28 October 2026 (counted in the image Epoch AI shows). All 41 by July 2027 is assumed. */
export const PERMANENT_2 = dated(['2026-03-11', 0], ['2026-10-28', 34], ['2027-07-15', 41])
export const PERMANENT_MW = 1200 / 41

/**
 * What the public grid can bring, MW. Colossus 1: 8 at first, 150 since its own substation of May 2025 (MLGW). TVA approved
 * another 150 in February 2026; it is assumed to flow by the start of January 2027, when the county permit for the turbines ends.
 */
export const GRID_1 = dated(['2024-07-03', 0], ['2024-07-22', 8], ['2025-04-28', 8], ['2025-05-01', 150], ['2026-12-30', 150], ['2027-01-02', 300])
/**
 * Colossus 2: next to nothing until the 500,000-volt line of 29 November 2026. TVA gave no figure for it, Elon Musk said
 * "almost a gigawatt". The steps are set so that the number of running turbines meets what the mayor of Southaven
 * said: 45 on 30 November, then 21 on 5 December and 12 at the end of the month (both forecasts). The gigawatt is assumed
 * to be nearly reached when the next halls draw power, in March 2027.
 */
export const GRID_2 = dated(['2025-08-01', 0.5], ['2026-11-29', 8], ['2026-11-30', 30], ['2026-12-05', 600], ['2026-12-31', 820], ['2027-03-05', 950])
export const LINE_500 = on('2026-11-29')

/** Battery cabinets: 240 at Colossus 1 (the company, and counted), 720 and later 1,377 at Colossus 2 (counted). MWh each from 2.8 GWh for 720 (Canary Media). */
export const CABINETS_1 = dated(['2025-05-01', 0], ['2025-07-22', 240])
export const CABINETS_2 = dated(['2026-01-31', 0], ['2026-07-31', 720], ['2026-10-28', 1377])
export const CABINET_MWH = 3.9

/** Solar farm beside Colossus 1: planned at 30 MW, seen complete in images of June 2026. */
export const SOLAR_1 = dated(['2026-02-15', 0], ['2026-06-15', 30])

/** Dates the readings and happenings refer to. */
export const RENAMED = { SpaceXAI: Date.parse('2026-07-06T05:00:00Z'), SpaceXSI: Date.parse('2026-10-04T05:00:00Z') } as const
