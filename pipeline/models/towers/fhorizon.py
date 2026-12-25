"""First Horizon Building, 1964: a white steel grid over dark blue glass, a tall blind louvre band, and a ring of pale panels
that shines blue-white every night. In December coloured tubes at the head of every window draw a tree and a bell.

Bays, storeys and the ring were measured in photographs of 2010 and 2026, the December pictures were counted out window by
window in a photograph of 30 December 2010.
"""
import numpy as np
import shapely

from arch import flag
from mesh_format import CONCRETE, LAMP, MATTE, METAL, OFFICE, PAINT, SHOP, STONE, MeshBuilder, lettering

from .parts import Site, bays, ribbon

WHITE, SHADE, LOUVRE, RINGC = (228, 236, 238), (206, 216, 220), (150, 149, 142), (228, 236, 238)
SPANDREL = (205, 212, 214)  # white as well, but a third of it lies in the shade of the fins whenever the sun is low
PANE, BLUE = (14, 26, 42), (28, 72, 130)
S, ROW0, ROWS = 3.455, 81.6, 22
ROW = lambda k: ROW0 - k * S
U0, V0, U1, V1 = -19.1, -17.3, 23.1, 19.1
BAY = 1.465
RING = (-17.8, -15.1, 20.8, 17.3)  # outline of the panels that carry the name
COUNT = {"N": 28, "S": 28, "E": 24, "W": 24}
ANNEX = (-20.7, -65.4, 24.3, -17.4)


def margin(w, n):
    return (w.length - n * BAY) / 2


