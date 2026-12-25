"""50 North Front, 1985, long the Raymond James Tower: a granite pavilion, ribbon windows on the bevelled river side, three
steps down to the south, and a crown of four pediments under a pointed roof with a spire. Dark since the bank left in 2024.
"""
import numpy as np
import shapely

from arch import equipment
from mesh_format import CONCRETE, CORRUGATED, GLASS, MATTE, METAL, OFFICE, PAINT, SHOP, STONE

from .parts import Site, bays, beacon, deck, grid, middles, parapet

GRANITE, PALE, DARK = (152, 125, 110), (186, 158, 142), (112, 92, 82)
PANE, STEEL = (30, 38, 50), (52, 60, 70)
STOREY, TOPROW = 3.82, 73.98  # window rows; the middle of the highest one, half a storey under the first terrace
PARAPET = 86.2
ROW = lambda k: TOPROW - k * STOREY
U0, U1, V0, V1 = -25.4, 20.4, -26.35, 20.35
VP = 0.9  # south wall of the pavilion
EDGES = (-8.25, -17.5, V0)  # outer edges of the three terraces, from the raw returns of the 2017 survey
STEPS = ((VP, PARAPET, 75.95), (EDGES[0], 76.8, 68.3), (EDGES[1], 69.2, 60.7))  # wall at v, its top, the roof before it
BEVEL = ((U0, 0.7), (-0.8, V0))


def windows(b):
    kw = dict(frame=(70, 66, 64), glass=PANE, mirror=0.3, blinds=0.04, level=0.0, use=OFFICE)
    return {
        "punched": b.glazing(bay=3.1, storey=STOREY, w=2.2, h=1.85, recess=0.32, mull=(0, 0), bar=0.05, seed=0.21, **kw),
        "tall": b.glazing(bay=6.35, storey=7.9, w=5.3, h=5.7, recess=0.35, mull=(2.65, 2.85), bar=0.09, seed=0.27, **kw),
        "ribbon": b.glazing(bay=1.55, storey=STOREY, w=1.52, h=2.0, recess=0.02, mull=(0, 0), bar=0.03, seed=0.29, **kw),
        "slot": b.glazing(bay=3.13, storey=7.9, w=1.5, h=5.7, recess=0.35, mull=(0, 2.85), bar=0.06, seed=0.28, **kw),
        "strip": b.glazing(bay=1.5, storey=1.75, w=1.46, h=1.71, recess=0.02, bar=0.035, seed=0.33, **(kw | dict(frame=(96, 102, 108), mirror=0.45))),
        "base": b.glazing(bay=6.2, storey=4.4, w=5.2, h=3.0, recess=0.5, mull=(1.3, 0), bar=0.05, seed=0.35, **kw),
        "door": b.glazing(bay=3.1, storey=4.6, w=2.6, h=3.8, lift=-0.2, recess=0.6, mull=(1.3, 1.9), bar=0.05, seed=0.36, **kw),
    }


