"""The cement silos at 48 Henry Avenue: nine cylinders of concrete, 38 m tall, built for Missouri Portland Cement in 1947.

Plan and heights from lidar (2017), the nine circles fitted to it; the stair in the gap, the round bin and its pipe after a
photograph in the nomination of the Snuff District (2018). Zero is 70.5 m above sea level, the ground 1.1 m above it.
"""
from town import *

CEMENT, SHEET = dict(color=(204, 200, 188), mat=CONCRETE), dict(color=(206, 206, 200), mat=CORRUGATED)
TAN, DARK = dict(color=(206, 186, 146), mat=PAINT), dict(color=(86, 84, 80), mat=PAINT)
R, S, U, V, TOP = 4.1, 7.05, -0.3, -3.6, 38.85


def drum(b, u, v, r, y0, y1, sides, cone=0.0, **kw):
    """An upright cylinder with a flat or conical lid."""
    b.lathe([(r, y0), (r, y1)], (u, 0.0, -v), sides=sides, **kw)
    b.lathe([(r, y1), (0.02, y1 + cone)], (u, 0.0, -v), sides=sides, smooth=False, **kw)


def belt(m, a, c, y=1.3):
    """A covered conveyor on short legs across the roof."""
    m.beam((a[0], TOP + y, -a[1]), (c[0], TOP + y, -c[1]), 0.8, 0.8, caps=True, color=(190, 190, 184), mat=METAL)
    a, c = np.asarray(a, float), np.asarray(c, float)
    for k in (0.04, 0.5, 0.96):
        p = a + (c - a) * k
        m.beam((p[0], TOP, -p[1]), (p[0], TOP + y, -p[1]), 0.2, 0.2, **DARK)


