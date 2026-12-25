"""The research file with every object of the sites, and small helpers to read it.

sites.json holds measured outlines and instance lists (east, north, heading) in the local frame, heights in NAVD88.
"""
import functools
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
for p in (HERE.parent.parent, HERE.parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from common import GAUGE_ZERO, RAW  # noqa: E402

FILE = RAW / "colossus" / "sites.json"


@functools.lru_cache(maxsize=1)
def sites():
    return json.loads(FILE.read_text())


@functools.lru_cache(maxsize=1)
def objects():
    """Every object by its id, with the id of its site added."""
    out = {}
    for s in sites()["sites"]:
        for o in s["objects"]:
            out[o["id"]] = o | {"site": s["id"]}
    return out


def ring(name):
    """Outline of an object as an array of (east, north)."""
    o = objects()[name]
    return np.asarray(o.get("polygon") or o["polygons"][0], float)


def rings(name):
    o = objects()[name]
    return [np.asarray(r, float) for r in (o.get("polygons") or [o["polygon"]])]


def instances(name):
    return np.asarray(objects()[name].get("instances", []), float)


def y(navd88):
    """Scene height of a NAVD88 elevation."""
    return navd88 - GAUGE_ZERO


def materials():
    """Names of the research file's materials."""
    return list(sites()["materials"])


def colour(name):
    """sRGB 0..255 of one of the research file's materials."""
    return tuple(sites()["materials"][name]["srgb"])


def offset(path, d):
    """A polyline moved sideways by d metres, positive to the left of its direction."""
    p = np.asarray(path, float)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    return p + np.stack([-t[:, 1], t[:, 0]], 1) * d


def length(path):
    """Length of a polyline in metres."""
    return float(np.linalg.norm(np.diff(np.asarray(path, float), axis=0), axis=1).sum())


def densify(path, step):
    """More points along a path, its corners kept."""
    p = np.asarray(path, float)
    out = [p[0]]
    for a, c in zip(p, p[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(c - a) / step)))
        out += [a + (c - a) * k / n for k in range(1, n + 1)]
    return np.array(out)


def along(path, step, start=0.0, end=0.0):
    """Points every `step` metres along a polyline, with the direction there as (east, north)."""
    p = np.asarray(path, float)
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    total = s[-1] - start - end
    n = max(1, int(round(total / step)))
    at = start + np.arange(n + 1) * total / n
    pts = np.stack([np.interp(at, s, p[:, k]) for k in (0, 1)], 1)
    k = np.clip(np.searchsorted(s, at, side="right") - 1, 0, len(seg) - 1)
    d = np.diff(p, axis=0)[k] / np.maximum(seg[k], 1e-9)[:, None]
    return pts, d


def plant_part(e, n):
    """Phase of that part of the power plant's grounds in which (east, north) lies. They were cleared piece by piece, as the
    satellite images from September 2025 to October 2026 show: the pads of the old station first, the south-west corner last."""
    if n < -18250:
        return "pp_corner" if e < 1745 else "pp_south"
    if e > 2024:
        return "pp_south" if n < -18190 else "pp_east"
    return "pp_west" if e < 1690 or (e < 1800 and n > -17952) else "pp_temp"
