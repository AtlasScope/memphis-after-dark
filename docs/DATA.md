# The files in `public/data`

Everything the scene shows is loaded from these files. There is no server behind them and no key: a static host is enough. Each one
is written by a script in [`pipeline/`](../pipeline/README.md) and read by one place in `src/`. The byte layout is documented where
it is written, at the head of the script named here, and again at the reader. [SOURCES.md](SOURCES.md) says what the data was made
from, how old it is and under which terms it may be used.

## Common ground

* **Map frame.** Metres east and north of 35.145 N, 90.06 W, transverse Mercator (`LOCAL_CRS` in `pipeline/common.py`,
  `src/geo/projection.ts`). In the scene, x is east, y is up and z is south.
* **Heights** are metres above the zero of the Memphis river gauge, 56.092 m NAVD 88. The height of the river is therefore its stage.
* **Tiles** follow one quadtree of 81.92 km, counted from the south-west corner: `level/x_y`, x to the east, y to the north.
  Level 9 tiles are 160 m wide, level 6 tiles 1.28 km.
* `.bin` files are gzip streams of little-endian numbers in columns, low bytes and high bytes apart, usually as differences to the
  entry before: that is what makes them small. They are unpacked in web workers (`src/workers/*.decode.ts`).
* `.webp` files are pictures or maps. Maps that hold numbers are lossless or say how far they are off.

## Folders

| Folder | What is in it | Written by | Read by |
| --- | --- | --- | --- |
| `terrain/` | The shape of the ground. For every tile the points of a triangulation that stays within a tolerance of the lidar surface; the browser finds the same triangles again. `base` holds levels 1 to 3, `L3_*` levels 4 to 6, `L6_*` levels 7 and 8 | `terrain.py` | `terrain.decode.ts` |
| `ortho/` | The colour of the ground: aerial photographs with shadows, cars and leaning walls taken out, as surface colour, with the amount of green in the alpha channel. 0.32 m a pixel downtown, 1.3 m in the core, 20 m at the horizon | `ortho_tiles.py` | `src/render/Ortho.ts` |
| `ground/` | `surface.webp`: what the ground is made of around downtown, one code per 2 m (lawn, leaf litter, cobblestones, riprap and so on) | `surface.py` | `src/world/ground.ts` |
| `water/` | `shore_*`: at which stage of the river each spot is reached; `flow`: speed and direction of the current; `lakes`: other waters; `currents`: a texture of eddies; `river.json`: the course and the fall; `stage.bin`: the level at 8 a.m. of every day since 1885 | `river.py`, `currents.py`, `stage.py` | `src/world/River.ts` |
| `buildings/` | `near/`: every building of a 1.28 km tile; `far/`: only large and tall ones, for the distance; `names.bin`: names and years; the layout is in `building_format.py` | `buildings.py` | `buildings.decode.ts` |
| `models/` | Everything modelled by hand: `<area>.bin`, a finer `<area>.fine.bin` for close by, `<area>.area.json` with places, lamps and switches, `<name>.neon.bin` with the tubes of the signs | `models/*/build.py`, `mesh_format.py` | `meshes.decode.ts`, `src/world/Landmarks.ts` |
| `roads/` | `near/`: kerbs, walks, paint and tracks downtown; `wide/`: streets of the whole city; `decks/`: everything raised; `network.bin`: lanes, signals, crossings and tracks as a graph; `parking.bin`, `walks.bin`, `wire.bin`; `marks.png`: arrows and letters painted on the street | `roads.py` | `src/world/Roads.ts`, `src/city/network.ts` |
| `rail/` | The ways trains take through that network | `rail_paths.py` | `src/city/railWays.ts` |
| `traffic/` | Vehicles a day on every lane, and trips fitted to those numbers | `traffic_flows.py`, `traffic.py` | `traffic.core.ts` |
| `trees/` | Every single tree out to about 8 km, groups of trees beyond that, and the pictures and branches they are drawn from | `trees.py`, `tree_atlas.py` | `trees.decode.ts` |
| `light/` | `lamps.bin`: every street lamp; `near/`, `city/`, `far.webp`: the light they throw on the ground and how much sky each spot sees; `feeders.png`: the order in which districts go dark in an outage; `festive.bin`: strings of holiday lamps; `glow.webp`: the glow of the city from space | `lights.py`, `lightmap.py`, `feeders.py`, `festive.py`, `glow.py` | `src/world/StreetLights.ts`, `src/world/Festive.ts` |
| `grid/` | Power lines, towers and substations; `days.bin`: hourly load of recorded days | `grid.py`, `grid_load.py` | `src/world/Grid.ts` |
| `colossus/` | The data centers of SpaceX: what stands on each site and since when, facts with their sources, exhaust plumes | `models/colossus/` | `src/world/colossus/` |
| `river/` | Five recorded days of boats, smoothed from AIS positions, and what each one pushes | `river_traffic.py` | `src/city/river.ts` |
| `air/` | Four recorded nights of aircraft (`-s`: thinner, for phones), what moves on the ground at the airport (simulated), and the airfield | `air_traffic.py`, `air_ground.py` | `src/world/air/` |
| `space/` | The orbits of 11,134 Starlink satellites on 24 December 2026 | `space.py` | `src/geo/` |
| `sky/` | The naked-eye stars, and the face of the moon | `sky.py` | `src/world/Heavens.ts` |

## What a visit loads

The scene starts with the coarse levels and asks for finer files as the camera gets close, most important first. Which files those are
depends on the quality setting: phones take the smaller pictures of the trees, the thinner nights of aircraft and one level less of
the aerial picture. The build publishes the folder under a name that carries a fingerprint of its contents (`vite.config.ts`), so a
browser may keep every file for good and a new version never mixes with an old one (`vercel.json`).
