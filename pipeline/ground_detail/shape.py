"""Ground that was moved after the lidar flight of March 2017, for terrain.py and everything that stands in the parks.

    z = reshape(z, east, north)   z: NAVD88 metres, rows from the north; east, north: coordinates of its columns and rows

No survey of the rebuilt park is public yet, so the new heights are worked out: the switchback path on Cutbank Bluff climbs
evenly between the street and the Bluff Walk, whose heights are known, at grades a wheelchair can take (under 5 percent);
the bridge at the Community Batture crosses a walk that needs headroom. At Beale Street Landing the survey took the lawn
roof for ground; it is hollowed out where the hall is open, and the terrace and the two planted islands, which the survey
dropped as buildings, are put back (hall.py). Above the Cobblestone Landing the slopes that stand for walls become steps
(quay_walls.py).

pipeline/ground.py applies this to ground/r0_1m.tif and marks the file; whoever reads an unmarked file applies it himself.
"""
import functools
import json
import sys
from pathlib import Path

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import hall  # noqa: E402
import quay_walls  # noqa: E402

BOX = (-560, -1290, 200, -350)

# Heights at the ends of the climbing paths, NAVD88 metres
CLIMB = {"cutbank one": (72.3, 74.6), "cutbank two": (74.6, 77.7), "cutbank three": (77.7, 80.8), "cutbank four": (80.8, 83.35)}
# The bridge at the Community Batture: walk below it, and the banks it lands on
DIP = {"mound walk": ((-421.6, -1166.5), 70.5, 13.0)}
MOUNDS = [((-434.0, -1170.8), 73.3, 4.5, 9.0), ((-408.6, -1164.2), 73.3, 2.0, 11.0)]
@functools.cache
def plan():
    return json.loads((HERE / "plan.json").read_text())


@functools.cache
def benches():
    """Climbing paths as points a quarter metre apart: positions, heights, half widths."""
    out = []
    for s in plan():
        if s["name"] not in CLIMB:
            continue
        g = shapely.LineString(s["line"])
        t = np.linspace(0, 1, int(g.length * 4))
        p = shapely.get_coordinates(shapely.line_interpolate_point(g, t, normalized=True))
        a, b = CLIMB[s["name"]]
        out.append((p, a + (b - a) * t, s["width"] / 2 + 0.25))
    return out


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def settled(raster):
    """Whether a raster from pipeline/ground.py has all this in it already."""
    return raster.tags().get("parks") == "reshaped"


def reshape(z, east, north):
    east, north = np.asarray(east), np.asarray(north)
    out = None
    for box, change in ((BOX, heights), (quay_walls.BOX, quay_walls.cut)):
        i, j = np.flatnonzero((east > box[0]) & (east < box[2])), np.flatnonzero((north > box[1]) & (north < box[3]))
        if not len(i) or not len(j):
            continue
        out = np.array(z) if out is None else out
        here = np.ix_(j, i)
        E, N = np.meshgrid(east[i], north[j])
        out[here] = change(np.stack([E.ravel(), N.ravel()], 1), out[here].ravel()).reshape(E.shape)
    return z if out is None else out


