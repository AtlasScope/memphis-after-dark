"""The ground round the art museum as it lies since 2026: a pale forecourt along Front Street with a dark band, beds of mulch at
both sides, the court for deliveries at the north west corner.

Outlines were read off an aerial of late 2026 laid flat on the kerbs of the street data (error about half a metre). The surfaces
lie just over the drawn ground; pavements that the street data already draw are left to them.
"""
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Polygon, box

from .artparts import *
from .plants import tuft
from .skin import Ground, lay

TURN, AT = -18.3, (425.0, -85.7)  # as in area.py
PALE, DARK, MULCH, COURT = (188, 186, 180), (104, 102, 100), (104, 66, 48), (164, 162, 156)
KERB = [(54.1, -42.8), (53.6, -22.8), (53.2, -6.1), (53.5, 9.3), (53.2, 14.9), (52.4, 25.8), (52.2, 35.0), (51.9, 43.4)]
STREETS = [Polygon([(50.3, -46.0), (54.6, -46.0), (54.6, -27.0), (50.3, -27.0)]), box(-60, 44.0, 47.0, 48.0), box(-46, -48.0, 45, -45.0)]
BEDS = [[(-38.6, -44.9), (-38.8, -43.4), (-18.6, -42.0), (-18.4, -44.9)], [(-16.8, -44.9), (-16.8, -42.0), (-2.2, -41.6), (-2.0, -44.9)],
        [(-17.2, 44.0), (-17.2, 42.0), (-2.6, 41.4), (-2.2, 44.0)], [(20.6, 44.0), (20.2, 41.2), (42.2, 40.9), (45.0, 42.8), (44.6, 44.0)]]


def scene(shape):
    return affinity.translate(affinity.rotate(shape, TURN, origin=(0, 0)), *AT)


def build():
    """In scene axes and heights, unlike the rest of the museum."""
    b, fine = MeshBuilder("artground"), MeshBuilder("artground-fine")
    b.ground = fine.ground = 78.0 - NAVD
    over = Ground((355, -165, 500, -5))
    free = lambda shape: scene(shape).difference(shapely.unary_union([scene(s) for s in STREETS]))
    slabs = dict(mat=CONCRETE, uv=(2.4, 1.6), turn=TURN)  # joints every metre and a half
    front = Polygon([(41.0, -45.0), *[(u - 0.32, v) for u, v in KERB], (51.0, 45.2), (49.8, 46.8), (47.2, 46.8), (47.2, 44.0), (41.0, 44.0)])
    band = shapely.union_all([LineString(p).buffer(0.47, cap_style="flat", join_style="mitre") for p in ([(47.45, 12.0), (47.45, 38.7), (52.3, 43.7)], [(50.2, 8.1), (52.4, 5.6)])])
    lay(b, free(front.difference(band)), over, color=PALE, **slabs)
    lay(b, free(front.intersection(band)), over, color=DARK, mat=BRICK, uv=(1.0, 0.72), turn=TURN)
    beds = shapely.union_all([rounded(p, 2) for p in BEDS])
    walk = box(-45.5, -45.0, 41.0, -39.6).union(box(-2.2, 40.0, 20.4, 44.0)).union(box(-0.9, 37.5, 16.4, 40.0))
    lay(b, free(walk.difference(beds)), over, color=PALE, **slabs)
    lay(b, free(box(-46.0, 38.0, -17.2, 47.4)), over, color=COURT, **slabs)
    lay(b, free(beds), over, 0.03, color=MULCH, mat=MATTE, uv=None)
    rng = np.random.default_rng(55)
    ground = scene(beds)
    x0, y0, x1, y1 = ground.bounds
    pts = rng.uniform([x0, y0], [x1, y1], (5200, 2))
    for p in pts[shapely.contains_xy(ground.buffer(-0.3), pts[:, 0], pts[:, 1])]:
        tuft(fine, p, over(*p) + 0.03, rng.uniform(0.18, 0.5), [(96, 104, 60), (146, 126, 86), (104, 84, 62)][rng.integers(3)], rng, blades=7)
    return b, fine
