"""50 North Front, 1985, long the Raymond James Tower: a granite pavilion, ribbon windows on the bevelled river side, three
steps down to the south, and a crown of four pediments under a pointed roof with a spire. Dark since the bank left in 2024.
"""
import numpy as np
import shapely
import shapely.affinity

from arch import equipment
from mesh_format import CONCRETE, CORRUGATED, GLASS, MATTE, METAL, MIRROR, OFFICE, PAINT, STONE

from .parts import Site, beacon, deck, dish, grid, middles, parapet, ribbon

GRANITE, PALE, SILL, DARK = (136, 113, 102), (168, 145, 132), (151, 130, 118), (100, 83, 75)
PANE, STEEL = (17, 20, 26), (52, 60, 70)
STOREY, TOPROW = 3.82, 73.98  # window rows; the middle of the highest one, half a storey under the first terrace
PARAPET = 86.2
ROW = lambda k: TOPROW - k * STOREY
U0, U1, V0, V1 = -25.4, 20.4, -26.35, 20.35
VP = 0.9  # south wall of the pavilion
EDGES = (-8.25, -17.5, V0)  # outer edges of the three terraces, from the raw returns of the 2017 survey
STEPS = ((VP, PARAPET, 75.95), (EDGES[0], 76.8, 68.3), (EDGES[1], 69.2, 60.7))  # wall at v, its top, the roof before it
BEVEL = ((U0, 0.7), (-0.8, V0))
START = 1.7  # where the ribbons begin, beyond the slot


def windows(b):
    kw = dict(frame=(70, 66, 64), glass=PANE, blinds=0.04, level=0.0, use=OFFICE)
    return {
        "punched": b.glazing(bay=3.1, storey=STOREY, w=2.08, h=1.8, recess=0.32, mull=(0, 0), bar=0.05, seed=0.21, **kw),
        "tall": b.glazing(bay=6.35, storey=7.9, w=5.3, h=5.7, recess=0.35, mull=(2.65, 2.85), bar=0.09, seed=0.27, **(kw | dict(blinds=0.0))),
        "ribbon": ribbon(b, 1.55, STOREY, 2.0, panes=4, recess=0.02, bar=0.03, seed=0.29, **kw),
        "slot": b.glazing(bay=3.13, storey=7.9, w=1.5, h=5.7, recess=0.35, mull=(0, 2.85), bar=0.06, seed=0.28, **kw),
        "lobby": ribbon(b, 1.53, 4.6, 4.45, across=1.2, recess=0.03, bar=0.05, seed=0.31, **kw),
        "strip": ribbon(b, 1.5, 1.75, 1.71, recess=0.02, bar=0.035, seed=0.33, **(kw | dict(frame=(96, 102, 108), mirror=0.2))),
        "base": b.glazing(bay=6.2, storey=4.4, w=5.2, h=3.0, recess=0.5, mull=(1.3, 0), bar=0.05, seed=0.35, **kw),
        "door": b.glazing(bay=3.1, storey=4.6, w=2.6, h=3.8, lift=-0.2, recess=0.6, mull=(1.3, 1.9), bar=0.05, seed=0.36, **kw),
    }


def field(b, fine, w, part, s0, s1, n, k0, k1):
    """Punched windows in n bays between s0 and s1, rows k0 to k1 counted down from the top, with their pale sills."""
    z0, z1 = ROW(k1) - STOREY / 2, ROW(k0) + STOREY / 2
    w.wall(b, s0, s1, z0, z1, part=part, cols=n, rows=k1 - k0 + 1, color=GRANITE, mat=CONCRETE)
    s, z = grid(middles(np.linspace(s0, s1, n + 1)), [ROW(k) - 0.925 for k in range(k0, k1 + 1)])
    w.moulds(b, s - 1.05, s + 1.05, z, [(0, -0.24), (0.04, -0.24), (0.04, -0.03), (-0.3, 0.03)], ends=False, color=PALE)


def plain(b, w, s0, s1, z0, z1, **kw):
    w.wall(b, s0, s1, z0, z1, **(dict(color=GRANITE, mat=CONCRETE) | kw))


