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
        gives: 'Soundings of the river bed, the rating of the river and the National Structure Inventory',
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
      { name: 'MarineCadastre', gives: 'Recorded vessel positions, used to pace the tows and to rebuild May 2021', licence: 'CC0 1.0', url: 'https://hub.marinecadastre.gov/' },
      {
        name: 'Yale Bright Star Catalogue, NASA HEASARC',
        gives: 'The stars, in their places and colors',
        licence: 'Public domain',
        url: 'https://heasarc.gsfc.nasa.gov/w3browse/star-catalog/bsc5p.html',
      },
      { name: 'NASA Scientific Visualization Studio', gives: 'The face of the moon', licence: 'Public domain', url: 'https://svs.gsfc.nasa.gov/4720' },
      { name: 'NASA Black Marble and NOAA-20', gives: 'The glow of the city as satellites see it', licence: 'Public domain', url: 'https://blackmarble.gsfc.nasa.gov/' },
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
