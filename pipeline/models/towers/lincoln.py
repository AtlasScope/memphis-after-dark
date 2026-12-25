"""Lincoln American Tower, 1924: white glazed terra cotta all over, a slim tower on a square block, a small Woolworth.

Rows, columns and the crown are measured in a photograph of Court Square whose projection was solved from lidar points
(largest error 6 pixels, about 0.3 m). Plan and roof heights from lidar, rear sides from street photographs of 2023.
"""
import numpy as np
import shapely

from arch import arch_shape, awning, cut_wall, flag, railing
from mesh_format import CONCRETE, FLATS, GLASS, LAMP, MATTE, METAL, PAINT, STONE, WITH_LAMPS, WITH_POWER

from .parts import Site, deck, reflect, shine, tip, urn

WHITE, SHADE, ORNAMENT, FRAME = (222, 218, 208), (210, 205, 193), (204, 198, 184), (74, 92, 88)
TILE, COPPER, REAR = (112, 140, 116), (132, 164, 146), (218, 216, 210)
S = 3.43
U0, V0, U1, V1 = -9.9, -11.4, 12.9, 13.1
T = (-9.7, -4.9, 0.7, 6.2)       # tower up to the ledge
R = (-9.15, -4.35, 0.15, 5.65)   # above it
ROWS = [44.45 - S * k for k in range(10)]   # windows of the block between the friezes, middle heights
BAYS = [2.46 + 2.98 * i for i in range(7)]  # window middles on the long sides, from the left
MAIN = [2.3, 5.7, 9.4, 12.3, 15.25, 18.8, 22.2]  # on Main Street, seen from outside: two, three under the tower, two
LEDGE, EAVES = 67.4, 74.6
W, H = 1.5, 1.95


def windows(b):
    kw = dict(frame=FRAME, glass=(38, 42, 44), blinds=0.55, use=FLATS, bar=0.045)
    return {
        "row": b.glazing(bay=1.62, storey=S, w=W, h=H, recess=0.16, mull=(0, H / 2), seed=0.61, **kw),
        "tall": b.glazing(bay=1.62, storey=2.6, w=W, h=2.5, recess=0.16, mull=(0, 1.25), seed=0.63, **kw),
        "fit": b.glazing(bay=W, storey=H, w=W - 0.02, h=H - 0.02, recess=0.1, mull=(0, H / 2), seed=0.65, **kw),
        "rear": b.glazing(bay=3.0, storey=S, w=1.1, h=1.8, recess=0.16, mull=(0, 0.9), seed=0.67, **kw),
        "wide": b.glazing(bay=1.5, storey=2.4, w=1.44, h=2.3, recess=0.12, mull=(0, 0), seed=0.69, **kw),
        "shop": b.glazing(bay=1.35, storey=2.9, w=1.3, h=2.85, recess=0.06, mull=(0, 2.1), frame=(228, 228, 224), glass=(34, 36, 38), bar=0.05, shop=True, seed=0.71),
        "hall": b.glazing(bay=1.36, storey=0.86, w=1.32, h=0.82, recess=0.05, frame=(232, 232, 228), glass=(30, 34, 36), bar=0.04, use=FLATS, blinds=0.0, seed=0.73),
    }


def rib(half):
    """Section of a pier: a flat middle with two steps down to the windows on either side."""
    q = half
    return [(-q, 0), (-q, 0.1), (-q + 0.16, 0.1), (-q + 0.16, 0.22), (-q + 0.32, 0.22), (-q + 0.32, 0.36), (q - 0.32, 0.36), (q - 0.32, 0.22), (q - 0.16, 0.22), (q - 0.16, 0.1), (q, 0.1), (q, 0)]


def ribbed(b, fine, w, at, rows, z0, z1, g, part="row", h=H, spandrels=True, left=0.0, right=None, end=(0.3, 0.3)):
    """Unbroken piers with windows between them; every spandrel is a panel of upright blocks."""
    at, right = np.asarray(at, float), w.length if right is None else right
    white = dict(color=WHITE, mat=STONE)
    edge = np.r_[left, (at[1:] + at[:-1]) / 2, right]
    w.wall(b, left, right, z0, z1, d=-0.03, **white)
    for c in at:
        w.wall(b, c - 0.81, c + 0.81, min(rows) - S / 2, max(rows) + S / 2, d=0, part=g[part], cols=1, rows=len(rows), color=SHADE, mat=STONE)
    for i, (a, c) in enumerate(zip(np.r_[left, at + 0.76], np.r_[at - 0.76, right])):
        m = (a + c) / 2
        if 0 < i < len(at):
            w.shafts(b, [m], rib((c - a) / 2), z0, z1, top=False, **white)
        else:  # corner piers are wider and flat, with one roll near the window
            first = i == 0
            e0, e1 = (a - end[0], c) if first else (a, c + end[1])
            w.boxes(b, [(e0, e1, z0, z1, 0, 0.12)], skip="TB", **white)
            w.boxes(b, [(e0, e1 - 0.42, z0, z1, 0.12, 0.3) if first else (e0 + 0.42, e1, z0, z1, 0.12, 0.3)], skip="TB", **white)
            r = e1 - 0.3 if first else e0 + 0.3
            w.boxes(b, [(r - 0.1, r + 0.1, z0, z1, 0.12, 0.24)], skip="TB", **white)
    for z in rows:  # sills and the panel under them
        w.moulds(b, at - 0.8, at + 0.8, z - h / 2 - 0.16, [(0, 0), (0.17, 0.02), (0.17, 0.12), (0.0, 0.17)], ends=False, color=WHITE, mat=CONCRETE)
    if spandrels:
        mid = [z - S / 2 - 0.02 for z in rows[:-1]]
        w.boxes(b, [(c - 0.76, c + 0.76, z - 0.52, z + 0.5, 0, 0.05) for c in at for z in mid], skip="LR", color=WHITE, mat=CONCRETE)
        w.boxes(fine, [(c + q - 0.13, c + q + 0.13, z - 0.36, z + 0.36, 0.05, 0.09) for c in at for z in mid for q in (-0.51, -0.17, 0.17, 0.51)], color=WHITE, mat=CONCRETE)
    return edge


