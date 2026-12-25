"""The north end of the bluff: the Comfort Inn on its decks, the Claridge behind it, the white garage above Riverside Drive."""
import numpy as np
import shapely
import shapely.affinity

from .kit import *  # noqa: F403
from .site import rect


def _swirl(r):
    """The hotel's mark: a crescent whose mouth opens to the upper right. Returns (orange, yellow) shapes round (0, 0)."""
    disc = shapely.Point(0, 0).buffer(r, quad_segs=8)
    bite = shapely.affinity.scale(shapely.Point(r * 0.42, r * 0.22).buffer(r * 0.78, quad_segs=8), 1.0, 0.92)
    moon = disc.difference(bite)
    tip = moon.intersection(shapely.box(-r * 0.25, r * 0.28, r * 1.2, r * 1.2))
    return moon.difference(tip), tip


def _slots(f, s0, s1, bays, floor, rows, storey, sill, tall, depth, white, splay=0.55, dark=-0.62):
    """Deck front with long openings whose ends lean in towards the top. bays: [(s0, s1)...]."""
    holes = []
    for k in range(rows):
        y0 = floor + storey * k + sill
        holes += [shapely.Polygon([(q, y0), (r, y0), (r - splay, y0 + tall), (q + splay, y0 + tall)]) for q, r in bays]
    f.cut(holes, floor, floor + storey * rows, depth, s0, s1, reveal=white, **white)
    n = max(1, round((s1 - s0) / 8.6))
    f.win(s0, s1, floor, floor + storey * rows, rows, n, dict(w=(s1 - s0) / n - 0.2, h=storey - 0.35, recess=0.3, bar=0.002, frame=(120, 118, 114), deck=True, use=PARKING), out=dark, color=(120, 118, 114), mat=CONCRETE)


