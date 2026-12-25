"""Towboats, from the 61 m line boat with three stacks to the 20 m harbour boat.

Proportions: photographs of the City of Vicksburg and other boats on this river (see docs/SOURCES), deck heights measured
in them; hull sizes from the published ones (200 x 50, 160 x 50, 140 x 42, 105 x 34 and 66 x 26 feet). No single boat is
copied: the liveries are colours a boat may wear, chosen when she is drawn.
"""

import numpy as np

from mesh_format import CORRUGATED, GLASS, METAL, PAINT, RUBBER

from parts import (CAP, DECK, DOOR, GLASSY, GREY, HOUSE, HULL, INSTRUMENTS, PLATE, RAIL, SOOT, STACK, STRIPE, TRIM, WALKED, WHITE, Vessel, at, bitts, board, boxes, bulwark, dome,
                   door, edges, frame_on, kevel, ladder, lamp, lifering, on_wall, plating, post, quad, rail, ring_of, slab, solid, staff, stair, tire, vent, winch, window)

BLACK = (24, 25, 27)
FRAME = (162, 166, 168)  # window frames of bare aluminium

# back, front: ends of a house measured from amidships; half: half its width; stacks: (starboard, forward, width, length, height)
SPECS = {
    "line_a": {"length": 61.0, "width": 15.2, "deck": 0.95, "bow": 1.7, "pitch": 2.5, "levels": [(-24.0, 19.0, 6.35, 7.35), (-9.0, 18.0, 5.4, 6.6), (3.0, 17.0, 4.6, 5.7)],
               "wheel": (8.2, 15.6, 3.25), "stacks": [(-3.2, -15.5, 1.9, 3.6, 5.6), (0.0, -17.0, 1.9, 3.6, 5.6), (3.2, -15.5, 1.9, 3.6, 5.6)], "knees": (3.6, 5.6), "winches": 3, "solid": 1, "crane": -21.0},
    "line_b": {"length": 48.8, "width": 15.2, "deck": 0.95, "bow": 1.65, "pitch": 2.4, "levels": [(-19.0, 13.6, 6.3, 7.35), (-5.5, 13.0, 5.2, 6.5), (0.5, 12.3, 4.4, 5.5)],
               "wheel": (4.6, 11.4, 3.1), "stacks": [(-3.4, -10.6, 2.2, 3.4, 5.2), (3.4, -10.6, 2.2, 3.4, 5.2)], "knees": (3.7, 5.4), "winches": 3, "solid": 2, "crane": -16.0},
    "line_c": {"length": 42.7, "width": 12.8, "deck": 0.85, "bow": 1.5, "pitch": 2.3, "levels": [(-17.4, 12.2, 5.1, 6.1), (-1.5, 11.6, 4.1, 5.3), (3.6, 11.0, 3.5, 4.6)],
               "wheel": (5.2, 10.4, 2.7), "stacks": [(-2.6, -8.0, 1.8, 3.0, 4.2), (2.6, -8.0, 1.8, 3.0, 4.2)], "knees": (3.1, 5.0), "winches": 2, "solid": 1, "crane": -13.5},
    "push_d": {"length": 32.0, "width": 10.4, "deck": 0.8, "bow": 1.4, "pitch": 2.3, "levels": [(-12.0, 9.6, 3.95, 4.95), (0.2, 9.0, 3.2, 4.3)],
               "wheel": (3.2, 8.2, 2.4), "stacks": [(-2.0, -5.4, 1.5, 2.2, 3.6), (2.0, -5.4, 1.5, 2.2, 3.6)], "knees": (2.5, 4.6), "winches": 2, "solid": 1, "crane": None},
    "tug_e": {"length": 20.0, "width": 8.0, "deck": 0.75, "bow": 1.3, "pitch": 2.25, "levels": [(-6.4, 5.2, 2.75, 3.6)],
              "wheel": (0.4, 4.9, 2.15), "stacks": [(-1.6, -3.6, 1.0, 1.4, 2.9), (1.6, -3.6, 1.0, 1.4, 2.9)], "knees": (1.9, 4.2), "winches": 1, "solid": 0, "crane": None},
}