def pavilion_top(b, fine, w, part, s0, s1, n):
    """Three storeys of glass in wide bays, a blank frieze and the parapet."""
    z0 = ROW(0) + STOREY / 2
    w.wall(b, s0, s1, z0, z0 + 7.9, part=part, cols=n, rows=1, color=GRANITE, mat=CONCRETE)
    plain(b, w, s0, s1, z0 + 7.9, PARAPET)
    w.boxes(b, [(s0, s1, PARAPET - 0.3, PARAPET, 0, 0.1)], color=DARK)
    joints = np.linspace(s0, s1, (2 * n if n < 6 else n) + 1)[1:-1]  # the frieze is of panels about three metres wide
    w.boxes(fine, [(x - 0.03, x + 0.03, z0 + 7.95, PARAPET - 0.3, 0, 0.012) for x in joints], skip="TB", color=(96, 76, 66), mat=CONCRETE)


def shaft(b, fine, s, g):
    foot = ROW(16) - STOREY / 2
    w = s.face((U0, V1), (U0, VP))  # the river front of the pavilion
    m = (w.length - 6 * 3.086) / 2
    for a, c in ((0, m), (w.length - m, w.length)):
        plain(b, w, a, c, foot, ROW(0) + STOREY / 2)
    field(b, fine, w, g["punched"], m, w.length - m, 6, 0, 16)
    pavilion_top(b, fine, w, g["tall"], 0, w.length, 3)

    n = s.face((U1, V1), (U0, V1))
    m = (n.length - 14 * 3.13) / 2
    for a, c in ((0, m), (n.length - m, n.length)):
        plain(b, n, a, c, foot, ROW(0) + STOREY / 2)
    field(b, fine, n, g["punched"], m, n.length - m, 14, 0, 16)
    pavilion_top(b, fine, n, g["slot"], 0, n.length, 15)
    n.text(b, "RAYMOND JAMES", n.length - 9.5, 83.75, 1.4, d=0.02, font="playfair-display", weight=700, spacing=0.05, depth=0.12, color=(214, 214, 212), mat=PAINT)

    e = s.face((U1, V0), (U1, V1))
    at = lambda v: v - V0
    m, bay = 0.8, (e.length - 1.6) / 15
    edge = lambda i: m + i * bay
    for a, c in ((0, m), (e.length - m, e.length)):
        plain(b, e, a, c, foot, ROW(4) + STOREY / 2)
    field(b, fine, e, g["punched"], m, e.length - m, 15, 4, 16)
    z = ROW(4) + STOREY / 2
    plain(b, e, 0, at(EDGES[1]), z, 61.5)
    plain(b, e, at(EDGES[1]), edge(4), z, 69.2)
    field(b, fine, e, g["punched"], edge(4), edge(15), 11, 2, 3)
    plain(b, e, edge(15), e.length, z, ROW(0) + STOREY / 2)
    z = ROW(2) + STOREY / 2
    plain(b, e, edge(4), at(EDGES[0]), z, 69.2)
    plain(b, e, at(EDGES[0]), edge(7), z, 76.8)
    field(b, fine, e, g["punched"], edge(7), edge(15), 8, 0, 1)
    z = ROW(0) + STOREY / 2
    plain(b, e, edge(7), at(VP), z, 76.8)
    pavilion_top(b, fine, e, g["tall"], at(VP), e.length, 3)

    f = s.face((BEVEL[1][0], V0), (U1, V0))
    m = (f.length - 6 * 3.13) / 2
    for a, c in ((0, m), (f.length - m, f.length)):
        plain(b, f, a, c, foot, ROW(4) + STOREY / 2)
    field(b, fine, f, g["punched"], m, f.length - m, 6, 4, 16)
    plain(b, f, 0, f.length, ROW(4) + STOREY / 2, 61.5)


