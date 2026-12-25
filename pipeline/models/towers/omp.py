"""One Memphis Place, 1985: the blue mirror tower, with corners of the upper floors that hang out over its two diagonal sides.

The plan is point symmetric. Walls come from raw lidar returns of 2011 and 2017, the rows of panes from a photograph
taken from the north-west. The four bays over the south-west side end two, four, six and eight storeys below the roof
in that order; the photograph shows the eight-storey one on the other side at the mirrored place.
"""
import numpy as np

from mesh_format import CONCRETE, GLASS, LAMP, MATTE, METAL, MIRROR, OFFICE, PAINT, STONE

from .parts import Site, beacon, deck, parapet, ribbon

FRAME, PANE, SPANDREL, COPING = (44, 58, 104), (86, 100, 110), (152, 174, 190), (196, 204, 212)
CREAM, ROOF, PLANT, GRANITE = (232, 222, 200), (58, 62, 70), (66, 78, 96), (74, 72, 74)
S, FIRST, TOP, LOBBY = 3.85, 55.5, 61.9, 5.45   # storey, head of the second row of panes, parapet, lowest row of panes
ROW = 0.3125                                    # height of a storey in the texture, a whole number of its steps
CU, CV = 0.15, 0.2                              # centre of symmetry
HALF = [(0.0, -22.05), (13.0, -22.05), (16.9, -17.85), (22.05, -17.85), (22.05, 0.1)]  # half of the plan, from the south
RUN, STEP, LONG = 1.99, 7.49, 4.74              # along a diagonal side: first hanging bay, spacing, width
FLOORS = (2, 4, 6, 8)                           # storeys each hanging bay reaches down


def turned(p):
    return 2 * CU - p[0], 2 * CV - p[1]


def windows(b):
    # One cell is a pane and the spandrel under it, squeezed to ROW of texture (see sheets). The bars are too thin to show,
    # those of the fine mesh stand in for them.
    kw = dict(frame=FRAME, glass=PANE, mirror=1.0, blinds=0.12, bar=0.003, recess=0.0, use=OFFICE)
    h = ROW * 2.65 / S
    return {
        "skin": ribbon(b, 1.6, ROW, h, lift=(ROW - h) / 2, seed=0.51, **kw),
        "top": ribbon(b, 1.6, ROW, ROW * 3.2 / 6.4, lift=-0.4 * ROW / 6.4, seed=0.53, **kw),
        # The narrow columns at the corners stay dark: they show the same rooms as their neighbours.
        "edge": ribbon(b, 1.6, ROW, h, lift=(ROW - h) / 2, seed=0.51, level=0.0, **kw),
        "edge top": ribbon(b, 1.6, ROW, ROW * 3.2 / 6.4, lift=-0.4 * ROW / 6.4, seed=0.53, level=0.0, **kw),
        "lobby": ribbon(b, 1.6, ROW, ROW * 0.97, across=ROW * 0.503, seed=0.55, **(kw | dict(blinds=0.0, mirror=0.55, level=0.05, glass=(70, 82, 92)))),
        "low": b.glazing(bay=1.5, storey=3.0, w=1.46, h=2.9, recess=0.12, mull=(0, 2.2), frame=(60, 64, 74), glass=(40, 48, 56), bar=0.03, mirror=0.3, use=OFFICE, level=0.04, seed=0.57),
    }


def sheets(b, w, s0, s1, z0, z1, part, cols, rows):
    """A wall of mirror panes. The material was made for the steel sheets of the Pyramid: raised joints every 3.3 m of texture
    catch the sun as white lines, and coloured lamps shine on all that lies low in the texture. So up to nine storeys share
    one sheet, 311 sheets up."""
    n = (rows + 8) // 9
    cut = [round(rows * i / n) for i in range(n + 1)]
    for i, (p, q) in enumerate(zip(cut, cut[1:])):
        w.wall(b, s0, s1, z0 + (z1 - z0) * p / rows, z0 + (z1 - z0) * q / rows, part=part, cols=cols / 2, rows=q - p, color=SPANDREL, mat=MIRROR)
        b.uv[-1] = b.uv[-1] + (102.4 * i, 3285 * ROW)