def sheer(s, n):
    """Height of the main deck: level amidships, rising toward the bow."""
    k = np.clip((n - (s["length"] / 2 - 9.5)) / 7.0, 0, 1)
    return s["deck"] + (s["bow"] - s["deck"]) * k * k * (3 - 2 * k)


def hull(b, s):
    L, H = s["length"] / 2, s["width"] / 2
    st = [(-L, H - 1.5), (-L + 0.35, H - 0.75), (-L + 1.2, H - 0.12), (-L + 2.2, H), (0.0, H), (L - 9.5, H), (L - 7.0, H), (L - 4.5, H), (L - 2.4, H), (L - 1.0, H - 0.35), (L, H - 1.3)]
    if b.lod == 2:
        st = [st[0], st[3], st[5], st[8], st[10]]
    low = -1.1
    for (n0, h0), (n1, h1) in zip(st, st[1:]):
        y0, y1 = sheer(s, n0), sheer(s, n1)
        for side in (1, -1):
            a, c = (side * h0, n0), (side * h1, n1)
            if side < 0:
                a, c, ya, yc = c, a, y1, y0
            else:
                ya, yc = y0, y1
            v = [(*a, low), (*c, low), (*c, yc), (*a, ya)]
            quad(b, v, color=BLACK, mat=PLATE, part=HULL)
            if b.lod < 2:
                for drop, w in ((0.1, 0.16), (0.62, 0.12)):
                    b.beam(at(a[0] + side * 0.05, a[1], ya - drop), at(c[0] + side * 0.05, c[1], yc - drop), w, w, color=(20, 20, 22), mat=PAINT, part=HULL)
        quad(b, [(-h0, n0, y0), (h0, n0, y0), (h1, n1, y1), (-h1, n1, y1)], color=GREY, mat=WALKED, part=DECK, ao=0.92)
    quad(b, [(-st[0][1], -L, low), (st[0][1], -L, low), (st[0][1], -L, sheer(s, -L)), (-st[0][1], -L, sheer(s, -L))], color=BLACK, mat=PLATE, part=HULL)
    h = st[-1][1]
    quad(b, [(h, L, low), (-h, L, low), (-h, L, s["bow"]), (h, L, s["bow"])], color=BLACK, mat=PLATE, part=HULL)


def knees(b, s):
    """The two steel uprights that push the barges, high enough to bear on an empty one."""
    L, (e, top) = s["length"] / 2, s["knees"]
    for side in (-1, 1):
        x = side * e
        w = 1.25
        front, back = L + 0.55, L - 0.25
        solid(b, x, (front + back) / 2, -0.7, w, front - back, top + 0.7, color=BLACK, mat=PLATE, part=0)
        if b.lod < 2:
            for k in range(7 if b.lod == 0 else 3):
                y = 0.15 + (top - 0.5) * k / (6 if b.lod == 0 else 2)
                solid(b, x, front + 0.07, y, w * 0.92, 0.14, 0.34 if b.lod == 0 else 0.7, color=(20, 20, 21), mat=RUBBER)
            # The web behind it, sloping down to the deck.
            for dx in (-0.45, 0.45):
                p = [(x + dx, back, s["bow"]), (x + dx, back, top - 0.2), (x + dx, back - 2.6, s["bow"])]
                b.flat([at(*q) for q in p], [(0, 1, 2), (2, 1, 0)], color=BLACK, mat=PLATE)
            quad(b, [(x - 0.45, back - 2.6, s["bow"]), (x + 0.45, back - 2.6, s["bow"]), (x + 0.45, back, top - 0.2), (x - 0.45, back, top - 0.2)], color=BLACK, mat=PLATE)
        if b.lod == 0:
            for k in range(1, 12):
                y = s["bow"] + (top - s["bow"]) * k / 12
                n = back - 2.6 * (1 - k / 12)
                b.beam(at(x - 0.4, n - 0.05, y + 0.05), at(x + 0.4, n - 0.05, y + 0.05), 0.09, 0.05, color=(190, 170, 60), mat=PAINT)
            rail(b, [(x - 0.6, front - 0.1), (x - 0.6, back - 0.1)], top, color=WHITE)
            rail(b, [(x + 0.6, back - 0.1), (x + 0.6, front - 0.1)], top, color=WHITE)