def shaft(b, fine, s):
    pane = ribbon(b, BAY, S, 2.5, panes=4, recess=0.06, bar=0.02, frame=WHITE, glass=PANE, blinds=0.0, use=OFFICE, seed=0.17)
    white = dict(color=WHITE, mat=PAINT)
    lo, hi = ROW(ROWS - 1) - S / 2, ROW(0) + S / 2
    for side, w in s.faces(U0, V0, U1, V1).items():
        n = COUNT[side]
        m = margin(w, n)
        x = m + np.arange(n + 1) * BAY
        w.wall(b, m, w.length - m, lo, hi, part=pane, cols=n // 4, rows=ROWS, color=SPANDREL, mat=PAINT)
        for a, c in ((0, m), (w.length - m, w.length)):
            w.wall(b, a, c, 6.4, 94.8, **white)
        w.wall(b, m, w.length - m, 6.4, lo, **white)
        w.wall(b, m, w.length - m, hi, 84.0, d=0.04, **white)
        w.sunk(b, fine, [(p + 0.085, q - 0.085) for p, q in zip(x, x[1:])], 84.0, 94.8, -0.12, lean=0.8, shade=0.75, color=(200, 203, 200), near=LOUVRE, mat=PAINT)
        w.boxes(b, [(-0.16, w.length + 0.16, 94.8, 95.8, -0.7, 0.16)], skip="", **white)
        w.boxes(b, [(-0.12, 0.3, 6.4, 94.8, -0.2, 0.12), (w.length - 0.3, w.length + 0.12, 6.4, 94.8, -0.2, 0.12)], skip="LR", **white)
        # White fins between all windows, unbroken from the arcade to the edge of the roof. Width and depth follow from the
        # light they show and the shadow they throw in the photograph of February 2026.
        w.boxes(b, [(q - 0.085, q + 0.085, 6.4, 95.76, -0.12, 0.2) for q in x], skip="B", **white)
        z = 84.1 + np.arange(35) * 0.306
        w.moulds(fine, np.full(35, m), np.full(35, w.length - m), z, [(-0.12, 0), (-0.03, 0.02), (-0.12, 0.2)], ends=False, color=(194, 191, 184), mat=PAINT)
        w.moulds(fine, np.full(ROWS, m), np.full(ROWS, w.length - m), np.array([ROW(k) - 1.3 for k in range(ROWS)]), [(0, 0), (0.05, 0.0), (0.05, 0.05), (0, 0.05)], ends=False, color=SHADE, mat=PAINT)
    inside = s.polygon((RING[0] + 1.5, RING[1] + 1.5), (RING[2] - 1.5, RING[1] + 1.5), (RING[2] - 1.5, RING[3] - 1.5), (RING[0] + 1.5, RING[3] - 1.5))
    b.prism(s.polygon((U0, V0), (U1, V0), (U1, V1), (U0, V1)).buffer(-0.02, join_style="mitre").difference(inside), s.y(94.69), s.y(94.7), color=(192, 188, 182), mat=MATTE, ao=0.85)


def ring(b, fine, s):
    """Pale panels in front of the plant, lit on every night of the year, with the bank's name on all sides."""
    q = RING
    z0, z1 = 94.7, 103.4
    # Soft enough for the letters to stand dark against it, as in the photographs of 2010 and 2020.
    glow = dict(light=0.012)
    for side, w in s.faces(*q).items():
        w.wall(b, 0, w.length, z0, z1, color=RINGC, mat=PAINT, **glow)
        x = bays(round(w.length / 1.485), w.length)  # 26 panels on the long sides, counted
        pair = np.concatenate([x[1:-1] - 0.11, x[1:-1] + 0.11])
        w.boxes(fine, [(p - 0.035, p + 0.035, z0, z1, 0, 0.08) for p in pair], color=(240, 244, 242), mat=PAINT, light=0.012)
        w.boxes(b, [(0, 0.26, z0, z1, 0, 0.07), (w.length - 0.26, w.length, z0, z1, 0, 0.07)], skip="BT", color=(244, 247, 246), mat=PAINT)
        w.boxes(fine, [(0, w.length, z0 + (z1 - z0) * t - 0.02, z0 + (z1 - z0) * t + 0.02, 0, 0.03) for t in (1 / 3, 2 / 3)], color=(186, 198, 200), mat=PAINT, light=0.009)
        w.boxes(b, [(-0.06, w.length + 0.06, z1 - 0.12, z1 + 0.08, -0.4, 0.08)], skip="B", color=(236, 242, 244), mat=PAINT)
        sign(b, w, (w.length - 20.9) / 2)
    inner = shapely.Polygon(s.ring((q[0] + 1.5, q[1] + 1.5), (q[2] - 1.5, q[1] + 1.5), (q[2] - 1.5, q[3] - 1.5), (q[0] + 1.5, q[3] - 1.5)))
    outer = s.polygon((q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3]))
    b.prism(outer.buffer(-0.02).difference(inner), s.y(z1 - 0.02), s.y(z1), color=(176, 178, 176), mat=MATTE)
    for w in s.faces(q[0] + 1.5, q[1] + 1.5, q[2] - 1.5, q[3] - 1.5).values():  # the back of the frame
        p, r = w.plan(w.length), w.plan(0)
        b.wall((p[0], -p[1]), (r[0], -r[1]), s.y(z0), s.y(z1), color=(150, 154, 154), mat=PAINT, ao=0.8)
    scaffold(b, fine, s, q)
    # Five short aerials look over the screen, in the returns of 2011 and 2017 and in the photograph of February 2026.
    for u, v, h, head in ((16.3, 5.3, 104.9, 0.0), (16.3, 3.8, 106.4, 0.24), (16.0, 2.2, 106.0, 0.0), (15.7, 1.2, 105.8, 0.2), (10.4, -10.1, 105.9, 0.22)):
        look = dict(color=(116, 122, 130), mat=PAINT)
        b.tube([s.at(u, v, 100.3), s.at(u, v, h)], [0.08, 0.06], sides=5, **look)
        if head:
            b.lathe([(0.0, 0), (head, 0.05), (head, 0.3), (0.0, 0.35)], center=s.at(u, v, h - 0.3), sides=6, **look)


