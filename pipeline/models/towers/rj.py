"""50 North Front, 1985, long the Raymond James Tower: a granite pavilion, ribbon windows on the bevelled river side, three
steps down to the south, and a crown of four pediments under a pointed roof with a spire. Dark since the bank left in 2024.
"""
import numpy as np
import shapely
import shapely.affinity

from mesh_format import CONCRETE, GLASS, MATTE, METAL, MIRROR, OFFICE, PAINT, STONE

from .parts import Site, beacon, deck, grid, middles, parapet, ribbon

GRANITE, PALE, SILL, DARK = (136, 113, 102), (168, 145, 132), (151, 130, 118), (100, 83, 75)
PANE, STEEL = (17, 20, 26), (52, 60, 70)
STOREY, TOPROW = 3.82, 73.98  # window rows; the middle of the highest one, half a storey under the first terrace
PARAPET = 86.2
ROW = lambda k: TOPROW - k * STOREY
U0, U1, V0, V1 = -25.4, 20.4, -26.35, 20.35
VP = 0.9  # south wall of the pavilion
EDGES = (-8.25, -17.5, V0)  # outer edges of the three terraces, from the raw returns of the 2017 survey
# What lies white on the open frame of the crown: for each side rows of (distance from the axis, left end, right end) down the
# slope, and a tone. River side from the photograph of February 2026, the others from the aerial image of June 2025.
SCRAPS = {
    0: [([(5.6, -4.3, -3.0), (6.95, -4.3, -3.0)], 1.0)],
    1: [([(6.1, 4.8, 6.1), (8.3, 4.8, 6.4)], 0.92)],
    2: [([(0.7, -0.62, -0.1), (1.92, -1.92, -0.72), (3.1, -3.08, -0.95)], 1.0), ([(0.7, 0.12, 0.45), (1.92, 0.42, 1.15), (3.1, 0.8, 1.68)], 1.0),
        ([(0.7, -0.06, 0.1), (1.92, -0.3, 0.38), (3.1, -0.68, 0.76)], 0.9),
        ([(3.14, -3.13, -3.0), (3.75, -3.72, -3.35), (4.78, -4.76, -3.9), (5.45, -5.42, -4.3), (6.15, -6.13, -4.64)], 1.0),
        ([(3.2, 3.0, 3.1), (4.0, 3.0, 3.24), (4.72, 3.0, 3.56), (5.5, 3.0, 4.1), (6.15, 3.0, 4.78)], 1.0),
        ([(6.3, -5.95, -4.57), (7.1, -6.0, -4.5)], 1.0), ([(6.3, 3.1, 4.02), (7.9, 3.12, 4.0)], 1.0), ([(6.3, 4.35, 6.2), (6.8, 4.37, 6.17)], 0.93),
        ([(6.95, 4.38, 6.15), (7.85, 4.4, 6.1)], 0.93)],
}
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


def litter(b, w, m):
    """What stood behind the four openings towards the river in February 2026: torn lining, boards, a brace; the last is empty."""
    kw = dict(color=(214, 209, 206), mat=PAINT)
    for i, z in enumerate((95.12, 94.5, 93.88, 93.26)):
        j = 0.12 * (-1) ** i
        for x0, x1, h in ((-5.62, -4.8, j), (-4.72, -4.12, -j), (-4.05, -3.45, j)):
            b.beam(w.pts(m + x0, z, -0.2), w.pts(m + x1, z + h, -0.2), 0.06, 0.27, **kw)
    b.beam(w.pts(m - 3.5, 94.7, -0.15), w.pts(m - 4.7, 92.75, -0.15), 0.06, 0.26, **kw)
    w.boxes(b, [(m - 2.62, m - 1.42, z0, z1, -0.28, -0.22) for z0, z1 in ((95.0, 95.42), (94.36, 94.8), (93.72, 94.14), (92.7, 93.3))], **kw)
    w.boxes(b, [(m - 1.28, m - 0.5, 93.65, 95.42, -0.24, -0.18)], color=(236, 238, 244), mat=PAINT)
    w.boxes(b, [(m - 1.3, m - 0.5, 92.85, 93.4, -0.24, -0.18)], color=(112, 116, 150), mat=PAINT)
    w.boxes(b, [(m + 0.4, m + 2.7, 92.6, 95.45, -1.35, -1.3)], color=(60, 64, 74), mat=MATTE)
    w.boxes(b, [(m + 0.5, m + 2.35, 95.02, 95.42, -0.3, -0.2)], **kw)
    b.beam(w.pts(m + 1.75, 93.35, -0.3), w.pts(m + 2.5, 92.68, -0.3), 0.12, 0.12, **kw)