def field(b, fine, w, part, s0, s1, n, k0, k1):
    """Punched windows in n bays between s0 and s1, rows k0 to k1 counted down from the top, with their pale sills."""
    z0, z1 = ROW(k1) - STOREY / 2, ROW(k0) + STOREY / 2
    w.wall(b, s0, s1, z0, z1, part=part, cols=n, rows=k1 - k0 + 1, color=GRANITE, mat=CONCRETE)
    s, z = grid(middles(np.linspace(s0, s1, n + 1)), [ROW(k) - 0.925 for k in range(k0, k1 + 1)])
    w.moulds(fine, s - 1.15, s + 1.15, z, [(0, -0.14), (0.09, -0.14), (0.09, -0.02), (-0.28, 0.03)], ends=False, color=PALE)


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
    m = 0.55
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
    tops = ((1.4, cut[0], 0, 76.8), (cut[0], cut[1], 2, 69.2), (cut[1], w.length, 4, 61.5))
    foot = ROW(16) - STOREY / 2
    for s0, s1, k0, top in tops:
        rows = 17 - k0
        n = max(1, round((s1 - s0) / 1.55))
        w.wall(b, s0, s1, foot, ROW(k0) + STOREY / 2, d=-0.35, part=g["ribbon"], cols=n, rows=rows, color=DARK)
        z = np.array([ROW(k) - STOREY + 1.0 for k in range(k0, 16)] + [foot - 1.2])
        w.boxes(b, [(s0, s1, a, a + (1.835 if i < len(z) - 1 else 2.2), -0.35, 0) for i, a in enumerate(z)], skip="LR", color=GRANITE, mat=CONCRETE)
        w.moulds(b, np.full(len(z), s0), np.full(len(z), s1), z + 1.835, [(0.0, -0.42), (0.02, -0.40), (-0.33, 0.0)], ends=False, color=PALE)
        # The top band leans back into the terrace.
        w.moulds(b, s0, s1, ROW(k0) + 1.0, [(-0.35, 0), (0, 0), (0, top - ROW(k0) - 2.1), (-0.85, top - ROW(k0) - 1.0), (-1.6, top - ROW(k0) - 1.0)], color=GRANITE, mat=CONCRETE)
        w.moulds(b, s0 + 0.4, s1 - 0.4, ROW(k0) + 1.0, [(0.02, top - ROW(k0) - 2.05), (-0.78, top - ROW(k0) - 1.02)], ends=False, color=PALE)
        below = foot if s1 == w.length else dict((t[1], t[3]) for t in ((None, cut[0], None, 69.2), (None, cut[1], None, 61.5)))[s1]
        w.boxes(b, [(s1 - 0.7, s1, below - 0.1, top - 0.4, -0.4, 0.04)], skip="B", color=GRANITE, mat=CONCRETE)
    w.wall(b, -0.6, 1.4, 0, 76.8, d=-1.1, color=(34, 36, 40), mat=GLASS)
    w.boxes(b, [(0.55, 1.4, ROW(k) - STOREY + 1.0, ROW(k) - STOREY + 2.835, -1.1, -0.1) for k in range(16)], skip="R", color=GRANITE, mat=CONCRETE)
    w.boxes(b, [(1.38, 1.42, 0, 76.8, -1.1, -0.3)], skip="FRTB", color=DARK)
    w.text(b, "RAYMOND JAMES", 12.65, ROW(3) + 1.0 + 0.32, 1.1, d=0.02, font="playfair-display", weight=700, spacing=0.05, depth=0.12, color=(244, 244, 242), side=(180, 180, 180), mat=PAINT)
    # The bevel stands on wide braces over the forecourt.
    hi, lo = foot - 1.2, 1.2
    w.wall(b, 1.4, w.length, -1.5, hi, d=-4.2, color=(48, 50, 54), mat=GLASS)
    w.boxes(b, [(1.4, w.length, hi - 0.05, hi, -4.2, 0)], skip="FLRT", color=DARK, ao=0.4)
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
        f.wall(b, 0, f.length, roof, lo, part=g["strip"], cols=n, rows=3, color=STEEL)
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
        ring = [(line(v), v), (line(v_next), v_next), (U1, v_next), (U1, v)]
        deck(b, s, ring, roof - 0.1, color=(158, 148, 138))
        # The outer edge of each terrace is raised a step.
        s.box(b, line(v_next) + 2.3, v_next + 0.05, U1 - 0.05, v_next + 2.3, roof - 0.2, roof + 0.85, color=(168, 158, 148), mat=CONCRETE)