def frieze(b, fine, w, at, z0, z1, kind, left=0.0, right=None, over=0.0, end=(0.32, 0.32)):
    """Ornamented band between two mouldings that break forward round the piers."""
    at, right = np.asarray(at, float), w.length if right is None else right
    orn = dict(color=ORNAMENT, mat=CONCRETE)
    piers = [(a, c) for a, c in zip(np.r_[left - end[0], at + 0.78], np.r_[at - 0.78, right + end[1]])]
    h = z1 - z0
    w.boxes(b, [(c - 0.8, c + 0.8, z0 + 0.1, z1 - 0.1, 0, 0.08) for c in at], skip="LR", color=SHADE, mat=CONCRETE)
    w.boxes(b, [(a, c, z0, z1, 0.0, 0.42) for a, c in piers], skip="B", color=WHITE, mat=CONCRETE)
    for z, d in ((z0, 0.5), (z1 - 0.16, 0.6 + over)):
        w.boxes(b, [(a - 0.06, c + 0.06, z, z + 0.16, 0, d) for a, c in piers], skip="", color=WHITE, mat=CONCRETE)
        w.boxes(b, [(c - 0.8, c + 0.8, z, z + 0.16, 0, d - 0.3) for c in at], skip="LR", color=WHITE, mat=CONCRETE)
    mz = (z0 + z1) / 2
    r = min(0.34, h * 0.32)
    if kind == "weave":  # interlaced bands
        t = np.linspace(-0.7, 0.7, 15)
        lines = [shapely.LineString(np.c_[t, p * np.sin(t * np.pi / 0.35 + q) * r * 0.8]).buffer(0.05, quad_segs=1) for p in (1, -1) for q in (0, np.pi / 2)]
        shape = shapely.union_all(lines)
    elif kind == "fan":
        shape = shapely.union_all([shapely.LineString([(0, -r * 0.9), (0.72 * np.cos(q), -r * 0.9 + 1.5 * r * np.sin(q))]).buffer(0.045, cap_style=2) for q in np.linspace(0.25, np.pi - 0.25, 9)])
    elif kind == "scroll":
        shape = shapely.union_all([shapely.Point(q, 0).buffer(r, quad_segs=3).difference(shapely.Point(q, 0).buffer(r * 0.72, quad_segs=3)) for q in (-0.5, 0.0, 0.5)] + [shapely.Point(q, 0).buffer(r * 0.4, quad_segs=2) for q in (-0.5, 0.0, 0.5)])
    else:  # a shield between leaves
        shape = shapely.union_all([shapely.Point(0, 0).buffer(r, quad_segs=3).difference(shapely.Point(0, 0).buffer(r * 0.55, quad_segs=3)), *[shapely.Polygon([(i * r * 0.9, -r * 0.9), (i * 0.72, -r * 0.4), (i * 0.6, r * 0.5), (i * r * 0.9, r * 0.9), (i * r * 1.15, 0)]) for i in (-1, 1)]])
    w.plate(fine, shape, 0.08, 0.15, at=[(c, mz) for c in at], **orn)
    gem = shapely.Polygon([(-0.2, 0), (0, -r), (0.2, 0), (0, r)])
    w.plate(fine, gem, 0.42, 0.49, at=[((a + c) / 2, mz) for a, c in piers], **orn)


def capital(b, w, at, z, up=1.1):
    """Little figures that stand on the ledges in front of the piers."""
    for m in (at[1:] + at[:-1]) / 2:
        tip(b, w, m, z, 0.3, 0.12, 0.62, up * 1.5, color=WHITE, mat=CONCRETE)
        w.boxes(b, [(m - 0.34, m + 0.34, z - 0.25, z + 0.5, 0.1, 0.66)], skip="", color=WHITE, mat=CONCRETE)


def block(b, fine, s, g):
    f = s.faces(U0, V0, U1, V1)
    white = dict(color=WHITE, mat=STONE)
    sides = {"S": BAYS, "N": [22.8 - q for q in BAYS][::-1], "W": MAIN}
    for side, at in sides.items():
        w, at = f[side], np.asarray(at)
        end = {"S": (0.3, 0.0), "N": (0.0, 0.3), "W": (0.3, 0.3)}[side]
        if side == "N":  # a party wall below the neighbour's roof
            w.wall(b, 0, w.length, -1.5, 25.6, color=REAR, mat=PAINT)
            f["W"].boxes(b, [(-0.3, 0.0, 8.5, 25.6, 0.0, 0.3)], skip="FRT", back=True, **white)   # the dressed front ends beside it
            ribbed(b, fine, w, at, ROWS[2:6], 25.6, 38.5, g, end=end)
        else:
            ribbed(b, fine, w, at, ROWS[2:], 12.35, 38.5, g, end=end)
            frieze(b, fine, w, at, 11.2, 12.4, "weave", end=end)
            ribbed(b, fine, w, at, [9.95], 8.5, 11.2, g, part="tall", h=2.5, spandrels=False, end=end)
        frieze(b, fine, w, at, 38.45, 39.8, "fan", end=end)
        ribbed(b, fine, w, at, ROWS[:2], 39.7, 45.75, g, end=end)
        parts = [(at, 0.0, w.length)] if side != "W" else [(at[:2], 0.0, 7.6), (at[5:], 17.1, w.length)]
        for q, a, c in parts:
            frieze(b, fine, w, q, 45.7, 47.95, "shield", left=a, right=c, over=0.2, end=end)
    mansard(b, fine, s, f)


