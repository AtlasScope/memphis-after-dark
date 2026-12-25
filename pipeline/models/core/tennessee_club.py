"""The Tennessee Club at Court Square and the Overall-Goodbar Building beside it.

Drawn after four photographs of 2014 and 2023 whose cameras were worked out from the survey, so that arches, oriels and
the ring of keyhole windows stand where they stand. All roofs follow the lidar.
"""
import numpy as np
import shapely

from .kit import *  # noqa: F403
from .site import rect

STONE_, SALMON, RED, DEEP = stone(206, 174, 128), stone(206, 146, 116), stone(162, 96, 78), stone(142, 95, 78)
STUCCO, GREY, CREAM = matte(214, 213, 204), matte(200, 193, 177), paint(228, 217, 190)
SHEET, CLAY = paint(192, 96, 78), brick(164, 84, 68)
BLOCKS = dict(course=0.37, wide=(0.6, 1.0), high=0.0, thin=0.0, lift=(0.05, 0.065, 0.085), inset=(0.025, 0.05), joint=0.01) | DEEP
GREEN, IRON = (60, 86, 82), (216, 213, 202)
LAW, PANELS = dict(frame=GREEN, use=OFFICE, blinds=0.42), paint(198, 186, 152)

TOWER, R = (5.5, -8.05), 3.35  # middle and radius of the round corner tower
DRUM, S = (2.15, 4.4), 7.12  # and of the ballroom


def _light(f, c, w, h0, h1, depth, lintel=0.58):
    """A window of the tower: a dressed lintel with a carved edge, a dark sill and green sashes set back in the stone."""
    if lintel:
        f.blocks([(c - w / 2 - 0.22, c + w / 2 + 0.22, h1, h1 + lintel - 0.1)], 0.07, -0.05, **SALMON)
        f.blocks([(c - w / 2 - 0.26, c + w / 2 + 0.26, h1 + lintel - 0.1, h1 + lintel)], 0.13, -0.05, **SALMON)
    f.blocks([(c - w / 2 - 0.1, c + w / 2 + 0.1, h0 - 0.19, h0)], 0.08, -0.05, **RED)
    f.pane(c - w / 2, c + w / 2, h0, h1, 0.015 - depth, (1, 2), bar=0.1, color=STONE_["color"], **LAW)


def _round(p, h0, h1, gaps):
    """Wall of the tower: its windows, one every 36 degrees, are flat facets, and the stone between them shades as one curve."""
    half = 9.6
    spot = lambda a: np.array([TOWER[0] + R * np.cos(a), TOWER[1] + R * np.sin(a)])
    for mid in range(-180, 180, 36):
        for a0, a1, holes in ((mid - half, mid + half, gaps.get(mid, ())), (mid + half, mid + 18, ()), (mid + 18, mid + 36 - half, ())):
            a0, a1 = np.radians((a0, a1))
            y = [h0, *[v for g in holes for v in g], h1]
            for y0, y1 in zip(y[::2], y[1::2]):
                p.b.add([up(spot(a0), y0), up(spot(a1), y0), up(spot(a1), y1), up(spot(a0), y1)], [(np.cos(a), 0, -np.sin(a)) for a in (a0, a1, a1, a0)],
                        [(0, 1, 2), (0, 2, 3)], uv=[(R * a + 12, h) for a, h in ((a0, y0), (a1, y0), (a1, y1), (a0, y1))], **STONE_)
            f = p.face(spot(a0), spot(a1))
            for y0, y1 in holes:
                f.hollow(0, f.L, y0, y1, 0.2, **STONE_)
                if mid == -144:  # in the shelter of the porch the opening is closed by a panelled shutter
                    SHUTTER.press(p.d, f, [f.L / 2], y0, -0.1)
                    f.blocks([(0, f.L, y0, y1)], -0.1, faces="f", **PANELS)
                    f.blocks([(-0.1, f.L + 0.1, y0 - 0.19, y0)], 0.08, -0.05, **RED)
                else:
                    _light(f, f.L / 2, f.L, y0, y1, 0.2, 0.58 if y1 < 13 else 0)
    arc, clear = lambda a: R * np.radians(a), []
    for mid, holes in gaps.items():
        s = arc(mid)
        for y0, y1 in holes:
            clear += [shapely.box(s - 0.58, y0, s + 0.58, y1), shapely.box(s - 0.67, y0 - 0.19, s + 0.67, y0), shapely.box(s - 0.83, y1, s + 0.83, y1 + 0.58)]
    clear += [shapely.box(arc(-182), 5.0, arc(-100), 5.4)]
    for a0, a1, y0, y1 in ((-182, 41, 1.9, 5.3), (-154, 41, 5.7, h1)):
        rough_stones(p.d, round_wall(TOWER, R), lay_stones(arc(a0), arc(a1), y0, y1, clear, int(y0), wide=(0.3, 0.62)), int(y0), (0.025, 0.035, 0.055), **STONE_)


def _foot(p):
    """Foot of the tower: a sloping course over dark blocks; towards the crossing a tablet, two stout columns, a cellar window."""
    b, d = p.b, p.d
    spot = lambda a, r: (TOWER[0] + r * np.cos(np.radians(a)), TOWER[1] + r * np.sin(np.radians(a)))
    cone(b, TOWER, [(R - 0.1, 1.4), (R + 0.17, 1.41), (R + 0.2, 1.5), (R + 0.01, 1.92)], 40, **DEEP)
    inner, outer = R - 0.06, R + 0.04
    marks = [-98, -88, -64, -43, -16]
    for i, (a0, a1) in enumerate(zip(marks, marks[1:])):
        f = p.face(spot(a0, inner), spot(a1, inner))
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, 1.44, ao=0.8, **DEEP)
        if i == 1:
            f.blocks([(0.03, f.L - 0.03, g - 0.4, 1.38)], 0.06, 0.0, faces="flrt", **matte(214, 208, 196))
            f.text("TENNESSEE CLUB", f.L / 2, 1.14, 0.075, 0.064, "cinzel", fine=True, color=(128, 118, 106), depth=0.003, mat=MATTE)
        if i == 3:
            f.blocks([(0.06, f.L - 0.06, g + 0.05, 1.38)], 0.05, 0.0, faces="flrt", **paint(*GREEN))
            f.blocks([(0.22, f.L - 0.3, g + 0.2, 1.22)], 0.06, 0.05, **matte(214, 212, 202))
    for a in (-59, -48):
        c = spot(a, R + 0.02)
        g = p.low(*c)
        shaft = [(0.24, g - 0.4), (0.24, g + 0.05), (0.2, g + 0.12), (0.19, 0.98), (0.22, 1.0), (0.22, 1.03), (0.19, 1.05)]
        turned(b, shaft, c[0], -c[1], 14, 0.0, 2 * np.pi, **SALMON)
        turned(b, [(0.19, 1.05), (0.24, 1.2), (0.3, 1.3)], c[0], -c[1], 16, 0.0, 2 * np.pi, flutes=0.3, **SALMON)
        cone(b, c, [(0.3, 1.3), (0.32, 1.31), (0.32, 1.42)], 14, **SALMON)
    p.face(spot(-16, inner), spot(-16, outer + 0.05)).wall(0, 0.15, -1.5, 1.44, **DEEP)
    p.face(spot(-98, outer + 0.05), spot(-98, inner)).wall(0, 0.15, -1.5, 1.44, **DEEP)
    for a0, a1 in ((-16, 45), (-185, -98)):
        turned(b, [(outer, -1.5), (outer, 1.44)], TOWER[0], -TOWER[1], 12, np.radians(-a1), np.radians(-a0), **DEEP)
        s = [outer * np.radians(a) for a in (a0, a1)]
        rough_stones(d, round_wall(TOWER, outer), lay_stones(*s, -0.1, 1.4, (), 5, 0.37, (0.6, 0.95), 0.0, 0.0), 5, (0.05, 0.065, 0.085), (0.025, 0.05), 0.01, **DEEP)


