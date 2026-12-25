"""Rebuilds the second row of downtown: python pipeline/models/core/build.py

Needs MAD_RAW for the pavement heights and the typefaces; everything else is in plots.json and in the code.
"""
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[1])]

from core import alleys, bluff, churches, court_square, dermon, east, front_street, hein, hotel_indigo, main_street, scimitar, site, st_peter, tennessee_club, third_street, trinity  # noqa: E402

MODULES = (bluff, churches, court_square, dermon, east, front_street, hein, hotel_indigo, main_street, scimitar, st_peter, tennessee_club, third_street, trinity)
BUILDINGS = {i: getattr(m, i) for i in site.PLOTS for m in MODULES if hasattr(m, i)}


def build(ids=None):
    ground = site.Terrain()
    plots = [site.Plot(i, ground) for i in ids or BUILDINGS]
    for p in plots:
        BUILDINGS[p.id](p)
        alleys.dress(p)
    return plots


if __name__ == "__main__":
    t = time.time()
    site.publish(build())
    print(f"{len(BUILDINGS)} buildings in {time.time() - t:.0f} s")
