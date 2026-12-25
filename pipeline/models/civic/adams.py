"""Adams Avenue between Main and Second: the old Central Police Station, Fire Engine House No. 1 with the museum, and the
narrow Crump Building. Fronts from photographs of 2023, roofs and heights from the lidar.

The police station has stood empty since the city sold it: its windows never light up.
"""
import numpy as np
import shapely

from classic import *
from town import equipment_on

LIME = (199, 202, 194)
AGED = (170, 171, 163)
L = dict(color=LIME, mat=STONE)
P = dict(color=LIME, mat=MATTE)
A = dict(color=AGED, mat=STONE)
RED = (164, 32, 30)
FLOOR, HEAD, EAVE = 1.95, 10.45, 13.45


def courses(f, a, c, y0, y1, step=0.60, d=0.07, **kw):
    """Rusticated masonry: every course stands proud of a deep level joint."""
    n = max(1, int(round((y1 - y0) / step)))
    h = (y1 - y0) / n
    return rails(f, a, c, [y0 + h * k + 0.05 for k in range(n)], h - 0.10, d, **(L | kw))


def crown(m, f, line, y=HEAD, blocks=True, ends=(False, False)):
    """Beam, frieze and a cornice on small brackets, 3 m high altogether."""
    course(m, line, [(0.0, 0.0), (0.06, 0.0), (0.06, 0.30), (0.12, 0.32), (0.12, 0.62), (0.22, 0.70), (0.04, 0.72), (0.04, 1.70), (0.16, 1.78), (0.22, 2.05)], y, ends, **P)
    course(m, line, [(0.22, 2.05), (0.86, 2.18), (0.86, 2.48), (0.98, 2.70), (1.0, 2.88), (0.0, 3.0)], y, ends, **A)
    if blocks:
        for a, c in zip(line, line[1:]):
            n = axes(a, c)[2]
            k = max(1, int(round(n / 0.86)))
            ribs(f, a, c, [(i + 0.5) * n / k for i in range(k)], y + 1.86, y + 2.14, 0.34, 0.80, top=False, foot=True, **P)
            dentils(f, a, c, y + 1.62, h=0.14, d=0.18, **P)


def recess(m, f, a, c, y0, columns, part, depth=1.7, r=0.46, foot=None):
    """Columns standing in a recess of the wall between two ends of masonry."""
    t, o, n = axes(a, c)
    p, q = np.asarray(a) - o * depth, np.asarray(c) - o * depth
    wall(m, a, p, y0, HEAD, ao=0.6, **L)
    wall(m, q, c, y0, HEAD, ao=0.6, **L)
    wall(m, p, q, y0, HEAD, part=part, cols=columns + 1, rows=2, ao=0.68, **L)
    ring = [a, c, q, p]
    lid(m, ring, y0, color=AGED, mat=STONE, ao=0.7)
    soffit(m, ring, HEAD, color=(176, 176, 168), ao=0.4)
    for k in range(columns):
        ionic(m, f, tuple(np.asarray(a) + t * n * (k + 1) / (columns + 1) - o * (r + 0.05)), y0, HEAD, r, along=tuple(t), sides=14, sees=(1,), **P)


