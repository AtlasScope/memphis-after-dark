"""The Hein Building of 1913, now the Toyota Center, at Third Street and Monroe.

A photograph of October 2016 shows its two street fronts; the camera was found from the surveyed corners, so that bays, storeys
and mouldings could be read off to about a decimetre. The two other sides are plain and follow the aerial pictures.
"""
import numpy as np
import shapely

from .kit import *  # noqa: F403
from .site import rect

RED, OLD = brick(116, 70, 52), brick(146, 104, 88)
TERRA, FRAME = stone(196, 182, 154), (206, 194, 164)
PLINTH = stone(112, 106, 96)
U, V = 23.2, 22.95
FOOT, SHOP_TOP = 0.62, 3.88
LOW, SECOND, ATTIC, CORNICE = 4.8, 8.46, 27.71, 30.95  # undersides of the four mouldings
STOREY, LINTEL, TALL = 3.67, 11.82, 1.98  # from floor to floor, top of the lowest of the five rows of windows, their height
BAND = 0.36  # courses of the striped piers
TOP = 33.2
# Per front: number of bays, first bay and its width at street level, first deep bay and its width above, and the single
# windows of the end bays: middles, width.
WEST = dict(n=8, low=(1.33, 4.21, 5.577), deep=(6.87, 4.2, 5.59), ends=((2.15, 4.51), 1.16), triple=3.35, attic=(1.33, 0.8))
NORTH = dict(n=7, low=(1.38, 5.0, 6.44), deep=(7.83, 4.94, 6.42), ends=((2.33, 5.17), 1.44), triple=3.95, attic=(1.58, 0.96))


def _street_floor(p, f, bays, door):
    """Shops in terracotta frames: two great panes under four small lights, piers and frieze with incised panels."""
    L = f.L
    g = f.lowest(0, L) - 1
    edges = [0, *[q for s0, s1 in bays for q in (s0, s1)], L]
    f.blocks([(q, r, FOOT, SHOP_TOP) for q, r in zip(edges[::2], edges[1::2])], 0.0, -0.32, faces="flr", **TERRA)
    f.blocks([(q, r, g, FOOT) for q, r in zip(edges[::2], edges[1::2])], 0.05, -0.32, faces="flrt", **PLINTH)
    f.blocks([(0, L, SHOP_TOP, LOW + 0.02)], 0.0, -0.32, faces="fb", **TERRA)
    for k, (s0, s1) in enumerate(bays):
        lights = shapely.box(s0, FOOT, s1, SHOP_TOP)
        f.sheet(lights.buffer(0.17, join_style="mitre").difference(lights).intersection(shapely.box(0, FOOT, L, 9)), 0.045, 0.0, fine=True, **tone(TERRA, 1.05))
        if k == door:
            _entrance(p, f, s0, s1, g)
            continue
        f.shop(s0, s1, 2.92, 0.32, FOOT - 0.33, 0.0, 2, None, (150, 141, 122), PLINTH, TERRA, h0=0.33, use=SHOP, level=0.02)
        f.hollow(s0, s1, 2.92, SHOP_TOP, 0.32, "lrtb", **TERRA)
        f.pane(s0, s1, 2.98, SHOP_TOP, -0.32, (4, 1), bar=0.12, frame=FRAME, glass=(24, 27, 29), use=SHOP, shop=True, level=0.02, seed=(0.37, 0.58, 0.79)[f.lot(s0) % 3])
        f.blocks([(s0, s1, 2.84, 2.98)], -0.24, -0.32, faces="ftb", color=FRAME, mat=PAINT)
    # Fine lines cut into the terracotta: a long panel with a pointed foot on every pier, level ones in the frieze.
    line = lambda g_: f.sheet(g_, 0.004, fine=True, **tone(TERRA, 0.66))
    for q, r in zip(edges[::2], edges[1::2]):
        a, c = q + 0.28, r - 0.28
        if c - a < 0.3:
            continue
        m = (a + c) / 2
        line(shapely.LineString([(m, 0.98), (m - 0.12, 1.1), (a, 1.1), (a, 4.04), (c, 4.04), (c, 1.1), (m + 0.12, 1.1), (m, 0.98)]).buffer(0.014, join_style="mitre"))
        line(shapely.box(a, 4.24, c, 4.68).buffer(0.014, join_style="mitre").difference(shapely.box(a, 4.24, c, 4.68).buffer(-0.014)))
    for s0, s1 in bays:
        q = shapely.box(s0 - 0.12, 4.24, s1 + 0.12, 4.68)
        line(q.buffer(0.014, join_style="mitre").difference(q.buffer(-0.014)))