def heights(q, z):
    """The same for loose points q (n, 2) with the surveyed heights z."""
    q, z = np.asarray(q, float), np.array(z, float)
    total, weight, gap = np.zeros(len(q)), np.zeros(len(q)), np.full(len(q), 1e9)
    for p, h, half in benches():
        d, i = cKDTree(p).query(q, distance_upper_bound=14.0)
        ok = np.isfinite(d)
        free = np.maximum(d[ok] - half, 0)
        k = 1 / (free + 0.05) ** 2
        total[ok] += k * h[i[ok]]
        weight[ok] += k
        gap[ok] = np.minimum(gap[ok], free)
    on = weight > 0
    # Between two legs the slope runs from one to the other; outside it returns to the old bluff within a few metres.
    z[on] += (total[on] / weight[on] - z[on]) * (1 - smooth(0.2, 6.5, gap[on]))
    for (e, n), top, flat, reach in MOUNDS:
        d = np.hypot(q[:, 0] - e, q[:, 1] - n)
        z += np.maximum(top - z, 0) * (1 - smooth(flat, reach, d))
    for name, ((e, n), low, reach) in DIP.items():
        s = next(s for s in plan() if s["name"] == name)
        g = shapely.LineString(s["line"])
        pts = shapely.points(q)
        aside = shapely.distance(g, pts)
        along = np.hypot(q[:, 0] - e, q[:, 1] - n)
        z += np.minimum(low - z, 0) * (1 - smooth(3.5, reach, along)) * (1 - smooth(s["width"] / 2 + 0.3, s["width"] / 2 + 2.4, aside))
    pts = shapely.points(q)
    for g in cut_plans():
        z += np.minimum(hall.FLOOR - z, 0) * (1 - smooth(0.0, 0.5, shapely.distance(g, pts)))
    # The lawn roof ends in a rim that overhangs: ground falls away a little way behind its edge and lies level in front
    for side in (0, 1):
        r = hall.rim(side)
        edge = shapely.LineString(r[:, 1:])
        d = shapely.distance(edge, pts)
        near = d < 2.6
        if not near.any():
            continue
        s = shapely.line_locate_point(edge, pts[near])
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r[:, 1:], axis=0), axis=1))]
        u = np.interp(s, t, r[:, 0])
        on = shapely.get_coordinates(shapely.line_interpolate_point(edge, s))
        inward = (q[near] - on) @ (-hall.V if side else hall.V)
        low = np.array([hall.beside(side, x) for x in u])
        ends = smooth(0, 3, s) * smooth(0, 3, edge.length - s)
        z[near] += np.minimum(low - z[near], 0) * (1 - smooth(1.0, 1.5, inward)) * (1 - smooth(1.8, 2.6, -inward)) * ends
    # Walls stand upright: the raster has to fall behind their face, not in front of it
    for g, level, foot in stages():
        core = g.buffer(-1.3 if foot else -2.6)
        z += (level - z) * (1 - smooth(0.0, 0.8, shapely.distance(core, pts)))
        if foot is None:
            continue
        line, low = foot
        d = shapely.distance(line, pts)
        near = (d < 2.8) & (shapely.distance(g.buffer(-0.9), pts) > 0)
        t = np.array([line.project(shapely.Point(p)) for p in line.coords])
        lower = np.interp(shapely.line_locate_point(line, pts[near]), t, low)
        z[near] += np.minimum(lower - z[near], 0) * (1 - smooth(1.7, 2.8, d[near]))
    return z


@functools.cache
def cut_plans():
    return [shapely.Polygon(r).buffer(0) for r in hall.cuts()]


@functools.cache
def stages():
    """Flat stages held by walls: outline, level, and the line and heights of the ground at the foot of the wall."""
    return [(shapely.Polygon(hall.terrace()).buffer(0), hall.FLOOR, (shapely.LineString(hall.WALL), hall.BANK)),
            (shapely.Polygon(hall.smoothed(hall.SOUTH_ISLAND)), hall.SOUTH_LEVEL, None), (shapely.Polygon(hall.smoothed(hall.NORTH_ISLAND)), hall.NORTH_LEVEL, None)]


def flat(q, z):
    """Paving on those stages lies level right to its edge, which a raster cannot say."""
    z = np.array(z, float)
    pts = shapely.points(np.asarray(q, float))
    for g, level, _ in stages():
        z[shapely.distance(g, pts) < 0.05] = level
    for g in cut_plans():
        z[shapely.distance(g, pts) < 0.05] = hall.FLOOR
    return z


def profile(line, z, width=2.0):
    """Heights along a path without the bumps a paver would never leave."""
    return gaussian_filter1d(z, width, mode="nearest")