def _tower(p):
    """Rough stone below, a cornice of little arches, a balcony, eight keel-arched windows and a wide conical roof."""
    b, d = p.b, p.d
    w1, w2, w3 = (2.5, 5.0), (6.85, 9.2), (10.7, 13.2)
    _foot(p)
    _round(p, 1.8, 13.24, {0: [w1, w2], -36: [w1, w3], -72: [w1, w2], -108: [w1, w3], 36: [w3], -144: [w1]})
    turned(b, [(R + 0.07, 5.0), (R + 0.07, 5.36)], TOWER[0], -TOWER[1], 12, np.radians(100), np.radians(182), **SALMON)  # lintel course in the porch
    turned(b, [(R + 0.06, 13.24), (R + 0.06, 13.78)], TOWER[0], -TOWER[1], 80, 0.0, 2 * np.pi, flutes=0.2, **RED)
    cone(b, TOWER, [(R + 0.06, 13.78), (R + 0.16, 13.84), (R + 0.16, 13.98), (R + 0.24, 14.0), (R + 0.24, 14.36)], 40, **CREAM)
    for f in p.faces(ngon(TOWER, R + 0.58, 24)):  # scalloped arches under the balcony
        head = shapely.box(0, 14.42, f.L, 15.06).difference(shapely.union_all([arch_shape(f.L / 2, f.L * 0.62, 14.0, 14.84, f.L * 0.2, 6), arch_shape(f.L / 2, f.L * 0.3, 14.0, 14.93, 0.1, 4)]))
        f.sheet(head, 0.0, -0.36, **CREAM)
        f.studs([0.0], 0.26, 14.12, 14.5, -0.04, -0.4, fine=False, **CREAM)
        f.studs(f.row(0.24), 0.12, 14.08, 14.3, -0.24, -0.4, **tone(CREAM, 0.95))
    cone(b, TOWER, [(R + 0.24, 14.36), (R + 0.24, 15.02), (R + 0.58, 15.04)], 40, ao=0.6, **tone(CREAM, 0.9))
    cone(b, TOWER, [(R + 0.58, 15.06), (R + 0.66, 15.07), (R + 0.66, 15.34)], 40, **SALMON)
    cone(b, TOWER, [(R + 0.66, 15.34), (0.5, 15.36)], 40, **matte(150, 140, 126))
    rail = ngon(TOWER, R + 0.6, 24)
    railing(d, [(*q, 15.34) for q in rail + rail[:1]], 0.86, 1.05, "bars", IRON)
    for f in p.faces(ngon(TOWER, 2.92, 12, np.pi / 12)):
        f.wall(0, f.L, 15.3, 17.8, **GREY)
        KEEL.press(b, f, [f.L / 2], 15.42, 0.02, 1.04)
    cone(b, TOWER, [(2.88, 17.72), (3.9, 17.98)], 40, ao=0.62, **CREAM)
    cone(b, TOWER, [(3.9, 17.98), (3.97, 18.0), (3.97, 18.26)], 40, **CREAM)
    cone(b, TOWER, [(4.02, 18.24), (2.1, 20.0), (0.14, 21.95)], 40, **SHEET)
    cone(b, TOWER, [(0.3, 21.75), (0.34, 21.98), (0.0, 22.35)], 12, **SHEET)
    at = lambda r, h, a: up((TOWER[0] + r * np.cos(a), TOWER[1] + r * np.sin(a)), h)
    for a in np.arange(24) * np.pi / 12:
        d.tube([at(4.02, 18.27, a), at(2.1, 20.03, a), at(0.2, 21.95, a)], 0.03, sides=3, caps=False, **tone(SHEET, 0.9))
    for a in np.arange(12) * np.pi / 6:
        d.beam(at(2.9, 17.68, a), at(3.8, 17.9, a), 0.16, 0.14, caps=True, **CREAM)


def _hood(f, m, wide, top, y0, y1, out):
    """Clay tiled roof over a window: falls from y1 at the wall to y0, `out` metres in front; a green gutter and brackets."""
    b, d = f.b, f.d
    a, c = (m - wide / 2, y0, out), (m + wide / 2, y0, out)
    e, g = (m - top / 2, y1, 0.0), (m + top / 2, y1, 0.0)
    quads(b, [[f.at(*q) for q in (a, c, g, e)]], **CLAY)
    b.flat([f.at(m - wide / 2, y0, 0.0), f.at(*a), f.at(*e)], [(0, 1, 2)], **CLAY)
    b.flat([f.at(*c), f.at(m + wide / 2, y0, 0.0), f.at(*g)], [(0, 1, 2)], **CLAY)
    f.blocks([(m - wide / 2 - 0.05, m + wide / 2 + 0.05, y0 - 0.16, y0 + 0.02)], out + 0.06, 0.0, faces="flrtb", **paint(*GREEN))
    n = int(wide / 0.26)
    for k in range(n + 1):  # rolls of the tiles
        s = m - wide / 2 + wide * k / n
        reach = min(1.0, (top / 2 - abs(s - m) + (wide - top) / 2) / max((wide - top) / 2, 1e-3))
        if reach > 0.08:
            d.tube([f.at(s, y0 + 0.03, out), f.at(s, y0 + (y1 - y0) * reach + 0.03, out * (1 - reach))], 0.06, sides=4, caps=False, **tone(CLAY, 1.12 if k % 2 else 0.98))


