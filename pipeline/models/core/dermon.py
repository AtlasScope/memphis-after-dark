"""The Dermon Building of 1925: dark brown brick under a crown of yellow, green and white terracotta.

Its rhythm is not even. On Third Street the windows stand 2 + 4 + 3 + 4 + 2, on Court five pairs between two blank corners.
All places come from pictures: a drone photograph of 2016 square to the Court side, a street view of 2023, and the National
Register photographs of 1983, whose view of the rear is square to it as well. The survey of 2017 gives outline and height.
"""
import numpy as np
import shapely

from .kit import *  # noqa: F403
from .site import rect

EDGE, STEP, SILL = 36.2, 3.244, 5.22  # edge of the roof, one storey, sill of the second floor with the yellow belt under it
TALL = 2.13  # height of the windows
HALF, LONG = 9.0, 45.5  # half the depth, length on Third Street
PAIRS = (1.94, 4.22, 7.24, 10.03, 12.84, 15.66)  # middles of the paired windows from either end of the long sides
TRIPLES = (18.98, 22.75, 26.52)  # and of the wide windows below the raised middle
MID = (16.95, 28.55)
COURT = HALF + 2.775 * np.arange(-2, 3)

BROWN, GOLD, CREAM = brick(104, 93, 87), stone(222, 196, 132), stone(224, 214, 178)
WHITE, GREEN, DARK = stone(220, 222, 214), stone(116, 148, 126), matte(44, 40, 40)
FIELD, FRAME = brick(122, 84, 74), paint(206, 210, 206)
SPRING, HIGH = -2.77, 1.03  # the arches over the top windows, measured from the edge of the roof


# Crown: every ornament is drawn once, x from the middle of a bay, y from the edge of the roof -------------------------
def _reach(n):
    """Half the width of the crown over n lights."""
    return 1.03 if n == 2 else 1.42


def _bow(n, inset=0.0, k=13):
    """Outer line of an arch, round over two lights and flat over three; inset: how far inside of it."""
    t = np.linspace(np.pi, 0, k)
    return np.stack([(_reach(n) - inset) * np.cos(t), SPRING + (HIGH - inset) * np.sin(t)], 1)


def _ring(b, n, i0, i1, z, k=13, **look):
    """Band between two lines of the arch."""
    o, i = (np.column_stack([_bow(n, q, k), np.full(k, z)]) for q in (i0, i1))
    quads(b, np.stack([i[:-1], i[1:], o[1:], o[:-1]], 1), **look)


def _disc(b, x, y, z, r, sides=8, **look):
    a = 2 * np.pi * np.arange(sides) / sides + np.pi / sides
    b.flat([(x + r * np.cos(t), y + r * np.sin(t), z) for t in a], [tuple(range(sides))], **look)


def _panels(n):
    return (-0.465, 0.465) if n == 2 else (-0.85, 0.0, 0.85)


def _ropes(n):
    """Twisted rods on both sides of every panel, with the height at which each lands on the arch."""
    X = sorted(x + e * 0.3 for x in _panels(n) for e in (-1, 1))
    return [(x, SPRING + HIGH * np.sqrt(max(0.0, 1 - (x / _reach(n)) ** 2))) for x in X]


