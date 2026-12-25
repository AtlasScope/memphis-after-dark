"""The stage of Grind City Amp: a black gabled roof on lattice towers at the south end of the brewery's lawn.

See grindcity.py for what is known. North-north-east, where the audience stands, is +v here; the city's skyline lies behind.
The banners and loudspeakers of the season are left out, as no concert is played in December.
"""
from kit import *

STEEL = dict(color=(62, 64, 67), mat=LATTICE)
BLACK_ = dict(color=(32, 33, 35), mat=MATTE)
W, OUT, FRONT, BACK = 9.2, 15.2, 6.0, -8.4


def tower(m, u, v, y0, y1, w=0.56):
    """A square lattice tower: four laced faces, seen through."""
    r = rect(u - w / 2, v - w / 2, u + w / 2, v + w / 2)
    for i in range(4):
        wall(m, *side(r, i), y0, y1, **STEEL)


def truss(m, a, c, y, h=0.6, w=0.5):
    """A level lattice girder from a to c."""
    t, o, _ = axes(a, c)
    a, c = np.asarray(a, float), np.asarray(c, float)
    for s in (-1, 1):
        p, q = a + o * s * w / 2, c + o * s * w / 2
        wall(m, *((p, q) if s > 0 else (q, p)), y, y + h, **STEEL)
    for yy in (y, y + h - 0.06):
        for s in (-1, 1):
            p, q = a + o * s * w / 2, c + o * s * w / 2
            m.beam((p[0], yy, -p[1]), (q[0], yy, -q[1]), 0.06, 0.06, color=(62, 64, 67), mat=PAINT)


def build(m, f):
    slab = dict(color=(186, 182, 172), mat=CONCRETE)
    blk(m, -15.4, 15.4, -9.0, 8.4, -0.8, 0.12, **slab)
    blk(m, -W + 0.4, W - 0.4, BACK + 0.4, FRONT - 0.4, 0.12, 1.5, **BLACK_)
    blk(m, W - 0.4, W + 5.0, -5.0, -1.6, 0.12, 1.5, **BLACK_)
    stairs(m, (W + 7.6, -3.3), (W + 5.0, -3.3), 0.12, 1.5, 1.6, color=(60, 60, 62), mat=METAL)
    for s in (-1, 1):
        for u, v, y in ((W, FRONT, 12.3), (W, -1.2, 11.6), (W, BACK, 11.6), (OUT, FRONT, 12.0), (OUT, FRONT - 3.6, 10.8)):
            tower(m, s * u, v, 0.12, y)
            blk(m, s * u - 0.5, s * u + 0.5, v - 0.42, v + 0.42, y, y + 0.32, skip="", color=(52, 53, 56), mat=PAINT)
            blk(m, s * u - 0.75, s * u + 0.75, v - 0.75, v + 0.75, 0.12, 0.3, color=(110, 110, 108), mat=METAL)
        p = (lambda q: q) if s > 0 else (lambda q: (-q[0], q[1]))
        truss(m, *sorted((p((W, FRONT)), p((OUT, FRONT)))), 10.6)
        truss(m, p((OUT, FRONT - 3.6)), p((OUT, FRONT)), 10.6)
        # Wind bracing on the open sides.
        for v0, v1 in ((BACK, -1.2), (-1.2, FRONT)):
            for y0, y1 in ((1.0, 5.6), (5.6, 10.2)):
                m.tube([(s * W, y0, -v0), (s * W, y1, -v1)], [0.03, 0.03], sides=4, color=(80, 82, 84), mat=METAL)
                m.tube([(s * W, y1, -v0), (s * W, y0, -v1)], [0.03, 0.03], sides=4, color=(80, 82, 84), mat=METAL)
        truss(m, (s * W, BACK), (s * W, FRONT), 5.3, h=0.4, w=0.3)
    # The roof: a deep black gable open to the front, its ceiling full of lighting bars.
    v0, v1 = BACK - 0.6, FRONT + 0.7
    e, eave, ridge = W + 0.5, 10.7, 12.2
    top = [(-e, eave), (0.0, ridge), (e, eave)]
    for (a, ya), (c, yc) in zip(top, top[1:]):
        m.flat([up((a, v0), ya), up((c, v0), yc), up((c, v1), yc), up((a, v1), ya)], [(0, 1, 2, 3)], **BLACK_)
        m.flat([up((a, v0), ya - 0.9), up((c, v0), yc - 0.9), up((c, v1), yc - 0.9), up((a, v1), ya - 0.9)], [(3, 2, 1, 0)], ao=0.5, **BLACK_)
    band = Polygon([(-e, eave - 1.15), (0, ridge - 1.15), (e, eave - 1.15), (e, eave), (0, ridge), (-e, eave)])
    sheet(m, band, *on_wall((e, v1), (-e, v1), e, 0.0), (0, 1, 0), 0.0, -0.06, **BLACK_)
    sheet(m, band, *on_wall((-e, v0), (e, v0), e, 0.0), (0, 1, 0), 0.0, -0.06, **BLACK_)
    for s in (-1, 1):
        a, c = ((e, v0), (e, v1)) if s > 0 else ((-e, v1), (-e, v0))
        wall(m, a, c, eave - 0.9, eave, **BLACK_)
    for v in grid(BACK + 1.4, FRONT - 1.2, 4):
        truss(f, (-W + 0.4, v), (W - 0.4, v), 9.35, h=0.42, w=0.34)
        for u in grid(-7.6, 7.6, 9):
            f.lathe([(0.05, 8.95), (0.13, 8.98), (0.15, 9.25), (0.02, 9.3)], (u, 0.0, -v), sides=6, smooth=False, color=(26, 26, 28), mat=PAINT)
    at, right = on_wall((e, v1), (-e, v1), e + 1.0, 10.98, 0.02)
    f.text("GRIND CITY", at, right, (0, 1, 0), 0.78, font="bowlby-one", weight=400, depth=0.03, curve=2, color=(238, 236, 228), mat=PAINT)
    # The brewery's cog wheel beside the name.
    a = np.linspace(0, 2 * np.pi, 80, endpoint=False)
    r = np.where(np.sin(a * 10) > 0, 0.62, 0.5)
    cog = Polygon(np.stack([np.cos(a), np.sin(a)], 1) * r[:, None], [np.stack([np.cos(a), np.sin(a)], 1) * 0.36])
    at, right = on_wall((e, v1), (-e, v1), e - 3.35, 11.05, 0.0)
    sheet(f, cog, at, right, (0, 1, 0), 0.04, 0.0, color=(238, 236, 228), mat=PAINT)
    sheet(f, shapely.Point(0, 0).buffer(0.22, 5), at, right, (0, 1, 0), 0.04, 0.0, color=(238, 236, 228), mat=PAINT)
    # Fence panels to both sides.
    for u0, u1 in ((-23.4, -16.2), (16.2, 23.4)):
        blk(m, u0, u1, 6.2, 6.4, -0.4, 3.4, skip="b", color=(92, 78, 66), mat=CORRUGATED)
    return dict(places={"amp": (rect(-OUT - 0.4, -9.0, OUT + 0.4, 8.4), 12.2)})