def bevel(b, fine, s, g):
    """The slanting river face: granite and glass in level ribbons, with a dark slot where it leaves the pavilion."""
    w = s.face(*BEVEL)
    cut = [w.length * (0.7 - v) / (0.7 - V0) for v in EDGES]
    tops = ((START, cut[0], 0, 76.8), (cut[0], cut[1], 2, 69.2), (cut[1], w.length, 4, 61.5))
    foot = ROW(16) - STOREY / 2
    for s0, s1, k0, top in tops:
        rows = 17 - k0
        n = max(1, round((s1 - s0) / 1.55))
        w.wall(b, s0, s1, foot, ROW(k0) + STOREY / 2, d=-0.35, part=g["ribbon"], cols=n / 4, rows=rows, color=DARK)
        # Each band is a granite body between a pale bevelled sill and a pale strip that lies back a little.
        z = np.array([ROW(k) - STOREY + 1.0 for k in range(k0, 16)] + [foot - 1.2])
        sill = z + np.where(z > foot, 1.5, 1.865)
        w.boxes(b, [(s0, s1, a + 0.42, c, -0.35, 0) for a, c in zip(z, sill)], skip="LRT", color=GRANITE, mat=CONCRETE)
        w.boxes(b, [(s0, s1, a, a + 0.42, -0.35, -0.09) for a in z], skip="LRT", color=SILL, mat=CONCRETE)
        w.moulds(b, np.full(len(z), s0), np.full(len(z), s1), sill, [(0.0, 0.0), (-0.34, 0.335)], ends=False, color=SILL, mat=CONCRETE)
        # The top band leans back into the terrace.
        w.moulds(b, s0, s1, ROW(k0) + 1.0, [(-0.35, 0), (0, 0), (0, top - ROW(k0) - 2.1), (-0.85, top - ROW(k0) - 1.0), (-1.6, top - ROW(k0) - 1.0), (-1.6, top - ROW(k0) - 2.0)], color=GRANITE, mat=CONCRETE)
        w.moulds(b, s0 + 0.4, s1 - 0.4, ROW(k0) + 1.0, [(0.02, top - ROW(k0) - 2.05), (-0.78, top - ROW(k0) - 1.02)], ends=False, color=SILL)
        below = foot if s1 == w.length else dict((t[1], t[3]) for t in ((None, cut[0], None, 69.2), (None, cut[1], None, 61.5)))[s1]
        w.boxes(b, [(s1 - 0.7, s1, below - 0.1, top - 0.4, -0.4, 0.04)], skip="B", color=GRANITE, mat=CONCRETE)
    # The slot: dark glass, the ends of the pavilion's bands standing into it, a slim post along the ribbons.
    hi = foot - 1.2
    w.wall(b, -0.15, START, hi, 76.8, d=-1.1, color=(34, 36, 40), mat=GLASS)
    w.boxes(b, [(-0.17, -0.15, -1.5, 76.8, -4.2, -0.14)], skip="LTB", color=GRANITE, mat=CONCRETE)
    stub = [ROW(k) - STOREY + 1.0 for k in range(16)] + [hi]
    w.boxes(b, [(-0.15, 0.72, a, a + 1.835, -1.1, -0.2) for a in stub], skip="L", color=PALE, mat=CONCRETE)
    w.boxes(b, [(-0.1, 1.3, a + 0.52, a + 1.4, -1.1, -0.1) for a in stub], skip="L", color=(150, 127, 115), mat=CONCRETE)
    w.boxes(b, [(START, START + 0.06, hi, 76.7, -1.1, -0.33)], skip="B", color=DARK, mat=CONCRETE)
    w.boxes(b, [(START, START + 0.28, a, a + 1.835, -1.1, 0.012) for a in stub], skip="", color=PALE, mat=CONCRETE)
    w.text(b, "RAYMOND JAMES", 12.65, ROW(3) + 1.0 + 0.32, 1.1, d=0.02, font="playfair-display", weight=700, spacing=0.05, depth=0.12, color=(244, 244, 242), side=(180, 180, 180), mat=PAINT)
    # The bevel stands on wide braces over the forecourt.
    lo = 1.2
    w.wall(b, -0.15, w.length, -1.5, 0.5, d=-4.2, color=DARK, mat=STONE)
    w.wall(b, -0.15, w.length, 0.5, hi, d=-4.2, part=g["lobby"], cols=12, rows=2, color=DARK, mat=CONCRETE)
    w.boxes(b, [(w.length, w.length + 0.02, -1.5, hi, -4.2, 0.0)], skip="FRTB", color=GRANITE, mat=CONCRETE)
    w.boxes(b, [(-0.15, w.length, hi - 0.05, hi, -4.2, -0.1)], skip="FLRT", color=DARK, ao=0.4)
    zigzag = [(2.2, lo), (11.0, hi), (19.8, lo), (28.4, hi), (35.6, lo)]
    for p, q in zip(zigzag, zigzag[1:]):
        b.beam(w.pts(*p, -0.5), w.pts(*q, -0.5), 0.9, 1.0, up=tuple(w.out), color=GRANITE, mat=CONCRETE)
    w.boxes(b, [(x - 0.8, x + 0.8, -1.5, lo + 0.5, -1.0, 0.0) for x in (2.2, 19.8, 35.6)], color=GRANITE, mat=CONCRETE)


