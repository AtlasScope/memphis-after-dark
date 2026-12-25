"""Everything on the water that is not a towboat or a barge: excursion boats, the cruise ship, the buoy tender, the dredge, small craft, docks, buoys."""

import numpy as np

from mesh_format import GLASS, LAMP, MATTE, METAL, PAINT, WOOD

from boats import skiff
from parts import (CAP, CLOTH, DARK, DECK, DRIFTWOOD, FABRIC, GREY, HOUSE, HULL, NAME, PLATE, RIBS, ROOF, STACK, STRIPE, TRIM, WALKED, WHITE, Vessel, at, board, boxes, dome, door,
                   edges, frame_on, lamp, on_wall, plating, post, quad, rail, ring_of, slab, solid, staff, tire, window)

RED, GOLD = (168, 28, 34), (204, 164, 74)


def simple_hull(b, length, width, deck, bow=0.35, low=-0.9, tip=0.55, part=HULL, color=WHITE, top=DECK, mat=PLATE):
    """Boat-shaped hull: full aft, drawn in over the forward `bow` share of the length."""
    L, H = length / 2, width / 2
    k = np.r_[np.linspace(-L, L - length * bow, 3), L - length * bow * (1 - np.array([0.35, 0.62, 0.82, 0.95, 1.0]))]
    w = np.r_[[H * 0.94, H, H], H * (1 - (1 - tip) * np.array([0.12, 0.34, 0.6, 0.84, 1.0]))]
    y = np.r_[[deck] * 3, deck + np.array([0.02, 0.08, 0.18, 0.28, 0.34]) * min(1.5, deck)]
    if b.lod == 2:
        k, w, y = k[[0, 2, 4, 7]], w[[0, 2, 4, 7]], y[[0, 2, 4, 7]]
    for i in range(len(k) - 1):
        for s in (1, -1):
            p = [(s * w[i] * 0.94, k[i], low), (s * w[i + 1] * 0.9, k[i + 1], low), (s * w[i + 1], k[i + 1], y[i + 1]), (s * w[i], k[i], y[i])]
            quad(b, p if s > 0 else p[::-1], color=color, mat=mat, part=part)
        quad(b, [(-w[i], k[i], y[i]), (w[i], k[i], y[i]), (w[i + 1], k[i + 1], y[i + 1]), (-w[i + 1], k[i + 1], y[i + 1])], color=GREY, mat=WALKED, part=top)
    quad(b, [(-w[0] * 0.94, k[0], low), (w[0] * 0.94, k[0], low), (w[0], k[0], y[0]), (-w[0], k[0], y[0])], color=color, mat=mat, part=part)
    quad(b, [(w[-1] * 0.9, k[-1], low), (-w[-1] * 0.9, k[-1], low), (-w[-1], k[-1], y[-1]), (w[-1], k[-1], y[-1])], color=color, mat=mat, part=part)


def queen(name, lod):
    """Triple-deck excursion boat in the shape of a sternwheeler: open galleries, two tall stacks with crowns, red wheel aft."""
    b = Vessel(name, lod)
    simple_hull(b, 30.5, 9.1, 1.0, 0.24, tip=0.45)
    y = 1.0
    levels = [(-10.6, 9.6, 3.5, 4.45), (-10.2, 8.6, 3.3, 4.35), (-3.0, 5.6, 2.2, 4.25)]
    for k, (back, front, half, over) in enumerate(levels):
        top = y + 2.45
        ring = ring_of(half, back, front, 0.8)
        for a, c in edges(ring):
            plating(b, a, c, y, top - 0.1)
            _, _, size = frame_on(a, c)
            if size > 2:
                n = int(size / (1.35 if lod == 0 else 2.7))
                for i in range(n):  # a gallery of tall windows, the light behind them turned down for the evening: 100 lux on pale walls
                    window(b, a, c, size * (i + 0.5) / n, y + 0.62, size / n * 0.66, 1.42, 0.022, frame=(150, 30, 34), frame_part=TRIM)
        deck = ring_of(over, -11.4, front + (2.6 if k < 2 else 1.2) if k < 2 else 9.8, 1.6)
        slab(b, deck, top, lip=0.3)
        rail(b, [(over - 0.08, -11.2), (over - 0.08, deck[1][1]), (over - 1.6, deck[2][1] - 0.1), (-over + 1.6, deck[2][1] - 0.1), (-over + 0.08, deck[1][1]), (-over + 0.08, -11.2)], top, h=1.0, gap=0.9)
        rail(b, [(-over + 0.08, -11.2), (over - 0.08, -11.2)], top)
        if lod < 2:
            for s in (-1, 1):
                for n in np.arange(-10.6, deck[1][1], 2.35):
                    b.tube([at(s * (over - 0.14), n, y), at(s * (over - 0.14), n, top - 0.2)], 0.055, sides=6 if lod == 0 else 3, caps=False, color=WHITE, mat=PAINT, part=HOUSE)
                    if lod == 0:  # sawn brackets where column meets beam
                        for d in (-1, 1):
                            b.flat([at(s * (over - 0.14), n, top - 0.3), at(s * (over - 0.14), n + d * 0.62, top - 0.3), at(s * (over - 0.14), n, top - 0.86)], [(0, 1, 2), (2, 1, 0)], color=RED, mat=PAINT, part=TRIM)
        for s in (-1, 1):
            for n in np.arange(-9.5, 9, 3.7):
                lamp(b, s * (over - 0.4), n, top - 0.32, 0.16, 1, 0.2, 0.16)
        y = top
    # Rows of bulbs along the eaves, as on every excursion boat after dark.
    if lod == 0:
        for k, lev in enumerate((3.45, 5.9, 8.35)):
            for s in (-1, 1):
                for n in np.arange(-11, 8, 0.95):
                    b.box(at(s * 4.42, n, lev - 0.36), (0.07, 0.09, 0.07), color=(255, 206, 130), mat=LAMP, light=9.0, prog=6)
    # Pilothouse, stacks, whistle.
    base = ring_of(1.7, 5.9, 8.9, 0.4)
    for a, c in edges(base):
        plating(b, a, c, y, y + 0.95)
        _, _, size = frame_on(a, c)
        n = max(1, round(size / 0.95))
        plating(b, a, c, y + 2.0, y + 2.3)
        for i in range(n):
            q = [on_wall(a, c, size * (i + 0.05) / n, y + 0.95), on_wall(a, c, size * (i + 0.95) / n, y + 0.95), on_wall(a, c, size * (i + 0.95) / n, y + 2.0), on_wall(a, c, size * (i + 0.05) / n, y + 2.0)]
            b.flat(q, [(0, 1, 2, 3)], color=(36, 44, 50), mat=GLASS, light=0.0009, prog=8)
    slab(b, ring_of(2.2, 5.4, 9.5, 0.5), y + 2.5, lip=0.24, top=TRIM)
    b.lathe([(1.0, 0), (0.8, 0.35), (0.3, 0.6), (0.12, 0.75), (0.12, 1.1), (0, 1.3)], center=at(0, 7.4, y + 2.5), sides=8, color=WHITE, mat=PAINT)
    for s in (-1, 1):
        x, n = s * 1.75, 10.4
        b.tube([at(x, n, 5.9), at(x, n, 14.2)], 0.34, sides=12 if lod == 0 else 6, color=(22, 22, 24), mat=PAINT, part=STACK)
        if lod < 2:
            b.lathe([(0.34, 0), (0.42, 0.1), (0.36, 0.3), (0.44, 0.5), (0.78, 1.05), (0.74, 1.1), (0.3, 0.7)], center=at(x, n, 14.1), sides=14 if lod == 0 else 6, color=GOLD, mat=PAINT, part=CAP)
            b.beam(at(x, n, 13.0), at(s * 4.1, 6.0, 8.4), 0.03, 0.03, color=DARK, mat=PAINT)
    if lod < 2:
        b.beam(at(-1.75, 10.4, 12.6), at(1.75, 10.4, 12.6), 0.07, 0.07, color=(22, 22, 24), mat=PAINT)
        # Landing stage on the bow and the frame that carries it.
        solid(b, 0, 13.6, 1.5, 1.5, 7.4, 0.16, skip=(), color=(150, 120, 88), mat=WOOD)
        b.beam(at(0, 11.6, 1.2), at(0, 11.6, 8.2), 0.16, 0.16, up=(1, 0, 0), color=WHITE, mat=PAINT)
        for d in (-0.65, 0.65):
            b.beam(at(0, 11.6, 8.0), at(d, 16.6, 1.8), 0.03, 0.03, color=DARK, mat=PAINT)
    for s in (-1, 1):  # the frame of the wheel
        solid(b, s * 3.6, -13.2, 0.7, 0.35, 5.2, 0.5, skip=(), color=WHITE, part=HOUSE)
        b.beam(at(s * 3.6, -11.2, 3.4), at(s * 3.6, -13.6, 1.6), 0.18, 0.18, color=WHITE, mat=PAINT, part=HOUSE)
    solid(b, 0, -11.9, 5.75, 7.6, 1.1, 0.12, skip=(), color=RED, part=TRIM)
    board(b, (4.36, -6.8), (4.36, 1.2), 3.62, 0.8, 0.6)
    board(b, (-4.36, 1.2), (-4.36, -6.8), 3.62, 0.8, 0.6)
    b.marks = {"side": (2.4, 7.4, y + 0.6), "stern": (0, -11.4, y + 0.6), "search": [(1.2, 9.3, y + 2.9)], "wash": -16.0, "wheel": (0.0, -13.6, 1.55), "flag": staff(b, 0.0, -11.05, 8.35, 3.6, 0.9)}
    return b