def _entrance(p, f, s0, s1, g):
    """The way in from the plaza: a deep porch, double doors in a moulded case, a carved crest over them."""
    m, deep, y = (s0 + s1) / 2, 1.15, 0.35
    f.sub(0, f.L, -0.32).hollow(s0, s1, g, SHOP_TOP, deep - 0.32, "lrt", **TERRA)
    f.blocks([(s0, s1, g, y)], 0.0, -deep, faces="ft", **tone(PLINTH, 1.2))
    f.blocks([(m - 0.7, m + 0.7, SHOP_TOP - 0.05, SHOP_TOP)], -0.55, -0.75, faces="flrb", color=(250, 240, 220), mat=LAMP, light=0.9, prog=WITH_LAMPS)
    f.blocks([(s0, m - 0.95, y, SHOP_TOP), (m + 0.95, s1, y, SHOP_TOP), (m - 0.95, m + 0.95, 2.62, SHOP_TOP)], -deep, faces="f", **TERRA)
    case = f.sub(0, f.L, -deep)
    case.pane(m - 0.95, m + 0.95, y, 2.62, 0.02, (2, 1), bar=0.13, frame=(70, 62, 52), glass=(26, 28, 29), use=OFFICE, shop=True, level=0.05)
    case.blocks([(m - 1.2, m - 0.95, y, 2.62), (m + 0.95, m + 1.2, y, 2.62)], 0.12, 0.0, faces="flr", **tone(TERRA, 1.04))
    case.run([(0, 0), (0.1, 0.02), (0.1, 0.12), (0.26, 0.2), (0.26, 0.3), (0, 0.36)], 2.62, m - 1.35, m + 1.35, caps=True, **tone(TERRA, 1.04))
    CREST.press(p.d, case, [m], 3.4, 0.0)
    f.number("175", m, 2.68, -deep + 0.28, 0.16, (62, 54, 46))


def _second(f, bays):
    """The storey over the shops: every bay one triple window in a broad moulded frame, between piers striped brick and cream."""
    L, y0, y1 = f.L, LOW + 0.77, SECOND
    edges = [0, *[q for s0, s1 in bays for q in (s0, s1)], L]
    for q, r in zip(edges[::2], edges[1::2]):
        for tone_, first in ((TERRA, 0), (RED, 1)):
            f.blocks([(q, r, y0 + BAND * k, min(y0 + BAND * (k + 1), y1)) for k in range(first, 9, 2) if y0 + BAND * k < y1 - 0.02], 0.0, faces="f", **tone_)
    f.blocks([(s0, s1, y1 - 0.13, y1) for s0, s1 in bays], 0.0, faces="f", **RED)
    for s0, s1 in bays:
        hole = shapely.box(s0 + 0.32, y0 + 0.17, s1 - 0.32, y0 + 2.36)
        f.sheet(shapely.box(s0, y0, s1, y1 - 0.13).difference(hole), 0.05, 0.0, **TERRA)
        f.sheet(hole.buffer(0.1, join_style="mitre").difference(hole), 0.09, 0.05, fine=True, **tone(TERRA, 1.05))
        f.hollow(s0 + 0.32, s1 - 0.32, y0 + 0.17, y0 + 2.36, 0.22, "lrtb", **TERRA)
        w = (s1 - s0 - 0.64) / 3
        f.win(s0 + 0.32, s1 - 0.32, y0 + 0.17, y0 + 2.36, 1, 3, dict(w=w - 0.17, h=2.06, recess=0.05, mull=(0, 1.03), bar=0.07, frame=FRAME, use=OFFICE, blinds=0.45, level=0.12), out=-0.22, **paint(*FRAME))