def scaffold(b, fine, s, q):
    """What stands inside the ring: the steel that holds it upright, a few boxes and an open well at the east end.

    Places and heights are those of the laser returns of 2011 and 2017, which agree within 0.1 m; the pale roof is that of
    the aerial image of June 2025.
    """
    floor, walk = 94.8, 102.1
    steel, pale = dict(color=(176, 182, 184), mat=PAINT), dict(color=(204, 206, 202), mat=PAINT)
    x0, y0, x1, y1 = -13.3, -10.4, 16.0, 13.2       # girders that run round inside the ring
    well = (12.5, -13.3, 18.9, 0.8)
    s.prism(b, s.polygon((q[0] + 1.5, q[1] + 1.5), (q[2] - 1.5, q[1] + 1.5), (q[2] - 1.5, q[3] - 1.5), (q[0] + 1.5, q[3] - 1.5)).buffer(-0.02).difference(s.polygon((well[0], well[1]), (well[2], well[1]), (well[2], well[3]), (well[0], well[3]))), floor - 0.05, floor, color=(206, 202, 196), mat=MATTE, ao=0.8)
    s.box(b, *well, 92.3, 92.35, color=(96, 98, 98), mat=MATTE, ao=0.4)
    for w in s.faces(*well).values():
        p, r = w.plan(w.length), w.plan(0)
        b.wall((p[0], -p[1]), (r[0], -r[1]), s.y(92.3), s.y(floor), color=(136, 138, 136), mat=CONCRETE, ao=0.5)
    for u0, v0, u1, v1 in ((x0, y0, x1, y0), (x0, y0, x0, y1), (x1, y0, x1, y1), (x0, y1, -1.1, y1), (4.1, y1, x1, y1)):
        s.box(b, u0 - 0.2, v0 - 0.2, u1 + 0.2, v1 + 0.2, walk - 0.45, walk, skip=(), **steel)
    # Every six metres a beam to the ring and a strut down to the roof.
    inner = (q[0] + 1.5, q[1] + 1.5, q[2] - 1.5, q[3] - 1.5)
    for u in (x0, -7.4, -1.5, 4.5, 10.4, x1):
        b.beam(s.at(u, inner[1], walk - 0.15), s.at(u, y0, walk - 0.15), 0.22, 0.3, **steel)
        b.beam(s.at(u, y1, walk - 0.15), s.at(u, inner[3], walk - 0.15), 0.22, 0.3, **steel)
        if x0 < u < x1:
            b.beam(s.at(u, y0, walk - 0.2), s.at(u, y0 + 4.9, floor), 0.2, 0.2, **steel)
            b.beam(s.at(u, y1, walk - 0.2), s.at(u, y1 - 4.9, floor), 0.2, 0.2, **steel)
    for v in (y0, -4.6, 1.2, 7.1, y1):
        b.beam(s.at(inner[0], v, walk - 0.15), s.at(x0, v, walk - 0.15), 0.22, 0.3, **steel)
        b.beam(s.at(x1, v, walk - 0.15), s.at(inner[2], v, walk - 0.15), 0.22, 0.3, **steel)
        if y0 < v < y1:
            b.beam(s.at(x0, v, walk - 0.2), s.at(x0 + 4.9, v, floor), 0.2, 0.2, **steel)
            if v > 1.5:
                b.beam(s.at(x1, v, walk - 0.2), s.at(x1 - 4.9, v, floor), 0.2, 0.2, **steel)
    for u, v, du, dv in ((x0, y1, 4.6, -4.6), (x1, y1, -4.6, -4.6), (x0, y0, 4.6, 4.6)):  # level braces across the corners
        fine.beam(s.at(u + du, v, 100.4), s.at(u, v + dv, 100.4), 0.16, 0.16, **steel)
    # Plant: a box with a higher end, a low one in the middle, a lean-to beside the well and the frame over it.
    s.box(b, -9.6, 3.6, -1.6, 7.4, floor, 97.85, **pale)
    s.box(b, -4.5, 4.6, -1.3, 8.1, floor, 98.95, color=(186, 190, 190), mat=PAINT)
    s.box(b, -1.9, -8.3, 2.0, -5.3, floor, 95.95, color=(178, 182, 182), mat=PAINT)
    lean = [s.at(u, v, z) for v in (-9.6, 0.6) for u, z in ((10.1, floor), (12.5, floor), (12.5, 97.0), (10.1, 95.3))]
    b.flat(lean, [(3, 2, 6, 7), (0, 3, 7, 4), (0, 1, 2, 3), (5, 4, 7, 6), (1, 5, 6, 2)], **pale)
    for p, r in (((9.8, 1.0), (19.3, 1.0)), ((10.5, -10.5), (10.5, 1.0))):
        b.beam(s.at(*p, 102.85), s.at(*r, 102.85), 0.25, 0.35, **steel)
    b.beam(s.at(10.5, 1.0, floor), s.at(10.5, 1.0, 102.7), 0.25, 0.25, up=(1, 0, 0), **steel)