def _crown(b, n, plain=False, arch=True):
    """What shows from across the street. plain: the rear, where only the bars are coloured."""
    f = Face(b, b, (0, 0), (1, 0))
    if arch:
        p = np.vstack([_bow(n, 0.2, 9), [(_reach(n) - 0.2, -2.8), (0.2 - _reach(n), -2.8)]])[::-1]
        f.sheet(shapely.Polygon(p), 0.02, **FIELD)
        _ring(b, n, 0.0, 0.11, 0.03, **DARK)
        _ring(b, n, 0.11, 0.22, 0.07, **(tone(BROWN, 1.25) if plain else CREAM))
        f.blocks([(0.1 - _reach(n), _reach(n) - 0.1, -2.88, -2.76)], 0.09, 0.0, faces="ftb", **(tone(BROWN, 1.25) if plain else CREAM))
        _disc(b, 0, -2.34, 0.05, 0.37, 10, **(tone(BROWN, 1.25) if plain else GOLD))
        for e in (-1, 1):
            x = np.array([0.46, 0.76]) * (1 if n == 2 else 1.18)
            f.sheet(shapely.Polygon([(e * x[0], -2.68), (e * x[1], -2.68), (e * x[0], -2.36)]), 0.045, **(tone(BROWN, 1.25) if plain else GOLD))
    f.blocks([(x - 0.25, x + 0.25, -1.63, -1.46) for x in _panels(n)], 0.05, 0.0, faces="ftb", **CREAM)
    if plain:
        return
    for x in _panels(n):
        f.sheet(arch_shape(x, 0.38, -1.44, -0.52, 0.19, 3), 0.045, 0.0, **CREAM)
    for x, y in _ropes(n):
        f.blocks([(x - 0.045, x + 0.045, y if arch else -2.1, -0.2)], 0.06, 0.0, faces="flr", **CREAM)
    if arch:
        f.sheet(shapely.Polygon([(0, -2.0), (0.1, -1.92), (0.14, -1.72), (0.1, -1.55), (0, -1.52), (-0.1, -1.55), (-0.14, -1.72), (-0.1, -1.92)]), 0.13, 0.0, **WHITE)


def _jewels(b, n, arch=True, jamb=7):
    """What shows from the pavement below: checkers, four-leaved roses, medallions, the twist of the rods, bearded masks."""
    f = Face(b, b, (0, 0), (1, 0))
    r = _reach(n)
    if arch:
        f.blocks([(e * (r - 0.055) - 0.055, e * (r - 0.055) + 0.055, -4.99 - 0.3 * (jamb - 7), -2.77) for e in (-1, 1)], 0.02, 0.0, faces="f", **DARK)
        f.blocks([(e * (r - 0.055) - 0.05, e * (r - 0.055) + 0.05, y, y + 0.15) for e in (-1, 1) for y in -2.92 - 0.3 * np.arange(jamb)], 0.045, 0.0, faces="ftb", **GOLD)
        a, c = np.linspace(0, 1, 2 * (9 if n == 2 else 11) + 1), 41
        o, i = _bow(n, 0.005, c), _bow(n, 0.105, c)
        at = lambda q, t: np.array([np.interp(t, np.linspace(0, 1, c), q[:, 0]), np.interp(t, np.linspace(0, 1, c), q[:, 1]), 0.045])
        quads(b, [[at(i, s), at(i, t), at(o, t), at(o, s)] for s, t in zip(a[::2], a[1::2])], **GOLD)
        # Twist of the roll inside the checkers and of the bar below.
        o, i = _bow(n, 0.115, c), _bow(n, 0.215, c)
        a = np.linspace(0.02, 0.96, 17)
        quads(b, [[at(i, t) + [0, 0, 0.03], at(i, t + 0.014) + [0, 0, 0.03], at(o, t + 0.032) + [0, 0, 0.03], at(o, t + 0.018) + [0, 0, 0.03]] for t in a], **tone(CREAM, 0.72))
        quads(b, [[(x, -2.87, 0.095), (x + 0.03, -2.87, 0.095), (x + 0.08, -2.77, 0.095), (x + 0.05, -2.77, 0.095)] for x in np.arange(0.15 - r, r - 0.2, 0.13)], **tone(CREAM, 0.72))
        for x, y in ((0, 0.18), (0.18, 0), (0, -0.18), (-0.18, 0)):
            _disc(b, x, -2.34 + y, 0.07, 0.135, 8, **CREAM)
            _disc(b, x, -2.34 + y, 0.085, 0.095, 8, **GREEN)
        for t in np.pi / 4 + np.pi / 2 * np.arange(4):
            _disc(b, 0.27 * np.cos(t), -2.34 + 0.27 * np.sin(t), 0.06, 0.05, 4, **GREEN)
        _disc(b, 0, -2.34, 0.1, 0.06, 6, **WHITE)
        for e in (-1, 1):
            x = np.array([0.5, 0.65]) * (1 if n == 2 else 1.18)
            f.sheet(shapely.Polygon([(e * x[0], -2.64), (e * x[1], -2.64), (e * x[0], -2.46)]), 0.055, **DARK)
        # Mask: brow, nose and beard.
        b.flat([(-0.09, -1.68, 0.135), (0.09, -1.68, 0.135), (0.0, -1.62, 0.17)], [(0, 1, 2)], **tone(WHITE, 0.9))
        b.flat([(-0.03, -1.8, 0.135), (0.03, -1.8, 0.135), (0.0, -1.78, 0.19), (0.0, -1.67, 0.15)], [(0, 2, 3), (2, 1, 3), (0, 1, 2)], **WHITE)
        b.flat([(-0.1, -1.84, 0.135), (0.0, -2.01, 0.15), (0.1, -1.84, 0.135), (0.0, -1.86, 0.19)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], **tone(WHITE, 0.86))
        f.blocks([(e * 0.055 - 0.02, e * 0.055 + 0.02, -1.735, -1.705) for e in (-1, 1)], 0.14, 0.1, faces="f", **DARK)
    for x in _panels(n):
        f.sheet(arch_shape(x, 0.27, -1.4, -0.575, 0.135, 3), 0.055, **WHITE)
        for k in range(3):
            y = -0.74 - 0.255 * k
            _disc(b, x, y, 0.062, 0.115, 8, **GREEN)
            _disc(b, x, y, 0.07, 0.085, 8, **CREAM)
            _disc(b, x + (0.02, -0.02, 0.015)[k], y - 0.01, 0.078, 0.05, 5, **GREEN)
        # Bricks laid like a net above the panel.
        t = 0.012
        for s in (-1, 1):
            quads(b, [[(x + s * (q - 0.19), -0.5, 0.02), (x + s * (q - 0.19) + 2 * t, -0.5, 0.02), (x + s * (q + 0.03) + 2 * t, -0.24, 0.02), (x + s * (q + 0.03), -0.24, 0.02)] for q in (-0.02, 0.09, 0.2)], **tone(CREAM, 0.8))
    for x, y in _ropes(n):
        q = np.arange((y if arch else -2.1) + 0.03, -0.3, 0.15)
        quads(b, [[(x - 0.045, h, 0.066), (x + 0.045, h + 0.055, 0.066), (x + 0.045, h + 0.1, 0.066), (x - 0.045, h + 0.045, 0.066)] for h in q], **tone(GREEN, 1.2))


