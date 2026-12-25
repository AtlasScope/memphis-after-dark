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
  /** Nothing to see there without a model: offered only when a landmark stands where the view points. */
  modelled?: true
  /** There is a file on this place: what is known, who says so, and how it grew. */
  dossier?: true
  source: Source
}

export const PLACES: readonly Place[] = [
  {
    id: 'm-bridge',
    name: 'The M bridge',
    kind: 'river',
    line: 'Opened in 1973. Its two 900-foot arches carry nearly 10,000 lights that can be set one by one.',
    view: { from: [-330, 420, 10], to: [-150, 897, 60], fov: 44 },
    stand: [60, 560],
    source: { name: 'Signify, Mighty Lights', url: 'https://www.signify.com/en-us/blog/archive/showcase/mighty-lights' },
  },
  {
    id: 'old-bridges',
    name: 'The three old bridges',
    kind: 'river',
    line: 'Side by side: a rail bridge from 1892, another from 1916, and the highway bridge that took over the cars in 1949.',
    view: { from: [-830, -1580, 150], to: [-1700, -2010, 25], fov: 44 },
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
    view: { from: [-214, -850, 35], to: [-420, -1045, 15], fov: 50 },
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
    view: { from: [150, -10, 64], to: [66, 300, 12], fov: 50 },
    stand: [76, 262],
    source: { name: 'Mud Island, Memphis (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Mud_Island,_Memphis' },
  },
  {
    id: 'wolf-harbor',
    name: 'Wolf River Harbor',
    kind: 'river',
    line: 'The Wolf River ran through here until 1960, when it was sent around the north end of the island and left this still water behind.',
    view: { from: [290, 110, 12], to: [470, 900, 26], fov: 50 },
    source: { name: 'Mud Island, Memphis (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Mud_Island,_Memphis' },
  },
  {
    id: 'beale-landing',
    name: 'Beale Street Landing',
    kind: 'river',
    line: 'The boat dock floats on barges and rides up and down with the river; a five-level spiral ramp takes up the difference.',
    view: { from: [-40, -440, 14], to: [85, -470, 13], fov: 50 },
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
    view: { from: [450, 1010, 28], to: [737, 1217, 44], fov: 44 },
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
    view: { from: [822, 52, 60], to: [742, 128, 30], fov: 56 },
    stand: [745, 95],
    source: { name: 'University of Memphis Special Collections', url: 'https://digitalcommons.memphis.edu/speccoll-mss-commercialappeal4/213' },
  },
  {
    id: 'peabody',
    name: 'The Peabody',
    kind: 'downtown',
    line: 'Five mallards ride the elevator down to the lobby fountain at 11 in the morning and back to the roof at 5.',
    view: { from: [625, -205, 72], to: [745, -312, 46], fov: 46 },
    stand: [735, -240],
    source: { name: 'The Peabody Memphis', url: 'https://www.peabodymemphis.com/peabody-ducks' },
  },
  {
    id: 'sterick',
    name: 'Sterick Building',
    kind: 'downtown',
    line: 'The tallest building in Tennessee until 1957, empty since 1986, and now being rebuilt as homes and a hotel.',
    view: { from: [1085, -245, 108], to: [905, -20, 84], fov: 46 },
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
    view: { from: [165, -1168, 34], to: [224, -1148, 25], fov: 54 },
    stand: [188, -1152],
    source: { name: 'Society of Architectural Historians', url: 'https://sah-archipedia.org/buildings/TN-01-157-0057' },
  },
  {
    id: 'victorian-village',
    name: 'Victorian Village',
    kind: 'downtown',
    line: 'This was Millionaires\u2019 Row. Of the mansions still standing on Adams Avenue, only the Mallory-Neely House has kept most of its own furniture.',
    view: { from: [2078, -104, 36], to: [1990, 2, 34], fov: 44 },
    stand: [1996, -40],
    source: { name: 'Society of Architectural Historians, Archipedia', url: 'https://sah-archipedia.org/node/20269' },
  },
  {
    id: 'central-station',
    name: 'Central Station',
    kind: 'downtown',
    line: "Amtrak's City of New Orleans calls at 6:55 in the morning on its way south and at 10:45 at night on its way to Chicago.",
    view: { from: [118, -1320, 44], to: [60, -1400, 36], fov: 52 },
    stand: [92, -1372],
    source: { name: 'Amtrak timetable, December 2026', url: 'https://content.amtrak.com/content/timetable/City%20of%20New%20Orleans.pdf' },
  },
  {
    id: 'beale-street',
    name: 'Beale Street',
    kind: 'music',
    line: 'W. C. Handy put the blues on paper here. The park with his name opened in 1931, when he still had 27 years to live.',
    view: { from: [760, -612, 30], to: [590, -557, 25], fov: 56 },
    stand: [652, -578],
    source: { name: 'National Park Service', url: 'https://www.nps.gov/locations/lowermsdeltaregion/wc-handy.htm' },
  },
  {
    id: 'orpheum',
    name: 'Orpheum Theatre',
    kind: 'music',
    line: 'The Wurlitzer that played on opening night, November 19, 1928, has been restored and is back in the house.',
    view: { from: [512, -533, 31], to: [420, -520, 33], fov: 52 },
    stand: [470, -522],
    source: { name: 'Orpheum Theatre Group', url: 'https://orpheum-memphis.com/about-us/the-mighty-wurlitzer' },
  },
  {
    id: 'sun-studio',
    name: 'Sun Studio',
    kind: 'music',
    line: 'In July 1954 Elvis Presley recorded "That\'s All Right" in this small brick building on Union Avenue.',
    view: { from: [2046, -684, 38], to: [2022, -640, 33], fov: 54 },
    stand: [2010, -661],
    source: { name: 'Elvis at Sun (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Elvis_at_Sun' },
  },
  {
    id: 'stax',
    name: 'Stax Museum',
    kind: 'music',
    line: 'Rebuilt on the spot where the studio stood, down to the sloping floor of the old movie theater that became Studio A.',
    view: { from: [2568, -3282, 52], to: [2632, -3250, 42], fov: 52 },
    stand: [2612, -3274],
    source: { name: 'Stax Museum of American Soul Music (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Stax_Museum_of_American_Soul_Music' },
  },
  {
    id: 'royal',
    name: 'Royal Studios',
    kind: 'music',
    line: 'A movie house until 1955, and the floor still slopes. "Let\'s Stay Together" was recorded here in 1971, and part of "Uptown Funk" in 2014.',
    view: { from: [1472, -3804, 41], to: [1512, -3772, 36], fov: 50 },
    stand: [1489, -3778],
    modelled: true,
    source: { name: 'Historical marker at the studio', url: 'https://www.hmdb.org/m.asp?m=116353' },
  },
  {
    id: 'lauderdale-courts',
    name: 'Lauderdale Courts',
    kind: 'music',
    line: 'One of the first public housing projects in the country. The Presleys paid $35 a month here from 1949 to 1953, and Elvis could walk to Beale Street.',
    view: { from: [1262, 650, 46], to: [1176, 748, 22], fov: 46 },
    stand: [1215, 725],
    source: { name: 'Chicago Sun-Times, reprinted by Elvis Australia', url: 'https://www.elvis.com.au/presley/lauderdale-courts-2005.shtml' },
  },
  {
    id: 'overton-shell',
    name: 'Overton Park Shell',
    kind: 'music',
    line: "Elvis Presley's first paid concert was here, on July 30, 1954. He was not the headliner.",
    view: { from: [5985, 40, 32], to: [5938, 82, 31], fov: 50 },
    stand: [5972, 52],
    source: { name: 'Overton Park Shell (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Overton_Park_Shell' },
  },
  {
    id: 'graceland',
    name: 'Graceland',
    kind: 'music',
    line: 'Elvis bought the house and 13.8 acres in March 1957 for $102,500. He was 22.',
    view: { from: [3262, -11034, 44], to: [3381, -10990, 36], fov: 44 },
    modelled: true,
    source: { name: 'Graceland (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Graceland' },
  },
  {
    id: 'crosstown',
    name: 'Crosstown Concourse',
    kind: 'farther',
    line: 'Sears filled mail orders here from 1927 to 1993. After 24 empty years it reopened as homes, clinics, studios and a school.',
    view: { from: [3850, 520, 118], to: [4150, 795, 52], fov: 46 },
    stand: [4164, 700],
    source: { name: 'Crosstown Concourse (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Crosstown_Concourse' },
  },
  {
    id: 'zoo',
    name: 'Memphis Zoo',
    kind: 'farther',
    line: 'Since 1990 the way in has been an Egyptian temple front. The hieroglyphs on it name the animals inside.',
    view: { from: [6004, 480, 34], to: [5984, 556, 29], fov: 46 },
    stand: [6000, 498],
    modelled: true,
    source: { name: 'Memphis Zoo (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Memphis_Zoo' },
  },
  {
    id: 'cooper-young',
    name: 'The Cooper-Young trestle',
    kind: 'farther',
    line: 'A little street of steel stands on the railway bridge: homes and shops of the neighborhood, cut from metal by Jill Turman in 2000.',
    view: { from: [6300, -2326, 38], to: [6304, -2263, 39], fov: 50 },
    stand: [6303, -2318],
    modelled: true,
    source: { name: 'UrbanArt Commission', url: 'https://uacmem.org/projects/cooper-young-trestle' },
  },
  {
    id: 'elmwood',
    name: 'Elmwood Cemetery',
    kind: 'farther',
    line: 'Its name was drawn out of a hat in 1852. Some 2,500 people who died of yellow fever lie here in four public lots.',
    view: { from: [2766, -2214, 54], to: [2786, -2304, 41], fov: 50 },
    stand: [2783, -2244],
    modelled: true,
    source: { name: 'Elmwood Cemetery (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Elmwood_Cemetery_(Memphis,_Tennessee)' },
  },
  {
    id: 'coliseum',
    name: 'Mid-South Coliseum',
    kind: 'farther',
    line: 'The Beatles played two shows under this dome on August 19, 1966. Its doors have been shut since the end of 2006.',
    view: { from: [7110, -3070, 80], to: [7261, -2954, 48], fov: 46 },
    stand: [7196, -3004],
    modelled: true,
    source: { name: 'Mid-South Coliseum (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Mid-South_Coliseum' },
  },
  {
    id: 'liberty-stadium',
    name: 'Liberty Stadium',
    kind: 'farther',
    line: 'The Liberty Bowl began in Philadelphia in 1959, spent one year indoors in Atlantic City and has been played here since 1965.',
    view: { from: [7270, -2420, 112], to: [7520, -2650, 38], fov: 46 },
    stand: [7392, -2560],
    modelled: true,
    source: { name: 'Liberty Bowl (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Liberty_Bowl' },
  },
  {
    id: 'pink-palace',
    name: 'The Pink Palace',
    kind: 'farther',
    line: 'Clarence Saunders was still building this house of pink marble when his Piggly Wiggly fortune ran out. It has been a museum since 1930.',
    view: { from: [9092, -2226, 52], to: [9120, -2135, 40], fov: 48 },
    modelled: true,
    source: { name: 'Memphis Pink Palace Museum (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Memphis_Pink_Palace_Museum' },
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
    line: 'On a weeknight about 150 FedEx aircraft land here before two in the morning. Before seven they are gone again.',
    view: { from: [8350, -9880, 160], to: [7300, -8980, 30], fov: 46 },
    source: { name: 'adsb.lol, aircraft positions recorded in December 2026', url: 'https://github.com/adsblol/globe_history_2026' },
  },
  {
    id: 'colossus',
    name: 'Colossus 1',
    kind: 'farther',
    line: 'Electrolux began to make kitchen ranges here in 2013. In 2024 the empty factory became one of the largest computers in the world, in 122 days by NVIDIA\u2019s count.',
    view: { from: [-8150, -9900, 330], to: [-8800, -9330, 15], fov: 42 },
    dossier: true,
    source: { name: 'NVIDIA, October 28, 2024', url: 'https://nvidianews.nvidia.com/news/spectrum-x-ethernet-networking-xai-colossus' },
  },
  {
    id: 'colossus-2',
    name: 'Colossus 2',
    kind: 'farther',
    line: 'MACROHARD, a joke about Microsoft, runs along the roof of the first hall in letters 110 feet tall. The campus crosses the state line into Mississippi.',
    view: { from: [1729, -16324, 163], to: [2310, -16306, 16], fov: 40 },
    dossier: true,
    source: { name: 'Epoch AI on Colossus 2; letters measured in satellite images of July 2026', url: 'https://epoch.ai/data/ai-data-centers/directory/colossus-2' },
  },
]

export const placeById = (id: string): Place | undefined => PLACES.find((p) => p.id === id)

/** Distance in plan from a point to an outline, zero inside it. */
export function fromOutline(ring: readonly (readonly [number, number])[], e: number, n: number): number {
  let near = Infinity
  let inside = false
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [ax, ay] = ring[j]!
    const [bx, by] = ring[i]!
    if (ay > n !== by > n && e < ((bx - ax) * (n - ay)) / (by - ay) + ax) inside = !inside
    const dx = bx - ax
    const dy = by - ay
    const t = Math.min(1, Math.max(0, ((e - ax) * dx + (n - ay) * dy) / (dx * dx + dy * dy || 1)))
    near = Math.min(near, Math.hypot(ax + dx * t - e, ay + dy * t - n))
  }
  return inside ? 0 : near
}

/** Whether a spot belongs to the sites there is a file on. */
export const inDossier = (east: number, north: number): boolean => PLACES.some((p) => p.dossier && Math.hypot(p.view.to[0] - east, p.view.to[1] - north) < 2600)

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