def openings(b, a, c, y, pattern, lit, w=0.74, h=0.6, sill=1.12, first=0.0, last=0.0):
    """Windows and doors along a wall, evenly spaced. W window, T tall window, D door, B blind door, L louvre, R life ring, space nothing."""
    _, _, size = frame_on(a, c)
    size -= first + last
    for k, kind in enumerate(pattern):
        s = first + size * (k + 0.5) / len(pattern)
        if kind == "W":
            window(b, a, c, s, y + sill, w, h, lit, frame=FRAME)
        elif kind == "T":
            window(b, a, c, s, y + 0.85, w * 1.15, 1.0, lit, frame=FRAME)
        elif kind in "DB":
            door(b, a, c, s, y, pane=kind == "D")
        elif kind == "L" and b.lod < 2:
            q = [on_wall(a, c, s - 0.6, y + 0.9, 0.04), on_wall(a, c, s + 0.6, y + 0.9, 0.04), on_wall(a, c, s + 0.6, y + 1.9, 0.04), on_wall(a, c, s - 0.6, y + 1.9, 0.04)]
            b.flat(q, [(0, 1, 2, 3)], color=(150, 154, 156), mat=CORRUGATED, ao=0.7)
        elif kind == "R":
            lifering(b, a, c, s, y + 1.35)


def house(b, ring, y, h, sides, front, back, lit=0.05):
    """Walls round a plan of ring_of(..., cut): starboard, bow corner, front, corner, port, back."""
    walls = edges(ring)
    for a, c in walls:
        plating(b, a, c, y, y + h)
    for a, c in walls:
        d, _, size = frame_on(a, c)
        if size < 1.6:
            continue
        if abs(d[1]) > 0.9:
            openings(b, a, c, y, sides if d[1] > 0 else sides[::-1], lit)
        elif d[0] < 0:
            openings(b, a, c, y, front, lit)
        else:
            openings(b, a, c, y, back, lit)
        if b.lod == 0:
            # A pipe along the foot and the hand rail every wall has.
            b.beam(on_wall(a, c, 0.2, y + 0.12, 0.05), on_wall(a, c, size - 0.2, y + 0.12, 0.05), 0.07, 0.07, color=GREY, mat=PAINT, part=HULL)