def _gargoyle(b):
    """Green water spout leaning out of a pier just under the coping."""
    f = Face(b, b, (0, 0), (1, 0))
    f.blocks([(-0.12, 0.12, -0.8, -0.18)], 0.1, 0.0, faces="flrb", **GREEN)
    p = [(-0.1, -0.5, 0.1), (0.1, -0.5, 0.1), (0.1, -0.2, 0.1), (-0.1, -0.2, 0.1), (-0.07, -0.36, 0.42), (0.07, -0.36, 0.42), (0.07, -0.2, 0.42), (-0.07, -0.2, 0.42)]
    b.flat(p, [(4, 5, 6, 7)], **tone(GREEN, 0.7))
    for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        b.flat([p[k] for k in q], [(0, 1, 2, 3)], **GREEN)


def _roses(b):
    """Five round flowers one over the other in a strip with a round head."""
    f = Face(b, b, (0, 0), (1, 0))
    f.sheet(arch_shape(0, 0.42, 0.0, 1.9, 0.21, 4), 0.04, 0.0, **CREAM)
    for k in range(5):
        _disc(b, 0, 0.19 + 0.38 * k, 0.05, 0.18, 8, **GOLD)
        _disc(b, 0, 0.19 + 0.38 * k, 0.06, 0.14, 8, **tone(GREEN, 0.62))


def _petals(b):
    for k in range(5):
        y = 0.19 + 0.38 * k
        for t in 2 * np.pi * np.arange(5) / 5 + 0.3 * k:
            _disc(b, 0.075 * np.cos(t), y + 0.075 * np.sin(t), 0.075, 0.034, 5, **CREAM)
        _disc(b, 0, y, 0.085, 0.032, 5, **GOLD)


