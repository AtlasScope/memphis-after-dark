"""The lettering on the two roofs, drawn as own outlines from measurements of the photographs, cap height 32 units.

Reading direction is x, tops of the letters y. The measured extents of every letter decide its place and width.
"""
import numpy as np
import shapely
from shapely.geometry import Polygon, box


def rr(x0, y0, x1, y1, r):
    """Rectangle with elliptical corners; r = (rx, ry) or one pair per corner: lower left, lower right, upper right, upper left."""
    r = [r] * 4 if isinstance(r[0], (int, float)) else r
    c = [(x0, y0, 1, 1, np.pi), (x1, y0, -1, 1, 1.5 * np.pi), (x1, y1, -1, -1, 0.0), (x0, y1, 1, -1, 0.5 * np.pi)]
    p = []
    for (x, y, sx, sy, a), (rx, ry) in zip(c, r):
        if rx <= 0 or ry <= 0:
            p.append((x, y))
            continue
        for t in np.linspace(a, a + np.pi / 2, 8):
            p.append((x + sx * rx + rx * np.cos(t), y + sy * ry + ry * np.sin(t)))
    return Polygon(p)


def _m():
    return Polygon([(0, 0), (0, 32), (24.2, 32), (32.5, 16.3), (40.8, 32), (65, 32), (65, 0), (51.8, 0), (51.8, 24.6), (38.8, 0), (26.2, 0), (13.2, 24.6), (13.2, 0)]), 65.0


def _a():
    o = Polygon([(0, 0), (18.8, 32), (40.8, 32), (59.6, 0), (43.6, 0), (40.7, 5.5), (18.9, 5.5), (16, 0)])
    return o.difference(Polygon([(23.9, 14.7), (35.7, 14.7), (29.8, 24.5)])), 59.6


def _c():
    o = rr(0, 0, 49.1, 32, (14, 12)).difference(rr(14.2, 8.1, 34.2, 23.9, (4.5, 4.5)))
    return o.difference(box(34, 13.2, 50, 20.9)), 49.1


def _r():
    o = shapely.union_all([box(0, 0, 14, 32), rr(0, 9.8, 47.1, 32, [(0, 0), (6, 4), (6, 6), (0, 0)]), rr(30, 0, 46.7, 16.2, [(0, 0), (0, 0), (6, 5), (0, 0)])])
    o = o.difference(rr(14, 17.9, 32.9, 24, [(0, 0), (3, 3), (3, 3), (0, 0)]))
    o = o.difference(rr(14, -1, 32.9, 9.8, [(0, 0), (0, 0), (3, 3), (0, 0)]))
    return o.difference(Polygon([(39.4, 15.6), (48.5, 16.9), (48.5, 14.3)])), 47.1


def _o():
    return rr(0, 0, 51.1, 32, (14, 12)).difference(rr(14.4, 8.1, 36.7, 23.9, (5.5, 5.0))), 51.1


def _h():
    return shapely.union_all([box(0, 0, 14, 32), box(35.2, 0, 49.2, 32), box(13, 12.2, 36, 21.8)]), 49.2


def _d():
    return rr(0, 0, 48.6, 32, [(0, 0), (18, 14), (18, 14), (0, 0)]).difference(rr(14.4, 8.8, 34, 24.2, [(0, 0), (7, 7), (7, 7), (0, 0)])), 48.6


def _e():
    return box(0, 0, 45.8, 32).difference(shapely.union_all([box(13.4, 20.3, 47, 23.8), box(13.4, 8.4, 47, 11.8)])), 45.8


GLYPH = {"M": _m, "A": _a, "C": _c, "R": _r, "O": _o, "H": _h, "D": _d, "E": _e}


def letter(ch, x0, x1, y0, y1):
    """One letter fitted to its measured extents."""
    g, w = GLYPH[ch]()
    return _fit(g, w, x0, x1, y0, y1)


def _fit(g, w, x0, x1, y0, y1):
    return shapely.transform(g, lambda p: p * [(x1 - x0) / w, (y1 - y0) / 32.0] + [x0, y0])


# Where each letter begins and ends along the reading direction, metres from the first corner of the roof strip
MACROHARD = [("M", 9.5, 74.5), ("A", 74.6, 134.2), ("C", 130.3, 179.4), ("R", 181.6, 228.7), ("O", 230.5, 281.6), ("H", 284.1, 333.3), ("A", 334.3, 393.9), ("R", 394.6, 443.0), ("D", 445.6, 494.2)]
MACROHARDER = [("M", 7.0, 53.8), ("A", 54.7, 95.8), ("C", 93.8, 128.7), ("R", 130.3, 163.7), ("O", 165.0, 201.0), ("H", 202.8, 237.7), ("A", 238.0, 279.5), ("R", 280.0, 313.5), ("D", 315.5, 349.2), ("E", 350.8, 383.5), ("R", 385.5, 419.5)]


def on_roof(b, shape, at, height, ridge, axis, lift=0.05, **kw):
    """Lays a flat shape on a pitched roof. at: (x, y) -> (east, north); height(value) of the roof along `axis` (0 east, 1 north)."""
    import mapbox_earcut as earcut

    g = shapely.transform(shape, lambda p: np.array([at(x, y) for x, y in p]))
    big = 1e5
    halves = [box(-big, -big, ridge, big), box(ridge, -big, big, big)] if axis == 0 else [box(-big, -big, big, ridge), box(-big, ridge, big, big)]
    for half in halves:
        part = g.intersection(half)
        for poly in getattr(part, "geoms", [part]):
            if poly.geom_type != "Polygon" or poly.area < 0.01:
                continue
            poly = shapely.geometry.polygon.orient(poly.simplify(0.03))
            rings = [np.asarray(r.coords)[:-1] for r in [poly.exterior, *poly.interiors]]
            f = np.concatenate(rings)
            t = earcut.triangulate_float64(f, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
            e1, e2 = f[t[:, 1]] - f[t[:, 0]], f[t[:, 2]] - f[t[:, 0]]
            cw = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0] < 0
            t = np.where(cw[:, None], t[:, ::-1], t)
            y = np.array([height(v) for v in f[:, axis]]) + lift
            b.add(np.stack([f[:, 0], y, -f[:, 1]], 1), np.tile([0, 1.0, 0], (len(f), 1)), t, uv=f - f.min(0), **kw)
    return b


if __name__ == "__main__":
    import cv2

    im = np.full((520, 2000, 3), 245, np.uint8)
    for row, word in enumerate((MACROHARD, MACROHARDER)):
        k = 2000 / (word[-1][2] + 10)
        cap = 33.4 if row == 0 else 24.0
        for ch, a, c in word:
            g = _fit(*GLYPH[ch](), a, c, 0, cap)
            for p in getattr(g, "geoms", [g]):
                q = [np.round(np.asarray(r.coords) * [k, -k] + [5, 220 + row * 250]).astype(np.int32) for r in [p.exterior, *p.interiors]]
                cv2.fillPoly(im, q, (40, 40, 42))
    import sys

    cv2.imwrite(sys.argv[1], im)