def _court_side(p):
    """West section on Court Avenue: planter, two tiled hoods, the great horseshoe window, battlements and the belvedere."""
    b, d = p.b, p.d
    A = p.face((-6.35, -10.9), (-1.25, -10.9))
    L, m = A.L, A.L / 2
    y = 12.1
    eye = shapely.Point(m, y).buffer(1.36, quad_segs=9).intersection(shapely.box(0, 10.62, L, 20))
    bay, front = shapely.box(m - 1.35, 6.9, m + 1.35, 9.55), shapely.box(m - 1.75, 2.45, m + 1.75, 5.3)
    A.wall(0, L, A.lowest(0, L) - 1, 1.75, 0.08, **DEEP)
    A.cut([eye, bay, front], 1.75, 14.0, 0.42, reveal=STONE_, **STONE_)
    A.rubble(1.8, 14.0, [shapely.Point(m, y).buffer(2.07), shapely.box(m - 1.6, 9.5, m + 1.6, 10.62), bay.buffer(0.02), shapely.box(m - 1.9, 5.3, m + 1.9, 6.9), front.buffer(0.22)], seed=7, **STONE_)
    A.rubble(-0.1, 1.72, (), out=0.08, seed=8, **BLOCKS)
    # The ring of red stones, plain inside and with keys outside, closed by the balcony.
    ring = shapely.Point(m, y).buffer(2.06, quad_segs=12).difference(shapely.Point(m, y).buffer(1.36, quad_segs=9)).intersection(shapely.box(0, 10.62, L, 20))
    A.sheet(ring, 0.1, 0.0, **RED)
    KEYS.press(d, A, m, y, 0.1)
    A.pane(m - 1.36, m + 1.36, 10.62, 13.51, -0.4, (4, 3), bar=0.11, color=GREEN, **LAW)
    A.blocks([(0, L, 10.42, 10.62)], 0.06, 0.0, **RED)
    A.blocks([(m - 1.45, m + 1.45, 10.5, 10.62)], 0.42, 0.0, **CREAM)
    railing(d, [(*A.plan(m - 1.45, 0.02), 10.62), (*A.plan(m - 1.3, 0.38), 10.62), (*A.plan(m + 1.3, 0.38), 10.62), (*A.plan(m + 1.45, 0.02), 10.62)], 0.62, 1.3, "bars", IRON)
    _hood(A, m, 4.2, 2.9, 9.66, 10.44, 1.2)
    _hood(A, m, 4.5, 3.3, 5.5, 6.7, 1.9)
    # Second floor: a wide window between two white colonnettes, its side lights turned back into the wall.
    q = [A.plan(m - 1.35, -0.42), A.plan(m - 0.85, 0.02), A.plan(m + 0.85, 0.02), A.plan(m + 1.35, -0.42)]
    for i, (a, c) in enumerate(zip(q, q[1:])):
        f = p.face(a, c)
        f.pane(0, f.L, 6.9, 9.55, 0.0, (1, 2), bar=0.12, color=GREEN, **LAW)
    COLONNETTE.press(d, A, [m - 0.88, m + 0.88], 6.9, 0.05, 2.6 / 3.15)
    A.blocks([(m - 1.5, m + 1.5, 6.72, 6.9)], 0.12, -0.42, faces="flrt", **paint(*GREEN))
    # Ground floor: a shallow box of green painted wood with white panels, lozenges on them.
    W = A.sub(m - 1.95, m + 1.95, 0.55)
    A.blocks([(m - 1.95, m + 1.95, 2.25, 5.44)], 0.55, 0.0, faces="flrb", **paint(*GREEN))
    W.pane(0.45, W.L - 0.45, 2.55, 5.2, 0.02, (1, 0), bar=0.14, color=GREEN, **LAW)
    W.blocks([(0.0, W.L, 2.2, 2.42)], 0.12, 0.0, **paint(*GREEN))
    W.blocks([(0.45, W.L - 0.45, 4.55, 4.66)], 0.05, 0.0, **paint(*GREEN))
    for s in (0.2, W.L - 0.2):
        W.blocks([(s - 0.13, s + 0.13, 2.5, 5.2)], 0.05, 0.0, faces="flr", **paint(222, 222, 212))
        W.sheet(shapely.union_all([shapely.Polygon([(s - 0.1, h), (s, h - 0.34), (s + 0.1, h), (s, h + 0.34)]) for h in (3.05, 3.85, 4.65)]), 0.06, fine=True, **paint(120, 140, 136))
    # Planter of salmon brick on the pavement.
    g = A.low(m, 1.0)
    A.blocks([(0.1, L - 0.1, g - 0.5, g + 0.62)], 1.45, 0.55, **brick(206, 122, 104))
    A.blocks([(0.05, L - 0.05, g + 0.62, g + 0.7)], 1.5, 0.5, **brick(188, 104, 88))
    for k, s in enumerate(np.linspace(0.6, L - 0.6, 7)):
        bush(d, A.at(s, g + 0.66, 1.0), 0.38, 0.6 + 0.1 * (k % 3), 41 + k)
    # Corbel table and battlements.
    A.run([(0, 0), (0.1, 0.03), (0.1, 0.12)], 14.0, **DEEP)
    crest(A, 14.12, "arch", 0.1, 0.26, 0.34, 0.12, look=DEEP)
    A.run([(0.1, 0), (0.24, 0.05), (0.24, 0.2), (-0.35, 0.22)], 14.38, **DEEP)
    n = 6
    A.blocks([(L * (k + 0.5) / n - 0.24, L * (k + 0.5) / n + 0.24, 14.58, 14.98) for k in range(n)], 0.2, -0.3, faces="flrt", **DEEP)
    E = p.face((-1.25, -10.9), (-1.25, -9.6))
    E.wall(0, E.L, E.lowest(0, E.L) - 1, 1.75, **DEEP).wall(0, E.L, 1.75, 14.0, **STONE_)
    E.rubble(5.8, 14.0, seed=9, **STONE_)
    E.wall(0, E.L, 14.0, 14.58, 0.1, **DEEP)
    E.blocks([(0.75, 1.25, 14.58, 14.98)], 0.1, -0.3, faces="flrt", **DEEP)
    lid(b, rect(-6.35, -10.9, -1.25, -4), 14.4, **matte(150, 132, 120))
    B = p.faces((-5.75, -9.75, -1.95, 1.0))
    for i, S_ in ((0, [0.75, 1.9, 3.05]), (1, [0.75])):
        f = B[i]
        f.wall(0, f.L, 14.4, 18.0, **(STUCCO if i == 0 else CREAM))
        KEEL.press(b, f, S_, 15.35, 0.02, 1.12)
    B[3].wall(0, B[3].L, 14.4, 18.2, **STUCCO)
    # Its hipped roof runs back to the ballroom.
    x0, x1, y0, ridge = -6.4, 0.45, -11.35, [(-3.15, -7.9, 21.05), (-3.15, 1.5, 21.05)]
    P = lambda u, v, h: up((u, v), h)
    e, n_ = 18.25, 1.5
    b.flat([P(x0, y0, e), P(x1, y0, e), P(*ridge[0])], [(0, 1, 2)], **SHEET)
    quads(b, [[P(x1, y0, e), P(x1, n_, e), P(*ridge[1]), P(*ridge[0])], [P(x0, n_, e), P(x0, y0, e), P(*ridge[0]), P(*ridge[1])]], **SHEET)
    quads(b, [[P(x0, y0, e - 0.26), P(x1, y0, e - 0.26), P(x1, y0, e), P(x0, y0, e)], [P(x1, y0, e - 0.26), P(x1, n_, e - 0.26), P(x1, n_, e), P(x1, y0, e)]], **CREAM)
    quads(b, [[P(x1, y0, e - 0.26), P(x0, y0, e - 0.26), P(x0, -9.75, e - 0.3), P(x1, -9.75, e - 0.3)], [P(x1, n_, e - 0.26), P(x1, -9.75, e - 0.26), P(-1.95, -9.75, e - 0.3), P(-1.95, n_, e - 0.3)],
              [P(-5.75, -9.75, e - 0.3), P(x0, -9.75, e - 0.26), P(x0, n_, e - 0.26), P(-5.75, n_, e - 0.3)]], ao=0.55, **CREAM)
    for u in np.linspace(x0 + 0.5, x1 - 0.3, 7):
        d.beam(P(u, y0 + 0.12, e - 0.34), P(u, -9.75, e - 0.38), 0.14, 0.16, caps=True, **CREAM)
    for v in np.arange(-8.9, -1.0, 1.0):
        d.beam(P(x1 - 0.12, v, e - 0.34), P(-1.95, v, e - 0.38), 0.14, 0.16, caps=True, **CREAM)
    seam = tone(SHEET, 0.9)
    for u in np.arange(x0 + 0.35, x1, 0.55):
        k = min((u - x0) / (ridge[0][0] - x0), (x1 - u) / (x1 - ridge[0][0]))
        d.tube([P(u, y0, e + 0.02), P(u, y0 + (ridge[0][1] - y0) * k, e + (21.05 - e) * k + 0.02)], 0.028, sides=3, caps=False, **seam)
    for v in np.arange(y0 + 0.4, -0.5, 0.55):
        k = min(1.0, (v - y0) / (ridge[0][1] - y0))
        d.tube([P(x1, v, e + 0.02), P(x1 + (ridge[0][0] - x1) * k, v, e + (21.05 - e) * k + 0.02)], 0.028, sides=3, caps=False, **seam)