def _shaft(f, F, deep):
    """Five storeys: two single windows in each end bay, triple ones between them in bays set back under a row of corbels."""
    L, y0 = f.L, SECOND + 0.5
    at, w = F["ends"]
    top = LINTEL + 4 * STOREY
    foot = top + 0.85 - 5 * STOREY
    one = sash(w, TALL, frame=FRAME, use=OFFICE, blinds=0.35)
    pitch = at[1] - at[0]
    q0, q1 = at[0] - pitch / 2, at[1] + pitch / 2
    first, last = deep[0][0], deep[-1][1]
    for q, r, a, c in ((q0, q1, 0, first), (L - q1, L - q0, last, L)):
        f.win(q, r, foot, foot + 5 * STOREY, 5, 2, one, **RED)
        f.wall(a, q, y0, ATTIC, **RED).wall(r, c, y0, ATTIC, **RED)
        f.wall(q, r, y0, foot, **RED).wall(q, r, foot + 5 * STOREY, ATTIC, **RED)
        f.blocks([(s - w / 2 - 0.08, s + w / 2 + 0.08, LINTEL + STOREY * k - TALL - 0.13, LINTEL + STOREY * k - TALL) for s in ((q + (r - q) * j) for j in (0.25, 0.75)) for k in range(5)], 0.06, 0.0, faces="flrtb", fine=True, **TERRA)
    shut = top + 0.62  # where the corbels bring the deep bays back out to the front
    for (s0, s1), nxt in zip(deep, [*deep[1:], None]):
        if nxt:
            f.wall(s1, nxt[0], y0, shut, **RED)
        c, h = (s0 + s1) / 2, F["triple"] / 2
        rows = [(LINTEL + STOREY * k - TALL, LINTEL + STOREY * k) for k in range(5)]
        holes = shapely.union_all([shapely.box(c - h, a, c + h, e) for a, e in rows])
        f.hollow(s0, s1, y0, shut, 0.2, "lrt", **RED)
        back = f.sub(0, L, -0.2)
        back.sheet(shapely.box(s0, y0, s1, shut).difference(holes), 0.0, **RED)
        for a, e in rows:
            back.hollow(c - h, c + h, a, e, 0.12, "lrt", **RED)
            back.win(c - h, c + h, a, e, 1, 3, dict(w=2 * h / 3 - 0.19, h=TALL - 0.12, recess=0.05, mull=(0, 0.93), bar=0.08, frame=FRAME, use=OFFICE, blinds=0.35), out=-0.12, **paint(*FRAME))
        f.blocks([(c - h - 0.08, c + h + 0.08, a - 0.13, a) for a, _ in rows], -0.12, -0.32, faces="ftb", fine=True, **TERRA)
        f.studs(np.linspace(s0 + 0.22, s1 - 0.22, 9), 0.17, shut - 0.42, shut, 0.0, -0.2, "flrb", True, **TERRA)
    f.wall(first, last, shut, ATTIC, **RED)


