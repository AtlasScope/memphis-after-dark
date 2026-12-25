# How Memphis After Dark is built

A static site: TypeScript, Three.js (WebGL 2) and data files prepared ahead of time by the scripts in
`pipeline/`. No server, no database, no API keys. Everything the city does is computed in the browser.

## Ground rules

1. **A moment is a moment.** Every moving thing is a pure function of scene time (`frame.ms`, epoch
   milliseconds). Nothing integrates state from frame to frame. Dragging the clock back to 7:42 pm shows
   the same tow, the same trucks and the same lit windows as before. Random choices come from
   `src/core/random.ts` with fixed seeds, never `Math.random()`.
   `frame.dt` (real seconds) may only drive camera easing, fades and interface motion.
2. **Say what is simulated.** Positions of vehicles, vessels, people and lights are simulation unless a
   dated observation is named. Reconstructed geometry is recorded in `docs/SOURCES.md`.
3. **Real units.** Metres, seconds, and photometric light: luminance in kcd/m2, illuminance in klx.
4. **Degrade, never break.** A system that fails to load is reported and left out.

## Coordinates

`src/geo/projection.ts` maps longitude and latitude to local metres (transverse Mercator at
35.145 N, 90.06 W). In the scene **+X is east, +Y is up, -Z is north**. Y = 0 is the zero of the Memphis
river gauge, so the water surface height in metres is the river stage in feet x 0.3048. Data files store
east and north; vertex shaders turn north into -Z.

## Frame

`Engine` (src/render/Engine.ts) draws: atmosphere tables, clouds, shadow cascades, planar river
reflection, the main HDR pass (4x MSAA, reversed depth), bloom, tone curve. `World` (src/world/World.ts)
holds the systems:

```ts
export class Trolleys implements System {
  readonly name = 'trolleys'
  async load(ctx: Context) {
    /* fetch from ctx.loader.base, build meshes, ctx.engine.scene.add(...) */
  }
  update(frame: Frame) {
    /* place everything for frame.ms */
  }
  beforePass(camera, pass, pixel) {
    /* optional: cull or pick detail for this camera */
  }
  settled() {
    return true /* false while data the current view needs is still loading */
  }
}
```

Layers: 0 main view, `LAYER_SHADOW` (use `castShadow(mesh, depthMaterial)`), `LAYER_REFLECT` for things
the river should mirror (enable it on anything near the water or tall enough to be seen in it).
Shadows come in three cascades. The widest reaches 9 km with texels 9 m across and sees only `LAYER_SHADOW_FAR`;
`castShadow(mesh, depth, false)` keeps small things out of it. A shadow twin needs a bounding sphere, or it is drawn into every map.

A system that throws is reported once and skipped; the rest of the city carries on.

### What keeps the cost down

- `orderParts` (src/workers/meshes.decode.ts) sorts the triangles of every hand-built model by the size of the part they belong to,
  while it is unpacked. `solidMesh` then draws only parts larger than a pixel of the pass at hand: picture, mirror or shadow map.
  Parts below four metres hold 60 % of all triangles and 5 % of the surface.
- The mirror pass rests while no water is in view (`Engine.nearestWater`), and small devices draw it every other frame.
- The shadow maps are drawn again when something asks for it: the near one often, the widest about once a second.
- The governor (src/app) lowers the resolution first, then distances, then offers a lighter setting.

### Sky and weather

`Sky` draws the clouds into a dome, a few tiles per frame, and fades from one finished dome to the next. `cloudmap.frag.glsl` draws a
repeating map of where clouds are and how tall each one grows; `mad_cloudshape.glsl` turns it into density, for the dome and for the
shadows on the ground alike. `cover` is the share of the sky that is covered. `Weather` (src/world/Weather.ts) holds the kinds of
weather and moves the clouds with the wind as a function of the time since noon, so that the same moment has the same sky.
`cumulus(ms)` lets fair-weather clouds grow and fade with the sun, `haziness(ms)` follows the season.

### Wet streets