def _porch(p):
    """The white bay set back beside the tower, and under it the entrance: red steps, a twisted column, a flat roof."""
    b, d = p.b, p.d
    M = p.face((-1.25, -9.6), (2.7, -9.6))
    M.wall(0, M.L, 5.3, 13.35, **STUCCO)
    for h0, h1, up_ in ((10.7, 12.65, True), (6.8, 8.95, False)):
        c, w = 2.1, 2.36
        M.blocks([(c - w / 2, c + w / 2, h0 - 0.06, h1 + 0.06)], 0.08, 0.0, **paint(*GREEN))
        for k in (-1, 0, 1):
            x = c + k * w * 0.31
            if up_:
                M.sheet(arch_shape(x, 0.62, h0 + 0.12, h1 - 0.12, 0.31, 7), 0.095, color=(44, 48, 52), mat=GLASS)
                M.blocks([(x - 0.31, x + 0.31, h0 + 0.92, h0 + 0.98)], 0.12, 0.08, faces="ftb", fine=True, **paint(*GREEN))
            else:
                M.pane(x - 0.33, x + 0.33, h0 + 0.05, h1 - 0.05, 0.095, (1, 1), bar=0.06, color=GREEN, **LAW)
    # Red roof between the belvedere and the tower.
    P = lambda u, v, h: up((u, v), h)
    e, k = 13.42, 0.83
    quads(b, [[P(-1.25, -10.75, e), P(4.2, -10.75, e), P(4.2, -5.3, e + 5.45 * k), P(-1.25, -5.3, e + 5.45 * k)]], **SHEET)
    quads(b, [[P(-1.25, -10.75, e - 0.24), P(3.6, -10.75, e - 0.24), P(3.6, -10.75, e), P(-1.25, -10.75, e)]], **CREAM)
    quads(b, [[P(3.6, -10.75, e - 0.24), P(-1.25, -10.75, e - 0.24), P(-1.25, -9.6, e - 0.1), P(3.6, -9.6, e - 0.1)]], ao=0.55, **CREAM)
    for u in np.arange(-1.0, 3.0, 0.55):
        d.tube([P(u, -10.75, e + 0.02), P(u, -5.8, e + 4.95 * k + 0.02)], 0.028, sides=3, caps=False, **tone(SHEET, 0.9))
    walls(b, rect(2.1, -5.4, 5.1, -3.4), 15.0, 20.85, **matte(206, 132, 112))
    lid(b, rect(2.1, -5.4, 5.1, -3.4), 20.85, **matte(170, 110, 96))
    lid(b, rect(-1.9, -5.4, 7.0, 0.5), 17.6, **SHEET)
    flatten(b, shapely.box(-1.9, -5.4, 7.0, 0.5), lambda q: np.stack([q[:, 0], np.full(len(q), 17.56), -q[:, 1]], 1), -UP, True, ao=0.5, **CREAM)
    # The shelter: white back wall with a green doorcase, stone to the left with a shutter in it, the tower to the right.
    B = p.face((-1.25, -8.0), (2.4, -8.0))
    g = min(p.low(u, v) for u in (-1.0, 1.0, 3.0) for v in (-13.0, -13.8))
    floor = 1.95
    B.wall(0, B.L, 1.0, 5.4, **matte(222, 214, 194))
    W = p.face((-1.25, -10.9), (-1.25, -8.0))
    c, w = 1.72, 1.15
    W.wall(1.3, W.L, 1.0, 1.75, **DEEP).cut([shapely.box(c - w / 2, 2.5, c + w / 2, 5.0)], 1.75, 5.4, 0.1, 1.3, W.L, reveal=STONE_, **STONE_)
    W.blocks([(c - w / 2, c + w / 2, 2.5, 5.0)], -0.09, faces="f", **PANELS)
    SHUTTER.press(d, W, [c], 2.5, -0.09)
    W.blocks([(c - w / 2 - 0.12, W.L, 5.0, 5.36), (c - w / 2 - 0.1, c + w / 2 + 0.1, 2.31, 2.5)], 0.06, -0.05, **RED)
    W.rubble(1.8, 5.34, [shapely.box(c - w / 2 - 0.12, 2.31, c + w / 2 + 0.1, 5.0), shapely.box(c - w / 2 - 0.12, 5.0, 9, 9)], seed=11, **STONE_)
    green = paint(*GREEN)
    B.blocks([(0.92, 1.14, floor, 4.24), (2.66, 2.88, floor, 4.24)], 0.14, 0.0, faces="flr", **green)
    B.blocks([(0.92, 2.88, 4.1, 4.26)], 0.14, 0.0, faces="flb", **green)
    B.blocks([(0.98, 2.82, 4.26, 4.6)], 0.1, 0.0, faces="flr", **green)
    B.run([(0.1, 0), (0.3, 0.1), (0.3, 0.17), (0.0, 0.2)], 4.6, 0.86, 2.94, **green)
    for k in (-1, 1):  # broken pediment with the number in the gap
        arc = [(1.9 + k * x, 4.78 + 0.5 * np.sqrt(max(0.0, 1 - ((x - 0.12) / 0.98) ** 2))) for x in np.linspace(0.24, 1.06, 9)]
        B.sheet(shapely.Polygon([*arc, (1.9 + k * 0.98, 4.78), (1.9 + k * 0.3, 4.78)]), 0.12, 0.0, side=green, **green)
        B.sheet(shapely.LineString(arc).buffer(0.05, cap_style="flat"), 0.26, 0.0, side=green, **green)
    B.text("130", 1.9, 4.9, 0.16, 0.05, "old-standard-tt", fine=True, color=(150, 122, 70), depth=0.02, mat=METAL)
    B.text("PORTER & JOHNSON", 1.9, 4.38, 0.1, 0.11, "cinzel", fine=True, color=(196, 186, 156), depth=0.012, mat=PAINT)
    B.pane(1.14, 2.66, floor + 0.02, 4.1, 0.02, (2, 1), bar=0.13, frame=(112, 54, 30), glass=(40, 32, 28), use=OFFICE, blinds=0.0, level=0.02, color=(112, 54, 30))
    leaf = [(x + 0.1, x + 0.66, y0, y1) for x in (1.14, 1.9) for y0, y1 in ((floor + 0.1, 2.72), (3.12, 3.2), (3.56, 3.64))]
    B.blocks(leaf, 0.035, 0.02, faces="flrt", fine=True, **paint(118, 58, 34))
    b.box(B.at(1.9, 5.22, 1.4), (0.3, 0.14, 0.3), color=(255, 224, 170), mat=LAMP, light=0.9, prog=WITH_LAMPS)
    lid(b, shapely.Polygon([(-1.25, -10.9), (3.4, -10.9), (4.2, -11.4), (4.2, -8.0), (-1.25, -8.0)]), floor, **brick(150, 84, 74))
    top = [(-1.25, -11.75), (4.15, -11.75), (4.6, -10.9), (3.0, -8.0), (-1.25, -8.0)]
    lid(b, top, 5.72, **SHEET)
    flatten(b, shapely.Polygon(top), lambda q: np.stack([q[:, 0], np.full(len(q), 5.34), -q[:, 1]], 1), -UP, True, ao=0.5, **matte(232, 226, 208))
    run(b, [(-1.25, -11.75), (4.15, -11.75), (4.6, -10.9)], [(0.0, 0.0), (0.0, 0.2), (0.1, 0.26), (0.1, 0.4), (0.0, 0.4)], 5.34, **CREAM)
    F = p.face((-1.25, -10.9), (3.6, -10.9))
    n = max(3, int(round((floor - g) / 0.165)))
    rise = [g + (floor - g) * (k + 1) / n for k in range(n)]
    F.blocks([(0.0, F.L, g - 0.5, h - 0.04) for h in rise], [0.33 * (n - 1 - k) for k in range(n)], 0.0, faces="flr", **brick(142, 66, 58))
    F.blocks([(0.0, F.L, h - 0.04, h) for h in rise], [0.33 * (n - 1 - k) + 0.025 for k in range(n)], 0.0, faces="flrtb", **stone(192, 160, 148))
    # A twisted column on a pier whose foot sweeps forward along the steps.
    x0, x1 = 3.6, 4.12
    sweep_ = [(-11.24, 2.42), (-11.76, 2.42), (-11.77, 1.5), (-11.84, 1.18), (-12.02, 0.86), (-12.3, 0.55), (-12.42, 0.34), (-12.42, g - 0.6), (-11.24, g - 0.6)]
    for (v0, h0), (v1, h1) in zip(sweep_, sweep_[1:-1]):
        quads(b, [[P(x0, v0, h0), P(x0, v1, h1), P(x1, v1, h1), P(x1, v0, h0)]], **RED)
    for x, k in ((x0, -1), (x1, 1)):
        flatten(b, shapely.Polygon(sweep_), lambda q, x=x: np.stack([np.full(len(q), x), q[:, 1], -q[:, 0]], 1), np.array([k, 0.0, 0.0]), k < 0, **RED)
    p.face((x1, -11.24), (x0, -11.24)).wall(0, x1 - x0, g - 0.6, 2.42, **RED)
    SPIRAL.press(b, p.face((3.3, -11.5), (4.4, -11.5)), [0.56], 2.42, 0.0)
    # Hand rails with a curl at the foot.
    for u in (-1.0, 2.9):
        line = [P(u, -10.8, floor + 0.9), P(u, -10.95, floor + 0.88), P(u, -10.9 - 0.33 * (n - 1), g + 0.95)]
        c = np.asarray(line[-1]) + [0, -0.12, 0.0]
        curl = [c + [0, 0.12 * (1 - k / 14) * np.cos(q), 0.12 * (1 - k / 14) * np.sin(q)] for k, q in enumerate(np.linspace(0, 3.2 * np.pi, 11))]
        d.tube([*line, *curl], 0.024, sides=5, color=IRON, mat=PAINT)
        d.tube([line[-1], [line[-1][0], g, line[-1][2]]], 0.02, sides=4, color=IRON, mat=PAINT)
    # Rain pipes, cream like the woodwork.
    for pts in ([(-1.1, -11.0, 14.3), (-1.1, -11.0, 1.0)], [(4.25, -11.85, 5.5), (4.25, -11.55, 5.2), (4.25, -11.4, 4.9), (4.25, -11.4, 0.3)]):
        d.tube([P(*q) for q in pts], 0.07, sides=6, **CREAM)


