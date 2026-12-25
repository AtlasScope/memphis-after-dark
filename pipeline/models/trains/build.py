"""Rebuilds the rolling stock: python pipeline/models/trains/build.py

Writes public/data/models/trains.bin (engines, cars, trucks, crossing gear), trolleys.bin (loaded only when a trolley can
be seen) and trains.letters.webp / trains.graffiti.webp beside them. Read by src/world/trains/Stock.ts.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]

import coaches  # noqa: E402
import engines  # noqa: E402
import freight  # noqa: E402
import letters  # noqa: E402
import melbourne  # noqa: E402
import schemes  # noqa: E402
import signals  # noqa: E402
import trolleys  # noqa: E402
from common import OUT  # noqa: E402
from kit import Stock  # noqa: E402
from paint import LIVERIES, PATTERN  # noqa: E402

sys.path.insert(1, str(HERE.parent / "vessels"))
from fleet_format import save_fleet  # noqa: E402

# How far points may move in the coarser levels, metres.
COARSE = (1 / 400, 0.01, 0.02)


def tidy(value):
    if isinstance(value, (tuple, list)):
        return [tidy(v) for v in value]
    return value if isinstance(value, str) else round(float(value), 3)


def rows():
    """The paint table; the first column holds the number of the pattern instead of a colour."""
    return [[[PATTERN.get(name, 0), 0, 0], *[list(row[k]) for k in range(1, 16)]] for name, row in LIVERIES.items()]


def pack(path, models, trucks, cells, extra=()):
    meshes, about = [], {}
    for name, make in models.items():
        info = None
        for lod in (0, 1, 2):
            m = make(name, lod)
            if lod == 0:
                info = m
            meshes.append((f"{name}@{lod}", m, COARSE[lod]))
        about[name] = dict(levels=[0, 1, 2], lamps=[[l[0], *tidy(l[1:])] for l in info.lamps], marks={k: v if isinstance(v, str) else tidy(v) for k, v in info.marks.items()})
        print(f"{name:14s}", *(m.triangles for n, m, _ in meshes[-3:]))
    for name, make in {**trucks, **dict(extra)}.items():
        m = make()
        meshes.append((f"{name}@0", m, COARSE[0]))
        about[name] = dict(levels=[0, -1, -1], lamps=[], marks={})
        print(f"{name:14s}", m.triangles)
    names, lists = schemes.tables(cells)
    save_fleet(path, meshes, dict(models=about, paint=rows(), rows=list(LIVERIES), draw={}, names=schemes.NAMES, places=[[round(v, 6) for v in n] for n in names], schemes=lists, cards=[[round(v, 6) for v in cells[c]["at"]] + [round(cells[c]["size"][0] / cells[c]["size"][1], 3)] for c in letters.CARDS], signs=[[round(v, 6) for v in cells[c]["at"]] for c in ("RAILROAD", "CROSSING", "digits.sans")]))


def main():
    only = sys.argv[1:]
    image, cells = letters.atlas()
    out = OUT / "models"
    if not only or "letters" in only:
        image.save(out / "trains.letters.webp", lossless=True, quality=100, method=6)
        letters.graffiti().save(out / "trains.graffiti.webp", quality=82, alpha_quality=80, method=6)
        for n in ("letters", "graffiti"):
            print(n, (out / f"trains.{n}.webp").stat().st_size // 1000, "KB")
    if not only or "trains" in only:
        pack(out / "trains.bin", {**engines.ENGINES, **freight.CARS, **coaches.COACHES, **signals.SIGNALS}, {**engines.TRUCKS, **freight.TRUCKS, **coaches.TRUCKS}, cells)
    if not only or "trolleys" in only:
        cars = {"w2": melbourne.tram, **trolleys.TROLLEYS}
        pack(out / "trolleys.bin", cars, {**trolleys.TRUCKS, "truck_w": melbourne.truck}, cells, {f"{n}.glass": lambda n=n, make=make: trolleys.glass(n, make(n, 0)) for n, make in cars.items()})


if __name__ == "__main__":
    main()