def sign(b, w, s0):
    """A square with a red corner, a white arc and a white star on blue; FIRST over HORIZON beside it."""
    a, z0 = 5.3, 97.0
    box, bow = shapely.box(0, 0, a, a), shapely.Point(-0.08 * a, -0.16 * a).buffer(1.24 * a, quad_segs=24)
    red = box.difference(bow)
    arc = box.intersection(bow).difference(shapely.Point(-0.02 * a, -0.22 * a).buffer(1.12 * a, quad_segs=24))
    k = np.arange(10) * np.pi / 5 + np.pi / 2
    r = np.where(np.arange(10) % 2 == 0, 0.36, 0.145) * a
    star = shapely.Polygon(np.stack([0.40 * a + r * np.cos(k + 0.12), 0.36 * a + r * np.sin(k + 0.12)], 1))
    at = ((s0, z0),)
    w.plate(b, box.difference(red).difference(arc).difference(star), 0.0, 0.16, at=at, color=BLUE, mat=PAINT)
    w.plate(b, red, 0.0, 0.16, at=at, color=(172, 32, 40), mat=PAINT)
    w.plate(b, shapely.union_all([arc, star.intersection(box)]), 0.0, 0.14, at=at, color=(240, 244, 246), mat=PAINT, light=0.008)
    for word, z in (("FIRST", 99.95), ("HORIZON", 97.05)):
        # This typeface has far more points in its outlines than letters of two metres need.
        shapes, _ = lettering(word, "alegreya", 900, 2.15, 0.02, 4)
        w.plate(b, shapely.union_all(shapes).simplify(0.012), 0.03, 0.19, at=((s0 + a + 0.6, z),), side=(14, 34, 66), color=BLUE, mat=PAINT)


def base(b, fine, s):
    """The ground floor stands back behind square white columns."""
    lobby = ribbon(b, 1.465, 5.6, 5.3, recess=0.05, bar=0.04, frame=(190, 194, 194), glass=(40, 48, 54), mirror=0.15, blinds=0.0, level=0.035, use=OFFICE, seed=0.6)
    back = 3.4
    white = dict(color=WHITE, mat=PAINT)
    for side, w in s.faces(U0, V0, U1, V1).items():
        i = s.faces(U0 + back, V0 + back, U1 - back, V1 - back)[side]
        i.wall(b, 0, i.length, -3.5, 0.9, color=(136, 134, 130), mat=STONE)
        i.wall(b, 0, i.length, 0.9, 6.4, part=lobby, rows=1, color=(200, 204, 204), mat=PAINT)
        if side == "S":  # the annex stands before it
            continue
        n = COUNT[side]
        m = margin(w, n)
        foot = {"N": 0.6, "E": -1.2, "W": -0.8}[side]
        w.boxes(b, [(0, w.length, -3.5, foot, -back, -0.4)], skip="B", back=True, color=(152, 150, 146), mat=STONE)
        x = np.clip(m + np.arange(0, n + 1, 4) * BAY, 0.47, w.length - 0.47)
        w.boxes(b, [(q - 0.47, q + 0.47, -3.5, 6.4, -1.0, -0.06) for q in x], skip="BT", back=True, **white)
    under = s.polygon((U0, V0), (U1, V0), (U1, V1), (U0, V1))
    b.prism(under, s.y(6.38), s.y(6.4), bottom=True, top=False, color=(214, 218, 218), mat=PAINT, ao=0.5)
    # Two flags on Madison Avenue.
    for u, look in ((3.2, {}), (6.4, dict(stripes=((196, 30, 46),), canton=(196, 30, 46)))):
        p = s.f(u, 23.6)
        b.tube([(p[0], s.y(0.6), -p[1]), (p[0], s.y(15.0), -p[1])], [0.09, 0.05], sides=6, color=(206, 208, 208), mat=PAINT)
        flag(fine, p, s.y(14.8), w=2.7, h=1.7, heading=0.5, **look)
        b.lathe([(0.0, 0), (0.13, 0.13), (0, 0.26)], center=(p[0], s.y(15.0), -p[1]), sides=8, color=(200, 170, 90), mat=METAL)


