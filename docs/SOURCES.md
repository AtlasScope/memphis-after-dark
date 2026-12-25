# Sources, licences and what is real

This file says where everything in Memphis After Dark comes from, when it was recorded, under which terms it may be used, and which parts are not measurements at all. The short form for visitors is the sheet "About this city" in the app (`src/app/sources.ts`).

## Four kinds of truth

The app and this file use the same four words, and the app shows them next to the numbers and events they belong to.

| Word               | Meaning                                                                                                                                                                  |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Observation**    | Something that was recorded on the date given, replayed as it was recorded: river stages, boats, aircraft, weather.                                                      |
| **Reconstruction** | A past or present state put together from published facts, for example the lights of a building from dated photographs, or the 2021 closure of the Interstate 40 bridge. |
| **Simulation**     | Computed by this program. It is calibrated with published counts where they exist, but no single car, train, window or person in it is real.                             |
| **Live**           | Read from a public service while you watch. Only if you switch it on; the scene never needs it.                                                                          |

Street traffic, trains, people, lit windows, power flows and most lighting are **simulation**. Nothing in the scene is a camera picture of the present.

## Credits that must stay visible

- © OpenStreetMap contributors, Overture Maps Foundation. Map data under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- Contains information from [adsb.lol](https://adsb.lol), made available under the Open Database License (ODbL).
- Elevation and lidar data: U.S. Geological Survey, 3D Elevation Program.
- NAIP imagery provided by USDA Farm Service Agency.
- Contains modified Copernicus Sentinel data 2023-2026.
- USA Structures: Oak Ridge National Laboratory (ORNL) and Federal Emergency Management Agency (FEMA) Geospatial Response Office, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Land cover: © ESA WorldCover project 2020, contains modified Copernicus Sentinel data (2020) processed by the ESA WorldCover consortium, CC BY 4.0.
- Epoch AI, "Frontier Data Centers", CC BY 4.0.
- Catalyst Cooperative, PUDL, CC BY 4.0.
- Jonathan McDowell, General Catalog of Artificial Space Objects, CC BY 4.0.
- Orbital data: USSPACECOM via Space-Track.org, obtained from CelesTrak, 24 December 2026.

### Files under the ODbL

These files in `public/data` are databases derived from OpenStreetMap, Overture or adsb.lol. They are offered under the ODbL 1.0, not under the licence of the program code: `buildings/`, `roads/`, `light/`, `trees/`, `grid/`, `air/`, and the names and outlines in `ground/`. The files in `river/` hold only CC0 and public domain data. The scripts in `pipeline/` show how they were derived.

## What the scene is built from

### Ground, water and buildings

| Source                                                                                                                  | Recorded                                                                                                            | Licence                                                                                                                 | Used for                                                                                                                           |
| ----------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| [USGS 3DEP lidar](https://www.usgs.gov/3d-elevation-program), Shelby County 2017 (`USGS_LPC_TN_ShelbyCo_2017_LAS_2019`) | 2 to 4 March 2017                                                                                                   | Public domain                                                                                                           | Ground, bluff, roofs, trees, bridge decks, cables and poles in Tennessee                                                           |
| USGS 3DEP lidar, Arkansas (`AR_Eastern_5_D23`)                                                                          | December 2023 to February 2024                                                                                      | Public domain                                                                                                           | The Arkansas bank, at very low water                                                                                               |
| USGS 1 m and 1 arc-second elevation models                                                                              | various                                                                                                             | Public domain                                                                                                           | The country around the city, to the horizon                                                                                        |
| U.S. Army Corps of Engineers, Memphis District: channel surveys, river chart, buoys and lights                          | 28 surveys, newest 5 November 2026                                                                                  | Public domain                                                                                                           | The bed of the river and the harbor, the marked channel                                                                            |
| [NAIP](https://naip-usdaonline.hub.arcgis.com/) aerial photographs, USDA                                                | 10 June 2025 (Tennessee, 0.3 m), August 2025 (Mississippi, Arkansas), low water October 2023, earlier years to 2010 | Public domain                                                                                                           | Colours of the ground and of roofs. Shadows, most cars and the lean of tall buildings were taken out by comparing up to 18 flights |
| [OpenStreetMap](https://www.openstreetmap.org/copyright), extract by BBBike                                             | December 2026                                                                                                       | ODbL 1.0                                                                                                                | Streets, lanes, signals, rails, crossings, power lines, lamps, parks, names                                                        |
| [Overture Maps](https://docs.overturemaps.org/attribution/) 2026-12-16.0                                                | December 2026                                                                                                       | ODbL 1.0 (buildings, streets, land); CC BY 4.0 (Esri rows, land cover); CDLA-Permissive-2.0, Apache-2.0 or CC0 (places) | Building outlines, uses, places                                                                                                    |
| NGA 133 US Cities, Memphis, via USGS                                                                                    | 2011                                                                                                                | Released to the public, no constraints                                                                                  | Building shapes for comparison                                                                                                     |
| [USA Structures](https://gis-fema.hub.arcgis.com/pages/usa-structures), ORNL and FEMA                                   | 2024                                                                                                                | CC BY 4.0                                                                                                               | Heights and uses where the lidar has none                                                                                          |
| [National Structure Inventory](https://nsi.sec.usace.army.mil/) 2022, Corps of Engineers                                | 2022                                                                                                                | Federal work                                                                                                            | Uses and ages of buildings                                                                                                         |
| American Community Survey 2024 (table B25034) and TIGER 2024, U.S. Census Bureau                                        | 2024                                                                                                                | Public domain                                                                                                           | When the houses of a neighborhood were built                                                                                       |
| [National Register of Historic Places](https://www.nps.gov/subjects/nationalregister/), NPS                             | read December 2026                                                                                                  | Facts only: no text and no photograph taken                                                                             | Year, storeys and wall material of listed buildings                                                                                |
| [Copernicus Sentinel-2](https://dataspace.copernicus.eu/)                                                               | 2023 to 2026                                                                                                        | Free use with credit                                                                                                    | Where sandbars surface at which stage, the colour of the river through the year, colour calibration                                |

### River, sky, weather

| Source                                                                                                                                             | Recorded                                             | Licence                                                     | Used for                                                                                                               |
| -------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------- | ----------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| [USGS station 07032000](https://waterdata.usgs.gov/monitoring-location/07032000/) and Corps of Engineers records                                   | 2 January 1885 to December 2026, 8 a.m. readings     | Public domain                                               | The level of the river on any date. Zero of the gauge is 184.03 feet (56.092 m) NAVD 88, and height zero of this scene |
| [National Weather Service](https://water.noaa.gov/gauges/MEMT1)                                                                                    | read December 2026                                   | Public domain                                               | Crests, record lows, flood stages, climate                                                                             |
| [MarineCadastre AIS](https://hub.marinecadastre.gov/), NOAA, BOEM and U.S. Coast Guard                                                             | the days listed in `public/data/river/index.json`    | CC0 1.0                                                     | Boats and tows, replayed where they were at that minute                                                                |
| [adsb.lol](https://www.adsb.lol/docs/open-data/historical/) history                                                                                | the nights listed in `public/data/air/nights.json`   | ODbL 1.0                                                    | Aircraft, replayed                                                                                                     |
| Federal Aviation Administration                                                                                                                    | December 2026                                        | Public domain                                               | Runways, approach lights, obstructions and their lights                                                                |
| [OurAirports](https://ourairports.com/data/)                                                                                                       | December 2026                                        | Public domain                                               | Names of airports                                                                                                      |
| Airport weather reports via the [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/)                                                   | the replayed nights, and 2016 to 2026 for statistics | Free to use with credit                                     | Wind and sky, haze by season and hour                                                                                  |
| [Yale Bright Star Catalogue](https://heasarc.gsfc.nasa.gov/w3browse/star-catalog/bsc5p.html), NASA HEASARC                                         | 5th edition                                          | Public domain                                               | Stars                                                                                                                  |
| VSOP87 in the edition of [astronomia](https://github.com/commenthol/astronomia)                                                                    |                                                      | MIT                                                         | Planets                                                                                                                |
| [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720), NASA Scientific Visualization Studio                                                               |                                                      | Public domain                                               | The face of the moon                                                                                                   |
| NASA, [trajectory of the space station](https://spotthestation.nasa.gov/trajectory_data.cfm)                                                       | December 2026                                        | Public domain                                               | Passes of the space station                                                                                            |
| [CelesTrak](https://celestrak.org/), general perturbations data for Starlink                                                                       | 24 December 2026                                     | Redistribution allowed by the source, with the credit above | Satellites. Good for two to three days around that date; at other times the sky shows a typical pattern and says so    |
| [GCAT](https://planet4589.org/space/gcat), Jonathan McDowell                                                                                       | December 2026                                        | CC BY 4.0                                                   | How many satellites were in orbit on a date                                                                            |
| [NASA Black Marble](https://blackmarble.gsfc.nasa.gov/) and NOAA-20 night images                                                                   | 2024 to 2026                                         | Public domain                                               | Checking how much light each part of the city sends up                                                                 |
| Published brightness measurements (Mallama, Hilton, Cole and others, 2018 to 2025) and [SeeSat-L](https://www.satobs.org/seesat/May-2021/) reports |                                                      | Numbers only                                                | Brightness of planets and satellites, the string of lights of May 2021                                                 |

### Movement and energy

| Source                                                                                                                                                   | Recorded                 | Licence                                | Used for                                                                                                                            |
| -------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------ | -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Federal Highway Administration: HPMS, Traffic Monitoring Analysis System, Freight Analysis Framework                                                     | 2021 to 2025             | Public domain                          | Vehicles a day on every main road, their share of trucks, their hours, and what the closure of the Interstate 40 bridge did to them |
| Tennessee Department of Transportation count points                                                                                                      | 2025                     | "Classified for Public use, Open Data" | The same, as a check                                                                                                                |
| Federal Railroad Administration crossing inventory and National Transportation Atlas Database                                                            | December 2026            | Public domain                          | Trains a day, gates, horns, owners of the tracks                                                                                    |
| National Transit Map, U.S. Department of Transportation                                                                                                  | December 2026            | CC BY 3.0 US                           | Bus routes                                                                                                                          |
| [U.S. Energy Information Administration](https://www.eia.gov/electricity/gridmonitor/), in the edition of [PUDL](https://catalyst.coop/pudl/)            | hourly, 2019 to 2026     | Public domain; PUDL CC BY 4.0          | The shape of a day of electricity use                                                                                               |
| [NOAA Global Historical Climatology Network](https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily), Memphis | 1948 to 2026             | Public domain                          | Temperatures, which drive the demand for power                                                                                      |
| Memphis Light, Gas and Water                                                                                                                             | reports to December 2026 | Published figures, retold              | Yearly use, record days, storms and the order of repairs                                                                            |
| [Epoch AI](https://epoch.ai/data/ai-data-centers)                                                                                                        | 2026                     | CC BY 4.0                              | Estimated power of the Colossus halls, outlines of some units                                                                       |

Timetables of the Memphis Area Transit Authority and Amtrak carry no clear licence. Only times are used, as facts; the feeds are not in this repository.

### Live, only on request

When a visitor asks for the present state of the river and the weather, the browser puts these questions to federal services that
answer anyone without a key. Nothing is asked otherwise, nothing about the visitor is sent beyond what every web request carries, and
no answer is stored. What cannot be read stays as it was. The code is `src/app/live.ts`.

| Service                                                                                                 | Asked for                                        | Licence       |
| ------------------------------------------------------------------------------------------------------- | ------------------------------------------------ | ------------- |
| [National Water Prediction Service](https://water.noaa.gov/gauges/MEMT1), NOAA                          | River stage and flow at Memphis and the forecast | Public domain |
| [Water Services](https://waterdata.usgs.gov/monitoring-location/USGS-07032000/), U.S. Geological Survey | The same gauge, if the first does not answer     | Public domain |
| [National Weather Service](https://www.weather.gov/documentation/services-web-api)                      | The latest reports of Memphis airport            | Public domain |

### Program parts and lettering

Three.js (MIT), earcut (ISC), delaunator (ISC). The typeface of the interface and the typefaces from which signs were cut are under the SIL Open Font License 1.1. No typeface was traced from a sign.

## Rebuilt by hand

Landmarks are modelled for this project from public domain measurements (lidar, aerial photographs, federal drawings and registers) and from looking at photographs. No photograph, texture, drawing or model by somebody else is in this repository, and none is on a wall in the scene. Photographs were looked at for proportions, colours, signs and lights, the way a painter would; their owners are not credited here because nothing of theirs is included.

The scripts in `pipeline/models/<area>/` hold the measurements and say where they come from. Where a wall could not be seen in any source, the model shows a plain, plausible one.

Names and signs of businesses appear where they stand in the real city, to make it recognisable. Memphis After Dark is not connected with any of them.

## The texts about SpaceX and Colossus

The facts about the Colossus campuses, their power supply, their permits and the court cases about them come from public records, company filings, utilities and news reports, each with its date and one of these labels: official, court, company claim, reported, study, alleged, measured, computed. The subject changes from month to month; the texts show the state of 24 December 2026.

**Please note:** these texts were drafted by Claude, an AI model made by Anthropic. Anthropic rents computing capacity from SpaceX at Colossus 1 and Colossus 2. A person should review the wording for neutrality before it is published.

Many positions at Colossus 2 were read by eye from commercial satellite previews that Epoch AI shows on its website, and from two company photographs. Neither the images nor parts of them are in this repository, only our own measurements. We think measured facts like these may be published, but that is our reading and not legal advice.

## Looked at, but not used

- **City of Memphis map services** (footprints, curb lines, parking meters): no licence is stated. Not downloaded beyond their descriptions, not used.
- **Tennessee state aerial photographs** (TDOT): sharp and without leaves, but marked as copyrighted.
- **Traffic cameras** (TDOT SmartWay): a few stills were looked at on 24 December 2026 to see how the bridges and street lamps really look at night. Not stored in the repository.
- **USGS orthophotos of 2012**: public domain, but no longer offered without an account.
- **National Address Database**: listed as CC0, with a conflicting note on access. Used to check outlines, not published.
- **Google, Bing, Apple and Esri imagery and 3D tiles**: not used.
- **Light Pollution Atlas**: single values quoted, the map is not included.
