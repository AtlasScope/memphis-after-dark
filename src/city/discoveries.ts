/**
 * Small true things, found by being in the right place, some only at the right hour or river level. To add one, add
 * an entry: no code changes. Heights and distances are metres, hours are Memphis time.
 */
import { localParts, localWeekday } from '../core/time'
import { sunCrossing } from './evening'
import type { Source } from './places'

export interface Window {
  /** Local hours [from, to); may run past midnight, e.g. [22.5, 1]. Several windows may be given. */
  hours?: readonly (readonly [from: number, to: number])[]
  /** Months, 1 to 12. */
  months?: readonly number[]
  /** Days of the month, for one date a year together with `months`. */
  days?: readonly number[]
  /** 0 is Sunday. */
  weekdays?: readonly number[]
  /** Only between sunset and sunrise, or only while the sun is up. */
  sun?: 'down' | 'up'
  /** Only between these years, first and last included. */
  years?: readonly [from: number, to: number]
  /** River stage in feet. */
  stage?: readonly [from: number, to: number]
}

export interface Discovery {
  id: string
  title: string
  text: string
  east: number
  north: number
  /** Height of the thing itself above the gauge zero. */
  up: number
  /** How close the camera must be. */
  within: number
  when?: Window
  /** The window in words, for the list: "at 11 am and 5 pm". */
  hint?: string
  source: Source
}

