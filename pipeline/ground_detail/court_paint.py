"""Painted floor of the Sunset Canopy: flowing bands in the colours of the river at dusk, and two half courts.

The floor in Memphis carries a painting by a living artist, which is his; this is a new drawing, only the sizes of the
two half courts and the extent of the paint follow the aerial picture.
"""
import numpy as np
import shapely

C = np.array([-290.6, -916.5])  # middle of the canopy
U = np.array([0.9205, -0.3907])  # towards the bluff
V = np.array([0.3907, 0.9205])  # north-north-east, along the roof
WHITE = (206, 204, 196)
BANDS = [(46, 74, 112), (84, 118, 138), (128, 146, 150), (56, 94, 114), (74, 64, 104), (108, 97, 130), (166, 137, 62), (126, 117, 66), (94, 54, 52), (40, 64, 97), (66, 114, 116), (170, 155, 100), (52, 82, 122)]


def place(g):
    return shapely.transform(g, lambda p: C + p[:, :1] * U + p[:, 1:] * V)


def flow(v, k):
    """Edge k of the bands: how far towards the bluff it runs at a place v along the roof."""
    return -30 + 5.0 * k + 3.4 * np.sin(v / 13.0 + 0.55 * k) + 1.5 * np.sin(v / 6.1 - 0.9 * k)


def lines(u, base, way):
    """Markings of one half court: rim at (u, base - 1.6 * way), playing towards the middle of the roof."""
    t = 0.05
    out = []
    rect = lambda a, b, c, d: shapely.box(min(a, c), min(b, d), max(a, c), max(b, d))
    ring = lambda g: g.buffer(t / 2 + 0.0).difference(g.buffer(-t / 2))
    side, end = 7.62, base - way * 14.3
    out.append(ring(rect(u - side, base, u + side, end)))
    out.append(ring(rect(u - 2.44, base, u + 2.44, base - way * 5.79)))
    rim = shapely.Point(u, base - way * 1.6)
    out.append(ring(shapely.Point(u, base - way * 5.79).buffer(1.83, quad_segs=16)))
    # Three point line: straight along the sides, an arc in front
    zone = rim.buffer(7.24, quad_segs=32).intersection(rect(u - 6.71, base - way * 0.0, u + 6.71, base - way * 9.5))
    zone = shapely.union_all([zone, rect(u - 6.71, base, u + 6.71, base - way * 4.27)])
    out.append(ring(zone).intersection(rect(u - 7, base - way * 0.03, u + 7, base - way * 9.5)))
    return out


def shapes():
    floor = shapely.Polygon([(-24.8, -34.5), (-24.8, -27.0), (-23.6, -14.0), (-17.4, -11.6), (-16.8, 10.0), (-13.6, 27.7), (-4.4, 28.2), (0.8, 34.8), (19.6, 34.8), (19.9, 15.0), (18.6, 13.4), (18.8, -17.6), (9.4, -27.4), (-3.4, -34.5)])
    white = shapely.union_all(lines(9.7, 32.4, 1) + lines(-14.3, -31.0, -1)).intersection(floor)
    v = np.linspace(-36, 36, 97)
    out = [(place(white), WHITE)]
    for k, rgb in enumerate(BANDS):
        a, b = flow(v, k), flow(v, k + 1)
        g = shapely.Polygon(np.concatenate([np.stack([a, v], 1), np.stack([b, v], 1)[::-1]]))
        g = shapely.make_valid(g).intersection(floor).difference(white.buffer(0.001))
        # A second tone cuts across every band where the columns of the roof stand in rows
        bars = shapely.union_all([shapely.Polygon([(-40, m - 9.4), (-40, m - 6.8), (40, m + 12.0), (40, m + 9.4)]) for m in range(-60, 61, 15)])
        for part, tone in ((g.difference(bars), 1.0), (g.intersection(bars), 0.8)):
            if part.area > 0.05:
                out.append((place(part), tuple(int(c * tone + 255 * (1 - tone) * 0.35) for c in rgb)))
    return out