def steps(b, fine, s, g):
    """Terraces to the south; behind each a two-storey glass front with a sloping top."""
    line = lambda v: BEVEL[0][0] + (0.7 - v) * (BEVEL[1][0] - BEVEL[0][0]) / (0.7 - V0)
    for (v, top, roof), v_next in zip(STEPS, EDGES):
        a, c = line(v - 2.1) + 0.4, 18.8
        w = s.face((line(v) + 0.2, v), (U1, v))
        plain(b, w, 0, w.length, roof - 0.2, top)
        f = s.face((a, v - 2.1), (c, v - 2.1))
        n = round(f.length / 1.5)
        lo, hi = roof + 5.95, roof + 7.75
        f.wall(b, 0, f.length, roof, lo, part=g["strip"], cols=n / 2, rows=3, color=STEEL)
        q = [f.pts(0, lo), f.pts(f.length, lo), f.pts(f.length, hi, -2.08), f.pts(0, hi, -2.08)]
        nrm = np.cross(q[1] - q[0], q[2] - q[0])
        run = float(np.linalg.norm(q[2] - q[1]))
        b.add(q, np.tile(nrm / np.linalg.norm(nrm), (4, 1)), [(0, 1, 2), (0, 2, 3)], color=(74, 88, 100), mat=GLASS, uv=[(0, 0), (f.length, 0), (f.length, run), (0, run)])
        for x in np.linspace(0, f.length, n + 1):
            fine.beam(f.pts(x, lo, 0.03), f.pts(x, hi, -2.05), 0.05, 0.06, up=(0, 1, 0), color=(110, 116, 122), mat=METAL)
        for t in (0.0, 0.5, 1.0):
            fine.beam(f.pts(0, lo + (hi - lo) * t, 0.03 - 2.08 * t), f.pts(f.length, lo + (hi - lo) * t, 0.03 - 2.08 * t), 0.05, 0.06, color=(110, 116, 122), mat=METAL)
        end = s.face((a, v), (a, v - 2.1))
        b.flat([end.pts(0, roof), end.pts(2.1, roof), end.pts(2.1, lo), end.pts(0, hi)], [(0, 1, 2, 3)], color=(52, 62, 72), mat=GLASS)
        s.box(b, c, v - 2.1, U1, v + 0.05, roof - 0.2, top, color=GRANITE, mat=CONCRETE)
        # The roof ends under the leaning top band of the bevel.
        ring = [(line(v) + 1.6, v), (line(v_next) + 1.6, v_next), (U1, v_next), (U1, v)]
        deck(b, s, ring, roof - 0.1, color=(158, 148, 138))
        # The outer edge of each terrace is raised a step; the east side has a plain parapet.
        s.box(b, line(v_next) + 2.3, v_next + 0.01, U1 - 0.01, v_next + 2.3, roof - 0.2, roof + 0.85, color=(168, 158, 148), mat=CONCRETE)
        s.box(b, U1 - 0.35, v_next + 2.3, U1 - 0.01, v - 2.1, roof - 0.2, roof + 0.84, color=(150, 127, 115), mat=CONCRETE)