export const DISCOVERIES: readonly Discovery[] = [
  {
    id: 'ducks',
    title: 'The ducks take the elevator',
    text: 'A former circus trainer, Edward Pembroke, offered in 1940 to teach the hotel\u2019s ducks to march. He stayed Duckmaster until 1991. Each team of five works three months and then goes home to a farm.',
    east: 749,
    north: -313,
    up: 30,
    within: 420,
    when: {
      hours: [
        [10.9, 11.25],
        [16.9, 17.25],
      ],
    },
    hint: 'near the Peabody, at 11 am and 5 pm',
    source: { name: 'The Peabody Memphis', url: 'https://www.peabodymemphis.com/peabody-ducks' },
  },
  {
    id: 'light-show',
    title: 'Every half hour the bridge performs',
    text: 'From sundown to 10:30 pm the M bridge runs a light show at the top and the middle of every hour. In between it glows in a color someone asked for.',
    east: -150,
    north: 897,
    up: 45,
    within: 1900,
    when: { sun: 'down', hours: [[16, 22.7]] },
    hint: 'near the M bridge, between sundown and 10:30 pm',
    source: { name: 'Downtown Memphis, Mighty Lights', url: 'https://downtownmemphis.com/go/mighty-lights' },
  },
  {
    id: 'tom-lee',
    title: 'Tom Lee and the Zev',
    text: 'When the steamer M. E. Norman rolled over on May 8, 1925, Tom Lee turned his small boat around. The Zev made trip after trip until 32 people were on the sandbar. He could not swim.',
    east: -330,
    north: -1080,
    up: 14,
    within: 420,
    hint: 'in Tom Lee Park',
    source: { name: 'Memphis River Parks Partnership', url: 'https://www.memphisriverparks.org/news/tom-lee-a-heros-tale' },
  },
  {
    id: 'room-306',
    title: 'Room 306',
    text: 'Every April 4 at one minute past six in the evening the wreath on this balcony is changed. That is the minute Dr. Martin Luther King Jr. was shot, in 1968.',
    east: 238,
    north: -1158,
    up: 25,
    within: 200,
    hint: 'at the Lorraine Motel',
    source: { name: 'National Civil Rights Museum', url: 'https://www.civilrightsmuseum.org/about/' },
  },
  {
    id: 'crystal-skull',
    title: 'What was welded into the tip',
    text: 'Soon after the Pyramid opened, workers found a metal box fixed to the steel at the very top. In it, wrapped in velvet, was a skull of crystal the size of a fist, put there in secret by one of the backers.',
    east: 737,
    north: 1217,
    up: 108,
    within: 330,
    hint: 'close to the tip of the Pyramid',
    source: { name: 'Memphis Flyer, May 6, 2021', url: 'https://issuu.com/contemporarymedia/docs/memphisflyer_05_06_2021/10' },
  },
  {
    id: 'eighteen-locomotives',
    title: 'Eighteen locomotives at once',
    text: 'On May 12, 1892 the engineers proved the Frisco Bridge by rolling eighteen coupled locomotives onto it, 1,400 tons in all. It held, and trains have crossed on it ever since.',
    east: -1500,
    north: -1905,
    up: 40,
    within: 620,
    hint: 'near the old bridges',
    source: { name: 'George S. Morison, The Memphis Bridge, 1893', url: 'https://www.e-rara.ch/zut/content/pagetext/4875370' },
  },
  {
    id: 'river-model',
    title: 'A thousand miles in a short walk',
    text: 'The channel in the concrete is the Mississippi from Cairo to the Gulf, bend for bend. Walk its length, 2,000 feet, and you have covered about a thousand miles of river.',
    east: 118,
    north: 320,
    up: 15,
    within: 260,
    hint: 'on Mud Island',
    source: { name: 'Mud Island, Memphis (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Mud_Island,_Memphis' },
  },
  {
    id: 'night-train',
    title: 'Changing cars in Memphis',
    text: 'The train in the song still stops here, still at night: the northbound City of New Orleans is due at 10:45 pm. The next stop but a few is Chicago, at breakfast time.',
    east: 57,
    north: -1401,
    up: 32,
    within: 480,
    when: {
      hours: [
        [22.5, 23.2],
        [6.65, 7.1],
      ],
    },
    hint: 'near Central Station, when a train is due',
    source: { name: 'Amtrak timetable, December 2026', url: 'https://content.amtrak.com/content/timetable/City%20of%20New%20Orleans.pdf' },
  },
  {
    id: 'old-water',
    title: 'Rain from two thousand years ago',
    text: 'In 1887 an ice company drilled 354 feet down for clean water and struck a layer of sand full of it. Memphis has drunk from that sand ever since. Most of the water in it fell as rain more than 2,000 years ago.',
    east: 1330,
    north: 95,
    up: 20,
    within: 420,
    hint: 'east of downtown, where Court Avenue meets Danny Thomas Boulevard',
    source: { name: 'CAESER, University of Memphis', url: 'https://caeser.memphis.edu/resources/memphis-aquifer/' },
  },
  {
    id: 'mooring-rings',
    title: 'Iron rings for steamboats',
    text: 'More than 100 iron rings are still set into these stones. At high stages the river covers them; when it is low the landing shows its full height and the stones run on down to the water.',
    east: 330,
    north: -60,
    up: 9,
    within: 320,
    when: { stage: [-13, 14] },
    hint: 'at Cobblestone Landing, when the river is below 14 ft',
    source: { name: 'City of Memphis', url: 'https://memphistn.gov/city-of-memphis-celebrates-completion-of-historic-cobblestone-landing-restoration/' },
  },
  {
    id: 'crosstown-opening',
    title: 'Built in half a year',
    text: 'Sears put this tower up in about six months. On August 27, 1927, its first day, nearly 30,000 people came to see it.',
    east: 4086,
    north: 806,
    up: 60,
    within: 520,
    hint: 'near Crosstown Concourse',
    source: { name: 'Crosstown Concourse (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Crosstown_Concourse' },
  },
  {
    id: 'highway-gauge',
    title: 'Sixty feet between two summers',
    text: 'You are looking at one of the most restless water levels in the country. In 2011 the river stood 60 feet higher at Memphis than it did in 2023, about the height of a five-story building.',
    east: -1180,
    north: -1700,
    up: -3,
    within: 700,
    when: { stage: [-13, -5] },
    hint: 'near the old bridges, when the river is below \u22125 ft',
    source: { name: 'National Weather Service, Memphis gauge', url: 'https://water.noaa.gov/gauges/MEMT1' },
  },
  {
    id: 'three-clicks',
    title: 'Three clicks and the bridge goes dark',
    text: 'A towboat pilot who needs to see the small green lamps in the middle of the arches can switch the big show off: three quick clicks on marine channel 28 darken this bridge for 15 minutes.',
    east: -290,
    north: 880,
    up: 20,
    within: 420,
    when: { sun: 'down', hours: [[16, 22.7]] },
    hint: 'on the water under the western arch of the M bridge, during the light show hours',
    source: { name: 'U.S. Coast Guard Light List, on the river charts of the Corps of Engineers', url: 'https://ienccloud.us' },
  },
  {
    id: 'two-arches',
    title: 'One arch down, one arch up',
    text: 'Tows going down the river run through the arch next to Memphis, tows going up through the other one. On the days recorded at this level more than nine in ten kept to it.',
    east: -152,
    north: 905,
    up: 60,
    within: 420,
    when: { stage: [5, 25] },
    hint: 'beside the middle pier of the M bridge, at an ordinary river level',
    source: { name: 'MarineCadastre vessel positions', url: 'https://hub.marinecadastre.gov/' },
  },
  {
    id: 'thousand-trucks',
    title: 'A thousand trucks, one crew',
    text: 'Fifteen barges full of grain carry as much as 216 rail cars or 1,000 trucks. More than half of what passes Memphis on the way south is grain and other farm products.',
    east: -620,
    north: -420,
    up: 6,
    within: 380,
    hint: 'in the middle of the river, across from Beale Street',
    source: { name: 'U.S. Department of Agriculture, 2025', url: 'https://www.ams.usda.gov/sites/default/files/media/ReliableWaterwaySystem042025.pdf' },
  },
  {
    id: 'green-and-brown',
    title: 'Where the waters meet',
    text: 'The harbor behind Mud Island stays dark green all year. The river is brown most of the time, and then the line between the two shows from above, just off the tip of the island.',
    east: 40,
    north: -170,
    up: 6,
    within: 480,
    when: { sun: 'up' },
    hint: 'above the south tip of Mud Island, by day',
    source: { name: 'Measured in Copernicus Sentinel-2 images of 74 clear days', url: 'https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-2' },
  },
  {
    id: 'buoy-tender',
    title: 'The boat that moves the channel',
    text: 'The Coast Guard cutter Kankakee has her berth on this quiet side of Mud Island. The river never keeps its channel for long, so her crew goes out and moves the buoys after it.',
    east: 838,
    north: 1575,
    up: 6,
    within: 340,
    hint: 'in the harbor north of the A. W. Willis bridge',
    source: { name: 'U.S. Coast Guard, 75-foot river buoy tenders', url: 'https://www.uscg.mil/Assets/Article/1822439/75-foot-river-buoy-tenders' },
  },
  {
    id: 'first-night',
    title: '186 packages',
    text: 'That was all the freight on the first night, April 17, 1973: fourteen small jets took it from here to 25 cities.',
    east: 7900,
    north: -9300,
    up: 60,
    within: 1700,
    hint: 'over the FedEx hub',
    source: { name: 'FedEx history', url: 'https://www.fedex.com/en-us/about/history.html' },
  },
  {
    id: 'lights-in-the-east',
    title: 'The chain of lights',
    text: 'Those are not stars. On a weeknight there is hardly a minute between a quarter to ten and one without a freighter on its way down to the hub. When the wind is from the south their landing lights hang in the eastern sky, one behind the other.',
    east: -500,
    north: -1050,
    up: 16,
    within: 420,
    when: { hours: [[21.8, 1]], weekdays: [1, 2, 3, 4, 5] },
    hint: 'in Tom Lee Park, on a weeknight between ten and one',
    source: { name: 'adsb.lol, aircraft positions recorded in December 2026', url: 'https://github.com/adsblol/globe_history_2026' },
  },
]