CROWN = {k: Stamp(_crown, *a) for k, a in {2: (2,), 3: (3,), "rear": (2, True), "side": (2, False, False)}.items()}
JEWELS = {2: Stamp(_jewels, 2), 3: Stamp(_jewels, 3, True, 18), "side": Stamp(_jewels, 2, False)}
GARGOYLE, ROSES, PETALS = Stamp(_gargoyle), Stamp(_roses), Stamp(_petals)


# Walls ---------------------------------------------------------------------------------------------------------------
def _windows(f, s0, s1, middles, rows, kind):
    """Floors of windows that keep their own distances: each column is glazed by itself, brick between them, yellow sills below."""
    look = dict(frame=FRAME["color"], use=OFFICE, level=0.0, blinds=0.25, glass=(40, 48, 54))
    wide, lights, win = {1: (1.0, 1, sash(1.0, TALL, **look)), 2: (1.86, 1, pair(1.86, TALL, **look)), 3: (2.62, 3, sash(0.86, TALL, **look))}[kind]
    h0, h1, edge = SILL - (STEP - TALL) / 2, SILL - (STEP - TALL) / 2 + STEP * rows, s0
    for c in middles:
        q, r = c - wide / 2 - (0.13 if lights == 1 else 0.0), c + wide / 2 + (0.13 if lights == 1 else 0.0)
        f.wall(edge, q, h0, h1, **BROWN)
        f.win(q, r, h0, h1, rows, lights, win, **BROWN)
        edge = r
    f.wall(edge, s1, h0, h1, **BROWN)
    y = SILL + STEP * np.arange(rows)
    bars = {1: (), 2: (0.0,), 3: (-0.437, 0.437)}[kind]
    f.blocks([(c + x - 0.1, c + x + 0.1, h, h + TALL) for c in middles for x in bars for h in y], 0.02, 0.0, faces="f", **FRAME)
    f.blocks([(c - wide / 2 - 0.1, c + wide / 2 + 0.1, h - 0.13, h) for c in middles for h in y[1:]], 0.08, 0.0, faces="ft", **GOLD)
    return h1


def _top(f, bays, s0, s1, edge, h, plain=False):
    """Crown over a row of bays [(middle, lights)...] between s0 and s1; h: where the brick over the windows starts."""
    f.wall(s0, s1, h, edge, **BROWN)
    f.blocks([(s0, s1, edge - 0.2, edge)], 0.1, 0.0, faces="ftb", **CREAM)
    ends = [s0, *[c + e * (_reach(n) + 0.03) for c, n in bays for e in (-1, 1)], s1]
    piers = [(q, r) for q, r in zip(ends[::2], ends[1::2]) if r - q > 0.45]
    f.blocks([(q, r, edge - 2.25, edge - 0.2) for q, r in piers], 0.09, 0.0, faces="flrb", **BROWN)
    spouts = [x for q, r in piers for x in ((q + 0.27, r - 0.2) if r - q > 1.7 else ((q + r) / 2,))]
    f.blocks([(x - 0.24, x + 0.24, edge - 0.23, edge + 0.03) for x in spouts], 0.2, 0.0, faces="flrtb", **CREAM)
    for n in (2, 3):
        S = [c for c, k in bays if k == n]
        if S:
            CROWN["rear" if plain else n].press(f.b, f, S, edge)
            if not plain:
                JEWELS[n].press(f.d, f, S, edge)
    if not plain:
        GARGOYLE.press(f.b, f, spouts, edge, 0.09)


def _belt(f, strips):
    """Yellow course with fine teeth over the shops; strips of flowers stand on it between the windows."""
    f.run([(0, 0), (0.1, 0.04), (0.1, 0.2), (0.16, 0.24), (0.16, 0.32), (0, 0.36)], SILL - 0.36, caps=False, **GOLD)
    crest(f, SILL - 0.47, "dentil", 0.03, 0.11, 0.2, 0.1, look=CREAM)
    ROSES.press(f.b, f, strips, SILL)
    PETALS.press(f.d, f, strips, SILL)