def crown(b, fine, s):
    """A dark box with blunt corners behind four granite fronts, under a pointed roof of white panels that ends at the fronts.

    Box, slopes and ledges follow the raw returns of 2017, the fronts a photograph from the west squared up on them. In
    February 2026 the panels were gone from the northern slope and from half of the one towards the river, down to the frame.
    """
    u0, v0, u1, v1 = 1.5, 0.9, 20.7, 20.1
    cu, cv, half = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2
    g, box = 6.5, 8.55  # half the width of a front, half the side of the glass box
    granite = dict(color=GRANITE, mat=CONCRETE)
    white = dict(color=(222, 224, 222), mat=PAINT)
    disc = shapely.Point(0, 97.43).buffer(1.16, quad_segs=6)
    outer = [shapely.box(-g, 92.5, -3.46, 96.95).difference(shapely.box(-5.68, 92.65, -3.4, 95.43))]
    outer.append(shapely.affinity.scale(outer[0], -1, 1, origin=(0, 0)))
    middle = shapely.union_all([shapely.box(-3.46, 92.5, 3.46, 97.67), shapely.Polygon([(-2.7, 97.6), (2.7, 97.6), (0, 99.75)])])
    holes = [shapely.box(-2.64, 92.65, -0.44, 95.43), shapely.box(0.44, 92.65, 2.64, 95.43), disc]
    ring = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        w = s.face(p, q)
        m = w.length / 2
        # Lower stage: pilasters, two sunk panels on each side of a dark louvre.
        edges = [(0, m - 8.9), (m - 6.4, m - 5.75), (m - 3.4, m - 2.72), (m + 2.72, m + 3.4), (m + 5.75, m + 6.4), (m + 8.9, w.length)]
        spans = [(m - 8.9, m - 6.4), (m - 5.75, m - 3.4), (m + 3.4, m + 5.75), (m + 6.4, m + 8.9)]
        w.sunk(b, fine, spans, 86.1, 91.9, -0.25, lean=0.8, shade=0.7, **granite)
        w.boxes(b, [(*q, 91.45, 91.9, -0.25, -0.244) for q in spans], skip="BLRT", color=DARK, mat=CONCRETE)  # the ledge's shade
        w.boxes(b, [(a, c, 86.1, 91.95, -0.25, 0.0) for a, c in edges], **granite)
        w.boxes(b, [(0, w.length, 91.9, 92.5, -1.05, 0.06)], skip="", **granite)
        w.boxes(b, [(m - 2.72, m + 2.72, 86.1, 91.9, -0.25, -0.12)], color=(44, 50, 54), mat=MATTE)
        w.moulds(fine, np.full(22, m - 2.72), np.full(22, m + 2.72), 86.4 + np.arange(22) * 0.245, [(-0.12, 0), (0.0, 0.03), (0.0, 0.07), (-0.12, 0.2)], ends=False, color=(66, 74, 80), mat=METAL)
        # Upper stage: four open squares, over the middle pair a pediment with a round field sunk into it.
        for part in outer:
            w.plate(b, part, -1.05, 0.0, at=((m, 0),), **granite)
        w.plate(b, middle.difference(shapely.union_all(holes)), -0.75, 0.05, at=((m, 0),), **granite)
        w.plate(b, disc, -0.2, -0.13, at=((m, 0),), color=(160, 134, 118), mat=CONCRETE)
        s.face(q, p).plate(b, middle.intersection(shapely.box(-4, 96.9, 4, 100)), 0.74, 0.75, at=((m, 0),), **granite)
        w.boxes(fine, [(m - 0.015, m + 0.015, 92.5, 99.7, 0.05, 0.06), *[(m + q - 0.015, m + q + 0.015, 86.1, 97.6, 0.05, 0.065) for q in (-3.05, 3.05)]], color=DARK)
        w.boxes(b, [(m - 0.03, m + 0.03, 99.7, 100.35, -0.38, -0.32)], skip="B", color=(96, 98, 100))
        # White steel of the roof frame shows through the openings.
        bars = [((-2.6, 95.4), (-0.5, 92.7)), ((0.5, 95.4), (2.6, 92.7)), ((0.5, 92.7), (2.6, 95.4)), ((0.4, 95.0), (2.7, 95.0)), ((-4.3, 92.6), (-4.3, 95.5)), ((5.0, 92.6), (5.0, 95.5))]
        if p[0] == u0 and q[0] == u0:  # more of it to be seen where the roof above has lost its panels
            bars += [((x0, z), (x0 + 2.2, z)) for x0 in (-5.65, -2.6) for z in (93.2, 94.0, 94.8)] + [((x, 92.7), (x, 95.4)) for x in (-5.2, -3.8, -2.0, -1.1)]
        for (a, za), (c, zc) in bars:
            b.beam(w.pts(m + a, za, -1.45), w.pts(m + c, zc, -1.45), 0.13, 0.13, **white)
    s.box(b, cu - 7.4, cv - 7.4, cu + 7.4, cv + 7.4, 92.4, 96.85, color=(58, 60, 62))
    deck(b, s, ring, 92.51, color=(120, 112, 104))
    slope = lambda x: 96.9 + (9.35 - x) * 0.821
    low, top = 96.9, 0.6
    eave, hip, peak = slope(box), slope(g), slope(top)
    waist = 9.35 - (102.0 - 96.9) / 0.821  # the slope at the upper edge of the louvre
    P = lambda x, y, z: s.at(cu + x, cv + y, z)
    turn = lambda x, y, k: [(x, y), (-y, x), (-x, -y), (y, -x)][k]
    rib = dict(color=(212, 216, 218), mat=PAINT)

    def pane(q, uv, color, mat=MIRROR):
        """Coated glass, flat; its joints follow from uv."""
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[1]))
        b.add(q, np.tile(n / np.linalg.norm(n), (len(q), 1)), [(0, i, i + 1) for i in range(1, len(q) - 1)], uv=uv, color=color, mat=mat)

    for k in range(4):
        at = lambda x, y, z: P(*turn(x, y, k), z)
        # A slope in three fields, one above the louvre in its middle and one on each side of it.
        gone = {1: (-1, 1), 2: (-1,)}.get(k, ())  # north and river side: fields without panels
        for y in (-1, 0, 1):
            edge = [(waist, -waist), (waist, waist), (top, top), (top, -top)] if y == 0 else [(box, 0), (box, g), (g, g), (waist, waist), (waist, 0)]
            edge = [(x, q, slope(x)) for x, q in edge] if y >= 0 else [(x, -q, slope(x)) for x, q in edge][::-1]
            sunk = 0.12 if y in gone and y else 0.0
            pane([at(x - sunk, q, z - sunk) for x, q, z in edge], [(q + 8, z - eave) for x, q, z in edge], (40, 45, 52) if sunk else (221, 225, 226), mat=PAINT)
            if y in gone and y:
                # What is left there: rafters up the slope and purlins across it.
                for q in (3.0, 4.2, 5.4, 6.4):
                    b.beam(at(box, y * q, eave), at(q, y * q, slope(q)), 0.17, 0.14, **rib)
                for z in (98.6, 99.9, 101.2):
                    x = 9.35 - (z - 96.9) / 0.821
                    b.beam(at(x, y * 3.0, z), at(x, y * min(x, g), z), 0.15, 0.12, **rib)
        if k == 2:
            # The lowest panels are missing on the other half as well.
            x = 9.35 - (98.5 - 96.9) / 0.821 + 0.03
            pane([at(box + 0.03, 3.0, eave), at(box + 0.03, g, eave), at(x, g, 98.5), at(x, 3.0, 98.5)], [(0, 0), (1, 0), (1, 1), (0, 1)], (150, 156, 160), mat=PAINT)
            for q in np.linspace(3.0, g, 5):
                b.beam(at(box + 0.05, q, low), at(x + 0.05, q, 98.5), 0.16, 0.12, **rib)
        for q in (3.9, 4.8, 5.7):  # joints of the panels
            for y in (-q, q):
                if np.sign(y) not in gone:
                    fine.beam(at(box, y, eave + 0.01), at(q, y, slope(q) + 0.01), 0.03, 0.02, color=(168, 174, 178), mat=PAINT)
        # A dark band under the slope and dark cheeks at its ends.
        for q in ([(box, -g, low), (box, g, low), (box, g, eave), (box, -g, eave)], [(box, g, low), (g, g, low), (g, g, hip), (box, g, eave)],
                  [(g, -g, low), (box, -g, low), (box, -g, eave), (g, -g, hip)], [(box, g, 92.5), (box, box, 92.5), (box, box, low), (box, g, low)],
                  [(box, box, 92.5), (g, box, 92.5), (g, box, low), (box, box, low)]):
            pane([at(*c) for c in q], [(0.8, 1.65)] * 4, (84, 91, 101))
        b.flat([at(g, g, low + 0.01), at(box, g, low + 0.01), at(box, box, low + 0.01), at(g, box, low + 0.01)], [(0, 1, 2, 3)], color=(96, 98, 100), mat=PAINT)
        b.beam(at(g, g, hip), at(top, top, peak), 0.18, 0.12, **rib)
        b.beam(at(box, -g, eave), at(box, g, eave), 0.12, 0.1, **rib)
        b.beam(at(box, box, 92.5), at(box, box, low + 0.05), 0.14, 0.14, up=(1, 0, 0), color=(120, 124, 128), mat=METAL)
        for x, y in ((box, 7.5), (7.5, box)):
            fine.beam(at(x, y, 92.5), at(x, y, low), 0.07, 0.07, up=(1, 0, 0), color=(120, 124, 128), mat=METAL)
        for y in (-g, g):
            b.beam(at(box, y, eave), at(g, y, hip), 0.12, 0.12, **rib)
        # A louvre in the middle of the slope.
        lo, hi = 97.75, 101.9
        on = lambda z: 9.35 - (z - 96.9) / 0.821 + 0.1
        b.flat([at(on(lo), -2.95, lo), at(on(lo), 2.95, lo), at(on(hi), 2.95, hi), at(on(hi), -2.95, hi)], [(0, 1, 2, 3)], color=(66, 72, 78), mat=PAINT)
        for z in np.arange(lo + 0.2, hi, 0.36):
            fine.beam(at(on(z) + 0.05, -2.95, z), at(on(z) + 0.05, 2.95, z), 0.12, 0.05, color=(92, 99, 106), mat=METAL)
        for y in (-2.95, 2.95):
            b.beam(at(box, y, eave + 0.05), at(abs(y), y, slope(abs(y)) + 0.05), 0.12, 0.1, **rib)
    steel = dict(color=(92, 100, 110), mat=METAL)
    # The spire stands on a white ball. Its girth at nine heights was measured in the photograph of February 2026.
    a = np.linspace(-np.pi / 2, np.pi / 2, 8)
    b.lathe([(0.62 * np.cos(q), 104.75 + 0.62 * np.sin(q)) for q in a], center=P(0, 0, 0), sides=14, smooth=True, color=(224, 227, 228), mat=PAINT)
    b.tube([P(0, 0, 105.2), P(0, 0, 107.0)], [0.46, 0.45], sides=10, caps=False, **steel)
    b.tube([P(0, 0, 107.0), P(0, 0, 113.2)], [0.44, 0.34], sides=10, caps=False, color=(150, 150, 146), mat=PAINT)
    b.tube([P(0, 0, 113.2), P(0, 0, 122.6)], [0.32, 0.05], sides=10, caps=False, color=(74, 81, 88), mat=METAL)
    # Red lamps where the dusk photograph of March 2022 shows them: two on the pediments, two on the river side of the roof.
    for u, v, y in ((u0 + 0.35, cv, 100.4), (u1 - 0.35, cv, 100.4), (U0 + 0.3, V1 - 0.3, PARAPET + 0.3), (U0 + 0.3, VP + 0.3, PARAPET + 0.3)):
        beacon(b, s, u, v, y)


