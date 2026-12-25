"""Rebuilds everything from the Orpheum to French Fort: python pipeline/models/southmain/build.py [names...]

Needs MAD_RAW for the height of the pavements and the typefaces; everything else is in the tables here and in the code.
measure.py wrote row.json from the lidar and only has to run again when a house is added to it.
"""
import importlib
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[1])]

from southmain import site  # noqa: E402

MODULES = ("row_north", "row_middle", "row_south", "orpheum", "lorraine", "station", "arcade", "southend", "onebeale")


def build(names=None):
    """All plots, or only the ones named."""
    for m in MODULES:
        importlib.import_module(f"southmain.{m}")
    ground = site.Terrain()
    plots = []
    for name in names or site.LANDMARKS:
        group, draw = site.LANDMARKS[name]
        plots.append(site.plot(name, group, ground))
        draw(plots[-1])
    return plots


if __name__ == "__main__":
    t = time.time()
    site.publish(build(sys.argv[1:]))
    print(f"{len(site.LANDMARKS)} buildings in {time.time() - t:.0f} s")