def annex(b, fine, s):
    """The low hall towards Monroe Avenue, taller at the back because the street falls away."""
    tall = ribbon(b, 1.5, 7.6, 7.8, recess=0.05, bar=0.03, frame=SHADE, glass=(16, 20, 26), mirror=0.18, blinds=0.0, use=OFFICE, seed=0.31)
    upper = ribbon(b, 1.5, 3.2, 3.1, recess=0.05, bar=0.03, frame=SHADE, glass=(16, 20, 26), mirror=0.18, blinds=0.1, use=OFFICE, seed=0.32)
    door = b.glazing(bay=2.5, storey=3.4, w=2.4, h=3.2, recess=0.6, mull=(1.2, 2.3), bar=0.06, frame=(40, 42, 44), glass=(30, 34, 38), blinds=0.0, level=0.03, use=SHOP, seed=0.33)
    white, stone = dict(color=WHITE, mat=PAINT), dict(color=(198, 194, 186), mat=STONE)
    u0, v0, u1, v1 = ANNEX
    for side, w in s.faces(u0, v0, u1, v1).items():
        if side == "N":
            w.wall(b, 0, w.length, -2.0, 14.0, **white)
            continue
        n = 30 if side == "S" else 32
        w.wall(b, 0, w.length, -4.5, 0.9, **stone)
        w.wall(b, 0, w.length, 0.9, 8.5, part=tall, cols=n / 2, rows=1, **white)
        w.wall(b, 0, w.length, 8.5, 9.9, d=0.06, **white)
        w.wall(b, 0, w.length, 9.9, 13.1, part=upper, cols=n / 2, rows=1, **white)
        w.boxes(b, [(-0.3, w.length + 0.3, 13.1, 14.1, -0.7, 0.3)], skip="", **white)
        w.boxes(b, [(q - 0.05, q + 0.05, 0.9, 13.1, 0, 0.3) for q in bays(n, w.length)], skip="BT", **white)
        w.boxes(b, [(-0.3, w.length + 0.3, 0.7, 0.95, 0, 0.3)], skip="", **white)
        if side == "S":
            w.boxes(b, [(1.3, 10.3, -4.0, 0.2, 0.02, 0.04)], color=(28, 28, 30), ao=0.4)
            w.wall(b, 20.7, 30.7, -3.6, -0.2, d=0.05, part=door, cols=4, rows=1, color=(60, 60, 62), mat=PAINT)
            w.boxes(b, [(20.3, 31.1, -0.2, 0.1, 0, 1.6)], skip="", color=(44, 46, 48), mat=PAINT)
    well = shapely.Polygon(s.ring((-4.5, -46.0), (8.5, -46.0), (8.5, -32.0), (-4.5, -32.0)))
    b.prism(s.polygon((u0, v0), (u1, v0), (u1, v1), (u0, v1)).difference(well), s.y(13.98), s.y(14.0), color=(170, 164, 154), mat=MATTE)
    b.prism(well, s.y(9.98), s.y(10.0), color=(128, 122, 112), mat=MATTE, ao=0.6)
    for w in s.faces(-4.5, -46.0, 8.5, -32.0).values():
        p, r = w.plan(w.length), w.plan(0)
        b.wall((p[0], -p[1]), (r[0], -r[1]), s.y(10.0), s.y(14.0), part=upper, rows=1, color=(196, 200, 200), mat=PAINT, ao=0.7)
        w.boxes(b, [(-0.3, w.length + 0.3, 14.0, 14.35, -0.3, 0.3)], skip="B", color=(120, 122, 122), mat=PAINT)
    paving = shapely.Polygon(s.ring((-14.0, -60.0), (18.5, -60.0), (18.5, -24.0), (-14.0, -24.0))).difference(well.buffer(0.4))
    b.prism(paving, s.y(14.0), s.y(14.06), color=(186, 180, 168), mat=CONCRETE)
    for u, v in ((18.8, -27.5), (18.6, -33.5), (18.7, -42.0), (18.9, -51.0), (-10.5, -34.0)):
        s.box(fine, u - 0.9, v - 0.7, u + 0.9, v + 0.7, 14.3, 15.3, color=(150, 156, 156), mat=PAINT)
    # Two storeys of glass over the alley.
    s.face((-28.6, -46.8), (-28.6, -50.2)).wall(b, 0, 3.4, 5.2, 14.0, **white)
    for a, c in (((-28.6, -50.2), (u0, -50.2)), ((u0, -46.8), (-28.6, -46.8))):
        w = s.face(a, c)
        w.wall(b, 0, w.length, 5.5, 13.4, part=upper, cols=3, rows=2, **white)
        w.boxes(b, [(0, w.length, 5.2, 5.6, -0.1, 0.12), (0, w.length, 9.2, 9.7, 0, 0.12), (0, w.length, 13.3, 14.0, -0.1, 0.12)], skip="", **white)
    b.prism(s.polygon((-28.6, -50.2), (u0, -50.2), (u0, -46.8), (-28.6, -46.8)), s.y(13.9), s.y(14.0), color=(170, 164, 154))
    b.prism(s.polygon((-28.6, -50.2), (u0, -50.2), (u0, -46.8), (-28.6, -46.8)), s.y(5.2), s.y(5.21), bottom=True, top=False, color=(196, 200, 200), ao=0.4)