def base(b, fine, s, g):
    foot = ROW(16) - STOREY / 2
    glass = dict(color=(120, 98, 86), mat=CONCRETE)
    for a, c, n, i, j in (((U0, V1), (U0, VP), 3, 1, 0), ((U1, V1), (U0, V1), 7, 1, 1), ((U1, V0), (U1, V1), 7, 1, 1), ((BEVEL[1][0], V0), (U1, V0), 3, 0, 1)):
        w = s.face(a, c)  # i and j: whether the bands go round the corner at its left and right end
        w.wall(b, -0.05 * i, w.length + 0.05 * j, -1.5, 0.5, d=0.05, color=DARK, mat=STONE)
        w.wall(b, 0, w.length, 0.4, 5.0, part=g["door"], cols=n * 2, rows=1, **glass)
        w.wall(b, 0, w.length, 5.0, foot, part=g["base"], cols=n, rows=1, color=GRANITE, mat=CONCRETE)
        w.boxes(b, [(-0.18 * i, w.length + 0.18 * j, 4.9, 5.25, 0, 0.18), (-0.14 * i, w.length + 0.14 * j, foot - 0.2, foot + 0.1, 0, 0.14)], skip="", color=PALE, mat=CONCRETE)
    # The bridge over Court Avenue's alley to the Riverview garage, and a low covered walk on the east side.
    br = dict(color=(150, 126, 110), mat=CONCRETE)
    e, w, n = s.face((20.0, V1), (20.0, 40.4)), s.face((15.2, 40.4), (15.2, V1)), s.face((20.0, 40.4), (15.2, 40.4))
    n.wall(b, 0, n.length, 5.6, 10.2, **br)
    for q in (e, w):
        q.wall(b, 0, q.length, 5.6, 6.7, **br)
        q.wall(b, 0, q.length, 6.7, 9.3, part=g["ribbon"], cols=13 / 4, rows=1, color=DARK)
        q.wall(b, 0, q.length, 9.3, 10.2, **br)
    s.box(b, 15.2, V1, 20.0, 40.4, 10.1, 10.2, skip=(), color=(150, 140, 130))
    s.box(b, 15.2, V1, 20.0, 40.4, 5.6, 5.62, skip=(), color=DARK)
    s.box(b, 20.5, -24.0, 26.2, 8.2, 4.7, 5.4, skip=(), color=(172, 160, 148), mat=CONCRETE)
    for v in np.linspace(-22.8, 7.0, 7):
        s.box(b, 25.0, v - 0.35, 25.7, v + 0.35, -2.0, 4.7, color=GRANITE, mat=CONCRETE)


