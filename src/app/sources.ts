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
      { name: 'NAIP aerial photography, USDA', gives: 'The colors of the ground', licence: 'Public domain', url: 'https://naip-usdaonline.hub.arcgis.com/' },
      {
        name: 'OpenStreetMap contributors and Overture Maps Foundation',
        gives: 'Streets, rails, footprints, parks and names',
        licence: 'ODbL 1.0',
        url: 'https://www.openstreetmap.org/copyright',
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
      { name: 'National Weather Service', gives: 'Crests, record lows and what floods at each level', licence: 'Public domain', url: 'https://water.noaa.gov/gauges/MEMT1' },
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
        gives: 'The color of the river and the harbor through the year, measured in modified Copernicus Sentinel data',
        licence: 'Free, full and open access',
        url: 'https://dataspace.copernicus.eu/',
      },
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
        name: 'Mallama, Hilton, Cole and others, 2018 to 2025',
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
        name: 'Epoch AI, data centers',
        gives: 'How much the computers at Colossus can draw, estimated from satellite images',
        licence: 'CC BY 4.0',
        url: 'https://epoch.ai/data/ai-data-centers/directory/colossus-1',
      },
    ],
  },
  {
    title: 'Lettering and programs',
    entries: [
      { name: 'Archivo, Omnibus-Type', gives: 'All lettering on the desk', licence: 'SIL Open Font License 1.1', url: 'https://github.com/Omnibus-Type/Archivo' },
      { name: 'three.js', gives: 'The bridge to the graphics hardware', licence: 'MIT', url: 'https://threejs.org/' },
      { name: 'earcut', gives: 'Flat roofs from outlines', licence: 'ISC', url: 'https://github.com/mapbox/earcut' },
    ],
  },
]