def mansard(b, fine, s, f):
    """Green tiles in courses, round-headed dormers of terra cotta, urns between them."""
    lean, z0, z1 = 1.95, 47.95, 52.3
    m = 7
    rng = np.random.default_rng(24)
    for side, at in (("S", BAYS), ("N", [22.8 - q for q in BAYS][::-1]), ("W", [MAIN[0], MAIN[1], MAIN[5], MAIN[6]])):
        w = f[side]
        spans = [(0.0, w.length)] if side != "W" else [(0.0, V1 - T[3]), (V1 - T[1], w.length)]
        for a, c in spans:
            for r in range(m):
                h0, h1 = r / m, (r + 1) / m
                # The slopes meet over both corners of Main Street; towards the alley they end at a straight wall.
                i0 = (lean * h0 if a == 0 and side != "N" else 0, lean * h0 if c == w.length and side != "S" else 0)
                i1 = (lean * h1 if a == 0 and side != "N" else 0, lean * h1 if c == w.length and side != "S" else 0)
                p = [w.pts(a + i0[0], z0 + (z1 - z0) * h0, -lean * h0 + 0.05), w.pts(c - i0[1], z0 + (z1 - z0) * h0, -lean * h0 + 0.05), w.pts(c - i1[1], z0 + (z1 - z0) * h1, -lean * h1), w.pts(a + i1[0], z0 + (z1 - z0) * h1, -lean * h1)]
                b.flat(p, [(0, 1, 2, 3)], color=np.array(TILE) * (1 + rng.normal(0, 0.035)), mat=PAINT)
            w.boxes(b, [(a + (lean if a == 0 and side != "N" else 0), c - (lean if c == w.length and side != "S" else 0), z1 - 0.1, z1 + 0.2, -lean - 0.3, -lean + 0.12)], skip="", back=True, color=COPPER, mat=METAL)
        for c in at:
            dormer(b, fine, w, c)
        if side != "S":  # tiles over the hip where two slopes meet
            v0, v1 = (V0, V0 + lean) if side == "W" else (V1, V1 - lean)
            b.beam(s.at(U0 - 0.03, v0 - np.sign(v1 - v0) * 0.03, z0), s.at(U0 + lean, v1, z1 + 0.02), 0.2, 0.12, color=TILE, mat=PAINT)
        between = [(p + q) / 2 for p, q in zip(at, at[1:]) if q - p < 4]
        for c in [0.35, *between, w.length - 0.35]:
            urn(b, w.pts(c, 47.95, 0.15), 1.75, 0.36, WHITE, mat=CONCRETE)
    top = [(U0 + lean, V0 + lean), (U1, V0 + lean), (U1, V1 - lean), (U0 + lean, V1 - lean)]
    court = shapely.Polygon(s.ring((2.3, 0.8), (U1 + 0.1, 0.8), (U1 + 0.1, 5.2), (2.3, 5.2)))
    b.prism(s.polygon(*top).difference(court), s.y(51.98), s.y(52.0), color=(166, 164, 158), mat=MATTE, ao=0.9)
    # White rail along the edge of the flat roof.
    e = [(*s.f(u, v), s.y(52.0)) for u, v in ((U0 + lean + 0.2, T[1] - 0.6), (U0 + lean + 0.2, V0 + lean + 0.3), (U1 - 0.3, V0 + lean + 0.3), (U1 - 0.3, 0.4))]
    railing(fine, e, h=1.1, kind="rails", color=(214, 216, 214))


def dormer(b, fine, w, c):
    """Round-headed window in a white frame that stands on the cornice."""
    kw = dict(color=WHITE, mat=CONCRETE)
    frame = arch_shape(0, 1.75, 47.95, 51.0, steps=8).difference(arch_shape(0, 1.05, 48.3, 50.65, steps=8))
    w.plate(b, frame, -1.35, 0.12, at=((c, 0),), **kw)
    w.plate(b, arch_shape(0, 1.05, 48.3, 50.65, steps=8), -0.08, -0.06, at=((c, 0),), color=(40, 44, 46), mat=GLASS)
    w.boxes(b, [(c - 0.52, c + 0.52, 49.4, 49.5, -0.06, 0.0)], color=FRAME, mat=PAINT)
    ring = shapely.Point(0, 50.12).buffer(1.02, quad_segs=5).difference(shapely.Point(0, 50.12).buffer(0.84, quad_segs=5)).intersection(shapely.box(-2, 50.12, 2, 52))
    w.plate(b, ring, -1.2, 0.26, at=((c, 0),), **kw)
    tip(fine, w, c, 51.1, 0.16, -0.1, 0.2, 0.45, **kw)


def tower(b, fine, s, g):
    """Three windows a side, a ledge with figures at 67 m, a balustrade at 75 m with a gable in the middle of each side."""
    white = dict(color=WHITE, mat=STONE)
    lower, upper = s.faces(*T), s.faces(*R)
    for side in "WSNE":
        w, q = lower[side], upper[side]
        mid = w.length / 2
        at = np.array([mid - 2.88, mid, mid + 2.88])
        rows = [64.35, 60.95, 57.5, 54.15]
        if side == "W":
            rows = rows + [50.85, 47.6]
            z0 = 45.75
        else:
            z0 = 51.9
            if side != "E":  # the slope of the mansard leaves the foot of the tower open beside it
                w.wall(b, *((0.0, 2.2) if side == "S" else (w.length - 2.2, w.length)), 47.7, z0, **white)
        rows = [rows[0] - S * k for k in range(len(rows))]
        ribbed(b, fine, w, at, rows, z0, 66.0, g)
        capital(b, w, at, 59.3)
        frieze(b, fine, w, at, 65.95, LEDGE, "shield")
        # Upper part, half a metre further in.
        c2 = at - (w.length - q.length) / 2
        top = [71.6, 68.4]
        attic(b, q, c2, top, LEDGE, 73.35, g)
        frieze(b, fine, q, c2, 73.3, EAVES, "shield")
        w.boxes(b, [(0.0, w.length, LEDGE - 0.2, LEDGE, -0.6, 0.3)], skip="", color=WHITE, mat=CONCRETE)
        capital(b, q, c2, LEDGE + 0.2, up=0.9)
        for c in (0.35, q.length - 0.35):  # eagles at the corners of the ledge
            tip(b, w, c + (0.2 if c < 1 else 0.9), LEDGE, 0.42, -0.35, 0.3, 2.2, color=WHITE, mat=CONCRETE)
    first = len(b.p), len(fine.p)
    for side, q in upper.items():
        balustrade(b, fine, q)
        if side != "E":
            gable(b, fine, q, g)
    ring = [(R[0], R[1]), (R[2], R[1]), (R[2], R[3]), (R[0], R[3])]
    deck(b, s, ring, EAVES - 0.05, color=(150, 148, 142))
    for u, v in ring:
        i, j = (0.32 if u < -4 else -0.32), (0.32 if v < 0 else -0.32)
        s.box(b, u + i - 0.4, v + j - 0.4, u + i + 0.4, v + j + 0.4, EAVES, 76.0, color=WHITE, mat=CONCRETE)
        urn(b, s.at(u + i, v + j, 76.0), 1.2, 0.36, WHITE, mat=CONCRETE)
    # Stair house on the east side.
    for w in s.faces(-2.7, -1.7, 0.45, 2.7).values():
        w.grid(b, 0, w.length, EAVES, 79.3, color=WHITE, mat=STONE)
    s.box(b, -2.7, -1.7, 0.45, 2.7, 79.2, 79.3, color=WHITE, mat=STONE)
    s.box(b, -2.8, -1.8, 0.55, 2.8, 78.9, 79.15, skip=(), color=WHITE, mat=CONCRETE)
    roof(b, fine, s)
    # Photographs of 2015 and 2022 show the storeys below dark. The light comes from the roof: glaring on the stair house to
    # the south and north, then up the green slopes, and a weaker one by the river gable.
    lamps = [(s.at(u, v, 75.3), cd) for u, v, cd in ((-0.9, -3.35, 420), (-0.9, 4.45, 420), (-8.3, 4.3, 160))]
    for (x, y, z), _ in lamps:
        fine.box((x, y - 0.15, z), (0.5, 0.35, 0.4), yaw=s.heading, color=(46, 48, 50), mat=PAINT)
    shine(b, first[0], lamps)
    shine(fine, first[1], lamps)