def _shops(f, shops, doors=()):
    """Shop windows behind papered glass, each in a twisted yellow moulding, over a foot of pale stone."""
    top, ends = 3.67, [0.0, *[x for s in shops for x in s[:2]], f.L]
    f.wall(0, f.L, top, SILL - 0.36, **BROWN)
    for q, r in zip(ends[::2], ends[1::2]):
        g = f.lowest(q, r)
        f.wall(q, r, g - 1, top, **BROWN)
        f.blocks([(q, r, g - 1, max(f.highest(q, r) + 0.35, 0.45))], 0.05, 0.0, faces="flrt", **stone(196, 191, 180))
    for q, r in shops:
        door = next((d for d in doors if q < d < r), None)
        f.shop(q, r, top, 0.3, 0.5, 0.85, max(2, int((r - q) / 1.5)), (door, 1.1) if door else None, FRAME["color"], stone(196, 191, 180), BROWN, use=SHOP, level=0.0, blinds=0.0, tint=(104, 103, 96))
        g = f.highest(q, r)
        f.hood(shapely.box(q, g + 0.4, r, top), 0.1, 0.06, above=g + 0.4, **CREAM)
        n = np.arange(q, r, 0.2)
        f.blocks([(x, x + 0.07, top + 0.005, top + 0.095) for x in n], 0.066, 0.06, faces="f", fine=True, **tone(GREEN, 1.1))


def _canopy(p, f, c, wide, deep, y, rods):
    """Flat canopy hung on rods from the wall."""
    f.blocks([(c - wide / 2, c + wide / 2, y, y + 0.32)], deep, 0.0, faces="flrtb", **paint(38, 38, 40))
    f.blocks([(c - wide / 2 - 0.03, c + wide / 2 + 0.03, y + 0.24, y + 0.34)], deep + 0.03, 0.0, faces="flrtb", **paint(196, 196, 192))
    for s, a in rods:
        p.d.beam(f.at(s, y + 0.34, deep - 0.35), f.at(a, SILL + TALL + 0.18, 0.02), 0.035, 0.035, **paint(150, 150, 148))


def _boards(p, faces):
    """The house has stood empty for years: some panes are boarded, others papered or gone."""
    rng = np.random.default_rng(1925)
    for f, middles, n in faces:
        for _ in range(n):
            c, k, e, up_ = rng.choice(middles), rng.integers(1, 9), rng.choice((-1, 1)), rng.integers(0, 2)
            y = SILL + STEP * k + up_ * TALL / 2
            look = (paint(172, 142, 112), paint(196, 194, 186), matte(18, 18, 20))[rng.choice(3, p=(0.3, 0.3, 0.4))]
            f.blocks([(c + e * 0.52 - 0.36, c + e * 0.52 + 0.36, y + 0.06, y + TALL / 2 - 0.05)], 0.01, 0.0, faces="f", fine=True, **look)