def _attic(p, f, F, deep):
    """Low windows in threes between carved brackets, the brackets in pairs beside the end bays; parapet with the name."""
    b, d, L = p.b, p.d, f.L
    piers = [(s1 + n0) / 2 for (_, s1), (n0, _) in zip(deep, deep[1:])]
    pair = deep[0][0] - 1.0
    marks = [0.68, pair, *piers, L - pair, L - 0.68]
    pitch, w = F["attic"]
    y0, y1 = ATTIC + 0.5, ATTIC + 2.05
    small, edge = [], 0.0
    for q, r in zip(marks, marks[1:]):
        m = (q + r) / 2
        f.wall(edge, m - 1.5 * pitch, y0, y1, **RED)
        f.win(m - 1.5 * pitch, m + 1.5 * pitch, y0, y1, 1, 3, dict(w=w, h=1.2, recess=0.2, lift=0.03, mull=(0, 0.62), bar=0.09, frame=FRAME, use=OFFICE, blinds=0.35), **RED)
        small += [m - pitch / 2, m + pitch / 2]
        edge = m + 1.5 * pitch
    f.wall(edge, L, y0, y1, **RED)
    f.wall(0, L, y1, TOP, **RED)
    f.blocks([(s - 0.21, s + 0.21, ATTIC + 1.72, ATTIC + 2.02) for s in small], 0.05, 0.0, faces="flrtb", fine=True, **TERRA)
    big = [0.36, 1.03, pair - 0.35, pair + 0.35, *piers, L - pair - 0.35, L - pair + 0.35, L - 1.03, L - 0.36]
    BRACKET.press(b, f, big, CORNICE - 2.42)
    RIBS.press(d, f, big, CORNICE - 2.42)
    for stamp in (BRACKET, RIBS):
        stamp.press(d, f, small, CORNICE - 1.14, 0.0, 0.47)
    # The name in a tablet on the parapet, between two carved sprays.
    m = L / 2
    f.blocks([(m - 5.95, m + 5.95, CORNICE + 0.72, TOP + 0.1)], 0.07, 0.0, **TERRA)
    f.text("HEIN BUILDING", m, CORNICE + 1.3, 0.62, 0.075, "cinzel", weight=700, spacing=0.1, depth=0.03, **tone(TERRA, 0.62))
    q = shapely.box(m - 5.7, CORNICE + 0.98, m + 5.7, TOP - 0.14)
    f.sheet(q.buffer(0.03, join_style="mitre").difference(q), 0.1, 0.07, fine=True, **tone(TERRA, 1.05))


def toyota_main(p):
    """Dark red brick over terracotta shops; deep bays with triple windows, striped piers, carved brackets under a flat cornice."""
    b, d = p.b, p.d
    S, E, N, W = p.faces((-U, -V, U, V))
    for f, F in ((W, WEST), (N, NORTH)):
        s0, w, step = F["low"]
        low = [(s0 + step * k, s0 + step * k + w) for k in range(F["n"])]
        s0, w, step = F["deep"]
        deep = [(s0 + step * k, s0 + step * k + w) for k in range(F["n"] - 2)]
        if f is N:  # measured from the corner of both streets, which is the right end of this side
            low, deep = ([(f.L - r, f.L - q) for q, r in x][::-1] for x in (low, deep))
        _street_floor(p, f, low, 3 if f is N else None)
        _second(f, low)
        _shaft(f, F, deep)
        _attic(p, f, F, deep)
    line = [(U, V), (-U, V), (-U, -V)]
    run(b, line, [(0, 0), (0.06, 0.02), (0.06, 0.12), (0.2, 0.28), (0.34, 0.36), (0.38, 0.42), (0.38, 0.62), (0, 0.78)], LOW, **TERRA)
    run(b, line, [(0, 0), (0.05, 0.02), (0.05, 0.12), (0.34, 0.24), (0.38, 0.3), (0.38, 0.47), (0, 0.64)], SECOND, **TERRA)
    run(b, line, [(0, 0), (0.06, 0.02), (0.06, 0.2), (0.24, 0.28), (0.27, 0.33), (0.27, 0.46), (0, 0.7)], ATTIC, **TERRA)
    run(b, line, [(0, 0), (0.1, 0.02), (0.1, 0.1), (0.36, 0.12), (0.45, 0.2), (0.45, 0.58), (0, 0.72)], CORNICE, **tone(TERRA, 1.05))
    run(b, line, [(0, 0), (0.05, 0.0), (0.05, 0.08), (-0.35, 0.1)], TOP, **paint(60, 56, 54))
    # East and south: plain brick, small white windows, four broad stacks of dark glass in the middle of the east wall.
    for f in (E, S):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, 5.4, **OLD)
        f.win(0, 13.8, 5.4, 27.0, 6, 3, sash(1.1, 1.9, frame=FRAME, use=OFFICE), **OLD)
        f.win(f.L - 13.8, f.L, 5.4, 27.0, 6, 3, sash(1.1, 1.9, frame=FRAME, use=OFFICE), **OLD)
        f.wall(13.8, f.L - 13.8, 5.4, 27.0, **OLD)
        w = (f.L - 27.6) / 4
        for k in range(4):
            f.pane(13.8 + w * k + 0.5, 13.8 + w * (k + 1) - 0.5, 8.9, 8.9 + 4 * STOREY, 0.02, (4, 4), bar=0.12, frame=(70, 72, 72), use=OFFICE, blinds=0.2, color=OLD["color"])
        f.wall(0, f.L, 27.0, TOP + 0.1, **OLD)
    roof(b, rect(-U, -V, U, V), 32.3, TOP + 0.08, 0.35, (92, 94, 96), RED, TERRA)
    house(b, rect(-10.5, -6.5, 10, 17), 32.2, 38, cladding(150, 152, 152), (92, 94, 96))
    house(b, rect(3, 6.5, 8, 11), 37.9, 40, cladding(150, 152, 152))
    house(b, rect(19.5, -5, 24.6, 6.5), -2, 41, OLD, coping=TERRA)
    b.box(up((27.0, 2.0), 11.2), (7.0, 3.0, 3.6), color=(150, 158, 162), mat=PAINT)
    equipment(d, rect(-21, -21, 21, -8), 32.3, 7, 0.9, big=False)
    p.place((-U, -V, U, V), 41)