def attic(b, w, at, rows, z0, z1, g):
    """The two storeys above the ledge: the same piers, a little slimmer."""
    white = dict(color=WHITE, mat=STONE)
    edges = np.r_[0.0, at + 0.76], np.r_[at - 0.76, w.length]
    for c in at:
        for z in rows:
            w.wall(b, c - W / 2, c + W / 2, z - H / 2, z + H / 2, d=0.0, part=g["fit"], cols=1, rows=1, color=SHADE, mat=STONE)
        cuts = [z0, *[q for z in rows[::-1] for q in (z - H / 2, z + H / 2)], z1]
        for a, e in zip(cuts[::2], cuts[1::2]):
            w.wall(b, c - 0.76, c + 0.76, a, e, d=0.02, **white)
        w.moulds(b, [c - 0.8] * len(rows), [c + 0.8] * len(rows), [z - H / 2 - 0.16 for z in rows], [(0, 0), (0.17, 0.02), (0.17, 0.12), (0.0, 0.17)], ends=False, color=WHITE, mat=CONCRETE)
    for i, (a, c) in enumerate(zip(*edges)):
        if 0 < i < len(at):
            w.shafts(b, [(a + c) / 2], rib((c - a) / 2), z0, z1, top=False, **white)
        else:
            e0, e1 = (a - 0.3, c) if i == 0 else (a, c + 0.3)
            w.boxes(b, [(e0, e1, z0, z1, 0, 0.12), (e0, e1 - 0.42, z0, z1, 0.12, 0.3) if i == 0 else (e0 + 0.42, e1, z0, z1, 0.12, 0.3)], skip="TB", **white)


def balustrade(b, fine, w):
    kw = dict(color=WHITE, mat=CONCRETE)
    m = w.length / 2
    spans = [(0.7, m - 1.75), (m + 1.75, w.length - 0.7)]
    w.boxes(b, [(a, c, z, z + h, 0.02, 0.38) for a, c in spans for z, h in ((75.7, 0.25), (EAVES, 0.14))], skip="", back=True, **kw)
    for a, c in spans:
        n = int((c - a) / 0.34)
        for k in range(n):
            fine.lathe([(0.07, 0), (0.11, 0.3), (0.06, 0.6), (0.09, 0.98)], center=w.pts(a + (k + 0.5) * (c - a) / n, EAVES + 0.13, 0.2), sides=6, **kw)


def gable(b, fine, w, g):
    """Attic window under a steep Gothic gable between two pinnacles."""
    m = w.length / 2
    kw = dict(color=WHITE, mat=CONCRETE)
    body = shapely.Polygon([(-1.7, EAVES), (1.7, EAVES), (1.7, 76.9), (0.95, 77.5), (0.0, 79.0), (-0.95, 77.5), (-1.7, 76.9)])
    hole = shapely.box(-0.75, 74.95, 0.75, 76.65)
    w.plate(b, body.difference(hole), -1.6, 0.3, at=((m, 0),), **kw)
    w.wall(b, m - 0.75, m + 0.75, 74.95, 76.65, d=0.1, part=g["fit"], cols=1, rows=1, color=SHADE, mat=STONE)
    w.boxes(b, [(m + i * 1.45 - 0.28, m + i * 1.45 + 0.28, EAVES, 77.3, 0.0, 0.55) for i in (-1, 1)], skip="B", **kw)
    for i in (-1, 1):
        tip(b, w, m + i * 1.45, 77.3, 0.26, 0.02, 0.52, 1.5, **kw)
        w.plate(b, shapely.Polygon([(i * 1.2, 77.25), (i * 0.05, 79.15), (i * 0.05, 78.8), (i * 1.0, 77.2)]), 0.0, 0.48, at=((m, 0),), **kw)
    tip(b, w, m, 78.95, 0.16, 0.1, 0.42, 0.9, **kw)
    boss = shapely.Point(0, 77.55).buffer(0.42, quad_segs=3).difference(shapely.Point(0, 77.55).buffer(0.24, quad_segs=3))
    w.plate(fine, boss, 0.3, 0.4, at=((m, 0),), **kw)