Rain at night is mostly reflections. When it rains and the camera is within about 15 m of the ground, and not over the river,
`Engine.wetStreet` lends the mirror pass of the river to the street: the scene is drawn once more, mirrored about the ground some
steps ahead of the camera (`Engine.ground` tells the height there). Ground shaders opt in with `#define WET_GROUND` before their
includes; `shadeSurface` then mixes that picture into the reflections of smooth, level surfaces, stretched along the line of sight
as far as the roughness asks for (`streetMirror` in `mad_surface.glsl`), and fades it out where the ground leaves the height of the
mirror. `uStreet` holds strength, height and sharpness. Things that draw their own reflection should step back by `uStreet.x`.

### The river as a mirror

`Water` is one plane that follows the camera. Its short waves come from one tile of 64 waves (`waves.frag.glsl`) in four sizes, each
moving at the speed that waves of that length have on deep water; the two finest are carried by the current and start over every eight
seconds, at another time in every stretch of river and each time with another cut of the tile and another direction, so that moonlight
shows no grid. What it mirrors is a picture of the scene seen from below the surface (`Engine.renderMirror`). `water.frag.glsl` reads
it a few times along the line of sight, blurred far more towards the eye than sideways (`textureGrad` on an anisotropic texture): that
is what turns a lamp on the bridge into a column of light. The depth of the mirror picture keeps a boat from being mirrored in the
water behind it. During that pass `uClipY` holds the level of the water, which is also how a shader can tell that it draws the mirror.

`Wakes` (src/world/Wakes.ts) draws what boats do to the river into a map of four squares around the camera, `tWake` with
`uWakeTiles[4]` (east and north of the middle, half width, in use or not): three nested ones with turbulence, foam and the height of
the surface, and one with the light of the deck lamps. A wake is the past track of the boat, so it is right at any moment and when
time runs backwards.

### Fog and the country beyond the map

`uHaze` holds the clear air (density, scale height) and the ground fog (density, scale height); `mad_sky.glsl` sums both along the line
of sight, in closed form, for everything that goes through `applyAtmosphere`. Where the map ends, 41 km out, `farLand.ts` goes on with
its mirror image, which nobody can tell apart through that much air.

### Night sky

Stars are the Yale catalogue with their true brightness, dimmed by the glow of the city; when districts lose power the sky darkens by
the published relation and more of them come out. `Heavens` adds the planets (`src/geo/planets.ts`), the space station and the Starlink
satellites, worked out from the orbits of one date (`src/geo/fleet.ts`, `src/city/space.ts`) with their draw order between stars and
clouds (`renderOrder` 512 and 513). `showSatellites` lifts them out of the glow.

### Depth and draw order

Reversed depth, 1 m to 160 km. Opaque objects use `renderOrder` 0 to 100, terrain 290 to 300, water 400,
sky 500, stars 510, light sprites 600. Draw calls are the budget that matters most on phones: merge
geometry, use instancing, and give each system one or two materials.

## Shading

All world materials are `ShaderMaterial` with `glslVersion: GLSL3` and share uniform objects from
`src/render/globals.ts` by reference (`uniforms: { ...globals(...SURFACE, 'uBendCenter'), mine: {value} }`).
Shader chunks are plain `#include <name>`:

| chunk          | gives you                                                                                                                                                   |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `mad_vertex`   | `toClip(world)`: every vertex shader ends with this (applies the curve of the earth)                                                                        |
| `mad_common`   | hashes, noise, `blackbody(kelvin)`, `srgbToLinear`                                                                                                          |
| `mad_surface`  | `struct Surface` and `shadeSurface(s, world)`: sun, moon, shadows, sky light, reflections, street light map, air. Returns the final exposed colour          |
| `mad_lightmap` | `lightMapAt(xz)`: street light on the ground, usable in vertex shaders                                                                                      |
| `mad_facade`   | `glaze(...)`: windows with depth, rooms and lights, used by buildings and models                                                                            |
| `mad_ortho`    | `orthoAt(vec2(east, north))`: aerial colour of any place, vegetation in alpha; `winterGrass` and `underTrees` turn the June picture into the season at hand |
| `mad_sky`      | `applyAtmosphere(color, world)` for things that do not use `shadeSurface`                                                                                   |

