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
    """The same hedge close up: one bush beside the other, no two alike."""
    rng = np.random.default_rng(seed + 100)
    way = shapely.LineString(line)
    s = 0.0
    while s < way.length:
        r = rng.uniform(0.55, 0.85)
        p = np.array(way.interpolate(s).coords[0]) + rng.normal(0, 0.12, 2)
        y = float(np.interp(s, np.linspace(0, way.length, len(foot)), foot))
        k = rng.uniform(0.85, 1.25)
        # Rings of a bush that bulges at a third of its height, every point pushed in or out a little
        n = 7
        ring = []
        for q, u in ((0.72, 0.0), (1.0, 0.36), (0.86, 0.72), (0.42, 0.97)):
            a = np.arange(n + 1) * 2 * np.pi / n + rng.uniform(0, 0.3)
            w = r * q * (1 + np.r_[rng.normal(0, 0.12, n), 0])
            w[-1], a[-1] = w[0], a[0] + 2 * np.pi
            ring.append([site.p(p[0] + d * np.cos(c), p[1] + d * np.sin(c), y - 0.2 + (h * k + 0.2) * u) for d, c in zip(w, a)])
        ring.append([site.p(*p, y + h * k)] * (n + 1))
        cloth(f, np.array(ring), color=np.array((58, 74, 42)) * rng.uniform(0.75, 1.2), mat=PLANTING)
        s += r * 1.45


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
    cloth(b, np.array(grid)[::-1], color=(52, 68, 40), mat=PLANTING)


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
    hedge(b, site, a[keep], c[keep], foot[keep], 0.72, seed)
    shrubs(f, site, (a + c)[keep] / 2, foot[keep], 0.95, seed)


def build(site, near):
    """Every stretch, cut where the groups of the area meet."""
    b, f = MeshBuilder("terrace"), MeshBuilder("terrace-fine")
    for k, (name, s0, s1) in enumerate(STRETCHES):
        line = walk(name)
        s = np.arange(s0, s1 + 0.01, (s1 - s0) / max(1, round((s1 - s0) / 3.0)))
        inside = np.array([near(q) for q in shapely.get_coordinates(shapely.line_interpolate_point(line, s))])
        if inside.sum() > 1:
            stretch(b, f, site, line, s[inside][0], min(s[inside][-1] + (3.0 if inside.all() is False else 0.0), s1), 40 + k)
    return b, f