def stack(b, e, n, y, w, l, h, rake=0.7):
    """Funnel casing: narrower at the top and leaning aft, a band of the second colour, black round the pipes."""
    def ring(k):
        hw, hl, shift = w / 2 * (1 - 0.16 * k), l / 2 * (1 - 0.2 * k), -rake * k
        return [(e + hw, n + shift - hl), (e + hw, n + shift + hl), (e - hw, n + shift + hl), (e - hw, n + shift - hl)]

    cuts = [(0.0, 0.62, STACK), (0.62, 0.7, STRIPE), (0.7, 1.0, CAP)]
    for k0, k1, part in cuts:
        r0, r1 = ring(k0), ring(k1)
        for i in range(4):
            j = (i + 1) % 4
            quad(b, [(*r0[i], y + h * k0), (*r0[j], y + h * k0), (*r1[j], y + h * k1), (*r1[i], y + h * k1)], color=WHITE, mat=PAINT, part=part, ao=0.92)
    top = ring(1.0)
    quad(b, [(*p, y + h) for p in top], color=BLACK, mat=SOOT)
    if b.lod == 2:
        return
    for k in (-0.24, 0.24):
        p = (e, n - rake + k * l)
        b.tube([at(*p, y + h - 0.1), at(*p, y + h + 0.55), at(p[0], p[1] - 0.22, y + h + 0.85)], 0.17, sides=10 if b.lod == 0 else 5, color=(22, 21, 20), mat=SOOT)
    if b.lod == 0:
        r0, r1 = ring(0.12), ring(0.52)
        for i, j in ((0, 1), (2, 3)):
            a, c, q, p = np.array(r0[i]), np.array(r0[j]), np.array(r1[j]), np.array(r1[i])
            o = 0.03 if i == 0 else -0.03
            mix = lambda u, v, t: u + (v - u) * t  # noqa: E731
            quad(b, [(*(mix(a, c, 0.2) + (o, 0)), y + h * 0.12), (*(mix(a, c, 0.8) + (o, 0)), y + h * 0.12), (*(mix(p, q, 0.8) + (o, 0)), y + h * 0.52), (*(mix(p, q, 0.2) + (o, 0)), y + h * 0.52)], color=(120, 122, 124), mat=CORRUGATED, ao=0.7)


def wheelhouse(b, s, y):
    """The pilothouse: windows all round, leaning outwards so that lamps inside do not mirror, under a roof with deep eaves."""
    back, front, half = s["wheel"]
    base, tall, lean = 0.92, 1.32, 0.2
    cut = 0.9
    low, high = ring_of(half, back, front, cut), ring_of(half + lean, back - lean, front + lean, cut + 0.05)
    for (a, c), (p, q) in zip(edges(low), edges(high), strict=True):
        plating(b, a, c, y, y + base, high=0.9)
        size = np.hypot(c[0] - a[0], c[1] - a[1])
        n = max(1, round(size / 1.25))
        a, c, p, q = (np.array(v) for v in (a, c, p, q))
        aft = a[1] < back + 0.1 and c[1] < back + 0.1
        for k in range(n):
            u0, u1 = k / n, (k + 1) / n
            gap = 0.045 / (size / n)
            lo = [a + (c - a) * (u0 + gap * (1 / n)), a + (c - a) * (u1 - gap * (1 / n))]
            hi = [p + (q - p) * (u0 + gap * (1 / n)), p + (q - p) * (u1 - gap * (1 / n))]
            if aft and k == n // 2:
                quad(b, [(*lo[0], y + base), (*lo[1], y + base), (*hi[1], y + base + tall), (*hi[0], y + base + tall)], color=GREY, mat=PAINT, part=DOOR)
                continue
            # prog 8 is the shader's word for the dim glow of instruments.
            quad(b, [(*lo[0], y + base), (*lo[1], y + base), (*hi[1], y + base + tall), (*hi[0], y + base + tall)], color=GLASSY, mat=GLASS, light=INSTRUMENTS, prog=8, ao=0.95)
            if b.lod < 2:
                b.beam(at(*(a + (c - a) * u0), y + base), at(*(p + (q - p) * u0), y + base + tall), 0.1, 0.09, up=(1, 0, 0), color=WHITE, mat=PAINT, part=HOUSE)
        if b.lod < 2:
            plating(b, p, q, y + base + tall, y + base + tall + 0.14, high=0.6)
    top = y + base + tall
    eaves = ring_of(half + 0.75, back - 0.55, front + 0.95, cut + 0.2)
    slab(b, eaves, top + 0.34, thick=0.22, lip=0.24, top=HOUSE, shade=0.5, color=WHITE)
    roof = top + 0.34
    if b.lod < 2:
        # No lamp up here: pilots keep the wheelhouse dark to see the river.
        n = (front + back) / 2
        mast(b, 0.0, n - 0.6, roof, 3.6)
        dome(b, half * 0.55, back + 0.9, roof, 0.42)
        dome(b, -half * 0.55, back + 0.8, roof, 0.3)
        solid(b, half * 0.2, back + 1.0, roof, 1.0, 0.9, 0.55, color=(200, 202, 200))
        for x, h in ((-half * 0.95, 3.2), (half * 0.95, 3.8), (half * 0.7, 2.6)):
            b.tube([at(x, back + 0.2, roof), at(x, back + 0.2, roof + h)], [0.03, 0.012], sides=3, caps=False, color=(236, 236, 232), mat=PAINT)
        for x in (-0.8, 0.8):  # horns
            if b.lod == 0:
                b.lathe([(0.05, 0), (0.06, 0.5), (0.16, 0.8)], center=at(x, front - 0.6, roof + 0.25), sides=10, color=(200, 170, 90), mat=METAL)
    return roof