def roof(b, fine, s):
    """Standing-seam copper on a flared pyramid, a small open cupola and the flagpole."""
    c = (-4.72, 0.65)
    steps = [(4.2, 74.8), (3.3, 76.9), (2.45, 79.5), (1.7, 82.2), (1.25, 83.7)]
    copper = dict(color=COPPER, mat=PAINT)
    square = lambda h: [(c[0] - h, c[1] - h), (c[0] + h, c[1] - h), (c[0] + h, c[1] + h), (c[0] - h, c[1] + h)]
    for (h0, z0), (h1, z1) in zip(steps, steps[1:]):
        lo, hi = square(h0), square(h1)
        for i in range(4):
            j = (i + 1) % 4
            pt = lambda t, h: s.at(*[(lo[i][q] + (lo[j][q] - lo[i][q]) * t) * (1 - h) + (hi[i][q] + (hi[j][q] - hi[i][q]) * t) * h for q in (0, 1)], z0 + (z1 - z0) * h)
            for t in range(6):
                for h in (0.0, 0.5):  # small pieces, for the light that climbs it
                    b.flat([pt(t / 6, h), pt((t + 1) / 6, h), pt((t + 1) / 6, h + 0.5), pt(t / 6, h + 0.5)], [(0, 1, 2, 3)], **copper)
            n = 8
            for k in range(n + 1):
                t = k / n
                p = [lo[i][q] + (lo[j][q] - lo[i][q]) * t for q in (0, 1)]
                r = [hi[i][q] + (hi[j][q] - hi[i][q]) * t for q in (0, 1)]
                fine.beam(s.at(*p, z0 + 0.03), s.at(*r, z1 + 0.03), 0.06, 0.1, color=(150, 184, 166), mat=PAINT)
    green = dict(color=(104, 128, 117), mat=PAINT, light=0.0022)
    s.box(b, c[0] - 1.45, c[1] - 1.45, c[0] + 1.45, c[1] + 1.45, 83.55, 84.0, skip=(), **green)
    s.box(b, c[0] - 1.3, c[1] - 1.3, c[0] + 1.3, c[1] + 1.3, 83.3, 83.55, skip=(), **green)
    ring = square(0.95)
    for p, q in zip(ring, ring[1:] + ring[:1]):
        w, side = s.face(p, q), shapely.box(0, 84.0, 1.9, 87.1).difference(arch_shape(0.95, 1.0, 84.6, 86.7, steps=8))
        w.plate(b, side, -0.22, 0.0, **green)
        s.face(q, p).plate(b, side, 0.21, 0.22, **green)   # its inner side, seen through the arch opposite
        # Warm light at its foot and under its eaves, as in January 2015.
        w.boxes(b, [(-0.04, 1.94, z, z + 0.13, 0.0, 0.04) for z in (84.0, 86.95)], skip="", color=(255, 206, 140), mat=LAMP, light=0.011)
    ring = [(*s.f(u, v), s.y(84.0)) for u, v in [*square(1.36), square(1.36)[0]]]
    railing(fine, ring, h=1.0, kind="bars", color=(86, 116, 102), post=0.9, step=0.2)
    s.box(b, c[0] - 1.4, c[1] - 1.4, c[0] + 1.4, c[1] + 1.4, 87.1, 87.45, skip=(), **green)
    for i in range(4):
        q0, q1 = square(1.4), square(0.25)
        j = (i + 1) % 4
        b.flat([s.at(*q0[i], 87.45), s.at(*q0[j], 87.45), s.at(*q1[j], 88.1), s.at(*q1[i], 88.1)], [(0, 1, 2, 3)], color=COPPER, mat=PAINT)
    p = s.f(*c)
    b.tube([(p[0], s.y(88.0), -p[1]), (p[0], s.y(95.0), -p[1])], [0.09, 0.045], sides=6, color=(224, 224, 220), mat=PAINT)
    b.lathe([(0, 0), (0.13, 0.13), (0, 0.26)], center=(p[0], s.y(95.0), -p[1]), sides=8, color=(206, 176, 96), mat=METAL)
    flag(fine, p, s.y(94.6), w=2.6, h=1.7, heading=2.6)


def rear(b, fine, s, g):
    """The east side: plain white plaster, a narrow court between two wings, steel stairs."""
    plain, z1 = dict(color=REAR, mat=PAINT), 52.3
    south = s.face((U1, V0), (U1, 0.8))
    north = s.face((U1, 5.2), (U1, V1))
    for w in (south, north):  # the ends follow the slope of the roof on the streets
        L, lean = w.length, 1.95
        a, c, e = (lean, L, 0) if w is south else (0, L - lean, L)
        w.wall(b, 0, L, -1.5, 48.0, **plain)
        w.wall(b, a, c, 48.0, z1, **plain)
        i = a if w is south else c
        w.plate(b, shapely.Polygon([(e, 48.0), (i, 48.0), (i, z1)]), -0.1, 0.0, **plain)
        w.boxes(b, [(a, c, 51.9, z1, -0.25, 0.0)], skip="FB", back=True, **plain)
    south.boxes(b, [(0, south.length, z, z + 0.05, 0, 0.012) for z in np.arange(6.5, 48, 5.2)], skip="LRTB", color=(190, 188, 182))
    # Court.
    for p, q in (((U1, 0.8), (2.3, 0.8)), ((2.3, 5.2), (U1, 5.2))):
        w = s.face(p, q)
        w.wall(b, 0, w.length, 16.6, z1, part=g["rear"], cols=3, rows=10, margin=0.8, **plain)
        w.boxes(b, [(0, w.length, 51.9, z1, -0.25, 0.0)], skip="FB", back=True, **plain)
    w = s.face((2.3, 0.8), (2.3, 5.2))
    w.wall(b, 0, w.length, 16.6, z1, part=g["rear"], cols=1, rows=10, **plain)
    w.boxes(b, [(-0.25, w.length + 0.25, 51.9, z1, -0.25, 0.0)], skip="FB", back=True, **plain)
    deck(b, s, [(2.3, 0.8), (U1, 0.8), (U1, 5.2), (2.3, 5.2)], 16.6, color=(120, 118, 112), ao=0.4)
    low = s.face((U1, 0.8), (U1, 5.2))
    low.wall(b, 0, low.length, -1.5, 16.6, **plain)
    # Lattice strut across the court.
    steel = dict(color=(206, 206, 200), mat=PAINT)
    for z in (39.1, 39.7):
        fine.beam(s.at(U1 - 0.6, 0.8, z), s.at(U1 - 0.6, 5.2, z), 0.12, 0.1, **steel)
    for k in range(8):
        fine.beam(s.at(U1 - 0.6, 0.8 + 0.55 * k, 39.1 + 0.6 * (k % 2)), s.at(U1 - 0.6, 1.35 + 0.55 * k, 39.7 - 0.6 * (k % 2)), 0.05, 0.05, **steel)
    # Outside stairs on the north wing, one flight a storey.
    a, c = 1.0, 6.4
    for k in range(8):
        z = 46.2 - S * k
        if z < 25:
            break
        north.boxes(b, [(a, c, z - 0.14, z, 0, 1.25)], skip="", **steel)
        railing(fine, [(*north.plan(a, 1.2), s.y(z)), (*north.plan(c, 1.2), s.y(z))], h=1.05, kind="rails", color=(206, 206, 200))
        p, q = (a + 0.5, c - 0.5) if k % 2 else (c - 0.5, a + 0.5)
        fine.beam(north.pts(p, z - S, 0.7), north.pts(q, z, 0.7), 0.8, 0.14, **steel)
        north.boxes(fine, [(m - 0.55, m + 0.55, z + 0.1, z + 2.2, 0, 0.04) for m in (1.9, 5.2)], color=(62, 66, 68), mat=GLASS)
    north.boxes(b, [(q - 0.07, q + 0.07, 25.0, 47.3, 1.15, 1.27) for q in (a, c)], **steel)
    # Ladder on the wall above.
    north.boxes(fine, [(3.0, 3.05, 47.0, 53.4, 0.1, 0.15), (3.5, 3.55, 47.0, 53.4, 0.1, 0.15), *[(3.0, 3.55, z, z + 0.04, 0.1, 0.14) for z in np.arange(47.2, 53.3, 0.35)]], skip="", **steel)
    s.box(b, 2.3, 6.0, 6.8, 8.9, 52.0, 53.8, color=(214, 212, 206), mat=PAINT)