# Ornaments -----------------------------------------------------------------------------------------------------------
SIDE = [(0.0, 0.0), (0.09, 0.04), (0.12, 0.2), (0.17, 0.26), (0.18, 0.85), (0.22, 1.3), (0.3, 1.7), (0.37, 2.05), (0.39, 2.42), (0.0, 2.42)]


def _bracket(b):
    """Slender terracotta bracket, 2.42 m tall and 0.4 m wide, swelling towards the cornice; a small drop at its foot."""
    for x, order in ((-0.2, 1), (0.2, -1)):
        b.flat([(x, y, z) for z, y in SIDE], [tuple(range(len(SIDE)))[::order]], **tone(TERRA, 0.86))
    quads(b, [[(-0.2, y0, z0), (0.2, y0, z0), (0.2, y1, z1), (-0.2, y1, z1)] for (z0, y0), (z1, y1) in zip(SIDE[:-2], SIDE[1:-1])], **TERRA)


def _ribs(b):
    """What is carved on it: four bands of leaves above, a flower in a square, a sunk panel, the drop."""
    front = lambda y: np.interp(y, [q[1] for q in SIDE[:-1]], [q[0] for q in SIDE[:-1]])
    for y in (1.42, 1.66, 1.9, 2.14):
        for x in (-0.1, 0.1):
            b.box((x, y, front(y) + 0.02), (0.17, 0.13, 0.08), skip=("-z",), **tone(TERRA, 1.05))
    b.box((0, 1.12, front(1.12) + 0.01), (0.26, 0.26, 0.05), skip=("-z",), **tone(TERRA, 0.8))
    b.box((0, 1.12, front(1.12) + 0.05), (0.13, 0.13, 0.06), skip=("-z",), **tone(TERRA, 1.08))
    b.box((0, 0.6, front(0.6) + 0.005), (0.22, 0.5, 0.02), skip=("-z",), **tone(TERRA, 0.78))
    b.box((0, 0.1, 0.13), (0.24, 0.16, 0.1), skip=("-z",), **tone(TERRA, 1.04))


def _crest(b):
    """Oval shield in a wreath of leaves, 1.9 m wide, over the door."""
    ring = [(0.24 * np.cos(a), 0.34 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 15)[:-1]]
    for scale, z, k in ((1.28, 0.05, 1.05), (1.0, 0.09, 0.85)):
        q = np.array(ring) * scale
        b.flat([(x, y, z) for x, y in q], [tuple(range(len(q)))], **tone(TERRA, k))
        quads(b, [[(*a, 0), (*c, 0), (*c, z), (*a, z)] for a, c in zip(q, np.roll(q, -1, 0))], **tone(TERRA, 0.8))
    for e in (-1, 1):  # leaves that grow outwards and droop
        for k in range(6):
            leaf(b, 0.36 + 0.11 * k, 0.16 - 0.018 * k * k, 50 - 34 * k, 0.26 - 0.02 * k, 0.05, e, **tone(TERRA, 1.06 if k % 2 else 0.9))


BRACKET, RIBS, CREST = Stamp(_bracket), Stamp(_ribs), Stamp(_crest)
