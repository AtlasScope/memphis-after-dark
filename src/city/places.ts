/** Places worth flying to: one true, specific sentence each, with where it comes from. */
import type { ViewSpec } from './types'

export interface Source {
  name: string
  url: string
}

export type PlaceKind = 'river' | 'downtown' | 'music' | 'farther'

export const PLACE_KINDS: Record<PlaceKind, string> = {
  river: 'River and bridges',
  downtown: 'Downtown',
  music: 'Music',
  farther: 'Farther out',
}

export interface Place {
  id: string
  name: string
  kind: PlaceKind
  /** What a guide would say if allowed only one breath. */
  line: string
  view: ViewSpec
  /** East and north of a good spot to stand, when it can be seen on foot. */
  stand?: readonly [east: number, north: number]
  source: Source
}

export const PLACES: readonly Place[] = [
  {
    id: 'm-bridge',
    name: 'The M bridge',
    kind: 'river',
    line: 'Opened in 1973. Its two 900-foot arches carry nearly 10,000 lights that can be set one by one.',
    view: { from: [-560, 380, 22], to: [-150, 897, 46], fov: 56 },
    stand: [60, 560],
    source: { name: 'Signify, Mighty Lights', url: 'https://www.signify.com/en-us/blog/archive/showcase/mighty-lights' },
  },
  {
    id: 'old-bridges',
    name: 'The three old bridges',
    kind: 'river',
    line: 'Side by side: a rail bridge from 1892, another from 1916, and the highway bridge that took over the cars in 1949.',
    view: { from: [-760, -1480, 42], to: [-1500, -1860, 28], fov: 50 },
    stand: [-640, -1624],
    source: { name: 'Encyclopedia of Arkansas', url: 'https://encyclopediaofarkansas.net/entries/memphis-arkansas-memorial-bridge-4727' },
  },
  {
    id: 'big-river-crossing',
    name: 'Big River Crossing',
    kind: 'river',
    line: 'Since 2016 you can walk to Arkansas beside the freight trains, on the longest public footbridge over the Mississippi.',
    view: { from: [-1120, -1960, 58], to: [-1720, -1640, 34], fov: 50 },
    source: { name: 'Downtown Memphis Commission', url: 'https://downtownmemphis.com/post/big-river-crossing-confirms-opening' },
  },
  {
    id: 'tom-lee-park',
    name: 'Tom Lee Park',
    kind: 'river',
    line: 'Named for a river worker who could not swim and still pulled 32 people from the water on May 8, 1925.',
    view: { from: [40, -560, 60], to: [-330, -1080, 12], fov: 50 },
    stand: [-240, -860],
    source: { name: 'Memphis River Parks Partnership', url: 'https://www.memphisriverparks.org/news/tom-lee-a-heros-tale' },
  },
  {
    id: 'cobblestones',
    name: 'Cobblestone Landing',
    kind: 'river',
    line: 'Steamboats tied up here. The stones and more than 100 mooring rings were restored in 2025 after two decades of planning.',
    view: { from: [120, -200, 16], to: [420, -20, 24], fov: 52 },
    stand: [330, -60],
    source: { name: 'City of Memphis', url: 'https://memphistn.gov/city-of-memphis-celebrates-completion-of-historic-cobblestone-landing-restoration/' },
  },
  {
    id: 'mud-island',
    name: 'Mud Island River Park',
    kind: 'river',
    line: 'A concrete model of the lower Mississippi runs through the park for 2,000 feet. One step covers about a mile of river.',
    view: { from: [250, 60, 80], to: [105, 350, 14], fov: 50 },
    stand: [118, 300],
    source: { name: 'Mud Island, Memphis (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Mud_Island,_Memphis' },
  },
  {
    id: 'wolf-harbor',
    name: 'Wolf River Harbor',
    kind: 'river',
    line: 'The Wolf River ran through here until 1960, when it was sent around the north end of the island and left this still water behind.',
    view: { from: [330, 60, 30], to: [560, 900, 14], fov: 50 },
    source: { name: 'Mud Island, Memphis (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Mud_Island,_Memphis' },
  },
  {
    id: 'beale-landing',
    name: 'Beale Street Landing',
    kind: 'river',
    line: 'The boat dock floats on barges and rides up and down with the river; a five-level spiral ramp takes up the difference.',
    view: { from: [-80, -330, 34], to: [80, -480, 10], fov: 50 },
    stand: [70, -470],
    source: { name: 'SSR Engineers', url: 'https://www.ssr-inc.com/?p=340' },
  },
  {
    id: 'harbor-town',
    name: 'Harbor Town',
    kind: 'river',
    line: 'A whole neighborhood on a sandbar the river only began to build around 1900.',
    view: { from: [240, 2420, 95], to: [700, 2980, 8], fov: 48 },
    stand: [378, 2821],
    source: { name: 'Shelby County history, TNGenWeb', url: 'https://tn-roots.com/tnshelby/history/mud_island.htm' },
  },
  {
    id: 'pyramid',
    name: 'The Pyramid',
    kind: 'downtown',
    line: '321 feet tall. It opened in 1991 as a basketball arena and has sold fishing tackle since 2015.',
    view: { from: [330, 880, 34], to: [737, 1217, 48], fov: 52 },
    stand: [560, 1100],
    source: { name: 'Memphis Pyramid (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Memphis_Pyramid' },
  },
  {
    id: 'art-museum',
    name: 'Memphis Art Museum',
    kind: 'downtown',
    line: 'The newest building on the bluff: it opened on December 6, 2026, and people who live in Memphis enter free.',
    view: { from: [230, -20, 42], to: [440, -92, 27], fov: 48 },
    source: { name: 'The Art Newspaper', url: 'https://www.theartnewspaper.com/2026/12/03/new-memphis-art-museum-opens-2026' },
  },
  {
    id: 'court-square',
    name: 'Court Square',
    kind: 'downtown',
    line: 'Set aside in 1819 for a courthouse that was never built. The iron fountain came in 1876.',
    view: { from: [690, 40, 58], to: [752, 118, 26], fov: 56 },
    stand: [745, 95],
    source: { name: 'University of Memphis Special Collections', url: 'https://digitalcommons.memphis.edu/speccoll-mss-commercialappeal4/213' },
  },
  {
    id: 'peabody',
    name: 'The Peabody',
    kind: 'downtown',
    line: 'Five mallards ride the elevator down to the lobby fountain at 11 in the morning and back to the roof at 5.',
    view: { from: [590, -440, 92], to: [752, -310, 52], fov: 48 },
    stand: [690, -345],
    source: { name: 'The Peabody Memphis', url: 'https://www.peabodymemphis.com/peabody-ducks' },
  },
  {
    id: 'sterick',
    name: 'Sterick Building',
    kind: 'downtown',
    line: 'The tallest building in Tennessee until 1957, empty since 1986, and now being rebuilt as homes and a hotel.',
    view: { from: [690, -190, 128], to: [927, -24, 84], fov: 46 },
    source: { name: 'CoStar', url: 'https://www.costar.com/article/574942509/historic-downtown-memphis-office-tower-sells-to-developer' },
  },
  {
    id: 'autozone-park',
    name: 'AutoZone Park',
    kind: 'downtown',
    line: 'Home of the Redbirds since April 1, 2000. No minor league ballpark had ever cost as much to build.',
    view: { from: [860, -340, 88], to: [1012, -214, 13], fov: 52 },
    source: { name: 'AutoZone Park (Baseball-Reference)', url: 'https://www.baseball-reference.com/bullpen/AutoZone_Park' },
  },
  {
    id: 'fedexforum',
    name: 'FedExForum',
    kind: 'downtown',
    line: 'Home of the Grizzlies since 2004, with 17,794 seats a short walk from Beale Street.',
    view: { from: [640, -600, 96], to: [841, -751, 28], fov: 48 },
    stand: [760, -660],
    source: { name: 'FedExForum (Wikipedia)', url: 'https://en.wikipedia.org/wiki/FedExForum' },
  },
  {
    id: 'lorraine',
    name: 'National Civil Rights Museum',
    kind: 'downtown',
    line: 'Dr. Martin Luther King Jr. was killed on this balcony on April 4, 1968. A white wreath marks the place.',
    view: { from: [172, -1128, 27], to: [240, -1160, 24], fov: 50 },
    stand: [185, -1140],
    source: { name: 'Society of Architectural Historians', url: 'https://sah-archipedia.org/buildings/TN-01-157-0057' },
  },
  {
    id: 'central-station',
    name: 'Central Station',
    kind: 'downtown',
    line: "Amtrak's City of New Orleans calls at 6:55 in the morning on its way south and at 10:45 at night on its way to Chicago.",
    view: { from: [-70, -1290, 56], to: [62, -1405, 33], fov: 48 },
    stand: [90, -1385],
    source: { name: 'Amtrak timetable, December 2026', url: 'https://content.amtrak.com/content/timetable/City%20of%20New%20Orleans.pdf' },
  },
  {
    id: 'beale-street',
    name: 'Beale Street',
    kind: 'music',
    line: 'W. C. Handy put the blues on paper here. The park with his name opened in 1931, when he still had 27 years to live.',
    view: { from: [440, -556, 34], to: [760, -606, 20], fov: 54 },
    stand: [640, -588],
    source: { name: 'National Park Service', url: 'https://www.nps.gov/locations/lowermsdeltaregion/wc-handy.htm' },
  },
  {
    id: 'orpheum',
    name: 'Orpheum Theatre',
    kind: 'music',
    line: 'The Wurlitzer that played on opening night, November 19, 1928, has been restored and is back in the house.',
    view: { from: [300, -450, 52], to: [410, -534, 32], fov: 48 },
    stand: [368, -505],
    source: { name: 'Orpheum Theatre Group', url: 'https://orpheum-memphis.com/about-us/the-mighty-wurlitzer' },
  },
  {
    id: 'sun-studio',
    name: 'Sun Studio',
    kind: 'music',
    line: 'In July 1954 Elvis Presley recorded "That\'s All Right" in this small brick building on Union Avenue.',
    view: { from: [1975, -585, 40], to: [2028, -636, 31], fov: 46 },
    stand: [2005, -612],
    source: { name: 'Elvis at Sun (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Elvis_at_Sun' },
  },
  {
    id: 'stax',
    name: 'Stax Museum',
    kind: 'music',
    line: 'Rebuilt on the spot where the studio stood, down to the sloping floor of the old movie theater that became Studio A.',
    view: { from: [2560, -3180, 58], to: [2625, -3244, 41], fov: 46 },
    stand: [2598, -3215],
    source: { name: 'Stax Museum of American Soul Music (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Stax_Museum_of_American_Soul_Music' },
  },
  {
    id: 'overton-shell',
    name: 'Overton Park Shell',
    kind: 'music',
    line: "Elvis Presley's first paid concert was here, on July 30, 1954. He was not the headliner.",
    view: { from: [5870, 230, 62], to: [5958, 133, 29], fov: 46 },
    source: { name: 'Overton Park Shell (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Overton_Park_Shell' },
  },
  {
    id: 'graceland',
    name: 'Graceland',
    kind: 'music',
    line: 'Elvis bought the house and 13.8 acres in March 1957 for $102,500. He was 22.',
    view: { from: [3230, -10900, 62], to: [3100, -11002, 22], fov: 46 },
    source: { name: 'Graceland (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Graceland' },
  },
  {
    id: 'crosstown',
    name: 'Crosstown Concourse',
    kind: 'farther',
    line: 'Sears filled mail orders here from 1927 to 1993. After 24 empty years it reopened as homes, clinics, studios and a school.',
    view: { from: [3800, 560, 118], to: [4086, 806, 52], fov: 46 },
    stand: [4000, 720],
    source: { name: 'Crosstown Concourse (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Crosstown_Concourse' },
  },
  {
    id: 'st-jude',
    name: 'St. Jude Children\u2019s Research Hospital',
    kind: 'farther',
    line: 'When it opened in 1962 about one child in five survived cancer. In the United States it is now more than four in five.',
    view: { from: [1210, 700, 130], to: [1512, 970, 20], fov: 48 },
    source: { name: 'St. Jude, history', url: 'https://www.stjude.org/about-st-jude/history.html' },
  },
  {
    id: 'fedex-hub',
    name: 'The FedEx hub',
    kind: 'farther',
    line: 'On a weeknight about 155 cargo aircraft land here between a quarter to ten and a quarter past one. By six they are gone again.',
    view: { from: [5900, -10150, 290], to: [7000, -11600, 34], fov: 46 },
    source: { name: 'adsb.lol, aircraft positions recorded in December 2026', url: 'https://github.com/adsblol/globe_history_2026' },
  },
  {
    id: 'colossus',
    name: 'Colossus',
    kind: 'farther',
    line: 'An empty appliance factory that xAI turned into one of the largest computers in the world in 122 days in 2024.',
    view: { from: [-8280, -8980, 170], to: [-8780, -9440, 12], fov: 46 },
    source: { name: 'xAI, Memphis', url: 'https://x.ai/memphis' },
  },
]

export const placeById = (id: string): Place | undefined => PLACES.find((p) => p.id === id)

/** The listed place closest to a spot, if one is near enough to name it by. */
export function nearestPlace(east: number, north: number, within = 450): Place | null {
  let best: Place | null = null
  let d = within
  for (const p of PLACES) {
    const [e, n] = p.view.to
    const k = Math.hypot(e - east, n - north)
    if (k < d) {
      d = k
      best = p
    }
  }
  return best
}