def skin(b, fine, w, g, z0, ends=True):
    """Mirror panes and spandrels from the parapet down to z0, with a narrow column at both ends."""
    L = w.length
    n = max(1, int((L - 0.5) // 1.525)) if ends else max(1, round(L / 1.525))
    edge = (L - n * 1.525) / 2 if ends else 0.0
    spans = [(edge, L - edge, n, "skin", "top")] + ([(0, edge, 1, "edge", "edge top"), (L - edge, L, 1, "edge", "edge top")] if ends else [])
    rows = round((FIRST - z0) / S)
    for a, c, m, below, above in spans:
        sheets(b, w, a, c, FIRST, TOP, g[above], m, 1)
        if rows:
            sheets(b, w, a, c, z0, FIRST, g[below], m, rows)
    ribs(fine, w, np.linspace(edge, L - edge, n + 1), z0, TOP, rows)
    w.boxes(b, [(-0.03, L + 0.03, TOP - 0.06, TOP + 0.05, -0.3, 0.05)], skip="B", color=COPING, mat=METAL)


def ribs(fine, w, x, z0, z1, rows):
    """Slim caps over the joints: they give the mirror its grid at close range."""
    kw = dict(color=FRAME, mat=PAINT)
    w.boxes(fine, [(q - 0.028, q + 0.028, z0, z1, 0, 0.035) for q in x], skip="TB", **kw)
    z = [59.9, 56.7][: 2 if z1 > 60 else 0] + [FIRST - k * S for k in range(rows + 1)] + [FIRST - k * S - 2.65 for k in range(rows)]
    w.boxes(fine, [(0, w.length, q - 0.025, q + 0.025, 0, 0.02) for q in z if z0 - 0.01 < q < z1], skip="LRB", **kw)


def diagonal(b, fine, s, g, p, q):
    """One of the two long slanting sides and the four bays that hang in front of it. Returns their plan corners."""
    w = s.face(p, q)
    at = lambda x: (p[0] + (q[0] - p[0]) * x / w.length, p[1] + (q[1] - p[1]) * x / w.length)
    base = FIRST - 13 * S
    outline, last = [p], 0.0
    for i, floors in enumerate(FLOORS):
        x0 = RUN + STEP * i
        x1, soffit = x0 + LONG, FIRST - (floors - 1) * S
        strip(b, fine, w, g, last, x0, base, TOP)
        strip(b, fine, w, g, x0, x1, base, soffit)
        a, c = at(x0), at(x1)
        corner = (a[0], c[1])
        for f in (s.face(a, corner), s.face(corner, c)):
            skin(b, fine, f, g, soffit)
        ring = [a, corner, c]
        s.prism(b, ring, soffit - 0.02, soffit, top=False, bottom=True, color=CREAM, mat=PAINT)
        for f in (s.face(a, corner), s.face(corner, c)):
            f.boxes(b, [(0, f.length, soffit - 0.06, soffit + 0.02, -0.12, 0.03)], skip="", color=FRAME, mat=PAINT)
        outline += ring
        last = x1
    strip(b, fine, w, g, last, w.length, base, TOP)
    lobby(b, fine, w, g, entrance=p[0] < 0)
    return outline


def strip(b, fine, w, g, a, c, z0, z1):
    """Part of a slanting side between a and c."""
    n = max(1, round((c - a) / 1.525))
    top = min(z1, FIRST)
    sheets(b, w, a, c, z0, top, g["skin"], n, round((top - z0) / S))
    if z1 > FIRST:
        sheets(b, w, a, c, FIRST, TOP, g["top"], n, 1)
        w.boxes(b, [(a, c, TOP - 0.06, TOP + 0.05, -0.3, 0.05)], skip="B", color=COPING, mat=METAL)
    x = np.linspace(a, c, n + 1)
    ribs(fine, w, x, z0, z1, 0)
    z = [FIRST - k * S for k in range(14)] + [FIRST - k * S - 2.65 for k in range(13)] + [59.9, 56.7]
    w.boxes(fine, [(a, c, q - 0.025, q + 0.025, 0, 0.02) for q in z if z0 - 0.01 < q < z1], skip="LRB", color=FRAME, mat=PAINT)


def lobby(b, fine, w, g, entrance=False):
    """Ground floor under the mirror: taller panes over a dark stone kerb."""
    L = w.length
    n = max(1, round(L / 1.525))
    sheets(b, w, 0, L, 0.35, LOBBY, g["lobby"], n, 1)
    w.boxes(b, [(-0.05, L + 0.05, -1.5, 0.35, -0.2, 0.08)], skip="B", color=GRANITE, mat=STONE)
    x = np.linspace(0, L, n + 1)
    w.boxes(fine, [(q - 0.035, q + 0.035, 0.35, LOBBY, 0, 0.05) for q in x], skip="TB", color=FRAME, mat=PAINT)
    w.boxes(fine, [(0, L, z - 0.03, z + 0.03, 0, 0.04) for z in (LOBBY, 3.0)], skip="LR", color=FRAME, mat=PAINT)
    if not entrance:
        return
    m = L / 2
    steel = dict(color=(178, 184, 190), mat=METAL)
    w.boxes(b, [(m - 6.2, m + 6.2, 3.35, 3.75, 0.0, 2.6)], skip="", **steel)
    w.boxes(b, [(m + q - 0.14, m + q + 0.14, -1.0, 3.35, 2.1, 2.38) for q in (-5.8, 5.8)], skip="TB", **steel)
    w.boxes(b, [(m - 5.4, m + 5.4, 3.33, 3.35, 0.4, 2.2)], skip="FTLR", color=(255, 214, 160), mat=LAMP, light=0.35)
    w.boxes(b, [(m - 5.8, m + 5.8, -1.0, 0.36, 0.0, 2.5)], skip="", color=(150, 142, 134), mat=STONE)
    w.boxes(b, [(m - 5.8, m + 5.8, -1.0, 0.18, 2.5, 2.9)], skip="", color=(150, 142, 134), mat=STONE)
    for q in (-3.05, 0.0, 3.05):  # three pairs of doors
        w.boxes(b, [(m + q - 0.98, m + q + 0.98, 0.36, 2.7, 0.03, 0.09)], skip="B", color=(30, 36, 44), mat=GLASS)
        w.boxes(fine, [(m + q + p - 0.04, m + q + p + 0.04, 0.36, 2.74, 0.09, 0.13) for p in (-0.98, 0, 0.98)], skip="TB", **steel)
        w.boxes(fine, [(m + q + p - 0.015, m + q + p + 0.015, 1.0, 1.9, 0.15, 0.18) for p in (-0.14, 0.14)], skip="", **steel)
        w.boxes(fine, [(m + q - 1.0, m + q + 1.0, 2.7, 2.78, 0.09, 0.13)], skip="", **steel)
    w.text(fine, "ONE MEMPHIS PLACE", m, 3.41, 0.24, d=2.61, font="montserrat", weight=600, spacing=0.12, depth=0.03, color=(28, 34, 60), mat=PAINT)


def roof(b, fine, s, outline):
    b.prism(s.polygon(*outline), s.y(61.35), s.y(61.4), color=ROOF, mat=MATTE)
    parapet(b, s, outline, 61.4, TOP - 0.02 - 61.4, thick=0.29, color=(96, 104, 116), mat=PAINT)
    # Plant room along the slant, with a well for the cooling towers behind a screen on its other side.
    room = [(6.6, -15.0), (15.7, -6.6), (-4.9, 15.7), (-14.9, 6.9)]
    s.prism(b, room, 61.3, 66.0, top=False, color=PLANT, mat=PAINT)
    deck(b, s, room, 65.85, (64, 66, 74))
    screen = [(15.8, -6.4), (15.6, -3.0), (15.4, 3.6), (3.6, 15.5), (-4.8, 15.8)]
    for p, q in zip(screen, screen[1:]):
        w = s.face(p, q)
        w.wall(b, 0, w.length, 61.3, 65.9, color=PLANT, mat=PAINT)
        back = s.face(q, p)
        back.wall(b, 0, w.length, 61.3, 65.9, d=-0.0, color=(84, 92, 106), mat=PAINT, ao=0.7)
        w.boxes(b, [(-0.05, w.length + 0.05, 65.85, 65.98, -0.15, 0.06)], skip="B", color=(120, 130, 146), mat=PAINT)
        x = np.arange(0.6, w.length, 1.2)
        w.boxes(fine, [(a - 0.02, a + 0.02, 61.4, 65.85, 0, 0.03) for a in x], skip="TB", color=(52, 62, 80), mat=PAINT)
    for p, q in zip(room, room[1:] + room[:1]):
        w = s.face(p, q)
        w.boxes(b, [(-0.05, w.length + 0.05, 65.84, 66.1, -0.2, 0.06)], skip="B", back=True, color=(120, 130, 146), mat=PAINT)
    turn = np.arctan2(22.3, 20.6)                    # clockwise from above, along the slant
    cell = lambda u, v, lu, lv, z0, z1, **kw: b.box(tuple(s.at(u, v, (z0 + z1) / 2)), (lu, z1 - z0, lv), yaw=s.heading + turn, skip=("-y",), **kw)
    cell(4.7, 9.7, 7.4, 4.6, 61.4, 67.2, color=(160, 178, 190), mat=PAINT)        # cooling towers
    for i in range(3):
        t = (i - 1) * 1.95
        b.lathe([(0.9, 0), (0.9, 0.35), (0.78, 0.35), (0.78, 0.08), (0, 0.08)], tuple(s.at(4.6 + t * 0.68, 10.0 - t * 0.735, 67.2)), sides=16, color=(96, 110, 122), mat=PAINT)
    for u, v in ((9.3, 4.6), (10.35, 3.45), (11.4, 2.3), (12.4, 1.15)):
        cell(u, v, 1.05, 1.35, 61.4, 62.7, color=(206, 210, 208), mat=PAINT)
    # Vents, hatches and a rail for the window cleaners' cradle where the aerial image of 2025 and the lidar agree.
    for u, v, r, h in ((-3.6, 8.5, 0.75, 1.0), (-8.25, 5.2, 0.8, 1.0), (-0.75, 5.2, 0.85, 1.1), (0.35, 1.0, 0.45, 0.7), (-0.95, -0.3, 0.45, 0.6), (4.3, -0.3, 0.55, 0.8), (2.3, -2.2, 0.55, 0.8), (0.2, -4.2, 0.6, 0.8), (7.9, -5.75, 1.1, 1.15), (11.85, -5.4, 0.5, 0.7), (5.75, -11.6, 0.65, 0.9)):
        b.lathe([(r * 0.7, 0), (r * 0.7, h * 0.6), (r, h * 0.6), (r, h), (0, h * 1.15)], tuple(s.at(u, v, 65.85)), sides=12, color=(214, 218, 218), mat=PAINT)
    cell(-3.0, -1.35, 3.0, 3.0, 65.85, 67.1, color=(168, 190, 198), mat=PAINT)
    cell(3.5, 1.15, 1.35, 1.3, 65.85, 66.9, color=(150, 172, 178), mat=PAINT)
    b.beam(s.at(8.2, -11.4, 66.05), s.at(13.5, -6.5, 66.05), 0.6, 0.35, color=(206, 212, 212), mat=PAINT)
    for u, v in ((-20.36, -4.5), (0.3, 22.4), (20.6, 4.9)):  # cameras on short arms over the edge
        a, c = np.array(s.at(u, v, 61.95)), np.array(s.at(u * 1.05, v * 1.05, 62.7))
        fine.tube([tuple(a), tuple((a + c) / 2 + [0, 0.45, 0]), tuple(c)], 0.03, sides=5, color=(190, 194, 200), mat=PAINT)
        fine.box(tuple(c - [0, 0.12, 0]), (0.2, 0.26, 0.2), color=(206, 210, 214), mat=PAINT)
    for u, v in ((-21.3, 17.8), (21.6, -17.4)):
        beacon(b, s, u, v, 62.1)


def pavilion(b, fine, s, g):
    """One storey in the corner the north-east slant leaves free. Lidar gives its outline and height, the walls are assumed."""
    ring = [(17.5, 5.4), (17.5, 22.4), (0.6, 22.4)]
    s.prism(b, ring, 5.95, 6.0, color=(120, 122, 122), mat=MATTE)
    stone = dict(color=(206, 200, 186), mat=CONCRETE)
    for p, q in zip(ring, ring[1:]):
        w = s.face(p, q)
        L = w.length
        w.wall(b, 0, L, 4.2, 6.35, **stone)
        w.wall(b, 0, L, -1.5, 0.3, color=GRANITE, mat=STONE)
        n = max(2, round(L / 4.2))
        x = np.linspace(0, L, n + 1)
        for a, c in zip(x, x[1:]):
            w.wall(b, a + 0.3, c - 0.3, 0.3, 4.2, d=-0.25, part=g["low"], cols=2, rows=1, color=(60, 64, 74), mat=PAINT)
        w.boxes(b, [(max(a - 0.3, 0.0), min(a + 0.3, L), 0.3, 4.2, -0.3, 0.0) for a in x], skip="TB", **stone)
        w.boxes(b, [(0, L, 4.2, 4.22, -0.3, 0.0), (0, L, 0.28, 0.3, -0.3, 0.0)], skip="FLR", **stone)  # lintels from below, sills from above
        w.boxes(b, [(0, L, 6.3, 6.42, -0.3, 0.05)], skip="B", color=(226, 224, 216), mat=PAINT)
        w.boxes(b, [(0, L, 5.95, 6.42, -0.3, 0.0)], skip="FTB", back=True, color=(206, 200, 186), mat=PAINT)
    s.box(b, 14.9, 6.5, 17.3, 22.2, 6.0, 6.45, color=(232, 232, 228), mat=PAINT)
    for u, v, lu, lv, h in ((12.6, 19.2, 2.6, 1.8, 1.3), (12.4, 15.4, 2.2, 2.2, 1.0), (9.0, 19.6, 1.6, 1.4, 0.8)):
        s.box(b, u - lu / 2, v - lv / 2, u + lu / 2, v + lv / 2, 6.0, 6.0 + h, color=(150, 154, 156), mat=PAINT)


def build(b, fine, origin):
    s = Site("omp", origin)
    s.start(b, fine)
    g = windows(b)
    base = FIRST - 13 * S
    outline = []
    for side in (HALF, [turned(p) for p in HALF]):
        for p, q in zip(side, side[1:]):
            w = s.face(p, q)
            skin(b, fine, w, g, base)
            lobby(b, fine, w, g)
        outline += side[:-1]
        q = turned(side[0])
        outline += diagonal(b, fine, s, g, side[-1], q)
    roof(b, fine, s, outline)
    pavilion(b, fine, s, g)
    foot = [(0.0, -22.05), (13.0, -22.05), (16.9, -17.85), (22.05, -17.85), (22.05, 0.1), (17.5, 5.4), (17.5, 22.4), (-12.7, 22.45), (-16.6, 18.25), (-21.75, 18.25), (-21.75, 0.3)]
    detail = "1985, 15 stories of offices behind blue mirror glass at 200 Jefferson Avenue."
    return [s.place("One Memphis Place", detail, outline, 66.5)], [s.world.ring(*foot)]
