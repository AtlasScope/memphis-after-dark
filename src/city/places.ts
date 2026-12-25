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
    line: 'Since October 22, 2016 you can walk to Arkansas beside the freight trains, on the longest public footbridge over the Mississippi.',
    view: { from: [-1120, -1960, 58], to: [-1720, -1640, 34], fov: 50 },
    source: { name: 'Color Kinetics, who made its lights', url: 'https://www.colorkinetics.com/global/showcase/big-river-crossing' },
  },
  {
    id: 'tom-lee-park',
    name: 'Tom Lee Park',
    kind: 'river',
    line: 'Named for a river worker who could not swim and still pulled 32 people from the water on May 8, 1925.',
    view: { from: [-214, -850, 35], to: [-420, -1045, 15], fov: 50 },
    stand: [-240, -860],
    source: { name: 'Historical marker beside his statue', url: 'https://www.hmdb.org/m.asp?m=82866' },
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
    view: { from: [245, 60, 52], to: [520, 1000, 0], fov: 50 },
    source: { name: 'Mud Island, Memphis (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Mud_Island,_Memphis' },
  },
  {
    id: 'beale-landing',
    name: 'Beale Street Landing',
    kind: 'river',
    line: 'The boat dock floats on barges and rides up and down with the river; a five-level spiral ramp takes up the difference.',
    view: { from: [-40, -440, 14], to: [85, -470, 13], fov: 50 },
    stand: [70, -470],
    source: { name: 'Modern Steel Construction, November 2015', url: 'https://www.ssr-inc.com/wp-content/uploads/BSL-from-MSC-November-2015.pdf' },
  },
  {
    id: 'harbor-town',
    name: 'Harbor Town',
    kind: 'river',
    line: 'A whole neighborhood on a sandbar the river only began to build around 1900.',
    view: { from: [560, 3150, 58], to: [470, 2500, 22], fov: 46 },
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
    line: 'The newest building on the bluff: it opened on December 6, 2026, and everybody who lives in Shelby County enters free.',
    view: { from: [285, -190, 46], to: [425, -75, 30], fov: 50 },
    source: { name: 'The museum', url: 'https://www.brooksmuseum.org/press-archive/memphis-art-museum-to-open-december-6-2026-with-free-admission-for-all-shelby-county-residents-in-perpetuity' },
  },
  {
    id: 'court-square',
    name: 'Court Square',
    kind: 'downtown',
    line: 'Set aside for a courthouse that was never built. The fountain with Hebe on top came in 1876.',
    view: { from: [744, 92, 29.8], to: [747.6, 114, 34.5], fov: 60 },
    stand: [745, 95],
    source: { name: 'Clio, a guide to historic places', url: 'https://www.theclio.com/entry/7084' },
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
    line: 'The tallest building in Tennessee until 1957, empty since 1986, and now being rebuilt with a hotel, apartments and shops.',
    view: { from: [1085, -245, 108], to: [905, -20, 84], fov: 46 },
    source: { name: 'Sterick Building (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Sterick_Building' },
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
    line: 'Home of the Grizzlies since 2004. On a sold-out night more than 16,000 people come out at once, a short walk from Beale Street.',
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
    line: 'The tower belongs to the James Lee House, a farmhouse of 1848 that kept growing. It stood empty for decades after 1959 and reopened as an inn in 2014.',
    view: { from: [2030, -66, 34], to: [2052, -36, 36], fov: 60 },
    stand: [1996, -40],
    source: { name: 'James Lee House', url: 'https://www.jamesleehouse.com/about-the-house' },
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
    view: { from: [508, -522, 31], to: [420, -520, 33], fov: 54 },
    stand: [470, -522],
    source: { name: 'Orpheum Theatre Group', url: 'https://orpheum-memphis.com/about-us/the-mighty-wurlitzer' },
  },
  {
    id: 'sun-studio',
    name: 'Sun Studio',
    kind: 'music',
    line: 'In July 1954 Elvis Presley recorded "That\'s All Right" in this small brick building on Union Avenue.',
    view: { from: [2040, -675, 35], to: [2019, -632, 32], fov: 58 },
    stand: [2010, -661],
    source: { name: 'Elvis at Sun (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Elvis_at_Sun' },
  },
  {
    id: 'stax',
    name: 'Stax Museum',
    kind: 'music',
    line: 'Rebuilt on the spot where the studio stood, down to the sloping floor of the old movie theater that became Studio A.',
    view: { from: [2577, -3278, 52], to: [2632, -3250, 42], fov: 54 },
    stand: [2612, -3274],
    source: { name: 'Stax Museum of American Soul Music (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Stax_Museum_of_American_Soul_Music' },
  },
  {
    id: 'royal',
    name: 'Royal Studios',
    kind: 'music',
    line: 'A movie house until 1955, and the floor still slopes. "Let\'s Stay Together" was recorded here in 1971, and more than forty years later a part of "Uptown Funk".',
    view: { from: [1478, -3796, 38], to: [1510, -3772, 36], fov: 54 },
    stand: [1489, -3778],
    modelled: true,
    source: { name: 'Recording Academy, sixty years of Royal Studios', url: 'https://www.grammy.com/news/behind-glass-celebrating-60-years-royal-studios-memphis' },
  },
  {
    id: 'lauderdale-courts',
    name: 'Lauderdale Courts',
    kind: 'music',
    line: 'One of the first public housing projects in the country. The Presleys paid $35 a month here from 1949 to 1953, and Elvis could walk to Beale Street.',
    view: { from: [1262, 650, 46], to: [1176, 748, 22], fov: 46 },
    stand: [1215, 725],
    source: { name: 'Chicago Sun-Times, March 5, 2005', url: 'https://chicago.suntimes.com/news/2007/7/20/18566706/elvis-slept-here' },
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
    view: { from: [3356, -11012, 35], to: [3380, -10984, 37], fov: 60 },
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
    view: { from: [5999, 500, 37], to: [5984, 556, 29], fov: 54 },
    stand: [6000, 498],
    modelled: true,
    source: { name: 'Memphis Zoo (Wikipedia)', url: 'https://en.wikipedia.org/wiki/Memphis_Zoo' },
  },
  {
    id: 'cooper-young',
    name: 'The Cooper-Young trestle',
    kind: 'farther',
    line: 'A little street of steel stands on the railway bridge: homes and shops of the neighborhood, cut from metal by Jill Turman in 2000.',
    view: { from: [6304, -2298, 37], to: [6305, -2262, 39.5], fov: 56 },
    stand: [6303, -2318],
    modelled: true,
    source: { name: 'UrbanArt Commission', url: 'https://uacmem.org/projects/cooper-young-trestle' },
  },
  {
    id: 'elmwood',
    name: 'Elmwood Cemetery',
    kind: 'farther',
    line: 'Its name was drawn out of a hat in 1852. Some 2,500 people who died of yellow fever lie here in four public lots.',
    view: { from: [2779, -2241, 46], to: [2787, -2296, 42], fov: 56 },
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
    source: { name: 'St. Jude', url: 'https://www.stjude.org/about-st-jude/why-support-st-jude.html' },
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