def _second_street(p):
    """The long side: a recessed part with triple windows, a turret in the corner, and a pavilion of three equal bays."""
    b, d = p.b, p.d
    A = p.face((8.1, -6.8), (8.1, 0.3))
    a0 = 0.9  # where the wall leaves the tower
    door = arch_shape(1.7, 1.3, 1.62, 5.2, 0.65, 9)
    tall = [shapely.box(1.95, 10.6, 5.35, 13.2), shapely.box(1.75, 6.7, 5.5, 9.1), shapely.box(1.05, 11.2, 1.45, 13.2)]
    points = [gothic(4.05, 0.95, 3.4, 5.15), gothic(5.35, 0.95, 3.4, 5.15)]
    base = A.lowest(0, A.L) - 1
    A.wall(a0, A.L, base, 1.62, 0.05, **DEEP).blocks([(a0, a0, 1.62, 14.3)], 0.0, -0.6, faces="l", **STONE_)
    A.cut([door], 1.62, 5.7, 0.4, a0, None, reveal=SALMON, **SALMON)
    A.cut(tall, 5.7, 14.3, 0.24, a0, None, reveal=SALMON, **STONE_)
    A.blocks([(2.4, 6.4, 1.62, 5.7)], 0.03, 0.0, faces="flrt", **SALMON)
    crest(A, 5.72, "arch", 0.08, 0.42, 0.3, 0.1, a0, None, RED)
    A.run([(0.08, 0), (0.16, 0.05), (0.16, 0.14), (0, 0.16)], 6.14, a0, None, **SALMON)
    for (x0, y0, x1, y1), n in ((tall[0].bounds, 3), (tall[1].bounds, 3), (tall[2].bounds, 1)):
        A.pane(x0, x1, y0, y1, -0.22, (n, 2), bar=0.11, color=STONE_["color"], **LAW)
        if n == 1:
            continue
        third = y0 > 10
        A.blocks([(x0 - 0.24, x1 + 0.24, y1, y1 + (0.45 if third else 0.95)), (x0 - 0.24, x1 + 0.24, y0 - 0.22, y0)], 0.06, 0.0, **SALMON)
        A.blocks([(x0 - 0.24, x0, y0, y1), (x1, x1 + 0.24, y0, y1)] if third else [(a0, A.L, y1 + 0.95, y1 + 1.07)], 0.06 if third else 0.13, 0.0, **SALMON)
    A.pane(1.05, 2.35, 1.62, 5.2, -0.38, (2, 5), bar=0.08, frame=(80, 98, 96), glass=(52, 54, 52), use=OFFICE, blinds=0.1, level=0.01, color=SALMON["color"])
    A.hood(door, 0.2, 0.09, above=4.4, **SALMON)
    for g_ in points:
        A.sheet(g_.buffer(0.14, join_style="mitre").intersection(shapely.box(0, 3.4, 9, 9)), 0.08, 0.0, **SALMON)
        A.sheet(g_, 0.09, color=(44, 48, 52), mat=GLASS)
        x = g_.centroid.x
        A.blocks([(x - 0.4, x + 0.4, 4.15, 4.22), (x - 0.47, x - 0.4, 3.4, 4.5), (x + 0.4, x + 0.47, 3.4, 4.5)], 0.13, 0.09, faces="flrtb", fine=True, **paint(*GREEN))
    A.blocks([(3.4, 6.0, 3.2, 3.4)], 0.18, 0.0, **SALMON)
    A.awning(3.3, 6.3, 3.05, 1.5, 0.85, (196, 164, 112), 0.22)
    A.pane(3.6, 6.0, A.low(4.8) + 0.02, 2.4, 0.065, (3, 1), bar=0.09, frame=(70, 80, 76), glass=(34, 34, 32), use=OFFICE, blinds=0.0, level=0.01)
    around = lambda q, up_, side, foot: [shapely.box(q[0] - side, q[1] - foot, q[2] + side, q[3] + up_)]
    A.rubble(6.3, 14.2, [*around(tall[0].bounds, 0.45, 0.24, 0.22), *around(tall[1].bounds, 0.95, 0.24, 0.22), shapely.box(0, 10.05, 9, 10.17), tall[2], shapely.box(5.7, 3, 8, 11.6)], a0, seed=21, **STONE_)
    g = A.low(1.7, 2.0)
    n = max(3, int(round((1.62 - g) / 0.17)))
    A.blocks([(0.75, 2.75, g - 0.5, g + (1.62 - g) * (k + 1) / n) for k in range(n)], [0.8 + 0.31 * (n - 1 - k) for k in range(n)], 0.0, faces="flrt", **stone(214, 208, 196))
    for s in (0.8, 2.7):
        railing(d, [(*A.plan(s, 0.1), 1.62), (*A.plan(s, 0.8), 1.62), (*A.plan(s, 0.8 + 0.31 * n), g + 0.1)], 0.9, 1.6, "bars", (40, 42, 42))
    # Turret in the corner: a fluted red corbel, five lights, a stepped stone cone.
    T = (8.75, -0.45)
    turned(b, [(0.1, 3.95), (0.42, 4.6), (0.98, 5.72)], T[0], -T[1], 32, 0.0, 2 * np.pi, flutes=0.14, **RED)
    cone(b, T, [(0.98, 5.72), (1.12, 5.8), (1.12, 6.1), (1.04, 6.16), (1.04, 6.72), (1.12, 6.76), (1.12, 6.9), (0.98, 6.92)], 24, **SALMON)
    for f in p.faces(ngon(T, 1.0, 10, np.pi / 10)):
        f.win(0, f.L, 6.9, 9.15, 1, 1, dict(w=f.L - 0.1, h=2.15, mull=(0, 1.1), bar=0.09, recess=0.05) | LAW, **paint(*GREEN))
    cone(b, T, [(1.0, 9.15), (1.12, 9.2), (1.12, 9.62), (1.2, 9.66), (1.2, 9.82)], 24, **SALMON)
    steps = [(1.2 * (1 - k / 7), 9.82 + 0.23 * k) for k in range(8)]
    cone(b, T, [q for (r, h), (r2, h2) in zip(steps, steps[1:]) for q in ((r, h), (r2 + 0.06, h + 0.2), (r2 + 0.03, h2))], 24, **tone(SALMON, 1.05))
    # Pavilion.
    B = p.face((9.1, 0.3), (9.1, 12.4))
    L, base = B.L, B.lowest(0, B.L)
    C = [2.15, 6.0, 9.85]
    big = arch_shape(C[0], 2.1, base - 0.2, 4.95, 1.05, 10)
    low = [shapely.box(c - 0.95, 1.95, c + 0.95, 4.65) for c in C[1:]]
    top = [arch_shape(c, 1.95, 10.75, 13.35, 0.975, 10) for c in C]
    R_ = p.face((8.1, 0.3), (9.1, 0.3))
    R_.wall(0, R_.L, base - 1, 1.5, **DEEP).wall(0, R_.L, 1.5, 14.3, **STONE_)
    B.cut([big.intersection(shapely.box(0, base - 2, 20, 1.5))], base - 1, 1.5, 0.0, **DEEP).hollow(C[0] - 1.05, C[0] + 1.05, base - 1, 1.5, 0.5, "lr", **DEEP)
    B.cut([big.intersection(shapely.box(0, 1.5, 20, 9)), *low, *top], 1.5, 14.3, 0.28, reveal=SALMON, **STONE_)
    B.hood(big, 0.82, 0.07, above=3.55, **SALMON)
    B.sheet(shapely.union_all([shapely.box(0.35, 3.3, 1.1, 3.6), shapely.box(3.2, 3.3, 3.95, 3.6)]), 0.12, 0.0, **SALMON)
    B.pane(C[0] - 1.05, C[0] + 1.05, base, 4.95, -0.26, (3, 4), bar=0.1, frame=(196, 200, 192), glass=(60, 64, 62), use=OFFICE, blinds=0.3, level=0.012, color=SALMON["color"])
    for c in C[1:]:
        B.pane(c - 0.95, c + 0.95, 1.95, 4.65, -0.26, (2, 2), bar=0.1, color=STONE_["color"], **LAW)
        B.blocks([(c - 1.05, c + 1.05, 1.75, 1.95)], 0.07, 0.0, **SALMON)
    B.blocks([(C[0] + 1.85, L, 5.0, 5.3)], 0.05, 0.0, **SALMON)
    B.blocks([(0, L, 1.42, 1.58)], 0.08, 0.0, **SALMON)
    for c in C[1:]:  # cellar windows behind iron grilles
        B.sheet(shapely.box(c - 0.8, -0.5, c + 0.8, 1.0), 0.012, color=(30, 28, 28), mat=MATTE)
        B.blocks([(c - 0.8 + k * 0.16, c - 0.77 + k * 0.16, -0.3, 1.0) for k in range(11)] + [(c - 0.8, c + 0.8, 0.18 * k, 0.18 * k + 0.03) for k in range(-1, 6)], 0.04, 0.015, faces="f", fine=True, **paint(74, 56, 50))
    for c in C:
        win = dict(w=1.36, h=2.1, mull=(0.68, 1.05), bar=0.09, recess=0.05) | LAW
        side = dict(w=0.62, h=2.1, mull=(0, 1.05), bar=0.08, recess=0.05) | LAW
        oriel(p, B, c, 2.7, 0.62, 6.95, 9.2, 1, win, paint(*GREEN), 0.6, side)
        ring = lambda more: [B.plan(c - 1.35 - more, 0.0), B.plan(c - 0.75 - more * 0.5, 0.62 + more), B.plan(c + 0.75 + more * 0.5, 0.62 + more), B.plan(c + 1.35 + more, 0.0)]
        run(b, ring(0.0), [(0.0, -0.32), (0.12, -0.1), (0.16, 0.0), (0.0, 0.06)], 6.95, **CREAM)
        run(b, ring(0.0), [(0.0, 0.0), (0.14, 0.08), (0.14, 0.36), (0.0, 0.38)], 9.2, **CREAM)
        flatten(b, shapely.Polygon(ccw(ring(0.0))), lambda q: np.stack([q[:, 0], np.full(len(q), 6.63), -q[:, 1]], 1), -UP, True, ao=0.5, **CREAM)
        k, tip = [B.at(s, 9.56, o) for s, o in ((c - 1.45, 0.0), (c - 0.82, 0.74), (c + 0.82, 0.74), (c + 1.45, 0.0))], [B.at(s, 10.3, 0.0) for s in (c - 0.4, c + 0.4)]
        b.flat([k[0], k[1], tip[0]], [(0, 1, 2)], **tone(SALMON, 1.04))
        quads(b, [[k[1], k[2], tip[1], tip[0]]], **tone(SALMON, 1.04))
        b.flat([k[2], k[3], tip[1]], [(0, 1, 2)], **tone(SALMON, 1.04))
        B.studs([c - 0.8, c + 0.8], 0.26, 6.2, 6.63, 0.4, 0.0, fine=False, **SALMON)
        B.pane(c - 0.975, c + 0.975, 10.75, 13.35, -0.26, (1, 2), bar=0.12, color=SALMON["color"], **LAW)
        B.hood(arch_shape(c, 1.95, 10.75, 13.35, 0.975, 10), 0.42, 0.06, above=12.0, **SALMON)
        B.blocks([(c - 1.05, c + 1.05, 10.55, 10.75)], 0.08, 0.0, **SALMON)
    gaps = [0.0, C[0] - 1.4, C[0] + 1.4, C[1] - 1.4, C[1] + 1.4, C[2] - 1.4, C[2] + 1.4, L]
    B.blocks([(q, r, 11.78, 12.04) for q, r in zip(gaps[::2], gaps[1::2])], 0.06, 0.0, **SALMON)
    clear = [big.buffer(0.02), big.buffer(0.83).intersection(shapely.box(0, 3.3, 20, 9)), shapely.box(C[0] + 1.85, 5.0, L, 5.3)]
    clear += [g_.buffer(0.02) for g_ in (*low, *top)] + [g_.buffer(0.43).intersection(shapely.box(0, 12.0, 20, 20)) for g_ in top] + [shapely.box(q, 11.78, r, 12.04) for q, r in zip(gaps[::2], gaps[1::2])]
    clear += [shapely.box(c - 1.05, y, c + 1.05, y + 0.2) for c, y in [(q, 1.75) for q in C[1:]] + [(q, 10.55) for q in C]]
    clear += [shapely.Polygon([(c - 1.42, 6.6), (c - 1.0, 6.15), (c + 1.0, 6.15), (c + 1.42, 6.6), (c + 1.5, 9.7), (c + 0.5, 10.35), (c - 0.5, 10.35), (c - 1.5, 9.7)]) for c in C]
    B.rubble(1.6, 14.2, clear, seed=22, **STONE_)
    B.rubble(-0.1, 1.42, [big.buffer(0.02), *[shapely.box(c - 0.8, -1, c + 0.8, 1.0) for c in C[1:]]], seed=24, **BLOCKS)
    R_.rubble(1.6, 14.2, [shapely.box(0, 3.8, 1, 11.5)], seed=23, **STONE_)
    # One long eave from the tower to the north end; the ballroom stands through the roof behind it.
    P = lambda u, v, h: up((u, v), h)
    y0, y1, out, e = -5.6, 12.75, 9.95, 14.42
    quads(b, [[P(out, y0, e), P(out, y1, e), P(7.0, y1, e + 2.95 * 1.12), P(7.0, y0, e + 2.95 * 1.12)]], **SHEET)
    quads(b, [[P(out, y0, e - 0.24), P(out, y1, e - 0.24), P(out, y1, e), P(out, y0, e)]], **CREAM)
    quads(b, [[P(out, y1, e - 0.24), P(out, y0, e - 0.24), P(8.05, y0, e - 0.12), P(8.05, y1, e - 0.12)]], ao=0.55, **CREAM)
    b.flat([P(out, y1, e), P(7.0, y1, e - 0.2), P(7.0, y1, e + 2.95 * 1.12)], [(0, 1, 2)], **CREAM)
    b.flat([P(7.0, y0, e - 0.2), P(out, y0, e - 0.24), P(out, y0, e), P(7.0, y0, e + 2.95 * 1.12)], [(0, 1, 2, 3)], **CREAM)
    for v in np.arange(y0 + 0.4, 0.2, 0.62):
        d.beam(P(8.1, v, e - 0.28), P(out - 0.12, v, e - 0.34), 0.14, 0.18, caps=True, **CREAM)
    for v in np.arange(0.8, 12.4, 0.62):
        d.beam(P(9.1, v, e - 0.28), P(out - 0.12, v, e - 0.34), 0.14, 0.18, caps=True, **CREAM)
    for v in np.arange(y0 + 0.3, y1, 0.55):
        d.tube([P(out, v, e + 0.02), P(7.4, v, e + 2.55 * 1.12 + 0.02)], 0.028, sides=3, caps=False, **tone(SHEET, 0.9))