def wheel(name, lod):
    """Paddle wheel: twelve arms, buckets of red plank; turns about its axle."""
    b = Vessel(name, lod)
    R, W, n = 2.35, 6.4, 12 if lod < 2 else 6
    b.tube([(-W / 2 - 0.3, 0, 0), (W / 2 + 0.3, 0, 0)], 0.16, sides=8, color=(40, 40, 42), mat=METAL)
    for k in range(n):
        a = 2 * np.pi * k / n
        d = np.array([0, np.cos(a), np.sin(a)])
        for x in (-W / 2, 0, W / 2) if lod == 0 else (-W / 2, W / 2):
            b.beam((x, *(d * 0.1)[1:]), (x, *(d * R)[1:]), 0.09, 0.12, up=(1, 0, 0), color=RED, mat=PAINT)
        for r, h in ((R - 0.28, 0.5), (R * 0.62, 0.22)):
            p = [np.array([x, 0, 0]) + d * (r + e) for x, e in ((-W / 2, -h / 2), (W / 2, -h / 2), (W / 2, h / 2), (-W / 2, h / 2))]
            b.flat(p, [(0, 1, 2, 3), (3, 2, 1, 0)], color=RED, mat=PAINT)
        if lod == 0:
            for x in (-W / 2, W / 2):
                e = 2 * np.pi * (k + 1) / n
                b.beam((x, *(d * R * 0.9)[1:]), (x, R * 0.9 * np.cos(e), R * 0.9 * np.sin(e)), 0.07, 0.07, up=(1, 0, 0), color=RED, mat=PAINT)
    return b