def dermon(p):
    """Fifteen windows on Third Street, five on Court, a raised middle with a mast, and shops that have been empty for years."""
    b, d = p.b, p.d
    u, v = HALF, LONG / 2
    S, E, N, W = p.faces((-u, -v, u, v))
    ends = [*PAIRS, *(LONG - x for x in PAIRS[::-1])]
    low, high = EDGE, EDGE + STEP
    for f in (S, N):
        h = _windows(f, 0.0, f.L, COURT, 9, 2)
        _top(f, [(c, 2) for c in COURT], 0.0, f.L, low, h)
        _belt(f, [0.42, 2.06, 4.84, 7.61, 10.39, 13.16, 15.94, 17.58])
    for f, middle, kind in ((W, TRIPLES, 3), (E, (18.04, 19.91, 21.82, 23.68, 25.59, 27.46), 1)):
        for q, r, some in ((0.0, MID[0], ends[:6]), (MID[1], LONG, ends[6:])):
            h = _windows(f, q, r, some, 9, 2)
            _top(f, [(c, 2) for c in some], q, r, low, h, f is E)
        h = _windows(f, *MID, middle, 10 if kind == 3 else 9, kind)
        if kind == 3:
            _top(f, [(c, 3) for c in TRIPLES], *MID, high, h)
            # Red brick with pale strips between the two uppermost floors.
            y0, y1 = SILL + 8 * STEP + TALL, SILL + 9 * STEP - 0.13
            f.blocks([(c - 1.31, c + 1.31, y0, y1) for c in TRIPLES], 0.02, 0.0, faces="f", **FIELD)
            f.blocks([(c + x - 0.03, c + x + 0.03, y0, y1) for c in TRIPLES for x in np.linspace(-1.1, 1.1, 11)], 0.04, 0.0, faces="flr", **CREAM)
            f.blocks([(c - 1.31, c + 1.31, y0, y0 + 0.1) for c in TRIPLES], 0.06, 0.0, faces="ftb", **CREAM)
        else:
            f.wall(*MID, h, high - 1.95, **BROWN)
            f.win(*MID, high - 1.95, high - 0.35, 1, 6, dict(w=0.5, h=1.05, recess=0.12, bar=0.05, frame=FRAME["color"], level=0.0), **BROWN)
            f.wall(*MID, high - 0.35, high, **BROWN)
            f.blocks([(*MID, high - 0.2, high)], 0.1, 0.0, faces="ftb", **CREAM)
            f.blocks([(c - 0.42, c + 0.42, high - 2.3, high - 2.18) for c in np.linspace(*MID, 13)[1::2]], 0.05, 0.0, faces="ftb", **CREAM)
            f.blocks([(x - 0.3, x + 0.3, high - 5, high - 0.2) for x in np.linspace(*MID, 7)], 0.08, 0.0, faces="flrb", **BROWN)
    _belt(W, [0.29, 0.74, 5.5, 5.96, 8.63, 11.43, 14.25, 17.2, 20.86, 24.64, 28.3, 31.25, 34.07, 36.87, 39.54, 40.0, LONG - 0.74, LONG - 0.29])
    _belt(E, [])
    # Street floor. Third Street: three shops on either side of the way in; the canopy over it as in 1983.
    m = W.L / 2
    _shops(W, [(0.75, 5.25), (6.15, 11.0), (11.85, 16.8), (17.6, m - 1.75), (m + 1.75, 27.9), (28.7, 33.65), (34.5, 39.35), (40.25, 44.75)], (4.6, 8.6, 12.6, 32.9, 36.9, 40.9))
    g = W.low(m)
    W.blocks([(m - 1.75, m - 1.15, g - 1, 3.67), (m + 1.15, m + 1.75, g - 1, 3.67)], 0.04, -0.9, faces="flr", **stone(206, 198, 178))
    W.blocks([(m + e * 1.22 - 0.07, m + e * 1.22 + 0.07, g + 0.6, 3.67) for e in (-1, 1)], 0.1, 0.0, faces="flr", **CREAM)
    W.pane(m - 1.15, m + 1.15, g + 0.02, g + 2.35, -0.9, (2, 1), bar=0.09, frame=(150, 152, 152), shop=True, use=OFFICE, level=0.0, blinds=0.0)
    W.pane(m - 1.15, m + 1.15, g + 2.35, 3.67, -0.9, (1, 1), bar=0.06, frame=(150, 152, 152), glass=(20, 22, 24), use=OFFICE, level=0.0, blinds=0.0)
    W.text("DERMON BUILDING", m, g + 2.95, 0.15, -0.88, "cinzel", fine=True, weight=700, depth=0.0, color=(232, 232, 226))
    W.text("46", m, g + 2.62, 0.15, -0.88, "cinzel", fine=True, weight=700, depth=0.0, color=(232, 232, 226))
    W.blocks([(m - 1.15, m + 1.15, g - 1, g + 0.02)], 0.0, -0.9, faces="ft", **stone(150, 148, 142))
    _canopy(p, W, m, 10.3, 2.4, 3.95, [(m + x, m + x) for x in (-3.8, 0.0, 3.8)])
    # Court Avenue: two broad shops, the canopy between them, a round window over a small door at either end.
    c = S.L / 2
    _shops(S, [(2.66, 7.2), (7.5, 10.6), (10.95, 15.4)], (9.05,))
    _canopy(p, S, 9.05, 3.6, 2.8, 4.0, [(9.05 + x, c + 0.2) for x in (-1.5, 1.5)])
    for s in (1.45, 16.55):
        S.sheet(shapely.Point(s, 3.22).buffer(0.52, quad_segs=5), 0.05, 0.0, **stone(214, 210, 198))
        S.sheet(shapely.Point(s, 3.22).buffer(0.43, quad_segs=5), 0.06, **matte(132, 134, 136))
        y0, y1 = (S.low(s) + 0.1, 2.2) if s < 5 else (0.75, 2.35)
        S.blocks([(s - 0.45, s + 0.45, y0, y1)], 0.02, 0.0, faces="f", **paint(52, 48, 44))
        S.blocks([(s - 0.52, s + 0.52, y0 - 0.12, y0)], 0.07, 0.0, faces="ftb", **GOLD)
    # The north side stood against a neighbour; the rear has its deliveries.
    N.wall(0, N.L, N.lowest(0, N.L) - 1, SILL - 0.36, **BROWN)
    N.blocks([(q - 0.8, q + 0.8, 2.9, 4.1) for q in COURT], 0.015, 0.0, faces="f", color=(34, 36, 38), mat=GLASS)
    g = E.lowest(0, E.L)
    E.wall(0, E.L, g - 1, SILL - 0.36, **BROWN)
    E.blocks([(q - 0.95, q + 0.95, g, g + 3.3) for q in (1.9, 7.2, 15.6, 29.8, 38.2)], 0.02, 0.0, faces="f", **paint(44, 42, 42))
    E.blocks([(q - 0.93, q + 0.93, 1.9, 4.0) for q in (4.2, 10.0, 12.8, 32.6, 35.4, 41.2, 43.5)], 0.015, 0.0, faces="f", color=(36, 38, 40), mat=GLASS)
    E.blocks([(q - 0.5, q + 0.5, 1.2, 3.1) for q in (19.9, 21.8, 23.7, 25.6)], 0.015, 0.0, faces="f", color=(36, 38, 40), mat=GLASS)
    _boards(p, ((W, ends, 26), (S, COURT, 8), (N, COURT, 5)))
    # Roofs, and the raised middle, which carries the ornament round its short sides.
    mid = rect(-u, v - MID[1], u, v - MID[0])
    lid(b, rect(-u, -v, u, v), 35.4, **matte(120, 116, 110))
    for f in (p.faces(mid)[0], p.faces(mid)[2]):
        f.wall(0, f.L, 35.0, high, **BROWN)
        f.blocks([(0, f.L, high - 0.2, high)], 0.1, 0.0, faces="ftb", **CREAM)
        CROWN["side"].press(b, f, COURT, high)
        JEWELS["side"].press(d, f, COURT, high)
        f.blocks([(x - 0.3, x + 0.3, high - 2.2, high - 0.2) for x in (*(COURT[:-1] + 1.3875), 1.2, 16.8)], 0.08, 0.0, faces="flrb", **BROWN)
    roof(b, mid, 38.8, high, 0.3, (120, 116, 110), BROWN, CREAM)
    for ring in (rect(-u, -v, u, mid[0][1]), rect(-u, mid[2][1], u, v)):
        roof(b, ring, 35.4, low, 0.3, (120, 116, 110), BROWN, CREAM)
    house(b, rect(2, 7, 6.5, 11), 35.4, 38.0, BROWN)
    # Lattice mast with its guys.
    k = (0.0, 1.5)
    ring = [(k[0] + 0.28 * np.cos(a * 2.094), k[1] + 0.28 * np.sin(a * 2.094)) for a in range(3)]
    for q, n in zip(ring, ring[1:] + ring[:1]):
        b.tube([up(q, 38.8), up(q, 62)], 0.035, sides=3, caps=False, **paint(166, 90, 80))
        for h in np.arange(39.2, 61.5, 1.0):
            d.beam(up(q, h), up(n, h + 0.5), 0.02, 0.02, **paint(180, 178, 172))
            d.beam(up(n, h + 0.5), up(q, h + 1.0), 0.02, 0.02, **paint(180, 178, 172))
    for q in ((-8, -20), (8, -20), (0, 21)):
        for h in (50, 60):
            d.beam(up(k, h), up(q, 35.6), 0.018, 0.018, **paint(120, 120, 118))
    p.place((-u, -v, u, v), 40)
