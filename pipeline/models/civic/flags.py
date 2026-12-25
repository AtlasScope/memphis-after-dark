"""Flags as cloth cut from flat shapes, so that stripes, stars and crosses keep clean edges when someone walks up to them.

A design is a list of (colour, shape) on a cloth that is `long` wide and 1 high, the pole at the left, the foot at 0. Later
pieces lie on top of earlier ones.
"""
import numpy as np
import shapely
from shapely.affinity import scale, translate
from shapely.geometry import LineString, box

from kit import cut

RED, WHITE, BLUE, GOLD = (178, 32, 46), (236, 236, 232), (38, 44, 92), (240, 184, 40)


def star(x, y, r, points=5):
    a = np.pi / 2 + np.arange(2 * points) * np.pi / points
    q = np.where(np.arange(2 * points) % 2, 0.40, 1.0) * r
    return shapely.Polygon(np.stack([x + q * np.cos(a), y + q * np.sin(a)], 1))


def united_states(fine=True):
    """Stripes, field and stars in the lawful proportions. fine=False: stars as mere dots, for small flags."""
    n, top, wide = 1 / 13, 6 / 13, 0.76
    stars = [star(wide * (i + 1) / 12, top + (1 - top) * (j + 1) / 10, 0.0308 if fine else 0.027, 5 if fine else 2) for j in range(9) for i in range(11) if (i + j) % 2 == 0]
    return 1.9, [(RED, box(0, 0, 1.9, 1)), (WHITE, shapely.MultiPolygon([box(0, n * k, 1.9, n * (k + 1)) for k in range(1, 12, 2)])), (BLUE, box(0, top, wide, 1)), (WHITE, shapely.MultiPolygon(stars))]


def tennessee():
    """Three stars for the three parts of the state, in a ring."""
    c = (0.80, 0.5)
    stars = [star(c[0] + 0.155 * np.cos(a), c[1] + 0.155 * np.sin(a), 0.135) for a in np.radians((112, 232, 352))]
    return 5 / 3, [(RED, box(0, 0, 5 / 3, 1)), (WHITE, shapely.Point(c).buffer(0.335, 8).union(box(1.545, 0, 1.575, 1))), (BLUE, shapely.Point(c).buffer(0.300, 8).union(box(1.575, 0, 5 / 3, 1))), (WHITE, shapely.MultiPolygon(stars))]


def france():
    return 1.5, [(BLUE, box(0, 0, 0.5, 1)), (WHITE, box(0.5, 0, 1.0, 1)), (RED, box(1.0, 0, 1.5, 1))]


def spain():
    shield = box(0.40, 0.36, 0.62, 0.62).union(shapely.Point(0.51, 0.36).buffer(0.11, 4))
    crown = shapely.Polygon([(0.40, 0.64), (0.62, 0.64), (0.65, 0.74), (0.51, 0.70), (0.37, 0.74)])
    return 1.5, [(RED, box(0, 0, 1.5, 1)), (GOLD, box(0, 0.25, 1.5, 0.75)), (RED, shield.union(crown)), (GOLD, box(0.45, 0.42, 0.57, 0.56))]


def britain():
    full = box(0, 0, 2, 1)
    lines = [LineString([(-0.2, -0.1), (2.2, 1.1)]), LineString([(-0.2, 1.1), (2.2, -0.1)])]
    ways = [LineString([(0, 0.5), (2, 0.5)]), LineString([(1, 0), (1, 1)])]
    fat = lambda q, w: shapely.union_all([k.buffer(w, cap_style="square") for k in q]).intersection(full)
    return 2.0, [(BLUE, full), (WHITE, fat(lines, 0.095)), (RED, fat(lines, 0.034)), (WHITE, fat(ways, 0.165)), (RED, fat(ways, 0.098))]


def hung(p, y, w, h, heading, droop=0.10, wave=0.05, swing=0.35, phase=0.0):
    """Where a point of the cloth is: at(s, t), s from the pole to the fly, t from the foot to the head, both 0 to 1.

    p, y: upper corner at the pole; droop: how far the fly sinks, as a share of the length; swing: how much the folds
    differ between head and foot.
    """
    c, s_ = np.cos(heading), np.sin(heading)

    def at(s, t):
        s = np.maximum(s, 0.0)
        side = wave * w * np.sin(7.4 * s + swing * (1 - t) * 3 + phase) * s**0.8
        u, v = p[0] + c * w * s * 0.96 - s_ * side, p[1] + s_ * w * s * 0.96 + c * side
        return np.stack([u, y - h * (1 - t) - droop * w * s**1.5, -v], -1)

    return at


def fly(b, design, at, columns=10):
    """Sews a design to a cloth and adds both of its sides."""
    long, layers = design
    seen = shapely.Polygon()
    parts = []
    for color, g in reversed(layers):
        parts.append((color, g.difference(seen)))
        seen = seen.union(g)
    edges = np.linspace(0, 1, columns + 1)
    ends = [[at(np.array([s]), np.array([t]))[0] for t in (0.0, 1.0)] for s in edges]
    for color, g in parts:
        for i in range(columns):
            piece = g.intersection(box(edges[i] * long, 0, edges[i + 1] * long, 1))
            for q in getattr(piece, "geoms", [piece]):
                if q.geom_type != "Polygon" or q.area < 1e-7:
                    continue
                flat, tri = cut(q)
                k, t = ((flat[:, 0] / long - edges[i]) * columns)[:, None], flat[:, 1:]
                a, c = (ends[j][0] * (1 - t) + ends[j][1] * t for j in (i, i + 1))
                e, s = 1e-3, flat[:, 0] / long
                n = np.cross(at(s + e, flat[:, 1]) - at(s - e, flat[:, 1]), at(s, flat[:, 1] + e) - at(s, flat[:, 1] - e))
                n /= np.linalg.norm(n, axis=1, keepdims=True)
                for way in (1, -1):
                    b.add(a * (1 - k) + c * k, n * way, tri if way > 0 else tri[:, ::-1], uv=flat, color=color)
    return b


def fitted(shape, x, y, k):
    """A drawing set on a cloth: scaled by k about its origin and moved."""
    return translate(scale(shape, k, k, origin=(0, 0)), x, y)