`Surface.emissive` is physical radiance in kcd/m2; `shadeSurface` applies exposure. Do not tone map, do
not add ambient constants, do not multiply by exposure twice. `s.height` is metres above the local ground:
street lamps light the lowest dozen metres. Define `HIGH_SHADOWS` when `quality.highShadows` is set.

`powerAt(world.xz)` is 1 where the grid is up and 0 in a district without power: multiply every mains-powered light by it.

Useful uniforms: `uNight` 0 day to 1 night, `uHour` local hour 0 to 24, `uWindowLevel` power to buildings,
`uLampLevel`, `uWet`, `uSnow`, `uWind`, `uSeason` (dormant grass, bare trees, autumn colour, fresh green),
`uWaterLevel`, `uTime` (scene seconds, wraps every 8 hours).

**Lights that are seen** (lamps, headlights, navigation lights, signals) are drawn by the shared
`LightField` (`src/render/Lights.ts`) as energy-conserving sprites, so a lamp 5 km away has the right brightness and does not
flicker. **Light that falls on things** comes from the baked street light map plus emissive surfaces.

## Models

Hand-modelled things are Python programs that write mesh bundles: `pipeline/models/<area>.py` builds
`MeshBuilder`s (`pipeline/mesh_format.py`) and saves `public/data/models/<area>.bin`. In the browser
`loadBundle(ctx, 'models/<area>.bin')` returns the meshes by name; `solidMesh(data, ctx, options)` makes a
one-off object and `new SolidInstances(data, capacity, ctx, options)` a fleet (`begin()`, `add(pose)`, `end()`).
Both use one material, `solid.frag.glsl`.

- Model space: metres, +X right (east), +Y up, -Z forward (north). Vehicles and vessels face -Z.
- Shapes: `box`, `beam`, `tube`, `lathe`, `prism`, `flat`, `wall`, `block`, `merge`, and `add` for raw triangles.
- `b.text('ORPHEUM', at, right=, up=, cap=0.9, font='limelight', depth=0.08, line=None, ...)` writes signs as solid letters in open
  typefaces; `line=0.04` draws only their outline, as neon tubing does.