def base(b, fine, s, g):
    """Second storey, shops with blue awnings, and the portal on Main Street."""
    white, foot = dict(color=WHITE, mat=STONE), dict(color=(206, 200, 188), mat=STONE)
    f = s.faces(U0, V0, U1, V1)
    for side in "SW":
        w = f[side]
        at = np.asarray(BAYS if side == "S" else MAIN)
        out = 0.36
        # Scroll frieze over the second storey.
        L = w.length
        for a, c in ([(0.0, L)] if side == "S" else [(0.0, 7.4), (17.1, L)]):  # the portal breaks it
            i, j = (0.4 if a == 0 and side == "S" else 0.0), (0.4 if c == L and side == "W" else 0.0)
            w.boxes(b, [(a - i, c + j, 7.0, 8.55, -0.05, 0.4)], skip="TB", color=WHITE, mat=CONCRETE)
            w.moulds(b, a - i * 1.4, c + j * 1.4, 8.2, [(0.4, 0), (0.55, 0.08), (0.62, 0.25), (0.62, 0.34), (0.0, 0.42)], color=WHITE, mat=CONCRETE)
            w.moulds(b, a - i * 1.12, c + j * 1.12, 6.98, [(0.36, 0), (0.48, 0.05), (0.48, 0.16), (0.4, 0.2)], color=WHITE, mat=CONCRETE)
        if side == "S":
            groups = [(at[0] - 0.8, at[1] + 0.8), (at[2] - 0.8, at[6] + 0.8)]
        else:
            groups = [(at[0] - 0.8, at[1] + 0.8), (at[5] - 0.8, at[6] + 0.8)]
        for a, c in groups:
            n = max(1, int((c - a) / 0.86))
            r = (c - a) / n
            curl = shapely.union_all([shapely.Point(0, 0).buffer(0.33, quad_segs=4).difference(shapely.Point(0, 0).buffer(0.23, quad_segs=4)), shapely.Point(0.02, 0).buffer(0.12, quad_segs=3), shapely.Polygon([(0.3, 0.05), (0.52, 0.3), (0.42, -0.02)]), shapely.Polygon([(-0.3, -0.05), (-0.52, -0.3), (-0.42, 0.02)])])
            w.plate(fine, curl, 0.4, 0.47, at=[(a + (k + 0.5) * r, 7.68) for k in range(n)], color=ORNAMENT, mat=CONCRETE)
        # Storey behind: openings and shops.
        x0 = lambda q: q + out
        holes, shops = [], []
        if side == "S":
            holes = [shapely.box(x0(c) - 0.95, s.y(5.0), x0(c) + 0.95, s.y(7.0)) for c in at]
            shops = [shapely.box(x0(c) - 1.05, s.y(-1.6), x0(c) + 1.05, s.y(3.9)) for c in at]
        else:
            holes = [shapely.box(x0(a), s.y(4.95), x0(c), s.y(6.95)) for a, c in ((1.2, 6.9), (17.6, 23.3))]
            shops = [shapely.box(x0(a), s.y(-1.6), x0(c), s.y(3.9)) for a, c in ((1.2, 6.9), (17.6, 23.3))]
        p, q = w.plan(-out, out), w.plan(w.length, out)
        if side == "W":  # the portal takes the middle
            for a, c in ((0.0, 7.45), (17.05, w.length + out)):
                keep = [shapely.affinity.translate(h, -(a + out)) for h in (*holes, *shops)]
                keep = [h.intersection(shapely.box(0, -99, c - a, 99)) for h in keep]
                keep = [h for h in keep if not h.is_empty and h.area > 0.1]
                pp, qq = w.plan(a, out), w.plan(c, out)
                hi = [h for h in keep if h.bounds[1] > s.y(4)]
                lo = [h for h in keep if h.bounds[1] < s.y(4)]
                cut_wall(b, pp, qq, s.y(4.3), s.y(7.0), hi, depth=0.4, behind=dict(part=g["wide"], color=(222, 222, 218), mat=PAINT), **white)
                cut_wall(b, pp, qq, s.y(-1.6), s.y(4.3), lo, depth=0.6, behind=dict(color=(40, 42, 44), mat=PAINT), **white)
        else:
            cut_wall(b, p, q, s.y(4.3), s.y(7.0), holes, depth=0.4, behind=dict(part=g["wide"], cols=1, rows=1, color=(222, 222, 218), mat=PAINT), **white)
            cut_wall(b, p, q, s.y(-1.6), s.y(4.3), shops, depth=0.6, behind=dict(color=(40, 42, 44), mat=PAINT), **white)
        # Both fronts stand out from the wall: close the ends towards the neighbours.
        w.boxes(b, [(L - 0.3, L, -1.6, 7.0, -0.05, out)] if side == "S" else [(0, 7.45, -1.6, 7.0, -0.05, out), (17.05, L, -1.6, 7.0, -0.05, out)], skip="FTB", **white)
        for h in shops:
            a, c = h.bounds[0] - out, h.bounds[2] - out
            w.wall(b, a, c, 0.0, 2.95, d=out - 0.55, part=g["shop"], rows=1, color=(226, 226, 222), mat=PAINT)
            w.boxes(b, [(a, c, 3.7, 4.1, out - 0.5, out - 0.1)], color=(232, 230, 224), mat=PAINT)
            i, j = w.plan(a, out + 0.02), w.plan(c, out + 0.02)
            awning(b, i, j, s.y(3.95), out=1.25, drop=0.95, color=(34, 58, 128), valance=0.28)
        w.boxes(b, [(a, c, -1.6, 0.9, out, out + 0.07) for a, c in _between([(h.bounds[0] - out, h.bounds[2] - out) for h in shops], *((-out, L) if side == "S" else (0, L + out))) if side == "S" or not 7 < (a + c) / 2 < 17.5], **foot)
    portal(b, fine, s, f["W"], g)