def comfort(p):
    """The eight-sided tower of the 1960s motor hotel: rooms on four sides, blank slabs with the sign between, five decks below."""
    b, d = p.b, p.d
    white, cream = matte(226, 220, 212), matte(208, 196, 180)
    coping = matte(236, 232, 226)
    ring = rect(-22.6, -22.6, 23.4, 23.2)
    inner = rect(-21.7, -21.7, 22.5, 22.3)
    F = p.faces(inner)
    base, storey, rows, top = 3.3, 2.95, 5, 22.3
    band = base + rows * storey - 0.05
    north, south, split = 19.4, 21.7, -6.0
    for i, f in enumerate(F):
        L, g = f.L, f.lowest(0, f.L)
        if i in (2, 3):
            cuts = [(3.0, 11.8), (12.3, 22.6), (23.1, 33.2), (33.7, 41.6)] if i == 3 else [(2.2, 11.4), (12.0, 21.4), (22.0, 31.4), (32.0, 41.6)]
            _slots(f, 2.1, L, cuts, base, rows, storey, 0.8, 1.72, 0.5, white)
            f.wall(0, 2.1, g - 1, band, -0.9, **tone(white, 0.9))
            f.blocks([(2.1, 2.1, g - 1, band)], 0.0, -0.9, faces="l", **white).blocks([(0, 0.65, g - 1, band)], 0.0, -0.9, faces="fr", **white)
        else:
            decks(f, base + 0.35, rows, storey, white, 1.05, 0.0, L, 0.08, 0.5, 9.0)
        # Street level: plain wall between piers, one wide way in for cars.
        gate = (34.4, 41.2) if i == 3 else (3.5, 9.5) if i == 1 else None
        for q, r in ([(0, gate[0]), (gate[1], L)] if gate else [(0, L)]):
            f.wall(q, r, g - 1, base, **white)
        if gate:
            f.hollow(*gate, g - 0.05, base - 0.1, 1.4, "lrt", **tone(white, 0.8))
            f.win(*gate, g - 0.1, base, 1, 1, dict(w=gate[1] - gate[0] - 0.02, h=base - g + 0.1, recess=0.4, bar=0.002, frame=(80, 78, 76), deck=True, use=PARKING), out=-1.4, color=(80, 78, 76))
            f.text("CLEARANCE 6 FT 6 IN", sum(gate) / 2, base - 0.42, 0.24, 0.03, "barlow-condensed", fine=True, weight=700, color=(40, 40, 44))
        if i in (2, 3):
            f.studs([2.1, 12.05, 22.85, 33.45, L - 0.5], 0.8, g - 1, base + 0.5, 0.16, 0.0, "flrt", False, **cream)
            for s in (8.4, 17.0, 28.2) if i == 3 else ():
                f.pane(s - 0.5, s + 0.5, g + 0.02, g + 2.2, 0.02, (1, 1), bar=0.07, frame=(150, 148, 144), glass=(120, 118, 114), use=OFFICE, level=0.0, color=white["color"])
    # Broad white parapet that stands out over the decks.
    O = p.faces(ring)
    for f in O:
        f.blocks([(0, f.L, band, top)], 0.0, -0.3, faces="f", **white)
        f.blocks([(0, f.L, top, top + 0.12)], 0.06, -0.36, faces="ftbi", **coping)
    flatten(b, shapely.Polygon(ring).difference(shapely.Polygon(grow(inner, -0.6))), lambda q: np.stack([q[:, 0], np.full(len(q), band), -q[:, 1]], 1), -UP, True, **(white | {"ao": 0.55}))
    deck = matte(150, 146, 138)
    lid(b, rect(-22.3, split, 23.1, 22.9), north, **deck)
    lid(b, rect(-22.3, -22.3, 23.1, split), south, **tone(deck, 0.96))
    p.face((23.1, split), (-22.3, split)).wall(0, 45.4, north, south, **white)
    for f, h in ((p.face((-22.3, 22.9), (23.1, 22.9)), north), (p.face((23.1, 22.9), (23.1, split)), north), (p.face((-22.3, split), (-22.3, 22.9)), north),
                 (p.face((23.1, split), (23.1, -22.3)), south), (p.face((23.1, -22.3), (-22.3, -22.3)), south), (p.face((-22.3, -22.3), (-22.3, split)), south)):
        f.wall(0, f.L, h, top, **tone(white, 0.94))
    # Pool, artificial lawn and the green striped wind screen of the terrace.
    lid(b, rect(-18.5, -20.6, -8.6, -13.2), south + 0.02, **stone(206, 200, 188))
    lid(b, rect(-17.2, -19.6, -9.8, -14.2), south + 0.06, color=(58, 152, 178), mat=GLASS, light=0.01, prog=WITH_POWER)
    lid(b, rect(-6.5, -21.0, 9.5, -13.8), south + 0.03, **matte(58, 92, 66))
    q = p.face((-7.2, -21.4), (9.6, -21.4))
    q.blocks([(1.4 * k, 1.4 * (k + 1), south, south + 2.3) for k in range(0, 12, 2)], 0.03, -0.06, faces="fblrt", **matte(44, 106, 78))
    q.blocks([(1.4 * k, 1.4 * (k + 1), south, south + 2.3) for k in range(1, 12, 2)], 0.03, -0.06, faces="fblrt", **matte(96, 150, 118))
    back = p.face((9.6, -21.34), (-7.2, -21.34))
    back.wall(0, back.L, south, south + 2.3, **matte(70, 126, 98))
    railing(d, [(-19.0, -13.0, south), (-8.2, -13.0, south), (-8.2, -20.9, south)], 1.1, 1.8, "bars", (224, 222, 216))
    # The tower.
    c, H, h = (1.0, 1.5), 13.8, 4.4
    oct_ = [(c[0] + H, c[1] - h), (c[0] + H, c[1] + h), (c[0] + h, c[1] + H), (c[0] - h, c[1] + H), (c[0] - H, c[1] + h), (c[0] - H, c[1] - h), (c[0] - h, c[1] - H), (c[0] + h, c[1] - H)]
    lo, hi = 24.4, 38.6
    walls(b, grow(oct_, -1.3), 19.2, lo + 0.1, color=from_photo(198, 190, 180), mat=MATTE)
    flatten(b, shapely.Polygon(ccw(oct_)), lambda q: np.stack([q[:, 0], np.full(len(q), lo), -q[:, 1]], 1), -UP, True, **(white | {"ao": 0.45}))
    rooms = dict(w=2.42, h=1.66, mull=(1.21, 0), bar=0.05, recess=0.3, frame=(232, 230, 226), use=HOTEL, blinds=0.8, lift=0.12)
    orange, yellow = _swirl(1.35)
    for i, f in enumerate(p.faces(oct_)):
        L, m = f.L, f.L / 2
        if i % 2 == 0:  # rooms: a frame of slabs and fins that stands a little proud of the slabs beside it
            f.win(0, L, lo, hi - 0.6, 5, 3, rooms, **white)
            y = np.linspace(lo, hi - 0.6, 6)
            f.blocks([(0, L, k - 0.14, k + 0.14) for k in y], 0.3, 0.0, faces="ftb", **coping)
            f.studs(np.linspace(0.1, L - 0.1, 4), 0.2, lo, hi - 0.6, 0.26, 0.0, "flr", False, **coping)
            f.blocks([(0, L, hi - 0.6, hi)], 0.0, 0.0, faces="f", **white)
        else:
            f.wall(0, L, lo, hi, **white)
            f.blocks([(0, 0.5, lo, hi), (L - 0.5, L, lo, hi)], 0.12, 0.0, faces="flrtb", **coping)
            f.blocks([(m - 0.02, m + 0.02, lo, lo + 4.6)], 0.012, faces="f", fine=True, **tone(white, 0.8))
            if i in (3, 5):  # towards the river
                for g_, look in ((orange, (236, 118, 36)), (yellow, (240, 178, 62))):
                    f.sheet(shapely.affinity.translate(g_, m, 35.4), 0.1, 0.0, color=look, mat=PAINT, light=0.14, prog=WITH_POWER)
                letters(f, "Comfort", m, 32.35, 1.12, paint(66, 72, 96), "bitter", 1.4, weight=800, out=0.14, depth=0.1)
                letters(f, "INN", m, 31.0, 0.7, paint(66, 72, 96), "bitter", 1.4, weight=800, spacing=0.1, out=0.14, depth=0.1)
        f.blocks([(0, L, hi, hi + 0.28)], 0.14, -0.3, faces="ftb", **coping).blocks([(0, L, hi - 0.25, hi + 0.28)], 0.0, -0.3, faces="i", **coping)
    lid(b, grow(oct_, -0.3), hi - 0.25, **matte(170, 166, 158))
    a, z = rect(-7.4, -5.6, 9.2, 8.0), rect(-4.8, -2.8, 6.3, 4.9)
    n = np.roll(np.arange(4), -1)
    quads(b, np.stack([[up(q, y) for q in r] for r, y in ((a, hi - 0.25), (a[n], hi - 0.25), (z[n], 40.6), (z, 40.6))], 1), **matte(222, 216, 206))
    house(b, z, 40.4, 44.0, cream, (120, 116, 110), 0.3, coping=matte(86, 78, 72))
    walls(b, rect(-1.4, -2.95, 0.2, -2.7), 40.7, 42.9, color=(96, 90, 84), mat=PAINT)
    cone(d, (-8.6, -8.0), [(0.18, hi - 0.25), (0.18, hi + 0.5), (0.5, hi + 0.6), (0.78, hi + 1.0), (0.82, hi + 1.35), (0.66, hi + 1.8), (0.34, hi + 2.05), (0.0, hi + 2.12)], 12, **paint(232, 230, 224))  # radome
    # Glazed bridge over the alley to the Claridge.
    a, z = np.array([11.0, 8.1]), np.array([31.4, 13.6])
    t = (z - a) / np.hypot(*(z - a))
    o = np.array([t[1], -t[0]]) * 1.4
    for f in (p.face(a + o, z + o), p.face(z - o, a - o)):
        f.win(0, f.L, 22.5, 25.0, 1, 8, dict(w=f.L / 8 - 0.12, h=1.3, recess=0.05, bar=0.05, frame=(196, 190, 182), use=OFFICE, level=0.05, blinds=0.0, lift=0.1), **cream)
    end = p.face(z + o, z - o)
    end.wall(0, end.L, 22.5, 25.0, **cream)
    k = ccw([a + o, z + o, z - o, a - o])
    lid(b, k, 25.0, **matte(168, 164, 156))
    flatten(b, shapely.Polygon(k), lambda q: np.stack([q[:, 0], np.full(len(q), 22.5), -q[:, 1]], 1), -UP, True, **(cream | {"ao": 0.5}))
    p.place(ring, 44)