def build(m, f):
    spots = [(U + i * S, V + j * S) for j in (-1, 0, 1) for i in (-1, 0, 1)]
    for u, v in spots:
        if (u, v) != (U, V):
            m.lathe([(R, FOOT), (R, TOP - 0.5), (R + 0.1, TOP - 0.5), (R + 0.1, TOP + 0.05)], (u, 0.0, -v), sides=28, smooth=False, **CEMENT)
    plan = shapely.union_all([shapely.Point(p).buffer(R + 0.1, 7) for p in spots] + [shapely.box(U - S, V - S, U + S, V + S)])
    plan = Polygon(plan.exterior)
    lid(m, plan, TOP, color=(150, 146, 140), mat=MATTE)
    # Low sheds on both sides, a ramp for lorries to the south.
    for r, y in ((rect(-17.8, -15.0, -10.6, 7.8), 9.2), (rect(10.2, -15.0, 19.4, -7.0), 9.2), (rect(10.2, -7.0, 19.4, 1.4), 9.45), (rect(10.2, 1.4, 19.4, 15.8), 9.3)):
        for i in range(4):
            wall(m, *side(r, i), FOOT, y, **SHEET)
        lid(m, r, y, color=(104, 110, 116), mat=METAL)
        rails(m, *side(r, 1), [y - 0.1], 0.3, 0.08, back=0.1, color=(214, 214, 208), mat=METAL)
    for v in (-11.4, -2.8, 8.6):
        blk(m, 19.4, 19.46, v - 1.9, v + 1.9, 1.0, 5.4, color=(150, 156, 158), mat=CORRUGATED)
    blk(m, -11.6, 10.8, -20.2, -14.6, 0.0, 2.7, color=(170, 166, 156), mat=CONCRETE)
    r = rect(-2.7, 14.2, 3.9, 47.6)
    for i in range(4):
        wall(m, *side(r, i), FOOT, 4.75, **SHEET)
    gable(m, r[1:] + r[:1], 4.75, 1.3, over=0.25, thick=0.1, wall=(SHEET["color"], CORRUGATED), color=MEMBRANE, mat=METAL)
    # On the roof: the house of the lift, a round bin on legs with its pipe, conveyors.
    blk(m, -6.0, -2.0, -14.7, -11.0, TOP, 44.7, skip="", **SHEET)  # it hangs over the gap between two silos
    blk(m, -5.0, -3.8, -14.74, -14.7, TOP + 0.1, 41.2, **DARK)
    u, v = 3.2, -7.1
    drum(m, u, v, 1.9, 44.2, 49.8, 18, cone=0.4, **TAN)
    m.lathe([(0.4, 42.2), (1.9, 44.2)], (u, 0.0, -v), sides=18, **TAN)
    for du in (-1.4, 1.4):
        for dv in (-1.4, 1.4):
            m.beam((u + du, TOP, -v - dv), (u + du, 44.8, -v - dv), 0.2, 0.2, **DARK)
        m.beam((u + du, TOP + 0.3, -v + 1.4), (u + du, 43.6, -v - 1.4), 0.1, 0.1, **DARK)
    blk(m, 2.2, 4.8, -5.2, -3.0, 45.4, 47.9, skip="", **SHEET)
    m.tube([(u + 1.6, 48.9, -v), (u + 3.6, 49.0, -v + 0.9), (u + 4.9, 48.7, -v + 1.6), (u + 5.5, 47.6, -v + 1.9), (u + 5.6, 45.0, -v + 2.0), (u + 5.6, TOP, -v + 2.0)], [0.4] * 6, sides=8, color=(196, 198, 196), mat=METAL)
    for a, c in (((6.6, 3.2), (-7.4, -9.6)), ((-1.2, 2.8), (-7.9, -4.8)), ((-7.6, 3.6), (-7.6, -10.4)), ((-8.2, -10.6), (2.2, -10.6))):
        belt(m, a, c)
    # The caged stair climbs the gap between two silos on the south side.
    rust = dict(color=(150, 126, 100), mat=METAL)
    us, vs = U + S / 2, V - S - R + 0.75
    steps = 14
    for k in range(steps):
        y0, y1 = 2.7 + (TOP - 2.7) * k / steps, 2.7 + (TOP - 2.7) * (k + 1) / steps
        d = 0.85 if k % 2 else -0.85
        m.beam((us - d, y0, -vs), (us + d, y1, -vs), 0.7, 0.12, caps=True, **rust)
        f.beam((us - d, y0 + 1.0, -vs + 0.35), (us + d, y1 + 1.0, -vs + 0.35), 0.05, 0.05, **rust)
    for du in (-0.95, 0.95):
        m.beam((us + du, 0.0, -vs + 0.4), (us + du, TOP + 1.0, -vs + 0.4), 0.1, 0.1, **rust)
    # A dark pipe in the other gap, a pale one on the western silo.
    p = U - S / 2, V - S - R + 1.5
    m.tube([(p[0], 2.0, -p[1]), (p[0], TOP + 1.0, -p[1])], [0.26, 0.26], sides=6, **DARK)
    p = U - S - 2.4, V - S - 3.5
    m.tube([(p[0], 2.0, -p[1]), (p[0], TOP + 1.3, -p[1]), (p[0] + 0.9, TOP + 1.9, -p[1] - 3.0)], [0.15] * 3, sides=6, color=(222, 220, 212), mat=PAINT)
    # A small bin over the lorries' way.
    drum(m, 14.4, -0.9, 1.5, 12.6, 17.8, 14, cone=0.4, **TAN)
    m.lathe([(0.35, 11.0), (1.5, 12.6)], (14.4, 0.0, 0.9), sides=14, **TAN)
    for du in (-1.1, 1.1):
        for dv in (-1.1, 1.1):
            m.beam((14.4 + du, 9.2, 0.9 + dv), (14.4 + du, 13.2, 0.9 + dv), 0.16, 0.16, **DARK)
    # Railing round the edge of the roof.
    edge = np.asarray(plan.buffer(-0.35).simplify(0.25).exterior.coords)
    railing(f, [(x, y, TOP) for x, y in edge], h=1.05, post=2.4, kind="bars", step=9.0, color=(196, 180, 130))
    ring = [tuple(q) for q in np.asarray(plan.simplify(0.3).exterior.coords)[:-1]]
    return dict(places={"silos": (ring, TOP)}, extra=[rect(-18.0, -20.4, 19.6, 16.0), rect(-3.0, 14.0, 4.2, 48.0)])
