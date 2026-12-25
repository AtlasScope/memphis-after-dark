# Where the work stopped

Work stopped on 25 December 2026 before all parts were finished. The city runs and everything it needs is in the repository. This page
lists what is known to be wrong or missing, so that somebody can go on from here.

## State of the checks

- Types and lint are clean, the production build works, and 824 of 825 unit tests pass.
- The failing test is `the riverboat landing > is left and reached without touching a barge or another boat` in `tests/vessels.test.ts`. It
  is right to fail. On the replay of 4 March 2019, 5,370 seconds after noon, a corner of the Island Queen's bow passes 1.2 m into the boat
  moored beside her as she backs out. `moor()` in `pipeline/river_landing.py` steers her there. Letting her back out 20 m instead of 14 m
  before she turns did not help.
- Nothing has been tried on a physical phone or on a computer with a graphics card. All pictures and tests come from headless Chromium that
  draws in software. Frame rates are therefore unknown.
- Nobody has listened to the sound yet. It was judged from levels and spectra.

## Not reviewed

Each part was meant to be built and then taken apart by a second, critical look. These parts did not get that far:

- Not finished by their builders: buildings, the river bridges, roads, the towers and the core of downtown, the civic and north side, Beale
  Street, the Peabody district, South Main, the parks, the music landmarks, traffic, people, the port and its industry, birds and fireworks.
- Finished, with the second look cut short: interface, sound, street lights, riverfront, river traffic, airport, power, Colossus, rail.

## Known faults

### Ground, streets and rails

- Rails and girders lie 1 to 2.8 m too low at eight underpasses, most visibly over Riverside Drive. The remedy is in the scripts
  (`pipeline/rail_level.py`), but the published street tiles were made before it. Build the streets again with `pipeline/roads.py`, then run
  `pipeline/rail_paths.py`, which has to follow every rebuild of the streets, and the rail, roads and film tests.
- Trolley rails are drawn about twice too wide.
- Kerbs and paving jump by 0.3 m at two spots on Madison Avenue (E 1367 N -207, E 1323 N -172).
- Terrain banks cross the tracks at nine places outside downtown.
- The bed of the Wolf River is up to 20 m too deep upstream (E 23100 to 23400, N -3250 to -3000). `pipeline/ground.py` holds a new rule for
  it. The published ground was made before that rule.
- Streets around Colossus 2 are main roads only, because `INNER` in `pipeline/roads/wide.py` ends north of it.
- Riverside Drive has been closed on Friday to Sunday nights between Beale and Georgia since 4 September 2026. The scene does not show it.
- The flood wall, its gates and the pumping stations are missing.

### Buildings, landmarks, trees

- One roof at Main and Beale (E 430 N -465) is far too high in the building tile `near/32_31`.
- One Beale: the Caption hotel is about 5.5 m too low, the Hyatt Centric stands 5 m too far south, the Landing is 2.5 m too low.
- The stations of the Mud Island footbridge need openings where the cars and the walkway enter.
- The Southland casino hotel is missing from the skyline of the west bank.
- The Chisca shows a torn pattern on some mezzanine windows at night.
- Parked cars stand among the statues in front of the zoo.
- A tree stands on the paving beside the fountain in Court Square (E 752 N 107).
- The cobblestone landing looks bare and smooth from close by.

### Light

- Some lamps of the Hernando de Soto Bridge exist twice and hang below its deck in Arkansas, which draws a thin amber line on the water.
- Big lit intersections look like white concrete at night. The metering for street lamps in `src/world/StreetLights.ts` takes the mean of the
  light ahead and lets dark distance win.
- The searchlight of a towboat keeps following a pier after the boat has passed it.

### What moves

- Traffic: an unfinished change that leads cars over very short lanes in one curve is kept in the history of this branch (commit b227e7e).
  With it, queues grow through the evening peak, so it was taken back.
- Beale Street between Second and Fourth has too few people in the late evening.
- "Grizzlies let out" and New Year's Eve do not send people into the streets yet.
- The ice rink opens on 21 November in the drawing and on 17 December in the count of people.
- Bike Night is played every Wednesday from April to September. In 2026 it was held on six evenings only.

### Interface

- The hint "Drag or scroll to take the camera" stays after the camera was taken.
- The view of Sun Studio has a traffic signal in front of the camera. Better: from E 2036 N -667, 30.5 m up, towards E 2012 N -634.

## Cost

- The first view fetches 17 MB, and about 25 MB within the first minute. The goal was 15 MB.
- With everything drawn anew, a wide view of downtown at high quality takes 420 to 560 draw calls and 4 to 5 million triangles, most of
  it in shadow maps that normally renew over many frames.
- On board the Island Queen and at the riverboat landing the scene costs more than planned (about 470 draw calls).

## To decide

- The repository has no licence for its code. Several data folders are under the ODbL whatever is chosen (see [SOURCES.md](SOURCES.md)).
- The texts about SpaceX and Colossus need a neutral reader before they are published: see the note in [SOURCES.md](SOURCES.md).