def tent(b, fine, P, g, box):
    """The pointed roof: a white steel frame, open since its panels went, over the dark of the plant room; a louvre in every slope.

    P gives a place from metres off the axis and a height; g is half the width of a front, box half the side of the glass box.
    """
    low, top, ring, mid = 96.9, 0.6, 3.1, 3.0  # ring and mid: upper edge of the louvres and half their width
    slope = lambda x: low + (9.35 - x) * 0.821
    eave, hip = slope(box), slope(g)
    turn = lambda x, y, k: [(x, y), (-y, x), (-x, -y), (y, -x)][k]
    rib, shade = dict(color=(222, 226, 228), mat=PAINT), dict(color=(62, 54, 46), mat=MATTE, ao=0.7)

    def sheet(q, sharp=0, **kw):
        """One flat pane; glass gets a sheet of its own to be a hair out of true. `sharp` is its number."""
        q = np.array(q)
        n = np.cross(q[1] - q[0], q[2] - q[0])
        uv = np.array([(0.2, 0.3), (1.4, 0.3), (1.4, 2.9), (0.2, 2.9)] if len(q) == 4 else [(0, 0)] * len(q)) + (6.4 * sharp, 0)
        b.add(q, np.tile(n / np.linalg.norm(n), (len(q), 1)), [(0, i, i + 1) for i in range(1, len(q) - 1)], uv=uv, **kw)

    for k in range(4):
        at = lambda x, y, z: P(*turn(x, y, k), z)
        on = lambda x, y, lift=0.0: at(x, y, slope(x) + lift)
        out = np.cross(np.subtract(on(5, 1), on(5, 0)), np.subtract(on(4, 0), on(5, 0)))
        out *= np.sign(out[1]) / np.linalg.norm(out)
        broad = 1.0 if k == 2 else 1.3  # the beams look wider in the aerial image than from the river
        bar = lambda p, q, wide, deep=0.18, lift=0.0: b.beam(on(*p, lift), on(*q, lift), wide * broad, deep, **rib)
        # The dark behind the frame, far enough back for the bars to throw shadows on it.
        for q in ([(ring, -ring), (ring, ring), (top, top), (top, -top)], [(box, -ring), (box, ring), (ring, ring), (ring, -ring)]):
            sheet([on(x, y, -0.45) for x, y in q], **shade)
        for y in (-1, 1):
            q = [(box, ring * y), (box, g * y), (g, g * y), (ring, ring * y)][::y]
            sheet([on(*c, -0.45) for c in q], **shade)
            bar((ring, mid * y), (8.45, mid * y), 0.3)
            bar((g, 6.38 * y), (8.45, 6.38 * y), 0.26)
            for x in (6.18, 7.25):
                bar((x, mid * y), (x, min(x, g) * y), 0.24)
        bar((g + 0.05, g + 0.05), (top, top), 0.45 / broad, 0.24)
        bar((ring, -ring), (ring, ring), 0.3)
        bar((8.45, -g), (8.45, g), 0.26)
        if k == 2:
            bar((6.2, -4.07), (7.9, -4.07), 0.16)
            bar((7.2, -4.05), (7.2, -mid), 0.16)
        else:
            bar((top, 0), (ring, 0), 0.26)
            for y in (0.95, 1.8) if k == 0 else ():
                bar((y + 0.3, y), (ring, y), 0.2)
            for x in (1.2, 2.0) if k == 1 else ():
                bar((x, 0.2 - x), (x, x - 0.2), 0.3)
        for rows, tone in SCRAPS.get(k, ()):
            q = np.array([on(x, y, 0.13) for x, *ends in rows for y in ends])
            tri = [t for i in range(0, len(q) - 2, 2) for t in ((i, i + 2, i + 3), (i, i + 3, i + 1))]
            if np.dot(np.cross(q[2] - q[0], q[3] - q[0]), out) < 0:
                tri = [t[::-1] for t in tri]
            b.add(q, np.tile(out, (len(q), 1)), tri, uv=np.zeros((len(q), 2)), color=np.array((232, 235, 236)) * tone, mat=PAINT)
        # A dark band under the slope, dark cheeks at its ends, and glass round the corner of the box.
        glass = dict(color=(84, 91, 101), mat=MIRROR)
        sheet([at(box, -g, low), at(box, g, low), at(box, g, eave), at(box, -g, eave)], k * 5, **glass)
        sheet([at(box, g, low), at(g, g, low), at(g, g, hip), at(box, g, eave)], k * 5 + 1, **glass)
        sheet([at(g, -g, low), at(box, -g, low), at(box, -g, eave), at(g, -g, hip)], k * 5 + 2, **glass)
        sheet([at(box, g, 92.5), at(box, box, 92.5), at(box, box, low), at(box, g, low)], k * 5 + 3, **glass)
        cut = g
        if k == 1:  # the corner nearest the Riverview garage has lost two of its three panes towards the river
            cut = box - 0.85
            sheet([at(cut, box - 0.3, 92.5), at(g, box - 0.3, 92.5), at(g, box - 0.3, low), at(cut, box - 0.3, low)], color=(27, 32, 43), mat=MATTE, ao=0.5)
            b.beam(at(cut, box, 92.5), at(cut, box, low), 0.12, 0.12, up=(1, 0, 0), color=(120, 124, 128), mat=METAL)
        sheet([at(box, box, 92.5), at(cut, box, 92.5), at(cut, box, low), at(box, box, low)], k * 5 + 4, **glass)
        b.flat([at(g, g, low + 0.01), at(box, g, low + 0.01), at(box, box, low + 0.01), at(g, box, low + 0.01)], [(0, 1, 2, 3)], color=(160, 170, 176), mat=PAINT)
        b.beam(at(box, box, 92.5), at(box, box, low + 0.05), 0.14, 0.14, up=(1, 0, 0), color=(120, 124, 128), mat=METAL)
        for x, y in ((box, 7.5), (7.5, box)):
            fine.beam(at(x, y, 92.5), at(x, y, low), 0.07, 0.07, up=(1, 0, 0), color=(120, 124, 128), mat=METAL)
        # The louvre in the middle of the slope.
        a, c = 9.35 - (101.9 - low) / 0.821, 9.35 - (97.75 - low) / 0.821
        b.flat([on(c, -2.95, 0.08), on(c, 2.95, 0.08), on(a, 2.95, 0.08), on(a, -2.95, 0.08)], [(0, 1, 2, 3)], color=(72, 79, 87), mat=PAINT)
        for x in np.arange(a + 0.2, c, 0.44):
            fine.beam(on(x, -2.8, 0.13), on(x, 2.8, 0.13), 0.12, 0.05, color=(96, 104, 112), mat=METAL)
        if k in (1, 3):
            bar((ring, 0), (8.4, 0), 0.2, 0.1, 0.12)