def _ballroom(p):
    """A drum of grey stucco with a ring of keyhole windows, most of them blind, under a low ribbed dome."""
    b, d = p.b, p.d
    n = 26
    a0 = np.radians(-30) - np.pi / n
    for f in p.faces(ngon(DRUM, S, n, a0)):
        f.wall(0, f.L, 14.0, 20.05, **GREY)
        a = np.degrees(np.arctan2(f.o[1], f.o[0]))
        if -36 < a < 62:
            KEYHOLE.press(b, f, [f.L / 2], 16.05, 0.02)
        elif -84 < a < 62:
            BLIND.press(b, f, [f.L / 2], 16.05, 0.02)
    cone(b, DRUM, [(S, 19.95), (S + 0.42, 20.12)], 52, ao=0.6, **CREAM)
    cone(b, DRUM, [(S + 0.42, 20.12), (S + 0.5, 20.14), (S + 0.5, 20.42)], 52, **CREAM)
    dome = [(S + 0.54, 20.4), (6.3, 21.75), (5.2, 22.62), (4.2, 23.28), (3.2, 23.8), (2.2, 24.2), (1.1, 24.6)]
    cone(b, DRUM, dome, 52, **SHEET)
    cone(b, DRUM, [(1.15, 24.5), (1.05, 24.85), (0.5, 25.5), (0.0, 26.35)], 16, **SHEET)
    for a in np.arange(26) * 2 * np.pi / 26:
        d.tube([up((DRUM[0] + r * np.cos(a), DRUM[1] + r * np.sin(a)), h + 0.02) for r, h in dome], 0.045, sides=3, caps=False, **tone(SHEET, 0.88))
    # Plain back buildings to the north, with an iron stair, and the block with the chimney at the corner.
    back = brick(200, 190, 170)
    N = p.face((9.1, 12.4), (-6.35, 12.4))
    N.wall(0, N.L, N.lowest(0, N.L) - 1, 14.3, **back)
    for ring, h in (((-5.1, 8.0, 3.5, 12.4), 20.7), ((3.5, 10.6, 8.1, 12.4), 22.45)):
        for i, f in enumerate(p.faces(ring)):
            f.wall(0, f.L, 14.0, h, **(back if i == 2 else GREY))
        lid(b, rect(*ring), h, **matte(178, 172, 160))
    walls(b, rect(7.0, 10.75, 8.0, 11.7), 22.45, 23.1, **brick(168, 104, 84))
    lid(b, rect(7.0, 10.75, 8.0, 11.7), 23.1, **DEEP)
    for x, h, w in ((2.4, 2.6, 1.1), (2.4, 6.9, 1.0), (2.4, 11.0, 1.0), (5.2, 6.9, 1.0), (5.2, 11.0, 1.0), (7.6, 6.9, 1.0), (7.6, 11.0, 1.0), (7.6, 15.6, 1.0), (11.8, 2.6, 1.0), (11.8, 6.9, 1.0), (11.8, 15.6, 1.0)):
        N.pane(x - w / 2, x + w / 2, h, h + 1.95, 0.012, (1, 2), bar=0.08, color=back["color"], arch=0.25, **LAW)
    ladder(N, 10.2, 3.6, 7.0, 15.0, 4.0)
    lid(b, [(-6.35, -4), (-1.25, -4), (2, -5), (7.5, -5), (7.5, 12.4), (-6.35, 12.4)], 14.3, **matte(150, 132, 120))
    W = p.face((-6.35, 12.4), (-6.35, -10.9))
    W.wall(0, W.L, 13, 14.6, **back)
    W.wall(0, 0.9, W.lowest(0, 0.9) - 1, 13, **back)