def mast(b, e, n, y, h):
    """Tripod mast with two radar scanners and its lights."""
    for dx, dn in ((-0.55, -0.4), (0.55, -0.4), (0, 0.55)):
        b.beam(at(e + dx, n + dn, y), at(e + dx * 0.25, n + dn * 0.25, y + h * 0.78), 0.09, 0.09, color=WHITE, mat=PAINT)
    b.beam(at(e, n, y + h * 0.5), at(e, n, y + h), 0.09, 0.09, up=(1, 0, 0), color=WHITE, mat=PAINT)
    b.beam(at(e - 1.5, n, y + h * 0.8), at(e + 1.5, n, y + h * 0.8), 0.08, 0.08, color=WHITE, mat=PAINT)
    for k, (w, dn) in enumerate(((2.6, 0.9), (1.9, 0.75))):
        yy = y + h * (0.44 + 0.22 * k)
        b.beam(at(e, n, yy - 0.1), at(e, n + dn, yy - 0.1), 0.24, 0.08, color=WHITE, mat=PAINT)
        solid(b, e, n + dn, yy - 0.06, 0.42, 0.42, 0.26, color=(228, 230, 230))
        solid(b, e, n + dn, yy + 0.2, w, 0.14, 0.17, yaw=0.5 + k, skip=(), color=(236, 238, 238))


def boat_crane(b, e, n, y):
    """Small knuckle crane and the skiff it launches."""
    if b.lod == 2:
        return
    post(b, e, n, y, y + 1.9, 0.17, color=WHITE)
    b.beam(at(e, n, y + 1.85), at(e - 0.3, n - 3.4, y + 2.7), 0.18, 0.22, color=WHITE, mat=PAINT)
    skiff(b, e - 2.9, n - 0.7, y + 0.42, 4.6, 1.7)
    for k in (-1.2, 1.0):
        solid(b, e - 2.9, n - 0.7 + k, y, 1.5, 0.14, 0.42, color=GREY)


