"""Rebuilds everything from the Orpheum to French Fort: python pipeline/models/southmain/build.py

With names of buildings behind it, it only draws those and counts their triangles; nothing is published then.

Needs MAD_RAW for the height of the pavements and the typefaces; everything else is in the tables here and in the code.
measure.py wrote row.json from the lidar and roofs.py wrote roofs.json from the aerial picture; both only have to run again when
a house is added or gets another shape.
"""
import importlib
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[1])]

from southmain import site  # noqa: E402
from southmain.backs import backs  # noqa: E402
from southmain.roofs import weathered  # noqa: E402
from southmain.row import close  # noqa: E402

MODULES = ("row_north", "row_middle", "row_south", "orpheum", "lorraine", "legacy", "station", "yard", "arcade", "southend", "onebeale", "garage", "chisca", "distillery", "front_street", "brewery", "bluffs", "frenchfort")


def raised(name, ground):
    """One building: its recipe, then wall where recipe and survey leave a gap, then backs for what is seen from behind."""
    group, draw = site.LANDMARKS[name]
    p = site.plot(name, group, ground)
    draw(p)
    close(p)
    backs(p)
    return p


def build(names=None, weather=True):
    """All plots, or only the ones named. weather: roofs in the colours of the aerial picture, see roofs.py."""
    for m in MODULES:
        importlib.import_module(f"southmain.{m}")
    ground = site.Terrain()
    plots = [raised(name, ground) for name in names or site.LANDMARKS]
    if weather:
        for p in plots:
            weathered(p)
    return plots


if __name__ == "__main__":
    t = time.time()
    plots = build(sys.argv[1:])
    if sys.argv[1:]:
        site.gather(plots)
    else:
        site.publish(plots)
    print(f"{len(plots)} buildings in {time.time() - t:.0f} s")