def build(b, fine, origin):
    s = Site("rj", origin)
    s.start(b, fine)
    g = windows(b)
    shaft(b, fine, s, g)
    bevel(b, fine, s, g)
    steps(b, fine, s, g)
    crown(b, fine, s)
    base(b, fine, s, g)
    plan = [(U0, VP), (U1, VP), (U1, V1), (U0, V1)]
    deck(b, s, plan, 84.18, color=(150, 146, 138))
    parapet(b, s, plan, 84.18, PARAPET - 84.18, color=GRANITE, coping=PALE)
    s.box(b, -10.5, 3.6, -4.6, 15.5, 84.1, 86.55, color=(176, 168, 158), mat=CORRUGATED)
    s.box(b, -10.58, 3.52, -4.52, 15.58, 86.45, 86.6, color=(184, 178, 168), mat=PAINT)
    equipment(fine, s.rect(-24.5, 1.5, -11, 20), s.y(84.18), seed=21, density=2.0, big=False)
    # White dishes before the crown, as in the drone photograph; how far from the edge they stand is assumed.
    for v, top, r in ((12.7, 87.4, 0.8), (11.3, 87.3, 0.7), (7.2, 87.5, 0.85), (5.7, 87.2, 0.75), (4.1, 86.8, 0.5)):
        dish(b, s.at(-1.2, v, 84.2), s.at(-1.2, v, top), r, 0.7, sides=10)
    s.box(b, -1.6, 7.9, -0.7, 8.8, 84.2, 88.6, color=(168, 122, 96), mat=PAINT)
    b.tube([s.at(-1.0, 10.1, 84.2), s.at(-1.0, 10.1, 87.8)], 0.06, sides=5, color=(226, 228, 226), mat=PAINT)
    ring = [(U0, 0.7), (-0.8, V0), (U1, V0), (U1, V1), (U0, V1)]
    detail = "1985, 21 stories. Offices of the brokers Morgan Keegan, later Raymond James, whose name is still on it. Empty since 2024."
    return [s.place("50 North Front", detail, ring, 105.0)], [s.world.ring(*ring)]