def _goodbar(p):
    """Overall-Goodbar Building: white painted brick over a salmon ground floor, everything else blue-green."""
    b = p.b
    white, teal, salmon, old = brick(216, 218, 212), paint(110, 142, 144), matte(200, 142, 128), brick(156, 118, 102)
    G = p.faces((-13.85, -11.25, -6.38, 11.9))
    f = G[0]
    g, L = f.lowest(0, f.L), f.L
    f.shop(0.85, L - 0.85, 5.0, 0.7, 0.35, 0.9, 6, (L / 2, 1.8), (60, 92, 96), teal, salmon, use=OFFICE + ONE_ROOM)
    f.blocks([(0, 0.85, g - 1, 5.0), (L - 0.85, L, g - 1, 5.0), (0, L, 5.0, 6.05)], 0.0, -0.7, faces="flrb", **salmon)
    f.run([(0, 0), (0.12, 0.04), (0.12, 0.2), (0, 0.24)], 6.05, **teal)
    f.blocks([(0, L, 5.2, 5.28)], 0.05, 0.0, **CREAM)
    P = [2.45, 5.05]
    for x in P:  # iron posts in the shopfront
        f.blocks([(x - 0.16, x + 0.16, g - 0.5, 5.0)], -0.02, -0.34, faces="flr", **teal)
    win = dict(w=1.3, h=2.75, mull=(0, 1.4), bar=0.12, recess=0.3) | LAW | dict(frame=(96, 130, 134), blinds=0.2)
    f.bays(6.29, 18.55, 3, [1, 1, 1], 1.42, win, 0.24, None, white, white)
    step = (18.55 - 6.29) / 3
    for k in range(3):
        y = 6.29 + step * k
        f.blocks([(0, L, y + 0.42, y + 0.6), (0, L, y + 3.55, y + 3.72)], 0.07, -0.05, faces="flrtb", **teal)
        f.blocks([(x - 0.3, x + 0.3, y + 3.75, y + 3.95) for x in (0.5, L - 0.5)], 0.05, 0.0, fine=True, **RED)
    # Parapet with a little gable over the middle and one over the right pier.
    line = shapely.Polygon([(0, 18.55), (L, 18.55), (L, 20.5), (L - 0.95, 20.5), (L - 1.05, 20.15), (L / 2 + 1.5, 19.75), (L / 2, 20.55), (L / 2 - 1.5, 19.75), (1.05, 20.15), (0.95, 20.5), (0, 20.5)])
    screen(p, f, line, 0.35, **white)
    f.run([(0, 0), (0.14, 0.05), (0.14, 0.2), (0, 0.22)], 18.5, **teal)
    for i in (1, 2, 3):
        f = G[i]
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 5.0, **old)
        f.win(0, f.L, 5.0, 18.5, 3, 3 if i == 2 else 5, sash(1.0, 2.1, arch=0.3, frame=(70, 66, 62), use=OFFICE), **old)
        rim = 19.7 if i == 2 else 20.4
        f.wall(0, f.L, 18.5, rim, **old)
        f.blocks([(0, f.L, 18.7, rim)], 0.0, -0.3, faces="tilr", **old)
    lid(b, rect(-13.85, -11.25, -6.38, 11.9), 18.75, color=(170, 168, 162), ao=0.92)
    p.place((-13.85, -11.25, -6.38, 11.9), 20.5, "Overall-Goodbar Building", "Four-storey commercial house of the late 1880s beside the Tennessee Club.", "goodbar", "Outline and heights measured, front reconstructed from photographs of 2014 and 2023")