def crown(b, fine, s):
    u0, v0, u1, v1 = 1.5, 0.9, 20.7, 20.1  # fitted to the raw returns, like the slope of the roof
    cu, cv, half = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2
    g = 6.85  # half the width of a pediment front; the corners beyond are cut off and glazed
    for side, w in s.faces(u0, v0, u1, v1).items():
        m = w.length / 2
        # Lower stage: pilasters, two sunk panels on each side of a dark louvre.
        plain(b, w, 0, w.length, 86.1, 92.0, d=-0.25)
        edges = [(-m, -m + 0.45), (-m + 3.05, -m + 3.65), (-3.6, -3.0), (3.0, 3.6), (m - 3.65, m - 3.05), (m - 0.45, m)]
        w.boxes(b, [(m + a, m + c, 86.1, 91.8, -0.25, 0.0) for a, c in edges], color=GRANITE, mat=CONCRETE)
        w.boxes(b, [(0, w.length, 91.8, 92.5, -0.6, 0.06)], skip="", color=GRANITE, mat=CONCRETE)
        w.boxes(b, [(m - 3.0, m + 3.0, 86.3, 91.8, -0.25, -0.12)], color=(44, 50, 54), mat=MATTE)
        w.moulds(fine, np.full(22, m - 3.0), np.full(22, m + 3.0), 86.4 + np.arange(22) * 0.245, [(-0.12, 0), (0.0, 0.03), (0.0, 0.07), (-0.12, 0.2)], ends=False, color=(66, 74, 80), mat=METAL)
        # Upper stage: four open squares and a pediment with a round medallion.
        gable = shapely.union_all([shapely.box(-g, 92.5, g, 96.95), shapely.box(-3.55, 96.95, 3.55, 97.5), shapely.Polygon([(-3.1, 97.45), (3.1, 97.45), (0, 99.7)])])
        holes = [shapely.box(x - 1.15, 92.7, x + 1.15, 95.5) for x in (-4.8, -1.6, 1.6, 4.8)]
        w.plate(b, gable.difference(shapely.union_all(holes)), -0.7, 0.0, at=((m, 0),), color=GRANITE, mat=CONCRETE)
        w.plate(b, shapely.Point(0, 97.5).buffer(1.2, quad_segs=6).difference(shapely.Point(0, 97.5).buffer(1.08, quad_segs=6)), 0.0, 0.05, at=((m, 0),), color=DARK)
        w.plate(b, shapely.Point(0, 97.5).buffer(1.08, quad_segs=6), 0.0, 0.03, at=((m, 0),), color=(160, 134, 118), mat=CONCRETE)
        w.boxes(fine, [(m - g, m + g, 95.7, 95.83, 0, 0.06), (m - g, m + g, 96.8, 96.95, 0, 0.1)], color=DARK)
        w.boxes(b, [(m + q - 0.1, m + q + 0.1, 92.5, 95.75, -0.65, -0.45) for q in (-5.0, 5.0)], color=(96, 98, 100))
        for q in (-4.8, 4.8):  # the frame of the roof shows through the openings
            fine.beam(w.pts(m + q - 1.1, 92.75, -1.6), w.pts(m + q + 1.1, 95.45, -1.6), 0.12, 0.12, color=(150, 154, 156), mat=METAL)
            fine.beam(w.pts(m + q + 1.1, 92.75, -1.6), w.pts(m + q - 1.1, 95.45, -1.6), 0.12, 0.12, color=(150, 154, 156), mat=METAL)
    s.box(b, cu - 5.6, cv - 5.6, cu + 5.6, cv + 5.6, 92.4, 97.3, color=(58, 60, 62))
    deck(b, s, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], 92.51, color=(120, 112, 104))
    top, eave, hip = 0.95, 9.35, 7.1
    z0, z1, zt = 96.9, 98.75, 103.8
    sheet = dict(color=(150, 165, 176), mat=GLASS)
    rib = dict(color=(226, 228, 228), mat=PAINT)
    P = lambda x, y, z: s.at(cu + x, cv + y, z)
    turn = lambda x, y, k: [(x, y), (-y, x), (-x, -y), (y, -x)][k]
    for k in range(4):
        # One glazed roof plane between white ribs, the dark glass at its left corner, a louvre in the plane.
        ring = [(eave, -g), (eave, g), (hip, hip), (top, top), (top, -top), (hip, -hip)]
        zs = (z0, z0, z1, zt, zt, z1)
        b.flat([P(*turn(x, y, k), z) for (x, y), z in zip(ring, zs)], [(0, 1, 2, 3, 4, 5)], **sheet)
        b.beam(P(*turn(hip, hip, k), z1), P(*turn(top, top, k), zt), 0.3, 0.3, **rib)
        a, c = turn(half + 0.02, g, k), turn(g, half + 0.02, k)
        glass = dict(color=(56, 64, 74), mat=GLASS)
        b.flat([P(*a, 92.45), P(*c, 92.45), P(*c, z0), P(*a, z0)], [(0, 1, 2, 3)], **glass)
        b.flat([P(*a, z0), P(*c, z0), P(*turn(hip, hip, k), z1)], [(0, 1, 2)], **glass)
        for t in (0.33, 0.67):
            p = (a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t)
            fine.beam(P(*p, 92.45), P(*p, z0), 0.07, 0.07, up=(1, 0, 0), color=(120, 124, 128), mat=METAL)
        slope = lambda z: eave - (z - z0) * (eave - top) / (zt - z0)
        lo, hi = 98.15, 101.7
        b.flat([P(*turn(slope(lo) + 0.12, -2.85, k), lo), P(*turn(slope(lo) + 0.12, 2.85, k), lo), P(*turn(slope(hi) + 0.12, 2.85, k), hi), P(*turn(slope(hi) + 0.12, -2.85, k), hi)], [(0, 1, 2, 3)], color=(78, 88, 96), mat=PAINT)
        for z in np.arange(lo + 0.2, hi, 0.36):
            fine.beam(P(*turn(slope(z) + 0.16, -2.85, k), z), P(*turn(slope(z) + 0.16, 2.85, k), z), 0.12, 0.05, color=(112, 122, 130), mat=METAL)
        for y in (-6.2, -4.4, 0.0, 4.4, 6.2):
            zt2 = z0 + (eave - abs(y)) * (zt - z0) / (eave - top) if abs(y) > top else zt
            b.beam(P(*turn(eave, y, k), z0 + 0.06), P(*turn(max(abs(y), top), y, k), min(zt, zt2) + 0.06), 0.14, 0.14, **rib)
        q = turn(half - 0.42, half - 0.42, k)
        s.box(b, cu + q[0] - 0.42, cv + q[1] - 0.42, cu + q[0] + 0.42, cv + q[1] + 0.42, 92.45, 97.0, color=GRANITE, mat=CONCRETE)
        beacon(b, P(*q, 0), s.y(97.0), r=0.18)
    b.lathe([(1.35, 103.6), (0.8, 104.35), (0.62, 104.35), (0.62, 105.0), (0.44, 105.05)], center=P(0, 0, 0), sides=12, color=(226, 228, 228), mat=PAINT)
    b.tube([P(0, 0, 104.9), P(0, 0, 107.0)], [0.44, 0.40], sides=8, caps=False, color=(92, 100, 108), mat=METAL)
    b.tube([P(0, 0, 107.0), P(0, 0, 113.2)], [0.40, 0.30], sides=8, caps=False, color=(168, 172, 172), mat=METAL)
    b.tube([P(0, 0, 113.2), P(0, 0, 123.0)], [0.30, 0.05], sides=8, caps=False, color=(84, 92, 100), mat=METAL)
    beacon(b, P(0, 0, 0), s.y(122.8), r=0.2)


