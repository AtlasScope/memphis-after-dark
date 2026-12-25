"""The painted oval over the doors: the sign of the south face once more, small and in its colours."""
from shapely.geometry import Polygon

from .kit import *

FIELD, RIM, RED = (228, 198, 82), (62, 58, 48), (172, 42, 38)
# The bass is painted; its parts in the coordinates of signs.json, after a visitor's photograph of the north door.
PAINTED = [
    ((116, 134, 84), [(-16.3, 73.6), (-14.8, 72.7), (-13.4, 71.9), (-13.1, 70.4), (-14.7, 69.3), (-15.4, 68.2), (-14.6, 67.0), (-13.2, 66.9), (-14.3, 65.0), (-15.6, 64.0), (-16.6, 65.5), (-17.2, 67.4), (-17.4, 69.6), (-17.2, 71.8)]),
    ((196, 208, 204), [(-12.2, 71.2), (-10.6, 69.8), (-8.2, 69.8), (-7.6, 69.3), (-9.4, 67.8), (-10.4, 66.5), (-11.5, 64.8), (-12.8, 63.3), (-13.3, 62.3), (-12.6, 60.6), (-12.2, 59.6), (-13.3, 60.2), (-14.3, 62.4), (-14.7, 64.0), (-13.8, 65.5), (-12.8, 66.9), (-11.7, 68.1), (-12.0, 69.3), (-12.8, 70.1)]),
    ((212, 220, 212), [(-12.4, 72.6), (-11.7, 71.3), (-10.2, 70.8), (-7.7, 71.5), (-5.8, 72.7), (-2.8, 73.5), (-4.5, 72.1), (-6.4, 71.0), (-8.4, 70.0), (-10.3, 69.7), (-11.9, 70.5), (-12.6, 71.5)]),
    ((142, 162, 128), [(-11.5, 75.1), (-9.7, 75.5), (-8.4, 74.8), (-7.6, 73.6), (-7.1, 72.2), (-9.2, 71.4), (-11.0, 71.6), (-12.0, 72.9)]),
    ((198, 206, 192), [(-7.2, 76.5), (-6.4, 76.8), (-7.0, 75.7), (-7.2, 74.4), (-6.8, 73.1), (-6.0, 72.8), (-7.1, 72.2), (-7.8, 73.4), (-8.0, 74.8)]),
    ((58, 52, 50), [(-6.4, 76.7), (-5.7, 76.7), (-5.2, 75.5), (-5.2, 74.0), (-6.0, 72.9), (-6.7, 73.2), (-7.1, 74.4), (-6.9, 75.7)]),
    ((104, 128, 96), [(-14.9, 69.1), (-13.1, 69.8), (-12.0, 69.2), (-12.5, 68.0), (-13.8, 67.5), (-14.7, 68.0)]),
    ((160, 178, 158), [(-13.1, 62.9), (-11.9, 62.0), (-9.3, 62.0), (-7.9, 63.2), (-7.5, 62.8), (-9.2, 62.3), (-11.8, 62.3), (-12.9, 62.6)]),
    ((30, 40, 36), [(-8.7, 67.7), (-8.2, 67.2), (-8.0, 65.4), (-8.3, 63.8), (-9.4, 62.7), (-11.4, 62.6), (-12.2, 63.2), (-11.3, 64.8), (-10.5, 64.7), (-9.7, 64.4), (-9.1, 66.0), (-9.3, 67.6)]),
    ((150, 170, 150), [(-9.7, 67.7), (-9.2, 66.2), (-9.8, 64.5), (-10.6, 65.2), (-10.8, 66.5)]),
]


def badge(b, fine, at, right, wide, light=0.012):
    """`wide` metres across; `at` the middle of the oval on its wall, `right` along the wall."""
    d = load("signs.json")
    u, t, ra, rb, w = d["ring"]
    k = wide / 2 / ra
    move = lambda g: shapely.affinity.affine_transform(g, [k, 0, 0, k, -u * k, -t * k])
    shape = lambda rows: move(shapely.unary_union([Polygon(r[0], r[1:]).buffer(0) for r in rows]))
    a = np.linspace(0, 2 * np.pi, 41)[:-1]
    oval = lambda s: Polygon(np.stack([(ra + s) * k * np.cos(a), (rb + s) * k * np.sin(a)], 1))
    lay = lambda m, g, front, back=None, **kw: sheet(m, g, at, right, (0, 1, 0), front, back, mat=PAINT, prog=WITH_POWER, **kw)
    lay(b, oval(0).difference(oval(-w)), 0.16, 0.0, color=RIM, side=(40, 38, 32))
    lay(b, oval(-w), 0.1, color=FIELD, light=light)
    fish = shape(d["fish"]).simplify(0.02)
    lay(b, fish, 0.24, 0.1, color=(50, 70, 52), side=(24, 30, 28), light=light)
    for color, ring in PAINTED:
        lay(fine, move(Polygon(ring).buffer(0)).intersection(fish), 0.25, color=color, light=light)
    lay(fine, move(shapely.Point(-8.9, 76.2).buffer(0.5, quad_segs=2)), 0.255, color=(222, 222, 200), light=light)
    lay(fine, move(shapely.Point(-8.9, 76.2).buffer(0.26, quad_segs=2)), 0.26, color=(20, 20, 20))
    for g in (shape(x).simplify(0.012) for x in d["letters"]):
        lay(fine, g, 0.16, 0.1, color=RED, side=(86, 22, 20), light=light)
