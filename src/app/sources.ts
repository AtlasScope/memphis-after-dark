/**
 * What the city is made of: the data behind the picture, the lettering and the programs that draw it, with licences.
 * Shown in the "About this city" sheet. Add an entry when you add material.
 */
export interface DataSource {
  name: string
  /** What it gives this city. */
  gives: string
  licence: string
  url: string
}

export interface SourceGroup {
  title: string
  entries: readonly DataSource[]
}

export const SOURCES: readonly SourceGroup[] = [
  {
    title: 'Ground, water and buildings',
    entries: [
      {
        name: 'USGS 3D Elevation Program',
        gives: 'Airborne laser surveys: the ground, the bluff and the heights of buildings',
        licence: 'Public domain',
        url: 'https://www.usgs.gov/3d-elevation-program',
      },
      {
        name: 'U.S. Army Corps of Engineers',
        gives: 'Soundings of the river bed, the chart with its buoys and lights, the rating of the river and the National Structure Inventory',
        licence: 'Public domain',
        url: 'https://www.mvm.usace.army.mil/',
      },
      { name: 'NAIP, USDA Farm Service Agency', gives: 'Aerial photographs: the colors of the ground', licence: 'Public domain', url: 'https://naip-usdaonline.hub.arcgis.com/' },
      {
        name: '© OpenStreetMap contributors, Overture Maps Foundation',
        gives: 'Streets, rails, footprints, parks and names',
        licence: 'ODbL 1.0',
        url: 'https://www.openstreetmap.org/copyright',
      },
      {
        name: 'USA Structures, Oak Ridge National Laboratory (ORNL) and FEMA Geospatial Response Office',
        gives: 'Heights and uses of buildings where the laser survey has none',
        licence: 'CC BY 4.0',
        url: 'https://gis-fema.hub.arcgis.com/pages/usa-structures',
      },
      { name: 'U.S. Census Bureau', gives: 'When the houses of each neighborhood were built', licence: 'Public domain', url: 'https://data.census.gov/' },
      {
        name: 'National Register of Historic Places, National Park Service',
        gives: 'Years, floors and walls of listed buildings',
        licence: 'Facts only',
        url: 'https://www.nps.gov/subjects/nationalregister/',
      },
      {
        name: '© ESA WorldCover project 2020',
        gives: 'Where forest, field and marsh begin. Contains modified Copernicus Sentinel data (2020) processed by the ESA WorldCover consortium',
        licence: 'CC BY 4.0',
        url: 'https://esa-worldcover.org/',
      },
    ],
  },
  {
    title: 'River, sky and night',
    entries: [
      {
        name: 'USGS station 07032000 and the Corps of Engineers',
        gives: 'The river stage at eight in the morning on most days since January 2, 1885',
        licence: 'Public domain',
        url: 'https://waterdata.usgs.gov/monitoring-location/07032000/',
      },
      {
        name: 'National Weather Service',
        gives: 'Crests, record lows and what floods at each level. For Right now also the river, its forecast and the weather at the airport',
        licence: 'Public domain',
        url: 'https://water.noaa.gov/gauges/MEMT1',
      },
      {
        name: 'MarineCadastre, NOAA, BOEM and U.S. Coast Guard',
        gives: 'Recorded positions of boats on a few chosen days, May 2021 among them',
        licence: 'CC0 1.0',
        url: 'https://hub.marinecadastre.gov/',
      },
      {
        name: 'adsb.lol',
        gives: 'Recorded nights of aircraft over Memphis. Contains information from adsb.lol, made available under the Open Database License',
        licence: 'ODbL 1.0',
        url: 'https://www.adsb.lol/docs/open-data/historical/',
      },
      {
        name: 'Copernicus Sentinel-2',
        gives: 'The color of the river and the harbor through the year. Contains modified Copernicus Sentinel data 2023 to 2026',
        licence: 'Free, full and open access',
        url: 'https://dataspace.copernicus.eu/',
      },
      { name: 'Federal Aviation Administration', gives: 'Runways, approach lights and the lights on tall towers', licence: 'Public domain', url: 'https://www.faa.gov/' },
      { name: 'OurAirports', gives: 'Names of airports', licence: 'Public domain', url: 'https://ourairports.com/data/' },
      {
        name: 'Airport weather reports, Iowa Environmental Mesonet',
        gives: 'Wind and sky on the recorded nights, which decide from where the freighters land',
        licence: 'Public domain',
        url: 'https://mesonet.agron.iastate.edu/request/download.phtml',
      },
      {
        name: 'Yale Bright Star Catalogue, NASA HEASARC',
        gives: 'The stars, in their places and colors',
        licence: 'Public domain',
        url: 'https://heasarc.gsfc.nasa.gov/w3browse/star-catalog/bsc5p.html',
      },
      {
        name: 'VSOP87, Bretagnon and Francou',
        gives: 'Where the planets stand, in the edition of the astronomia project',
        licence: 'MIT',
        url: 'https://github.com/commenthol/astronomia',
      },
      { name: 'NASA Scientific Visualization Studio', gives: 'The face of the moon', licence: 'Public domain', url: 'https://svs.gsfc.nasa.gov/4720' },
      {
        name: 'NASA, trajectory of the space station',
        gives: 'When the International Space Station crosses the sky over Memphis',
        licence: 'Public domain',
        url: 'https://spotthestation.nasa.gov/trajectory_data.cfm',
      },
      {
        name: 'USSPACECOM via Space-Track.org, obtained from CelesTrak',
        gives: 'The orbits of the Starlink satellites',
        licence: 'Published orbital data',
        url: 'https://celestrak.org/',
      },
      {
        name: 'General Catalog of Artificial Space Objects, Jonathan McDowell',
        gives: 'How many satellites were up on any date',
        licence: 'CC BY 4.0',
        url: 'https://planet4589.org/space/gcat',
      },
      {
        name: 'Mallama, Hilton, Cole and others, 2018 to 2026',
        gives: 'How bright planets and satellites are, from published measurements',
        licence: 'Scientific papers, only the numbers used',
        url: 'https://arxiv.org/abs/2507.00107',
      },
      {
        name: 'SeeSat-L, the mailing list of satellite observers',
        gives: 'Sightings from which the string of lights of May 2021 is rebuilt',
        licence: 'Public posts, only times and places used',
        url: 'https://www.satobs.org/seesat/May-2021/',
      },
      { name: 'NASA Black Marble and NOAA-20', gives: 'The glow of the city as satellites see it', licence: 'Public domain', url: 'https://blackmarble.gsfc.nasa.gov/' },
      {
        name: 'Memphis Light, Gas and Water and the Tennessee Department of Transportation',
        gives: 'When the street lamps changed from sodium to LED, and which interstates still glow amber',
        licence: 'Public reports and road cameras, only facts used',
        url: 'https://www.mlgw.com/news/news_10132023a',
      },
      {
        name: 'eBird Observation Dataset, Cornell Lab of Ornithology, on GBIF.org',
        gives: 'Which birds are about in each month, and how large their flocks get',
        licence: 'CC BY 4.0',
        url: 'https://doi.org/10.15468/aomfnb',
      },
      {
        name: 'iNaturalist contributors, on GBIF.org',
        gives: 'In which months dragonflies and monarch butterflies are seen',
        licence: 'CC BY-NC 4.0, only the number of finds used',
        url: 'https://doi.org/10.15468/ab3s5x',
      },
    ],
  },
  {
    title: 'Streets and rails',
    entries: [
      {
        name: 'Federal Highway Administration and Tennessee Department of Transportation',
        gives: 'How many vehicles use each main road in a day, how many of them are trucks, and at what hours they drive',
        licence: 'Public domain',
        url: 'https://www.fhwa.dot.gov/policyinformation/hpms.cfm',
      },
      {
        name: 'Federal Railroad Administration',
        gives: 'Trains a day on every line, the crossings and where horns must sound',
        licence: 'Public domain',
        url: 'https://data.transportation.gov/Railroads/Crossing-Inventory-Data-Form-71-Current/m2f8-22s6',
      },
      {
        name: 'National Transit Map, U.S. Department of Transportation',
        gives: 'The bus routes',
        licence: 'CC BY 3.0 US',
        url: 'https://www.bts.gov/national-transit-map',
      },
    ],
  },
  {
    title: 'Electricity',
    entries: [
      {
        name: 'U.S. Energy Information Administration',
        gives: 'The shape of a day of electricity use, from hourly grid records',
        licence: 'Public domain',
        url: 'https://www.eia.gov/electricity/gridmonitor/',
      },
      {
        name: 'Catalyst Cooperative, PUDL',
        gives: 'The edition of those records that was used',
        licence: 'CC BY 4.0',
        url: 'https://catalyst.coop/pudl/',
      },
      {
        name: 'NOAA Global Historical Climatology Network',
        gives: 'The high and low of every day since 1948, which decide how hard fans and furnaces work',
        licence: 'Public domain',
        url: 'https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily',
      },
      { name: 'Memphis Light, Gas and Water', gives: 'What the city uses in a year and on its busiest day', licence: 'Published figures', url: 'https://www.mlgw.com/' },
      {
        name: 'Epoch AI, Frontier Data Centers',
        gives: 'How much the computers at Colossus can draw, estimated from satellite images',
        licence: 'CC BY 4.0',
        url: 'https://epoch.ai/data/ai-data-centers/directory/colossus-1',
      },
    ],
  },
  {
    title: 'What is on',
    entries: [
      { name: 'The Peabody Memphis', gives: 'When the ducks go up and come down', licence: 'Published times', url: 'https://peabodymemphis.com/peabody-ducks' },
      {
        name: 'Amtrak',
        gives: 'The hours of the City of New Orleans',
        licence: 'Published timetable',
        url: 'https://content.amtrak.com/content/timetable/City%20of%20New%20Orleans.pdf',
      },
      { name: 'NBA', gives: 'Home games of the Memphis Grizzlies in the season of 2026 to 2027', licence: 'Published schedule', url: 'https://www.nba.com/grizzlies/schedule' },
      {
        name: 'Memphis Redbirds',
        gives: 'Fireworks over the ballpark in December',
        licence: 'Published times',
        url: 'https://www.milb.com/memphis/events/deck-the-diamond/calendar',
      },
      {
        name: 'Downtown Memphis',
        gives: 'The last night of the year on Beale Street',
        licence: 'Published times',
        url: 'https://downtownmemphis.com/events/new-years-eve-on-beale-street',
      },
      {
        name: 'LSU Athletics',
        gives: 'The hour of the Liberty Bowl',
        licence: 'Published times',
        url: 'https://lsusports.net/news/2026/12/06/lsu-to-face-iowa-state-in-2027-liberty-bowl',
      },
    ],
  },
  {
    title: 'Lettering and programs',
    entries: [
      { name: 'Archivo, Omnibus-Type', gives: 'All lettering on the desk', licence: 'SIL Open Font License 1.1', url: 'https://github.com/Omnibus-Type/Archivo' },
      { name: 'three.js', gives: 'The bridge to the graphics hardware', licence: 'MIT', url: 'https://threejs.org/' },
      { name: 'earcut', gives: 'Flat roofs from outlines', licence: 'ISC', url: 'https://github.com/mapbox/earcut' },
      { name: 'delaunator', gives: 'The triangles of the ground', licence: 'ISC', url: 'https://github.com/mapbox/delaunator' },
    ],
  },
]