def _between(spans, a, c):
    e = [a, *[q for s in spans for q in s], c]
    return list(zip(e[::2], e[1::2]))


def portal(b, fine, s, w, g):
    """Segmental arch three storeys high with a clock, between two slender octagonal turrets."""
    m, d = 12.25, 0.45
    white, orn = dict(color=WHITE, mat=STONE), dict(color=ORNAMENT, mat=CONCRETE)
    a0, a1 = 7.4, 17.1
    # Segment: 5.3 m wide, springing at 7.2 m, crown at 9.1 m.
    seg = lambda half, z, rise, top, bottom: shapely.Polygon([(-half, bottom), (half, bottom), *[(half * np.cos(t), z + rise * np.sin(t)) for t in np.linspace(0, np.pi, 17)]])
    hole = shapely.affinity.translate(seg(2.65, s.y(7.4), 1.7, 0, s.y(-1.6)), m - a0)
    cut_wall(b, w.plan(a0, d), w.plan(a1, d), s.y(-1.6), s.y(12.3), [hole], depth=0.75, behind=None, reveal=dict(color=SHADE), **white)
    w.boxes(b, [(a0, a1, -1.6, 12.3, 0.0, d)], skip="FTB", **white)
    back = d - 0.72
    w.wall(b, m - 2.7, m + 2.7, -1.6, 9.3, d=back, color=WHITE, mat=STONE)
    for half, r0, r1, out in ((2.65, 0.3, 0.42, 0.06), (2.65, 0.75, 1.12, 0.12)):  # mouldings that follow the arch
        band = seg(half + r1, 7.4, 1.7 + r1, 0, 0.6).difference(seg(half + r0, 7.4, 1.7 + r0, 0, 0.0))
        w.plate(b, band, d, d + out, at=((m, 0),), **orn)
    beads = [(m + i * (2.65 + 0.93), z) for i in (-1, 1) for z in np.arange(0.9, 7.3, 0.3)] + [(m + 3.58 * np.cos(t), 7.4 + 2.63 * np.sin(t)) for t in np.linspace(0.1, np.pi - 0.1, 26)]
    w.plate(fine, shapely.Point(0, 0).buffer(0.1, quad_segs=2), d + 0.12, d + 0.19, at=beads, **orn)
    # Doors, lintel with the name, window wall, clock panel and lights under the arch.
    w.boxes(b, [(m - 2.65, m + 2.65, 2.45, 3.5, back, back + 0.3)], skip="", **white)
    w.boxes(b, [(m - 2.65, m - 2.0, -1.6, 2.45, back, back + 0.3), (m + 2.0, m + 2.65, -1.6, 2.45, back, back + 0.3)], **white)
    w.text(fine, "COURT SQUARE CENTER", m, 3.0, 0.21, d=back + 0.305, font="cinzel", weight=600, spacing=0.03, depth=0.012, color=(150, 142, 128))
    w.wall(b, m - 2.0, m + 2.0, 0.0, 2.4, d=back + 0.05, part=g["shop"], cols=3, rows=1, color=(230, 230, 226), mat=PAINT)
    w.boxes(b, [(m - 2.0, m + 2.0, -1.6, 0.02, back, back + 0.3)], color=(150, 146, 138), mat=STONE)
    w.wall(b, m - 2.45, m + 2.45, 3.6, 7.05, d=back + 0.04, part=g["hall"], cols=4, rows=4, color=(232, 232, 228), mat=PAINT)
    w.boxes(b, [(m + q - 0.16, m + q + 0.16, 3.55, 7.1, back, back + 0.2) for q in (-1.35, 1.35)], **white)
    w.boxes(b, [(m - 2.65, m + 2.65, 7.05, 8.0, back, back + 0.22)], skip="", **white)
    glassy = seg(2.5, 7.4, 1.55, 0, 7.0).difference(shapely.Point(0, 8.0).buffer(1.05, quad_segs=6))
    for q0, q1 in ((-2.5, -1.62), (-1.5, -0.1), (0.1, 1.5), (1.62, 2.5)):
        w.plate(b, glassy.intersection(shapely.box(q0, 8.02, q1, 9.2)), back + 0.02, back + 0.05, at=((m, 0),), color=(48, 56, 60), mat=GLASS)
    hood = shapely.Point(0, 7.95).buffer(0.92, quad_segs=6).intersection(shapely.box(-2, 7.4, 2, 9.2))
    w.plate(b, hood, back + 0.1, back + 0.36, at=((m, 0),), **white)
    w.plate(b, shapely.Point(0, 0).buffer(0.68, quad_segs=6), back + 0.36, back + 0.4, at=((m, 7.9),), **orn)
    w.plate(b, shapely.Point(0, 0).buffer(0.46, quad_segs=6), back + 0.4, back + 0.42, at=((m, 7.9),), color=(240, 238, 230), mat=PAINT, light=0.03, prog=WITH_POWER)
    ticks = [shapely.affinity.rotate(shapely.box(-0.022, 0.33, 0.022, 0.43), -30 * k, origin=(0, 0)) for k in range(12)]
    hands = [shapely.affinity.rotate(shapely.box(-0.025, -0.06, 0.025, 0.36), 0, origin=(0, 0)), shapely.affinity.rotate(shapely.box(-0.03, -0.06, 0.03, 0.24), -90, origin=(0, 0))]
    w.plate(fine, shapely.union_all([*ticks, *hands]), back + 0.42, back + 0.43, at=((m, 7.9),), color=(28, 28, 30), mat=PAINT)
    for i in (-1, 1):  # two seated figures lean on the clock
        body = shapely.union_all([shapely.Point(i * 0.86, 8.05).buffer(0.13, quad_segs=3), shapely.Polygon([(i * 0.72, 7.95), (i * 1.02, 7.92), (i * 1.16, 7.5), (i * 1.62, 7.4), (i * 1.66, 7.12), (i * 0.72, 7.12), (i * 0.66, 7.5)]), shapely.Polygon([(i * 0.76, 7.85), (i * 0.5, 8.1), (i * 0.55, 7.75)])])
        w.plate(fine, body, back + 0.22, back + 0.42, at=((m, 0),), **white)
        w.plate(fine, shapely.Point(i * 2.1, 7.52).buffer(0.26, quad_segs=3).difference(shapely.Point(i * 2.1, 7.52).buffer(0.14, quad_segs=3)), back + 0.22, back + 0.3, at=((m, 0),), **orn)
    # Turrets on corbels, crowned with urns; balustrade between them.
    for q in (m - 4.55, m + 4.55):
        c = w.pts(q, 0, d + 0.1)
        b.lathe([(0.0, 5.55), (0.18, 5.7), (0.22, 6.0), (0.62, 6.5), (0.62, 6.75), (0.5, 6.85), (0.5, 8.1), (0.62, 8.2), (0.62, 8.45), (0.48, 8.55), (0.48, 11.6), (0.66, 11.85), (0.66, 12.1), (0.5, 12.2), (0.5, 13.5), (0.68, 13.7), (0.6, 13.85), (0.0, 14.0)], center=c, sides=8, color=WHITE, mat=CONCRETE)
        urn(b, (c[0], c[1] + 13.9, c[2]), 2.0, 0.42, WHITE, mat=CONCRETE)
    w.moulds(b, a0, a1, 11.85, [(d, 0), (d + 0.35, 0.12), (d + 0.42, 0.4), (0.0, 0.45)], color=WHITE, mat=CONCRETE)
    w.boxes(b, [(m - 4.1, m + 4.1, 13.2, 13.42, d - 0.02, d + 0.34)], skip="", color=WHITE, mat=CONCRETE)
    w.boxes(b, [(m + q - 0.42, m + q + 0.42, 11.75, 13.65, d - 0.1, d + 0.46) for q in (-1.45, 1.45)], skip="", color=WHITE, mat=CONCRETE)
    for q in (-1.45, 1.45):
        urn(b, w.pts(m + q, 13.65, d + 0.18), 1.0, 0.26, WHITE, mat=CONCRETE)
        tip(b, w, m + q, 11.75, 0.42, d - 0.1, d + 0.46, -0.8, lean=0.3, color=WHITE, mat=CONCRETE)
    for q in np.arange(-3.95, 4.0, 0.3):
        if abs(abs(q) - 1.45) > 0.5:
            fine.lathe([(0.07, 0), (0.12, 0.3), (0.06, 0.6), (0.09, 0.92)], center=w.pts(m + q, 12.29, d + 0.16), sides=6, color=WHITE, mat=CONCRETE)
    crest = shapely.union_all([shapely.Point(0, 10.55).buffer(0.42, quad_segs=4), *[shapely.Polygon([(i * 0.3, 10.9), (i * 0.62, 10.75), (i * 1.5, 10.2), (i * 0.5, 10.25)]) for i in (-1, 1)]])
    w.plate(fine, crest, d, d + 0.2, at=((m, 0),), **orn)
    for q in (m - 4.5, m + 4.5):  # iron lanterns
        c = w.pts(q, 3.55, d + 0.35)
        fine.lathe([(0.0, -0.3), (0.14, -0.1), (0.24, 0.0), (0.24, 0.14)], center=c, sides=8, color=(44, 44, 46), mat=METAL)
        fine.lathe([(0.19, 0.14), (0.19, 0.72), (0.0, 0.74)], center=c, sides=8, color=(255, 226, 178), mat=LAMP, light=0.9, prog=WITH_LAMPS)
        fine.lathe([(0.27, 0.74), (0.2, 0.98), (0.08, 1.06), (0.0, 1.5)], center=c, sides=8, color=(44, 44, 46), mat=METAL)


def build(b, fine, origin):
    s = Site("lincoln", origin)
    s.start(b, fine)
    g = windows(b)
    block(b, fine, s, g)
    tower(b, fine, s, g)
    rear(b, fine, s, g)
    base(b, fine, s, g)
    for mesh in (b, fine):
        reflect(mesh)
    ring = [(U0, V0), (U1, V0), (U1, V1), (U0, V1)]
    detail = "1924, Isaac Albert Baum, 22 stories in white glazed terra cotta, after the Woolworth Building in New York. Apartments since 2009."
    top = [(T[0], T[1]), (T[2], T[1]), (T[2], T[3]), (T[0], T[3])]
    return [s.place("Lincoln American Tower", detail, ring, 52.5, key="lincoln_block"), s.place("Lincoln American Tower", detail, top, 88.5)], [s.world.ring(*ring)]