def police(m, f):
    dark = dict(use=WAREHOUSE, level=0.0, frame=(116, 116, 108), glass=(30, 32, 32), blinds=0.5)
    pair_ = m.glazing(3.2, 4.25, 1.55, 2.85, lift=0.05, recess=0.28, mull=(0.78, 1.9), bar=0.05, **dark)
    one = m.glazing(4.4, 4.25, 1.75, 2.95, lift=0.05, recess=0.3, mull=(0.88, 1.95), bar=0.05, **dark)
    attic = m.glazing(2.4, 5.0, 1.15, 2.1, lift=-0.2, recess=0.2, mull=(0, 1.05), bar=0.05, **dark)
    foot = -4.5
    # Adams Avenue: a porch of four columns between two rusticated piers, a bay with quoins either side.
    x0, x1, p0, p1, v, vp = -5.1, 21.9, 0.6, 16.2, -37.1, -38.5
    back_w, back_e, w0, w1 = -19.0, -21.2, 0.45, 17.4  # where the front block ends, and the wing behind it
    west, east = [(x0, back_w), (x0, v), (p0, v)], [(p1, v), (x1, v), (x1, back_e)]
    for line in (west, east):
        skirt(m, line, foot, FLOOR, 0.14, **A)
        course(m, line, [(0.14, 0), (0.24, 0.04), (0.24, 0.22), (0.0, 0.32)], FLOOR, **A)
    for a, c in ((west[1], west[2]), (east[0], east[1])):
        wall(m, a, c, FLOOR, HEAD, part=one, cols=1, rows=2, margin=1.4, **L)
        rails(f, a, c, [FLOOR + 3.85, FLOOR + 8.05], 0.36, 0.20, back=0.0, **P)
    courses(f, *side(rect(x0, v, x0 + 1.3, v + 1), 0), FLOOR + 0.35, HEAD)
    courses(f, *side(rect(x1 - 1.3, v, x1, v + 1), 0), FLOOR + 0.35, HEAD)
    piers_ = [(p0, p0 + 2.55), (p1 - 2.55, p1)]
    for a, c in piers_:
        ring = rect(a, vp, c, v + 1.6)
        for i in (0, 1, 3):
            q = side(ring, i)
            wall(m, *q, foot, HEAD, **L)
            courses(f, *q, FLOOR + 0.35, HEAD)
        skirt(m, [ring[3], ring[0], ring[1], ring[2]], foot, FLOOR + 0.3, 0.12, **A)
    a, c = (p0 + 2.55, v + 1.6), (p1 - 2.55, v + 1.6)
    n = c[0] - a[0]
    wall(m, a, c, FLOOR, HEAD, part=m.glazing(n / 3, 4.25, 1.75, 2.75, lift=0.15, recess=0.3, mull=(0.88, 1.8), bar=0.06, **dark), cols=3, rows=2, ao=0.66, **L)
    soffit(m, [a, c, (c[0], vp + 0.2), (a[0], vp + 0.2)][::-1], HEAD, color=(176, 176, 168), ao=0.4)
    lid(m, rect(a[0], vp - 0.3, c[0], a[1]), FLOOR, color=AGED, mat=STONE, ao=0.75)
    mid = (p0 + p1) / 2
    for k in range(4):
        ionic(m, f, (mid - 4.77 + 3.18 * k, vp + 0.72), FLOOR, HEAD, 0.47, **P)
    # The door, green metal in a stone frame.
    sheet(m, shapely.box(-1.35, 0, 1.35, 4.35).difference(shapely.box(-0.9, -1, 0.9, 3.75)), (mid, FLOOR, -a[1]), (1, 0, 0), (0, 1, 0), front=0.28, back=0.0, **P)
    wall(m, (mid - 0.9, a[1]), (mid + 0.9, a[1]), FLOOR, FLOOR + 3.75, 0.06, color=(34, 42, 40), mat=PAINT)
    rails(f, (mid - 1.6, a[1]), (mid + 1.6, a[1]), [FLOOR + 4.35], 0.28, 0.5, **P)
    grey = dict(color=(182, 180, 170), mat=STONE)
    stairs(m, (mid, -43.4), (mid, -41.9), -0.5, 0.45, 9.2, **grey)
    blk(m, mid - 4.6, mid + 4.6, -41.9, -40.3, -1.2, 0.45, **grey)
    stairs(m, (mid, -40.3), (mid, vp - 0.3), 0.45, FLOOR, 7.6, **grey)
    for s in (-1, 1):
        blk(m, mid + s * 4.3 - 0.45, mid + s * 4.3 + 0.45, vp - 3.4, vp, -1.0, 1.55, **A)
        blk(m, mid + s * 5.2 - 0.35, mid + s * 5.2 + 0.35, vp - 8.8, vp - 3.4, -1.0, 0.95, **A)
        f.lathe([(0.34, 0), (0.30, 0.15), (0.16, 0.35), (0.14, 1.3), (0.24, 1.45), (0.0, 1.55)], center=up((mid + s * 4.3, vp - 2.9), 1.55), sides=10, color=(48, 50, 48), mat=PAINT)
    front = [(p0, v), (p0, vp), (p1, vp), (p1, v)]
    crown(m, f, west, ends=(True, False))
    crown(m, f, front)
    crown(m, f, east, ends=(False, True))
    for line in ([(x0, v), (p0, v)], front, [(p1, v), (x1, v)]):
        for a, c in zip(line, line[1:]):
            t, o, k = axes(a, c)
            m.flat([up(np.asarray(a), EAVE), up(np.asarray(c), EAVE), up(np.asarray(c) - o * 2.3, EAVE), up(np.asarray(a) - o * 2.3, EAVE)], [(0, 1, 2, 3)], **A)
    # Eagles on brackets over the piers, the name in the frieze, the arms of the city on the gable.
    f.text("MEMPHIS  POLICE  STATION", (mid, HEAD + 0.92, -vp + 0.045), (1, 0, 0), cap=0.52, font="cinzel", weight=600, depth=0.02, curve=2, color=(150, 151, 144), mat=MATTE)
    for s in (-1, 1):
        c = (mid + s * 6.3, HEAD + 0.55, -vp + 0.25)
        f.lathe([(0.10, -0.75), (0.30, -0.35), (0.36, 0.1), (0.22, 0.55), (0.14, 0.75), (0.17, 0.95), (0.0, 1.10)], center=c, sides=8, **P)
        for e in (-1, 1):
            wing = blob([(0, 0.55), (0.62, 1.05), (0.74, 0.55), (0.66, -0.15), (0.42, -0.62), (0.10, -0.35)])
            sheet(f, wing if e > 0 else shapely.affinity.scale(wing, -1, 1, origin=(0, 0)), c, (1, 0, 0), (0, 1, 0), front=0.05, back=-0.12, **P)
    ends = [(-7.6, 0), (7.6, 0), (7.6, 1.95), (6.4, 1.95), (0, 3.35), (-6.4, 1.95), (-7.6, 1.95)]
    sheet(m, blob(ends), (mid, EAVE, -vp - 0.1), (1, 0, 0), (0, 1, 0), front=0.0, back=-0.7, **L)
    sheet(m, blob(ends), (mid, EAVE, -vp - 0.8), (-1, 0, 0), (0, 1, 0), front=0.0, **L)
    lip = [(-7.7, 1.95), (-6.4, 1.95), (0, 3.35), (6.4, 1.95), (7.7, 1.95)]
    for (a0, h0), (a1, h1) in zip(lip, lip[1:]):
        m.beam((mid + a0, EAVE + h0 + 0.05, -vp - 0.45), (mid + a1, EAVE + h1 + 0.05, -vp - 0.45), 0.95, 0.26, **A)
    f.lathe([(0.0, -1.0), (0.45, -0.8), (0.62, 0.0), (0.48, 0.75), (0.2, 1.0), (0.0, 1.35)], center=(mid, EAVE + 1.85, -vp - 0.1), sides=10, **P)
    for s in (-1, 1):
        scroll(f, (mid + s * 0.95, EAVE + 1.2, -vp - 0.08), (s, 0, 0), 0.42, hand=s, out=0.12, **P)
        scroll(f, (mid + s * 0.62, EAVE + 2.5, -vp - 0.08), (s, 0, 0), 0.26, hand=-s, out=0.12, **P)
    main = Polygon([(-23.2, 3.6), (w0, 3.6), (w0, 1.8), (14.3, 1.8), (14.3, 7.6), (21.7, 7.6), (21.7, 38.75), (-23.2, 38.75)])
    low = shapely.union_all([shapely.box(x0, v, x1, back_e), shapely.box(x0, back_e - 0.1, w0 + 1, back_w), shapely.box(w0, back_e - 0.1, w1, 7.6)]).difference(main)
    parapet(m, low, 13.4, 14.95, 12.6)
    # Second Street: three columns in the corner block, then a wing with pilasters, set back.
    a, c = (x1, v), (x1, back_e)
    t, o, n = axes(a, c)
    at = lambda s: tuple(np.asarray(a) + t * s)
    for s0, s1 in ((0, 3.4), (n - 3.4, n)):
        wall(m, at(s0), at(s1), FLOOR, HEAD, **L)
        courses(f, at(s0), at(s1), FLOOR + 0.35, HEAD)
    recess(m, f, at(3.4), at(n - 3.4), FLOOR, 3, pair_)
    wall(m, (x1, back_e), (w1, back_e), foot, 13.4, **L)
    wing = ((w1, back_e), (w1, 7.6))
    course(m, wing, [(0.14, foot), (0.14, FLOOR - 1.25), (0.0, FLOOR - 1.2)], **A)
    wall(m, *wing, FLOOR - 1.2, HEAD - 0.6, part=pair_, cols=8, rows=2, margin=0.8, **L)
    ribs(m, *wing, [0.8 + 3.4 * k for k in range(9)], FLOOR - 1.2, HEAD - 0.6, 0.95, 0.22, top=False, **L)
    crown(m, f, list(wing), HEAD - 0.6)
    lid(m, rect(w1 - 0.6, back_e, w1, 7.6), EAVE - 0.6, **A)
    # Courtyard and west side: plain, with the same windows.
    for a, c, k in (((x0, back_w), (x0, v), 5), ((w0, 3.6), (w0, back_w), 6), ((w0, back_w), (x0, back_w), 1)):
        wall(m, a, c, foot, 0.8, **A)
        wall(m, a, c, 0.8, HEAD, part=pair_, cols=k, rows=2, margin=0.5, **L)
        wall(m, a, c, HEAD, 13.5, **L)
    # The block on Washington Avenue with its attic storey. Its south side steps back towards Second Street.
    r = [tuple(q) for q in np.asarray(shapely.geometry.polygon.orient(main).exterior.coords)[:-1]]
    fronts = {(21.7, 7.6): "east", (21.7, 38.75): "north"}
    for a, c in zip(r, r[1:] + r[:1]):
        t, o, n = axes(a, c)
        at = lambda q, d=0.0: tuple(np.asarray(a) + t * q + o * d)
        kind = fronts.get(a)
        if not kind:  # the plain sides
            k = int(n // 4.4)
            wall(m, a, c, foot, 0.6, **A)
            wall(m, a, c, 0.6, 18.2, part=one if k > 1 else 0, cols=max(k, 1), rows=4, margin=0.6, **L)
            continue
        low_f = FLOOR - 1.2
        if kind == "east":  # pavilions with columns at both ends
            for s0 in (0.0, n - 11.4):
                for q in (s0, s0 + 8.6):
                    wall(m, at(q), at(q + 2.8), low_f, HEAD, **L)
                    courses(f, at(q), at(q + 2.8), low_f, HEAD)
                recess(m, f, at(s0 + 2.8), at(s0 + 8.6), low_f, 3, m.glazing(1.45, 4.25, 0.95, 2.85, recess=0.25, mull=(0, 1.9), bar=0.05, **dark), depth=1.5, r=0.40)
            k = 3
            wall(m, at(11.4), at(n - 11.4), low_f, HEAD, part=pair_, cols=k, rows=2, margin=0.2, **L)
            ribs(m, at(11.4), at(n - 11.4), [0.2 + i * (n - 23.2) / k for i in range(k + 1)], low_f, HEAD, 0.95, 0.20, top=False, **L)
        else:
            wall(m, a, c, low_f, HEAD, part=one, cols=10, rows=2, margin=0.7, **L)
            for q in (0.0, n - 1.3):
                courses(f, at(q), at(q + 1.3), low_f, HEAD)
        lid(m, [at(0, 0.0), at(n, 0.0), at(n, -0.3), at(0, -0.3)], EAVE, **A)
        first, last = (0, 0.12) if kind == "east" else (0.12, 0)
        wall(m, at(first, -0.12), at(n - last, -0.12), EAVE - 0.1, 18.2, part=attic, cols=int(n // 2.5), rows=1, margin=0.9, **L)
    outside = [(21.7, 7.6), (21.7, 38.75), (-23.2, 38.75)]
    course(m, outside, [(0.14, -5.5), (0.14, FLOOR - 1.25), (0.0, FLOOR - 1.2)], **A)
    crown(m, f, outside, ends=(True, True))
    # The attic stands back a little from the plain sides, whose edges show there.
    wall(m, (21.7, 7.6), (21.58, 7.6), EAVE, 18.2, **L)
    wall(m, (-23.2, 38.63), (-23.2, 38.75), EAVE, 18.2, **L)
    sweep(m, r, [(-0.14, 0), (0, 0), (0.12, 0.05), (0.12, 0.5), (0.55, 0.62), (0.62, 0.95), (0.0, 1.05)], 17.6, **A)
    parapet(m, main, 20.1, 20.6, 18.2)
    # Metal screen on the roof.
    screen = shapely.Polygon([(-7.5, 21.2), (-2.3, 21.2), (-2.3, 7.7), (12.3, 7.7), (12.3, 29.0), (-7.5, 29.0)])
    m.prism(screen, 20.1, 25.35, top=False, color=(186, 190, 190), mat=CORRUGATED)
    lid(m, screen, 25.3, color=(168, 166, 160))
    blk(m, 3.0, 5.4, 11.5, 13.9, 25.3, 25.8, color=(150, 152, 152), mat=PAINT)
    equipment(f, rect(-21, 6, -9, 36), 20.1, seed=41, density=0.5, big=False)
    equipment(f, rect(1, -34, 19, -23), 13.45, seed=42, density=0.4, big=False)


def parapet(m, plan, y, top, start=None):
    """A flat roof at y over a plan, inside a stone parapet that starts at `start` and ends at `top`."""
    ring = np.asarray(shapely.geometry.polygon.orient(plan).exterior.coords)[:-1]
    inner = plan.buffer(-0.45, join_style="mitre")
    lid(m, inner, y, color=(158, 154, 146))
    for p, q in zip(ring, np.roll(ring, -1, 0)):
        wall(m, p, q, start if start is not None else y - 0.1, top, **L)
    r = np.asarray(shapely.geometry.polygon.orient(inner).exterior.coords)
    for p, q in zip(r[1:], r):
        wall(m, p, q, y, top, color=LIME, ao=0.8)
    lid(m, plan.difference(inner), top, **A)


def engine_house(m, f):
    """Fire Engine House No. 1, 1910: two arched red doors, a stepped parapet with a flagpole."""
    x0, x1, v0, v1 = -23.9, -9.9, -38.0, -7.5
    a, c = (x0, v0), (x1, v0)
    foot = -1.5
    doors = [(3.75, 3.45), (10.30, 3.0)]
    arch = lambda s, w, d=0.0: arch_shape(s, w + 2 * d, 0.0, 4.10 + d, steps=12)
    round_ = shapely.Point(7.05, 3.72).buffer(0.42, 5)
    small = shapely.box(6.52, 0.0, 7.58, 2.62)
    wall(m, a, c, foot, 0.02, **A)
    cut_wall(m, a, c, 0.0, 5.0, [arch(*d) for d in doors] + [small, round_], depth=0.45, **L)
    at = (x0, 0.0, -v0)
    right, top = (1, 0, 0), (0, 1, 0)
    for s, w in doors:
        sheet(m, arch(s, w, 0.42).difference(arch(s, w)).intersection(shapely.box(0, 0, 14, 9)), at, right, top, front=0.14, back=0.0, **P)
        sheet(m, arch(s, w), at, right, top, front=-0.40, color=RED, mat=PAINT)
        for k in range(4):  # four leaves with small panes
            cx = s + (k - 1.5) * w / 4
            for y0, y1 in ((1.25, 2.05), (2.45, 3.35 if k in (0, 3) else 3.85)):
                sheet(f, shapely.box(cx - w / 9.5, y0, cx + w / 9.5, y1), at, right, top, front=-0.36, color=(26, 30, 34), mat=GLASS)
                for i in range(1, 3):
                    f.box((x0 + cx - w / 9.5 + i * w / 14.25, (y0 + y1) / 2, -v0 - 0.35), (0.035, y1 - y0, 0.03), color=RED, mat=PAINT)
                f.box((x0 + cx, (y0 + y1) / 2, -v0 - 0.35), (w / 4.75, 0.035, 0.03), color=RED, mat=PAINT)
            f.box((x0 + cx + w / 8, 1.9, -v0 - 0.37), (0.03, 3.6, 0.03), color=(120, 22, 22), mat=PAINT)
        sheet(m, blob([(s - 0.17, 4.05), (s + 0.17, 4.05), (s + 0.27, 4.85), (s - 0.27, 4.85)]), at, right, top, front=0.28, back=0.0, **P)
        wreath(f, (x0 + s, 1.65, -v0 - 0.30), (1, 0, 0), 0.24, leaves=10, color=(34, 52, 34))
    sheet(m, small, at, right, top, front=-0.40, color=RED, mat=PAINT)
    sheet(f, shapely.box(6.68, 0.55, 7.42, 2.45), at, right, top, front=-0.36, color=(28, 32, 36), mat=GLASS)
    for k in range(1, 6):
        f.box((x0 + 7.05, 0.55 + k * 0.317, -v0 - 0.35), (0.74, 0.035, 0.03), color=RED, mat=PAINT)
    sheet(m, shapely.box(6.30, 0, 7.80, 2.86).difference(small), at, right, top, front=0.10, back=0.0, **P)
    sheet(m, round_.buffer(0.32, 5).difference(round_), at, right, top, front=0.12, back=0.0, **P)
    sheet(m, round_, at, right, top, front=-0.35, color=(30, 34, 38), mat=GLASS)
    for s in (0.45, 1.45, 6.02, 8.08, 12.55, 13.55):
        ribs(m, a, c, [s], 0.35, 4.55, 0.62, 0.18, **P)
        ribs(m, a, c, [s], 0.0, 0.35, 0.78, 0.26, **P)
        ribs(f, a, c, [s], 4.55, 4.80, 0.80, 0.30, foot=True, **P)
    line = [(x0, v0 + 1.1), a, c, (x1, v0 + 1.1)]  # the cornices only turn the corners
    course(m, line, [(0.0, 0.0), (0.14, 0.04), (0.14, 0.62), (0.22, 0.68), (0.55, 0.82), (0.58, 1.02), (0.0, 1.10)], 4.85, **P)
    f.text("FIRE  ENGINE  HOUSE  NO.1", (x0 + 7.0, 5.0, -v0 + 0.15), right, cap=0.34, font="cinzel", weight=500, depth=0.02, curve=2, color=(158, 158, 150), mat=MATTE)
    dentils(f, a, c, 5.42, step=0.22, w=0.12, h=0.10, d=0.24, **P)
    white = dict(frame=(232, 232, 226), use=OFFICE, blinds=0.7)
    up_ = m.glazing(3.55, 4.0, 1.75, 2.35, lift=-0.62, recess=0.22, mull=(0.4375, 0.5875), bar=0.045, **white)
    wall(m, a, c, 5.95, 9.95, part=up_, cols=3, rows=1, margin=1.675, **L)
    for k in range(3):
        s = 1.675 + 3.55 * (k + 0.5)
        w = shapely.box(s - 0.88, 6.14, s + 0.88, 8.52)
        sheet(m, shapely.box(s - 1.18, 6.0, s + 1.18, 8.82).difference(w), at, right, top, front=0.10, back=0.0, **P)
        sheet(f, blob([(s - 0.15, 8.5), (s + 0.15, 8.5), (s + 0.24, 9.02), (s - 0.24, 9.02)]), at, right, top, front=0.24, back=0.0, **P)
    for p, q in ((a, (x0 + 1.25, v0)), ((x1 - 1.25, v0), c)):
        courses(f, p, q, 6.05, 9.75, step=0.47)
    course(m, line, [(0.0, 0.0), (0.08, 0.02), (0.08, 0.30), (0.20, 0.36), (0.26, 0.55), (0.95, 0.66), (0.95, 0.90), (1.08, 1.10), (0.0, 1.18)], 9.85, **A)
    ribs(f, a, c, [0.35 + 0.95 * k for k in range(15)], 10.20, 10.48, 0.24, 0.85, foot=True, top=False, **P)
    dentils(f, a, c, 10.06, step=0.22, w=0.12, h=0.12, d=0.20, **P)
    steps = blob([(0, 0), (14, 0), (14, 0.95), (12.9, 0.95), (12.9, 0.88), (9.2, 0.88), (8.9, 1.25), (8.2, 1.42), (5.8, 1.42), (5.1, 1.25), (4.8, 0.88), (1.1, 0.88), (1.1, 0.95), (0, 0.95)])
    sheet(m, steps, (x0, 10.95, -v0 - 0.15), right, top, front=0.0, back=-0.5, **L)
    sheet(m, steps, (x1, 10.95, -v0 - 0.65), (-1, 0, 0), top, front=0.0, **L)
    f.lathe([(0.0, -0.5), (0.22, -0.3), (0.26, 0.1), (0.16, 0.35), (0.20, 0.55), (0, 0.72)], center=(x0 + 7.0, 11.75, -v0 - 0.12), sides=8, **P)
    f.tube([(x0 + 7.0, 11.5, -v0 - 1.0), (x0 + 7.0, 18.0, -v0 - 1.0)], [0.08, 0.04], sides=6, color=(222, 222, 218), mat=PAINT)
    flag(f, (x0 + 7.0, v0 + 1.0), 17.8, 1.9, 1.15, heading=0.4)
    # Sides, back and roof; a ventilator over the old stalls.
    plain = m.glazing(3.6, 4.6, 1.15, 2.1, lift=0.2, recess=0.2, mull=(0.57, 1.05), bar=0.04, **white)
    for p, q, k in (((x1, v0), (x1, v1), 8), ((x0, v1), (x0, v0), 8), ((x1, v1), (x0, v1), 3)):
        wall(m, p, q, -2.5, 0.9, color=(178, 152, 122), mat=BRICK)
        wall(m, p, q, 0.9, 10.1, part=plain, cols=k, rows=2, margin=0.8, color=(178, 152, 122), mat=BRICK)
        wall(m, p, q, 10.1, 10.9, color=(178, 152, 122), mat=BRICK)
    lid(m, rect(x0, v0, x1, v1), lambda u, v: 9.6 + (v1 - v) * 0.029, color=(152, 150, 146))
    cap(m, rect(x0, v0, x1, v1), 10.9, 0.35, **P)
    for i in (1, 2, 3):
        p, q = side(grow(rect(x0, v0, x1, v1), -0.35), i)
        wall(m, q, p, 9.5, 10.9, color=(178, 152, 122), mat=BRICK, ao=0.8)
    blk(m, -16.8, -14.3, -27.6, -17.8, 9.8, 12.25, color=(196, 196, 190), mat=WOOD)


def museum(m, f):
    """The plain halls next door that hold the rest of the Fire Museum."""
    tan = dict(color=(190, 162, 130), mat=BRICK)
    ring = rect(-47.9, -57.3, -30.7, -11.0)
    for i in range(4):
        wall(m, *side(ring, i), -3.0, 9.55, **tan)
    lid(m, grow(ring, -0.3), lambda u, v: 9.25 - (v + 56) * 0.0148, color=(206, 204, 198))
    course(m, ring + ring[:1], [(0.04, 9.55), (0.04, 9.65), (-0.34, 9.65), (-0.34, 8.6)], color=(196, 190, 178), mat=CONCRETE)
    tower_ = rect(-35.1, -57.3, -31.4, -52.8)
    for i in range(4):
        wall(m, *side(tower_, i), 8.9, 14.2, **tan)
    lid(m, tower_, 14.2, color=(196, 190, 178))
    shop = m.glazing(3.0, 3.6, 2.6, 3.0, lift=-0.1, recess=0.25, mull=(1.3, 2.2), frame=(60, 60, 58), use=SHOP, shop=True, level=0.02, cool=0.0)
    wall(m, (-47.3, -57.3), (-31.3, -57.3), 0.2, 3.8, 0.02, part=shop, cols=5, rows=1, **tan)
    f.text("FIRE MUSEUM OF MEMPHIS", (-41.4, 5.6, 57.36), (1, 0, 0), cap=0.62, font="cinzel", weight=700, curve=2, color=(150, 34, 30), mat=PAINT)
    for y in (4.4, 7.7):
        rails(m, *side(ring, 0), [y], 0.22, 0.06, color=(214, 204, 182), mat=STONE)
        rails(m, *side(ring, 1), [y], 0.22, 0.06, color=(214, 204, 182), mat=STONE)
    # Red canvas over the way in, between the two houses.
    for y0, y1, v0, v1 in ((3.0, 3.7, -40.4, -38.2),):
        m.flat([(-30.7, y0, -v0), (-23.9, y0, -v0), (-23.9, y1, -v1), (-30.7, y1, -v1)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(150, 28, 34))
        m.flat([(-30.7, y0 - 0.5, -v0), (-23.9, y0 - 0.5, -v0), (-23.9, y0, -v0), (-30.7, y0, -v0)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(150, 28, 34))
    a, c = (-30.7, -50.0), (-30.7, -44.6)
    awning(m, a, c, 4.3, out=2.6, drop=1.7, color=(158, 30, 34), valance=0.55)
    f.text("MUSEUM ENTRANCE", (-28.06, 2.18, 47.3), (0, 0, -1), cap=0.30, font="cinzel", weight=700, depth=0.02, curve=2, color=(240, 238, 232), mat=PAINT)


def crump(m, f):
    """The Crump Building, once a savings bank: a thin tall slab along Adams beside a low hall on Main Street."""
    pale = dict(color=(184, 192, 194), mat=STONE)
    trim = dict(color=(202, 206, 204), mat=MATTE)
    old = dict(use=OFFICE, frame=(70, 74, 76), blinds=0.55, level=0.012)
    sash = m.glazing(3.0, 3.55, 1.5, 2.1, recess=0.22, mull=(0.75, 1.05), bar=0.05, **old)
    x0, x1, v0, v1 = -76.8, -53.7, -57.1, -49.9
    ring = rect(x0, v0, x1, v1)
    for i, k in ((0, 7), (2, 7), (3, 2)):
        wall(m, *side(ring, i), 5.2, 26.3, part=sash, cols=k, rows=6, margin=0.5, **pale)
    wall(m, *side(ring, 1), -2.5, 26.3, **pale)
    bank = m.glazing(3.0, 4.6, 1.9, 3.5, lift=0.0, recess=0.4, mull=(0.95, 2.4), bar=0.06, use=SHOP, frame=(70, 74, 76), level=0.012)
    for i, k in ((0, 7), (3, 2)):
        wall(m, *side(ring, i), -2.5, 0.5, **pale)
        wall(m, *side(ring, i), 0.5, 5.2, part=bank, cols=k, rows=1, margin=0.5, **pale)
    r = [side(ring, 3)[0], (x0, v0), (x1, v0)]
    for y, h, d in ((4.9, 0.5, 0.35), (22.4, 0.3, 0.18)):
        rails(m, *side(ring, 0), [y], h, d, **trim)
        rails(m, *side(ring, 3), [y], h, d, **trim)
    line = [(x0, v1), (x0, v0), (x1, v0)]
    course(m, line, [(0, 0), (0.12, 0.05), (0.12, 0.5), (0.7, 0.75), (0.8, 1.1), (0.0, 1.2)], 25.1, **trim)
    ribs(f, *side(ring, 0), [0.6 + 1.153 * k for k in range(20)], 25.55, 25.9, 0.3, 0.6, foot=True, top=False, **trim)
    roof(m, ring, 25.7, 0.6, 0.35, color=TAR, wall_color=pale["color"], mat=STONE)
    blk(m, -62.4, x1, -55.4, v1, 25.7, 29.45, **pale)
    lid(m, rect(-62.2, -55.2, x1 - 0.2, v1 - 0.2), 29.47, color=TAR)
    # The low part runs behind the slab from Main Street and comes out on Adams beside the museum.
    low = shapely.union_all([shapely.box(x0, v1, -47.9, -37.0), shapely.box(x1, -57.0, -47.9, -29.0)])
    hall = [tuple(q) for q in np.asarray(shapely.geometry.polygon.orient(low).exterior.coords)[:-1]]
    for a, c in zip(hall, hall[1:] + hall[:1]):
        n = axes(a, c)[2]
        k = {(x0, -37.0): 3, (x1, -57.0): 1}.get(a, 0)
        wall(m, a, c, -2.5, 0.5, **pale)
        wall(m, a, c, 0.5, 6.6, part=bank if k else 0, cols=max(k, 1), rows=1, margin=0.6 if k else 0, **pale)
        wall(m, a, c, 6.6, 8.6, **pale)
    for a, c in (((x0, -37.0), (x0, v1)), ((x1, -57.0), (-47.9, -57.0))):
        course(m, [a, c], [(0, 0), (0.1, 0.04), (0.1, 0.3), (0.5, 0.45), (0.55, 0.7), (0, 0.8)], 7.4, **trim)
    lid(m, low, 8.15, color=TAR)
    cap(m, hall, 8.6, 0.3, **trim)
    r = grow(hall, -0.3)
    for p, q in zip(r, np.roll(r, -1, 0)):
        wall(m, q, p, 8.1, 8.6, color=pale["color"], ao=0.8)
    equipment_on(m, [(-73.0, -42.0, 1.4, 1.4, 0.7), (-66.0, -45.5, 1.2, 1.6, 0.6), (-58.0, -41.0, 1.6, 1.2, 0.7), (-51.6, -40.3, 1.6, 2.0, 1.6)], 8.15)


def build(m, f):
    police(m, f)
    engine_house(m, f)
    museum(m, f)
    crump(m, f)
    station = [(-5.1, -37.1), (0.6, -37.1), (0.6, -38.5), (16.2, -38.5), (16.2, -37.1), (21.9, -37.1), (21.9, -21.2), (17.4, -21.2), (17.4, 7.6), (21.7, 7.6), (21.7, 38.75), (-23.2, 38.75), (-23.2, 3.6), (0.45, 3.6), (0.45, -19.0), (-5.1, -19.0)]
    houses = [(-47.9, -57.3), (-30.7, -57.3), (-30.7, -38.0), (-9.9, -38.0), (-9.9, -7.5), (-30.7, -7.5), (-30.7, -11.0), (-47.9, -11.0)]
    bank = [(-76.8, -57.4), (-47.9, -57.4), (-47.9, -29.0), (-53.7, -29.0), (-53.7, -37.0), (-76.8, -37.0)]
    return dict(places={"oldpolice": (station, 20.6), "firemuseum": (houses, 11.9), "crump": (bank, 29.5)})