def claridge(p):
    """The Claridge of 1924: limestone arches, eleven storeys of brown brick, a terracotta storey of pilasters, a plain glass attic of 1960."""
    b, d = p.b, p.d
    wall, lime = brick(182, 132, 112), stone(222, 211, 196)
    side = brick(186, 100, 82)
    terra = stone(226, 208, 194)
    ring = [(5.5, -16.0), (23.3, -16.0), (23.3, 17.0), (-23.5, 17.0), (-23.5, -1.5), (-4.0, -1.5), (5.5, -12.0)]
    F = p.faces(ring)
    base, third = 8.0, 11.9
    step = 3.08
    belt = third + 10 * step  # over the 13th floor
    crown, attic, top = belt + 3.3, belt + 7.9, 56.2
    twelve = dict(w=1.12, h=1.92, mull=(0, 0.96), bar=0.05, recess=0.18, frame=(226, 222, 212), use=FLATS, blinds=0.6, lift=0.1)
    for i, bays in ((1, 5), (2, 7)):
        f = F[i]
        L = f.L
        w = L / bays
        g = f.lowest(0, L)
        C = f.row(w)
        door = C[bays // 2]
        # Two storeys of rusticated limestone with an arch in every bay.
        holes = [arch_shape(c, 4.3, max(f.highest(c - 2, c + 2), g) + 0.35, base - 0.75, 1.75, 10) for c in C]
        f.cut(holes, g - 1, base, 0.6, reveal=lime, **lime)
        for c, h in zip(C, holes):
            y0 = h.bounds[1]
            f.pane(c - 2.15, c + 2.15, y0, base - 0.72, -0.6, (3, 4), bar=0.12, frame=(70, 66, 60), use=SHOP, shop=True, level=0.04, color=(70, 66, 60))
            f.blocks([(c - 2.15, c + 2.15, 4.15, 4.6)], -0.45, -0.6, faces="ftb", **matte(74, 82, 74))
            f.blocks([(c - 0.95, c - 0.72, y0, base - 1.1), (c + 0.72, c + 0.95, y0, base - 1.1)], -0.42, -0.6, faces="flr", **tone(lime, 0.94))
            f.hood(h, 0.5, 0.07, above=base - 2.5, **tone(lime, 1.04))
            f.blocks([(c - 0.3, c + 0.3, base - 1.0, base + 0.05)], 0.36, 0.0, faces="flrb", **tone(lime, 1.03))
        for y in np.arange(1.2, base - 0.9, 0.62):  # joints of the rustication, on the piers
            f.blocks([(q, r, y, y + 0.05) for q, r in zip([0, *[c + 2.65 for c in C]], [*[c - 2.65 for c in C], L])], 0.012, faces="f", fine=True, **tone(lime, 0.62))
        f.run([(0, 0), (0.12, 0.04), (0.12, 0.22), (0.34, 0.36), (0.34, 0.5), (0, 0.6)], base - 0.1, caps=(i == 1, i == 2), **lime)
        # Third floor: pairs of windows with iron balconets, a shield between the bays, the frieze and its cornice.
        f.win(0, L, base, third - 1.05, 1, bays * 2, twelve | {"lift": 0.05, "h": 1.86}, **lime)
        f.blocks([(0, L, third - 1.05, third)], 0.04, 0.0, faces="fb", **terra)
        FLOWER.press(d, f, f.row(0.82), third - 0.56, 0.05)
        SHIELD.press(d, f, [w * k for k in range(1, bays)], base + 1.5, 0.0)
        for c in f.row(w / 2):
            f.blocks([(c - 0.7, c + 0.7, base + 0.72, base + 0.76), (c - 0.7, c + 0.7, base + 1.32, base + 1.36)], 0.3, 0.02, faces="ftb", fine=True, **paint(34, 34, 34))
            f.studs(np.linspace(c - 0.66, c + 0.66, 7), 0.035, base + 0.74, base + 1.34, 0.3, 0.26, "flr", **paint(34, 34, 34))
        f.run([(0, 0), (0.14, 0.04), (0.14, 0.2), (0.5, 0.4), (0.5, 0.56), (0, 0.68)], third - 0.12, caps=(i == 1, i == 2), **terra)
        # The shaft, a floor between two belts, and the terracotta storey.
        f.win(0, L, third, belt, 10, bays * 2, twelve, **wall)
        y = [third + step * (k + 0.5) + 0.1 - 0.96 - 0.14 for k in range(10)]
        for c in f.row(w / 2):
            f.blocks([(c - 0.68, c + 0.68, h, h + 0.14) for h in y], 0.09, 0.0, faces="ftb", fine=True, **lime)
        f.run([(0, 0), (0.2, 0.08), (0.2, 0.3), (0, 0.42)], belt - 0.2, caps=(i == 1, i == 2), **terra)
        f.win(0, L, belt, crown, 1, bays * 2, twelve, **wall)
        f.run([(0, 0), (0.16, 0.06), (0.16, 0.24), (0, 0.34)], crown - 0.18, caps=(i == 1, i == 2), **terra)
        f.win(0, L, crown, attic - 0.7, 1, bays * 2, twelve | {"h": 2.1, "lift": -0.35}, **wall)
        for c in f.row(w / 2):
            FAN.press(b, f, c, crown + 2.75, 0.02)
        f.studs([w / 2 * k for k in range(1, bays * 2)], 0.46, crown + 0.16, attic - 0.75, 0.16, 0.0, "flr", False, **terra)
        f.studs([w / 2 * k for k in range(1, bays * 2)], 0.66, attic - 1.05, attic - 0.75, 0.24, 0.0, "flrb", **terra)
        f.blocks([(0, L, attic - 0.75, attic)], 0.1, 0.0, faces="fb", **terra)
        FLOWER.press(d, f, f.row(1.1), attic - 0.4, 0.1)
        f.run([(0, 0), (0.3, 0.1), (0.3, 0.3), (0.55, 0.5), (0.55, 0.66), (0, 0.8)], attic - 0.12, caps=(i == 1, i == 2), **terra)
        # Brick quoins at the ends of the shaft.
        h = np.arange(third + 0.5, belt - 0.5, 0.92)
        f.blocks([(q, r, k, k + 0.46) for k in h for q, r in ((0, 0.62), (L - 0.62, L))], 0.05, 0.0, faces="ftlr", fine=True, **tone(wall, 1.1))
        # Attic of 1960: metal and glass, set back a little.
        a, z = (0.0, L - 0.15) if i == 1 else (0.15, L)  # the two glass walls meet at the corner of the streets
        f.blocks([(a, a, attic, top - 0.5)], 0.0, -0.15, faces="r", **side) if i == 1 else f.blocks([(z, z, attic, top - 0.5)], 0.0, -0.15, faces="l", **side)
        f.win(a, z, attic, top - 0.5, 1, bays * 3, dict(w=w / 3 - 0.16, h=2.4, recess=0.05, mull=(0, 1.5), bar=0.06, frame=(120, 116, 110), use=FLATS, blinds=0.5), out=-0.15, **paint(92, 84, 78))
        f.blocks([(0, L, top - 0.5, top)], 0.05, -0.2, faces="ftb", **paint(120, 108, 98))
        if i == 2:  # canopy over the door on Adams Avenue
            f.blocks([(door - 4.2, door + 4.2, 4.2, 4.75)], 4.2, 0.0, faces="flrtb", **paint(224, 220, 210))
            f.text("CLARIDGE HOUSE", door, 4.33, 0.3, 4.22, "cinzel", weight=700, color=(60, 48, 40), light=0.12, prog=WITH_POWER, depth=0.03)
            for s in (door - 3.9, door + 3.9):
                y0 = f.low(s, 3.9)
                b.beam(f.at(s, y0 - 0.5, 3.9), f.at(s, 4.25, 3.9), 0.16, 0.16, up=(1, 0, 0), **paint(60, 56, 52))
            LAMPS.press(d, f, f.row(1.4, door - 4, door + 4), 4.19, 2.2)
    # Party walls and the court behind: red brick with plain white windows.
    white = sash(1.0, 1.7, frame=(230, 228, 220), use=FLATS, blinds=0.6)
    for i, cols in ((0, 5), (4, 7), (5, 4), (6, 1)):
        f = F[i]
        lo = f.lowest(0, f.L) - 1
        f.wall(0, f.L, lo, 9.0 if i else 4.0, **side)
        f.win(0, f.L, 9.0 if i else 4.0, attic, 13 if i else 15, cols, white, **side)
        f.wall(0, f.L, attic, top, **side)
    W = F[3]
    lo = W.lowest(0, W.L) - 1
    W.wall(0, 1.9, lo, attic, **wall).wall(1.9, W.L, lo, 9.0, **side)
    W.win(1.9, 6.2, 9.0, attic, 13, 2, white, **side)
    W.wall(6.2, W.L, 9.0, attic, **side).wall(0, W.L, attic, top, **side)
    for h in (22, 31, 40, 47):
        W.blocks([(9.0, 9.7, h, h + 0.8)], 0.02, faces="f", fine=True, **paint(80, 48, 42))
    roof(b, ring, 55.5, top, 0.35, (172, 168, 160), side, paint(120, 108, 98))
    tower = rect(-23.5, -1.5, -17.4, 11.0)
    walls(b, tower, top - 0.9, 61.0, **side)
    roof(b, tower, 60.6, 61.0, 0.3, (96, 90, 86), side, tone(terra, 0.9))
    house(b, rect(5.4, -3.8, 16.0, 7.2), 55.4, 63.1, side, (150, 146, 138), 0.4, coping=tone(terra, 0.9))
    equipment(d, rect(-15, 1, 3, 14), 55.5, 24, 1.0)
    house(b, [(-23.5, -16.0), (5.5, -16.0), (5.5, -12.0), (-4.0, -1.5), (-23.5, -1.5)], -1.5, 12.6, side, (150, 146, 138))
    house(b, rect(-18.4, -9.6, -12.8, -3.8), 12.0, 17.8, side, (140, 136, 130))
    p.place(ring, 63)


def front_garage(p):
    """Two parking decks side by side, white with turquoise sills, seen all along the river."""
    b, d = p.b, p.d
    white, teal = matte(228, 228, 224), paint(74, 206, 206)
    u0, u1, v0, v1, mid = -18.9, 20.2, -47.6, 47.4, 1.8
    west, east = 6.0, 7.0
    asphalt = matte(118, 118, 120)
    W, S, N, E = p.face((u0, v1), (u0, v0)), p.face((u0, v0), (u1, v0)), p.face((u1, v1), (u0, v1)), p.face((u1, v0), (u1, v1))
    L, top = W.L, 7.7
    # Towards Riverside Drive: two rows of long openings; the lower one ends where the street climbs.
    first, w = 9.0, 7.35
    n = 11
    bays = [(first + w * k + 0.35, first + w * (k + 1) - 0.35) for k in range(n)]
    holes = [shapely.box(q, 4.72, r, 6.0) for q, r in bays] + [shapely.box(q, 1.95, r, 3.05) for q, r in bays[:8]]
    W.cut(holes, W.lowest(0, L) - 1.2, top, 0.4, reveal=white, **white)
    W.win(first, first + w * n, 1.6, 6.3, 2, n, dict(w=w - 0.1, h=1.9, recess=0.4, bar=0.002, frame=(110, 110, 108), deck=True, use=PARKING), out=-0.28, color=(110, 110, 108), mat=CONCRETE)
    W.blocks([(q, r, 4.36, 4.72) for q, r in bays] + [(q, r, 1.6, 1.95) for q, r in bays[:8]], 0.05, 0.0, faces="flrtb", **teal)
    W.blocks([(0, L, top - 0.16, top + 0.06)], 0.12, -0.3, faces="ftbi", **white)
    W.studs(W.row(0.74), 0.4, 6.75, 7.2, 0.04, 0.0, **tone(white, 0.95))
    for q, r, h0, h1 in ((2.0, 7.4, 0.4, 6.2), (first + w * 8 + 0.8, first + w * 10 - 0.6, 0.6, 3.6)):  # framed panels
        g = shapely.box(q, h0, r, h1)
        W.sheet(g.difference(g.buffer(-0.14, join_style="mitre")), 0.06, 0.0, **tone(white, 0.94))
    for f in (S, N):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, top, **white)
        q = f.sub(f.L - 18, f.L - 2) if f is N else f.sub(2, 18)
        q.blocks([(0.4, 7.4, 4.36, 4.72), (8.2, 15.2, 4.36, 4.72)], 0.05, 0.0, faces="flrtb", **teal)
        q.win(0, 16, 4.72, 6.0, 1, 2, dict(w=7.0, h=1.26, recess=0.6, bar=0.002, frame=white["color"], deck=True, use=PARKING), out=0.012, **white)
        f.blocks([(0, f.L, top - 0.16, top + 0.06)], 0.12, -0.3, faces="ftbi", **white)
    E.wall(0, E.L, E.lowest(0, E.L) - 1, east + 1.0, **white)
    E.blocks([(0, E.L, east + 0.95, east + 1.12)], 0.08, -0.32, faces="ftbi", **white)
    lid(b, rect(u0 + 0.3, v0 + 0.3, mid, v1 - 0.3), west, **asphalt)
    lid(b, rect(mid, v0 + 0.3, u1 - 0.3, v1 - 0.3), east, **tone(asphalt, 1.05))
    p.face((mid, v1), (mid, v0)).wall(0, v1 - v0, west, east + 0.55, **white)
    p.face((mid + 0.25, v0), (mid + 0.25, v1)).wall(0, v1 - v0, east, east + 0.55, **white)
    lid(b, rect(mid, v0 + 0.3, mid + 0.25, v1 - 0.3), east + 0.55, **white)
    for a, c, h, h1 in (((u0 + 0.3, v0), (u0 + 0.3, v1), west, top), ((u1 - 0.3, v1), (u1 - 0.3, v0), east, east + 1.0), ((mid, v0 + 0.3), (u0, v0 + 0.3), west, top), ((u1, v0 + 0.3), (mid, v0 + 0.3), east, top), ((u0, v1 - 0.3), (mid, v1 - 0.3), west, top), ((mid, v1 - 0.3), (u1, v1 - 0.3), east, top)):
        f = p.face(a, c)
        f.wall(0, f.L, h, h1, **tone(white, 0.95))
    line = matte(214, 212, 204)
    q = []
    for x0, x1, y in ((u0 + 0.6, u0 + 5.4, west), (mid - 5.2, mid - 0.4, west), (mid + 0.7, mid + 5.4, east), (u1 - 5.4, u1 - 0.7, east)):  # painted stalls
        for v in np.arange(v0 + 9, v1 - 8.5, 2.62):
            if not -12 < v < -3 or x0 < -10 or x1 > 15:
                q.append([up((x0, v), y + 0.02), up((x1, v), y + 0.02), up((x1, v + 0.1), y + 0.02), up((x0, v + 0.1), y + 0.02)])
    quads(d, q, **line)
    # Stair houses with brown roofs, and the curved walls round the ramps at both ends.
    brown = matte(150, 112, 88)
    for r, h in ((rect(-9.4, -11.2, 1.8, -4.4), 8.4), (rect(1.8, -11.2, 10.6, -4.4), 9.9), (rect(-18.4, 40.8, -10.4, 47.0), 8.6), (rect(12.2, -47.2, 19.8, -42.6), 10.0)):
        house(b, r, west, h, white, brown["color"], 0.12, coping=white)
    for sign in (1, -1):
        o = (1.0, sign * 47.4)
        arc = [(o[0] + r * np.cos(t) * 1.0, o[1] - sign * r * np.sin(t) * 0.72) for r, ts in ((10.4, np.linspace(0.32, np.pi - 0.32, 11)), (8.2, np.linspace(np.pi - 0.32, 0.32, 11))) for t in ts]
        walls(b, ccw(arc), west, 8.5, **white)
        lid(b, arc, 8.5, **brown)
        b.prism(shapely.box(-7.2, sign * 47.0 - (3.2 if sign > 0 else 0), 9.0, sign * 47.0 + (0 if sign > 0 else 3.2)), 7.72, 7.9, bottom=True, **brown)
    for u_, h in ((-8.4, west), (11.5, east)):  # lamps of the upper decks
        for v in (-32, -18, 6, 20, 34):
            y0, y1 = up((u_, v), h), up((u_, v), h + 6.4)
            d.beam(y0, y1, 0.12, 0.12, up=(1, 0, 0), **metal(150, 152, 154))
            d.box(up((u_, v), h + 6.45), (1.5, 0.12, 0.34), color=(150, 152, 154), mat=METAL)
            d.box(up((u_, v), h + 6.36), (1.3, 0.05, 0.26), color=(255, 240, 214), mat=LAMP, light=5.0, prog=WITH_LAMPS)
            p.lamp(u_, v, h + 6.3)
    p.place((u0, v0, u1, v1), 10)