# Lit windows of the December pictures: row from the top -> first and last bay, counted from the left as seen from the street.
TREE = {2: (13, 14), 3: (12, 15), 4: (11, 16), 5: (10, 17), 6: (9, 18), 7: (8, 19), 8: (7, 20), 9: (6, 21), 10: (5, 22), 11: (4, 23), 12: (3, 24), 13: (2, 25), 14: (1, 26), 15: (12, 15), 16: (12, 15)}
BELL = {2: (10, 13), 3: (10, 13), 4: (8, 15), 5: (7, 16), 6: (6, 17), 7: (6, 17), 8: (6, 17), 9: (5, 18), 10: (5, 18), 11: (5, 18), 12: (4, 19), 13: (3, 20), 14: (0, 23), 15: (10, 13), 16: (10, 13)}
ICE, GREEN, RED = (150, 205, 255), (24, 190, 96), (236, 34, 30)


def december(origin):
    """A tube at the head of every window on the two sides that face the streets, and the light it sheds below itself."""
    b = MeshBuilder("first_horizon_december")
    s = Site("fhorizon", origin)
    f = s.faces(U0, V0, U1, V1)
    for side, picture, tint in (("N", TREE, GREEN), ("E", BELL, RED)):
        w, n = f[side], COUNT[side]
        m = margin(w, n)
        for k in range(ROWS):
            a, c = picture.get(k + 1, (99, -1))
            i = np.arange(n)
            on = (i >= a) & (i <= c)
            head = ROW(k) + 1.2
            for pick, color in ((on, tint), (~on, ICE)):
                x = m + i[pick] * BAY
                if not len(x):
                    continue
                w.boxes(b, [(q + 0.09, q + BAY - 0.09, head - 0.13, head - 0.01, 0.0, 0.05) for q in x], skip="BLRT", color=color, mat=LAMP, light=1.6)
                for q in x:  # falls off within half a metre
                    p = [w.pts(q + 0.04, head - 0.72, 0.03), w.pts(q + BAY - 0.04, head - 0.72, 0.03), w.pts(q + BAY - 0.04, head - 0.13, 0.03), w.pts(q + 0.04, head - 0.13, 0.03)]
                    b.add(p, np.tile(w.out, (4, 1)), [(0, 1, 2), (0, 2, 3)], color=np.array(color) * 0.25, mat=LAMP, light=[0.0002, 0.0002, 0.09, 0.09])
            for j in range(0, n + 1, 4):  # the wide uprights catch it over the whole window
                color = tint if a <= min(j, n - 1) <= c else ICE
                q = m + j * BAY
                p = [w.pts(q - 0.1, head - 2.3, 0.17), w.pts(q + 0.1, head - 2.3, 0.17), w.pts(q + 0.1, head, 0.17), w.pts(q - 0.1, head, 0.17)]
                b.add(p, np.tile(w.out, (4, 1)), [(0, 1, 2), (0, 2, 3)], color=0.6 * np.array(color) + 90, mat=PAINT, light=[0.002, 0.002, 0.05, 0.05])
    return b


def build(b, fine, origin):
    s = Site("fhorizon", origin)
    s.start(b, fine)
    shaft(b, fine, s)
    ring(b, fine, s)
    base(b, fine, s)
    annex(b, fine, s)
    u0, v0, u1, v1 = ANNEX
    low, high = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], [(U0, V0), (U1, V0), (U1, V1), (U0, V1)]
    detail = "1964, Walk C. Jones Jr., 25 floors. Headquarters of First Horizon Bank, founded in Memphis in 1864. For decades lights in its windows have drawn a tree and a bell in December."
    places = [s.place("First Horizon Building", detail, high, 103.5), s.place("First Horizon annex", "Three glazed floors around a light court, behind the bank's tower.", low, 14.2, base=-4.0, key="fhorizon_annex")]
    return places, [s.world.ring(*high), s.world.ring(*low)]