def skiff(b, e, n, y, length, width, color=(150, 156, 158), inside=(120, 124, 126), motor=True, yaw=0.0):
    """Aluminium john boat with an outboard."""
    st = [(-0.5, 0.86, 0.0, 0.46), (0.1, 1.0, 0.0, 0.46), (0.34, 0.84, 0.05, 0.5), (0.5, 0.62, 0.3, 0.56)]
    c, s = np.cos(yaw), np.sin(yaw)
    put = lambda x, z, h: at(e + x * c + z * s, n - x * s + z * c, y + h)  # noqa: E731
    w = width / 2
    for (k0, w0, l0, h0), (k1, w1, l1, h1) in zip(st, st[1:]):
        for side in (1, -1):
            f = [put(side * w * w0 * 0.78, k0 * length, l0), put(side * w * w1 * 0.78, k1 * length, l1), put(side * w * w1, k1 * length, h1), put(side * w * w0, k0 * length, h0)]
            b.flat(f, [(0, 1, 2, 3) if side > 0 else (3, 2, 1, 0)], color=color, mat=METAL if color[0] == 150 else PAINT)
            b.flat(f, [(3, 2, 1, 0) if side > 0 else (0, 1, 2, 3)], color=inside, mat=PAINT, ao=0.6)
        b.flat([put(-w * w0 * 0.78, k0 * length, l0 + 0.03), put(w * w0 * 0.78, k0 * length, l0 + 0.03), put(w * w1 * 0.78, k1 * length, l1 + 0.03), put(-w * w1 * 0.78, k1 * length, l1 + 0.03)], [(0, 1, 2, 3)], color=inside, mat=PAINT, ao=0.55)
        b.flat([put(-w * w0 * 0.78, k0 * length, l0), put(w * w0 * 0.78, k0 * length, l0), put(w * w1 * 0.78, k1 * length, l1), put(-w * w1 * 0.78, k1 * length, l1)], [(3, 2, 1, 0)], color=color, mat=PAINT, ao=0.6)
    k, w0, l0, h0 = st[0]
    b.flat([put(-w * w0 * 0.78, k * length, l0), put(w * w0 * 0.78, k * length, l0), put(w * w0, k * length, h0), put(-w * w0, k * length, h0)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=color, mat=PAINT)
    k, w0, l0, h0 = st[-1]
    b.flat([put(-w * w0 * 0.78, k * length, l0), put(w * w0 * 0.78, k * length, l0), put(w * w0, k * length, h0), put(-w * w0, k * length, h0)], [(3, 2, 1, 0), (0, 1, 2, 3)], color=color, mat=PAINT)
    for z in (-0.28, 0.02):
        b.box(put(0, z * length, 0.33), (width * 0.86, 0.05, 0.3), yaw=yaw, color=inside, mat=PAINT)
    if motor:
        b.box(put(0, -0.5 * length - 0.16, 0.62), (0.3, 0.4, 0.42), yaw=yaw, color=(26, 27, 29), mat=PAINT)
        b.box(put(0, -0.5 * length - 0.16, 0.1), (0.12, 0.8, 0.16), yaw=yaw, color=(40, 41, 43), mat=PAINT)


def foredeck(b, s):
    """Winches, timberheads and the gear lying about on the bow."""
    L, H = s["length"] / 2, s["width"] / 2
    house_front = s["levels"][0][1]
    y = s["bow"]
    for k in range(s["winches"]):
        n = L - 3.4 - 1.9 * k
        if n < house_front + 0.9:
            break
        for side in (-1, 1):
            winch(b, side * (H - 1.5 - 0.5 * k), n, sheer(s, n), yaw=side * 0.25, color=(108, 114, 118))
    for side in (-1, 1):
        bitts(b, side * (H - 0.8), L - 1.7, y)
        bitts(b, side * 1.1, L - 1.3, y, along=False)
        for n in np.arange(-L + 6, L - 9, 7.5):
            kevel(b, side * (H - 0.32), n, s["deck"])
    if b.lod == 0:
        rng = np.random.default_rng(int(s["length"] * 10))
        for _ in range(3):  # coils of line, ratchets, a deck locker
            e, n = rng.uniform(-H * 0.4, H * 0.4), rng.uniform(house_front + 1.2, L - 3.5)
            b.lathe([(0.42, 0), (0.46, 0.1), (0.42, 0.24), (0.24, 0.24), (0.22, 0.02)], center=at(e, n, sheer(s, n)), sides=12, color=(168, 150, 110), mat=PAINT)
        solid(b, 0.0, house_front + 0.55, s["deck"], 1.8, 0.7, 0.8, color=(180, 40, 34))
    # Work lamps on the front of the house, over the winches.
    for side in (-1, 1):
        lamp(b, side * s["levels"][0][2] * 0.7, house_front + 0.8, s["deck"] + s["pitch"] - 0.34, 0.9, 0, 0.15)


def afterdeck(b, s):
    L, H = s["length"] / 2, s["width"] / 2
    y = s["deck"]
    back = s["levels"][0][0]
    r = [(H - 0.05, back + 3.5), (H - 0.05, -L + 2.3), (H - 0.2, -L + 1.2), (H - 0.8, -L + 0.4), (H - 1.55, -L + 0.06)]
    path = [(-e, n) for e, n in r]
    if b.lod < 2:
        bulwark(b, [*path, *r[::-1]], y, 0.95, part=HULL, color=BLACK)
    if L > 20 and b.lod < 2:
        for side in (-1, 1):
            solid(b, side * (H - 2.6), -L + 1.9, y, 1.4, 1.1, 1.2, color=(172, 176, 176))
    if b.lod == 0:
        b.lathe([(0.34, 0), (0.3, 0.12), (0.2, 0.3), (0.2, 0.55), (0.3, 0.72), (0.34, 0.8), (0, 0.84)], center=at(0, -L + 2.2, y), sides=12, color=GREY, mat=PAINT)
        for side in (-1, 1):
            bitts(b, side * (H - 1.2), -L + 3.4, y)
    b.lamps.append((0.0, y + 2.9, L - 1.2, 0.7, 0, 0.1, 0, 0))


def towboat(name, lod):
    s = SPECS[name]
    b = Vessel(name, lod)
    L, H = s["length"] / 2, s["width"] / 2
    hull(b, s)
    knees(b, s)
    foredeck(b, s)
    afterdeck(b, s)
    y = s["deck"]
    n_levels = len(s["levels"])
    small = n_levels == 1
    for k, (back, front, half, over) in enumerate(s["levels"]):
        top = y + s["pitch"]
        cut = 0.0 if k == 0 else 0.9
        ring = ring_of(half, back, front, cut)
        count = max(3, int((front - back) / 2.3))
        if k == 0:
            engine = max(1, count // 2)
            sides = ("DLWLBLWLWLDLW"[: count - engine] + "WDWWRWDWWWWW"[:engine]) if not small else "DWWDW"
            house(b, ring, y, s["pitch"] - 0.1, sides, "WDWWDW" if H > 6 else "WDDW", "LDWDL" if H > 6 else "LDL")
        else:
            house(b, ring, y, s["pitch"] - 0.1, ("RWWDWWWDWWRWWDWW" * 2)[:count], "WWDWW" if half > 4 else "WDW", "WDW", 0.04)
        # The deck above reaches out over the walk.
        nxt = s["levels"][k + 1] if k + 1 < n_levels else None
        deck = ring_of(over, back - 0.9 - 0.4 * (k == 0), front + 1.15, 0.0 if k == 0 else 1.2)
        slab(b, deck, top)
        cool = k == 0
        for side in (-1, 1):
            span = front - back
            many = max(2, round(span / (6.2 if cool else 5.2)))
            for i in range(many):
                lamp(b, side * (over - 0.35), back + span * (i + 0.5) / many, top - 0.3, 1.0 if cool else 0.4, 0 if cool else 1, 0.12 if cool else 0.25, 0.2 if cool else 0.14)
            if lod < 2:
                for n in np.arange(back + 1.5, front, 4.6):
                    b.beam(at(side * (over - 0.12), n, y if k else sheer(s, n)), at(side * (over - 0.12), n, top - 0.2), 0.08, 0.08, up=(1, 0, 0), color=WHITE, mat=PAINT, part=RAIL)
                    if lod == 0:  # gusset under the overhang
                        b.flat([at(side * half, n, top - 0.22), at(side * (over - 0.12), n, top - 0.22), at(side * half, n, top - 0.62)], [(0, 1, 2), (2, 1, 0)], color=WHITE, mat=PAINT, part=TRIM)
        lamp(b, 0.0, back - 0.6, top - 0.3, 0.7, 0 if cool else 1, 0.15)
        # Rails, with solid plating where the wind comes from.
        e = over - 0.08
        a, f = back - 0.8 - 0.4 * (k == 0), front + 1.07
        c = 1.2 if k else 0.0
        fore = f - (4.6 if k < 2 else 3.4)
        nose = [(e, fore), (e, f - c), (e - c, f), (-e + c, f), (-e, f - c), (-e, fore)] if c else [(e, fore), (e, f), (-e, f), (-e, fore)]
        if k == 0 and s["solid"] > 1 or k == 1 and s["solid"] >= 1:
            bulwark(b, nose, top, 1.02)
        else:
            rail(b, nose, top)
        rail(b, [(-e, fore), (-e, a), (e, a), (e, fore)], top)
        if lod == 0:
            stair(b, (-(half + (over - half) / 2), front - 2.0), (-(half + (over - half) / 2), front - 4.6), y if k else sheer(s, front - 2.0), top)
            stair(b, (half + (over - half) / 2, back + 3.2), (half + (over - half) / 2, back + 5.8), y, top)
        if k == 0:
            for e0, n0, w, l, h in s["stacks"]:
                stack(b, e0, n0, top, w, l, h)
            if s["crane"] is not None:
                boat_crane(b, over - 1.6, s["crane"] + 1.5, top)
            back2 = nxt[0] if nxt else s["wheel"][0]
            aft = [(-half, back), (half, back), (half, back2 - 0.5), (-half, back2 - 0.5)]
            boxes(b, aft, top, 7, 7, clear=[(q[0], q[1], q[2] + 0.4, q[3] + 0.4) for q in s["stacks"]] + ([(over - 3.2, s["crane"], 6.5, 7.0)] if s["crane"] is not None else []))
            for side in (-1, 1):
                vent(b, side * (half - 0.8), back + 1.2, top)
        elif nxt:
            boxes(b, [(-half, back), (half, back), (half, nxt[0] - 0.4), (-half, nxt[0] - 0.4)], top, 20 + k, 3)
        y = top
    # Name boards on the rail under the pilothouse windows, and one over the stern.
    back, front, half = s["wheel"]
    over = s["levels"][-1][3] if not small else half + 0.15
    if small:
        plating(b, (half, back), (half, front), y, y + 0.05)
        n0, n1, yb = -4.4, -0.4, y - 0.02
        over = s["levels"][0][3]
    else:
        n0, n1, yb = front - 5.6, front - 0.6, y + 0.16
    board(b, (over + 0.0, n0), (over + 0.0, n1), yb, 0.74, 0.46)
    board(b, (-over - 0.0, n1), (-over - 0.0, n0), yb, 0.74, 0.46)
    first = s["levels"][0]
    ys = s["deck"] + s["pitch"] + 0.16
    board(b, (-2.9, first[0] - 1.28), (2.9, first[0] - 1.28), ys, 0.74, 0.46)
    wheelhouse(b, s, y)
    if lod == 0:
        ladder(b, (half, back), (half, front), 0.5, y, y + 2.6)
        for side in (-1, 1):
            tires = np.arange(-L + 5, L - 8, 6.8 if H > 5 else 3.2)
            for n in tires:
                tire(b, side * (H + 0.02), n, 0.45, 0.46, (side, 0))
    # The flag flies behind the house, clear of the stacks.
    if small:
        flag = staff(b, 0.0, back - 1.7, s["deck"] + s["pitch"], 3.5, 0.62)
    else:
        big = n_levels > 2
        flag = staff(b, 0.0, s["levels"][1][0] + (0.8 if big else 0.4), s["deck"] + 2 * s["pitch"], 5.2 if big else 4.2, 1.0 if big else 0.8)
    # Lights every towboat shows: they are listed for the page, which switches and colours them.
    b.marks = {"side": (H - 0.4 if not small else half + 0.5, (back + front) / 2, y + 0.4), "stern": (0.0, back - 0.8, y + 1.2), "mast": (0.0, (back + front) / 2 - 0.6, y + 6.25), "search": [(half * 0.62, front + 0.2, y + 2.95), (-half * 0.62, front + 0.2, y + 2.95)], "wash": -L, "flag": flag}
    return b


__all__ = ["SPECS", "skiff", "towboat"]