def bpj(p):
    """The Tennessee Club, 1890: a round tower, a horseshoe window, oriels, and a ballroom under a dome."""
    start = len(p.b.p)
    _tower(p)
    _court_side(p)
    _porch(p)
    _second_street(p)
    _ballroom(p)
    p.place([(-6.35, -10.9), (1.6, -10.9), (4.0, -11.4), (7.2, -11.2), (8.9, -8.8), (9.1, 12.4), (-6.35, 12.4)], 25)
    for c, uv in zip(p.b.c[start:], p.b.uv[start:]):  # courses of twenty centimetres, a third of the shared pattern
        uv *= np.where((np.abs(c[:, :3] - STONE_["color"]).max(1) < 1) & (c[:, 3] == STONE), 3.0, 1.0)[:, None]
    _goodbar(p)


# Ornaments -----------------------------------------------------------------------------------------------------------
def _keel(b, w=0.82, h=2.0):
    """Window with a pointed keel arch in a dark green frame."""
    out = [(-w / 2, 0), (w / 2, 0), (w / 2, h * 0.62), (w * 0.56, h * 0.72), (w * 0.42, h * 0.83), (w * 0.15, h * 0.91), (0, h), (-w * 0.15, h * 0.91), (-w * 0.42, h * 0.83), (-w * 0.56, h * 0.72), (-w / 2, h * 0.62)]
    g, f = shapely.Polygon(out), Face(b, b, (0, 0), (1, 0))
    f.sheet(g, 0.0, color=(48, 52, 56), mat=GLASS)
    f.sheet(g.buffer(0.1, join_style="mitre", mitre_limit=2).difference(g), 0.08, 0.0, **paint(*GREEN))
    f.blocks([(-w * 0.48, w * 0.48, h * 0.5, h * 0.5 + 0.07)], 0.05, 0.0, faces="ftb", **paint(*GREEN))


def _keyhole(b, glazed=True):
    """Keyhole niche of the ballroom: a round blind head on a narrow neck, and below it a window or more plaster."""
    f = Face(b, b, (0, 0), (1, 0))
    a = np.linspace(-0.75, np.pi + 0.75, 15)
    head = shapely.Polygon([(-0.42, 0.0), (0.42, 0.0), (0.42, 2.1), *[(0.58 * np.cos(k), 2.62 + 0.58 * np.sin(k)) for k in a], (-0.42, 2.1)])
    fill = matte(222, 203, 158)
    f.sheet(head.intersection(shapely.box(-1, 1.62 if glazed else 0.0, 1, 4)), 0.0, **fill)
    f.sheet(head.buffer(0.07, join_style="bevel").difference(head), 0.06, 0.0, **GREY)
    if glazed:
        f.blocks([(-0.42, 0.42, 0.0, 1.62)], 0.02, 0.0, faces="f", **paint(*GREEN))
        f.blocks([(-0.33, 0.33, 0.1, 0.76), (-0.33, 0.33, 0.84, 1.53)], 0.035, 0.0, faces="f", color=(48, 52, 56), mat=GLASS)


def _keys(b):
    """The raised stones round the horseshoe window."""
    n = 26
    for i, a in enumerate(np.linspace(-0.72, np.pi + 0.72, n + 1)[:-1]):
        t = (np.pi + 1.44) / n
        r0, r1 = 1.58, 1.98 if i % 2 else 1.9
        q = [(np.cos(x) * r, np.sin(x) * r, 0.05) for r, x in ((r0, a + 0.02), (r1, a + 0.02), (r1, a + t - 0.02), (r0, a + t - 0.02))]
        b.flat(q, [(0, 1, 2, 3)], **tone(RED, 1.12 if i % 2 else 0.8))


def _spiral(b, h=2.9, r=0.14):
    """Sandstone column, plain below and twisted like a rope above, under a leafy cap."""
    y = h * 0.5
    turned(b, [(r * 1.7, 0), (r * 1.7, 0.08), (r * 1.3, 0.12), (r * 1.4, 0.2), (r, 0.24), (r, h - 0.44), (r * 1.25, h - 0.42), (r * 1.25, h - 0.38)], sides=12, a0=0.0, a1=2 * np.pi, **SALMON)
    turned(b, [(r * 1.05, h - 0.38), (r * 1.3, h - 0.22), (r * 2.0, h - 0.1)], sides=12, a0=0.0, a1=2 * np.pi, flutes=0.3, **SALMON)
    b.box((0, h - 0.05, 0), (r * 4.4, 0.1, r * 4.4), **SALMON)
    for k in range(4):
        a = np.linspace(0, 1.6 * np.pi, 11) + k * np.pi / 2
        b.tube([(np.cos(q) * r, y + (h - 0.46 - y) * i / 10, np.sin(q) * r) for i, q in enumerate(a)], 0.045, sides=4, caps=False, **tone(SALMON, 1.05))


def _shutter(b, w=1.1, h=2.5):
    """Two leaves of five raised panels, tall and low by turns."""
    f, y = Face(b, b, (0, 0), (1, 0)), 0.08
    for tall in (0.52, 0.36, 0.44, 0.38, 0.48):
        for x in (-w / 4, w / 4):
            f.blocks([(x - w * 0.19, x + w * 0.19, y, y + tall)], 0.03, 0.0, soft=1.0, **tone(PANELS, 0.86))
            f.blocks([(x - w * 0.15, x + w * 0.15, y + 0.05, y + tall - 0.05)], 0.05, 0.03, **PANELS)
        y += tall + 0.045


KEEL, KEYS, SPIRAL, SHUTTER = Stamp(_keel), Stamp(_keys), Stamp(_spiral), Stamp(_shutter)
KEYHOLE, BLIND = Stamp(_keyhole), Stamp(_keyhole, False)
COLONNETTE = Stamp(column, 3.15, 0.1, "corinthian", 0.0, 10, False, True, paint(222, 222, 212))
