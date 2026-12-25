"""The restored top of the Cobblestone Landing: ramps, walks and broad steps below the street walls.

Ramps, steps and the strips of grass between them are read from the picture of June 2025, half a year before the landing
reopened; the walk along the foot of the walls follows a photograph taken from the northern lawn and, further south, the
cycleway mapped in June 2026. The pale drive of old concrete that runs down to the water below Union Avenue is in both.

Shapes of the material "land" are not drawn. They mark the bank below the walls, so that nothing that belongs to the street
above reaches out over it (pipeline/roads/walks.py cuts every shape of the plan out of its walks).
"""
import numpy as np
import shapely
import shapely.ops

from quay_walls import WALLS
from shapes import Plan, S

SHAPES = Plan()
ribbon, area = SHAPES.ribbon, SHAPES.area

LINES = [shapely.LineString(line) for line, _ in WALLS]
FOOT = 3.9  # the walk's middle, metres from the mapped line of a wall
# Broad steps in the gap between the walls opposite Monroe Avenue: middle of the top and bottom edge, and how wide
STEPS = (363.0, -8.75), (356.6, -6.9), 9.6
# River edges of the two ramps, from their top at the steps to their foot, and the grass strips beyond
NORTH_EDGE = [(364.6, -3.6), (365.6, -1.0), (366.9, 2.0), (368.6, 7.0), (370.0, 12.0), (371.3, 18.0), (372.2, 23.0), (372.8, 28.0), (373.0, 33.0)]
SOUTH_EDGE = [(361.7, -13.9), (360.1, -19.5), (358.0, -25.5), (355.5, -31.0), (352.5, -37.0), (349.5, -43.5), (346.5, -48.6), (344.4, -51.8)]
GRASS = {
    "north strip": [(359.0, -2.4), (364.4, -3.8), *NORTH_EDGE[1:], (371.6, 34.0), (370.0, 30.0), (368.3, 26.0), (367.0, 20.0), (365.5, 15.0), (363.3, 11.0), (361.5, 7.0), (360.5, 3.0), (360.0, 0.0)],
    "south strip": [(355.9, -12.2), (361.5, -13.9), *SOUTH_EDGE[1:], (343.7, -51.0), (344.6, -47.5), (346.3, -42.0), (348.8, -38.0), (349.5, -34.0), (350.3, -30.0), (352.3, -25.5), (353.3, -22.0), (354.7, -17.0)],
    "lawn": [(402.6, 131.5), (407.4, 131.0), (411.6, 141.0), (418.0, 160.0), (423.9, 179.0), (423.0, 183.4), (414.4, 184.6), (413.0, 176.0), (409.6, 160.0), (406.0, 148.0), (403.0, 137.0)],
}


def beside(k, off, a=0.0, b=1.0, step=6.0):
    """Points along wall k, `off` metres on its river side, between two fractions of its length."""
    g = shapely.offset_curve(LINES[k], -off, join_style="mitre")
    g = shapely.ops.substring(g, a, b, normalized=True) if (a, b) != (0.0, 1.0) else g
    return [tuple(np.round(p, 2)) for p in shapely.get_coordinates(shapely.segmentize(g, step))]


def ends(points):
    """Sharp corners at both ends."""
    return [(*points[0], S), *points[1:-1], (*points[-1], S)]


north_foot = beside(0, 2.35, 0.80, 0.985)  # from the foot of the ramp up to its head, along the wall
south_foot = beside(1, 2.35, 0.02, 0.37)
area("ramp north", "worn", [*ends(NORTH_EDGE), *ends(north_foot), (371.0, 2.4)], snap=0.0, angle=17)
area("ramp south", "worn", [(364.0, -17.0, S), *ends(south_foot), *ends(SOUTH_EDGE[::-1])], snap=0.0, angle=17)
ribbon("quay walk north", "worn", beside(0, FOOT, 0.255, 0.83, 9.0), 2.5, snap=0.0)
ribbon("quay walk", "worn", [(351.2, -52.6), (342.3, -71.7), (333.4, -91.2), (326.0, -101.5), (322.4, -112.5), (318.6, -123.0), (315.0, -130.3), (292.6, -178.6), (270.0, -227.0), (263.4, -240.6), (257.1, -254.2), (236.0, -295.6), (215.9, -334.7), (213.4, -341.0), (207.6, -352.4)], 2.5, snap=0.0)
ribbon("old drive", "old", [(321.6, -106.6), (311.0, -104.2), (301.0, -101.6), (292.0, -99.2), (284.6, -97.6)], 6.2, snap=0.0)

# Everything on the river side of the walls. The street's walk throws a skirt 0.8 metres wide: it has to end behind the face
BEHIND, REACH = 1.55, 12.5
bank = [shapely.difference(shapely.buffer(g, -REACH, single_sided=True, join_style="mitre"), shapely.buffer(g, BEHIND)) for g in LINES]
gap = shapely.Polygon([*beside(0, BEHIND)[-1:], (366.7, 0.6), (364.4, -4.1), (362.0, -13.6), (364.2, -19.0), *beside(1, BEHIND)[:1], (346.0, -32.0), (352.0, 4.0), (360.0, 10.0)])
terrace = shapely.Polygon([(336.2, -104.4), (330.4, -103.0), (326.0, -107.4), (325.2, -113.0), (326.6, -118.6), (330.4, -121.2), (318.4, -127.0), (314.0, -112.0), (324.0, -96.0), (332.0, -92.0)])
for k, g in enumerate(shapely.get_parts(shapely.union_all([*bank, gap, terrace]).buffer(0.05).buffer(-0.05))):
    ring = [(*np.round(p, 2), S) for p in shapely.get_coordinates(g.exterior.simplify(0.05))[:-1]]
    area(f"bank {k}", "land", ring, snap=0.0)