def base(b, fine, s, g):
    foot = ROW(16) - STOREY / 2
    glass = dict(color=(120, 98, 86), mat=CONCRETE)
    for a, c, n in (((U0, V1), (U0, VP), 3), ((U1, V1), (U0, V1), 7), ((U1, V0), (U1, V1), 7), ((BEVEL[1][0], V0), (U1, V0), 3)):
        w = s.face(a, c)
        w.wall(b, 0, w.length, -1.5, 0.5, d=0.05, color=DARK, mat=STONE)
        w.wall(b, 0, w.length, 0.4, 5.0, part=g["door"], cols=n * 2, rows=1, **glass)
        w.wall(b, 0, w.length, 5.0, foot, part=g["base"], cols=n, rows=1, color=GRANITE, mat=CONCRETE)
        w.boxes(b, [(0, w.length, 4.9, 5.25, 0, 0.18), (0, w.length, foot - 0.2, foot + 0.1, 0, 0.14)], color=PALE, mat=CONCRETE)
    # The bridge over Court Avenue's alley to the Riverview garage, and a low covered walk on the east side.
    br = dict(color=(150, 126, 110), mat=CONCRETE)
    e, w = s.face((20.0, V1), (20.0, 40.4)), s.face((15.2, 40.4), (15.2, V1))
    for q in (e, w):
        q.wall(b, 0, q.length, 5.6, 6.7, **br)
        q.wall(b, 0, q.length, 6.7, 9.3, part=g["ribbon"], cols=13, rows=1, color=DARK)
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
    s.box(b, -10.5, 3.6, -4.6, 15.5, 84.1, 86.6, color=(176, 168, 158), mat=CORRUGATED)
    equipment(fine, s.rect(-24.5, 1.5, -11, 20), s.y(84.18), seed=21, density=2.0, big=False)
    ring = [(U0, 0.7), (-0.8, V0), (U1, V0), (U1, V1), (U0, V1)]
    detail = "1985, 21 stories. Offices of the brokers Morgan Keegan, later Raymond James, whose name is still on it. Empty since 2024."
    return [s.place("50 North Front", detail, ring, 105.0)], [s.world.ring(*ring)]
