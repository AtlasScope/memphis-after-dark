"""Painted figures on the cycle path along Riverside Drive: a walker, drawn out long, wherever people cross.

Six of them can be made out in the aerial picture of June 2025. Each row: middle of the arms in metres east and north, and
the direction a rider comes from the figure's feet, in degrees.
"""
import numpy as np
import shapely

FIGURES = [(-58.2, -665.4, 27), (-96.0, -736.5, 208), (-271.8, -1009.5, 211), (-342.3, -1106.0, 31), (-482.7, -1286.4, 218), (-579.4, -1401.6, 218)]
WHITE = (196, 194, 188)


def shapes():
    out = []
    for e, n, head in FIGURES:
        a = np.radians(head)
        d, s = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
        at = lambda x, y: tuple(np.array([e, n]) + s * x + d * y)
        bar = lambda p, q, w: shapely.LineString([at(*p), at(*q)]).buffer(w / 2, cap_style="flat")
        head_ = shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(at(0.05, 1.75)).buffer(0.34, quad_segs=5), 1, 1.8), -head)
        parts = [bar((-0.62, -4.3), (-0.28, -0.4), 0.26), bar((0.66, -4.1), (0.30, -0.4), 0.26), bar((-1.35, -0.75), (1.3, 0.35), 0.30), bar((0.0, -0.8), (0.02, 1.0), 0.66), head_]
        out.append((shapely.union_all(parts), WHITE))
    return out
