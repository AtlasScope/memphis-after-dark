# The data pipeline

These scripts turn public surveys, maps and records into the files in `public/data`. The app never runs them: the finished
files are part of the repository, and the scene works from them alone. You only need this folder to change the data.

```
python -m venv .venv && . .venv/bin/activate
pip install -r pipeline/requirements.txt
export MAD_RAW=/path/to/raw        # downloads and intermediate results, about 25 GB, never committed
python pipeline/<script>.py
```

`common.py` holds the map frame, the folders and the encoders that all scripts share. A script writes its result under another
name and swaps it in when it is complete, so an interrupted run leaves the published files as they were. The head of every script says
what it reads, what it writes and what each file contains. Where the raw data comes from, and under which terms, is in
[docs/SOURCES.md](../docs/SOURCES.md); what the published files contain is in [docs/DATA.md](../docs/DATA.md).

## Order

Every step needs the ones above it.

| Step | Scripts | Result |
| --- | --- | --- |
| 1. Ground | `ground.py`, then `roads.py ground`, then `ground.py r0` again | Rasters under `MAD_RAW/ground`: lidar, river bed, what was dug since |
| 2. River | `river.py`, `stage.py`, `currents.py` | `water/` |
| 3. Terrain and picture | `terrain.py`, `surface.py`, `ortho_tiles.py` | `terrain/`, `ground/`, `ortho/` |
| 4. Models by hand | `models/<area>/build.py`, `models/colossus/`, `lamp_models.py` | `models/`, and the outlines they replace in `models/replaced/` |
| 5. Buildings | `building_notes.py`, `buildings.py` | `buildings/` |
| 6. Streets and rails | `roads.py`, `rail_paths.py` | `roads/`, `rail/` |
| 7. Trees | `tree_atlas.py`, `tree_canopy.py`, `trees.py` | `trees/` |
| 8. Light | `lights.py`, `lamp_scan.py`, `lightmap.py`, `feeders.py`, `festive.py`, `glow.py` | `light/` |
| 9. Power | `grid_lidar.py`, `grid_steel.py` (with `grid_leaves.py`), `grid_towers.py` (with `grid_match.py`), `grid.py`, `grid_load.py`; what was read by eye is in `grid_eye.py` | `grid/`, tables in `src/city/` |
| 10. What moves | `river_traffic.py`, `air_traffic.py`, `traffic_flows.py`, `traffic.py`, `traffic_tables.py`, `space.py` | `river/`, `air/`, `traffic/`, `space/` |
| 11. Sky | `sky.py`, `planets.py` | `sky/`, `src/geo/` |

Most steps take minutes. The long ones keep what they have finished and carry on from there: `buildings.py` measures every roof of the
city against the lidar once, `terrain.py` keeps the meshes of tiles whose ground has not changed, `ortho_tiles.py` cuts only tiles
that are asked for with `--only` and `--box`.

## Rules

* **Local frame.** Metres east and north of 35.145 N, 90.06 W (transverse Mercator). Heights in the raw rasters are NAVD 88;
  subtract `GAUGE_ZERO` for the height in the scene.
* **Measured before invented.** Lidar, soundings and counts come first. What is estimated or drawn by hand says so in the head of
  its script.
* **No photographs in the output.** Pictures were looked at to get shapes and colours right. Only aerial photographs in the
  public domain become part of the published files.
* **Repeatable.** No random numbers without a fixed seed: the same input gives the same bytes.