- `pipeline/models/arch.py` has the parts buildings share, in plan coordinates (east, north): `Frame` (a building's own axes), `walls`,
  `cut_wall` with `arch_shape` (arcades, doors, garages), `cornice`, `band`, `sweep`, `piers`, `column`, `flat_roof`, `gable`, `hip`,
  `slopes`, `spire`, `railing`, `stairs`, `equipment`, `mast`, `flag`, `awning`, `lamp_post`.
- Materials: `MATTE PAINT METAL GLASS LAMP CARPAINT RUBBER WINDOW PLANTING BRICK STONE CONCRETE CORRUGATED LATTICE MIRROR CLADDING
WOOD POOL SCREEN`. `MIRROR` is polished steel in slightly uneven sheets, `CLADDING` satin panels, `POOL` shallow still water, `SCREEN` a
  video wall (needs `light=`).
  `CARPAINT` takes the instance's paint colour. `LATTICE` draws laced steel with holes on a plain strip.
- Windows: `part = b.glazing(bay=3.2, storey=3.7, w=1.7, h=2.0, recess=0.35, mull=(0.85, 0), use=OFFICE)` registers a
  pattern, then `b.wall(a, b, y0, y1, part=part, color=..., mat=BRICK)` or `b.block(ring, y0, y1, part=part, ...)` puts
  real recessed windows into that wall, with frames, blinds, lit rooms and working hours. Up to 255 patterns per mesh.
  Never model windows as geometry; do model cornices, piers, setbacks, canopies, signs, roof equipment.
- Glowing surfaces: `mat=LAMP, light=<kcd/m2>, prog=ALWAYS | WITH_LAMPS | WITH_POWER | SHOW | HEAD | TAIL | BRAKE | TURN_LEFT |
TURN_RIGHT`. A shop sign is about 0.05 to 0.3, a neon tube 2 to 5, a floodlit wall 0.002 to 0.01. `light` may be a function
  of position, which is how floodlighting fades up a wall.
- `ao=` darkens corners and undersides. Real light comes from the scene; never paint light or shadow into colours.
- Look at a model in the city: `/?model=models/<area>.bin&at=<east>,<up>,<north>,<heading>&only=ground,river,streetlights`,
  or side by side with `&row=40`. With `tools/shoot.mjs` pass that as `--params "&model=..."`.

- Set `b.ground = <height>` before adding a part when the ground under it is not at the model's origin: street light on walls needs it.

Landmarks are published by area: `save_area('towers', meshes, places)` writes `towers.bin`, `towers.fine.bin` and `towers.area.json`, and
`src/world/Landmarks.ts` does the rest: loading, culling, names under the pointer. An area is a handful of meshes, not one per
building: every mesh costs up to five draw calls a frame (view, reflection, three shadow maps). Put the silhouette, walls, windows and
anything visible from the river into the main meshes and railings, brackets, letter edges, small roof equipment into `fine` ones, which
appear within `near` metres.

A landmark replaces the generic buildings under it: `save_replaced('towers', plans)` lists the outlines (east, north) in
`pipeline/models/replaced/towers.json`, and `pipeline/buildings.py` leaves out every building whose middle lies in one of them.

## The city model

`src/city/` holds what the city is doing, separate from how it is drawn. `ctx.city` is the shared `City`:

- `levers` (`src/city/levers.ts`): river stage, weather, wind, closed bridges, outage, tonight's event. A scene is fixed by
  the time plus the levers; both go into the address bar. Read them every frame, never copy them at load.
- `channels`: `river, rail, road, runway, power, rhythm`. The system that knows a subject registers its `Channel`
  (`src/city/types.ts`) in `load`: `ctx.city.add({ id, name, color, unit, activity(ms), readings(ms), happenings(from, to) })`.
  `activity` draws the waveform on the timeline, so it must be cheap and defined for any time.
- `gain(id)` is a channel's level in the mix, `visible(id)` whether to draw its moving things.
- The lens: `city.solo` shows one channel alone. Spread `belongs('rail')` (from `src/render/globals.ts`) into the
  uniforms of materials that are part of a channel, pass `channel: 'rail'` to `solidMesh`, `SolidInstances` or
  `LightField`; everything else fades to a quiet blue. `PathField` (`src/render/Paths.ts`) draws the channel's routes
  as lines of light, seen only through its lens.
- `Basis` labels every number and movement: `observed` (a dated record), `live`, `reconstructed`, `simulated`.
- Feedback between systems goes through functions of time and levers, for example "vehicles an hour on the I-55 bridge
  when I-40 is shut". Put such functions in `src/city/` so that drawing, numbers and sound agree.

A system may also implement `pick(ray, pixel)`, what is under the pointer, and `followables(ms)`, things the camera
can ride along with. Both use `Pick` and `Followable` from `src/world/World.ts`.

## The ground and the river

`pipeline/ground.py` merges lidar, the Corps of Engineers' river soundings and coarser elevation into three rasters that
every other step uses: `ground/r0_1m.tif` (downtown), `ground/r1_4m.tif` (city) and `ground/r2_30m.tif` (surroundings)
under `MAD_RAW`, in metres NAVD88. Subtract `GAUGE_ZERO` for scene height. Sample these, not other elevation files, so that
things stand on the ground that is drawn.

In the browser `world.get<Ground>('ground')?.terrain?.heightAt(east, north)` gives the height of the finest ground loaded so far.
It improves as tiles arrive; things that must sit exactly on the ground bring their own heights.
`world.get<River>('river')` knows the water: `levelAt(east, north)` is the height of the surface there (it falls about half a
foot a mile), `dischargeAt(stage)` and `speedAt(stage)` come from the measured rating. Behind levees the river stands only
once the stage has found a way in: `water/shore_{core,near,far}.webp`, from `pipeline/river.py`, hold the stage at which each
spot first gets wet, levees included. `arrivalAt(en)` in `mad_shore.glsl` reads them, for ground and water alike, so distant
shorelines are exact even where the terrain mesh is coarse.

Close to the camera `mad_detail.glsl` adds twelve ground materials that `src/render/Detail.ts` draws at start-up: grass, leaf
litter, sand, mud, riprap, cobblestones, paving and so on. `ground/surface.webp` (from `pipeline/surface.py`) says which goes where
downtown; elsewhere the aerial photo decides.

## Shop windows and panes

`mad_facade.glsl` draws rooms behind every window without any geometry: `glaze` for flats and offices, `shopWindow` for the ground
floors of shops, with walls, shelves, tables and lamps that shift as one walks past. The pane itself mirrors the other side of the
street (`acrossTheStreet` in `mad_surface.glsl`, switched on by `gPane`): sky above, a row of houses with its own lit windows below.

## The ground at another date

Aerial pictures show June 2025. A system may hang other pictures over them for earlier dates: `Ortho.dated` answers for a tile with
the file to use, `null` for "nothing so fine" or `undefined` for "as it is", and `Ortho.renew()` makes the change visible. The Colossus
sites use it (`src/world/colossus/pastGround.ts`), so that dragging the clock back to 2023 shows the empty lots.

## One visit

`Session` (src/app/Session.ts) is the visit: the time, the open scenario (`src/city/scenarios.ts`: spans of levers over dates), what
the visitor changed by hand, and where the camera was sent. The interface reads it and calls its methods. `src/app/share.ts` packs all
of it into the address, so a link brings somebody else to the same place, moment and levers.

`src/app/live.ts` is the only part that ever asks another server for something, and only when the visitor wants to see "right now":
the river gauge and its forecast from the National Weather Service (with the Geological Survey as a second source) and the weather
report of the airport. Every answer is checked field by field before it may move a lever, and is shown with its time and source. The
headers in `vercel.json` allow the page to talk to these three hosts and to nobody else.

`Governor` (src/app/governor.ts) watches the frame times and trades resolution for speed; `tier.ts` makes the first guess.

## Sound

Off until asked for. `src/sound` has two layers over one desk (`graph.ts`). The place: what is loudest from where the camera is, trains,
towboats, aircraft, traffic, birds, water, each with its distance, its delay and its pitch. And a band that plays the city:
`score.ts` turns one bar of one evening into notes, always the same ones, from the state of the channels; `tempo.ts` ties the bars to the
clock; the river sets the key. Every sound is synthesised, in a worker, when it is first needed. There are no recordings.

## Limits that this machine will not warn you about

- **Sixteen textures per material.** Real graphics cards stop at 16 samplers in a fragment shader; software rendering does not
  complain. `mad_surface` already takes ten, so a material that uses it has six left. `npm run samplers` checks every program.
- Phones have about 200 MB for textures and meshes together. Prefer one-channel and two-channel formats.
- No `discard` in large opaque materials unless it is needed, and no loops over textures that cannot be bounded.

## Streaming

One quadtree (`src/world/quadtree.ts`): root square 81.92 km, tile size 81920 / 2^level. Files are gzip
payloads with a neutral `.bin` extension; `ctx.pool.run(kind, buffer, options)` inflates and decodes them
in a worker (`src/workers/`). `ctx.loader.add(url, priority, handler)` queues downloads, lower first.

## Reviewing pictures

`node tools/shoot.mjs shots.json outDir --w 1280 --h 720` renders exact stills in headless Chromium:
`[{ "name": "bluff", "time": "2026-12-24T17:20:00-06:00", "view": { "p": [x,y,z], "t": [x,y,z], "fov": 42 } }]`.
Look at the pictures, compare them with photographs, and be hard on them.

## Code style

Strict TypeScript, no semicolons, single quotes, 2 spaces, small modules, comments that explain why.
No new runtime dependencies without a good reason. Shaders live in `src/render/shaders`, one file each.

## Building

`npm run build` type checks and writes a static site to `dist`. Two small plugins in `vite.config.ts` do the rest: `fingerprint-data`
publishes the data in a folder named after its content, so browsers may keep it for good, and `tidy-shaders` strips comments and
indentation from the shaders (`tools/tidyShader.ts`; `tests/tidyShader.test.ts` checks that nothing else changes).