# Ornaments -----------------------------------------------------------------------------------------------------------
def _flower(b):
    """One turn of the arabesque in the friezes: a flower between two leaves."""
    c = (212, 190, 172)
    rosette(b, 0.24, 6, 0.05, c)
    for s in (-1, 1):
        b.flat([(s * 0.22, 0.0, 0.02), (s * 0.4, -0.2, 0.02), (s * 0.43, 0.0, 0.05), (s * 0.36, 0.24, 0.02)][::s], [(0, 1, 2, 3)], color=from_photo(204, 180, 162), mat=STONE)


def _shield(b):
    """Cartouche: an oval shield in a scrolled frame."""
    for w, h, z, c in ((0.52, 0.78, 0.07, (212, 200, 184)), (0.34, 0.54, 0.15, (228, 218, 204))):
        a = np.linspace(0, 2 * np.pi, 11)[:-1]
        f = [(w * np.cos(t), h * np.sin(t), z) for t in a]
        b.flat(f, [tuple(range(10))], color=c, mat=STONE)
        r = [(x, y, 0.0) for x, y, _ in f]
        quads(b, [[r[i], r[(i + 1) % 10], f[(i + 1) % 10], f[i]] for i in range(10)], color=c, mat=STONE)
    b.box((0, 0.86, 0.08), (0.5, 0.2, 0.16), color=from_photo(218, 206, 190), mat=STONE)


def _fan(b):
    """Terracotta half circle over a window of the fifteenth floor."""
    a = np.linspace(0, np.pi, 9)
    for r, z, c in ((0.86, 0.1, (226, 208, 194)), (0.62, 0.06, (196, 170, 154))):
        b.flat([(0, 0, z), *[(r * np.cos(t), r * np.sin(t), z + (0.05 if r < 0.7 else 0)) for t in a]], [(0, i, i + 1) for i in range(1, 9)], color=c, mat=STONE)
    out = [(0.86 * np.cos(t), 0.86 * np.sin(t)) for t in a]
    quads(b, [[(*q, 0.0), (*q, 0.1), (*r, 0.1), (*r, 0.0)][::-1] for q, r in zip(out, out[1:])], color=from_photo(214, 194, 178), mat=STONE)
    b.box((0, 0.36, 0.12), (0.16, 0.5, 0.1), color=from_photo(232, 216, 204), mat=STONE)


FLOWER, SHIELD, FAN = Stamp(_flower), Stamp(_shield), Stamp(_fan)
LAMPS = Stamp(lambda b: b.box((0, 0, 0), (0.16, 0.03, 0.16), color=(255, 226, 180), mat=LAMP, light=4.0, prog=WITH_POWER))