const inHours = (h: number, [from, to]: readonly [number, number]) => (from <= to ? h >= from && h < to : h >= from || h < to)

/** Whether a discovery can be made at a moment and river level. */
export function isOpen(w: Window | undefined, ms: number, stage: number): boolean {
  if (!w) return true
  const p = localParts(ms)
  const hour = p.hour + p.minute / 60 + p.second / 3600
  if (w.years && (p.year < w.years[0] || p.year > w.years[1])) return false
  if (w.months && !w.months.includes(p.month)) return false
  if (w.days && !w.days.includes(p.day)) return false
  if (w.weekdays && !w.weekdays.includes(localWeekday(ms))) return false
  if (w.hours && !w.hours.some((r) => inHours(hour, r))) return false
  if (w.stage && (stage < w.stage[0] || stage > w.stage[1])) return false
  if (w.sun) {
    const up = ms > sunCrossing(ms, -0.8, true) && ms < sunCrossing(ms, -0.8)
    if (up !== (w.sun === 'up')) return false
  }
  return true
}

/** The closest discovery the camera has come upon, or null. `skip` holds the ids already collected. */
export function discoveryNear(east: number, north: number, up: number, ms: number, stage: number, skip: ReadonlySet<string>): Discovery | null {
  let best: Discovery | null = null
  let share = 1
  for (const d of DISCOVERIES) {
    if (skip.has(d.id)) continue
    const k = Math.hypot(d.east - east, d.north - north, d.up - up) / d.within
    if (k < share && isOpen(d.when, ms, stage)) {
      share = k
      best = d
    }
  }
  return best
}
