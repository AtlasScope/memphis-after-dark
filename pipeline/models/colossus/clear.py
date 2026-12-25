"""Takes the trees off the yards of the Colossus sites in the published tree files, and sets those around on the new ground.

The trees come from a laser survey of 2017 and pictures of 2025; the woods on these outlines fell later. Their feet follow a
4 m grid, while the ground of these sites is drawn at 1 m, with the cuts and fills of the building work. Run after every
publication of pipeline/tree_plan.py (a second run changes nothing), from pipeline/models:

    python -m colossus.clear [count]
"""
import json
import sys
import zlib

import numpy as np
import shapely

from . import heights, machines, picks, plan
from common import OUT, RAW, ROOT_MIN, tile_size

MAGIC, UNDER, PLANES, STEP = 0x54524545, 20, 9, 0.05
TREES = OUT / "trees"


def read(path):
    """Directory of tiles, planes of bytes, and the three running values (east, north, foot) of every tree."""
    data = zlib.decompress(path.read_bytes(), 31)
    magic, tiles, trees, _ = np.frombuffer(data, np.int32, 4)
    assert magic == MAGIC, path
    dirs = np.frombuffer(data, np.int32, tiles * 4, 16).reshape(-1, 4)
    b = np.frombuffer(data, np.uint8, trees * PLANES, 16 + tiles * 16).reshape(PLANES, trees)
    first = np.r_[0, np.cumsum(dirs[:, 3])]
    of = np.repeat(np.arange(tiles), dirs[:, 3])
    values = []
    for k in range(0, 6, 2):
        v = b[k].astype(np.int64) | b[k + 1].astype(np.int64) << 8
        s = np.r_[0, np.cumsum((v >> 1) ^ -(v & 1))]
        values.append(s[1:] - s[first[of]])
    return dirs, of, b, values


def write(path, dirs, of, b, values, keep):
    of, b = of[keep], b[:, keep]
    count = np.bincount(of, minlength=len(dirs))
    first = np.r_[True, of[1:] != of[:-1]]
    planes = []
    for v in values:
        v = v[keep]
        d = np.where(first, v, v - np.r_[0, v[:-1]])
        z = ((d << 1) ^ (d >> 63)).astype(np.uint16)
        planes += [(z & 255).astype(np.uint8), (z >> 8).astype(np.uint8)]
    rows = np.column_stack([dirs[:, :3], count])[count > 0].astype(np.int32)
    pack = zlib.compressobj(9, zlib.DEFLATED, 31, 8, zlib.Z_FILTERED)
    head = np.array([MAGIC, len(rows), len(of), 0], np.int32)
    path.write_bytes(pack.compress(head.tobytes() + rows.tobytes() + np.stack(planes + [*b[6:]]).tobytes()) + pack.flush())
    return len(of) + int(((b[8] & 31) >= UNDER).sum())


def places(dirs, of, values):
    side = np.array([tile_size(int(level)) for level in dirs[:, 0]])
    return ROOT_MIN + dirs[of, 1] * side[of] + values[0] / 8, ROOT_MIN + dirs[of, 2] * side[of] + values[1] / 8


def yards():
    """The outlines of ground.py, what stands outside them, and a little room round every machine and vehicle."""
    o = plan.objects()
    rings = json.loads((RAW / "colossus" / "clear.json").read_text())["rings"]
    rings += [r for k in o if k in ("c2_substation", "c2_rail", "gw_fence") or k.startswith("pp_wall") for r in picks.outlines(o[k])]
    at = np.concatenate([np.asarray(g["at"], float)[:, [0, 2]] for g in machines.machines() + machines.vehicles() + machines.poles()])
    return shapely.union_all([*(shapely.make_valid(shapely.Polygon(r)).buffer(1.0) for r in rings), *shapely.buffer(shapely.points(at), 4.0)])


def feet(e, n, now):
    """The feet of the trees in steps of 5 cm: from the ground of the sites where that is known."""
    out = now.copy()
    for w, s, east, north in (win for win, _ in heights.WINDOWS.values()):
        k = np.flatnonzero((e > w + 1) & (e < east - 1) & (n > s + 1) & (n < north - 1))
        if len(k):
            z = heights.ground_at(e[k], n[k])
            ok = np.isfinite(z) & (z > 0)
            out[k[ok]] = np.round(plan.y(z[ok]) / STEP).astype(np.int64)
    return out


def main(dry=False):
    yard = yards()
    shapely.prepare(yard)
    index = json.loads((TREES / "index.json").read_text())
    at = 0
    for f in index["files"]:
        path = TREES / f["name"]
        dirs, of, b, values = read(path)
        e, n = places(dirs, of, values)
        keep = ~shapely.contains_xy(yard, e, n)
        foot = feet(e, n, values[2])
        moved = np.abs(foot - values[2]) > 1
        f["at"] = at
        if not dry and (not keep.all() or moved.any()):
            f["count"] = write(path, dirs, of, b, [*values[:2], foot], keep)
        at += f["count"]
        print(f["name"], len(keep), "trees,", int((~keep).sum()), "on the yards,", int(moved.sum()), "on other ground")
    index["count"] = at
    if not dry:
        (TREES / "index.json").write_text(json.dumps(index, separators=(",", ":")))


if __name__ == "__main__":
    main("count" in sys.argv)