def viking(name, lod):
    """The Viking Mississippi class: 137 m, five decks of cabins with glazed balconies, a tiered bow. Length and width as published, the rest after pictures."""
    b = Vessel(name, lod)
    L, H = 68.5, 11.3
    simple_hull(b, 137.0, 22.6, 3.1, 0.1, low=-1.4, tip=0.66, color=WHITE)
    b.beam(at(H + 0.03, -L, 0.5), at(H + 0.03, 54, 0.5), 0.06, 0.5, color=(150, 28, 36), mat=PAINT, part=STRIPE)
    b.beam(at(-H - 0.03, -L, 0.5), at(-H - 0.03, 54, 0.5), 0.06, 0.5, color=(150, 28, 36), mat=PAINT, part=STRIPE)
    y, pitch = 3.1, 2.85
    for k in range(5):
        front = 56.0 - 3.6 * k
        back = -66.5 + (2.0 if k > 3 else 0)
        half = H - 0.3 if k < 4 else H - 4.5
        if k == 4:
            back, front = -48.0, 38.0
        ring = ring_of(half - 1.25 if k < 4 else half, back, front, 3.0)
        for a, c in edges(ring):
            plating(b, a, c, y, y + pitch - 0.1)
            d, _, size = frame_on(a, c)
            if size < 3:
                continue
            bay = 4.1 if abs(d[1]) > 0.9 else 1.9
            n = max(1, int(size / bay))
            for i in range(n):
                if lod == 2:
                    break
                window(b, a, c, size * (i + 0.5) / n, y + 0.12, size / n * 0.84, 2.15, 0.03, rim=0.05 if lod == 0 else 0)
                if abs(d[1]) > 0.9 and k in (1, 2, 3):
                    s = 1 if a[0] > 0 else -1
                    m = a[1] + d[1] * size * i / n
                    b.flat([at(s * (half - 1.25), m, y), at(s * half, m, y), at(s * half, m, y + pitch - 0.2), at(s * (half - 1.25), m, y + pitch - 0.2)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=WHITE, mat=PAINT, part=HOUSE, ao=0.7)
            if lod == 2:
                mid = [(*a, y + 0.4), (*c, y + 0.4), (*c, y + 2.2), (*a, y + 2.2)]
                o = frame_on(a, c)[1] * 0.05
                quad(b, [(p[0] + o[0], p[1] + o[1], p[2]) for p in mid], color=(60, 72, 80), mat=GLASS, light=0.02, prog=2)
        if k in (1, 2, 3):
            for s in (1, -1):
                p = [(s * half, back + 1, y + 0.1), (s * half, front - 3, y + 0.1), (s * half, front - 3, y + 1.1), (s * half, back + 1, y + 1.1)]
                quad(b, p if s > 0 else p[::-1], color=(120, 140, 146), mat=GLASS)
                b.beam(at(s * half, back + 1, y + 1.12), at(s * half, front - 3, y + 1.12), 0.07, 0.06, color=(190, 192, 192), mat=METAL)
        top = y + pitch
        slab(b, ring_of(half + 0.1, back - 0.6, front + (3.4 if k < 4 else 1.4), 3.2), top, lip=0.32, top=ROOF, edge=HOUSE, edge_color=WHITE)
        if lod < 2:
            e, f = half, front + (3.3 if k < 4 else 1.3)
            rail(b, [(e, f - 8), (e, f - 3.2), (e - 3.2, f), (-e + 3.2, f), (-e, f - 3.2), (-e, f - 8)], top, gap=1.9)
        for s in (-1, 1):
            for n in np.arange(back + 4, front, 9.0):
                lamp(b, s * (half - 0.5), n, top - 0.36, 0.22, 1, 0.3, 0.12)
        y = top
    # Bridge, sun deck awnings, funnel.
    ring = ring_of(5.2, 38.6, 44.0, 1.4)
    yb = y - pitch
    for a, c in edges(ring):
        plating(b, a, c, yb, yb + 0.9)
        plating(b, a, c, yb + 2.1, yb + 2.6)
        quad(b, [(*a, yb + 0.9), (*c, yb + 0.9), (*c, yb + 2.1), (*a, yb + 2.1)], color=(30, 40, 48), mat=GLASS, light=0.0009, prog=8)
    slab(b, ring_of(6.0, 38.0, 45.0, 1.6), yb + 2.75, lip=0.24, edge=HOUSE, edge_color=WHITE)
    solid(b, 0, -40, y, 5.0, 8.0, 2.6, color=WHITE, part=HOUSE)
    solid(b, 0, -40, y + 2.6, 4.2, 6.4, 0.9, color=(150, 28, 36), part=STRIPE)
    boxes(b, [(-6, -34), (6, -34), (6, 24), (-6, 24)], y, 5, 12)
    if lod < 2:
        post(b, 0, 40.5, yb + 2.7, yb + 8.0, 0.12, color=WHITE)
        dome(b, 2.5, 39.5, yb + 2.75, 0.8)
        dome(b, -2.5, 39.5, yb + 2.75, 0.8)
        b.beam(at(-1.4, 41.2, yb + 6.0), at(1.4, 41.2, yb + 6.0), 0.2, 0.16, color=WHITE, mat=PAINT)
    board(b, (H + 0.0, 30), (H + 0.0, 46), 1.15, 1.5, 1.2, NAME, HOUSE, 0.05)
    board(b, (-H - 0.0, 46), (-H - 0.0, 30), 1.15, 1.5, 1.2, NAME, HOUSE, 0.05)
    b.marks = {"side": (5.4, 41, yb + 1.6), "stern": (0, -L + 2, y - 3), "search": [(0, 44.6, yb + 3.1)], "wash": -L, "flag": staff(b, 0.0, -48.3, y, 3.6, 1.1)}
    return b


def flag(name, lod):
    """The Stars and Stripes, 1.2 by 2 m, spread forward from the top of its staff. Every stripe and star is a piece of its own; the
    vertex shader lets the cloth hang and wave."""
    b = Vessel(name, lod)
    high, long, columns = 1.2, 2.0, 16 if lod == 0 else 5
    red, white, blue = (178, 28, 48), (236, 234, 228), (34, 44, 92)
    cuts = sorted({*np.linspace(0, long, columns + 1).round(3), round(long * 0.4, 3)})
    turn = np.arange(10) * np.pi / 5
    tips = np.c_[np.sin(turn), np.cos(turn)] * np.where(np.arange(10) % 2, 0.014, 0.034)[:, None]
    for face in (1, -1):
        def sheet(corners, faces, color, out=0.0, face=face):
            # Seen from the other side everything runs the other way round.
            b.flat([at(face * out, n, y) for n, y in corners], [f[::face] for f in faces], color=color, mat=FABRIC, part=CLOTH)

        for k in range(13):
            y0, y1 = -high * (k + 1) / 13, -high * k / 13
            for n0, n1 in zip(cuts, cuts[1:]):
                sheet([(n0, y0), (n1, y0), (n1, y1), (n0, y1)], [(0, 1, 2, 3)], blue if k < 7 and n1 < long * 0.4 + 0.01 else white if k % 2 else red)
        for row in range(9 if lod == 0 else 0):
            for column in range(5 if row % 2 else 6):
                n, y = long * 0.4 * (column + (1.0 if row % 2 else 0.5)) / 6, -high * 7 / 13 * (row + 1) / 10
                points = [((i + 9) % 10, (i + 1) % 10, i) for i in range(0, 10, 2)]
                sheet([(n + dn, y + dy) for dn, dy in tips], [*(p[::-1] for p in points), (9, 7, 5, 3, 1)], white, 0.006)
    return b


def nun(b, e, n, y, red=True):
    """River buoy: a cone on a drum for red, a flat-topped can for green, with the fins that show up on radar."""
    color = (196, 40, 34) if red else (22, 96, 62)
    p = [(0.62, -1.2), (0.62, 0.55), (0.5, 0.8)] + ([(0.42, 1.0), (0.06, 1.95), (0, 1.97)] if red else [(0.5, 1.75), (0, 1.76)])
    b.lathe(p, center=at(e, n, y), sides=14 if b.lod == 0 else 7, color=color, mat=PAINT)
    if b.lod == 0:
        b.lathe([(0.64, 0.5), (0.64, 0.6)], center=at(e, n, y), sides=14, color=(226, 226, 220), mat=PAINT)
        b.tube([at(e - 0.1, n, y + 1.9), at(e, n, y + 2.08), at(e + 0.1, n, y + 1.9)], 0.02, sides=4, color=GREY, mat=METAL)


def buoy(red):
    def make(name, lod):
        b = Vessel(name, lod)
        nun(b, 0, 0, 0, red)
        return b
    return make


def tender(name, lod):
    """Coast Guard river buoy tender with her crane barge made fast ahead, 62.5 m together. Origin amidships of the boat."""
    b = Vessel(name, lod)
    black, buff = (22, 23, 25), (206, 164, 92)
    simple_hull(b, 22.9, 6.7, 1.0, 0.12, tip=0.86, part=0, color=black, top=0, mat=PAINT)
    y = 1.0
    ring = ring_of(2.5, -8.0, 6.2)
    for a, c in edges(ring):
        plating(b, a, c, y, y + 2.2, part=0)
        d, _, size = frame_on(a, c)
        n = max(2, int(size / 1.9))
        for i in range(n):
            if i % 3 == 1:
                door(b, a, c, size * (i + 0.5) / n, y, color=(196, 198, 196))
            else:
                window(b, a, c, size * (i + 0.5) / n, y + 1.05, 0.5, 0.5, 0.05)
    slab(b, ring_of(3.2, -8.8, 7.4, 0.6), y + 2.3, top=0, edge=0, soffit=0, edge_color=WHITE, color=(120, 126, 130))
    y += 2.3
    rail(b, [(3.1, 1.0), (3.1, -8.7), (-3.1, -8.7), (-3.1, 1.0)], y, part=0)
    low, high = ring_of(2.1, 1.6, 6.0, 0.6), ring_of(2.25, 1.45, 6.15, 0.62)
    for (a, c), (p, q) in zip(edges(low), edges(high), strict=True):
        plating(b, a, c, y, y + 0.95, part=0)
        quad(b, [(*a, y + 0.95), (*c, y + 0.95), (*q, y + 2.0), (*p, y + 2.0)], color=(38, 48, 54), mat=GLASS, light=0.0009, prog=8)
        if lod < 2:
            b.beam(at(*a, y + 0.95), at(*p, y + 2.0), 0.1, 0.1, up=(1, 0, 0), color=WHITE, mat=PAINT)
    slab(b, ring_of(2.7, 1.0, 6.7, 0.7), y + 2.3, lip=0.2, top=0, edge=0, soffit=0, edge_color=WHITE, color=(200, 202, 200))
    solid(b, 0, -3.2, y, 1.5, 2.2, 2.4, color=buff)
    solid(b, 0, -3.2, y + 2.4, 1.6, 2.3, 0.4, color=black)
    if lod < 2:
        post(b, 0, 2.6, y + 2.3, y + 6.2, 0.08, color=buff)
        b.beam(at(-0.9, 2.9, y + 4.4), at(0.9, 2.9, y + 4.4), 0.14, 0.14, color=WHITE, mat=PAINT)
        for s in (-1, 1):  # the red slash on the bow quarter
            for w0, w1, col in ((0.0, 0.75, (200, 34, 38)), (0.85, 1.05, WHITE), (1.15, 1.35, (30, 60, 130))):
                n = 6.0
                p = [(s * 3.37, n - w1, -0.2), (s * 3.37, n - w0, -0.2), (s * 3.37, n - w0 - 0.7, 1.0), (s * 3.37, n - w1 - 0.7, 1.0)]
                quad(b, p if s > 0 else p[::-1], color=col, mat=PAINT)
            tire(b, s * 3.4, -5.0, 0.4, 0.45, (s, 0))
            tire(b, s * 3.4, 0.5, 0.4, 0.45, (s, 0))
    for s in (-1, 1):
        solid(b, s * 1.6, 11.6, -0.4, 0.8, 0.5, 3.4, color=black)
        lamp(b, s * 2.6, -4, y - 0.35, 0.8, 0, 0.12)
        lamp(b, s * 2.6, 3, y - 0.35, 0.8, 0, 0.12)
    # The work barge.
    n0, n1, W = 12.2, 51.6, 9.1
    for s in (1, -1):
        p = [(s * W / 2, n0, -0.9), (s * W / 2, n1 - 3, -0.9), (s * W / 2, n1, 0.5), (s * W / 2, n1, 1.25), (s * W / 2, n0, 1.25)]
        b.flat([at(*q) for q in (p if s > 0 else p[::-1])], [(0, 1, 2, 3, 4)], color=black, mat=PLATE)
    quad(b, [(-W / 2, n0, 1.25), (W / 2, n0, 1.25), (W / 2, n1, 1.25), (-W / 2, n1, 1.25)], color=(126, 74, 58), mat=WALKED)
    quad(b, [(W / 2, n1, 0.5), (-W / 2, n1, 0.5), (-W / 2, n1, 1.25), (W / 2, n1, 1.25)], color=black, mat=PLATE)
    quad(b, [(-W / 2, n0, -0.9), (W / 2, n0, -0.9), (W / 2, n0, 1.25), (-W / 2, n0, 1.25)], color=black, mat=PLATE)
    solid(b, 0, 17.5, 1.25, 5.2, 5.0, 2.6, color=(186, 60, 48))
    solid(b, 2.9, 26, 1.25, 2.0, 2.0, 1.4, color=buff)
    post(b, 2.9, 26, 2.6, 4.4, 0.55, color=buff)
    b.beam(at(2.9, 26, 4.2), at(1.0, 34, 8.2), 0.5, 0.6, color=buff, mat=PAINT)
    b.beam(at(1.0, 34, 8.2), at(0.0, 40.5, 5.6), 0.36, 0.42, color=buff, mat=PAINT)
    if lod < 2:
        b.beam(at(0, 40.5, 5.6), at(0, 40.5, 3.2), 0.04, 0.04, color=DARK, mat=PAINT)
        for k, (e, n, red) in enumerate(((-3.2, 22.5, True), (-3.1, 24.4, False), (-1.4, 22.8, True), (-3.2, 30.5, False), (-1.7, 31.4, True), (2.6, 44, False), (0.9, 44.6, True))):
            nun(b, e, n, 2.45, red)
        for e, n in ((-2.6, 36.5), (-1.0, 36.7), (-2.4, 38.4), (3.0, 37.0), (3.0, 39.0)):
            solid(b, e, n, 1.25, 1.15, 1.15, 0.8, color=(170, 166, 156), mat=MATTE)
        rail(b, [(4.45, 13), (4.45, 23)], 1.25, part=0, color=(210, 200, 90))
        rail(b, [(-4.45, 20), (-4.45, 13)], 1.25, part=0, color=(210, 200, 90))
    b.marks = {"side": (2.6, 4.4, y + 1.0), "stern": (0, -8.4, y + 1.0), "search": [(1.4, 5.8, y + 2.6), (-1.4, 5.8, y + 2.6)], "wash": -11.4, "flag": staff(b, 0.0, -8.6, y, 2.9, 0.75)}
    return b


def dredge(name, lod):
    """A dustpan dredge like the ones that keep the channel open here: long white house, two stacks, the ladder frame at the bow."""
    b = Vessel(name, lod)
    simple_hull(b, 107.0, 20.0, 2.4, 0.06, low=-1.6, tip=0.9, part=0, color=(196, 198, 196))
    y = 2.4
    for k, (back, front, half, over) in enumerate(((-44, 26, 8.2, 9.8), (-30, 24, 6.8, 8.6), (8, 22, 5.0, 6.6))):
        ring = ring_of(half, back, front, 0.8)
        for a, c in edges(ring):
            plating(b, a, c, y, y + 2.7, part=0)
            _, _, size = frame_on(a, c)
            n = int(size / 3.0)
            for i in range(n):
                (door if i % 4 == 2 else window)(b, a, c, size * (i + 0.5) / n, *((y,) if i % 4 == 2 else (y + 1.1, 0.8, 0.7, 0.05)))
        slab(b, ring_of(over, back - 1.2, front + 1.6, 0.8), y + 2.8, top=0, edge=0, soffit=0, edge_color=(206, 164, 92))
        y += 2.8
        rail(b, [(over - 0.1, front + 1.4), (over - 0.1, back - 1.1), (-over + 0.1, back - 1.1), (-over + 0.1, front + 1.4)], y, part=0, gap=2.4)
        for s in (-1, 1):
            for n in np.arange(back + 4, front, 9.5):
                lamp(b, s * (over - 0.4), n, y - 0.35, 1.0 if k == 0 else 0.4, 0 if k == 0 else 1, 0.12)
    ring = ring_of(3.4, 13, 19.5, 0.8)
    for a, c in edges(ring):
        plating(b, a, c, y, y + 0.95, part=0)
        quad(b, [(*a, y + 0.95), (*c, y + 0.95), (*c, y + 2.2), (*a, y + 2.2)], color=(38, 48, 54), mat=GLASS, light=0.0009, prog=8)
    slab(b, ring_of(4.2, 12.4, 20.5, 0.9), y + 2.45, top=0, edge=0, soffit=0, edge_color=WHITE)
    for s in (-1, 1):
        post(b, s * 3.2, -10, y - 2.8, y + 4.2, 0.95, sides=12, color=(206, 164, 92))
        post(b, s * 3.2, -10, y + 4.2, y + 5.2, 0.97, sides=12, color=(24, 24, 26))
        for n in (34, 50):
            b.beam(at(s * 7.5, n, 2.4), at(s * 4.0, 44, 15.5), 0.5, 0.5, color=(206, 164, 92), mat=PAINT)
    b.beam(at(-4.4, 44, 15.5), at(4.4, 44, 15.5), 0.8, 0.8, color=(206, 164, 92), mat=PAINT)
    for s in (-2.6, 2.6):
        b.beam(at(s, 28, 3.4), at(s, 58, 0.6), 0.6, 1.0, color=(120, 96, 80), mat=PAINT)
        b.beam(at(s, 44, 15.4), at(s, 56, 1.2), 0.06, 0.06, color=DARK, mat=PAINT)
    solid(b, 0, 58.5, -1.0, 9.6, 1.6, 2.0, skip=(), color=(120, 96, 80))
    boxes(b, [(-7, -43), (7, -43), (7, -31), (-7, -31)], 5.2, 4, 7)
    b.marks = {"side": (4.0, 17, y + 1.2), "stern": (0, -52, 5), "search": [(2, 20.4, y + 2.8)], "wash": -53.0}
    return b


def pontoon(name, lod):
    """One float of the dredge's discharge line with its length of pipe, 15 m."""
    b = Vessel(name, lod)
    for s in (-1, 1):
        b.tube([at(s * 1.5, -3.2, 0.05), at(s * 1.5, 3.2, 0.05)], 0.55, sides=8, color=(60, 56, 52), mat=PAINT)
    b.tube([at(0, -7.5, 0.95), at(0, 7.5, 0.95)], 0.42, sides=10 if lod == 0 else 6, color=(140, 92, 66), mat=PAINT)
    for n in (-7.4, 7.4):
        b.tube([at(0, n - 0.12, 0.95), at(0, n + 0.12, 0.95)], 0.56, sides=10, color=(90, 60, 46), mat=PAINT)
    if lod == 0:
        for n in (-2.4, 2.4):
            b.beam(at(-1.7, n, 0.62), at(1.7, n, 0.62), 0.2, 0.2, color=(90, 60, 46), mat=PAINT)
        rail(b, [(-0.7, -6), (-0.7, 6)], 1.2, h=0.9, part=0, color=(200, 180, 60), gap=3.0)
    return b


def person(b, e, n, y, coat, seated=True, yaw=0.0, cap=(40, 60, 44)):
    """A figure for the small boats: enough to read as someone sitting there."""
    c, s = np.cos(yaw), np.sin(yaw)
    put = lambda x, z, h: at(e + x * c + z * s, n - x * s + z * c, y + h)  # noqa: E731
    hip = 0.0 if seated else 0.42
    b.lathe([(0.15, 0), (0.19, 0.12), (0.21, 0.36), (0.17, 0.5), (0.07, 0.57), (0, 0.58)], center=put(0, 0, hip), sides=10, color=coat, mat=MATTE)
    b.lathe([(0, 0), (0.08, 0.03), (0.105, 0.12), (0.09, 0.21), (0, 0.25)], center=put(0, 0.02, hip + 0.57), sides=10, color=(150, 108, 84), mat=MATTE)
    b.lathe([(0.12, 0), (0.115, 0.08), (0.05, 0.13), (0, 0.135)], center=put(0, 0.02, hip + 0.72), sides=10, color=cap, mat=MATTE)
    for x in (-0.11, 0.11):
        if seated:
            b.tube([put(x, 0.0, hip + 0.06), put(x, 0.42, hip + 0.08), put(x, 0.5, hip - 0.36)], 0.075, sides=6, color=(52, 60, 78), mat=MATTE)
        else:
            b.tube([put(x, 0.0, hip + 0.06), put(x, 0.0, 0.0)], 0.08, sides=6, color=(52, 60, 78), mat=MATTE)
        b.tube([put(x * 2.0, 0.0, hip + 0.44), put(x * 2.3, 0.14, hip + 0.22), put(x * 1.2, 0.36, hip + 0.26)], 0.05, sides=6, color=coat, mat=MATTE)


def jon(name, lod):
    """Two people after catfish in an aluminium boat."""
    b = Vessel(name, lod)
    skiff(b, 0, 0, -0.12, 5.2, 1.7, color=(96, 104, 84), inside=(126, 128, 120))
    person(b, 0.1, -1.55, 0.36, (70, 84, 64), cap=(170, 60, 40))
    person(b, -0.05, 0.75, 0.36, (150, 122, 70), yaw=0.5)
    if lod == 0:
        for (e0, n0), (e1, n1) in (((0.3, -1.2), (2.3, -0.2)), ((0.35, 1.0), (2.4, 2.4)), ((-0.5, -0.6), (-2.3, 0.3))):
            b.tube([at(e0, n0, 0.6), at((e0 + e1) / 2, (n0 + n1) / 2, 1.35), at(e1, n1, 1.75)], [0.02, 0.012, 0.005], sides=4, caps=False, color=(40, 42, 44), mat=PAINT)
        solid(b, 0.35, -0.3, 0.02, 0.5, 0.34, 0.34, color=(230, 232, 230))
    b.marks = {}
    return b


def cruiser(name, lod, length=9.5, width=3.1):
    """Cabin cruiser of the marinas."""
    b = Vessel(name, lod)
    simple_hull(b, length, width, 1.0, 0.46, low=-0.5, tip=0.1, part=HOUSE)
    L, H = length / 2, width / 2
    low = ring_of(H * 0.72, -L * 0.3, L * 0.42, 0.7)
    high = ring_of(H * 0.62, -L * 0.24, L * 0.16, 0.45)
    for (a, c), (p, q) in zip(edges(low), edges(high), strict=True):
        quad(b, [(*a, 1.0), (*c, 1.0), (*q, 1.95), (*p, 1.95)], color=(44, 54, 62), mat=GLASS)
        if lod == 0:
            b.beam(at(*a, 1.0), at(*p, 1.95), 0.09, 0.07, up=(1, 0, 0), color=WHITE, mat=PAINT, part=HOUSE)
    slab(b, ring_of(H * 0.7, -L * 0.42, L * 0.2, 0.4), 2.08, lip=0.12, top=HOUSE, edge=HOUSE, soffit=HOUSE, edge_color=WHITE)
    b.beam(at(H, -L, 0.82), at(H, L * 0.1, 0.82), 0.04, 0.14, color=(30, 50, 100), mat=PAINT, part=STRIPE)
    b.beam(at(-H, -L, 0.82), at(-H, L * 0.1, 0.82), 0.04, 0.14, color=(30, 50, 100), mat=PAINT, part=STRIPE)
    if lod == 0:
        rail(b, [(H * 0.86, L * 0.2), (H * 0.52, L * 0.72), (0.1, L * 0.98), (-H * 0.52, L * 0.72), (-H * 0.86, L * 0.2)], 1.12, h=0.6, part=0, color=(200, 202, 204), gap=1.0)
        solid(b, 0, -L * 0.72, 1.0, width * 0.6, 0.7, 0.45, color=(214, 208, 196))
        solid(b, 0, -L - 0.1, 0.1, 0.5, 0.5, 1.2, color=(30, 31, 33))
    b.marks = {"side": (H * 0.7, 0.4, 2.2), "stern": (0, -L * 0.4, 2.4), "search": [], "wash": -L}
    return b


def party(name, lod):
    """Pontoon boat with its canopy."""
    b = Vessel(name, lod)
    for s in (-1, 1):
        b.tube([at(s * 0.95, -3.2, 0.05), at(s * 0.95, 2.9, 0.05), at(s * 0.95, 3.5, 0.3)], [0.33, 0.33, 0.06], sides=8, color=(180, 184, 186), mat=METAL)
    solid(b, 0, 0, 0.42, 2.5, 6.6, 0.12, skip=(), color=(120, 110, 96))
    for s in (-1, 1):
        plating(b, (s * 1.24, -3.2 * s), (s * 1.24, 2.9 * s), 0.54, 1.28, part=STRIPE, color=(40, 60, 110), high=1)
        plating(b, (s * 1.22, 2.9 * s), (s * 1.22, -3.2 * s), 0.54, 1.28, part=HOUSE, color=WHITE, high=1)
    if lod < 2:
        for s in (-1, 1):
            for n in (-2.6, 0.2):
                b.beam(at(s * 1.2, n, 1.2), at(s * 1.2, n, 2.5), 0.04, 0.04, up=(1, 0, 0), color=(200, 202, 204), mat=METAL)
        solid(b, 0, -1.2, 2.5, 2.6, 3.2, 0.08, skip=(), color=(30, 52, 96), part=TRIM, mat=MATTE)
        for s in (-1, 1):
            solid(b, s * 0.85, -1.4, 0.54, 0.6, 2.4, 0.45, color=(206, 198, 180))
        solid(b, 0, -3.5, 0.3, 0.4, 0.5, 0.9, color=(26, 27, 29))
    b.marks = {}
    return b


def houseboat(name, lod):
    """The long low houseboats of the covered docks."""
    b = Vessel(name, lod)
    simple_hull(b, 15.0, 4.4, 0.75, 0.14, low=-0.5, tip=0.6, part=HOUSE)
    ring = ring_of(1.85, -5.6, 3.6, 0.5)
    for a, c in edges(ring):
        plating(b, a, c, 0.75, 2.95)
        _, _, size = frame_on(a, c)
        n = max(1, int(size / 1.6))
        for i in range(n):
            window(b, a, c, size * (i + 0.5) / n, 1.4, size / n * 0.7, 0.85, 0.04)
    slab(b, ring_of(2.15, -6.6, 5.4, 0.6), 3.1, lip=0.16, top=HOUSE)
    rail(b, [(2.05, 5.2), (2.05, -6.5), (-2.05, -6.5), (-2.05, 5.2)], 3.1, h=0.9, part=0, color=(200, 202, 204))
    b.marks = {}
    return b


def covered(length, width, sheet, second=None):
    """Floating dock under a long metal roof with two rows of slips; the boats inside are part of it."""
    def make(name, lod):
        b = Vessel(name, lod)
        L, H = length / 2, width / 2
        eave, ridge = 4.3, 5.6
        for s in (-1, 1):  # two gables side by side
            mid = s * H / 2
            for x0, x1, y0, y1 in ((mid - H / 2 - 0.4 * (s < 0), mid, eave, ridge), (mid, mid + H / 2 + 0.4 * (s > 0), ridge, eave)):
                parts = ((-L - 0.6, L - length * 0.24, sheet), (L - length * 0.24, L + 0.6, second)) if second else ((-L - 0.6, L + 0.6, sheet),)
                for n0, n1, color in parts:
                    p = [(x0, n0, y0), (x1, n0, y1), (x1, n1, y1), (x0, n1, y0)]
                    quad(b, p, color=color, mat=RIBS)
                    quad(b, [(q[0], q[1], q[2] - 0.12) for q in p][::-1], color=(176, 178, 176), mat=PAINT, ao=0.35)
            for n, f in ((-L - 0.6, 1), (L + 0.6, -1)):
                p = [at(mid - H / 2, n, eave - 0.3), at(mid + H / 2, n, eave - 0.3), at(mid + H / 2, n, eave), at(mid, n, ridge), at(mid - H / 2, n, eave)]
                b.flat(p if f > 0 else p[::-1], [(0, 1, 2, 3, 4)], color=sheet, mat=PAINT, ao=0.8)
        for s in (-1, 1):
            x = s * (H + 0.38)
            p = [(x, -s * (L + 0.6), eave - 0.34), (x, s * (L + 0.6), eave - 0.34), (x, s * (L + 0.6), eave + 0.02), (x, -s * (L + 0.6), eave + 0.02)]
            quad(b, p, color=sheet, mat=PAINT)
        deck = {"color": (158, 150, 136), "mat": WOOD}
        solid(b, 0, 0, 0.12, 2.4, length, 0.42, skip=(), **deck)
        rng = np.random.default_rng(int(length * 7 + width))
        step = 5.4
        for k, n in enumerate(np.arange(-L + 1.0, L, step)):
            for s in (-1, 1):
                solid(b, s * (H / 2 + 0.6), n, 0.16, H - 1.2, 0.9, 0.34, skip=(), **deck)
                if lod < 2:
                    for x in (1.1, H - 0.2):
                        b.beam(at(s * x, n, 0.4), at(s * x, n, eave - 0.1), 0.16, 0.16, up=(1, 0, 0), color=(172, 174, 172), mat=PAINT, ao=0.7)
                if lod < 2 and n + step < L and rng.random() < 0.72:
                    w, l = rng.uniform(2.3, 3.3), rng.uniform(6.5, 9.6)
                    hull = [(236, 236, 232), (228, 226, 214), (44, 62, 96), (120, 30, 34)][int(rng.choice(4, p=(0.62, 0.2, 0.1, 0.08)))]
                    x = s * (H - l / 2 - 0.4)
                    solid(b, x, n + step / 2, 0.0, l, w, 1.05, color=hull, ao=0.55)
                    solid(b, x - s * 0.6, n + step / 2, 1.05, l * 0.42, w * 0.7, 0.9, color=(60, 70, 78), mat=GLASS, ao=0.5)
                    solid(b, x - s * 0.6, n + step / 2, 1.95, l * 0.46, w * 0.74, 0.08, color=(228, 228, 224), ao=0.5)
            if k % 3 == 1:
                lamp(b, 0.0, n, eave - 0.2, 0.35, 1, 0.1, 0.3)
        b.marks = {}
        return b
    return make


def fingers(name, lod):
    """Open part of the Mud Island marina: a walkway with finger piers, small boats, the harbour office and a fuel pump."""
    b = Vessel(name, lod)
    deck = {"color": (158, 148, 132), "mat": WOOD, "skip": ()}
    solid(b, -16, 22, 0.1, 2.2, 66, 0.4, **deck)
    solid(b, 16, 2, 0.1, 2.2, 58, 0.4, **deck)
    solid(b, 0, -4, 0.1, 34, 2.4, 0.4, **deck)
    solid(b, -34, -22, 0.1, 40, 2.0, 0.4, yaw=-0.5, **deck)
    rng = np.random.default_rng(12)
    for x, n0, n1 in ((-16, 8, 52), (16, -24, 28)):
        for n in np.arange(n0, n1, 6.4):
            for s in (-1, 1):
                solid(b, x + s * 5.6, n, 0.12, 9.0, 0.9, 0.34, **deck)
                if lod < 2:
                    post(b, x + s * 9.9, n, 0.0, 2.4, 0.13, sides=6, color=(96, 84, 70))
                if rng.random() < 0.62:
                    craft = [cruiser, party, cruiser][int(rng.integers(3))]("boat", max(1, lod))
                    b.join(craft, x + s * 6.2, n + 3.1, 0.0, yaw=s * np.pi / 2 + np.pi)
    solid(b, 4, 0, 0.5, 7.5, 5.0, 2.8, color=(206, 206, 198))
    solid(b, 4, 0, 3.3, 8.6, 6.2, 0.22, skip=(), color=(150, 156, 160))
    solid(b, 15, -8, 3.4, 10, 7, 0.25, skip=(), color=(232, 230, 226))
    for x, n in ((10.6, -11), (19.4, -11), (10.6, -5), (19.4, -5)):
        post(b, x, n, 0.4, 3.4, 0.12, sides=6, color=(200, 200, 196))
    lamp(b, 4, -2.7, 3.0, 0.5, 1, 0.1, 0.3)
    lamp(b, 15, -8, 3.2, 0.6, 1, 0.1, 0.3)
    b.marks = {}
    return b


def landing(name, lod):
    """The excursion boats' landing at the cobblestones: a barge with a red roof and the gangway to the bank."""
    b = Vessel(name, lod)
    solid(b, 0, 0, -0.6, 8.2, 41, 1.7, skip=("-y",), color=(90, 60, 50), mat=PLATE)
    quad(b, [(-4.1, -20.5, 1.11), (4.1, -20.5, 1.11), (4.1, 20.5, 1.11), (-4.1, 20.5, 1.11)], color=(150, 146, 138), mat=WALKED)
    ring = ring_of(2.6, -15, 15)
    for a, c in edges(ring):
        plating(b, a, c, 1.1, 3.8, part=0)
        _, _, size = frame_on(a, c)
        n = int(size / 2.6)
        for i in range(n):
            (door if i % 5 == 2 else window)(b, a, c, size * (i + 0.5) / n, *((1.1,) if i % 5 == 2 else (2.0, 1.2, 1.0, 0.06)))
    for s in (-1, 1):
        p = [(s * 4.3, -s * 18, 3.7), (s * 4.3, s * 18, 3.7), (0, s * 18, 5.2), (0, -s * 18, 5.2)]
        quad(b, p, color=(170, 44, 42), mat=RIBS)
        quad(b, [(q[0], q[1], q[2] - 0.1) for q in p][::-1], color=WHITE, mat=PAINT, ao=0.4)
        if lod < 2:
            for n in np.arange(-17, 18, 4.2):
                b.beam(at(s * 4.0, n, 1.1), at(s * 4.0, n, 3.7), 0.12, 0.12, up=(1, 0, 0), color=WHITE, mat=PAINT)
        rail(b, [(s * 4.0, -20), (s * 4.0, 20)], 1.1, part=0)
        for n in np.arange(-13, 14, 6.5):
            lamp(b, s * 3.4, n, 3.55, 0.45, 1, 0.12, 0.2)
        n = s * 18
        b.flat([at(-4.3 * -s, n, 3.7), at(4.3 * -s, n, 3.7), at(0, n, 5.2)], [(0, 1, 2)], color=WHITE, mat=PAINT)
    # Gangway up the stones, hinged on the barge.
    for s in (-0.9, 0.9):
        b.beam(at(4.0, 20 + s, 1.5), at(33, 23 + s, 2.6), 0.12, 0.5, color=(200, 202, 200), mat=PAINT)
    b.beam(at(4.0, 20, 1.3), at(33, 23, 2.4), 1.7, 0.08, color=(140, 134, 124), mat=PAINT)
    b.marks = {}
    return b


def supply(name, lod):
    """The Economy Boat Store: barges end to end with a green-roofed warehouse, fuel tanks and tyres along the outside."""
    b = Vessel(name, lod)
    for k, (n, color) in enumerate(((-34, (112, 74, 58)), (22, (92, 66, 54)))):
        solid(b, 0, n, -0.7, 11, 54, 2.0, color=color, mat=PLATE)
        quad(b, [(-5.5, n - 27, 1.32), (5.5, n - 27, 1.32), (5.5, n + 27, 1.32), (-5.5, n + 27, 1.32)], color=(136, 122, 108), mat=WALKED)
        for m in np.arange(-24, 25, 6.0):
            tire(b, -5.55, n + m, 0.7, 0.55, (-1, 0))
    ring = ring_of(4.2, 2, 44)
    for a, c in edges(ring):
        plating(b, a, c, 1.3, 5.2, part=0, color=(214, 212, 202))
        _, _, size = frame_on(a, c)
        n = int(size / 5)
        for i in range(n):
            (window if i % 2 else door)(b, a, c, size * (i + 0.5) / n, *((2.4, 1.2, 0.9, 0.06) if i % 2 else (1.3,)))
    for s in (-1, 1):
        p = [(s * 4.8, 23 - s * 21.6, 5.1), (s * 4.8, 23 + s * 21.6, 5.1), (0, 23 + s * 21.6, 6.5), (0, 23 - s * 21.6, 6.5)]
        quad(b, p, color=(58, 126, 104), mat=RIBS)
        b.flat([at(s * 4.8, 23 + 21.6 * s, 5.1), at(-s * 4.8, 23 + 21.6 * s, 5.1), at(0, 23 + 21.6 * s, 6.5)], [(0, 1, 2)], color=(214, 212, 202), mat=PAINT)
    for n in (-52, -45, -38):
        b.tube([at(-3.6, n, 2.7), at(3.6, n, 2.7)], 1.3, sides=14 if lod == 0 else 8, color=(222, 222, 216), mat=PAINT)
    solid(b, 1, -22, 1.3, 5, 11, 2.6, color=(172, 54, 48))
    for n in (-54, -28, -6, 8, 26, 42):
        lamp(b, -5.0, n, 4.6, 1.1, 0, 0.1, 0.3)
    b.marks = {}
    return b


def searchlight(name, lod):
    """Carbon-arc sized drum in its yoke; origin at the pivot, glass toward the bow."""
    b = Vessel(name, lod)
    sides = 14 if lod == 0 else 7
    b.tube([at(0, -0.26, 0), at(0, 0.24, 0)], [0.24, 0.29], sides=sides, color=(206, 208, 206), mat=PAINT, part=HOUSE)
    ring = [(np.cos(k) * 0.26, 0.245, np.sin(k) * 0.26) for k in np.linspace(0, 2 * np.pi, sides, endpoint=False)]
    pts = [at(e, n, y) for e, n, y in ring]
    b.flat(pts[::-1], [tuple(range(sides))], color=(246, 248, 255), mat=LAMP, light=60.0, prog=6)
    for s in (-1, 1):
        b.beam(at(s * 0.32, 0, 0.02), at(s * 0.3, 0, -0.42), 0.05, 0.07, up=(1, 0, 0), color=GREY, mat=PAINT)
    b.beam(at(-0.32, 0, -0.42), at(0.32, 0, -0.42), 0.08, 0.05, color=GREY, mat=PAINT)
    post(b, 0, 0, -0.62, -0.4, 0.07, sides=6, color=GREY)
    return b


def drift(name, lod):
    """What high water floats off the bars: a cottonwood log, a lesser one, and the raft of limbs and cane that gathers along a bank."""
    b = Vessel(name, lod)
    rng = np.random.default_rng({"drift": 29, "driftlet": 31, "driftmat": 37}[name])
    bare, old = (146, 132, 113), (104, 90, 74)

    def limb(start, heading, long, thick, steps, lift, sides, color, wander=0.13, end=0.4):
        """Wood that changes its mind at every step. Returns its points as (east, ahead, up)."""
        spots = [np.array(start, float)]
        for _ in range(steps):
            heading += rng.normal(0, wander)
            rise = lift * long / steps + rng.normal(0, 0.12 * thick)
            spots.append(spots[-1] + [np.sin(heading) * long / steps, np.cos(heading) * long / steps, rise])
        b.tube([at(*p) for p in spots], np.linspace(thick, thick * end, steps + 1), sides=sides, color=color, mat=DRIFTWOOD)
        return spots

    if name == "driftmat":
        # Sticks and cane mostly, a few limbs that kept some of their twigs, lying over each other every way but along one line.
        tints = [bare, old, (124, 106, 84), (92, 76, 58), (70, 59, 47), (132, 120, 104)]
        for k in range(52 if lod == 0 else 12):
            limby = k % 7 == 0
            long = rng.uniform(2.4, 5.2) if limby else rng.uniform(0.5, 1.0) * rng.uniform(1.0, 2.7)
            e, n, h = rng.normal(0, 1.5), rng.normal(0, 3.4), rng.normal(0, 0.85)
            thick = 0.013 * long + rng.uniform(0.008, 0.04)
            start = (e - np.sin(h) * long / 2, n - np.cos(h) * long / 2, 0.12 * rng.uniform(0, 1) ** 2 - thick * 0.4)
            color = tints[int(rng.integers(len(tints)))]
            spots = limb(start, h, long, thick, (5 if limby else 2) if lod == 0 else 1, 0, 4 if lod == 0 else 3, color, 0.34, 0.45)
            if limby and lod == 0:
                for i, side in ((2, 0.8), (3, -0.7), (4, 0.6)):
                    limb(spots[i], h + side * rng.uniform(0.6, 1.4), long * rng.uniform(0.15, 0.4), thick * 0.5, 2, rng.uniform(0, 0.35), 3, color, 0.4, 0.4)
        b.marks = {}
        return b
    long, thick = (12.5, 0.40) if name == "drift" else (7.5, 0.24)
    trunk = limb((0, -long / 2, -0.24), 0, long, thick, 9 if lod == 0 else 4, 0.016, 10 if lod == 0 else 5, bare, 0.06, 0.45)
    if lod == 0:
        # What is left of the limbs: short, snapped off, most of them in the upper half.
        for k in range(6 if name == "drift" else 4):
            i = int(rng.integers(4, 9))
            side = rng.choice([-1, 1]) * rng.uniform(0.35, 1.1)
            limb(trunk[i], side, rng.uniform(0.5, 1.9), rng.uniform(0.05, 0.10), 3, rng.uniform(0.05, 0.75), 5, bare if k % 2 else old, 0.3, 0.7)
    if name == "drift":
        # The root ball stands out of the water: thin roots, bent every way.
        for k in range(15 if lod == 0 else 5):
            turn = rng.uniform(0, 2 * np.pi)
            spread = rng.uniform(0.6, 1.25)
            mid = trunk[0] + [np.cos(turn) * spread * 0.55, -rng.uniform(0.05, 0.35), np.sin(turn) * spread * 0.5]
            tip = mid + [np.cos(turn + rng.normal(0, 0.5)) * spread * 0.6, rng.uniform(-0.3, 0.45), np.sin(turn + rng.normal(0, 0.5)) * spread * 0.5]
            pts = [trunk[0], mid, tip] if lod == 0 else [trunk[0], tip]
            b.tube([at(*p) for p in pts], [0.15, 0.07, 0.03][: len(pts)] if lod == 0 else [0.14, 0.05], sides=5 if lod == 0 else 3, color=old, mat=DRIFTWOOD)
    b.marks = {}
    return b
