"""Uphill side of the Bluff Walk: a low wall of squared stone, the slope behind it and the hedge at the edge of the terraces.

The walk runs three metres below the gardens of the houses. Its line comes from the plan of the ground, the place of the wall
from its pale cap in the picture of June 2025, heights from the lidar of 2017. What the hedge is made of is a guess.
"""
import json

from .bluff import CAP, LIMESTONE, offset
from .kit import *

WALL, THICK = 1.55, 0.40  # metres from the middle of the walk to the face of the wall
# Stretches with a wall: name in the plan, from and to in metres along the walk
STRETCHES = [("bluff walk middle", 3.0, 184.0), ("bluff walk middle", 196.5, 304.0), ("bluff walk south", 5.5, 212.0)]


def walk(name):
    rows = json.loads((Path(shape.__file__).parent / "plan.json").read_text())
    return shapely.LineString(next(r for r in rows if r["name"] == name)["line"])


def shrubs(f, site, line, foot, h, seed):
    """The same hedge close up: sprays of leaves on bushes of uneven height, evergreen among what has turned brown."""
    rng = np.random.default_rng(seed + 100)
    way = shapely.LineString(line)
    n = int(way.length * 46)
    s = rng.uniform(0, way.length, n)
    q = shapely.get_coordinates(shapely.line_interpolate_point(way, s))
    t = shapely.get_coordinates(shapely.line_interpolate_point(way, np.minimum(s + 0.3, way.length))) - shapely.get_coordinates(shapely.line_interpolate_point(way, np.maximum(s - 0.3, 0)))
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    bush = np.floor(s / 0.95).astype(int)
    tall, wide = rng.uniform(0.66, 1.25, bush.max() + 1)[bush], rng.uniform(0.75, 1.2, bush.max() + 1)[bush]
    swell = np.sqrt(np.clip(1 - ((s / 0.95 - bush) * 2 - 1) ** 2 * 0.75, 0, 1))
    a = np.arccos(rng.uniform(-1, 1, n))  # round the section, from one foot over the top
    out, up_ = np.cos(a), np.sin(a) ** 0.7
    e = q + np.stack([t[:, 1], -t[:, 0]], 1) * (out * 0.50 * wide * swell)[:, None]
    y = np.interp(s, np.linspace(0, way.length, len(foot)), foot) + 0.06 + up_ * h * tall * swell
    p = np.stack([e[:, 0] - site.e, y - site.y, site.n - e[:, 1]], 1)
    o = np.stack([t[:, 1] * out, up_ + 0.15, t[:, 0] * out], 1)
    kind = rng.random(bush.max() + 1)[bush]
    for k, (low, high, colors) in enumerate(((0.0, 0.62, [(52, 66, 38), (64, 76, 44), (42, 54, 34)]), (0.62, 0.84, [(92, 76, 54), (106, 88, 60), (78, 64, 48)]), (0.84, 1.0, [(84, 86, 56), (70, 74, 50)]))):
        here = (kind >= low) & (kind < high)
        if here.any():
            sprigs(f, p[here], o[here], 0.30, colors, seed * 10 + k)


def hedge(b, site, inner, outer, foot, h, seed):
    """The hedge from afar: one low bank between two lines, rounded at the shoulders."""
    rng = np.random.default_rng(seed)
    n = len(inner)
    t = np.array([0.0, 0.04, 0.24, 0.76, 0.96, 1.0])
    y = np.array([0.0, 0.70, 1.0, 1.0, 0.70, 0.0])
    grid = []
    for i in range(n):
        ends = 0.55 if i in (0, n - 1) else 1.0
        row = []
        for a, k in zip(t, y):
            p = inner[i] * (1 - a) + outer[i] * a + rng.normal(0, 0.05, 2)
            row.append(site.p(*p, foot[i] - 0.25 + (h * ends + 0.25) * k + rng.normal(0, 0.05) * k))
        grid.append(row)
    cloth(b, np.array(grid)[::-1], color=(40, 47, 30), mat=PLANTING)


def stretch(b, f, site, line, s0, s1, seed):
    s = np.linspace(s0, s1, max(2, int(round((s1 - s0) / 3.0)) + 1))
    p = shapely.get_coordinates(shapely.line_interpolate_point(line, s))
    path = ground(p)
    side = lambda d: offset(p, -d)  # uphill lies to the left of someone walking south
    # The cap follows the ground behind it, evened out, and stands between knee and chest height
    top = np.clip(np.maximum(ground(side(WALL + 0.6)), ground(side(WALL + 0.3))) - path + 0.08, 0.60, 1.35)
    k = np.array([1, 2, 3, 2, 1]) / 9
    top = path + np.convolve(np.pad(top, 2, mode="edge"), k, mode="valid")
    face, back = side(WALL), side(WALL + THICK)
    lip, rear = side(WALL - 0.05), side(WALL + THICK + 0.05)
    P = lambda a, i, y: site.p(*a[i], y)
    tone = np.array(LIMESTONE) * 0.9
    for i in range(len(p) - 1):
        j = i + 1
        uv = [(s[i], 0), (s[j], 0), (s[j], top[j] - path[j] + 0.5), (s[i], top[i] - path[i] + 0.5)]
        v = [P(face, i, path[i] - 0.5), P(face, j, path[j] - 0.5), P(face, j, top[j] - 0.10), P(face, i, top[i] - 0.10)]
        quad(b, v, uv=uv, color=tone, mat=STONE)
        for u in ([P(lip, i, top[i] - 0.10), P(lip, j, top[j] - 0.10), P(lip, j, top[j]), P(lip, i, top[i])],
                  [P(lip, i, top[i]), P(lip, j, top[j]), P(rear, j, top[j]), P(rear, i, top[i])],
                  [P(rear, j, top[j] - 0.4), P(rear, i, top[i] - 0.4), P(rear, i, top[i]), P(rear, j, top[j])]):
            quad(b, u, color=np.array(CAP) * 1.15, mat=STONE)
    for i, way in ((0, 1), (len(p) - 1, -1)):
        v = [P(back, i, path[i] - 0.5), P(face, i, path[i] - 0.5), P(face, i, top[i]), P(back, i, top[i])]
        quad(b, v if way > 0 else v[::-1], color=tone, mat=STONE)
    a, c = side(4.40), side(5.15)
    foot = np.maximum(ground(a), ground(c))
    keep = slice(1, len(p) - 1)
    hedge(b, site, a[keep], c[keep], foot[keep], 0.66, seed)
    shrubs(f, site, (a + c)[keep] / 2, foot[keep], 0.78, seed)


def build(site, near):
    """Every stretch, cut where the groups of the area meet."""
    b, f = MeshBuilder("terrace"), MeshBuilder("terrace-fine")
    for k, (name, s0, s1) in enumerate(STRETCHES):
        line = walk(name)
        s = np.linspace(s0, s1, max(2, round((s1 - s0) / 3.0) + 1))
        inside = np.flatnonzero([near(q) for q in shapely.get_coordinates(shapely.line_interpolate_point(line, s))])
        if len(inside) > 1:
            stretch(b, f, site, line, s[inside[0]], s[min(inside[-1] + 1, len(s) - 1)], 40 + k)
    return b, f