def crown(b, fine, s):
    """A dark box with blunt corners behind four granite fronts, under a pointed roof that ends at the fronts.

    Box, slopes and ledges follow the raw returns of 2017, the fronts a photograph from the west squared up on them. The white
    panels of the roof are gone: the aerial image of June 2025, squared up on the four slopes, shows the bare white frame.
    """
    u0, v0, u1, v1 = 1.5, 0.9, 20.7, 20.1
    cu, cv, half = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2
    g, box = 6.5, 8.55  # half the width of a front, half the side of the glass box
    granite = dict(color=GRANITE, mat=CONCRETE)
    white = dict(color=(222, 224, 222), mat=PAINT)
    disc = shapely.Point(0, 97.43).buffer(1.16, quad_segs=6)
    outer = [shapely.box(-g, 92.5, -3.46, 96.95).difference(shapely.box(-5.68, 92.65, -3.4, 95.43))]
    outer.append(shapely.affinity.scale(outer[0], -1, 1, origin=(0, 0)))
    middle = shapely.union_all([shapely.box(-3.46, 92.5, 3.46, 97.67), shapely.Polygon([(-2.7, 97.6), (2.7, 97.6), (0, 99.62)])])
    holes = [shapely.box(-2.64, 92.65, -0.44, 95.43), shapely.box(0.44, 92.65, 2.64, 95.43), disc]
    ring = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        w = s.face(p, q)
        m = w.length / 2
        # Lower stage: pilasters, two sunk panels on each side of a dark louvre.
        edges = [(0, m - 8.9), (m - 6.4, m - 5.75), (m - 3.4, m - 2.72), (m + 2.72, m + 3.4), (m + 5.75, m + 6.4), (m + 8.9, w.length)]
        spans = [(m - 8.9, m - 6.4), (m - 5.75, m - 3.4), (m + 3.4, m + 5.75), (m + 6.4, m + 8.9)]
        w.sunk(b, fine, spans, 86.1, 91.9, -0.25, lean=0.8, shade=0.7, **granite)
        w.boxes(b, [(*q, 91.52, 91.9, -0.25, -0.244) for q in spans], skip="BLRT", color=(52, 40, 35), mat=CONCRETE)  # the ledge's shade
        w.boxes(b, [(a, c, 86.1, 91.95, -0.25, 0.0) for a, c in edges], **granite)
        w.boxes(b, [(0, w.length, 91.9, 92.5, -1.05, 0.06)], skip="", **granite)
        w.boxes(b, [(m - 2.72, m + 2.72, 86.1, 91.9, -0.25, -0.12)], color=(39, 44, 51), mat=MATTE)
        w.moulds(fine, np.full(22, m - 2.72), np.full(22, m + 2.72), 86.4 + np.arange(22) * 0.245, [(-0.12, 0), (0.0, 0.03), (0.0, 0.07), (-0.12, 0.2)], ends=False, color=(66, 74, 80), mat=METAL)
        # Upper stage: four open squares, over the middle pair a pediment with a round field sunk into it.
        for part in outer:
            w.plate(b, part, -1.05, 0.0, at=((m, 0),), **granite)
        w.plate(b, middle.difference(shapely.union_all(holes)), -0.75, 0.05, at=((m, 0),), **granite)
        w.plate(b, disc, -0.26, -0.19, at=((m, 0),), color=(160, 134, 118), mat=CONCRETE)
        s.face(q, p).plate(b, middle.intersection(shapely.box(-4, 96.9, 4, 100)), 0.74, 0.75, at=((m, 0),), **granite)
        w.boxes(fine, [(m - 0.015, m + 0.015, 92.5, 99.7, 0.05, 0.06), *[(m + q - 0.015, m + q + 0.015, 86.1, 97.6, 0.05, 0.065) for q in (-3.05, 3.05)]], color=DARK)
        w.boxes(b, [(m - 0.03, m + 0.03, 99.55, 100.35, -0.38, -0.32)], skip="B", color=(96, 98, 100))
        # White steel of the roof frame shows through the openings.
        bars = [((-2.6, 95.4), (-0.5, 92.7)), ((0.5, 95.4), (2.6, 92.7)), ((0.5, 92.7), (2.6, 95.4)), ((0.4, 95.0), (2.7, 95.0)), ((-4.3, 92.6), (-4.3, 95.5)), ((5.0, 92.6), (5.0, 95.5))]
        if p[0] == u0 and q[0] == u0:
            litter(b, w, m)
            continue
        for (a, za), (c, zc) in bars:
            b.beam(w.pts(m + a, za, -1.45), w.pts(m + c, zc, -1.45), 0.13, 0.13, **white)
    s.box(b, cu - 7.4, cv - 7.4, cu + 7.4, cv + 7.4, 92.4, 96.85, color=(58, 60, 62), ao=0.7)
    deck(b, s, ring, 92.51, color=(120, 112, 104))
    P = lambda x, y, z: s.at(cu + x, cv + y, z)
    tent(b, fine, P, g, box)
    steel = dict(color=(92, 100, 110), mat=METAL)
    # The spire stands on a white ball. Its girth at nine heights was measured in the photograph of February 2026.
    a = np.linspace(-np.pi / 2, np.pi / 2, 8)
    b.lathe([(0.62 * np.cos(q), 104.75 + 0.62 * np.sin(q)) for q in a], center=P(0, 0, 0), sides=14, smooth=True, color=(224, 227, 228), mat=PAINT)
    b.tube([P(0, 0, 105.2), P(0, 0, 107.0)], [0.46, 0.45], sides=10, caps=False, **steel)
    b.tube([P(0, 0, 107.0), P(0, 0, 113.2)], [0.44, 0.34], sides=10, caps=False, color=(114, 119, 121), mat=PAINT)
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
    # The glazed bridge over Jefferson Avenue to the Riverview garage, and a low covered walk on the east side.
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
    deck(b, s, plan, 84.18, color=(208, 205, 199))
    parapet(b, s, plan, 84.18, PARAPET - 84.18, color=GRANITE, coping=PALE)
    # White cooling units on a platform before the crown: places and heights from the returns of 2011 and 2017, and there in the
    # photograph of 2026, where only their upper halves with the fans look over the parapet.
    white, grey = dict(color=(228, 230, 228), mat=PAINT), dict(color=(150, 150, 146), mat=PAINT)
    for u0, v0, u1, v1, top, look in ((-8.7, 12.2, -5.3, 15.1, 86.95, white), (-8.7, 7.0, -5.0, 9.6, 86.95, white), (-8.6, 5.1, -7.4, 6.6, 86.6, white),
                                      (-8.5, 3.0, -4.9, 4.9, 86.6, grey), (-8.5, 9.95, -5.5, 12.2, 85.7, grey), (-11.0, 3.0, -9.6, 6.8, 85.5, grey), (-1.4, 1.7, 0.0, 5.5, 86.15, grey)):
        s.box(b, u0, v0, u1, v1, 84.7, top, skip=(), **look)
    for v, off in ((8.3, 0.65), (13.65, 0.72)):
        for u, r in ((-7.95, 0.62), (-6.15, 0.62)):
            for dv in (-off, off):
                b.lathe([(r, 0), (r, 0.3), (r - 0.1, 0.3), (r - 0.1, 0.12), (0, 0.12)], center=s.at(u, v + dv, 86.95), sides=10, color=(214, 216, 214), mat=PAINT)
    for u in (-10.6, -4.2):
        fine.beam(s.at(u, 2.9, 84.8), s.at(u, 19.2, 84.8), 0.2, 0.2, color=(128, 128, 124), mat=PAINT)
    for v in (2.9, 6.9, 10.9, 15.2, 19.2):
        fine.beam(s.at(-10.6, v, 84.8), s.at(-4.2, v, 84.8), 0.2, 0.2, color=(128, 128, 124), mat=PAINT)
    # Condensers and small boxes towards the river, and a low cover, as the survey of 2017 has them.
    for u0, v0, u1, v1, top in ((-24.1, 8.7, -21.5, 10.4, 85.45), (-24.1, 6.1, -20.6, 7.5, 85.5), (-24.1, 3.4, -20.2, 4.8, 85.5)):
        s.box(b, u0, v0, u1, v1, 84.35, top, skip=(), color=(158, 159, 156), mat=PAINT)
        for u in (u0 + 0.15, u1 - 0.3):
            s.box(fine, u, v0 + 0.05, u + 0.15, v1 - 0.05, 84.18, 84.35, color=(92, 92, 90), mat=PAINT)
        for u in np.arange(u0 + 0.7, u1 - 0.4, 1.25):
            fine.lathe([(0.5, 0), (0.5, 0.08), (0.42, 0.08), (0.42, 0.02), (0, 0.02)], center=s.at(u, (v0 + v1) / 2, top), sides=12, color=(112, 113, 112), mat=PAINT)
    for u0, v0, u1, v1, top in ((-19.1, 9.0, -18.1, 10.3, 84.9), (-18.7, 6.5, -18.0, 7.4, 85.0), (-19.1, 3.4, -18.1, 4.1, 85.0), (-14.8, 5.7, -12.9, 7.3, 84.75)):
        s.box(b, u0, v0, u1, v1, 84.1, top, color=(196, 196, 190), mat=PAINT)
    s.box(b, -1.6, 8.45, -0.7, 9.5, 84.1, 87.45, color=(190, 144, 118), mat=PAINT)
    s.box(b, -1.6, 8.45, -0.7, 9.5, 87.45, 88.6, color=(156, 108, 80), mat=PAINT)
    b.tube([s.at(-1.0, 10.1, 84.2), s.at(-1.0, 10.1, 87.8)], 0.06, sides=5, color=(226, 228, 226), mat=PAINT)
    ring = [(U0, 0.7), (-0.8, V0), (U1, V0), (U1, V1), (U0, V1)]
    detail = "1985, 21 stories. Offices of the brokers Morgan Keegan, later Raymond James, whose name is still on it. Empty since 2024."
    return [s.place("50 North Front", detail, ring, 105.0)], [s.world.ring(*ring)]
